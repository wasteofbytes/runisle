<h1 align="center">
  <img src="docs/assets/runisle.png" width="104" alt=""><br>
  Runisle
</h1>

<p align="center"><strong>Try a change in Linux without touching your current checkout.</strong></p>

<p align="center">
  <a href="#quick-start"><img alt="macOS" src="docs/assets/macos.svg"></a>
  <a href="docs/workspaces.md#what-stays-and-what-disappears"><img alt="Docker and Colima" src="docs/assets/runtime.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="docs/assets/license.svg"></a>
</p>

Runisle turns a Git URL into a separate Linux workspace on your Mac. Reproduce a bug without stashing your edits, or let **Codex** try a fix while you review the diff in **VS Code**.

Install system tools with `sudo` inside the container. They disappear when you exit. Runisle keeps everything under `/workspace`, including your branches, uncommitted edits and project dependencies.

## Quick start

Install Runisle on **macOS**. Skip the Homebrew line if you already have the [Docker CLI](https://formulae.brew.sh/formula/docker) and [Colima](https://github.com/abiosoft/colima#installation).

```sh
brew install docker colima
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

### Run tests in a separate Git clone

In a new Bash or zsh terminal on your Mac, clone Runisle itself into a workspace called `playground`.

```sh
runisle new https://github.com/wasteofbytes/runisle.git --name playground
```

Runisle starts Colima if needed. The first build can take a few minutes. When Bash opens in `/workspace/repo`, create a branch and run the CLI tests.

```sh
git switch -c check-names
python3 tests/test_cli.py
```

Look for `OK`, then type `exit`.

### Reopen on the same branch

Back on your Mac, choose one command. Each opens `playground` in a fresh container on the `check-names` branch.

VS Code needs the [Dev Containers extension](docs/vscode.md). [Codex has full access inside the container](docs/workspaces.md#use-codex-in-a-workspace), including workspace files and credentials.

| Open with | Run on your Mac |
| --- | --- |
| Bash | `runisle open playground` |
| Codex | `runisle open playground --codex` |
| VS Code | `runisle open playground --vscode` |
| Codex and VS Code together | `runisle open playground --codex --vscode` |

In Bash, run `git branch --show-current` to verify you're still on `check-names`.

### Review a Codex change in VS Code

If you opened both tools, keep the Mac terminal running. Sign in to Codex when prompted and ask it to cover a missing test case.

> Add a test in `tests/test_cli.py` that verifies `runisle new --name demo-` fails before calling Docker. Run `python3 tests/test_cli.py` and leave the changes uncommitted.

Review the diff in **Source Control** and rerun the tests in VS Code's integrated terminal.

## Use your own repository

Replace the example URL with [your repository's HTTPS URL](docs/workspaces.md#start-with-a-git-repository). Give each task a different `--name` to [work on two changes in parallel](docs/workspaces.md#compare-two-approaches). [Commit and push](docs/workspaces.md#private-repositories-and-pushing-changes) any work you want to keep before [deleting the workspace](docs/README.md#delete-a-workspace).

[Guides and commands](docs/README.md) · [Troubleshooting](docs/troubleshooting.md)

## Contributing

[Open an issue](https://github.com/wasteofbytes/runisle/issues) to report a bug or suggest a workflow. For pull requests, describe what changed and how you tested it.

## License

[MIT License](LICENSE) © 2026 wasteofbytes
