#!/bin/bash
set -euo pipefail

die() { echo "runisle: $*" >&2; exit 1; }
bin="$HOME/.local/bin"
store="$HOME/.local/share/runisle"

install_runisle() {
    local sha source image previous file
    command -v git >/dev/null || die 'Install Git.'
    command -v docker >/dev/null || die 'Install the Docker CLI.'
    mkdir -p "$bin" "$store/versions"
    stage=$(mktemp -d "$store/.install.XXXXXXXX")
    trap 'rm -rf -- "$stage"' EXIT
    git clone --depth 1 --branch main https://github.com/wasteofbytes/runisle.git "$stage/source"
    sha=$(git -C "$stage/source" rev-parse HEAD)
    [[ $sha =~ ^[0-9a-f]{40}$ ]] || die 'Invalid Runisle commit.'
    for file in runisle install.sh audio-setup.sh Dockerfile serial-gateway/{devices.py,python_env.py,rfc2217.py,session.py,runisle-serial}; do
        [[ -s $stage/source/$file ]] || die "Missing $file in checkout."
    done
    [[ -x $stage/source/runisle ]] || die 'The downloaded runisle command is not executable.'
    /bin/bash -n "$stage/source/runisle"
    /bin/bash -n "$stage/source/install.sh"
    /bin/bash -n "$stage/source/audio-setup.sh"
    source="$store/versions/$sha"
    if [[ ! -d $source ]]; then
        mv "$stage/source" "$stage/$sha"
        mv "$stage/$sha" "$store/versions/" || [[ -d $source ]] || die 'Cannot save checkout.'
    fi
    ln -s "$source/runisle" "$stage/runisle"

    local docker=(docker --context colima)
    if ! "${docker[@]}" info >/dev/null 2>&1; then
        colima start --profile default --runtime docker --activate=false >&2
    fi
    image="local/runisle:base-$(id -u)"
    previous=$("${docker[@]}" image inspect --format '{{.Id}}' "$image" 2>/dev/null || true)
    "${docker[@]}" build --pull --no-cache --tag "$image" --file "$source/Dockerfile" "$source/serial-gateway"
    if ! mv -f "$stage/runisle" "$bin/runisle"; then
        if [[ -n $previous ]]; then "${docker[@]}" tag "$previous" "$image"; fi
        die 'Could not activate Runisle.'
    fi
}

setup_path() {
    local profile candidate shell_name
    local path_line='case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac'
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

[[ $# == 0 || ( $# == 1 && $1 == update ) ]] || die 'Usage: install.sh'
install_runisle
if (( $# == 0 )); then
    setup_path
else
    echo 'Updated Runisle and the image for new workspaces.'
fi
