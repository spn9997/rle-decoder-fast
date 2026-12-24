# Fastest run-length decoder for make.fun.
#
# The grader runs `python3 -P -s /bot/main.py` with one input file in
# /input/<id>.in and expects the answer in /output/<id>.out (stdin is empty
# and stdout is not read). If /input is absent or empty, this falls back to
# reading stdin and writing stdout, as the original brief described.
#
# Method (benchmarked in benchmark.py; no `re`, whose import alone costs
# more CPU than decoding a whole test):
#   * Short inputs take a plain byte loop, avoiding table setup.
#   * Long inputs are first translated so letters become values 100..125,
#     digits become their numeric values 0..9, and the trailing newline
#     becomes 100, a sentinel "letter" that flushes the last run. One pass
#     then accumulates each count (n = n * 10 + digit) and appends runs to
#     a bytearray from a precomputed table of letter * count for counts
#     under 48 (the common case); larger counts multiply the single letter.
#     The try/except is zero-cost until it actually raises (Python 3.11+).
import os


def decode_short(data):
    """Plain loop for short lines; returns the answer plus newline."""
    single = [b""] * 97 + b"a b c d e f g h i j k l m n o p q r s t u v w x y z".split()
    out = []
    append = out.append
    ch = 97  # sentinel: the first flush appends b""
    n = 0
    for b in data:
        if b > 96:
            append(single[ch] * n)
            ch = b
            n = 0
        elif b > 47:
            n = n * 10 + b - 48
    append(single[ch] * n)
    append(b"\n")
    return b"".join(out)


def decode_long(data):
    """Translated-value pass for long lines; returns answer plus newline."""
    table = bytes.maketrans(
        b"abcdefghijklmnopqrstuvwxyz0123456789\n",
        bytes(range(100, 126)) + bytes(range(10)) + bytes([100]),
    )
    # repeats[100 + i][c] == the i-th letter repeated c times, for c < 48.
    repeats = [None] * 100 + [
        [letter * c for c in range(48)]
        for letter in b"a b c d e f g h i j k l m n o p q r s t u v w x y z".split()
    ]
    out = bytearray()
    extend = out.extend
    row = repeats[100]  # sentinel row; the first flush appends b""
    n = 0
    for b in data.translate(table):
        if b > 99:
            try:
                extend(row[n])
            except IndexError:
                extend(row[1] * n)
            row = repeats[b]
            n = 0
        else:
            n = n * 10 + b
    try:
        extend(row[n])
    except IndexError:
        extend(row[1] * n)
    out.append(10)  # the single trailing newline
    return out


def main():
    try:
        name = os.listdir("/input")[0]
    except (OSError, IndexError):
        name = None

    if name is None:
        import sys

        data = sys.stdin.buffer.read()
    else:
        # A valid line is at most 100,000 pairs of a letter plus up to 7
        # digits and a newline: 800,001 bytes, so one 1 MiB read gets it all.
        data = os.read(os.open("/input/" + name, os.O_RDONLY), 1048576)

    # Table setup only pays for itself on longer lines (see benchmark.py).
    out = decode_short(data) if len(data) < 4096 else decode_long(data)

    if name is None:
        sys.stdout.buffer.write(out)
    else:
        fd = os.open(
            "/output/" + name[:-3] + ".out",
            os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
            0o666,
        )
        written = os.write(fd, out)
        while written < len(out):  # regular files write in full; a guard
            written += os.write(fd, memoryview(out)[written:])
        # No close(): the write is unbuffered and process exit closes the fd.


main()
