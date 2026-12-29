import ctypes
from ctypes import wintypes
import json
import socket
import struct
import sys
import tempfile
from typing import Optional, Set

from sd_core.const import DEVELOPMENT_MODE

# --- Win32 Process Snapshot Definitions ---
TH32CS_SNAPPROCESS = 0x00000002

class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]

# --- Win32 TCP Table Definitions ---
AF_INET = 2
TCP_TABLE_OWNER_PID_LISTENER = 3
MIB_TCP_STATE_LISTEN = 2

class MIB_TCPROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("dwState", wintypes.DWORD),
        ("dwLocalAddr", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("dwRemoteAddr", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
        ("dwOwningPid", wintypes.DWORD),
    ]

def _get_pids_by_name(exe_name: str) -> Set[int]:
    pids = set()
    target = exe_name.lower()
    snapshot = ctypes.windll.kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == -1:
        return pids

    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)

    try:
        if ctypes.windll.kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            while True:
                if entry.szExeFile.lower() == target:
                    pids.add(entry.th32ProcessID)
                if not ctypes.windll.kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                    break
    finally:
        ctypes.windll.kernel32.CloseHandle(snapshot)

    return pids

def get_active_server_url(
    process_name: str = "sd-server.exe",
    host: str = "127.0.0.1"
) -> Optional[str]:
    
    if DEVELOPMENT_MODE == 1 or not getattr(sys, "frozen", False):
        from pathlib import Path

        PORT_FILE = Path(tempfile.gettempdir()) / "sd-server.port.json"
        try:
            data = json.loads(PORT_FILE.read_text(encoding="utf-8"))
            url = data.get("url") if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None
        return url if isinstance(url, str) and url.startswith("http://") else None
    
    pids = _get_pids_by_name(process_name)
    if not pids:
        return None

    iphlpapi = ctypes.windll.iphlpapi
    size = wintypes.DWORD(0)

    # First call to get required buffer size
    iphlpapi.GetExtendedTcpTable(None, ctypes.byref(size), False, AF_INET, TCP_TABLE_OWNER_PID_LISTENER, 0)
    buf = ctypes.create_string_buffer(size.value)

    if iphlpapi.GetExtendedTcpTable(buf, ctypes.byref(size), False, AF_INET, TCP_TABLE_OWNER_PID_LISTENER, 0) != 0:
        return None

    num_entries = struct.unpack_from("<I", buf.raw, 0)[0]
    row_size = ctypes.sizeof(MIB_TCPROW_OWNER_PID)
    offset = 4

    for _ in range(num_entries):
        row = MIB_TCPROW_OWNER_PID.from_buffer_copy(buf.raw, offset)
        offset += row_size
        if row.dwOwningPid in pids and row.dwState == MIB_TCP_STATE_LISTEN:
            # dwLocalPort is in network byte order (big-endian) in the lower 16 bits
            port = socket.ntohs(row.dwLocalPort & 0xFFFF)
            return f"http://{host}:{port}"

    return None
