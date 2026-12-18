"""RFCOMM for Linux Python builds compiled without BlueZ headers."""

import ctypes
import errno
import os
import select
import socket
import struct

AF_BLUETOOTH = 31
BTPROTO_RFCOMM = 3


def connect_rfcomm(sock, mac, channel):
    # Linux sockaddr_rc: native family, little-endian bdaddr, channel, padding.
    address = bytes.fromhex(mac.replace(":", "").replace("-", ""))
    if len(address) != 6:
        raise ValueError("Invalid Bluetooth address")
    raw = struct.pack("=H6sBx", AF_BLUETOOTH, address[::-1], channel)
    connect = ctypes.CDLL(None, use_errno=True).connect
    connect.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    if connect(sock.fileno(), raw, len(raw)) == 0:
        return
    code = ctypes.get_errno()
    if code in (errno.EINPROGRESS, errno.EINTR):
        _, ready, _ = select.select([], [sock], [], sock.gettimeout())
        if not ready:
            raise socket.timeout("Bluetooth connection timed out")
        code = sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
    if code:
        raise OSError(code, os.strerror(code))
