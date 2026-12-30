#!/bin/bash
cd "$(dirname "$0")"
if ! command -v node >/dev/null; then
  export PATH="$(ls -d "$HOME"/.nvm/versions/node/v*/bin | sort -V | tail -1):$PATH"
fi
exec node server.js
