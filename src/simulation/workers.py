"""Worker processes for the parallel runs, started the same way everywhere."""

from __future__ import annotations

import multiprocessing
from concurrent.futures import ProcessPoolExecutor


def worker_pool(workers: int) -> ProcessPoolExecutor:
    """A pool whose workers start as new processes, as they always do on
    Windows. On Linux they would otherwise be copies of the parent, in which
    numpy's maths library has already claimed every core, so that limiting
    each worker to one thread has no effect and the workers slow each other
    down (the quick check took 51 minutes instead of 1)."""
    return ProcessPoolExecutor(max_workers=workers,
                               mp_context=multiprocessing.get_context("spawn"))
