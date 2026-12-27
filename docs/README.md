# Runisle guides and commands

[Quick start on macOS](../README.md#quick-start) · [Command reference](#command-reference) · [Troubleshooting](troubleshooting.md)

## Guides

- [Clone a Git repository](workspaces.md#start-with-a-git-repository) or [compare two changes side by side](workspaces.md#compare-two-approaches).
- [Keep project dependencies between sessions](workspaces.md#keep-project-dependencies-between-sessions) and [see what resets on exit](workspaces.md#what-stays-and-what-disappears).
- [Edit files and run tests in VS Code](vscode.md).
- [Use Codex in a local workspace](workspaces.md#use-codex-in-a-workspace) and review its changes in Bash.
- [Connect a USB serial device](serial.md) to read logs or upload firmware.
- [Run Codex on a dedicated Ubuntu VM](remote.md) and connect from ChatGPT mobile. This experimental setup runs directly on the VM.
- [Update Runisle or work from source](troubleshooting.md#updates-rebuilding-and-working-from-source).

## Command reference

Run these commands in a terminal on your Mac. For the Ubuntu service, see [Remote commands](remote.md#manage-remote).

| Command | Action |
| --- | --- |
| `runisle new [HTTPS_URL] [--name NAME]` | Create an empty workspace or clone a repository. |
| `runisle open NAME` | Start a fresh session with the workspace's saved files. |
| `runisle list` | Show local workspaces and their [status](#find-a-workspace). |
| `runisle rebuild` | Rebuild the shared image without cache and print the installed Codex version. |
| `runisle delete NAME` | Review and confirm [deletion](#delete-a-workspace) of one workspace. |
| `runisle delete --all` | Review and confirm deletion of all your Runisle workspaces in Colima. |
| `runisle --help` | Show syntax and options. |

Use lowercase letters, digits and internal hyphens in names. Put the HTTPS URL before any options. Without `--name`, Runisle takes the name from the repository or generates one for an empty workspace. It prints the exact command to reopen it.

### Session options

`new` and `open` start Bash by default. You can combine these options for the current session.

| Option | Effect |
| --- | --- |
| [`--codex`](workspaces.md#use-codex-in-a-workspace) | Start Codex and mount its shared home. |
| [`--vscode`](vscode.md) | Open the workspace in VS Code on your Mac. |
| [`--serial [DEVICE]`](serial.md) | Choose a USB serial device or supply its Mac port. |

See [serial commands](serial.md#manage-a-running-connection) to attach or switch devices during a session.

### Find a workspace

```console
mac$ runisle list
NAME        STATUS
api         running
my-project  saved
web         saved
```

`running` means a container is active. Exit that session before reopening the same workspace. For a `saved` workspace, run `runisle open NAME`. If Docker reports another state, such as `paused` or `exited`, Runisle shows that state.

The list includes only your local Runisle workspaces in Colima, sorted by name. It starts Colima if needed, works in a pipe and prints `No workspaces found.` when empty.

### Delete a workspace

**Deletion is permanent.** Push any commits you want to keep and copy out other files first. For example, to remove the [quick start](../README.md#quick-start) workspace, exit the session and run this on your Mac.

```sh
runisle delete playground
```

Check the names shown. Press Enter to cancel or type `y` to confirm. Runisle closes the affected containers and removes their workspace volumes, including unpushed commits. Remote repositories and the shared Codex home survive.

## Contributing

[Open an issue](https://github.com/wasteofbytes/runisle/issues) to report a bug or suggest a workflow. Include the command, what happened and what you expected. Remove credentials before sharing logs.
