# knapsack-blitz-lcr

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/lcr126/knapsack-blitz-lcr/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/lcr126/knapsack-blitz-lcr/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

A fast, exact 0/1 knapsack solver in Python 3.13, standard library only.
It reads a batch of instances from stdin — first line `T`, then per case
a line `N W` followed by `N` lines of `weight value` — and writes one
line per case: the maximum total value fitting in capacity `W`.

## Run it

```sh
python3 main.py < cases.txt
```

Example:

```sh
printf '2\n4 5\n2 3\n3 4\n4 5\n5 6\n3 8\n3 10\n5 10\n4 9\n' | python3 main.py
# 7
# 19
```

## How it is fast

The grader times CPU time, so every case picks the cheapest exact
method for its shape, and the hot loops run as list comprehensions
over slices (C speed in CPython):

- **Trivial cases first** — zero-weight items are always taken,
  non-positive values and overweight items are dropped, and if
  everything fits the answer is just the sum.
- **Meet-in-the-middle** for small `n` when both DPs would be
  expensive (huge capacity *and* huge total value).
- **Weight DP** (`dp[w]` = best value) when `n * W` is the cheaper
  table, **value DP** (`dp[v]` = least weight) when `n * V` is.
- **Branch-and-bound** with an exact integer fractional-knapsack
  bound (prefix sums + binary search) when both DP tables are too
  large to run.

Only `sys` and `bisect` are imported, input is read in one gulp with
`sys.stdin.buffer.read().split()`, and answers are exact — no
heuristics, no approximation.

## Test it

```sh
python3 tests/test_solver.py
```

The harness checks the solver against brute force on hundreds of
small random cases (including zero/negative weights and values),
exercises each algorithm path separately, and benchmarks larger
cases end to end.

---

<sub>Entered on [make.fun](https://make.fun/?ref=4ynzjbh4&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
