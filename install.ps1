param(
    [switch]$DryRun,
    [switch]$SkillsOnly,
    [switch]$PluginsOnly
)

$ErrorActionPreference = 'Stop'
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$DataDir = Join-Path $env:LOCALAPPDATA 'agent-token-economy'
$UpstreamDir = Join-Path $DataDir 'upstream'
$TokenEconomizerUrl = 'https://github.com/microsoft/TokenEconomizer.git'
$TokenSaverUrl = 'https://github.com/ppgranger/token-saver.git'
$SkillMarker = '.managed-by-agent-token-economy'
$BlockStart = '<!-- agent-token-economy:start -->'
$BlockEnd = '<!-- agent-token-economy:end -->'

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$CommandName,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    Write-Host ('+ {0} {1}' -f $CommandName, ($Arguments -join ' '))
    if ($DryRun) { return }
    & $CommandName @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code $LASTEXITCODE`: $CommandName"
    }
}

function Get-NormalizedGitUrl {
    param([string]$Url)
    return $Url -replace '\.git$', ''
}

function Get-UpstreamCheckout {
    param([string]$Name, [string]$Url)
    $target = Join-Path $UpstreamDir $Name
    if ($DryRun) {
        Write-Host "Would clone or fast-forward $Url at $target"
        return $target
    }
    New-Item -ItemType Directory -Path $UpstreamDir -Force | Out-Null
    if (Test-Path -LiteralPath $target -PathType Container) {
        $item = Get-Item -LiteralPath $target -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Refusing to update symlinked upstream checkout: $target"
        }
    }
    if (-not (Test-Path -LiteralPath $target)) {
        Invoke-Native -CommandName 'git' -Arguments @('clone', '--depth', '1', '--branch', 'main', $Url, $target) | Out-Host
        return $target
    }
    if (-not (Test-Path -LiteralPath (Join-Path $target '.git'))) {
        throw "Refusing to replace non-Git directory: $target"
    }
    $remote = (& git -C $target remote get-url origin | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Could not read Git origin in $target" }
    if ((Get-NormalizedGitUrl $remote) -ne (Get-NormalizedGitUrl $Url)) {
        throw "Unexpected origin in ${target}: $remote"
    }
    $dirty = (& git -C $target status --porcelain | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect Git status in $target" }
    if ($dirty) { throw "Upstream checkout has local changes; inspect it before updating: $target" }
    Invoke-Native -CommandName 'git' -Arguments @('-C', $target, 'pull', '--ff-only', 'origin', 'main') | Out-Host
    return $target
}

function Test-SkillSource {
    param([IO.FileInfo]$File)
    $name = [IO.Path]::GetFileNameWithoutExtension($File.Name)
    if ($name -notmatch '^[a-z0-9]+(-[a-z0-9]+)*$') {
        throw "Invalid skill filename (use lowercase words and hyphens): $($File.Name)"
    }
    $content = [IO.File]::ReadAllText($File.FullName)
    if ($content -notmatch '^---\r?\n(?<meta>.*?)\r?\n---\r?\n(?<body>[\s\S]+)$') {
        throw "$($File.FullName) needs YAML frontmatter followed by skill instructions"
    }
    $meta = $Matches.meta
    $body = $Matches.body
    if ($meta -notmatch "(?m)^name:\s*$([regex]::Escape($name))\s*$") {
        throw "$($File.FullName) must declare name: $name"
    }
    if ($meta -notmatch '(?m)^description:\s*\S') {
        throw "$($File.FullName) must declare a non-empty description"
    }
    if (-not $body.Trim()) { throw "$($File.FullName) has no skill instructions" }
    return $content
}

function Sync-Skill {
    param([string]$Source, [string]$Name, [string]$Label, [string]$TargetRoot)
    $target = Join-Path $TargetRoot $Name
    $skillFile = Join-Path $target 'SKILL.md'
    $marker = Join-Path $target $SkillMarker
    if ($DryRun) {
        Write-Host "Would install $Name for $Label in $target"
        return
    }
    New-Item -ItemType Directory -Path $TargetRoot -Force | Out-Null
    if (Test-Path -LiteralPath $target) {
        $item = Get-Item -LiteralPath $target -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Refusing to write through symlinked skill directory: $target"
        }
        if ((Test-Path -LiteralPath $marker) -and -not ((Get-Item -LiteralPath $marker -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            if (Test-Path -LiteralPath $skillFile) {
                $skillItem = Get-Item -LiteralPath $skillFile -Force
                if ($skillItem.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    Remove-Item -LiteralPath $skillFile -Force
                }
            }
            Copy-Item -LiteralPath $Source -Destination $skillFile -Force
            return
        }
        if ((Test-Path -LiteralPath $skillFile) -and -not ((Get-Item -LiteralPath $skillFile -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            if ([IO.File]::ReadAllText($skillFile) -ceq [IO.File]::ReadAllText($Source)) {
                New-Item -ItemType File -Path $marker -Force | Out-Null
                return
            }
        }
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
        $backupRoot = Join-Path (Join-Path $DataDir 'skill-backups') $Label
        New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
        $backup = Join-Path $backupRoot "$Name-$stamp"
        $suffix = 1
        while (Test-Path -LiteralPath $backup) {
            $backup = Join-Path $backupRoot "$Name-$stamp-$suffix"
            $suffix++
        }
        Move-Item -LiteralPath $target -Destination $backup
        Write-Host "Backed up existing $Label skill $Name to $backup"
    }
    New-Item -ItemType Directory -Path $target -Force | Out-Null
    Copy-Item -LiteralPath $Source -Destination $skillFile
    New-Item -ItemType File -Path $marker -Force | Out-Null
}

function Install-Skills {
    $sources = @(Get-ChildItem -LiteralPath (Join-Path $ScriptDir 'SKILLS') -Filter '*.md' -File | Where-Object { $_.Name -ne 'README.md' })
    if ($sources.Count -eq 0) { throw 'No skills found in SKILLS/*.md' }
    foreach ($source in $sources) {
        $payload = Test-SkillSource -File $source
        $name = [IO.Path]::GetFileNameWithoutExtension($source.Name)
        Sync-Skill -Source $source.FullName -Name $name -Label 'claude' -TargetRoot (Join-Path $HOME '.claude/skills')
        Sync-Skill -Source $source.FullName -Name $name -Label 'codex' -TargetRoot (Join-Path $HOME '.agents/skills')
    }
    if ($DryRun) { Write-Host 'User skills would be installed for Claude Code and Codex.' }
    else { Write-Host 'User skills installed for Claude Code and Codex.' }
}

function Update-CodexInstructions {
    param([string]$TokenSaver)
    $codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
    $target = Join-Path $codexHome 'AGENTS.md'
    if (Test-Path -LiteralPath (Join-Path $codexHome 'AGENTS.override.md')) {
        $target = Join-Path $codexHome 'AGENTS.override.md'
    }
    $wrapper = Join-Path $TokenSaver 'scripts/wrap.py'
    $wrapperQuoted = "`"$wrapper`""
    $pythonCommand = if (Get-Command py -ErrorAction SilentlyContinue) { 'py -3' } else { 'python3' }
    $block = @"
$BlockStart
## Token-Saver output compression
For verbose, bounded, non-interactive test, lint, build, and Git inspection commands,
you may use: $pythonCommand $wrapperQuoted '<original command>'.
Keep the original command as one argument. Do not wrap interactive commands, exact
source reads, redirections, complex pipelines, or commands where full output is
needed for a safe decision. If a summary omits needed evidence, fetch that detail
directly. If the selected Python command does not resolve to Python 3.10 or newer,
use an absolute Python 3.10+ path. Keep Codex sandbox and approval rules in force.
$BlockEnd
"@
    $block = $block.TrimEnd()
    if ($DryRun) {
        Write-Host "Would update managed Token-Saver instructions in $target"
        return
    }
    New-Item -ItemType Directory -Path $codexHome -Force | Out-Null
    $existing = if (Test-Path -LiteralPath $target) { [IO.File]::ReadAllText($target) } else { '' }
    $hasStart = $existing.Contains($BlockStart)
    $hasEnd = $existing.Contains($BlockEnd)
    if ($hasStart -xor $hasEnd) { throw "Unmatched Token-Saver instruction marker in $target" }
    if ($hasStart) {
        $lines = [Collections.Generic.List[string]]::new()
        $inside = $false
        foreach ($line in ($existing -split "`r?`n")) {
            if ($line -ceq $BlockStart) { $inside = $true; continue }
            if ($line -ceq $BlockEnd -and $inside) { $inside = $false; continue }
            if (-not $inside) { $lines.Add($line) }
        }
        $existing = $lines -join "`n"
    }
    $prefix = if ($existing.Trim()) { $existing.TrimEnd() + "`n`n" } else { '' }
    $temp = Join-Path $codexHome ('.AGENTS.' + [guid]::NewGuid().ToString('N') + '.tmp')
    [IO.File]::WriteAllText($temp, $prefix + $block + "`n", [Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $temp -Destination $target -Force
}

function Configure-TokenSaver {
    $config = Join-Path $HOME '.token-saver/config.json'
    if ($DryRun) {
        Write-Host "Would create balanced Token-Saver defaults if $config is missing"
        return
    }
    if (-not (Test-Path -LiteralPath $config)) {
        $configDir = Split-Path -Parent $config
        New-Item -ItemType Directory -Path $configDir -Force | Out-Null
        $json = @'
{
  "enabled": true,
  "min_input_length": 1,
  "min_compression_ratio": 0.0,
  "generic_truncate_threshold": 200,
  "debug": false
}
'@
        [IO.File]::WriteAllText($config, $json, [Text.UTF8Encoding]::new($false))
    }
}

function Install-Claude {
    param([string]$TokenEconomizer)
    Invoke-Native claude @('plugin', 'marketplace', 'add', $TokenEconomizer, '--scope', 'user')
    Invoke-Native claude @('plugin', 'install', 'tokeneconomizer@tokeneconomizer', '--scope', 'user')
    Invoke-Native claude @('plugin', 'marketplace', 'add', 'ppgranger/token-saver', '--scope', 'user')
    Invoke-Native claude @('plugin', 'install', 'token-saver', '--scope', 'user')
    Invoke-Native claude @('plugin', 'marketplace', 'add', 'DietrichGebert/ponytail', '--scope', 'user')
    Invoke-Native claude @('plugin', 'install', 'ponytail@ponytail', '--scope', 'user')
    Configure-TokenSaver
    Invoke-Native claude @('plugin', 'marketplace', 'update')
    Invoke-Native claude @('plugin', 'update', 'tokeneconomizer@tokeneconomizer', '--scope', 'user')
    Invoke-Native claude @('plugin', 'update', 'token-saver', '--scope', 'user')
    Invoke-Native claude @('plugin', 'update', 'ponytail@ponytail', '--scope', 'user')
}

function Install-Codex {
    param([string]$TokenEconomizer, [string]$TokenSaver)
    Invoke-Native codex @('plugin', 'marketplace', 'add', $TokenEconomizer)
    Invoke-Native codex @('plugin', 'add', 'tokeneconomizer@tokeneconomizer')
    Invoke-Native codex @('plugin', 'marketplace', 'add', 'DietrichGebert/ponytail')
    Invoke-Native codex @('plugin', 'add', 'ponytail@ponytail')
    Update-CodexInstructions -TokenSaver $TokenSaver
    Invoke-Native codex @('plugin', 'marketplace', 'upgrade')
    Invoke-Native codex @('plugin', 'marketplace', 'add', $TokenEconomizer)
}

try {
    if ($SkillsOnly -and $PluginsOnly) { throw '-SkillsOnly and -PluginsOnly cannot be combined' }
    if (-not $PluginsOnly) { Install-Skills }
    if (-not $SkillsOnly) {
        if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git is required to download upstream sources' }
        $haveClaude = [bool](Get-Command claude -ErrorAction SilentlyContinue)
        $haveCodex = [bool](Get-Command codex -ErrorAction SilentlyContinue)
        if (-not ($haveClaude -or $haveCodex)) { throw 'Install Claude Code or Codex CLI first; neither command was found' }
        $tokenEconomizer = Get-UpstreamCheckout -Name 'TokenEconomizer' -Url $TokenEconomizerUrl
        $tokenSaver = $null
        if ($haveCodex) { $tokenSaver = Get-UpstreamCheckout -Name 'token-saver' -Url $TokenSaverUrl }
        if ($haveClaude) { Install-Claude -TokenEconomizer $tokenEconomizer }
        else { Write-Host 'Claude Code not found; skipped its plugin installs and Token-Saver config.' }
        if ($haveCodex) { Install-Codex -TokenEconomizer $tokenEconomizer -TokenSaver $tokenSaver }
        else { Write-Host 'Codex CLI not found; skipped its plugin installs and wrapper instructions.' }
    }
}
catch {
    Write-Error "Setup failed: $_"
    exit 1
}
