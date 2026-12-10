# knapsack-blitz-kiko

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/kiko719/knapsack-blitz-kiko/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/kiko719/knapsack-blitz-kiko/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Adaptive hybrid exact 0/1 knapsack solver for the
[0/1 Knapsack Blitz: Fastest Solver Wins](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
bounty on make.fun. One Python 3.13 program, standard library only, no
network. It reads a batch from `/input/<id>.in` and writes one optimal
value per case to `/output/<id>.out`.

## Run it

```sh
python3 main.py
```

## How it works

Per case, a cost-model router measures the cheapest exact method and runs
it — it classifies by measured cell-work, not by family label:

- **All items fit** → their total value.
- **DP over capacities** when `n·W` is small (single list comprehension
  per item; measured ~2× faster than two C-level `map` passes).
- **DP over values** when `n·Σvalue` is small.
- **Meet-in-the-middle** with Pareto-pruned subset lists when `n` is small.
- **Branch-and-bound** fallback with an integer-only fractional bound
  (floor division; no float in any pruning decision — a float bound would
  risk pruning the true optimum).

## Measured locally (Python 3.12, this VM)

| Batch | Wall | Peak RSS |
|---|---|---|
| Kit ex1/ex2/ex3 | 0.03 s each | 13 MB |
| Kit p1-practice (20 cases) | 0.119 s | 13 MB |
| 300 random cases vs brute force | 0.032 s | 13 MB |
| 1,500 small random cases vs brute force | 0.045 s | 21 MB |
| Greedy-killer: 50 near-equal-ratio + decoy cases | 0.053 s | 13 MB |
| Greedy-killer: 5× (N=150, W=8000, value≈weight+800) | 0.456 s (~91 ms/case) | 14 MB |
| MITM zone: N=26/28/30, weights 10¹¹–10¹² | 0.127 s | 17 MB |
| Value-DP zone: 2× (N=500, values 1–4) | 0.164 s | 17 MB |
| All-fit: 3× 15,000 items | 0.065 s | 21 MB |
| N=20,000, W=60 | 0.135 s | 21 MB |
| N=20,000, W=4000, 250 usable | 0.093 s | 21 MB |
| 20 mid cases (N=80–120, W=500–800) | 0.177 s | 21 MB |
| 12 hand-made edge cases | 0.030 s | 21 MB |

All batches byte-identical across two runs (deterministic). The grader runs
~4–5× slower than this machine with 1.0–1.6 s caps per hidden test, so the
worst measured case (~91 ms) still leaves a wide margin.

---

<sub>Entered on [make.fun](https://make.fun/?ref=kiko719&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
