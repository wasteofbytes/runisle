# Runisle

**Keep your projects. Start each session with a fresh Linux system.**

Runisle gives you a local Linux workspace on your Mac. Install a tool with `sudo`, try a new framework or let Codex work on a separate checkout. When you exit, Runisle removes the container. Your project files stay ready for next time.

[Get started](#get-started) · [VS Code](#keep-working-in-vs-code) · [Workflows](#work-your-way) · [What persists](#what-stays-and-what-disappears) · [Commands](#command-reference) · [Troubleshooting](#troubleshooting)

## See it in action

Try a Linux package without installing it on macOS. Here's a session from start to finish.

```console
mac$ runisle new --name playground
Workspace: playground
Reopen: runisle open playground

linux$ sudo apt update
linux$ sudo apt install -y tree
linux$ echo "Hello from Runisle" > hello.txt
linux$ tree --noreport
.
└── hello.txt
linux$ exit

mac$ runisle open playground
linux$ cat hello.txt
Hello from Runisle
linux$ command -v tree || echo "Fresh system"
Fresh system
```

The file lives in your workspace. The package lived in the previous container. Start with an empty directory, or give Runisle an HTTPS Git URL to start with a clone.

## What can you do with Runisle?

| When you want to… | Try this |
| --- | --- |
| Experiment with a new tool | Install a compiler or CLI in Linux and discard the installation on exit. |
| Keep side projects separate | Give each project its own files, dependencies and working directory. |
| Explore a repository | Clone it directly into a workspace, run its tests and inspect the results. |
| Compare two approaches | Open two named clones of the same repo in separate terminals. |
| Prototype from scratch | Start with `runisle new`. You can initialise Git later. |
| Keep your usual editor | Open the sandbox in VS Code on your Mac, edit files and run tests in the integrated Linux terminal. |
| Work with an AI agent | Start in Bash, reopen with Codex, then review the changes in VS Code. |
| Talk to hardware | Read a device log, interact with a serial console or program a compatible board. |

## Get started

You'll need **macOS**, the [Docker CLI](https://formulae.brew.sh/formula/docker) and [Colima](https://github.com/abiosoft/colima#installation). Colima runs Docker in a Linux VM on your Mac. With Homebrew, install both prerequisites using `brew install docker colima`.

**1. Install Runisle** in your Mac terminal.

```sh
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

Open a new Bash or zsh terminal to pick up the PATH change. To use the current terminal immediately, run `~/.local/bin/runisle` in place of `runisle`.

**2. Start a workspace.** No repository or Codex account is required.

```sh
runisle new
```

Runisle starts Colima if needed, builds the image and opens Bash in `/workspace/repo`. The first build downloads the bundled tools and can take a few minutes. Runisle prints a generated name and the exact command to reopen your workspace.

**3. Save a file and leave.** Run these commands inside Linux.

```sh
echo "Still here" > note.txt
exit
```

Back on your Mac, use the printed `runisle open` command. Run `cat note.txt` inside the new session to see your file again.

> **Upgrading from an earlier version?** Both `new` and `open` now start Bash by default. Use `runisle open NAME --codex` for the previous Codex workflow. Existing workspaces and saved sign-ins carry over. Both session types now have passwordless sudo inside the container.

## Keep working in VS Code

**Your editor stays on your Mac. Your development environment runs in Runisle.**

Keep your familiar VS Code window, keyboard shortcuts and theme. Open files in Explorer, review diffs in Source Control and run tests in the integrated terminal. VS Code and Runisle work on the same files, so there's nothing to copy or sync.

### Connect to your workspace

1. On your Mac, install [VS Code](https://code.visualstudio.com/) and the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers). Configure VS Code to use the `colima` Docker context.

   Runisle looks for `code` on your PATH first, then checks for `Visual Studio Code.app` in `/Applications` and `~/Applications`, in that order. If you installed VS Code elsewhere, [add `code` to your PATH](https://code.visualstudio.com/docs/setup/mac#_launch-vs-code-from-the-command-line).

2. If you're still in the quickstart shell, type `exit`. Back on your Mac, add `--vscode` to the reopen command Runisle printed. Replace `playground` below with your generated workspace name.

   ```sh
   runisle open playground --vscode
   ```

3. Keep that Mac terminal session running. Runisle opens a new VS Code window at `/workspace/repo`. Check the lower-left corner for the container connection. Exiting Runisle disconnects the editor.

[![VS Code status bar showing a connection to Microsoft's Node.js sample container](https://code.visualstudio.com/assets/docs/devcontainers/tutorial/connected.png)](https://code.visualstudio.com/docs/devcontainers/tutorial)

### Try an edit without leaving VS Code

Open `note.txt` in Explorer, add a line and save. Choose **Terminal → New Terminal** in the attached window and run these commands.

```sh
pwd
cat note.txt
```

You'll see `/workspace/repo` and your updated text. This terminal runs inside Linux, so you can use the tools installed in the sandbox directly from VS Code.

[![VS Code integrated terminal showing Node.js and npm versions inside a sample container](https://code.visualstudio.com/assets/docs/devcontainers/tutorial/version-check-updated.png)](https://code.visualstudio.com/docs/devcontainers/tutorial)

*Both screenshots come from [Microsoft's Dev Containers tutorial](https://code.visualstudio.com/docs/devcontainers/tutorial). They show its sample project. Your container name, path and tool versions will differ.*

For IntelliSense and debugging, VS Code may prompt you to install language extensions in the container. If the window doesn't connect automatically, [attach to the running container](https://code.visualstudio.com/docs/devcontainers/attach-container) in the `colima` context and open `/workspace/repo`.

To start a new workspace in VS Code, run `runisle new --vscode` on your Mac. To work alongside Codex, exit the current session and reopen with `runisle open playground --vscode --codex`, substituting your workspace name. Codex runs in the original terminal while you review its edits in VS Code.

## How it works

```text
Mac
├── Runisle CLI
├── VS Code (optional) ───────────────┐
├── Serial gateway (optional) ────────┤
└── Colima Linux VM                  │
    └── Docker                       │
        └── Fresh container ◀────────┘
            ├── Bash or Codex
            ├── /workspace          → persistent volume for this project
            └── /home/node/.codex   → shared volume only with --codex
```

Each workspace has a name. Each session gets a new container built from the same Debian-based image with Git, Node.js, Python, ripgrep, Codex and serial tools included. You can run different workspaces at the same time. Exit the current session before reopening the same workspace.

## Work your way

### Start with a Git repository

Clone a public repo directly into its own volume. Run these commands on your Mac.

```sh
runisle new https://github.com/wasteofbytes/runisle.git
```

The workspace takes its name from the repository. To try another approach in parallel, create a second clone in a different terminal.

```sh
runisle new https://github.com/wasteofbytes/runisle.git --name experiment
```

Each clone has its own branches, changes and project dependencies. Reopening preserves your working tree without pulling from the remote. Use Git to fetch updates, review changes and push commits.

<details>
<summary>Private repositories and pushing changes</summary>

Use an HTTPS URL in the form `https://USERNAME:TOKEN@HOST/OWNER/REPO.git`. URL-encode special characters. Prefer a repository-scoped token with only the permissions you need. A token entered literally may appear in shell history and command arguments may be visible to local processes.

Runisle removes credentials from the remote URL and stores them in plaintext in `/workspace/.git-credential` with file mode `0600`. Processes in the workspace can read them.

Before pushing, check `git status` and `git diff`. If needed, set `git config user.name` and `git config user.email` inside the repository. Commit the changes you want to keep and push your branch to a remote you can write to.

</details>

### Keep project dependencies between sessions

Install dependencies under `/workspace/repo`. For example, create a Python virtual environment inside the project.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
```

Next time, run `source .venv/bin/activate` again. Project-local `node_modules` works the same way. If a dependency needs extra system libraries, install those again in the fresh container.

### Bring in Codex

Start Codex in a new, empty workspace with `runisle new --codex`. To work on the existing clone instead, run the following command on your Mac.

```sh
runisle open experiment --codex
```

Follow the device sign-in prompt on first use. Try asking Codex to run the test suite and explain any failures. Use `/exit` to leave, then `runisle open experiment` to inspect the same files in Bash.

### Connect a serial device

The optional **RFC 2217 serial gateway** lets compatible tools in Linux exchange data with a USB-to-UART adapter or Espressif USB Serial/JTAG device attached to your Mac. Use it for device logs, interactive consoles and serial development.

On your Mac, install Python 3.10 or later, find the adapter and substitute its path below.

```sh
ls /dev/cu.*
runisle new --name bench --serial /dev/cu.usbserial-0001
```

Inside the Runisle shell, open the bundled pySerial terminal. Match the baud rate to your device.

```sh
python -m serial.tools.miniterm "$RUNISLE_SERIAL_URL" 115200
```

Press **Ctrl+]** to close the terminal. Other RFC 2217 clients can use the session URL too. For example, with an ESP32 connected through a USB-to-UART adapter, read its flash ID using the bundled esptool.

```sh
esptool --port "$RUNISLE_SERIAL_URL" flash-id
```

#### ESP32 native USB Serial/JTAG

On the Mac, identify the interface by USB vendor and product ID. Both sockets on a development board can appear as `cu.usbmodem*`. With pySerial installed, run the following command and choose the entry marked `303A:1001`.

```sh
python3 -m serial.tools.list_ports -v '303A:1001'
runisle open bench --serial /dev/cu.usbmodem2101
```

Substitute the path from your Mac. Runisle prints a USB Serial/JTAG notice when it detects the interface. In the workspace, tell esptool to use the USB reset sequence because the remote URL hides the device identity.

```sh
esptool --port "$RUNISLE_SERIAL_URL" --before usb-reset flash-id
```

This check resets the board and reads the flash ID without writing firmware. Close any monitor first.

<details>
<summary>Gateway setup and compatibility</summary>

- The Mac helper reuses compatible pySerial and esptool packages or installs them in a private Python environment under `~/.local/share/runisle`.
- The gateway listens on the Mac's loopback interface and serves one client at a time. It stops with the session. Reconnect an unplugged adapter at the same path and restart your serial client.
- Runisle sets `RUNISLE_SERIAL_URL` in the launched Bash or Codex process and its children. Separate VS Code terminals do not inherit it automatically.
- The gateway forwards a serial port. It does not expose arbitrary USB devices. For Espressif USB Serial/JTAG (`303A:1001`), the gateway forwards DTR and RTS changes and acknowledges them. Other ports retain Espressif’s USB-to-UART reset handling. Opening a connection can reset the board.

</details>

## What stays and what disappears?

| Data | After you exit |
| --- | --- |
| Files under `/workspace`, including Git history, uncommitted edits and project-local dependencies | Stay in the named workspace |
| Git credentials supplied when cloning | Stay in that workspace |
| Codex home mounted by `--codex`, including settings and authentication | Shared across Codex-enabled sessions |
| Packages installed with `apt`, global tools outside the volumes and other changes to the container filesystem | Discarded |
| Running processes, editor attachment and serial connection | Stop or disconnect |

### Workspace boundaries

Runisle mounts the workspace volume and, with `--codex`, a shared writable Codex home. Your Mac home directory, local checkout and Docker socket are outside these mounts.

Sessions start as a non-root user with network access and **passwordless sudo inside the container**. Codex runs with `danger-full-access` and approvals set to `on-request`. Commands can modify mounted files, read available credentials and communicate over the network. Only run code you trust with those permissions.

## Command reference

Run these commands from an interactive Mac terminal.

| Command | Action |
| --- | --- |
| `runisle new [HTTPS_URL] [--name NAME]` | Create an empty workspace or clone a repo. |
| `runisle open NAME` | Start a fresh session with existing files. |
| `runisle rebuild` | Rebuild the shared image without cache and show the installed Codex version. |
| `runisle delete NAME` | Confirm deletion of one workspace. |
| `runisle delete --all` | Review and confirm deletion of all your Runisle workspaces in Colima. |
| `runisle --help` | Show syntax and options. |

Combine these options on `new` or `open`. They apply to the current session only.

| Option | Effect |
| --- | --- |
| `--codex` | Launch Codex instead of Bash and mount its shared home. |
| `--vscode` | Attach VS Code to the workspace. |
| `--serial DEVICE` | Connect one Mac serial port through the gateway. |

Names accept lowercase letters, digits and internal hyphens. When cloning, put the URL before the options.

**Deletion is permanent.** Press Enter to cancel or type `y` to confirm. Confirmation closes affected containers and removes their workspace volumes, including unpushed commits. Remote repositories and the shared Codex home survive.

## Troubleshooting

<details>
<summary>Runisle is missing or Docker won't start</summary>

Open a new terminal or run `~/.local/bin/runisle --help`. For shells other than Bash or zsh, add `~/.local/bin` to PATH.

Check `colima status` and `docker --context colima info`. If the default profile is stopped, run `colima start --runtime docker`.

</details>

<details>
<summary>Updates, rebuilding and working from source</summary>

The installed launcher checks GitHub's `main` branch before `new`, `open` and `rebuild`. A failed update stops the command before it touches the workspace. Check connectivity and retry. Help and deletion skip the update check.

For a new Codex version, run `runisle rebuild` on your Mac, then exit and reopen existing sessions. If your launcher predates `rebuild`, rerun the installer once.

To try local source changes, run `./runisle rebuild` from your checkout and use `./runisle new` or `./runisle open NAME` from there.

</details>

<details>
<summary>Clone failed, workspace name taken or workspace missing</summary>

Check the HTTPS URL, network connectivity and token permissions. If a name is taken, use `runisle open NAME` or create a separate copy with `--name`. To find a forgotten name, list your workspace volumes in the default Colima profile.

```sh
docker --context colima volume ls -q --filter "label=io.runisle.owner=$(id -u)" --filter label=io.runisle.workspace
```

Remove the `runisle-<uid>-` prefix from the volume name when reopening.

</details>

## Contributing

Found a bug or have a workflow Runisle could support? [Open an issue](https://github.com/wasteofbytes/runisle/issues) with the command you tried, the result and what you expected. Remove credentials before sharing logs.

[MIT license](LICENSE)
