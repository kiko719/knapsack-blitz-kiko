# 0/1 Knapsack Blitz — Fastest Solver Wins

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/kiko719/knapsack-blitz-kiko/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/kiko719/knapsack-blitz-kiko/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver in Python 3.13, standard library only, built for
the [make.fun bounty](https://make.fun/competitions/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
**0/1 Knapsack Blitz: Fastest Solver Wins** (`u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313`,
fee $0, prize $2, deadline 12 Dec 2026 05:00 WIB).

## How it runs

The entry reads the batch from `/input/<id>.in` and writes one answer line
per case to `/output/<id>.out` (standard input/output only as a local-test
fallback). Input format: first line `T`, then per case a line `N W` followed
by `N` lines of `weight value`. Every answer is the exact optimal integer
value.

## Method

A per-case cost-model router picks the cheapest exact method:

- **All fit** — usable items' total weight ≤ `W`: answer is their total value.
- **DP over capacities** — when `n · W` is small.
- **DP over values** — when `n · Σv` is small.
- **Meet in the middle** — when `n` is small; both halves Pareto-pruned,
  the right half binary-searched.
- **Branch and bound** — fallback, with a fractional upper bound computed
  with integers only (no floats in the pruning).

Each DP runs one list comprehension per item. Standard library only
(`os`, `sys`, `bisect`, `functools`).

## Example output

Input (`ex2-brief` from the kit):

```
2
1 5
10 100
2 7
3 5
4 6
```

Output, character for character:

```
0
11
```

(The second case's two items weigh 3 + 4 = 7, exactly `W`, and are worth
5 + 6 = 11.)

## Tests

```sh
python3 tests/run_tests.py
```

Covers the kit examples, 1,800 random small cases vs brute force,
greedy-killer cases, the meet-in-the-middle zone (N = 26/28/30), large
cases (N = 20,000 with W = 60; 15,000 all-fit items), edge cases
(N = 0, W = 0, value 0, equal items, W = 10^18, weights of 10^12),
determinism (two runs byte-identical) and peak RSS.

## License

MIT — see [LICENSE](LICENSE).
