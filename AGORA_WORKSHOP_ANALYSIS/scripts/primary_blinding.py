"""Synthetic design helper only: do not run against pilot materials for annotators."""
import hashlib
import hmac
from itertools import permutations

PERMUTATIONS = tuple(permutations(("Speaker A", "Speaker B", "Speaker C")))


def coordinator_labels(secret, opaque_workshop_key):
    """Return an identity map to be kept by the coordinator, never the rater."""
    if not isinstance(secret, bytes) or len(secret) < 32 or not opaque_workshop_key:
        raise ValueError("Require an independent secret of at least 32 bytes and an opaque workshop key")
    # Reject 252–255 before modulo to avoid selection bias across six permutations.
    for counter in range(2**32):
        message = b"agora-blinding-proposal-v1\0" + counter.to_bytes(4, "big") + opaque_workshop_key.encode()
        for candidate in hmac.digest(secret, message, hashlib.sha256):
            if candidate < 252:
                return dict(zip(("P1", "P2", "P3"), PERMUTATIONS[candidate % 6]))
    raise RuntimeError("Label assignment exhausted")


def synthetic_view(turns, labels):
    """Allowlist display keys. Free-text leaks and order cues require separate review."""
    return [{"round": row["round"], "speaker": labels[row["speaker"]], "text": row["text"]} for row in turns]
