<h1 align="center">
  <img src="docs/assets/runisle.png" width="104" alt=""><br>
  Runisle
</h1>

<p align="center"><strong>A ready-to-use Linux development sandbox for your Mac.</strong></p>

<p align="center">
  <a href="#quick-start"><img alt="macOS" src="docs/assets/macos.svg"></a>
  <a href="docs/cli.md#what-persists"><img alt="Docker and Colima" src="docs/assets/runtime.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="docs/assets/license.svg"></a>
</p>

Try Linux tools without installing them on macOS. `runisle new` opens Bash in an empty workspace with Git, Python, Node.js and passwordless `sudo`. No repository, editor or AI account required.

## Quick start

Install Runisle on **macOS**. Skip the Homebrew line if you already have the [Docker CLI](https://formulae.brew.sh/formula/docker) and [Colima](https://github.com/abiosoft/colima#installation).

```sh
brew install docker colima
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

Open a new Bash or zsh terminal on your Mac and start a sandbox.

```sh
runisle new
```

Runisle starts Colima if needed and opens a shell in `/workspace/repo`. The first build can take a few minutes.

Type `exit` to leave. Use the `runisle open` command printed at startup to return to a fresh container. Files under `/workspace` persist. System packages you install disappear on exit.

## Prefer to work in VS Code?

Edit sandbox files in VS Code on your Mac with your usual theme and shortcuts. The integrated terminal, builds and tests run in Linux.

Install [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers) in [VS Code](https://code.visualstudio.com/), then add `--vscode` to `new` or `open`.

```sh
runisle new --vscode
```

Leave the Mac terminal open. In VS Code's integrated terminal, run `uname -s` to see `Linux`.

## Already have a project in Git?

Pass an HTTPS URL to clone the repository directly into the sandbox. You'll land in the project directory, ready to work.

```sh
runisle new https://github.com/wasteofbytes/runisle.git --name demo
```

Create branches, commit, pull and [push changes](docs/cli.md#git-access) from Bash or VS Code. Reopen the project with `runisle open demo` to pick up where you left off, including uncommitted edits.

## Want a coding agent in your sandbox?

Choose **Codex** or **Claude Code**. Sign in the first time you use each agent. Runisle reuses that agent's sign-in across workspaces and starts a fresh session each time.

| Agent | Start from scratch | Reopen `demo` after exiting |
| --- | --- | --- |
| Codex | `runisle new --codex` | `runisle open demo --codex` |
| Claude Code | `runisle new --claude` | `runisle open demo --claude` |

Add `--vscode` to review the agent's edits in Source Control. Only use agents with projects you trust. Code in the sandbox can access the [selected agent's credentials](docs/cli.md#agent-sessions).

[CLI reference](docs/cli.md) · [USB serial devices](docs/serial.md)

## Contributing

[Open an issue](https://github.com/wasteofbytes/runisle/issues) to report a bug or suggest a workflow. For pull requests, describe what changed and how you tested it.

## License

[MIT License](LICENSE) © 2026 wasteofbytes
