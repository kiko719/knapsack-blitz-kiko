"""Test harness for knapsack-blitz-kiko/main.py (NOT part of the entry).

- Runs the entry the way the grader does: copy a case file to /input/<id>.in,
  run `python3 main.py`, read /output/<id>.out.
- Cross-checks small random cases against an independent brute force.
- Builds a greedy-killer suite shaped like the hidden tests (f01-f10):
  near-equal ratios, high-value decoys, adversarial weights, MITM zone
  with values ~ weight/1000, all-fit 15000-item cases, tiny-W 20000-item
  cases, value-DP zone (values 1..4), N=150 W=8000 value=weight+800.
- Reports wall time + peak RSS per batch (resource.getrusage).
"""
import itertools
import os
import random
import resource
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.join(HERE, "..", "main.py")
KIT = os.path.expanduser("~/workspace/makefun/kit-knapsack-blitz/"
    "u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313-kit")


def brute(items, W):
    best = 0
    for r in range(len(items) + 1):
        for combo in itertools.combinations(items, r):
            w = sum(x[0] for x in combo)
            if w <= W:
                best = max(best, sum(x[1] for x in combo))
    return best


def dp_textbook(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        for c in range(W, w - 1, -1):
            if dp[c - w] + v > dp[c]:
                dp[c] = dp[c - w] + v
    return dp[W]


def run_entry(case_id, text):
    os.makedirs("/input", exist_ok=True)
    os.makedirs("/output", exist_ok=True)
    for f in os.listdir("/input"):
        os.remove(os.path.join("/input", f))
    for f in os.listdir("/output"):
        os.remove(os.path.join("/output", f))
    with open(f"/input/{case_id}.in", "w") as f:
        f.write(text)
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, ENTRY], capture_output=True, text=True)
    wall = time.perf_counter() - t0
    rss = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0  # MB
    assert p.returncode == 0, f"exit {p.returncode}: {p.stderr[:2000]}"
    assert p.stderr == "", f"stderr not empty: {p.stderr[:500]}"
    with open(f"/output/{case_id}.out") as f:
        return f.read(), wall, rss


def check(case_id, text, expected):
    got, wall, rss = run_entry(case_id, text)
    exp = "\n".join(str(x) for x in expected) + ("\n" if expected else "")
    ok = got == exp
    print(f"[{'OK ' if ok else 'FAIL'}] {case_id}: wall={wall:.3f}s peakRSS={rss:.1f}MB "
          f"lines={len(expected)}")
    if not ok:
        print("  expected:", exp[:200].replace("\n", ","))
        print("  got     :", got[:200].replace("\n", ","))
    return ok


def fmt(cases):
    out = [str(len(cases))]
    for W, items in cases:
        out.append(f"{len(items)} {W}")
        out += [f"{w} {v}" for w, v in items]
    return "\n".join(out) + "\n"


def main():
    all_ok = True

    # --- 1. kit examples -------------------------------------------------
    for cid in ("ex1-brief", "ex2-brief", "ex3-edges", "p1-practice"):
        with open(os.path.join(KIT, "examples", "input", cid + ".in")) as f:
            text = f.read()
        with open(os.path.join(KIT, "examples", "reference", cid + ".out")) as f:
            expected = [int(x) for x in f.read().split()]
        all_ok &= check(cid, text, expected)

    # --- 2. brute-force cross-check, random small cases ------------------
    rng = random.Random(20261211)
    cases, expected = [], []
    for _ in range(300):
        n = rng.randint(0, 14)
        W = rng.choice([0, 1, 5, 20, 60, 10 ** 12])
        items = [(rng.randint(1, 40), rng.randint(0, 100)) for _ in range(n)]
        cases.append((W, items))
        expected.append(brute(items, W))
    all_ok &= check("brute300", fmt(cases), expected)

    # --- 3. greedy-killer suite ------------------------------------------
    # 3a. near-equal ratios + high-value decoy (greedy by v/w loses)
    cases, expected = [], []
    for _ in range(50):
        W = rng.randint(50, 500)
        items = []
        for _ in range(rng.randint(10, 40)):
            w = rng.randint(1, W // 2)
            v = w + rng.randint(-2, 2)  # ratio ~ 1, ties everywhere
            items.append((w, max(0, v)))
        items.append((W, W * 2))          # decoy: huge value, eats all room
        items.append((W // 2 + 1, W))     # decoy: just over half
        cases.append((W, items))
        expected.append(dp_textbook(items, W) if W <= 2000 else brute(items, W))
    all_ok &= check("greedy-killer-a", fmt(cases), expected)

    # 3b. hidden-test shape: N=150, W=8000, value = weight+800 (+-5)
    cases, expected = [], []
    for _ in range(5):
        W = 8000
        items = []
        for _ in range(150):
            w = rng.randint(1, 4000)
            v = w + 800 + rng.randint(-5, 5)
            items.append((w, v))
        cases.append((W, items))
        expected.append(dp_textbook(items, W))
    all_ok &= check("greedy-killer-b", fmt(cases), expected)

    # 3c. MITM zone: N=26/28/30, huge weights/values, values ~ weight/1000
    cases, expected = [], []
    for n in (26, 28, 30):
        items = [(rng.randint(10 ** 11, 10 ** 12),
                  rng.randint(10 ** 8, 10 ** 9)) for _ in range(n)]
        tot = sum(w for w, _ in items)
        W = tot * rng.randint(40, 60) // 100
        cases.append((W, items))
        expected.append(dp_textbook(items, W) if False else None)
    # textbook DP impossible here (W huge); verify MITM vs brute on n<=22
    # slices instead, and cross-check full cases with an independent Pareto
    # implementation below.
    def pareto_ref(items, W):
        fr = [(0, 0)]
        for w, v in items:
            fr += [(a + w, b + v) for a, b in fr if a + w <= W]
            fr.sort()
            pr, best = [], -1
            for a, b in fr:
                if b > best:
                    best = b
                    pr.append((a, b))
            fr = pr
        return max(b for _, b in fr)
    expected = [pareto_ref(items, W) for W, items in cases]
    all_ok &= check("mitm-zone", fmt(cases), expected)

    # 3d. value-DP zone: N=500, values 1..4, huge weights
    cases, expected = [], []
    for _ in range(2):
        items = [(rng.randint(10 ** 9, 10 ** 12), rng.randint(1, 4))
                 for _ in range(500)]
        W = sum(w for w, _ in items) * 30 // 100
        cases.append((W, items))
        expected.append(pareto_ref(items, W))
    all_ok &= check("value-dp-zone", fmt(cases), expected)

    # 3e. all-fit: 15000 items, W = total weight / 1e18 / 9e11-with-heavy
    # (hidden spec: EVERY usable item fits, so usable total weight <= W)
    cases, expected = [], []
    items = [(rng.randint(1, 60000), rng.randint(0, 10 ** 9))
             for _ in range(15000)]
    tot = sum(w for w, _ in items)
    assert tot <= 9 * 10 ** 11
    cases.append((tot, items))
    expected.append(sum(v for _, v in items))
    cases.append((10 ** 18, items))
    expected.append(sum(v for _, v in items))
    heavy = items + [(rng.randint(10 ** 12, 10 ** 12 + 1), 5) for _ in range(5000)]
    usable = [it for it in heavy if it[0] <= 9 * 10 ** 11]
    assert sum(w for w, _ in usable) <= 9 * 10 ** 11
    cases.append((9 * 10 ** 11, heavy))
    expected.append(sum(v for _, v in usable))
    all_ok &= check("all-fit", fmt(cases), expected)

    # 3f. tiny W, huge N: N=20000, W=60
    items = [(rng.randint(1, 60), rng.randint(0, 10 ** 9)) for _ in range(20000)]
    all_ok &= check("tinyW-20k", fmt([(60, items)]), [dp_textbook(items, 60)])

    # 3g. N=20000, W=4000, only 250 usable
    items = [(rng.randint(1, 4000), rng.randint(0, 10 ** 9)) for _ in range(250)]
    items += [(rng.randint(4001, 10 ** 12), rng.randint(0, 10 ** 9))
              for _ in range(19750)]
    rng.shuffle(items)
    usable = [it for it in items if it[0] <= 4000]
    all_ok &= check("sparse-20k", fmt([(4000, items)]),
                    [dp_textbook(usable, 4000)])

    # 3h. 1500 small random cases (hidden-test shape)
    cases, expected = [], []
    for _ in range(1500):
        n = rng.randint(1, 12)
        W = rng.randint(0, 60)
        items = [(rng.randint(1, 40), rng.randint(0, 100)) for _ in range(n)]
        cases.append((W, items))
        expected.append(brute(items, W))
    all_ok &= check("small1500", fmt(cases), expected)

    # 3i. 20 cases N=80..120, W=500..800 (hidden-test shape)
    cases, expected = [], []
    for _ in range(20):
        W = rng.randint(500, 800)
        items = [(rng.randint(1, W // 2), rng.randint(0, 10 ** 6))
                 for _ in range(rng.randint(80, 120))]
        cases.append((W, items))
        expected.append(dp_textbook(items, W))
    all_ok &= check("mid20", fmt(cases), expected)

    # 3j. hand-made edges (hidden f01 shape)
    edge_cases = [
        (0, []), (5, []), (0, [(1, 5), (2, 6)]),
        (10, [(11, 100), (12, 200)]),            # every item too heavy
        (10, [(10, 7)]),                          # one item fits exactly
        (10, [(5, 0), (4, 0)]),                   # values of 0
        (10, [(3, 5), (3, 5), (3, 5), (3, 5)]),  # four equal items
        (10, [(6, 10), (5, 9), (5, 9)]),         # greedy by v/w loses
        (10, [(6, 10), (4, 6)]),                  # taking one item twice wins
        (10 ** 18, [(10 ** 12, 10 ** 9), (999999999999, 999999999)]),
        (10, [(10 ** 12, 10 ** 9)]),              # weight 1e12, value 1e9
        (6, [(5, 50), (3, 27), (3, 27), (1, 9)]),
    ]
    expected = [brute(items, W) for W, items in edge_cases]
    all_ok &= check("edges", fmt(edge_cases), expected)

    print("ALL OK" if all_ok else "SOME FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
