FROM node:22-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates git openssh-client python3-venv ripgrep sudo \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/runisle-serial \
    && /opt/runisle-serial/bin/pip install --no-cache-dir esptool==5.7.0 pyserial==3.5 \
    && /opt/runisle-serial/bin/python -c 'from serial import rfc2217; from serial.tools import miniterm' \
    && npm install --global @openai/codex@latest @anthropic-ai/claude-code@latest \
    && codex --version \
    && claude --version

ENV PATH=/opt/runisle-serial/bin:$PATH
COPY runisle-serial /opt/runisle-serial/bin/runisle-serial
RUN chmod 755 /opt/runisle-serial/bin/runisle-serial

ARG HOST_UID
ARG HOST_GID
RUN groupmod --non-unique --gid "$HOST_GID" node \
    && usermod --non-unique --uid "$HOST_UID" --gid "$HOST_GID" node \
    && echo 'node ALL=(ALL:ALL) NOPASSWD: ALL' > /etc/sudoers.d/runisle \
    && chmod 0440 /etc/sudoers.d/runisle \
    && visudo -cf /etc/sudoers \
    && install -d -m 700 -o "$HOST_UID" -g "$HOST_GID" /home/node/.codex /home/node/.claude

RUN install -d -m 700 -o "$HOST_UID" -g "$HOST_GID" /workspace \
    && install -m 600 -o "$HOST_UID" -g "$HOST_GID" /dev/null /workspace/.runisle
ENV HOME=/home/node CODEX_HOME=/home/node/.codex CLAUDE_CONFIG_DIR=/home/node/.claude
USER node
RUN sudo -n true
CMD ["bash"]
