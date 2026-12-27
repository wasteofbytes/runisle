# Work with local projects

[Quick start](../README.md#quick-start) · [Guides and commands](README.md)

A **workspace** holds one project's files. A **session** runs a new Linux container with that workspace mounted at `/workspace`. You can run several workspaces at once. Exit a session before reopening the same workspace.

## Start with a Git repository

On your Mac, give `runisle new` an HTTPS Git URL.

```sh
runisle new https://github.com/wasteofbytes/runisle.git
```

Runisle clones the repository into its own Docker volume and opens Bash in `/workspace/repo`. This workspace takes its name from the repository, `runisle`. After you exit, run `runisle open runisle` on your Mac to resume. Runisle preserves your working tree without pulling from the remote. Use Git to fetch updates.

To start from scratch, run `runisle new` without a URL. Runisle prints a generated name and a command to reopen the workspace. You can run `git init` in the empty directory later.

### Compare two approaches

Leave the first session running. In another Mac terminal, give a second clone a different name.

```sh
runisle new https://github.com/wasteofbytes/runisle.git --name experiment
```

Each clone has its own branches, uncommitted changes and project dependencies. You can test a change in `experiment` while keeping the first checkout intact.

### Private repositories and pushing changes

Use an HTTPS URL in the form `https://USERNAME:TOKEN@HOST/OWNER/REPO.git`. URL-encode special characters. Use a repository-scoped token with only the permissions you need.

**Treat the token as a workspace secret.** A literal token can appear in shell history and command arguments may be visible to local processes. Runisle strips credentials from the remote URL and stores them in plaintext in `/workspace/.git-credential` with file mode `0600`. Processes in the workspace can read them.

Before pushing, check `git status` and `git diff`. Set `git config user.name` and `git config user.email` in the checkout if needed. Commit your changes and push the branch to a remote you can write to.

## Keep project dependencies between sessions

Install dependencies under `/workspace/repo`. For example, create a Python virtual environment inside the project.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
```

When you reopen the workspace, run `source .venv/bin/activate` again. Project-local `node_modules` also persists. Reinstall any extra system libraries in each fresh container.

## Use Codex in a workspace

Codex runs with `danger-full-access` and approvals set to `on-request`. It can change your files, read available credentials and use the network. Review the [workspace boundaries](#workspace-boundaries) before you start.

Exit your current session. On your Mac, reopen [the second clone](#compare-two-approaches) or replace `experiment` with [your workspace name](README.md#find-a-workspace).

```sh
runisle open experiment --codex
```

For a new, empty workspace, use `runisle new --codex`. Follow the device sign-in prompt on first use. In a project with tests, ask Codex to run them and explain any failures.

Use `/exit` to leave Codex. Reopen the same workspace in Bash with `runisle open NAME` on your Mac. In a Git checkout, inspect changes with `git status` and `git diff`. You can also [review edits in VS Code](vscode.md#work-alongside-codex).

## What stays and what disappears?

Colima runs Docker in a Linux VM on your Mac. Each session starts from a Debian-based image with Git, Node.js, Python, ripgrep, Codex and serial tools. Runisle removes the container when you exit.

| Data | After you exit |
| --- | --- |
| Files under `/workspace`, including Git history, uncommitted edits and project-local dependencies | Stay in the named workspace |
| Git credentials supplied when cloning | Stay in that workspace |
| Codex settings and authentication in `/home/node/.codex` | Shared across sessions launched with `--codex` |
| Packages added with `apt`, global tools and other filesystem changes outside the mounted volumes | Discarded |
| Running processes, VS Code attachment and serial connection | Stop or disconnect |

### Workspace boundaries

Runisle mounts the workspace volume and, with `--codex`, a shared writable Codex home. Your Mac home directory, local checkout and Docker socket are outside these mounts.

Sessions start as a non-root user with network access and **passwordless sudo inside the container**. Only run code you trust with access to the mounted files and credentials.

[Find or delete a workspace](README.md#find-a-workspace) · [Troubleshooting](troubleshooting.md)
