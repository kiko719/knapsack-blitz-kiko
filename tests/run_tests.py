"""Fresh test harness for the Knapsack Blitz entry.

Runs main.py (stdin/stdout fallback) against the kit examples, brute
force on random small cases, greedy-killer cases, the MITM zone, large
cases, edge cases, determinism and peak RSS. Exits non-zero on failure.

Usage: python3 tests/run_tests.py [--quick]
"""
import itertools
import os
import random
import resource
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "main.py")
KIT = os.path.expanduser(
    "~/workspace/makefun/kit-knapsack-blitz/"
    "u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-kit")
QUICK = "--quick" in sys.argv


def run_solver(text, timeout=60):
    """Run main.py on the given batch text; return (stdout, seconds, rss_kb)."""
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, MAIN], input=text.encode(),
                       capture_output=True, timeout=timeout)
    dt = time.perf_counter() - t0
    if p.returncode != 0:
        raise AssertionError("main.py crashed:\n" + p.stderr.decode())
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return p.stdout.decode(), dt, rss


def brute(items, W):
    """Exact brute force over all subsets, via lowest-set-bit subset sums."""
    n = len(items)
    size = 1 << n
    ws = [0] * size
    vs = [0] * size
    best = 0
    for mask in range(1, size):
        lsb = mask & -mask
        i = lsb.bit_length() - 1
        prev = mask ^ lsb
        w = ws[prev] + items[i][0]
        v = vs[prev] + items[i][1]
        ws[mask] = w
        vs[mask] = v
        if w <= W and v > best:
            best = v
    return best


def pareto(items, W):
    """Independent reference: Pareto frontier built item by item."""
    frontier = [(0, 0)]
    for w, v in items:
        cand = [(sw + w, sv + v) for sw, sv in frontier if sw + w <= W]
        # Weight ascending, value descending: equal weights keep only
        # the best value in the strictly-increasing-value prune below.
        merged = sorted(frontier + cand, key=lambda p: (p[0], -p[1]))
        pruned = []
        best = -1
        for sw, sv in merged:
            if sv > best:
                best = sv
                pruned.append((sw, sv))
        frontier = pruned
    return max(sv for _, sv in frontier)


def batch(cases):
    lines = [str(len(cases))]
    for n, W, items in cases:
        lines.append(f"{n} {W}")
        lines += [f"{w} {v}" for w, v in items]
    return "\n".join(lines) + "\n"


def check(cases, expected, label, timeout=60):
    out, dt, rss = run_solver(batch(cases), timeout=timeout)
    got = [int(x) for x in out.split()]
    assert got == expected, f"{label}: got {got[:10]} expected {expected[:10]}"
    print(f"  ok {label}: {len(cases)} case(s) in {dt:.3f}s")
    return dt


def kit_examples():
    print("kit examples")
    for cid in ["ex1-brief", "ex2-brief", "ex3-edges", "p1-practice"]:
        with open(os.path.join(KIT, "examples", "input", cid + ".in")) as f:
            text = f.read()
        with open(os.path.join(KIT, "examples", "reference", cid + ".out")) as f:
            expected = [int(x) for x in f.read().split()]
        out, dt, _ = run_solver(text)
        got = [int(x) for x in out.split()]
        assert got == expected, f"{cid}: got {got} expected {expected}"
        print(f"  ok {cid} in {dt:.3f}s")


def random_small():
    print("random small vs brute force")
    rng = random.Random(20261211)
    cases, expected = [], []
    n_cases = 300 if QUICK else 300 + 1500
    for _ in range(n_cases):
        n = rng.randint(0, 12)
        W = rng.randint(0, 60)
        items = [(rng.randint(1, 40), rng.randint(0, 100)) for _ in range(n)]
        cases.append((n, W, items))
        expected.append(brute(items, W))
    # run in chunks to keep each invocation fast
    total = 0.0
    for i in range(0, len(cases), 100):
        total += check(cases[i:i + 100], expected[i:i + 100],
                       f"random chunk {i // 100 + 1}")
    print(f"  total {n_cases} cases in {total:.3f}s")


def greedy_killers():
    print("greedy killers")
    cases, expected = [], []
    # (1) near-equal ratios where best-density-first loses
    items = [(10, 60), (20, 100), (30, 120)]
    cases.append((3, 50, items))
    expected.append(brute(items, 50))
    # (2) high-value decoy that blocks two better items
    items = [(51, 100), (50, 51), (50, 51)]
    cases.append((3, 100, items))
    expected.append(brute(items, 100))
    # (3) adversarial weights: many tiny items vs one heavy item
    items = [(1, 2)] * 50 + [(51, 101)]
    cases.append((51, 51, items))
    expected.append(pareto(items, 51))  # brute force is 2^51; use Pareto ref
    # (4) value == weight + 800 style (hidden-test shape), small N
    rng = random.Random(7)
    items = [(rng.randint(1, 4000), 0) for _ in range(20)]
    items = [(w, w + 800 + rng.randint(-5, 5)) for w, _ in items]
    cases.append((20, 8000, items))
    expected.append(pareto(items, 8000))  # 2^20 brute is slow; Pareto ref
    # (5) equal items
    items = [(7, 13)] * 12
    cases.append((12, 30, items))
    expected.append(brute(items, 30))
    check(cases, expected, "greedy killers")


def mitm_zone():
    print("MITM zone N=26/28/30 vs Pareto reference")
    rng = random.Random(99)
    cases, expected = [], []
    for n in (26, 28, 30):
        items = [(rng.randint(10**11, 10**12), rng.randint(10**8, 10**9))
                 for _ in range(n)]
        W = int(sum(w for w, _ in items) * rng.uniform(0.4, 0.6))
        cases.append((n, W, items))
        expected.append(pareto(items, W))
    dt = check(cases, expected, "MITM N=26/28/30", timeout=120)
    print(f"  slowest MITM case ~{dt / 3:.3f}s each (target < 1.6s cap)")


def large_cases():
    print("large cases")
    rng = random.Random(5)
    # N=20000, W=60, weights 1..60, values up to 1e9
    items = [(rng.randint(1, 60), rng.randint(0, 10**9)) for _ in range(20000)]
    cases = [(20000, 60, items)]
    expected = [pareto(items, 60)]
    dt = check(cases, expected, "N=20000 W=60", timeout=120)
    print(f"  N=20000 W=60: {dt:.3f}s (target ~0.135s)")
    # all-fit 15000 items, W huge
    items = [(rng.randint(1, 10**12), rng.randint(0, 10**9))
             for _ in range(15000)]
    W = 10**18
    cases = [(15000, W, items)]
    expected = [sum(v for _, v in items)]
    dt = check(cases, expected, "all-fit 15000 items", timeout=120)
    print(f"  all-fit 15000: {dt:.3f}s (target ~0.065s)")
    # N=20000, W=4000, only 250 usable
    items = [(rng.randint(1, 4000), rng.randint(0, 10**9)) for _ in range(250)]
    items += [(rng.randint(4001, 10**12), rng.randint(0, 10**9))
              for _ in range(19750)]
    rng.shuffle(items)
    cases = [(20000, 4000, items)]
    expected = [pareto([it for it in items if it[0] <= 4000], 4000)]
    check(cases, expected, "N=20000 W=4000 (250 usable)", timeout=120)


def edge_cases():
    print("edge cases")
    cases = [
        (0, 0, []),
        (0, 5, []),
        (2, 0, [(1, 5), (2, 6)]),
        (1, 5, [(10, 100)]),
        (1, 5, [(5, 0)]),
        (3, 6, [(2, 0), (3, 0), (1, 0)]),
        (4, 10, [(9, 20), (2, 8), (8, 13), (9, 50)]),
        (1, 10**18, [(10**12, 10**9)]),
        (2, 10**18, [(10**12, 10**9), (999999999999, 999999999)]),
        (3, 6, [(5, 50), (3, 27), (3, 27)]),
        (1, 1, [(1, 10**9)]),
        (2, 10**18, [(10**12, 0), (10**12, 5)]),
    ]
    expected = [brute(items, W) for _, W, items in cases]
    check(cases, expected, "edges")


def determinism():
    print("determinism + RSS")
    rng = random.Random(3)
    items = [(rng.randint(1, 60), rng.randint(0, 10**9)) for _ in range(20000)]
    text = batch([(20000, 60, items)])
    out1, dt1, _ = run_solver(text)
    out2, dt2, rss = run_solver(text)
    assert out1 == out2, "non-deterministic output"
    print(f"  ok byte-identical, rss peak {rss / 1024:.1f} MB")


def main():
    kit_examples()
    random_small()
    greedy_killers()
    mitm_zone()
    large_cases()
    edge_cases()
    determinism()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
