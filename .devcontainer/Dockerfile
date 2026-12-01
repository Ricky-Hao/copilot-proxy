FROM oven/bun:1.3.6@sha256:f20d9cf365ab35529384f1717687c739c92e6f39157a35a95ef06f4049a10e4a AS bun
FROM node:24.15.0-bookworm@sha256:f22d6a1f082c02f292e86929b5b0442ac2e5eaf438a5dea9b1566601c3e05940

COPY --from=bun /usr/local/bin/bun /usr/local/bin/bun
RUN apt-get update \
    && apt-get install -y --no-install-recommends jq python3 ripgrep sudo \
    && rm -rf /var/lib/apt/lists/* \
    && usermod --login vscode --home /home/vscode --move-home node \
    && groupmod --new-name vscode node \
    && printf 'vscode ALL=(root) NOPASSWD:ALL\n' > /etc/sudoers.d/vscode \
    && chmod 0440 /etc/sudoers.d/vscode \
    && install -d -o vscode -g vscode /workspaces/copilot-proxy

ENV HOME=/home/vscode
USER vscode
WORKDIR /workspaces/copilot-proxy
