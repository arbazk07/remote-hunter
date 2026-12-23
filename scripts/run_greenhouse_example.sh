#!/usr/bin/env bash
set -euo pipefail
python -m remote_hunter.cli init-db
python -m remote_hunter.cli greenhouse YOUR_GREENHOUSE_BOARD_TOKEN
