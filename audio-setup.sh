#!/bin/bash
# Run inside the workspace so existing containers can opt in without a rebuild.
set -euo pipefail

die() { echo "runisle: $*" >&2; exit 1; }

if [[ $(stat -f -c %T /run/runisle) != tmpfs ]]; then
    die 'Audio requires a workspace with /run/runisle on tmpfs. Create a new workspace.'
fi
mkdir -m 700 /run/runisle/audio
cd /run/runisle/audio
(umask 077 && cat > cookie)
[[ $(stat -c %s cookie) == 256 ]] || die 'Incomplete PulseAudio cookie.'

defaults=/etc/alsa/conf.d/99-pulseaudio-default.conf.example
if ! command -v pactl >/dev/null || [[ ! -f $defaults ]]; then
    echo 'Installing PulseAudio clients and the ALSA plugin in this workspace...'
    sudo -n apt-get update
    sudo -n DEBIAN_FRONTEND=noninteractive apt-get install -y --no-remove --no-install-recommends \
        pulseaudio-utils libasound2-plugins
fi

# These drop-ins also reach VS Code. Only the files on tmpfs enable audio.
client=/etc/pulse/client.conf.d/99-runisle.conf
if [[ ! -L $client ]]; then
    sudo -n ln -s /run/runisle/audio/client.conf "$client"
fi
alsa=/etc/alsa/conf.d/99-runisle.conf
if [[ ! -e $alsa ]]; then
    echo '@hooks [ { func load files [ "/run/runisle/audio/alsa.conf" ] errors false } ]' |
        sudo -n tee "$alsa" >/dev/null
fi
cp "$defaults" alsa.conf
printf 'default-server = tcp:host.docker.internal:%s\ncookie-file = /run/runisle/audio/cookie\n' "$1" > client.conf
sources=$(timeout 8 pactl list short sources) ||
    die 'Cannot reach Mac audio. Check Colima networking and PulseAudio settings.'
[[ -n $sources ]] || die 'No audio devices detected. Check CoreAudio and microphone permissions on your Mac.'
if ! grep -qv '[.]monitor[[:space:]]' <<< "$sources"; then
    echo 'runisle: Only playback monitors are available. No microphone detected.' >&2
fi
