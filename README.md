# Runisle

**Work on your project with Codex in a local sandbox on your Mac.** Give Runisle a Git URL and it opens Codex in a container with its own checkout. You and Codex can edit files, install project dependencies, and run tests there. Close the session when you’re done. Your workspace keeps the changes, and your Mac’s checkout stays separate.

## Try it on a public repo

**1. Install Runisle on your Mac.** You’ll need the Docker CLI and Colima, which runs Docker in a Linux VM on your Mac. If you use Homebrew, install both with `brew install docker colima`. [Docker CLI package](https://formulae.brew.sh/formula/docker) · [Colima setup](https://github.com/abiosoft/colima#installation)

```sh
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

Open a new Bash or zsh terminal to pick up the installer’s PATH change. To use the current terminal immediately, invoke `~/.local/bin/runisle`.

**2. Open your first sandbox.** Try Runisle’s own public repo. You can do the whole walkthrough without a Git token.

```sh
runisle new https://github.com/wasteofbytes/runisle.git
```

Runisle starts Colima if needed, builds the image with Codex installed, and clones the repo. Allow time for the first build. Follow the device sign-in prompt if this is your first session. When Codex opens, try this:

> Add a line to the end of README.md that says “Hello from the sandbox.” Leave it uncommitted and show me the diff.

**3. Pick up where you left off.** Exit Codex with `/exit`. Back in your Mac terminal, reopen the workspace by its name, taken from the repo URL:

```sh
runisle open runisle
```

Ask Codex to run `git diff`. You should see your line again. This is a fresh Codex session with the same working tree and sign-in.

## What lives in the sandbox?

Codex runs as a non-root user with full access to its container environment and network access. Runisle mounts a workspace and a Codex home. Your Mac home directory, host checkout, and Docker socket are outside those mounts. Processes in the container can read the credentials you give the workspace and use the shared Codex home.

| What | Where | When you exit Codex |
| --- | --- | --- |
| Source, branches, uncommitted edits, and project-local dependencies | `/workspace/repo`, in a volume for this workspace | Available on the next open |
| Codex sign-in and settings | `/home/node/.codex`, in a volume shared across your Runisle workspaces | Available in other sessions |
| Container filesystem outside the mounted volumes | The current container | Removed with the container |

## Work on your own project

**Create a workspace.** Use the HTTPS clone URL for your repo. Set a name when you want a second checkout of the same repo, for example to try a change in isolation:

```sh
runisle new https://github.com/OWNER/REPO.git --name experiment
```

**Work with a private repo.** Supply a repository-scoped Git credential in the HTTPS URL. The URL format is `https://USERNAME:TOKEN@HOST/OWNER/REPO.git`. URL-encode special characters in the username or token. A literal token entered at the prompt can end up in shell history, and command arguments can be visible to local processes. Runisle strips credentials from the Git remote and stores them in the workspace volume for subsequent Git operations. Choose permissions appropriate to the task, including write access only if you intend to push.

**Review and share a change.** Ask Codex to run `git status` and `git diff`, or inspect the changes yourself in VS Code. For a repo you can write to, create a branch, commit the files you reviewed, and push the branch to `origin`. If Git needs an author identity, set `git config user.name` and `git config user.email` with your values inside the repo. You can exit and reopen the workspace before committing or pushing.

### Edit alongside Codex in VS Code

Install the VS Code `code` shell command and the Dev Containers extension, and configure VS Code to use the `colima` Docker context. Then open the workspace with:

```sh
runisle open experiment --vscode
```

VS Code attaches to `/workspace/repo`. Edits in the editor and terminal affect the same files. Keep the Codex session open while you work. Exiting it disconnects the editor. You can also pass `--vscode` to `new`. [VS Code container attachment guide](https://code.visualstudio.com/docs/devcontainers/attach-container)

### Connect an ESP32 over USB-to-UART

Install Python 3.10 or later on your Mac. The first time you use `--serial`, Runisle reuses compatible host packages if available. Otherwise it downloads pySerial and esptool into a private Python environment under `~/.local/share/runisle` and reuses it on later runs. On your Mac, use `ls /dev/cu.*` to find the adapter, then pass its device path when you create or open a workspace:

```sh
runisle open experiment --serial /dev/cu.usbserial-0001
```

Inside the workspace, run `runisle-serial status` to see the configured gateway without opening the adapter. Run `runisle-serial monitor` for the serial console at 115200 baud. Use `--baud RATE` to match another console speed and Ctrl+] to exit.

Codex and attached VS Code terminals inherit the port. Run `esptool flash-id` to identify the chip, or use your project's `pio run -t upload` to upload firmware. For a PlatformIO monitor, pass the endpoint explicitly with `pio device monitor --port "$RUNISLE_SERIAL_URL" --baud 115200`. PlatformIO’s device list enumerates local ports. Use `runisle-serial status` for the forwarded adapter.

Open one client at a time. If esptool reports a framing error at a higher speed, retry a read at 115200 baud, for example `esptool --baud 115200 flash-id`. After unplugging the adapter, reconnect it at the same device path and rerun your command. The gateway supports USB-to-UART adapters.

## Manage workspaces

| Command | What it does |
| --- | --- |
| `runisle new HTTPS_URL [--name NAME]` | Clone a repo into a new workspace and open Codex. |
| `runisle open NAME` | Open Codex in an existing workspace. |
| `runisle rebuild` | Pull the base image, rebuild without Docker’s layer cache, and print the installed Codex version. |
| `runisle delete NAME` | Confirm and permanently remove a workspace, including its local changes and unpushed commits. |
| `runisle delete --all` | List all your Runisle workspaces in Colima and ask for confirmation before deleting them. |
| `runisle --help` | Show command syntax and options. |

Both `new` and `open` accept `--vscode` and `--serial DEVICE`. The installed launcher checks GitHub for the latest commit on Runisle’s `main` branch before `new`, `open`, and `rebuild`. It downloads the package when needed. An update failure stops the launch before Runisle touches the workspace. Help and deletion use the installed package offline.

When Codex prompts for an upgrade, run `runisle rebuild` from your Mac terminal to install the latest stable Codex in the shared image. Exit and reopen any running workspace with `runisle open NAME` to use the new version with your existing files and sign-in. To build from local Runisle changes, run `./runisle rebuild` from that checkout and reopen with `./runisle open NAME`.

If your installation predates `rebuild`, rerun the installer above once to update the launcher. Opening an existing workspace with the old launcher also downloads the package containing the new command, but that launcher only checks for updates on `new` and `open`.

Deletion lists the affected workspaces. Press Enter to cancel or type `y` to confirm. Confirming also closes any running container for those workspaces. Their Git remotes and your shared Codex sign-in survive deletion.

## Troubleshooting

| If you see | Try this |
| --- | --- |
| `runisle: command not found` | Open a new terminal or run `~/.local/bin/runisle --help`. For shells other than Bash or zsh, add `~/.local/bin` to PATH. |
| A Docker or Colima startup error | Run `colima status`, then `docker --context colima info`. If the default profile is stopped, start it with `colima start --runtime docker`. |
| An error checking or downloading an update | Check connectivity to GitHub and retry the same command. Your saved workspace is still available for the next launch. |
| `clone failed` | Verify the HTTPS clone URL, network connectivity, and, for private repos, the token’s read access. |
| A workspace name is taken or missing | Use `open NAME` for an existing workspace. For another checkout, use `new` with a distinct `--name`. Names accept lowercase letters, digits, and internal hyphens. |

Found a problem or have a workflow Runisle could support? [Open an issue](https://github.com/wasteofbytes/runisle/issues) · [MIT license](LICENSE)
