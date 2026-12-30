#!/bin/bash
set -eu
cd "$(dirname "$0")"
./lan.sh init
systemd-run --user --unit=kubelab-lan --collect --property=Restart=on-failure --property=RestartSec=5 --property=UMask=0077 --working-directory="$PWD" "$PWD/lan.sh" serve
