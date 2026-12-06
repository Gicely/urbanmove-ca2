#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

mkdir -p evidence

python scripts/test_booking.py \
  2>&1 | tee evidence/python_results.txt