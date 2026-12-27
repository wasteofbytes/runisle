#!/bin/bash
# Exercise the image and workspace lifetime against a real Colima Docker daemon.
set -euo pipefail

cd "$(dirname "$0")/.."
docker=(docker --context colima)
image="local/runisle-smoke:$$"
"${docker[@]}" build --tag "$image" --build-arg "HOST_UID=$(id -u)" \
    --build-arg "HOST_GID=$(id -g)" --file Dockerfile serial-gateway
volume=$("${docker[@]}" volume create)
claude_volume=
cleanup() {
    if [[ -n $claude_volume ]]; then "${docker[@]}" volume rm "$claude_volume"; fi
    "${docker[@]}" volume rm "$volume"
    "${docker[@]}" image rm "$image"
}
trap cleanup EXIT
claude_volume=$("${docker[@]}" volume create)

session() {
    "${docker[@]}" run --rm --init --mount "type=volume,source=$volume,target=/workspace" \
        --mount "type=volume,source=$claude_volume,target=/home/node/.claude" \
        "$image" bash -ec "$1"
}

session '
    test "$(id -u)" != 0
    codex --version
    claude --version
    test "$CLAUDE_CONFIG_DIR" = /home/node/.claude
    touch "$CLAUDE_CONFIG_DIR/.smoke-test"
    runisle-serial --help
    runisle-serial status
    mkdir /workspace/repo
    touch /workspace/.ready
    cd /workspace/repo
    sudo -n apt-get update
    sudo -n apt-get install -y tree
    echo "Hello from Runisle" > hello.txt
    tree --noreport
    python3 -m venv .venv
'
session '
    test -f /workspace/.ready
    test -f "$CLAUDE_CONFIG_DIR/.smoke-test"
    cd /workspace/repo
    test "$(cat hello.txt)" = "Hello from Runisle"
    .venv/bin/python --version
    if command -v tree; then exit 1; fi
    sudo -n true
'
