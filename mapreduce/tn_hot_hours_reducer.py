#!/usr/bin/env python3
"""MapReduce job 2 - reducer: total extreme-heat hours per district-year.

Input (sorted by key): "<district>\t<year>\t<hot_hours>\t<max_temp>\t<hours>"
Output:                "<district>\t<year>\t<hot_hours>\t<max_temp>\t<hours>"

Only years with at least 8000 hourly readings are emitted, so an incomplete
year cannot appear to have unusually few hot hours.
"""
import sys

MIN_HOURS = 8000


def reduce_lines(lines):
    current, hot, hi, n = None, 0, None, 0

    def emit():
        if n < MIN_HOURS:
            return None
        d, y = current
        return f"{d}\t{y}\t{hot}\t{hi:.1f}\t{n}"

    for line in lines:
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 5:
            continue
        d, y, h, mx, cnt = parts[:5]
        key = (d, y)
        if key != current:
            if current is not None:
                out = emit()
                if out:
                    yield out
            current, hot, hi, n = key, 0, None, 0
        hot += int(h)
        n += int(cnt)
        if mx != "None":
            v = float(mx)
            hi = v if hi is None else max(hi, v)
    if current is not None:
        out = emit()
        if out:
            yield out


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in reduce_lines(sys.stdin):
        print(line)
