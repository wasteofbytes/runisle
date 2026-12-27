# Runisle

**A fresh Linux container on your Mac, with your project right where you left it.**

Need a compiler for one build? Install it inside Runisle. When you exit, Runisle discards the system packages you added and keeps everything under `/workspace`, including uncommitted changes and build output.

## Quick start

Install Runisle on **macOS**. Skip the Homebrew line if you already have the [Docker CLI](https://formulae.brew.sh/formula/docker) and [Colima](https://github.com/abiosoft/colima#installation).

```sh
brew install docker colima
curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/install.sh | /bin/bash
```

Open a **new Bash or zsh terminal** on your Mac and create a workspace.

```sh
runisle new --name playground
```

Runisle starts Colima if needed and opens Bash in `/workspace/repo`. The first build can take a few minutes.

In **Linux**, save the container's hostname in a file, then exit.

```sh
echo "Written in $HOSTNAME" > note.txt
exit
```

Back on your **Mac**, reopen the workspace.

```sh
runisle open playground
```

In **Linux**, compare the two hostnames.

```sh
cat note.txt
echo "Read in $HOSTNAME"
```

The hostnames differ. You're in a fresh container, and `note.txt` is still there.

[Start from a Git repository](docs/workspaces.md#start-with-a-git-repository) · [Guides and commands](docs/README.md) · [Troubleshooting](docs/troubleshooting.md) · [MIT license](LICENSE)
