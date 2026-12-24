# rle-decoder-fast

[![make.fun](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/spn9997/rle-decoder-fast/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/spn9997/rle-decoder-fast/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)

Entry for the make.fun bounty **Fastest Run-Length Decoder in Python 3.13**
(`u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8`): decode one
run-length encoded line such as `a3b2c1` into `aaabbc`, exactly, with as
little CPU time as possible. Free entry; prizes $0.81 / $0.55 / $0.40 /
$0.25 for the four fastest entries that pass every hidden test.

## How it runs

Per the kit rules, the grader runs `python3 -P -s /bot/main.py` (Python
3.13, standard library only, offline) with the test in `/input/<id>.in` and
expects the decoded string plus a single LF in `/output/<id>.out` — stdin is
empty and stdout is not read. `main.py` therefore reads the one file in
`/input` with a single `os.read` and writes the answer with `os.write`. If
`/input` is absent or empty it falls back to stdin/stdout, as the original
brief described, which is also how the tests drive it.

Input bounds: 1 to 100,000 pairs, counts of 1 to 1,000,000, at most
1,000,000 decoded letters, one trailing LF. Adjacent pairs may repeat a
letter (`a2a3` → `aaaaa`).

## Algorithm

No `re` import — loading it costs more CPU than decoding a whole test.

- **Short lines** (< 4 KiB) take a plain loop over the raw bytes.
- **Long lines** are first translated with `bytes.translate` so letters
  become values 100–125, digits become their numeric values 0–9, and the
  trailing newline becomes 100, a sentinel "letter" that flushes the last
  run. One pass then accumulates each count (`n = n * 10 + digit`) and
  appends each run to a `bytearray` from a precomputed table of
  `letter * count` for counts under 48; larger counts multiply the single
  letter. The `try`/`except` around the table lookup is zero-cost until it
  raises (Python 3.11+), so the common case pays no comparison.

This beat the obvious alternatives in local benchmarks: a regex
`findall`, a `str` character scan, a plain byte loop, and
translate/split/zip or `map`-driven expansion (splitting out 100k count
tokens and converting each with `int()` costs more than accumulating counts
digit by digit once digits are already numeric values).

## Benchmarks

`benchmark.py` compares the strategies on seeded synthetic lines shaped
like the hidden tests (100k pairs; ones / one-digit / two-digit / repeated
letters / few letters / stretches / long-tail count distributions) and,
given the kit's `examples/` directory, on the public practice lines.
Decode-only CPU time, interleaved rounds, local Python 3.12.3 (grader:
3.13); `chosen` includes building its tables on every call, as `main.py`
does once per run. Median ms:

| input | chosen | manual byte loop | translate+zip | translate+map | naive str | regex findall |
|---|---|---|---|---|---|---|
| kit p1-practice (72k pairs, 523k out) | **8.79** | 11.79 | 14.91 | 17.15 | 18.01 | 30.53 |
| kit p2-large (100k pairs, 1M out) | **11.51** | 15.83 | 20.27 | 23.55 | 25.51 | 41.94 |
| synthetic ones (100k pairs) | **11.20** | 14.46 | 16.70 | 20.58 | 20.64 | 36.04 |
| synthetic one-digit (100k pairs) | **10.91** | 15.28 | 19.34 | 23.08 | 24.56 | 39.53 |
| synthetic two-digit (90k pairs) | **12.16** | 18.84 | 21.65 | 24.00 | 27.78 | 40.22 |
| synthetic long-tail (100k pairs) | **14.15** | 19.58 | 26.56 | 29.80 | 30.45 | 47.74 |

So on large lines the chosen method is about 1.35× the plain byte loop,
1.8× translate+zip, 2.2× the naive string scan, and 3.6× regex `findall`
(before counting regex's import cost, which the grader's null-entry control
does not subtract). Whole-process runs in grader file mode locally
(interleaved with a do-nothing entry, median CPU net of it): p1-practice
≈ 11 ms, p2-large ≈ 15–16 ms on this shared VM; absolute numbers will
differ on the grader, the ranking is what the benchmark measures.

Reproduce:

```sh
python3 benchmark.py                 # synthetic lines only
python3 benchmark.py path/to/kit/examples   # plus p1-practice / p2-large
```

## Tests

```sh
python3 -m unittest discover -s tests -v
```

Covers both brief examples, the largest single count (`k1000000`), the
kit's edge line (adjacent repeated letters, zeros inside counts, counts up
to 9999), all 26 letters, no trailing newline, empty input, exact output
bytes (single trailing LF), and 100,000 pairs decoding to exactly
1,000,000 letters. All six public kit examples were also verified
byte-for-byte in grader file mode (`/input/<id>.in` → `/output/<id>.out`).

## Disclosure

Built with AI assistance (Muse) for Sreejith P N (GitHub `spn9997`);
algorithm choice and timings above are from the included benchmark, run
locally. MIT licensed — see `LICENSE`.
