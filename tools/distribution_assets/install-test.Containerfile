FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv python3-packaging pipx git passwd ca-certificates && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home leser1 && useradd --create-home leser2
COPY --chmod=0755 uv /usr/local/bin/uv
