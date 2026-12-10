#!/usr/bin/env python3
"""0/1 Knapsack Blitz -- fastest exact solver.

Reads a batch of 0/1 knapsack instances from stdin:
    T
    N W
    w1 v1
    ...
    wN vN
    (repeated T times)
and writes one line per case: the maximum total value fitting in W.

Exact optimal answers only. Standard library only, no network.

Strategy per case (chosen by estimated cost):
  * trivial cases: nothing fits / everything fits / zero-weight items.
  * meet-in-the-middle for small n when both DPs would be expensive.
  * weight DP  (dp[w] = best value)   when n*W is the cheaper DP.
  * value DP   (dp[v] = least weight)  when n*V is the cheaper DP.
  * branch-and-bound with an exact fractional-knapsack bound when
    both DPs are too large to run (huge W and huge V).

The DP inner loops are list comprehensions over slices, which run at
C speed in CPython; the whole program imports only sys and bisect.
"""

import sys
from bisect import bisect_right

# A DP is only attempted when its table fits in memory and its
# estimated cell count stays under this bound; otherwise the
# branch-and-bound fallback is used.
_DP_MAX_TABLE = 2_000_000
_DP_MAX_CELLS = 60_000_000


def _dp_weight(items, W):
    """dp[w] = max value with capacity exactly w (0/1, weight DP)."""
    dp = [0] * (W + 1)
    for wi, vi in items:
        dp[wi:] = [a if a >= b else b
                   for a, b in zip(dp[wi:],
                                   [x + vi for x in dp[:W + 1 - wi]])]
    return dp[W]


def _dp_value(items, total_value, W):
    """dp[v] = min weight achieving exactly value v; answer is the
    largest v with dp[v] <= W.  Unreachable entries stay > W."""
    INF = W + 1
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    for wi, vi in items:
        dp[vi:] = [a if a <= b else b
                   for a, b in zip(dp[vi:],
                                   [x + wi for x in dp[:total_value + 1 - vi]])]
    for v in range(total_value, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _mitm(items, W):
    """Meet-in-the-middle: enumerate both halves, keep each half's
    Pareto-optimal (weight, value) subsets, combine by binary search."""
    half = len(items) // 2

    def enum(part):
        subs = [(0, 0)]
        for wi, vi in part:
            subs += [(w + wi, v + vi) for w, v in subs if w + wi <= W]
        subs.sort()
        pw, pv = [], []
        best = -1
        for w, v in subs:
            if v > best:
                pw.append(w)
                pv.append(v)
                best = v
        return pw, pv

    lw, lv = enum(items[:half])
    rw, rv = enum(items[half:])
    best = 0
    for w, v in zip(lw, lv):
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > best:
                best = tot
    return best


def _branch_and_bound(items, W):
    """Exact DFS branch-and-bound. Items are sorted by value density;
    the bound at a node is the exact integer floor of the fractional
    knapsack relaxation, computed with prefix sums + binary search,
    so pruning never cuts the optimum."""
    items = sorted(items, key=lambda it: it[1] / it[0], reverse=True)
    n = len(items)
    pref_w = [0] * (n + 1)
    pref_v = [0] * (n + 1)
    for i, (w, v) in enumerate(items):
        pref_w[i + 1] = pref_w[i] + w
        pref_v[i + 1] = pref_v[i] + v

    # Greedy incumbent (density order).
    best = 0
    rem = W
    for w, v in items:
        if w <= rem:
            rem -= w
            best += v

    def bound(idx, rem, cur):
        # Largest j with pref_w[j] - pref_w[idx] <= rem.
        lo, hi = idx, n
        base = pref_w[idx]
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if pref_w[mid] - base <= rem:
                lo = mid
            else:
                hi = mid - 1
        j = lo
        total = cur + (pref_v[j] - pref_v[idx])
        used = pref_w[j] - base
        if j < n:
            total += (rem - used) * items[j][1] // items[j][0]
        return total

    # Iterative DFS; include-branch is pushed last so it runs first.
    stack = [(0, W, 0)]
    while stack:
        idx, rem, cur = stack.pop()
        if bound(idx, rem, cur) <= best:
            continue
        if idx == n:
            if cur > best:
                best = cur
            continue
        w, v = items[idx]
        stack.append((idx + 1, rem, cur))
        if w <= rem:
            stack.append((idx + 1, rem - w, cur + v))
    return best


def solve_case(items, W):
    """items: list of (weight, value) as read. Returns the optimum."""
    zero = 0
    kept = []
    for w, v in items:
        if w == 0:
            if v > 0:
                zero += v
        elif v > 0 and w <= W:
            kept.append((w, v))
    if not kept:
        return zero
    total_w = 0
    total_v = 0
    for w, v in kept:
        total_w += w
        total_v += v
    if total_w <= W:
        return zero + total_v

    n = len(kept)
    cost_w = n * (W + 1)
    cost_v = n * (total_v + 1)

    if n <= 34:
        # Meet-in-the-middle costs ~2^(n/2) subset steps; use it only
        # when it is clearly cheaper than either DP.
        if (1 << (n // 2 + 1)) * 6 < (cost_w if cost_w < cost_v else cost_v):
            return zero + _mitm(kept, W)

    if cost_w <= cost_v:
        if W <= _DP_MAX_TABLE and cost_w <= _DP_MAX_CELLS:
            return zero + _dp_weight(kept, W)
        if total_v <= _DP_MAX_TABLE and cost_v <= _DP_MAX_CELLS:
            return zero + _dp_value(kept, total_v, W)
    else:
        if total_v <= _DP_MAX_TABLE and cost_v <= _DP_MAX_CELLS:
            return zero + _dp_value(kept, total_v, W)
        if W <= _DP_MAX_TABLE and cost_w <= _DP_MAX_CELLS:
            return zero + _dp_weight(kept, W)
    return zero + _branch_and_bound(kept, W)


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    t = data[0]
    pos = 1
    out = []
    for _ in range(t):
        if pos + 1 >= len(data):
            break
        n = data[pos]
        W = data[pos + 1]
        pos += 2
        items = [(data[pos + 2 * i], data[pos + 2 * i + 1])
                 for i in range(n)]
        pos += 2 * n
        out.append(str(solve_case(items, W)))
    sys.stdout.write("\n".join(out))
    if out:
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
