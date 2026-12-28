FROM node:22-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates git openssh-client python3-venv ripgrep sudo \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/runisle-serial \
    && /opt/runisle-serial/bin/pip install --no-cache-dir esptool==5.7.0 pyserial==3.5 \
    && /opt/runisle-serial/bin/python -c 'from serial import rfc2217; from serial.tools import miniterm' \
    && npm install --global @openai/codex@latest @anthropic-ai/claude-code@latest

ENV PATH=/opt/runisle-serial/bin:$PATH
COPY runisle-serial /opt/runisle-serial/bin/runisle-serial
RUN chmod 755 /opt/runisle-serial/bin/runisle-serial \
    && echo 'node ALL=(ALL:ALL) NOPASSWD: ALL' > /etc/sudoers.d/runisle \
    && chmod 0440 /etc/sudoers.d/runisle \
    && visudo -cf /etc/sudoers \
    && install -d -m 700 -o node -g node /workspace /agents /agents/codex /agents/claude

ENV HOME=/home/node CODEX_HOME=/agents/codex CLAUDE_CONFIG_DIR=/agents/claude
USER node
WORKDIR /workspace
RUN sudo -n true && node --version && git --version \
    && codex --version && claude --version && runisle-serial --help
CMD ["bash"]
