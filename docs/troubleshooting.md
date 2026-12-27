# Troubleshooting on macOS

[Quick start](../README.md#quick-start) · [Guides and commands](README.md)

## Runisle is missing

Open a new Bash or zsh terminal after installation. To use the current terminal, run `~/.local/bin/runisle --help` and substitute `~/.local/bin/runisle` for `runisle` in other commands. For other shells, add `~/.local/bin` to your `PATH`.

## Docker won't start

Check Colima and the Docker context on your Mac.

```sh
colima status
docker --context colima info
```

If the default profile is stopped, run `colima start --runtime docker` and retry.

## Clone failed

Check your HTTPS URL, network connectivity and [token permissions](workspaces.md#private-repositories-and-pushing-changes). Put the URL before any options.

## Workspace name taken or missing

Use [`runisle list`](README.md#find-a-workspace) to find the name and status. Reopen a saved workspace with `runisle open NAME`. If it's running, exit the current session first. To create a separate copy, give it a different name with `--name`.

## Updates, rebuilding and working from source

The installed launcher checks GitHub's `main` branch before `new`, `open` and `rebuild`. A failed update stops the command before it touches the workspace. Check connectivity and retry. Help, listing and deletion skip the update check.

For a new Codex version, run `runisle rebuild` on your Mac, then exit and reopen existing sessions. If your launcher predates `rebuild`, rerun the [installer](../README.md#quick-start).

To try local source changes, run `./runisle rebuild` from your checkout and use `./runisle new` or `./runisle open NAME` from there.

### Upgrading from a version that opened Codex by default

`new` and `open` now start Bash. Use [`runisle open NAME --codex`](workspaces.md#use-codex-in-a-workspace) for the previous workflow. Existing workspaces and saved sign-ins carry over. Both session types have passwordless sudo inside the container.

## More help

See [VS Code connection issues](vscode.md#troubleshooting), [serial device troubleshooting](serial.md#troubleshooting) or [Remote pairing](remote.md#troubleshooting). If the problem persists, [report an issue](README.md#contributing).
