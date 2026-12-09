"""0/1 Knapsack Blitz: exact solver, fastest-CPU wins.

Reads a batch of cases from /input/<id>.in (or argv[1]) and writes one
answer line per case to /output/<id>.out (or argv[2]).

Per case the solver picks the cheapest exact method the case's bound
allows:
  * all usable items fit            -> sum of values
  * n * W <= 2_000_000              -> DP over capacities
  * n * total_value <= 2_000_000    -> DP over values (min weight)
  * n <= 34                         -> meet in the middle
  * otherwise                       -> Pareto-frontier fallback
Items heavier than W or worth 0 never help and are dropped first.
Standard library only.
"""

import os
import sys
from bisect import bisect_right

INF = 1 << 62

# Cost caps: a method is only used when its work estimate stays under
# the bound the rules guarantee for that kind of case.
W_CAP = 2_000_000
V_CAP = 2_000_000


def dp_weight(items, W):
    """Max value with capacity W; cost ~ n * W list-comprehension steps."""
    dp = [0] * (W + 1)
    for w, v in items:
        # RHS is fully evaluated before the slice assignment, so dp on
        # the right is the previous row: dp[c] = max(dp[c], dp[c-w] + v).
        dp[w:] = [x if x >= y + v else y + v for x, y in zip(dp[w:], dp)]
    return dp[W]


def dp_value(items, W):
    """Min weight for each total value; answer is the largest value whose
    min weight fits in W. Cost ~ n * sum(values) steps, halved by only
    touching values reachable with the items seen so far."""
    total_v = 0
    for _, v in items:
        total_v += v
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    cur = 0
    for w, v in items:
        # New values reachable: v .. cur + v; old values used: 0 .. cur.
        # Both RHS slices are copied before the assignment, so dp on the
        # right is the previous row: dp[v+i] = min(dp[v+i], dp[i] + w).
        dp[v:cur + v + 1] = [
            x if x <= y + w else y + w
            for x, y in zip(dp[v:cur + v + 1], dp[:cur + 1])
        ]
        cur += v
    ok = [d <= W for d in dp]
    # dp[0] == 0 <= W always, so index(True) always succeeds.
    return len(ok) - 1 - ok[::-1].index(True)


def _subsets(items, W):
    """All (weight, value) subset sums with weight <= W."""
    subs = [(0, 0)]
    for w, v in items:
        subs += [(sw + w, sv + v) for sw, sv in subs if sw + w <= W]
    return subs


def _pareto(pairs):
    """Keep only pairs no other pair beats (sorted by weight, values
    strictly increasing)."""
    pairs.sort(key=lambda p: (p[0], -p[1]))
    out = []
    best = -1
    for w, v in pairs:
        if v > best:
            best = v
            out.append((w, v))
    return out


def meet_in_middle(items, W):
    """Exact meet in the middle; cost ~ 2 ** (n / 2)."""
    half = len(items) // 2
    left = _pareto(_subsets(items[:half], W))
    right = _pareto(_subsets(items[half:], W))
    rw = [w for w, _ in right]
    rv = [v for _, v in right]
    ans = 0
    for wa, va in left:
        rem = W - wa
        if rem < 0:
            continue
        i = bisect_right(rw, rem) - 1
        if i >= 0:
            tot = va + rv[i]
            if tot > ans:
                ans = tot
    return ans


def frontier(items, W):
    """Pareto-frontier DP; exact fallback when no other bound applies."""
    front = [(0, 0)]
    for w, v in items:
        grown = [(fw + w, fv + v) for fw, fv in front if fw + w <= W]
        front = _pareto(front + grown)
    return front[-1][1] if front else 0


def solve_case(items, W):
    """items: usable items only (weight <= W, value > 0)."""
    n = len(items)
    if n == 0:
        return 0
    sum_w = 0
    sum_v = 0
    for w, v in items:
        sum_w += w
        sum_v += v
    if sum_w <= W:
        return sum_v

    cost_w = n * W if n * W <= W_CAP else None
    cost_v = n * sum_v if n * sum_v <= V_CAP else None
    # Meet in the middle: ~2 ** (n/2) subset pairs; one pair costs
    # roughly 24 capacity-DP cells, so compare in cell-equivalents.
    cost_m = (1 << (n // 2)) * 24 if n <= 34 else None

    best = None
    method = None
    for cost, m in ((cost_w, 0), (cost_v, 1), (cost_m, 2)):
        if cost is not None and (best is None or cost < best):
            best = cost
            method = m
    if method == 0:
        return dp_weight(items, W)
    if method == 1:
        return dp_value(items, W)
    if method == 2:
        return meet_in_middle(items, W)
    return frontier(items, W)


def solve(data):
    """data: all ints of the input file. Returns the answer lines."""
    t = data[0]
    idx = 1
    out = []
    for _ in range(t):
        n0 = data[idx]
        W = data[idx + 1]
        idx += 2
        items = []
        for _ in range(n0):
            w = data[idx]
            v = data[idx + 1]
            idx += 2
            if w <= W and v > 0:
                items.append((w, v))
        out.append(str(solve_case(items, W)))
    return out


def main(argv):
    if len(argv) > 1:
        in_path = argv[1]
        out_path = argv[2] if len(argv) > 2 else None
        stem = os.path.basename(in_path)
        if stem.endswith(".in"):
            stem = stem[:-3]
        if out_path is None:
            out_path = stem + ".out"
    else:
        names = os.listdir("/input")
        in_path = "/input/" + names[0]
        stem = names[0][:-3] if names[0].endswith(".in") else names[0]
        out_path = "/output/" + stem + ".out"
        os.makedirs("/output", exist_ok=True)
    with open(in_path, "rb") as f:
        data = list(map(int, f.read().split()))
    answers = solve(data)
    with open(out_path, "w") as f:
        f.write("\n".join(answers))
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv)
