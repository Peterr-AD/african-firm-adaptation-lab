"""Comparison of a run with a recorded one: a fingerprint of the paths, the
summed level and a count."""

import sys

import numpy as np
import pytest
from threadpoolctl import threadpool_info


def cpu_type() -> str | None:
    """The processor type whose code numpy's OpenBLAS uses, e.g. "SkylakeX" or
    "Haswell". None if numpy uses another library."""
    for lib in threadpool_info():
        if lib["internal_api"] == "openblas" and "numpy" in lib["filepath"].lower():
            return lib.get("architecture")
    return None


def recorded_here(system: str, numpy_version: str, cpu: str | None) -> bool:
    """Is this the kind of machine on which the records were made?"""
    return system == "win32" and numpy_version.startswith("2.3.") and cpu == "SkylakeX"


RECORDED_HERE = recorded_here(sys.platform, np.__version__, cpu_type())


def check_same(got: tuple, recorded: tuple, own_history: bool = False) -> None:
    """The run must equal the recorded one exactly. One exception: an AI that
    learns from the firm's own history sees the same configurations again and
    again, so it often has to choose between options it rates almost equally,
    and the last digit decides. That digit depends on the processor, the
    system and the numpy version. The records were made on Windows with numpy
    2.3 (requirements-lock.txt) and a processor of OpenBLAS's SkylakeX type.
    Elsewhere such a run must be within 0.5% (the
    differences measured were at most 0.2%)."""
    if own_history and not RECORDED_HERE:
        assert got[1:] == pytest.approx(recorded[1:], rel=0.005)
    else:
        assert got == recorded
