"""Immutable raw-file SHA-256 verification and provenance disclosure (`cdss.data.provenance`, §3, §4).

Purpose:
    Computes SHA-256 digests without modifying raw files and exposes the §3 geographic provenance notice.
Why:
    Guarantees raw file immutability and blocks overclaiming regional vs local Pakistani datasets.
"""

import hashlib
from pathlib import Path

GEOGRAPHIC_PROVENANCE_CAVEAT: str = (
    "GEOGRAPHIC PROVENANCE CAVEAT (§3): Only heart_failure (Faisalabad, Pakistan) contains locally "
    "collected Pakistani clinical data. diabetes_early (Sylhet, Bangladesh), ckd (Apollo Tamil Nadu, India), "
    "and ed_triage (MIMIC-IV-ED demo synthetic, USA) represent regional or cross-institutional sources."
)


def compute_file_sha256(filepath: Path) -> str:
    """Compute hex SHA-256 checksum of an unmodified binary/CSV file.

    Purpose:
        Verifies immutable raw file identity for `data_cards/<key>.md` and `data_hash.txt`.
    Why:
        Satisfies §3 raw provenance logging requirement without altering source bytes.

    Args:
        filepath: Path to raw file.

    Returns:
        64-character lowercase SHA-256 hexadecimal digest string.

    Raises:
        FileNotFoundError: If `filepath` does not exist.

    Example:
        >>> # digest = compute_file_sha256(Path("data/raw/heart_failure/pakistan_heart_failure.csv"))
        >>> len(hashlib.sha256(b"test").hexdigest())
        64
    """
    if not filepath.exists():
        raise FileNotFoundError(f"Cannot hash missing file: {filepath}")
    hasher = hashlib.sha256()
    with filepath.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()
