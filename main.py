"""0/1 Knapsack Blitz -- exact solver, Python 3.13, standard library only.

Reads the batch of cases from /input/<id>.in and writes one answer line
per case to /output/<id>.out. When /input is absent (local testing) it
reads standard input and writes to standard output instead.

Method router, per case (n = usable items, those with weight <= W):
  (a) every usable item fits        -> answer is their total value
  (b) n * W small                   -> DP over capacities
  (c) n * total value small         -> DP over values
  (d) n small                       -> meet in the middle, Pareto-pruned
  (e) otherwise                     -> branch and bound, fractional bound
                                        computed with integers only
The router estimates the work of each applicable method and runs the
cheapest one, so every case the rules guarantee is answered fast.
"""

import os
import sys
from bisect import bisect_right
from functools import cmp_to_key

INF = 1 << 62
# A DP array is only built while its size stays in this range; the rules
# guarantee at least one of the four bounds holds for every case.
DP_LIMIT = 2000000


def dp_capacity(items, W):
    """Max value for each capacity 0..W; one list comprehension per item."""
    dp = [0] * (W + 1)
    for w, v in items:
        dp[w:] = [x if x >= y else y
                  for x, y in zip(dp[w:], map(v.__add__, dp))]
    return dp[W]


def dp_value(items, W, total_v):
    """Min weight for each achievable value; answer is the largest value
    whose minimum weight fits in W."""
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        dp[v:] = [x if x <= y else y
                  for x, y in zip(dp[v:], map(w.__add__, dp))]
    best = 0
    for val, wt in enumerate(dp):
        if wt <= W:
            best = val
    return best


def _subsets(part, W):
    """All (weight, value) pairs of a half, pruned to weight <= W."""
    subs = [(0, 0)]
    for w, v in part:
        subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
    return subs


def meet_in_middle(items, W):
    """Split in two halves, Pareto-prune the right half, binary-search it."""
    half = len(items) // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    # Pareto-prune both halves (weight asc, value desc, then keep only
    # strictly increasing values): a pair another pair beats on both
    # weight and value can never be part of an optimum.
    left.sort(key=lambda p: (p[0], -p[1]))
    pruned_left = []
    best = -1
    for w, v in left:
        if v > best:
            best = v
            pruned_left.append((w, v))
    left = pruned_left
    right.sort(key=lambda p: (p[0], -p[1]))
    rw = []
    rv = []
    best = -1
    for w, v in right:
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)
    ans = 0
    for w, v in left:
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            tot = v + rv[i]
            if tot > ans:
                ans = tot
    return ans


def _density_cmp(a, b):
    """Order by value per weight, descending, with integers only."""
    left = a[1] * b[0]
    right = b[1] * a[0]
    if left > right:
        return -1
    if left < right:
        return 1
    return b[1] - a[1]


def branch_and_bound(items, W):
    """Depth-first search with a fractional upper bound computed with
    integers only (no floats anywhere in the pruning)."""
    ordered = sorted(items, key=cmp_to_key(_density_cmp))
    n = len(ordered)
    best = 0
    # Stack entries: (index, remaining capacity, value so far).
    stack = [(0, W, 0)]
    while stack:
        i, rem, val = stack.pop()
        if i >= n:
            if val > best:
                best = val
            continue
        # Fractional upper bound from item i onward, integers only.
        bound = val
        r = rem
        j = i
        while j < n:
            w, v = ordered[j]
            if w <= r:
                bound += v
                r -= w
            else:
                bound += (r * v) // w
                break
            j += 1
        if bound <= best:
            continue
        w, v = ordered[i]
        if w <= rem:
            stack.append((i + 1, rem - w, val + v))
        stack.append((i + 1, rem, val))
    return best


def solve_case(items, W):
    """items: usable items only (weight <= W, value > 0). Exact optimum."""
    n = len(items)
    if n == 0 or W <= 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v

    cost_cap = n * W if W <= DP_LIMIT else None
    cost_val = n * total_v if total_v <= DP_LIMIT else None
    cost_mitm = (n * (1 << (n // 2))) if n <= 34 else None

    # Run the cheapest applicable method.
    if cost_mitm is not None and (
            (cost_cap is None or cost_mitm < cost_cap)
            and (cost_val is None or cost_mitm < cost_val)):
        return meet_in_middle(items, W)
    if cost_cap is not None and (cost_val is None or cost_cap <= cost_val):
        return dp_capacity(items, W)
    if cost_val is not None:
        return dp_value(items, W, total_v)
    if cost_mitm is not None:
        return meet_in_middle(items, W)
    return branch_and_bound(items, W)


def solve_all(data):
    """Parse the whole batch and solve every case, in input order."""
    nums = list(map(int, data.split()))
    if not nums:
        return []
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        items = []
        for _ in range(n):
            w = nums[idx]
            v = nums[idx + 1]
            idx += 2
            if w <= W and v > 0:
                items.append((w, v))
        out.append(solve_case(items, W))
    return out


def main():
    names = []
    try:
        names = [nm for nm in os.listdir("/input") if nm.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = sorted(names)[0]
        with open(os.path.join("/input", name), "rb") as f:
            data = f.read()
        answers = solve_all(data)
        os.makedirs("/output", exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join("/output", out_name), "w") as f:
            f.write("\n".join(map(str, answers)))
            f.write("\n")
    else:
        answers = solve_all(sys.stdin.buffer.read())
        sys.stdout.write("\n".join(map(str, answers)))
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
