<h1 align="center">
  <img src="docs/assets/runisle.png" width="104" alt=""><br>
  Runisle
</h1>

<p align="center"><strong>A ready-to-use Linux development sandbox for your Mac.</strong></p>

<p align="center">
  <a href="#quick-start"><img alt="macOS" src="docs/assets/macos.svg"></a>
  <a href="docs/workspaces.md#what-stays-and-what-disappears"><img alt="Docker and Colima" src="docs/assets/runtime.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="docs/assets/license.svg"></a>
</p>

Run `runisle new` to open an empty workspace with Bash, Git, Python, Node.js and passwordless `sudo`. No repository or AI account required.

Try a new toolchain without installing it on macOS. Each session starts in a fresh Linux container. Files and dependencies under `/workspace` persist. System packages you install disappear on exit.

## Quick start

Install Runisle on **macOS**. Skip the Homebrew line if you already have the [Docker CLI](https://formulae.brew.sh/formula/docker) and [Colima](https://github.com/abiosoft/colima#installation).

```sh
brew install docker colima
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

Open a new Bash or zsh terminal on your Mac. Here we'll name the workspace `playground` so it's easy to reopen.

```sh
runisle new --name playground
```

Runisle starts Colima if needed and opens Bash in `/workspace/repo`. The first build can take a few minutes.

Type `exit` to return to your Mac. Reopen the workspace with `runisle open playground` or add `--vscode` as shown below.

## Use VS Code on your Mac

Install [VS Code and the Dev Containers extension](docs/vscode.md). With the previous session closed, run this on your Mac.

```sh
runisle open playground --vscode
```

Keep the Mac terminal open. VS Code runs on your Mac with your usual theme and shortcuts. You edit files directly in the sandbox. Run `uname -s` in the integrated terminal and you'll see `Linux`.

## Clone, commit and sync with Git

Run `git init` inside an empty sandbox, or start a new one from an HTTPS Git URL in a Mac terminal.

```sh
runisle new https://github.com/wasteofbytes/runisle.git --name demo
```

Create branches, commit, pull and [push to your remote](docs/workspaces.md#private-repositories-and-pushing-changes) from Bash or VS Code's Source Control view. Your Git history and uncommitted edits stay in the workspace.

## Work with AI coding agents

**Codex is built in.** Start with `runisle new --codex` or exit the `demo` session and reopen it with Codex and VS Code together.

```sh
runisle open demo --codex --vscode
```

Sign in on first use. Each `--codex` launch starts a new session inside the container and reuses your saved sign-in across workspaces.

Give Codex a task in the original terminal and review the diff in VS Code. Run `codex` in an integrated terminal for another session on the same files, or [use separate workspaces](docs/workspaces.md#compare-two-approaches) for independent changes.

[Codex has full access inside the container](docs/workspaces.md#use-codex-in-a-workspace), including available credentials.

**Claude Code** support is coming soon.

[Guides and commands](docs/README.md) · [What persists](docs/workspaces.md#what-stays-and-what-disappears) · [Troubleshooting](docs/troubleshooting.md)

## Contributing

[Open an issue](https://github.com/wasteofbytes/runisle/issues) to report a bug or suggest a workflow. For pull requests, describe what changed and how you tested it.

## License

[MIT License](LICENSE) © 2026 wasteofbytes
