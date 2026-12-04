#!/usr/bin/env python3
"""Print a file's SHA-256 and its base64 in chunks, for the browser-upload fallback.

Usage: b64chunks.py FILE [CHUNK_CHARS]   (default chunk size 12000)
"""
import base64
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _venv  # noqa: E402,F401  (re-runs in the project .venv)

if len(sys.argv) not in (2, 3):
    sys.exit(__doc__)
data = open(sys.argv[1], "rb").read()
size = int(sys.argv[2]) if len(sys.argv) == 3 else 12000
b = base64.b64encode(data).decode()
chunks = [b[i:i + size] for i in range(0, len(b), size)]
print(f"sha256={hashlib.sha256(data).hexdigest()} bytes={len(data)} b64_chars={len(b)} chunks={len(chunks)}")
for i, c in enumerate(chunks, 1):
    print(f"--- chunk {i}/{len(chunks)} ---")
    print(c)
