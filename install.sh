#!/bin/bash
set -euo pipefail

install_runisle() {
    local bin="$HOME/.local/bin" profile candidate shell_name
    local path_line='case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac'
    mkdir -p "$bin"
    temp_launcher=$(mktemp "$bin/.runisle.XXXXXXXX")
    trap 'rm -f -- "$temp_launcher"' EXIT
    curl -fsSL https://raw.githubusercontent.com/wasteofbytes/runisle/main/launcher -o "$temp_launcher"
    chmod 755 "$temp_launcher"
    "$temp_launcher" --install-package
    mv -f "$temp_launcher" "$bin/runisle"

    case ":${PATH}:" in
        *":$bin:"*) ;;
        *)
            local profiles=()
            shell_name=${SHELL:-}
            case ${shell_name##*/} in
                zsh) profiles=("${ZDOTDIR:-$HOME}/.zshrc") ;;
                bash)
                    profile="$HOME/.bash_profile"
                    for candidate in "$HOME/.bash_profile" "$HOME/.bash_login" "$HOME/.profile"; do
                        if [[ -f $candidate ]]; then profile=$candidate; break; fi
                    done
                    profiles=("$profile" "$HOME/.bashrc")
                    ;;
                *) echo 'Add ~/.local/bin to your shell PATH to use runisle by name.' ;;
            esac
            for profile in ${profiles[@]+"${profiles[@]}"}; do
                if [[ ! -f $profile ]] || ! grep -Fxq "$path_line" "$profile"; then
                    printf '\n%s\n' "$path_line" >> "$profile"
                fi
            done
            ;;
    esac
    echo 'Installed Runisle. Run ~/.local/bin/runisle --help now, or run runisle in a new terminal.'
}

case "${1:-}" in
    --remote)
        [[ $# == 1 && $(uname -s) == Linux ]] || { echo 'Use --remote on Ubuntu 24.04.' >&2; exit 2; }
        install_runisle
        echo 'Run ~/.local/bin/runisle remote setup from an interactive SSH session.'
        ;;
    '') install_runisle ;;
    *) echo 'Usage: install.sh [--remote]' >&2; exit 2 ;;
esac
