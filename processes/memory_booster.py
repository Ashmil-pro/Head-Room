import os
import sys
import time
import psutil
from typing import Tuple

def trim_working_sets() -> Tuple[int, float]:
    """
    Windows only: Iterates through running processes and requests working set trimming
    via EmptyWorkingSet API to free up physical RAM.
    Returns (processes trimmed, MB of RAM gained).
    """
    if sys.platform != "win32":
        raise RuntimeError("Smart RAM Boost is supported on Windows only.")

    import ctypes
    from ctypes import wintypes

    k32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi

    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]

    before = psutil.virtual_memory().available
    n = 0

    for pid in psutil.pids():
        if pid <= 4 or pid == os.getpid():
            continue
        # PROCESS_SET_QUOTA (0x0100) | PROCESS_QUERY_INFORMATION (0x0400)
        h = k32.OpenProcess(0x0100 | 0x0400, False, pid)
        if h:
            if psapi.EmptyWorkingSet(h):
                n += 1
            k32.CloseHandle(h)

    time.sleep(0.4)
    after = psutil.virtual_memory().available
    gained_mb = max(0.0, (after - before) / (1024 * 1024))
    return n, gained_mb
