"""Decompress the Azure simulator inputs (data/azure2019/sim/*.bin.xz) and check them against MD5SUMS.

Usage: python data/unpack_data.py      (needs only the Python standard library; works on Windows, Linux, macOS)
"""
import hashlib, lzma, shutil
from pathlib import Path

SIM = Path(__file__).resolve().parent / "azure2019" / "sim"
for xz in sorted(SIM.glob("*.bin.xz")):
    out = xz.with_suffix("")
    if not out.exists():
        with lzma.open(xz) as src, open(out, "wb") as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        print("unpacked", out.name)
expected = dict(reversed(l.split()) for l in (SIM / "MD5SUMS").read_text().splitlines() if l.strip())
for name, md5 in expected.items():
    got = hashlib.md5((SIM / name).read_bytes()).hexdigest()
    print(f"{name}: {'OK' if got == md5 else 'MISMATCH'}")
