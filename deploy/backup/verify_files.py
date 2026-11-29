#!/usr/bin/env python3
"""Check a decrypted stored-files archive (tar on stdin) for the restore drill (Phase 6G).

Usage: age -d -i key files.tar.age | python3 verify_files.py <restored-objects.tsv> <expected-count>

<restored-objects.tsv> lists `bucket<TAB>name<TAB>size` from storage.objects in the RESTORED
database. Every archive member must match files-index.json (size and SHA-256), the index must
list exactly the objects of the restored database, and the count must equal the manifest's.
Prints counts only (no file names); exit code 1 on any mismatch.
"""

from __future__ import annotations

import hashlib
import json
import sys
import tarfile


def main() -> int:
    restored_list, expected_count = sys.argv[1], int(sys.argv[2])
    seen: dict[tuple[str, str], tuple[int, str]] = {}
    index = None
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as archive:
        for member in archive:
            data = archive.extractfile(member).read() if member.isfile() else b""
            if member.name == "files-index.json":
                index = json.loads(data)
                continue
            prefix, _, rest = member.name.partition("/")
            bucket, _, name = rest.partition("/")
            if prefix != "objects" or not bucket or not name:
                print(f"unexpected archive member #{len(seen) + 1}", file=sys.stderr)
                return 1
            seen[(bucket, name)] = (len(data), hashlib.sha256(data).hexdigest())
    if index is None:
        print("files-index.json missing: the archive is incomplete", file=sys.stderr)
        return 1
    problems = 0
    indexed = {(o["bucket"], o["name"]): (o["size"], o["sha256"]) for o in index["objects"]}
    if indexed != seen:
        problems += 1
        print("archive contents differ from its index (size or SHA-256)", file=sys.stderr)
    restored = set()
    with open(restored_list, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                bucket, name, size = line.rstrip("\n").split("\t")
                restored.add((bucket, name, int(size)))
    archived = {(b, n, s) for (b, n), (s, _) in indexed.items()}
    if archived != restored:
        problems += 1
        print(
            f"archive and restored database disagree: {len(archived - restored)} only in the "
            f"archive, {len(restored - archived)} only in the database",
            file=sys.stderr,
        )
    if len(seen) != expected_count:
        problems += 1
        print(f"expected {expected_count} files, archive has {len(seen)}", file=sys.stderr)
    total = sum(size for size, _ in seen.values())
    print(f"files: {len(seen)} objects, {total} bytes, every SHA-256 checked")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
