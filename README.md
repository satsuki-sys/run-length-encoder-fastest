# Fastest Run-Length Encoder

[![make.fun](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/satsuki-sys/run-length-encoder-fastest/rank.svg)](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/satsuki-sys/run-length-encoder-fastest/reward.svg)](https://make.fun/c/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

Referral: 27qytqes

A Python 3.13 program that reads a line of lowercase letters from the
only file in the input directory (`MAKEFUN_INPUT_DIR`, else `/input`)
and writes its run-length encoding to the matching `.out` file in the
output directory (`MAKEFUN_OUTPUT_DIR`, else `/output`). Each maximal
run of the same letter becomes that letter followed by the run's
length in decimal, with no separators: `aaabbc` becomes `a3b2c1`,
`abcd` becomes `a1b1c1d1`, and `zzzzzzzzzz` becomes `z10`.

Instead of walking the letters in Python, the whole line is processed
with a handful of C-speed passes over bytes and big integers. Viewing
the line as a little-endian integer, XOR with itself shifted by one
byte leaves a zero byte exactly where a letter equals the next one,
so the nonzero bytes mark the last letter of each run. Splitting that
marker string on its markers gives one piece per run whose length is
the run length minus one, and AND-ing the line with the markers keeps
just the run letters. The letters and the count digits are then
interleaved with slice assignment, and runs of ten or more have their
placeholder digit replaced by the full decimal count.

Run it as the grader does:

```
python3 -P -s main.py
```
