<h1 align="center">
  <img src="docs/assets/runisle.png" width="104" alt=""><br>
  Runisle
</h1>

<p align="center"><strong>A Linux sandbox on your Mac.</strong></p>

Give each project its own Linux environment without cluttering your Mac. Exit the shell and come back tomorrow with your files, tools, and settings intact.

## Quick start

On your Mac, install Git, Docker CLI, Colima, and Runisle. The first image build can take a few minutes.

```sh
brew install git docker colima
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

Open a new terminal and create a sandbox. Omit `playground` to generate a name.

```sh
runisle new playground
```

You're now in Bash at `/workspace`. Try installing a tool, then exit.

```sh
sudo apt-get update && sudo apt-get install -y tree
echo "Hello from Linux" > hello.txt
tree
exit
```

Back on your Mac, reopen the same sandbox.

```sh
runisle open playground
```

Run `tree` again. It’s still installed, and you’ll see `hello.txt`.

## Open in VS Code

Install the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers). Exit the sandbox, then reopen it from your Mac.

```sh
runisle open playground --vscode
```

Keep that terminal open while you work.

## Start coding

Git, Node.js, Codex, and Claude Code come preinstalled. Clone your project inside Linux.

```sh
git clone https://github.com/wasteofbytes/runisle.git
cd runisle
```

Run `codex` or `claude` to start an agent. Sign in once per agent. **Every sandbox can access both agents’ credentials**, so only run code you trust.

## Updates and storage

Run `runisle update` on your Mac to fetch the latest CLI and build a fresh image for future sandboxes. Existing workspaces stay unchanged.

**Deleting or pruning a container permanently removes its files.** Push or back up your work first.

---

`runisle --help` · [Connect a USB serial device](docs/serial.md) · [MIT License](LICENSE)
