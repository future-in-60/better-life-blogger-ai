#!/usr/bin/env bash
# Run in a fresh directory without credentials, cached manuscripts or network access.
set -euo pipefail
cd "$(dirname "$0")/.."
d=$(mktemp -d)
cp *.py *.json *.txt "$d"
cd "$d"
env -i PATH="$PATH" EDITOR_MODE=AUTO DELIVERY=preview GEMINI_MODEL=gemini-3.5-flash-lite python - <<'PY'
import sys
import unittest

def offline(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise AssertionError('network disabled')

sys.addaudithook(offline)
suite = unittest.defaultTestLoader.discover('.')
result = unittest.TextTestRunner().run(suite)
sys.exit(not result.wasSuccessful())
PY
