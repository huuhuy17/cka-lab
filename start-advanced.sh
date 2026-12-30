#!/bin/bash
cd "$(dirname "$0")"
export CKA_ADVANCED=1 PORT=8766
exec ./start.sh
