---
name: systemaudit
description: Audit the current machine for security issues and guide the user through hardening it. Use for a local macOS, Linux, or Windows host review. Collect read-only evidence first and ask before applying changes.
---

# System audit

Audit the machine the user asked about. Start with read-only checks. Identify the OS and version, whether the session is local or remote, and any limits on host access. If the tools can see only a container, VM, WSL distribution, or remote runner, confirm that it is the intended target before reporting or changing its state. Respect controls on work or school devices and refer managed settings to the administrator.

## Read-only collection

- Prefer built-in tools and settings. Check the arguments for the installed version before using an unfamiliar command. Query only the fields needed for the finding. Read existing state without installing tools, refreshing package metadata, starting services, scanning other machines, or attempting exploitation.
- Use ordinary privileges where sufficient. On macOS and Linux, use `sudo -n --` without a separate approval prompt when a specific read-only check needs elevation. Run a trusted system executable with explicit arguments. If authentication is required or access is denied, record the check as unavailable and continue. Never request a password in chat, alter `sudo` policy, or open an elevated shell. On Windows, use read-only queries available to the current session and record checks that require administrator access.
- Prefer status, effective settings, ownership, permissions, and counts to raw files or logs. Do not collect passwords, hashes, private keys, recovery keys, tokens, environment dumps, or unrelated personal data. Redact identifiers and secrets from reports. Use public OS and package identifiers for vendor lookups and keep machine-specific evidence local.

## What to check

- **Updates and support.** Check the OS version, available patch evidence, and automatic update settings. Use current vendor advisories for support or patch claims. Record when the local update data is stale or incomplete.
- **Network and remote access.** Check the active firewall policy, local listening sockets, and enabled remote login, remote management, and sharing services. Identify the service and bind address where possible. Distinguish listening locally from reachability through the firewall, a VPN, or a router.
- **Accounts and access.** Check administrator membership, applicable sign-in and screen lock settings, and permissions on relevant configuration files. Ask before treating an unfamiliar account or service as unnecessary.
- **Protection and recovery.** Check system volume encryption, platform protections, backup freshness, and the availability of a recovery path. Check status without reading key material. Use the controls appropriate to the host.
- **Services and startup.** Inspect relevant services, startup entries, scheduled tasks, and their ownership. Review targeted logs only when needed to clarify a finding. If evidence suggests compromise, report it and pause routine changes to preserve evidence.

Choose checks for the actual platform. Useful starting points include `sw_vers`, `fdesetup status`, and `csrutil status` on macOS, `ss -lntup` and the active firewall manager's status query on Linux, and `Get-NetFirewallProfile` and selected `Get-BitLockerVolume` status fields on Windows. Use supported alternatives where tools or controls are absent.

## Review and harden with the user

1. Present the findings with priority, evidence, practical impact, and a proposed fix. Distinguish confirmed issues, items that need context, and checks that could not run. Offer the user a short list of changes to approve, starting with the most useful and reversible.
2. Before making a change, state the exact commands or settings, likely disruption, how you will verify success, and how to undo the change. Ask for explicit approval for each change or a clearly scoped batch. Get approval before any `sudo` command that makes a change and before any administrator change in an already elevated session. Starting the audit authorises collection only.
3. For changes to firewall rules, remote access, authentication, encryption, or boot settings, confirm a working recovery path first. Keep the current remote session open when checking a new connection. Defer changes that could lock the user out if no independent recovery path exists. Confirm any reboot separately.
4. Apply only the approved change. Preserve the prior state as appropriate and keep any backup protected. If privileged authentication is needed, have the user enter it through the OS prompt or run the exact approved command in their own terminal. If a command fails, inspect the resulting state before retrying. Ask again if the plan needs to change.
5. Repeat the relevant read-only checks and verify that necessary access still works. Report what changed, what you verified, and what remains open. If a result cannot be verified, say so explicitly. Continue with the next approved change or stop when the user is done.

References for platform checks include the [sudo manual](https://manpages.ubuntu.com/manpages/noble/man8/sudo.8.html), [Apple firewall guidance](https://support.apple.com/guide/security/firewall-security-in-macos-seca0e83763f/web), [Ubuntu security guidance](https://documentation.ubuntu.com/security/), and [Microsoft BitLocker documentation](https://learn.microsoft.com/powershell/module/bitlocker/get-bitlockervolume).
