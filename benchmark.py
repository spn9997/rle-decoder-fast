"""Benchmark decode strategies on inputs shaped like the hidden tests.

Usage: python3 benchmark.py [kit_examples_dir]

Without arguments it uses seeded synthetic lines (100k pairs, count
distributions matching the kit's description of the hidden tests). If given
the kit's examples/ directory it also benchmarks p1-practice and p2-large.
Decode-only timing (process start / file I/O excluded), interleaved rounds
in shuffled order; `chosen` includes building its tables on every call, as
main.py does once per run.
"""
import gc
import os
import random
import re
import statistics
import sys
import time

ALPHA = b"abcdefghijklmnopqrstuvwxyz"
LETTER_TO_SPACE = bytes.maketrans(ALPHA, b" " * 26)
SINGLE = [b""] * 97 + b"a b c d e f g h i j k l m n o p q r s t u v w x y z".split()


def naive_str(data):
    """Character scan over str, building each count as text."""
    out, ch, num = [], "", ""
    for c in data.decode().strip():
        if c.isalpha():
            if ch:
                out.append(ch * int(num))
            ch, num = c, ""
        else:
            num += c
    if ch:
        out.append(ch * int(num))
    return "".join(out).encode()


def regex_findall(data):
    return b"".join(
        SINGLE[ord(ch)] * int(n) for ch, n in re.findall(rb"([a-z])(\d+)", data)
    )


def manual_bytes(data):
    """Plain Python loop over the raw input bytes into a bytearray."""
    out = bytearray()
    extend = out.extend
    ch, n = 97, 0
    for b in data:
        if b > 96:
            extend(SINGLE[ch] * n)
            ch, n = b, 0
        elif b > 47:
            n = n * 10 + b - 48
    extend(SINGLE[ch] * n)
    return bytes(out)


def translate_zip(data):
    """Letters by deleting digits, counts by blanking letters; zip loop."""
    letters = data.translate(None, b"0123456789\n")
    counts = data.translate(LETTER_TO_SPACE).split()
    return b"".join([SINGLE[l] * int(c) for l, c in zip(letters, counts)])


def translate_map(data):
    """Same split, but every per-pair step is a C loop driven by map()."""
    letters = data.translate(None, b"0123456789\n")
    counts = data.translate(LETTER_TO_SPACE).split()
    return b"".join(
        map(bytes.__mul__, map(SINGLE.__getitem__, letters), map(int, counts))
    )


def chosen(data):
    """main.py's method, including its short-input shortcut and table build."""
    if len(data) < 4096:
        single = [b""] * 97 + b"a b c d e f g h i j k l m n o p q r s t u v w x y z".split()
        out, ch, n = [], 97, 0
        for b in data:
            if b > 96:
                out.append(single[ch] * n)
                ch, n = b, 0
            elif b > 47:
                n = n * 10 + b - 48
        out.append(single[ch] * n)
        return b"".join(out)
    table = bytes.maketrans(
        b"abcdefghijklmnopqrstuvwxyz0123456789\n",
        bytes(range(100, 126)) + bytes(range(10)) + bytes([100]),
    )
    repeats = [None] * 100 + [
        [letter * c for c in range(48)]
        for letter in b"a b c d e f g h i j k l m n o p q r s t u v w x y z".split()
    ]
    out = bytearray()
    extend = out.extend
    row = repeats[100]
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
    return out  # bytearray, as main.py writes it without a bytes() copy


FUNCS = [naive_str, regex_findall, manual_bytes, translate_zip,
         translate_map, chosen]


def gen(pairs, mode, rng):
    out, total, prev = [], 0, None
    for i in range(pairs):
        if mode == "ones":
            c = 1 if rng.random() < 0.9 else rng.randint(2, 60)
        elif mode == "one-digit":
            c = rng.randint(1, 9)
        elif mode == "two-digit":
            c = rng.randint(10, 13) if rng.random() > 0.05 else rng.randint(1, 9)
        elif mode == "repeated":
            c = rng.randint(1, 6)
        elif mode == "stretches":
            c = rng.randint(1, 3) if (i // 1000) % 2 == 0 else rng.randint(20, 400)
        elif mode == "long-tail":
            c = min(20000, int(1 / max(rng.random(), 1e-9))) \
                if rng.random() < 0.05 else rng.randint(1, 20)
        else:  # few-letters
            c = rng.randint(1, 12)
        if total + c > 990_000:
            c = 1
        total += c
        if mode == "repeated" and prev and rng.random() < 0.5:
            ch = prev
        elif mode == "few-letters":
            ch = rng.choice("abc")
        else:
            ch = chr(rng.randint(97, 122))
            while ch == prev:
                ch = chr(rng.randint(97, 122))
        prev = ch
        out.append(f"{ch}{c}")
    return ("".join(out) + "\n").encode()


def datasets():
    rng = random.Random(1)
    data = {
        "tiny (a3b2c1)": b"a3b2c1\n",
        "single-huge (k1000000)": b"k1000000\n",
        "synthetic ones 100k pairs": gen(100_000, "ones", rng),
        "synthetic one-digit 100k pairs": gen(100_000, "one-digit", rng),
        "synthetic two-digit 90k pairs": gen(90_000, "two-digit", rng),
        "synthetic repeated 100k pairs": gen(100_000, "repeated", rng),
        "synthetic few-letters 90k pairs": gen(90_000, "few-letters", rng),
        "synthetic stretches 100k pairs": gen(100_000, "stretches", rng),
        "synthetic long-tail 100k pairs": gen(100_000, "long-tail", rng),
    }
    if len(sys.argv) > 1:
        for name in ("p1-practice", "p2-large"):
            path = os.path.join(sys.argv[1], "input", name + ".in")
            with open(path, "rb") as fh:
                data[f"kit {name}"] = fh.read()
    return data


def main():
    gc.disable()
    for name, data in datasets().items():
        ref = chosen(data)
        for f in FUNCS:
            assert bytes(f(data)) == bytes(ref), (name, f.__name__)
        reps = 2000 if len(data) < 100 else 2
        rounds = 5 if len(data) < 100 else 9
        print(f"\n{name}: {len(data)} input bytes, {len(ref)} output bytes, "
              f"{reps} reps x {rounds} interleaved rounds")
        times = {f.__name__: [] for f in FUNCS}
        rng = random.Random(0)
        for _ in range(rounds):
            order = FUNCS[:]
            rng.shuffle(order)
            for f in order:
                t0 = time.process_time()
                for _ in range(reps):
                    f(data)
                times[f.__name__].append((time.process_time() - t0) / reps * 1000)
        for fname, ts in sorted(times.items(), key=lambda kv: statistics.median(kv[1])):
            print(f"  {fname:16s} min {min(ts):8.3f} ms   "
                  f"median {statistics.median(ts):8.3f} ms")


if __name__ == "__main__":
    main()
