"""Fastest run-length encoder.

Reads the only file in the input directory (MAKEFUN_INPUT_DIR, else
/input), a line of lowercase letters, and writes its run-length
encoding to the same-named file (with a .out suffix) in the output
directory (MAKEFUN_OUTPUT_DIR, else /output).  Each maximal run of
the same letter becomes that letter followed by the run's length in
decimal, with no separators: aaabbc -> a3b2c1, abcd -> a1b1c1d1,
zzzzzzzzzz -> z10.

Method: instead of walking the letters in Python, the whole line is
processed with a handful of C-speed passes over bytes and big
integers.  Viewing the line as a little-endian integer, XOR with
itself shifted by one byte leaves a zero byte exactly where a letter
equals the next one, so the nonzero bytes mark the last letter of
each run.  Splitting that marker string on its markers gives one
piece per run whose length is the run length minus one, and AND-ing
the line with the markers keeps just the run letters.  The letters
and the count digits are then interleaved with slice assignment.
Runs of ten or more get a placeholder digit that is replaced by the
full decimal count afterwards; there are only ever a few of those
compared with the total number of runs.
"""

import os

# Translation tables, indexed by byte value.
# _NONZERO_TO_FF: 0 -> 0, anything else -> 0xFF (run-end markers).
_NONZERO_TO_FF = b"\x00" + b"\xff" * 255
# _LENGTH_TO_DIGIT: run length minus one -> its digit, for lengths
# 1..9; longer runs map to a placeholder fixed up later.
_LENGTH_TO_DIGIT = b"123456789" + b"#" * 247
# _LENGTH_TO_MARKER: 0xFF where the run length minus one is at
# least 9 (a run of ten or more), else 0.
_LENGTH_TO_MARKER = b"\x00" * 9 + b"\xff" * 247
# Decimal text for counts below 100, used when fixing up long runs.
_COUNT_TEXT = [str(count).encode() for count in range(100)]


def encode(data):
    """Return the run-length encoding of lowercase-letter bytes,
    with a trailing newline."""
    size = len(data)
    number = int.from_bytes(data, "little")

    # A byte of the XOR is zero exactly where a letter equals the
    # following letter; the last byte is the last letter itself,
    # which is nonzero.  So 0xFF marks each run's last letter.
    markers = (number ^ (number >> 8)).to_bytes(size, "little")
    markers = markers.translate(_NONZERO_TO_FF)

    # One piece per run: the zero bytes before its marker, so each
    # piece's length is the run length minus one.  The split also
    # yields a trailing empty piece after the final marker.
    pieces = markers.split(b"\xff")
    del pieces[-1]
    runs = len(pieces)
    lengths = list(map(len, pieces))

    # Keep only the marked letters, dropping the zero bytes between
    # them.  Deleting by replacement is faster when almost every
    # letter is marked; translation is faster when many are not.
    marked = (number & int.from_bytes(markers, "little")).to_bytes(size, "little")
    if runs * 10 > size * 9:
        letters = marked.replace(b"\x00", b"")
    else:
        letters = marked.translate(None, b"\x00")

    # One digit per run, with '#' standing in for counts of ten or
    # more.  A run longer than 256 letters overflows a byte, so for
    # those the low byte of each length gives the digit and a
    # separate marker string (built by folding the high bytes of
    # each length down into its low byte with big-integer shifts)
    # records which runs need their full count written out.
    fixups = None
    needle = b"#"
    try:
        digits = bytes(lengths).translate(_LENGTH_TO_DIGIT)
    except ValueError:
        from array import array

        packed = array("I", lengths).tobytes()
        low = packed[0::4]
        digits = low.translate(_LENGTH_TO_DIGIT)
        high = int.from_bytes(packed, "little")
        high &= int.from_bytes(b"\x00\xff\xff\xff" * runs, "little")
        folded = (high | (high >> 8) | (high >> 16) | (high >> 24))
        folded = folded.to_bytes(4 * runs, "little")[0::4]
        marker = int.from_bytes(folded.translate(_NONZERO_TO_FF), "little")
        marker |= int.from_bytes(low.translate(_LENGTH_TO_MARKER), "little")
        fixups = marker.to_bytes(runs, "little")
        needle = b"\xff"
    if fixups is None:
        fixups = digits

    # Interleave letters and digits: letter, digit, letter, digit.
    out = bytearray(2 * runs + 1)
    out[0:2 * runs:2] = letters
    out[1:2 * runs:2] = digits
    out[-1] = 10  # newline

    # Replace each placeholder digit with the run's full count,
    # copying the stretches between placeholders in bulk.
    pos = fixups.find(needle)
    if pos == -1:
        return out
    parts = []
    last = 0
    while pos != -1:
        parts.append(out[last:2 * pos + 1])
        count = lengths[pos] + 1
        if count < 100:
            parts.append(_COUNT_TEXT[count])
        else:
            parts.append(str(count).encode())
        last = 2 * pos + 2
        pos = fixups.find(needle, pos + 1)
    parts.append(out[last:])
    return b"".join(parts)


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(input_dir)[0]

    # The input is at most 900,000 letters plus its line ending.
    fd = os.open(input_dir + "/" + name, os.O_RDONLY)
    data = os.read(fd, 1000001)
    if len(data) == 1000001:
        chunks = [data]
        while True:
            chunk = os.read(fd, 1000001)
            if not chunk:
                break
            chunks.append(chunk)
        data = b"".join(chunks)
    os.close(fd)

    # Strip the line ending (LF, CRLF, or none) so it is never
    # counted as a run.
    if data[-1:] == b"\n":
        data = data[:-1]
    if data[-1:] == b"\r":
        data = data[:-1]

    result = encode(data)

    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    fd = os.open(output_dir + "/" + out_name,
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    view = memoryview(result)
    while view:
        view = view[os.write(fd, view):]
    os.close(fd)


if __name__ == "__main__":
    main()
