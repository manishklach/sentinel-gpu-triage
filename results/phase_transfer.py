"""Checkpoint closed acquisition files and recover them via an SSH stdout stream."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import subprocess
import tarfile
import tempfile
import time

LIMIT = 128 * 1024 * 1024


def checkpoint(root, spool, phase, names):
    if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+", phase):
        raise ValueError("Invalid phase")
    spool.mkdir(parents=True, exist_ok=True)
    final = spool / (phase + ".tgz")
    if final.exists():
        raise FileExistsError(final)
    files = []
    for name in names:
        p = root / name
        if not p.resolve().is_relative_to(root.resolve()) or not p.exists():
            raise ValueError(f"Invalid checkpoint input: {name}")
        files.extend(sorted(f for f in p.rglob("*") if f.is_file()) if p.is_dir() else [p])
    with tempfile.NamedTemporaryFile(dir=spool, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        with tarfile.open(path, "w:gz") as archive:
            for f in files:
                if f.is_symlink() or not f.resolve().is_relative_to(root.resolve()):
                    raise ValueError("Unexpected symlink")
                archive.add(f, arcname=f.relative_to(root), recursive=False)
        path.replace(final)
    finally:
        path.unlink(missing_ok=True)


def stream(spool, output):
    sent = set()
    while True:
        for path in sorted(spool.glob("*.tgz")):
            if path in sent:
                continue
            data = path.read_bytes()
            header = [path.stem, len(data), hashlib.sha256(data).hexdigest()]
            output.write(json.dumps(header).encode()+b"\n")
            output.write(data)
            output.flush()
            sent.add(path)
            if path.stem=="99-final":
                return
        time.sleep(.4)


def receive(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    while True:
        header = source.readline(1024)
        if not header.endswith(b"\n"):
            raise EOFError("Incomplete checkpoint stream")
        phase, size, digest = json.loads(header)
        if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+",phase) or not 0<size<=LIMIT:
            raise ValueError("Invalid checkpoint frame")
        data = source.read(size)
        if len(data)!=size or hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError(f"Transfer mismatch: {phase}")
        final = dest/(phase+".tgz")
        if final.exists():
            if final.read_bytes()!=data:
                raise ValueError(f"Conflicting checkpoint: {phase}")
        else:
            tmp=final.with_suffix(".part")
            with tmp.open("wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(final)
        print(f"{phase} {digest} {size}",file=sys.stderr,flush=True)
        if phase=="99-final":
            return


def follow(dest, ssh_command, attempts=4):
    """Drain a remote stream without shell text conversion; reconnect on interruption."""
    if not ssh_command or attempts < 1:
        raise ValueError("Supply a stream command and a positive attempt count")
    for attempt in range(attempts):
        with subprocess.Popen(ssh_command, stdout=subprocess.PIPE) as proc:
            try:
                receive(proc.stdout, dest)
                if proc.wait(timeout=15) != 0:
                    raise OSError("Remote stream exited unsuccessfully")
                return
            except (EOFError, OSError, ValueError, subprocess.TimeoutExpired):
                proc.kill()
                if attempt+1 == attempts:
                    raise
                time.sleep(1)


def restore(dest, raw):
    if not (dest/"99-final.tgz").is_file():
        raise ValueError("Final inventory not recovered")
    raw.mkdir(parents=True,exist_ok=True)
    for path in sorted(dest.glob("*.tgz")):
        with tarfile.open(path) as archive:
            for m in archive:
                name=PurePosixPath(m.name)
                out=raw/name
                if (not m.isfile() or name.is_absolute() or ".." in name.parts or
                        not out.resolve().is_relative_to(raw.resolve())):
                    raise ValueError("Invalid archive member")
                data=archive.extractfile(m).read()
                if out.exists() and out.read_bytes()!=data:
                    raise ValueError(f"Conflicting file: {name}")
                out.parent.mkdir(parents=True,exist_ok=True)
                out.write_bytes(data)
    inventory={}
    for line in (raw/"SHA256SUMS").read_text().splitlines():
        digest,name=line.split(maxsplit=1)
        inventory[(raw/name).resolve()]=digest
    files={p.resolve() for p in raw.rglob("*") if p.is_file() and p!=raw/"SHA256SUMS"}
    if files!=set(inventory) or any(hashlib.sha256(p.read_bytes()).hexdigest()!=inventory[p] for p in files):
        raise ValueError("Recovered file inventory mismatch")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    put=commands.add_parser("checkpoint")
    put.add_argument("root",type=Path);put.add_argument("spool",type=Path)
    put.add_argument("phase");put.add_argument("names",nargs="+")
    commands.add_parser("stream").add_argument("spool",type=Path)
    commands.add_parser("receive").add_argument("dest",type=Path)
    watcher=commands.add_parser("follow")
    watcher.add_argument("dest",type=Path)
    watcher.add_argument("ssh_command",nargs=argparse.REMAINDER)
    get=commands.add_parser("restore")
    get.add_argument("dest",type=Path);get.add_argument("raw",type=Path)
    a=parser.parse_args()
    if a.command=="checkpoint": checkpoint(a.root,a.spool,a.phase,a.names)
    elif a.command=="stream": stream(a.spool,sys.stdout.buffer)
    elif a.command=="receive": receive(sys.stdin.buffer,a.dest)
    elif a.command=="follow": follow(a.dest,a.ssh_command)
    else: restore(a.dest,a.raw)
