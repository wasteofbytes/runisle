# Open a workspace in VS Code

[Quick start](../README.md#quick-start) · [Guides and commands](README.md)

Edit files with VS Code on your Mac and run tests in its integrated Linux terminal. Both use the same files in `/workspace/repo`.

## Connect to your workspace

1. Install [VS Code](https://code.visualstudio.com/) and the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) on your Mac. Runisle includes the `colima` Docker context in the VS Code link and leaves your default Docker context unchanged.
2. If you're still in the quick start shell, type `exit`. Back on your Mac, reopen the workspace with `--vscode`.

   ```sh
   runisle open playground --vscode
   ```

3. Keep that Mac terminal session running. Runisle opens a new VS Code window at `/workspace/repo`. Check the lower-left corner for the container connection. Exiting Runisle disconnects the editor.

For a different workspace, replace `playground` with its [name](README.md#find-a-workspace). To create a new workspace in VS Code, run `runisle new --vscode`.

## Check your connection

Open `note.txt` from the quick start in Explorer, add a line and save. If you started a new workspace, create the file first. Choose **Terminal → New Terminal** in the attached window and run these commands.

```sh
pwd
cat note.txt
```

You'll see `/workspace/repo` and your updated text. For IntelliSense and debugging, VS Code may prompt you to install language extensions in the container.

## Work alongside Codex

Review [Codex permissions](workspaces.md#use-codex-in-a-workspace), then exit the current session. On your Mac, reopen the workspace with both options.

```sh
runisle open playground --vscode --codex
```

Codex runs in the original terminal. Open the changed files in Explorer, or use Source Control to review diffs in a Git checkout.

## Troubleshooting

- **Runisle can't find VS Code.** Runisle looks for `code` on your `PATH`, then for `Visual Studio Code.app` in `/Applications` and `~/Applications`, in that order. If you installed it elsewhere, [add `code` to your PATH](https://code.visualstudio.com/docs/setup/mac#_launch-vs-code-from-the-command-line).
- **VS Code says the container no longer exists.** Keep the Runisle session open. In a second Mac terminal, run `docker --context colima ps --format '{{.Names}}'`. If the name is missing, check the original terminal for errors and reopen the workspace after the session ends. If the name is listed, close the failed remote window and [attach to the running container](https://code.visualstudio.com/docs/devcontainers/attach-container) in the `colima` context. Open `/workspace/repo`. For screenshots of the connection indicator and terminal, see [Microsoft's Dev Containers tutorial](https://code.visualstudio.com/docs/devcontainers/tutorial).
