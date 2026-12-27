# Runisle CLI reference

[Quick start](../README.md#quick-start) · [USB serial guide](serial.md)

Run `runisle` commands on your Mac. Commands that open or delete a workspace require an interactive terminal.

## Workspaces

| Command | What it does |
| --- | --- |
| `runisle new [HTTPS_URL] [--name NAME] [OPTIONS]` | Create an empty workspace or clone a Git repository. |
| `runisle open NAME [OPTIONS]` | Open the saved files in a fresh Linux container. |
| `runisle list` | List your local workspaces and their status by name. |
| `runisle delete NAME` | Ask for confirmation before removing one workspace. |
| `runisle delete --all` | List all your Runisle workspaces in Colima and ask before removing them. |
| `runisle rebuild` | Pull the base image, rebuild without cache and print the Codex and Claude Code versions. |
| `runisle --help` or `runisle -h` | Show command syntax. |

Put the HTTPS URL before any flags. Names allow lowercase letters, digits and internal hyphens. Without `--name`, Runisle uses the repository name or generates a name for an empty workspace. It prints the command to reopen it.

A `saved` workspace is ready to open. For a `running` workspace, exit its session before reopening it. Other states, such as `paused`, come from Docker. Different workspaces can run in parallel.

**Deletion is permanent.** Press Enter to cancel or type `y` to confirm. Runisle stops the affected containers and removes their workspace volumes, including unpushed commits. Remote repositories and shared agent data survive.

## Session options

Use these flags with `new` or `open`. Each launch defaults to Bash. Choose at most one agent and optionally add `--vscode`, `--serial` or both.

| Option | Effect |
| --- | --- |
| `--vscode` | Attach VS Code on your Mac to `/workspace/repo` in the sandbox. |
| `--codex` | Launch Codex with its saved sign-in and settings. |
| `--claude` | Launch Claude Code with its saved sign-in and settings. |
| `--serial [DEVICE]` | Select a USB serial device or specify a Mac device path. |

For example, to review an agent's work in VS Code, choose one of these commands after closing the current session.

```sh
runisle open demo --claude --vscode
```

```sh
runisle open demo --codex --vscode
```

Install [VS Code](https://code.visualstudio.com/) and [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers). Runisle looks for `code` on your `PATH`, then in the standard app locations in `/Applications` and `~/Applications`. Keep the Mac terminal open. If the editor doesn't connect, [attach manually](https://code.visualstudio.com/docs/devcontainers/attach-container) in the `colima` context and open `/workspace/repo`.

## What persists

| Location | After you exit |
| --- | --- |
| `/workspace` | Files stay in this workspace, including the Git checkout in `/workspace/repo`, uncommitted edits, `.venv` and `node_modules`. |
| `/home/node/.codex` with `--codex` | Codex data is shared across Codex launches for your Mac user. |
| `/home/node/.claude` with `--claude` | Claude Code data is shared across Claude Code launches for your Mac user. |
| Outside these volumes | Changes disappear on exit, including system packages installed with `apt`. |

Exiting the main shell or agent stops the container, its processes, editor attachment and serial connection. Runisle does not mount your Mac home directory, local checkout or Docker socket. Sessions run as a non-root user with network access and passwordless `sudo` inside the container.

## Git access

Use `git init` in an empty workspace or pass an HTTPS URL to `new`. Reopening preserves the working tree without pulling updates. Use Git to fetch, pull, commit and push. Set `git config user.name` and `git config user.email` in the checkout if needed. Pushing requires write access to the remote.

For private repositories, use `https://USERNAME:TOKEN@HOST/OWNER/REPO.git` with URL-encoded credentials. Use a narrowly scoped token. A literal token can appear in shell history and command arguments. Runisle strips credentials from the remote URL and saves them in plaintext in `/workspace/.git-credential` with mode `0600`. Processes in the workspace can read them.

## Agent sessions

Each agent prompts for its own sign-in on first use. Follow the terminal instructions in your Mac browser. Sign in again if the login expires or you sign out. A new session starts with the saved account. To start another session on the same files, run `codex` or `claude` in the attached VS Code terminal with the corresponding agent enabled. For independent changes, use different workspace names.

Only the selected agent's shared volume is mounted. A plain Bash launch, including `--vscode` alone, mounts neither agent volume. Code in an agent session can read and modify shared settings, credentials and history. All workspaces use the same path inside Linux, so project trust decisions may carry over. Only enable an agent in a workspace you trust.

Runisle starts Codex with `danger-full-access` and approvals set to `on-request`. Claude Code uses its standard interactive permissions. Runisle groups Claude Code transcripts and memory by workspace name.

## Serial commands

On your Mac, use Python 3.10 or later. See the [serial guide](serial.md) for device selection, reconnection and board-specific setup.

| Mac command | Effect |
| --- | --- |
| `runisle serial list` | List USB serial interfaces. |
| `runisle serial attach NAME [DEVICE]` | Attach or switch a running workspace to a device. |
| `runisle serial status NAME` | Check the current connection. |
| `runisle serial detach NAME` | Release the connection. |

Inside the sandbox, the bundled `runisle-serial` helper reads the current connection.

| Sandbox command | Effect |
| --- | --- |
| `runisle-serial status` | Show the device and connection state. |
| `runisle-serial url` | Print the active RFC 2217 URL. |
| `runisle-serial monitor [--baud RATE]` | Open the console at 115200 baud by default. Press Ctrl+] to exit. |
| `runisle-serial check` | Reset an ESP32 and read its flash ID. |
| `runisle-serial exec COMMAND [ARGS...]` | Run a command once with the current port. |
| `runisle-serial --help` | Show helper syntax. |

## Updates

The installed launcher checks GitHub's `main` branch before `new`, `open` and `rebuild`. A failed update stops the command before it touches the workspace. Reopen after a rebuild to use the refreshed tools. For local source changes, use `./runisle` from the checkout.

If the command is missing, open a new terminal or try `~/.local/bin/runisle --help`. To check Docker, run `colima status` and `docker --context colima info`.
