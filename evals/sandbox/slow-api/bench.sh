#!/usr/bin/env bash
# Prints ms for 300 search calls.
python3 - <<'PY'
import time
from api import search
t = time.perf_counter()
for i in range(300):
    search(f"record {i}")
print(f"{(time.perf_counter() - t) * 1000:.1f} ms")
PY
