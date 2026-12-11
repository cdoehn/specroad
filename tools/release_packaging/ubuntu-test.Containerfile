ARG SERIES
FROM ubuntu:${SERIES}
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends python3 git ca-certificates gpgv passwd libstdc++6 zlib1g && rm -rf /var/lib/apt/lists/* && useradd --create-home operator
