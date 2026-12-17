# Runisle

**Keep your projects. Start each session with a fresh Linux system.**

Runisle gives you a local Linux workspace on your Mac. Install a tool with `sudo`, try a new framework or let Codex work on a separate checkout. When you exit, Runisle removes the container. Your project files stay ready for next time.

[Get started](#get-started) · [Ubuntu VM](#runisle-remote-on-ubuntu) · [VS Code](#keep-working-in-vs-code) · [Workflows](#work-your-way) · [What persists](#what-stays-and-what-disappears) · [Commands](#command-reference) · [Troubleshooting](#troubleshooting)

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

## Runisle Remote on Ubuntu

Run Codex directly on an always-on Ubuntu 24.04 LTS VM and control it from ChatGPT mobile. Your Mac can be off. This experimental workflow depends on [Codex Remote](https://github.com/openai/codex/blob/main/codex-rs/app-server-daemon/README.md) and account support for manual pairing. Verify pairing before adding GitHub or deployment credentials.

**Use a dedicated personal VM.** The `runisle` account has passwordless sudo. Codex defaults to full access with approvals disabled. It can read every secret on this VM, change system services and use any connected accounts. A repository, dependency or prompt can influence what it does. Keep unrelated data off the host and enforce deployment restrictions on each destination. The container isolation and automatic cleanup described elsewhere in this guide apply only to the Mac workflow.

### Set up and pair

Start with an SSH session as an administrator with sudo, curl, Python 3 and systemd. The VM needs outbound internet access. Runisle opens no extra inbound port.

```sh
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | bash -s -- --remote
~/.local/bin/runisle remote setup
```

From a source checkout, use `./runisle remote setup` instead. The installer downloads the published main branch. Open a new login shell to pick up `runisle` on PATH.

1. Review the access warning and type `FULL ACCESS`. Setup creates a dedicated Linux user, installs Git, GitHub CLI, SSH and Codex, and pins the daemon to the installed CLI. Setup refuses to adopt an unrelated existing `runisle` account.
2. Follow the device sign-in instructions using your ChatGPT account. Keep sign-in and pairing codes private.
3. In ChatGPT mobile, open Codex Remote with the same account and use the manual pairing option. Enter the short-lived code printed by setup. Get a fresh one with `runisle remote pair`.
4. Select the VM and `/home/runisle/projects`. With SSH disconnected and the laptop off, ask Codex to run `hostname`, `id -un` and `sudo -n true`. Confirm the expected VM, the user `runisle` and successful sudo. Check the client's permission settings if it requests approval.
5. Start a task that writes a file after a short delay, disconnect the phone and return to check the file. Reboot the VM when idle and confirm it reconnects with the file intact. In-flight commands can be interrupted by reboot and are never automatically replayed by Runisle.

Projects, installed software, account settings and credentials persist on the VM. Use normal Linux paths anywhere on the host. There is no Docker or Colima prerequisite.

### Connect GitHub and deployment targets

Both steps are optional. Run these commands from your administrator's SSH session.

```sh
runisle remote github setup
runisle remote ssh setup staging
```

GitHub setup checks the account, offers browser login if needed and configures Git over HTTPS for the service user. On a headless VM, GitHub CLI may store its token in plaintext under `~runisle/.config/gh`. Use a GitHub identity with only the required repository access. Set a Git author name and email for your checkout before committing.

SSH setup prompts for a hostname or IPv4 address and a deployment user on port 22. It creates a separate passphrase-free Ed25519 key per alias and reuses it on retries. Install **only the displayed public key** in that user's `authorized_keys` on the target. Compare the host fingerprint with a trusted source, such as the target VM console, before accepting it. The connection test runs `true`. Choose a new alias if the destination changes.

Try a private test repository first. Ask Codex to clone it under `~/projects`, make a small change, run the tests, push a branch and open a pull request. Then run the project's deployment script against `staging` and check its health endpoint. The alias works from the service account as `ssh staging`. Destinations decide which deployment commands are permitted.

### Manage Remote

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

Run setup, updates and restarts when idle. If login fails, retry setup. If pairing fails, check `status`, `logs`, outbound connectivity, the VM clock and your account's Remote availability. If the phone has no manual pairing option or the host remains unavailable, stop Remote and record the CLI version and redacted error before adding any credentials. The CLI's remote-control interface is experimental.

Stopping Remote leaves the sudo grant in place. Uninstall removes that grant, but cannot undo other administrator changes or revoke external credentials. When retiring a VM, revoke connected sessions, GitHub access and target SSH keys separately.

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

On your Mac, plug in a board and start a workspace with Python 3.10 or later installed.

```sh
runisle new --name bench --serial
# For an existing workspace
runisle open bench --serial
```

Runisle selects a single USB serial interface automatically. If several appear, choose one by number. Check the USB ID and serial number because both ESP32 sockets can appear as `cu.usbmodem*`. Espressif USB Serial/JTAG uses `303A:1001`. WCH UART adapters include `1A86:55D3`. To skip the picker, use `runisle open bench --serial /dev/cu.usbmodem2101` with your own path.

With no USB serial device, the workspace opens disconnected. You can also start without `--serial`. In another **Mac terminal**, use these commands while the workspace is running. Attach returns immediately. Repeat it to switch devices.

```sh
runisle serial list
runisle serial attach bench
runisle serial status bench
runisle serial attach bench /dev/cu.usbmodem2101
runisle serial detach bench
```

In **Bash, Codex or a VS Code terminal inside the workspace**, use the bundled helper. Status and URL do not open the board. The monitor defaults to 115200 baud. Press Ctrl+] to exit.

```sh
runisle-serial status
runisle-serial url
runisle-serial monitor --baud 115200
```

Close the monitor before using another client. For an ESP32, `runisle-serial check` resets the board and reads its flash ID without writing firmware. If the check receives no response or only zero bytes, check the selected socket, cable and power, close other clients and try BOOT plus RESET. Seeing a USB adapter alone does not confirm communication with the chip.

```sh
runisle-serial check
runisle-serial exec esptool flash-id
# In a PlatformIO project with PlatformIO installed
runisle-serial exec pio run -t upload
```

Runisle forwards native USB control signals and selects `--before usb-reset` for direct esptool commands on Espressif USB Serial/JTAG. Explicit port or reset options take precedence. UART uses Espressif's standard UART reset handling. PlatformIO receives the upload port. If the project needs native USB reset, configure its esptool upload flags to use `--before usb-reset` in place of the default reset. Opening any serial client can reset the board.

<details>
<summary>Reconnection, compatibility and setup</summary>

- The Mac reuses compatible pySerial and esptool packages or installs them in a private environment under `~/.local/share/runisle`. The workspace image includes the helper. Reopen older sessions once with the updated Runisle version.
- Each workspace has one loopback RFC 2217 gateway and accepts one client at a time. Detach or exit to stop it. A unique matching vendor ID, product ID and USB serial number allow a changed path after replug. After an observed unplug without a unique identity, reattach explicitly. Select a different board or socket explicitly with `runisle serial attach bench`.
- The bundled monitor waits for a matching device. A deliberate switch ends the old monitor. Runisle never restarts uploads or replays commands. Check board state before retrying an interrupted flash.
- `RUNISLE_SERIAL_URL`, `ESPTOOL_PORT` and `PLATFORMIO_UPLOAD_PORT` are launch-time defaults when connected at startup. Existing shell environments cannot change on attach. Use `runisle-serial exec` or `--port "$(runisle-serial url)"` for the current endpoint after a switch.
- If the gateway is unreachable, check Colima connectivity to `host.docker.internal`. Use `runisle serial status bench` to check the session. A busy port or permission error may only appear after a connection attempt.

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

Run these commands on your Mac. To find a workspace by name, use `runisle list`.

```console
mac$ runisle list
NAME        STATUS
api         running
my-project  saved
web         saved
```

`running` means a container is active. `saved` means your files remain and you can reopen them with `runisle open NAME`. If a container exists in another state, such as `paused` or `exited`, Runisle shows that Docker state.

The list includes only your local Runisle workspaces in Colima. It starts Colima if needed, works in a pipe and prints `No workspaces found.` when empty.

| Command | Action |
| --- | --- |
| `runisle new [HTTPS_URL] [--name NAME]` | Create an empty workspace or clone a repo. |
| `runisle open NAME` | Start a fresh session with existing files. |
| `runisle list` | Show your local workspace names and container states in alphabetical order. |
| `runisle serial list` | List USB serial interfaces on the Mac. |
| `runisle serial attach NAME [DEVICE]` | Attach or switch a running workspace. |
| `runisle serial status NAME` | Show the current connection. |
| `runisle serial detach NAME` | Release the workspace connection. |
| `runisle rebuild` | Rebuild the shared image without cache and show the installed Codex version. |
| `runisle delete NAME` | Confirm deletion of one workspace. |
| `runisle delete --all` | Review and confirm deletion of all your Runisle workspaces in Colima. |
| `runisle --help` | Show syntax and options. |

Combine these options on `new` or `open`. They apply to the current session only.

| Option | Effect |
| --- | --- |
| `--codex` | Launch Codex instead of Bash and mount its shared home. |
| `--vscode` | Attach VS Code to the workspace. |
| `--serial [DEVICE]` | Select a USB serial device or supply an explicit Mac port. |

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

The installed launcher checks GitHub's `main` branch before `new`, `open` and `rebuild`. A failed update stops the command before it touches the workspace. Check connectivity and retry. Help, listing and deletion skip the update check.

For a new Codex version, run `runisle rebuild` on your Mac, then exit and reopen existing sessions. If your launcher predates `rebuild`, rerun the installer once.

To try local source changes, run `./runisle rebuild` from your checkout and use `./runisle new` or `./runisle open NAME` from there.

</details>

<details>
<summary>Clone failed, workspace name taken or workspace missing</summary>

Check the HTTPS URL, network connectivity and token permissions. Use `runisle list` to find a forgotten name. If a name is taken, reopen the saved workspace with `runisle open NAME` or create a separate copy with `--name`.

</details>

## Contributing

Found a bug or have a workflow Runisle could support? [Open an issue](https://github.com/wasteofbytes/runisle/issues) with the command you tried, the result and what you expected. Remove credentials before sharing logs.

[MIT license](LICENSE)
