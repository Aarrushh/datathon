"""The single copy of the file checksum."""

import hashlib


def file_checksum(path):
    """Return the SHA-256 of the file at `path` as lower-case hexadecimal text."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
