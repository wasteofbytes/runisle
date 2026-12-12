FROM node:22-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates git openssh-client python3-venv ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/runisle-serial \
    && /opt/runisle-serial/bin/pip install --no-cache-dir esptool==5.7.0 pyserial==3.5 \
    && /opt/runisle-serial/bin/python -c 'from serial import rfc2217; from serial.tools import miniterm' \
    && npm install --global @openai/codex@latest \
    && codex --version

COPY runisle-serial /usr/local/bin/runisle-serial
ENV PATH=/opt/runisle-serial/bin:$PATH

ARG HOST_UID
ARG HOST_GID
RUN groupmod --non-unique --gid "$HOST_GID" node \
    && usermod --non-unique --uid "$HOST_UID" --gid "$HOST_GID" node \
    && install -d -m 700 -o "$HOST_UID" -g "$HOST_GID" /home/node/.codex

RUN install -d -m 700 -o "$HOST_UID" -g "$HOST_GID" /workspace \
    && install -m 600 -o "$HOST_UID" -g "$HOST_GID" /dev/null /workspace/.runisle
ENV HOME=/home/node CODEX_HOME=/home/node/.codex
USER node
CMD ["bash", "-ec", "if ! codex login status; then codex login --device-auth; fi; exec codex --sandbox danger-full-access --ask-for-approval on-request"]
