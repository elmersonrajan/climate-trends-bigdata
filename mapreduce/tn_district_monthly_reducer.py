#!/usr/bin/env python3
"""MapReduce job 1 - reducer: combine partial sums into district-month means.

Input (sorted by key): "<district>\t<year>\t<month>\t<sum>\t<n>\t<rain>\t<min>\t<max>"
Output:                "<district>\t<year>\t<month>\t<avg_temp>\t<min>\t<max>\t<rain>\t<hours>"

A month needs at least 672 hourly readings (28 days) to be emitted, so a
partial month at the end of the archive cannot pass as a complete one.
"""
import sys

MIN_HOURS = 672


def reduce_lines(lines):
    current, acc = None, None

    def emit():
        s, n, rain, lo, hi = acc
        if n < MIN_HOURS:
            return None
        d, y, m = current
        return (f"{d}\t{y}\t{m}\t{s / n:.3f}\t{lo:.1f}\t{hi:.1f}\t{rain:.1f}\t{n}")

    for line in lines:
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 8:
            continue
        d, y, m, s, n, rain, lo, hi = parts[:8]
        key = (d, y, m)
        s, n, rain = float(s), int(n), float(rain)
        lo = None if lo == "None" else float(lo)
        hi = None if hi == "None" else float(hi)
        if key != current:
            if current is not None:
                out = emit()
                if out:
                    yield out
            current, acc = key, [0.0, 0, 0.0, None, None]
        acc[0] += s
        acc[1] += n
        acc[2] += rain
        if lo is not None:
            acc[3] = lo if acc[3] is None else min(acc[3], lo)
        if hi is not None:
            acc[4] = hi if acc[4] is None else max(acc[4], hi)
    if current is not None:
        out = emit()
        if out:
            yield out


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in reduce_lines(sys.stdin):
        print(line)
