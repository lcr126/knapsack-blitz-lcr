#!/usr/bin/env python3
"""Test harness for main.py: correctness vs brute force on small cases,
edge cases, forced-path tests for each algorithm, I/O test via
subprocess, and timing benchmarks. Run: python3 tests/test_solver.py
"""
import random
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main  # noqa: E402


def brute(items, W):
    best = 0
    n = len(items)
    for mask in range(1 << n):
        w = v = 0
        for i in range(n):
            if mask >> i & 1:
                w += items[i][0]
                v += items[i][1]
        if w <= W and v > best:
            best = v
    return best


def check(items, W, label=""):
    got = main.solve_case(list(items), W)
    want = brute(items, W)
    assert got == want, f"{label}: got {got} want {want} items={items} W={W}"
    return got


def test_random_small():
    rng = random.Random(12345)
    cases = 0
    for trial in range(200):
        n = rng.randint(0, 14)
        W = rng.randint(0, 60)
        items = [(rng.randint(0, 25), rng.randint(-5, 30)) for _ in range(n)]
        check(items, W, f"random-small#{trial}")
        cases += 1
    print(f"random small (n<=14, incl. zero/negative values): {cases} cases OK")


def test_edge():
    assert main.solve_case([], 10) == 0
    assert main.solve_case([(5, 10)], 0) == 0
    assert main.solve_case([(0, 7), (0, 3), (5, 10)], 5) == 20  # zero-weight
    assert main.solve_case([(0, -5), (5, 10)], 5) == 10  # zero-weight negative
    assert main.solve_case([(0, 0), (5, 10)], 5) == 10
    assert main.solve_case([(100, 50)], 10) == 0  # heavier than capacity
    assert main.solve_case([(5, 0), (5, 10)], 5) == 10  # zero value
    assert main.solve_case([(5, -1), (5, 10)], 5) == 10  # negative value
    assert main.solve_case([(3, 10), (5, 10)], 8) == 20  # equal values, both fit
    assert main.solve_case([(3, 10), (5, 10)], 7) == 10  # tie, one fits
    assert main.solve_case([(2, 3), (3, 4), (4, 5), (5, 6)], 5) == 7
    assert main.solve_case([(1, 1)] * 10, 5) == 5  # duplicates
    assert main.solve_case([(10, 100), (20, 1)], 10) == 100
    assert main.solve_case([(4, 9), (4, 9), (4, 9)], 8) == 18
    print("edge cases OK")


def test_forced_paths():
    rng = random.Random(999)
    # MITM internals vs brute force (n <= 22) and vs weight DP (n <= 34).
    for _ in range(12):
        n = rng.randint(5, 16)
        items = [(rng.randint(1, 10**6), rng.randint(1, 10**6)) for _ in range(n)]
        assert main._mitm(list(items), 10**9) == brute(items, 10**9)
    for _ in range(20):
        n = rng.randint(23, 34)
        items = [(rng.randint(1, 200), rng.randint(1, 200)) for _ in range(n)]
        assert main._mitm(list(items), 2000) == main._dp_weight(list(items), 2000)
    print("MITM path: OK vs brute force (n<=16) and vs weight DP (n<=34)")
    # Value-DP internals vs brute force (small n, huge W, tiny values).
    for _ in range(12):
        n = rng.randint(5, 16)
        items = [(rng.randint(1, 10**9), rng.randint(1, 20)) for _ in range(n)]
        V = sum(v for _, v in items)
        assert main._dp_value(list(items), V, 10**9) == brute(items, 10**9)
    # Value-DP routing on larger n, answer known by construction:
    # equal weights -> take the k most valuable that fit.
    for _ in range(20):
        n = rng.randint(40, 80)
        w0 = 1000
        k = rng.randint(1, n)
        vals = [rng.randint(1, 20) for _ in range(n)]
        items = [(w0, v) for v in vals]
        want = sum(sorted(vals, reverse=True)[:k])
        assert main.solve_case(list(items), w0 * k) == want
    print("value-DP path: OK vs brute force and vs known answers (n=40..80)")
    # Weight-DP internals vs brute force (small n, huge values, small W).
    for _ in range(12):
        n = rng.randint(5, 16)
        items = [(rng.randint(1, 50), rng.randint(1, 10**9)) for _ in range(n)]
        assert main._dp_weight(list(items), 500) == brute(items, 500)
    # Weight-DP routing on larger n, answer known by construction:
    # equal (large) values -> take the lightest that fit.
    for _ in range(20):
        n = rng.randint(40, 80)
        ws = [rng.randint(1, 50) for _ in range(n)]
        items = [(w, 10**6) for w in ws]
        W = rng.randint(50, 500)
        want = 0
        tot = 0
        for w in sorted(ws):
            if tot + w <= W:
                tot += w
                want += 10**6
        assert main.solve_case(list(items), W) == want
    print("weight-DP path: OK vs brute force and vs known answers (n=40..80)")
    # Branch-and-bound internals vs brute force (n <= 20) and vs DP.
    for _ in range(10):
        items = [(rng.randint(1, 100), rng.randint(1, 100)) for _ in range(16)]
        assert main._branch_and_bound(list(items), 1000) == brute(items, 1000)
    for _ in range(15):
        n = rng.randint(36, 45)
        items = [(rng.randint(1, 10**6), rng.randint(1, 10**6)) for _ in range(n)]
        items2 = [(w % 97 + 1, v % 89 + 1) for (w, v) in items]
        assert main._branch_and_bound(list(items2), 1000) == \
            main._dp_weight(list(items2), 1000)
    print("branch-and-bound path: OK vs brute force and vs weight DP")


def test_io():
    inp = (
        "5\n"
        "4 5\n2 3\n3 4\n4 5\n5 6\n"
        "0 10\n"
        "3 0\n0 7\n5 10\n1 1\n"
        "1 10\n10 100\n"
        "3 8\n3 10\n5 10\n4 9\n"
    )
    want = "7\n0\n7\n100\n20\n"  # last case: (3,10)+(5,10)=20 fits in 8
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent.parent / "main.py")],
        input=inp.encode(), capture_output=True, timeout=30)
    assert proc.returncode == 0, proc.stderr.decode()
    assert proc.stdout.decode() == want, f"got {proc.stdout.decode()!r} want {want!r}"
    print("I/O test (subprocess, exact grader format): OK")


def bench():
    rng = random.Random(7)
    cases = [
        ("many items, small W", 2000, 20000,
         [(rng.randint(1, 20000), rng.randint(1, 1000)) for _ in range(2000)]),
        ("medium n, medium W", 300, 100000,
         [(rng.randint(1, 100000), rng.randint(1, 1000)) for _ in range(300)]),
        ("small n, huge W (MITM)", 34, 10**9,
         [(rng.randint(1, 10**6), rng.randint(1, 10**6)) for _ in range(34)]),
        ("huge W, tiny values (value DP)", 500, 10**9,
         [(rng.randint(1, 10**9), rng.randint(1, 10)) for _ in range(500)]),
    ]
    for label, n, W, items in cases:
        t0 = time.perf_counter()
        ans = main.solve_case(list(items), W)
        dt = time.perf_counter() - t0
        print(f"bench {label}: n={n} W={W} -> {ans} in {dt:.3f}s")
    # End-to-end: 20 mixed cases through stdin.
    lines = ["20"]
    for _ in range(20):
        n = rng.randint(50, 300)
        W = rng.randint(1000, 30000)
        lines.append(f"{n} {W}")
        for _ in range(n):
            lines.append(f"{rng.randint(1, W)} {rng.randint(1, 1000)}")
    inp = "\n".join(lines) + "\n"
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, str(Path(__file__).resolve().parent.parent / "main.py")],
        input=inp.encode(), capture_output=True, timeout=60)
    dt = time.perf_counter() - t0
    assert proc.returncode == 0
    assert len(proc.stdout.decode().strip().split("\n")) == 20
    print(f"bench end-to-end 20 mixed cases via stdin: {dt:.3f}s")


if __name__ == "__main__":
    test_random_small()
    test_edge()
    test_forced_paths()
    test_io()
    bench()
    print("ALL TESTS PASSED")
