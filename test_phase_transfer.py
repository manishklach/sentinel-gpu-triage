import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from results.phase_transfer import checkpoint, receive, restore, stream


class PhaseTransferTests(unittest.TestCase):
    def test_interruption_resume_and_final_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            work=root/"work"; work.mkdir()
            (work/"evidence").write_bytes(b"closed phase")
            spool=root/"spool"
            checkpoint(work,spool,"03-inference",["evidence"])
            (work/"SHA256SUMS").write_text(hashlib.sha256(b"closed phase").hexdigest()+"  ./evidence\n")
            checkpoint(work,spool,"99-final",["SHA256SUMS"])
            frames=io.BytesIO();stream(spool,frames)
            dest=root/"off-pod"
            with self.assertRaises(ValueError):
                receive(io.BytesIO(frames.getvalue()[:-3]),dest)
            self.assertTrue((dest/"03-inference.tgz").is_file())
            self.assertFalse((dest/"99-final.tgz").exists())
            frames.seek(0);receive(frames,dest)
            restore(dest,root/"raw")
            self.assertEqual((root/"raw/evidence").read_bytes(),b"closed phase")
            broken=bytearray(frames.getvalue());broken[broken.index(10)+7]^=1
            with self.assertRaises(ValueError):
                receive(io.BytesIO(broken),root/"bad")
            self.assertFalse((root/"bad/03-inference.tgz").exists())
