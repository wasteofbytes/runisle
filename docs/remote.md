# Run Codex on a dedicated Ubuntu VM

[Guides and commands](README.md) · [Local Codex on macOS](workspaces.md#use-codex-in-a-workspace)

Runisle Remote lets you control Codex from ChatGPT mobile while your Mac is off. Codex runs directly on an always-on Ubuntu 24.04 LTS VM. Projects, installed software, settings and credentials persist on the host. You can use normal Linux paths anywhere on the VM. Docker and Colima are unnecessary.

This experimental workflow depends on [Codex Remote](https://github.com/openai/codex/blob/main/codex-rs/app-server-daemon/README.md) and manual pairing support on your account. Verify pairing before adding GitHub or deployment credentials.

> [!WARNING]
> **Use a dedicated personal VM.** The `runisle` account has passwordless sudo. Codex defaults to full access with approvals disabled. It can read every secret on the VM, change system services and use connected accounts. A repository, dependency or prompt can influence what it does. Keep unrelated data off the host and enforce deployment restrictions on each destination. The Mac workflow's container isolation and automatic cleanup do not apply here.

## Set up and pair

Connect over SSH as an administrator with sudo, curl, Python 3 and systemd. The VM needs outbound internet access. Runisle opens no extra inbound port.

```sh
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | bash -s -- --remote
~/.local/bin/runisle remote setup
```

The installer downloads the published `main` branch. Open a new login shell to use `runisle` by name. From a source checkout, use `./runisle remote setup` instead.

1. Review the access warning and type `FULL ACCESS` to proceed. Setup creates a dedicated Linux user and installs Git, GitHub CLI, the SSH client and Codex. It pins the daemon to the installed CLI and refuses to adopt an unrelated existing `runisle` account.
2. Follow the device sign-in instructions with your ChatGPT account. Keep sign-in and pairing codes private.
3. In ChatGPT mobile, open Codex Remote with the same account. Choose manual pairing and enter the short-lived code printed by setup. To request a new code, use `runisle remote pair`.

## Verify the connection

Select the VM and `/home/runisle/projects` on your phone. Disconnect SSH and turn off your laptop. Ask Codex to run `hostname`, `id -un` and `sudo -n true`. Confirm the expected VM, the user `runisle` and successful sudo. Check the client's permission settings if it requests approval.

Start a task that writes a file after a short delay. Disconnect the phone and return to check the file. Reboot the VM when idle and confirm it reconnects with the file intact. Rebooting can interrupt commands. Runisle never automatically replays them.

## Connect GitHub and deployment targets

Both steps are optional. Run the commands you need from your administrator's SSH session.

### GitHub

```sh
runisle remote github setup
```

Setup checks the account, offers browser login if needed and configures Git over HTTPS for the service user. On a headless VM, GitHub CLI may store its token in plaintext under `~runisle/.config/gh`. Use a GitHub identity with only the required repository access. Set a Git author name and email for your checkout before committing.

Try a private test repository first. Ask Codex to clone it under `~/projects`, make a small change, run the tests, push a branch and open a pull request.

### SSH deployment target

```sh
runisle remote ssh setup staging
```

1. Provide a hostname or IPv4 address and a deployment user for port 22. Setup creates a separate passphrase-free Ed25519 key per alias and reuses it on retries. Choose a new alias if the destination changes.
2. Install **only the displayed public key** in that user's `authorized_keys` on the target.
3. Compare the host fingerprint with a trusted source, such as the target VM console, before accepting it. The connection test runs `true`.

The service account can now run `ssh staging`. The destination determines which deployment commands are permitted. Test the project's deployment script against `staging` and check its health endpoint.

## Manage Remote

Run setup, updates and restarts when idle. Use `runisle remote --help` for syntax.

| Command | Effect |
| --- | --- |
| `runisle remote status` | Check local service state, ChatGPT sign-in and CLI/daemon versions. A live mobile session confirms actual connectivity. |
| `runisle remote logs` | Show the last 100 systemd journal entries. Review before sharing. |
| `runisle remote pair` | Request another temporary pairing code. |
| `runisle remote stop` | Stop Remote and disable startup at boot. |
| `runisle remote start` | Enable startup at boot and start Remote. |
| `runisle remote restart` | Restart the service without changing boot settings. |
| `runisle remote update` | Update the installed Runisle package and Codex CLI, pin the daemon again and restore the prior running state. In a checkout, update the source separately. |
| `runisle remote setup` | Repair setup, check login, enable and restart the service, and pair again. |
| `runisle remote uninstall` | Disable and remove the service and its sudo rule. Keep the account, UID record, projects, credentials and installed software. |

## Troubleshooting

If login fails, retry setup. If pairing fails, check `runisle remote status`, `runisle remote logs`, outbound connectivity, the VM clock and your account's Remote availability.

If the phone has no manual pairing option or the host remains unavailable, stop Remote and record the CLI version and redacted error before adding any credentials. The CLI's remote-control interface is experimental.

## Retire a VM

Stopping Remote leaves the sudo grant in place. Uninstall removes that grant, but cannot undo other administrator changes or revoke external credentials. Revoke connected sessions, GitHub access and target SSH keys separately.
