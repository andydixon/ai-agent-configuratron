#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/agent-token-economy"
UPSTREAM_DIR="$DATA_DIR/upstream"
TOKEN_ECONOMIZER_URL="https://github.com/microsoft/TokenEconomizer.git"
TOKEN_SAVER_URL="https://github.com/ppgranger/token-saver.git"
SKILL_MARKER=".managed-by-agent-token-economy"
BLOCK_START="<!-- agent-token-economy:start -->"
BLOCK_END="<!-- agent-token-economy:end -->"
DRY_RUN=0
SKILLS_ONLY=0
PLUGINS_ONLY=0

usage() {
  cat <<'EOF'
Usage: ./install.sh [--dry-run] [--skills-only | --plugins-only]

Without an option this installs or updates plugins and syncs SKILLS/*.md.
Re-run it to fast-forward upstream checkouts, refresh marketplaces/plugins,
and publish updated skills.
EOF
}

fail() {
  printf 'Setup failed: %s\n' "$*" >&2
  exit 1
}

run() {
  printf '+'
  printf ' %q' "$@"
  printf '\n'
  if (( DRY_RUN )); then
    return 0
  fi
  "$@"
}

normalise_git_url() {
  printf '%s' "${1%.git}"
}

checkout() {
  local name="$1" url="$2" target remote dirty
  target="$UPSTREAM_DIR/$name"
  if (( DRY_RUN )); then
    printf 'Would clone or fast-forward %s at %s\n' "$url" "$target"
    CHECKOUT_PATH="$target"
    return 0
  fi

  mkdir -p "$UPSTREAM_DIR"
  [[ ! -L "$target" ]] || fail "Refusing to update symlinked upstream checkout: $target"
  if [[ ! -e "$target" ]]; then
    run git clone --depth 1 --branch main "$url" "$target"
  else
    [[ -d "$target/.git" ]] || fail "Refusing to replace non-Git directory: $target"
    remote="$(git -C "$target" remote get-url origin)"
    [[ "$(normalise_git_url "$remote")" == "$(normalise_git_url "$url")" ]] || \
      fail "Unexpected origin in $target: $remote"
    dirty="$(git -C "$target" status --porcelain)"
    [[ -z "$dirty" ]] || fail "Upstream checkout has local changes; inspect it before updating: $target"
    run git -C "$target" pull --ff-only origin main
  fi
  CHECKOUT_PATH="$target"
}

validate_skill() {
  local file="$1" name
  name="$(basename "$file" .md)"
  [[ "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || \
    fail "Invalid skill filename (use lowercase words and hyphens): $(basename "$file")"
  [[ "$(head -n 1 "$file")" == '---' ]] || \
    fail "$file needs Agent Skills YAML frontmatter with name and description"
  awk 'NR > 1 && /^---$/ { found=1; exit } END { if (!found) exit 1 }' "$file" || \
    fail "$file has no closing YAML frontmatter delimiter"
  grep -Eq "^name:[[:space:]]+$name[[:space:]]*$" "$file" || \
    fail "$file must declare name: $name"
  grep -Eq '^description:[[:space:]]*[^[:space:]]' "$file" || \
    fail "$file must declare a non-empty description"
  awk 'BEGIN { body=0; active=0 } NR==1 { next } /^---$/ && !active { active=1; next } active && NF { body=1 } END { if (!body) exit 1 }' "$file" || \
    fail "$file has no skill instructions"
}

sync_skill() {
  local source="$1" name="$2" label="$3" target_root="$4"
  local target skill_file marker stamp backup_root backup suffix
  target="$target_root/$name"
  skill_file="$target/SKILL.md"
  marker="$target/$SKILL_MARKER"
  if (( DRY_RUN )); then
    printf 'Would install %s for %s in %s\n' "$name" "$label" "$target"
    return 0
  fi
  mkdir -p "$target_root"
  if [[ -e "$target" || -L "$target" ]]; then
    [[ ! -L "$target" ]] || fail "Refusing to write through symlinked skill directory: $target"
    if [[ -f "$marker" && ! -L "$marker" ]]; then
      [[ ! -L "$skill_file" ]] || rm -- "$skill_file"
      cp "$source" "$skill_file"
      return 0
    fi
    if [[ -f "$skill_file" && ! -L "$skill_file" ]] && cmp -s "$source" "$skill_file"; then
      : > "$marker"
      return 0
    fi
    stamp="$(date +%Y%m%d-%H%M%S)"
    backup_root="$DATA_DIR/skill-backups/$label"
    mkdir -p "$backup_root"
    backup="$backup_root/$name-$stamp"
    suffix=1
    while [[ -e "$backup" ]]; do
      backup="$backup_root/$name-$stamp-$suffix"
      ((suffix += 1))
    done
    mv "$target" "$backup"
    printf 'Backed up existing %s skill %s to %s\n' "$label" "$name" "$backup"
  fi
  mkdir -p "$target"
  cp "$source" "$skill_file"
  : > "$marker"
}

install_skills() {
  local source name
  local -a sources=()
  shopt -s nullglob
  for source in "$SCRIPT_DIR"/SKILLS/*.md; do
    [[ "$(basename "$source")" == 'README.md' ]] && continue
    sources+=("$source")
  done
  shopt -u nullglob
  ((${#sources[@]} > 0)) || fail 'No skills found in SKILLS/*.md'
  for source in "${sources[@]}"; do
    validate_skill "$source"
    name="$(basename "$source" .md)"
    sync_skill "$source" "$name" claude "$HOME/.claude/skills"
    sync_skill "$source" "$name" codex "$HOME/.agents/skills"
  done
  if (( DRY_RUN )); then
    printf 'User skills would be installed for Claude Code and Codex.\n'
  else
    printf 'User skills installed for Claude Code and Codex.\n'
  fi
}

codex_home() {
  printf '%s' "${CODEX_HOME:-$HOME/.codex}"
}

update_codex_instructions() {
  local token_saver="$1" wrapper wrapper_quoted target codexdir existing tmp block
  wrapper="$token_saver/scripts/wrap.py"
  printf -v wrapper_quoted '%q' "$wrapper"
  codexdir="$(codex_home)"
  target="$codexdir/AGENTS.md"
  [[ ! -e "$codexdir/AGENTS.override.md" ]] || target="$codexdir/AGENTS.override.md"
  block="$(cat <<EOF
$BLOCK_START
## Token-Saver output compression
For verbose, bounded, non-interactive test, lint, build, and Git inspection commands,
you may use: python3 $wrapper_quoted '<original command>'.
Keep the original command as one argument. Do not wrap interactive commands, exact
source reads, redirections, complex pipelines, or commands where full output is
needed for a safe decision. If a summary omits needed evidence, fetch that detail
directly. Keep Codex sandbox and approval rules in force.
$BLOCK_END
EOF
)"
  if (( DRY_RUN )); then
    printf 'Would update managed Token-Saver instructions in %s\n' "$target"
    return 0
  fi
  mkdir -p "$codexdir"
  existing=''
  [[ ! -f "$target" ]] || existing="$target"
  if [[ -n "$existing" ]]; then
    grep -Fq "$BLOCK_START" "$existing" && grep -Fq "$BLOCK_END" "$existing" || {
      if grep -Fq "$BLOCK_START" "$existing" || grep -Fq "$BLOCK_END" "$existing"; then
        fail "Unmatched Token-Saver instruction marker in $existing"
      fi
    }
  fi
  tmp="$(mktemp "$codexdir/.AGENTS.XXXXXX")"
  if [[ -n "$existing" ]]; then
    awk -v start="$BLOCK_START" -v end="$BLOCK_END" '
      $0 == start { inside=1; next }
      $0 == end && inside { inside=0; next }
      !inside { print }
    ' "$existing" > "$tmp"
    [[ ! -s "$tmp" ]] || printf '\n' >> "$tmp"
  fi
  printf '%s\n' "$block" >> "$tmp"
  mv -f "$tmp" "$target"
}

configure_token_saver() {
  local config="$HOME/.token-saver/config.json"
  if (( DRY_RUN )); then
    printf 'Would create balanced Token-Saver defaults if %s is missing\n' "$config"
    return 0
  fi
  if [[ ! -e "$config" ]]; then
    mkdir -p "$(dirname "$config")"
    (umask 077; cat > "$config" <<'EOF'
{
  "enabled": true,
  "min_input_length": 1,
  "min_compression_ratio": 0.0,
  "generic_truncate_threshold": 200,
  "debug": false
}
EOF
    )
  fi
}

install_claude() {
  local token_economizer="$1"
  run claude plugin marketplace add "$token_economizer" --scope user
  run claude plugin install tokeneconomizer@tokeneconomizer --scope user
  run claude plugin marketplace add ppgranger/token-saver --scope user
  run claude plugin install token-saver --scope user
  run claude plugin marketplace add DietrichGebert/ponytail --scope user
  run claude plugin install ponytail@ponytail --scope user
  configure_token_saver
  run claude plugin marketplace update
  run claude plugin update tokeneconomizer@tokeneconomizer --scope user
  run claude plugin update token-saver --scope user
  run claude plugin update ponytail@ponytail --scope user
}

install_codex() {
  local token_economizer="$1" token_saver="$2"
  run codex plugin marketplace add "$token_economizer"
  run codex plugin add tokeneconomizer@tokeneconomizer
  run codex plugin marketplace add DietrichGebert/ponytail
  run codex plugin add ponytail@ponytail
  update_codex_instructions "$token_saver"
  run codex plugin marketplace upgrade
  run codex plugin marketplace add "$token_economizer"
}

main() {
  local option have_claude=0 have_codex=0 token_economizer='' token_saver=''
  while (($#)); do
    case "$1" in
      --dry-run) DRY_RUN=1 ;;
      --skills-only) SKILLS_ONLY=1 ;;
      --plugins-only) PLUGINS_ONLY=1 ;;
      --help|-h) usage; return 0 ;;
      *) fail "Unknown option: $1" ;;
    esac
    shift
  done
  (( SKILLS_ONLY && PLUGINS_ONLY )) && fail '--skills-only and --plugins-only cannot be combined'
  (( PLUGINS_ONLY )) || install_skills
  if (( ! SKILLS_ONLY )); then
    command -v git >/dev/null 2>&1 || fail 'Git is required to download upstream sources'
    command -v claude >/dev/null 2>&1 && have_claude=1
    command -v codex >/dev/null 2>&1 && have_codex=1
    (( have_claude || have_codex )) || fail 'Install Claude Code or Codex CLI first; neither command was found'
    checkout TokenEconomizer "$TOKEN_ECONOMIZER_URL"
    token_economizer="$CHECKOUT_PATH"
    if (( have_codex )); then
      checkout token-saver "$TOKEN_SAVER_URL"
      token_saver="$CHECKOUT_PATH"
    fi
    if (( have_claude )); then
      install_claude "$token_economizer"
    else
      printf 'Claude Code not found; skipped its plugin installs and Token-Saver config.\n'
    fi
    if (( have_codex )); then
      install_codex "$token_economizer" "$token_saver"
    else
      printf 'Codex CLI not found; skipped its plugin installs and wrapper instructions.\n'
    fi
  fi
}

main "$@"
