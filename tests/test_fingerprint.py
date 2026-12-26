"""The rule for comparing a run with a recorded one."""

import pytest

from tests import fingerprint
from tests.fingerprint import check_same, recorded_here

RECORD = ("abcd", 100.0, 2000)
CLOSE, FAR = ("other", 100.4, 2008), ("other", 100.6, 2000)


@pytest.mark.parametrize("machine,same", [
    (("win32", "2.3.3", "SkylakeX"), True), (("win32", "2.3.3", "Haswell"), False),
    (("win32", "2.3.3", "Zen"), False), (("win32", "2.3.3", None), False),
    (("win32", "2.5.0", "SkylakeX"), False), (("linux", "2.3.3", "SkylakeX"), False)])
def test_only_the_recording_kind_of_machine_must_be_exact(machine, same, monkeypatch):
    assert recorded_here(*machine) == same
    monkeypatch.setattr(fingerprint, "RECORDED_HERE", same)
    check_same(RECORD, RECORD, own_history=True)
    if same:
        with pytest.raises(AssertionError):
            check_same(CLOSE, RECORD, own_history=True)
    else:
        check_same(CLOSE, RECORD, own_history=True)
    with pytest.raises(AssertionError):                 # 0.6% is too far everywhere
        check_same(FAR, RECORD, own_history=True)
    with pytest.raises(AssertionError):                 # other runs are exact everywhere
        check_same(CLOSE, RECORD)
