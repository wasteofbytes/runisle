<h1 align="center">
  <img src="docs/assets/runisle.png" width="104" alt=""><br>
  Runisle
</h1>

<p align="center"><strong>Clone once. Start each session in a fresh Linux container.</strong></p>

<p align="center">
  <a href="#quick-start"><img alt="macOS" src="docs/assets/macos.svg"></a>
  <a href="docs/workspaces.md#what-stays-and-what-disappears"><img alt="Docker and Colima" src="docs/assets/runtime.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="docs/assets/license.svg"></a>
</p>

Give a Git repository its own Linux workspace on your Mac. Let **Codex** edit the clone while you review the diff in **VS Code**. Your original checkout stays untouched.

Your branches, uncommitted changes and dependencies under `/workspace` survive each session. System packages you install disappear when you exit.

## Quick start

Install Runisle on **macOS**. Skip the Homebrew line if you already have the [Docker CLI](https://formulae.brew.sh/formula/docker) and [Colima](https://github.com/abiosoft/colima#installation).

```sh
brew install docker colima
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

### Clone a Git repository

Open a new Bash or zsh terminal on your Mac. Try Runisle's own repository or use [your project's HTTPS URL](docs/workspaces.md#start-with-a-git-repository).

```sh
runisle new https://github.com/wasteofbytes/runisle.git --name playground
```

Runisle starts Colima if needed and opens Bash in `/workspace/repo`. The first build can take a few minutes.

In Linux, create a branch, stage a file and exit without committing.

```sh
git switch -c try-it
echo "How do I run the tests in this repo?" > note.txt
git add note.txt
exit
```

### Reopen in Bash, Codex or VS Code

Back on your Mac, choose one command. Each opens a fresh container with your `try-it` branch and staged file intact.

VS Code needs the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers). Codex has [full access inside the container](docs/workspaces.md#use-codex-in-a-workspace), including workspace files and credentials.

| Command | What to try |
| --- | --- |
| `runisle open playground` | Run `git diff --staged` in Bash to see your question. |
| `runisle open playground --codex` | Sign in and ask Codex to read the source and add an answer to `note.txt`. |
| `runisle open playground --vscode` | Review the staged file in [VS Code](docs/vscode.md) under **Source Control**. |
| `runisle open playground --codex --vscode` | Keep Codex running in your terminal and review its edits in VS Code. |

[Private repositories](docs/workspaces.md#private-repositories-and-pushing-changes) · [Guides and commands](docs/README.md) · [Troubleshooting](docs/troubleshooting.md)

## Contributing

[Open an issue](https://github.com/wasteofbytes/runisle/issues) to report a bug or suggest a workflow. Pull requests are welcome. Describe what changed and how you tested it.

## License

[MIT License](LICENSE) © 2026 wasteofbytes
