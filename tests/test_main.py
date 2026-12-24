"""Correctness tests: run main.py as a subprocess in stdin fallback mode.

The make.fun grader instead places one file in /input/<id>.in and expects
/output/<id>.out; main.py handles that path first (verified manually against
the kit's public examples, since creating /input needs root). The decoding
code path is identical in both modes.
"""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(ROOT, "main.py")


def run(data: bytes) -> bytes:
    proc = subprocess.run(
        [sys.executable, "-P", "-s", MAIN],
        input=data,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=10,
    )
    assert proc.returncode == 0, proc.stderr.decode()
    return proc.stdout


def reference(data: bytes) -> bytes:
    """Slow, obviously-correct decoder used only as a test oracle."""
    s = data.decode().strip()
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        i += 1
        j = i
        while j < len(s) and s[j].isdigit():
            j += 1
        out.append(ch * int(s[i:j]))
        i = j
    return ("".join(out) + "\n").encode()


CASES = [
    b"a3b2c1\n",                       # brief example 1
    b"x10y1z3\n",                      # brief example 2
    b"k1000000\n",                     # one pair, largest count
    b"a1b1z1z1z10c9c99c999d100e101f110g1000h1001i10y9999x1a12b21w5\n",  # kit edges
    b"a2a3\n",                         # adjacent same letter
    b"z1\n",                           # single pair, count 1
    b"a1b1c1d1e1f1g1h1i1j1k1l1m1n1o1p1q1r1s1t1u1v1w1x1y1z1\n",  # all letters
    b"a10b101c110d1000e10000f100000\n",  # zeros inside counts
    b"a3b2c1",                         # no trailing newline
    b"",                               # empty input: just the newline
    b"\n",                             # blank line: just the newline
]


class TestMain(unittest.TestCase):
    def test_cases(self):
        for data in CASES:
            with self.subTest(data=data[:40]):
                expected = reference(data) if data.strip() else b"\n"
                self.assertEqual(run(data), expected)

    def test_exact_bytes(self):
        # Byte-for-byte: single trailing LF, no CR, no extra LF.
        self.assertEqual(run(b"a3b2c1\n"), b"aaabbc\n")
        self.assertEqual(run(b"x10y1z3\n"), b"xxxxxxxxxxyzzz\n")

    def test_large(self):
        # 100,000 pairs decoding to exactly 1,000,000 letters (both caps).
        data = (b"a19b1" * 50000) + b"\n"
        out = run(data)
        self.assertEqual(len(out), 1_000_001)
        self.assertEqual(out, reference(data))


if __name__ == "__main__":
    unittest.main()
