#!/usr/bin/env python3
"""MapReduce job 2 — reducer: keep the overall coldest and hottest month per country.

Input (sorted by key): "<country>\t<min>\t<min_date>\t<max>\t<max_date>\t<count>"
Output:                "<country>\t<min>\t<min_date>\t<max>\t<max_date>\t<range>\t<readings>"
"""
import sys


def reduce_lines(lines):
    current, acc = None, None

    def emit():
        lo, lo_dt, hi, hi_dt, n = acc
        return f"{current}\t{lo:.3f}\t{lo_dt}\t{hi:.3f}\t{hi_dt}\t{hi - lo:.3f}\t{n}"

    for line in lines:
        country, lo, lo_dt, hi, hi_dt, n = line.rstrip("\n").split("\t")
        lo, hi, n = float(lo), float(hi), int(n)
        if country != current:
            if current is not None:
                yield emit()
            current, acc = country, [lo, lo_dt, hi, hi_dt, 0]
        if lo < acc[0]:
            acc[0], acc[1] = lo, lo_dt
        if hi > acc[2]:
            acc[2], acc[3] = hi, hi_dt
        acc[4] += n
    if current is not None:
        yield emit()


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for out in reduce_lines(sys.stdin):
        print(out)
