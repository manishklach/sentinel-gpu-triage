"""Bounded CPU, resident-memory, file-write and TCP workload for Linux."""
import hashlib
import json
import os
import resource
import socket
import tempfile
import time


def main():
    arena = bytearray(32 * 1024 * 1024)
    for offset in range(0, len(arena), 4096):
        arena[offset] = 1
    block = memoryview(arena)[:1024 * 1024]
    message = bytes(block[:8192])
    rounds = 0
    with tempfile.TemporaryFile() as disk, socket.socket() as listener, socket.socket() as sender:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        sender.connect(listener.getsockname())
        receiver, _ = listener.accept()
        with receiver:
            start = time.monotonic()
            while time.monotonic() - start < 6:
                hashlib.sha256(arena).digest()
                sender.sendall(message)
                remaining = len(message)
                while remaining:
                    data = receiver.recv(remaining)
                    if not data:
                        raise EOFError("Unexpected socket closure")
                    remaining -= len(data)
                if rounds % 8 == 0:
                    disk.seek(0)
                    disk.write(block)
                    disk.flush()
                    os.fdatasync(disk.fileno())
                rounds += 1
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(json.dumps({"sha256_passes_over_32MiB": rounds, "tcp_payload_bytes": rounds * len(message),
                      "file_bytes_submitted": ((rounds + 7) // 8) * len(block),
                      "process_cpu_s": usage.ru_utime + usage.ru_stime, "peak_rss_KiB": usage.ru_maxrss}))


if __name__ == "__main__":
    main()
