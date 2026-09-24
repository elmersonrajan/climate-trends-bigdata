#!/usr/bin/env python3
"""MapReduce job 1 — reducer: combine partial (sum, count) per year into the mean.

Input (sorted by key): "<year>\t<sum>\t<count>"
Output:                "<year>\t<avg_temp>\t<readings>"
"""
import sys


def reduce_lines(lines):
    current, s, n = None, 0.0, 0
    for line in lines:
        year, part_sum, part_n = line.rstrip("\n").split("\t")
        if year != current:
            if current is not None:
                yield f"{current}\t{s / n:.4f}\t{n}"
            current, s, n = year, 0.0, 0
        s += float(part_sum)
        n += int(part_n)
    if current is not None:
        yield f"{current}\t{s / n:.4f}\t{n}"


if __name__ == "__main__":
    for out in reduce_lines(sys.stdin):
        print(out)
