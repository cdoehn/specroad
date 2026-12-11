#!/bin/bash
# Prepare system dependencies online. All package exercises run offline.
set -euo pipefail
proof=$(cd "$(dirname "$0")" && pwd)
mode=$1
for series in 22.04 24.04 26.04; do
  image=specroad-ubuntu-test:"$series"
  docker build --platform linux/amd64 --build-arg "SERIES=$series" -t "$image" \
    - < "$proof/ubuntu-test.Containerfile"
  mounts=(-v "$proof:/proof:ro")
  if [[ $mode == direct ]]; then
    mounts+=(-v "$2:/assets:ro" -v "$3:/previous:ro")
  else
    mounts+=(-v "$2:/site:ro")
  fi
  docker run --rm --platform linux/amd64 --network=none "${mounts[@]}" "$image" \
    bash /proof/check_installed_ubuntu.sh "$mode"
done
