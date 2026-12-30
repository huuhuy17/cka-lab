#!/bin/bash
set -eu
cd "$(dirname "$0")"
umask 077
if ! command -v node >/dev/null; then
  export PATH="$(ls -d "$HOME"/.nvm/versions/node/v*/bin | sort -V | tail -1):$PATH"
fi
if [[ ${1:-} == serve ]]; then
  exec node lan.js
fi
exec node accounts.js "$@"
