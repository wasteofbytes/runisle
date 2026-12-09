FROM node:22-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends bash ca-certificates git openssh-client ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && npm install --global @openai/codex@0.174.0 \
    && codex --version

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
