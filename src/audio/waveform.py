"""Reduce audio samples to a drawable min/max envelope."""

import numpy as np


def compute_envelope(samples: np.ndarray, buckets: int) -> tuple[np.ndarray, np.ndarray]:
    """Split samples into `buckets` slices and return each slice's minimum and maximum.

    Returns two arrays of length min(buckets, len(samples)).
    """
    if buckets <= 0 or len(samples) == 0:
        empty = np.zeros(0, dtype=np.float32)
        return empty, empty
    buckets = min(buckets, len(samples))
    edges = np.linspace(0, len(samples), buckets + 1, dtype=np.int64)
    mins = np.minimum.reduceat(samples, edges[:-1])
    maxs = np.maximum.reduceat(samples, edges[:-1])
    return mins.astype(np.float32), maxs.astype(np.float32)
