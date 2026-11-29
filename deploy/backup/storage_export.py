#!/usr/bin/env python3
"""Stream every Supabase Storage object as one tar archive to stdout (Phase 6G, ADR-044).

Input (stdin): one object per line, `bucket<TAB>name<TAB>size`, as listed from storage.objects by
backup.sh. Each object is downloaded through the Storage API with the service key and written to
the archive as `objects/<bucket>/<name>`; its size must match the database record. The last member,
`files-index.json`, lists bucket, name, size and SHA-256 for every object, so a restore can prove
the archive is complete.

Settings come from the environment only (never arguments): SUPABASE_URL, SUPABASE_SECRET_KEY.
Standard library only, so it runs with the server's own python3. Output goes straight into `age`;
nothing unencrypted touches the disk. Exit code 1 on any problem (the backup is then not recorded).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 60
ATTEMPTS = 3


def fail(message: str) -> None:
    print(f"storage_export: {message}", file=sys.stderr)
    sys.exit(1)


def download(base: str, key: str, bucket: str, name: str) -> bytes:
    url = (
        f"{base}/storage/v1/object/authenticated/{urllib.parse.quote(bucket, safe='')}/"
        f"{urllib.parse.quote(name, safe='/')}"
    )
    # The scheme is restricted to https (or the local test stack) in main() before any request.
    request = urllib.request.Request(  # noqa: S310
        url, headers={"apikey": key, "Authorization": f"Bearer {key}"}
    )
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310
                return response.read()
        except (urllib.error.URLError, TimeoutError) as exc:
            status = getattr(exc, "code", None)
            if attempt == ATTEMPTS or (status is not None and 400 <= status < 500):
                fail(f"download failed for an object in bucket {bucket!r} (HTTP {status})")
            time.sleep(2 * attempt)
    raise AssertionError("unreachable")


def main() -> None:
    base = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SECRET_KEY", "")
    if not base.startswith(("https://", "http://127.0.0.1", "http://localhost")) or not key:
        fail("SUPABASE_URL (https) and SUPABASE_SECRET_KEY are required")

    index = []
    total = 0
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|") as archive:
        for line_no, line in enumerate(sys.stdin, start=1):
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) != 3 or not parts[2].isdigit():
                fail(f"malformed object list line {line_no}")
            bucket, name, size = parts[0], parts[1], int(parts[2])
            if ".." in name.split("/") or name.startswith("/"):
                fail(f"unsafe object name on line {line_no}")
            data = download(base, key, bucket, name)
            if len(data) != size:
                fail(f"size mismatch for an object in bucket {bucket!r} (line {line_no})")
            member = tarfile.TarInfo(f"objects/{bucket}/{name}")
            member.size = len(data)
            member.mtime = 0
            archive.addfile(member, io.BytesIO(data))
            index.append(
                {"bucket": bucket, "name": name, "size": size,
                 "sha256": hashlib.sha256(data).hexdigest()}
            )
            total += size
        payload = json.dumps({"objects": index, "total_bytes": total}, indent=1).encode()
        member = tarfile.TarInfo("files-index.json")
        member.size = len(payload)
        archive.addfile(member, io.BytesIO(payload))
    print(f"storage_export: {len(index)} objects, {total} bytes", file=sys.stderr)


if __name__ == "__main__":
    main()
