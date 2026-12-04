"""Task 4 - ESA SpOC-3 Torso Decompositions with metaheuristics (stdlib only).

MODEL
    Input     : connected undirected graph G=(V,E), V={0..n-1}, as an edge list.
    Variables : x = [p_1..p_n, t]  (the decision vector).
    Domain    : p is a permutation of V; t is an integer in {0..n-1}.
    Constraints: p_i != p_j for i != j.  Width > 500 is scored as 501.
    Process   : eliminate nodes from left to right. The not-yet-eliminated
                neighbours of v are its "out-neighbours"; connect them all to
                each other (fill-in), then remove v.
    Torso     : the last n-t nodes. size = n-t. width = max out-degree in it.
    Objectives: maximise size, minimise width (equivalently min t, min w).
    Score     : hypervolume of at most 20 (t, w) points with reference (n, n):
                the area covered in the (size, n-width) plane. Larger is better.
                ESA shows it with a minus sign. The reference point (n, n) is
                inferred from published leaderboard values; check it against
                ESA's UDP file.

LANDSCAPE
    Size          : n! permutations x n thresholds.
    Neighbourhood : the four operators in `neighbour`.
    Shape         : the width is a maximum, so many neighbours have the same
                    score (large plateaus). We therefore accept equal moves and
                    break ties with the sum of out-degrees.

TWO IDEAS THAT MAKE IT FAST
    1. One permutation gives w(t) for ALL t at once (suffix maximum), so t is
       never searched: the best 20 cut points are chosen exactly by DP.
    2. The graph left after eliminating a SET of nodes does not depend on the
       order inside the set. A move that changes only positions a..b needs
       re-evaluation of a..b only.

UPPER BOUND
    size <= n, and a connected torso with 2+ nodes has width >= 1, so
    HV <= n*(n-1) + 1. It is valid but not necessarily reachable.

USAGE
    python 4_tors.py compare data/easy.gr --time 60
    python 4_tors.py solve   data/easy.gr --time 600 --name small-graph
    python 4_tors.py improve data/medium.gr --time 36000 --name medium-graph \
                                  --output submission_medium.json
    python 4_tors.py landscape data/easy.gr
"""
import argparse
import heapq
import json
import math
import os
import random
import sys
import time

CAP = 501      # score used when width exceeds 500
STEP = 32      # distance between stored graph snapshots


def read_graph(path):
    """Read an edge list file and return adjacency bitmasks (list of int)."""
    edges = []
    with open(path) as handle:
        for line in handle:
            parts = line.split()
            if len(parts) == 2:
                edges.append((int(parts[0]), int(parts[1])))
    n = max(max(e) for e in edges) + 1
    adj = [0] * n
    for u, v in edges:
        if u != v:
            adj[u] |= 1 << v
            adj[v] |= 1 << u
    return adj


def bits(mask):
    """Yield the indices of the set bits of `mask`."""
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def eliminate(graph, remaining, v):
    """Eliminate v in place. Return (new remaining mask, out-neighbour mask)."""
    remaining &= ~(1 << v)
    out = graph[v] & remaining
    for u in bits(out):
        graph[u] |= out
    return remaining, out


class Solution:
    """A permutation with its out-degrees, snapshots and fitness."""

    def __init__(self, adj, order):
        """Fully evaluate `order` on the graph `adj`."""
        self.adj, self.n, self.order = adj, len(adj), list(order)
        self.deg = [0] * self.n
        self.snap = {}
        graph, rem = list(adj), (1 << self.n) - 1
        for i, v in enumerate(self.order):
            if i % STEP == 0:
                self.snap[i] = (list(graph), rem)
            rem, out = eliminate(graph, rem, v)
            self.deg[i] = out.bit_count()
        self._score()

    def _score(self):
        """Compute w(t) for every t and the fitness (area, -sum of degrees)."""
        width, best, area = [0] * self.n, 0, 0
        for i in range(self.n - 1, -1, -1):
            if self.deg[i] > best:
                best = self.deg[i] if self.deg[i] <= 500 else CAP
            width[i] = best
            area += self.n - best
        self.width = width
        self.fitness = (area, -sum(self.deg))

    def changed(self, order, a, b):
        """Return the Solution for `order`, which differs only in positions a..b."""
        new = Solution.__new__(Solution)
        new.adj, new.n, new.order = self.adj, self.n, order
        new.deg, new.snap = list(self.deg), dict(self.snap)
        start = a - a % STEP
        graph, rem = self.snap[start]
        graph = list(graph)
        for i in range(start, b + 1):
            if i % STEP == 0 and i > a:
                new.snap[i] = (list(graph), rem)
            rem, out = eliminate(graph, rem, order[i])
            new.deg[i] = out.bit_count()
        new._score()
        return new

    def front(self):
        """Return non-dominated points as (size, width, t, order)."""
        points, previous = [], None
        for t in range(self.n):
            if self.width[t] != previous:
                points.append((self.n - t, self.width[t], t, self.order))
                previous = self.width[t]
        return points


def pareto(points):
    """Keep non-dominated (size, width, ...) points, sorted by increasing size."""
    result, best_width = [], 10 ** 9
    for p in sorted(points, key=lambda q: (-q[0], q[1])):
        if p[1] < best_width:
            result.append(p)
            best_width = p[1]
    return result[::-1]


def best_k(points, n, k=20):
    """Choose at most k points with maximum hypervolume (exact DP)."""
    pts = pareto(points)
    m = len(pts)
    if m <= k:
        return hypervolume(pts, n), pts
    value = [p[0] * (n - p[1]) for p in pts]
    parents = []
    for _ in range(k - 1):
        new, parent = list(value), [None] * m
        for j in range(m):
            height, size = n - pts[j][1], pts[j][0]
            for i in range(j):
                candidate = value[i] + (size - pts[i][0]) * height
                if candidate > new[j]:
                    new[j], parent[j] = candidate, i
        value = new
        parents.append(parent)
    j = max(range(m), key=value.__getitem__)
    best, chosen = value[j], [pts[j]]
    for parent in reversed(parents):
        if parent[j] is not None:
            j = parent[j]
            chosen.append(pts[j])
    return best, chosen[::-1]


def hypervolume(points, n):
    """Area dominated by the points in the (size, n - width) plane."""
    area, last = 0, 0
    for p in pareto(points):
        area += (p[0] - last) * max(0, n - p[1])
        last = p[0]
    return area


class Archive:
    """Pool of the best trade-off points seen so far."""

    def __init__(self, n):
        """Create an empty archive for a graph with n nodes."""
        self.n, self.points = n, []

    def add(self, solution):
        """Merge the front of `solution` into the archive."""
        self.points = pareto(self.points + solution.front())

    def score(self):
        """Hypervolume of the best 20 archived points."""
        return best_k(self.points, self.n)[0]


# ---------------------------------------------------------------- initial solutions

def greedy_order(adj, rng, noise=0.0, priority=None):
    """Build an order by repeatedly eliminating the node with lowest priority.

    With the default priority this is the min-degree heuristic. `noise` > 0
    randomises the choice (used by restarts and GRASP).
    """
    n = len(adj)
    graph, rem = list(adj), (1 << n) - 1
    original = [a.bit_count() for a in adj]
    removed_neighbours = [0] * n

    def key(v):
        """Current priority of node v (lowest is eliminated next)."""
        d = (graph[v] & rem & ~(1 << v)).bit_count()
        base = priority(d, original[v], removed_neighbours[v], n) if priority else d
        return base * (1 + noise * rng.random()) + rng.random() * 1e-3

    current = [key(v) for v in range(n)]
    heap = [(current[v], v) for v in range(n)]
    heapq.heapify(heap)
    order = []
    while heap:
        k, v = heapq.heappop(heap)
        if not rem >> v & 1 or k != current[v]:
            continue
        order.append(v)
        rem, out = eliminate(graph, rem, v)
        for u in bits(out):
            removed_neighbours[u] += 1
            current[u] = key(u)
            heapq.heappush(heap, (current[u], u))
    return order


# ---------------------------------------------------------------- operators

def neighbour(sol, rng, strength=30):
    """Apply one simple operator; return (new order, first, last changed index).

    Operators: swap, insert, block shuffle, and bottleneck move (move one of the
    nodes that currently defines a width).
    """
    n, order = sol.n, list(sol.order)
    op = rng.randrange(4)
    i = rng.randrange(n)
    if op == 3:
        peaks = [p for p in range(n) if sol.deg[p] == sol.width[p] and sol.deg[p] > 1]
        i = rng.choice(peaks) if peaks else i
    j = min(n - 1, max(0, i + rng.choice((-1, 1)) * rng.randint(1, strength)))
    a, b = min(i, j), max(i, j)
    if op == 0:
        order[i], order[j] = order[j], order[i]
    elif op == 2:
        block = order[a:b + 1]
        rng.shuffle(block)
        order[a:b + 1] = block
    else:
        order.insert(j, order.pop(i))
    return order, a, b


def try_move(sol, rng, strength=30):
    """Return an evaluated random neighbour of `sol`."""
    return sol.changed(*neighbour(sol, rng, strength))


# ---------------------------------------------------------------- algorithms

def local_search(sol, rng, deadline, patience, strength=30):
    """First-improvement hill climbing; stops after `patience` useless moves."""
    stale = 0
    while stale < patience and time.time() < deadline:
        new = try_move(sol, rng, strength)
        if new.fitness >= sol.fitness:
            stale = 0 if new.fitness > sol.fitness else stale + 1
            sol = new
        else:
            stale += 1
    return sol


def hill_climbing(adj, rng, deadline, archive):
    """Hill climbing from the min-degree initial solution."""
    sol = local_search(Solution(adj, greedy_order(adj, rng)), rng, deadline, 10 ** 9)
    archive.add(sol)


def restart_hill_climbing(adj, rng, deadline, archive):
    """Hill climbing with random restarts from noisy greedy solutions."""
    noise = 0.0
    while True:
        start = Solution(adj, greedy_order(adj, rng, noise))
        archive.add(start)
        archive.add(local_search(start, rng, deadline, 300))
        noise = rng.uniform(0.05, 0.5)
        if time.time() >= deadline:
            return


def simulated_annealing(adj, rng, deadline, archive):
    """Simulated annealing: sometimes accept worse moves, less often over time."""
    sol = best = Solution(adj, greedy_order(adj, rng))
    start = time.time()
    hot = sol.n * 2.0
    while time.time() < deadline:
        frac = (time.time() - start) / max(deadline - start, 1e-9)
        temperature = hot * (0.01 ** frac)
        new = try_move(sol, rng)
        delta = new.fitness[0] - sol.fitness[0] + 0.01 * (new.fitness[1] - sol.fitness[1])
        if delta >= 0 or rng.random() < math.exp(delta / temperature):
            sol = new
            if sol.fitness > best.fitness:
                best = sol
                archive.add(best)
    archive.add(best)


def grasp(adj, rng, deadline, archive):
    """GRASP: randomised greedy construction followed by local search."""
    while True:
        start = Solution(adj, greedy_order(adj, rng, rng.choice((0.05, 0.1, 0.2, 0.3))))
        archive.add(local_search(start, rng, deadline, 100))
        if time.time() >= deadline:
            return


def vns(adj, rng, deadline, archive):
    """Variable Neighbourhood Search: widen the shake when stuck."""
    best = Solution(adj, greedy_order(adj, rng))
    k = 1
    while time.time() < deadline:
        shaken = best
        for _ in range(k):
            shaken = try_move(shaken, rng, 10 * k)
        candidate = local_search(shaken, rng, deadline, 100, 10 * k)
        if candidate.fitness > best.fitness:
            best, k = candidate, 1
            archive.add(best)
        else:
            k = k % 6 + 1
    archive.add(best)


def order_crossover(a, b, rng):
    """Order crossover (OX): keep a slice of parent a, fill the rest from b."""
    i, j = sorted(rng.sample(range(len(a)), 2))
    middle = a[i:j]
    used = set(middle)
    rest = [v for v in b if v not in used]
    return rest[:i] + middle + rest[i:]


def evolutionary(adj, rng, deadline, archive, size=8):
    """Evolutionary (memetic) algorithm: crossover + short local search."""
    population = []
    while len(population) < size and (not population or time.time() < deadline):
        noise = 0.0 if not population else rng.uniform(0.05, 0.3)
        population.append(Solution(adj, greedy_order(adj, rng, noise)))
        archive.add(population[-1])
    while time.time() < deadline and len(population) > 1:
        mother, father = (max(rng.sample(population, 2), key=lambda s: s.fitness)
                          for _ in range(2))
        child = Solution(adj, order_crossover(mother.order, father.order, rng))
        child = local_search(child, rng, deadline, 100)
        archive.add(child)
        worst = min(range(len(population)), key=lambda x: population[x].fitness)
        if child.fitness > population[worst].fitness:
            population[worst] = child


def neural_priority(weights, hidden=4):
    """Return a node priority function computed by a tiny 3-4-1 neural network.

    With all-zero weights it equals min-degree, so evolution starts from there.
    """
    def priority(degree, original, removed, n):
        """Min-degree value rescaled by the network output."""
        inputs = (math.log1p(degree) / 6, math.log1p(original) / 6, math.log1p(removed) / 6)
        output = 0.0
        for h in range(hidden):
            w = weights[h * 5:h * 5 + 5]
            output += w[4] * math.tanh(w[0] * inputs[0] + w[1] * inputs[1]
                                       + w[2] * inputs[2] + w[3])
        return (degree + 1) * math.exp(0.5 * math.tanh(output))
    return priority


def neuroevolution(adj, rng, deadline, archive):
    """Neuroevolution: a (1+1) evolution strategy over the network weights."""
    parent = [rng.gauss(0, 0.1) if i % 5 < 4 else 0.0 for i in range(20)]
    best, sigma = None, 0.5
    while True:
        child = [w + rng.gauss(0, sigma) for w in parent] if best else parent
        sol = Solution(adj, greedy_order(adj, rng, priority=neural_priority(child)))
        archive.add(sol)
        if best is None or sol.fitness >= best:
            parent, best, sigma = child, sol.fitness, min(1.5, sigma * 1.3)
        else:
            sigma = max(0.05, sigma * 0.93)
        if time.time() >= deadline:
            return


ALGORITHMS = {
    "hill_climbing": hill_climbing,
    "restart_hc": restart_hill_climbing,
    "annealing": simulated_annealing,
    "grasp": grasp,
    "vns": vns,
    "evolutionary": evolutionary,
    "neuroevolution": neuroevolution,
}


def run(name, adj, seconds, seed):
    """Run one algorithm and return its archive."""
    archive = Archive(len(adj))
    ALGORITHMS[name](adj, random.Random(seed), time.time() + seconds, archive)
    return archive


def report_bound(score, n):
    """Print the score, the upper bound and the gap between them."""
    bound = n * (n - 1) + 1
    print(f"hypervolume {score:,}  (ESA: {-score:,})")
    print(f"upper bound {bound:,}  gap {bound - score:,} ({100 * (bound - score) / bound:.2f}%)")


def compare(adj, seconds, seed):
    """Run every algorithm with the same time budget and print a table."""
    n = len(adj)
    base = Archive(n)
    base.add(Solution(adj, greedy_order(adj, random.Random(seed))))
    print(f"{'min-degree (initial)':22s}{base.score():>12,}", flush=True)
    for name in ALGORITHMS:
        print(f"{name:22s}{run(name, adj, seconds, seed).score():>12,}", flush=True)


def solve(adj, seconds, seed, name, algorithm, output):
    """Optimise, then write an ESA submission file with 20 decision vectors."""
    archive = run(algorithm, adj, seconds, seed)
    n = len(adj)
    score, chosen = best_k(archive.points, n)
    vectors = [list(p[3]) + [p[2]] for p in chosen]
    with open(output, "w") as handle:
        json.dump([{"decisionVector": vectors, "problem": name,
                    "challenge": "spoc-3-torso-decompositions"}], handle)
    for p in chosen:
        print(f"  size {p[0]:5d}  width {p[1]:4d}  t {p[2]:5d}")
    report_bound(score, n)


# ---------------------------------------------------------------- long improvement runs

def peel_order(adj):
    """Order by repeatedly removing the min-degree node of the ORIGINAL graph.

    Unlike min-degree elimination, no fill-in edges are counted. It is a weak
    ordering alone but good at some trade-off points, and diverse as a parent.
    """
    neighbours = [list(bits(a)) for a in adj]
    degree = [len(x) for x in neighbours]
    alive = [True] * len(adj)
    heap = [(d, v) for v, d in enumerate(degree)]
    heapq.heapify(heap)
    order = []
    while heap:
        d, v = heapq.heappop(heap)
        if alive[v] and d == degree[v]:
            alive[v] = False
            order.append(v)
            for u in neighbours[v]:
                if alive[u]:
                    degree[u] -= 1
                    heapq.heappush(heap, (degree[u], u))
    return order


def window_key(sol, low, high):
    """Fitness restricted to t in [low, high): area, then smaller peaks."""
    return (sum(sol.n - w for w in sol.width[low:high]), -sum(d * d * d for d in sol.deg[low:]))


def focused_move(sol, low, rng):
    """Random move aimed at the nodes that define the width from `low` onwards."""
    n, order = sol.n, list(sol.order)
    if rng.random() < 0.6:
        i = rng.randrange(low, n)
        peaks = [p for p in range(i, min(n, i + 400)) if sol.deg[p] >= sol.width[i] - 1]
        i = rng.choice(peaks) if peaks else i
    else:
        i = rng.randrange(max(0, low - n // 10), n)
    op = rng.randrange(5)
    if op == 0:                                   # a bit later
        j = min(n - 1, i + int(rng.expovariate(1 / 40)) + 1)
    elif op == 1:                                 # a bit earlier
        j = max(0, i - int(rng.expovariate(1 / 40)) - 1)
    elif op == 2:                                 # nearby swap
        j = min(n - 1, max(0, i + rng.randint(-30, 30)))
    else:                                         # anywhere later
        j = rng.randrange(i, n)
    if op == 2:
        order[i], order[j] = order[j], order[i]
    elif op == 4:
        order.insert(i, order.pop(j))
    else:
        order.insert(j, order.pop(i))
    return sol.changed(order, min(i, j), max(i, j))


def save_submission(path, name, archive):
    """Write the best 20 points of the archive in ESA's format; return the score."""
    score, chosen = best_k(archive.points, archive.n)
    vectors = [list(p[3]) + [p[2]] for p in chosen]
    with open(path + ".tmp", "w") as handle:
        json.dump([{"decisionVector": vectors, "problem": name,
                    "challenge": "spoc-3-torso-decompositions"}], handle)
    os.replace(path + ".tmp", path)
    return score


def improve(adj, seconds, seed, name, output):
    """Keep improving a submission file; safe to stop and restart at any time.

    Alternates two phases: (1) evolutionary search (order crossover + local
    search) and (2) local search focused on one window of t (exploitation of one
    part of the landscape).
    """
    rng, n = random.Random(seed), len(adj)
    archive, population = Archive(n), []
    if os.path.exists(output):
        with open(output) as handle:
            for x in json.load(handle)[0]["decisionVector"]:
                solution = Solution(adj, x[:-1])
                archive.add(solution)
                population.append(solution)
    population = sorted(population, key=lambda s: s.fitness)[-8:]
    for order in (greedy_order(adj, rng), peel_order(adj)):
        population.append(Solution(adj, order))
        archive.add(population[-1])
    start, cycle = time.time(), 0
    deadline = start + seconds
    while time.time() < deadline:
        phase_end = min(deadline, time.time() + 120)
        if cycle % 2 == 0:
            while time.time() < phase_end:
                mother, father = rng.sample(population, 2)
                child = Solution(adj, order_crossover(mother.order, father.order, rng))
                limit, stale = min(phase_end, time.time() + 3), 0
                while time.time() < limit and stale < 200:
                    new = (focused_move(child, 0, rng) if rng.random() < 0.5
                           else try_move(child, rng))
                    if new.fitness >= child.fitness:
                        stale = 0 if new.fitness > child.fitness else stale + 1
                        child = new
                    else:
                        stale += 1
                archive.add(child)
                worst = min(range(len(population)), key=lambda i: population[i].fitness)
                if (child.fitness > population[worst].fitness
                        and all(child.order != p.order for p in population)):
                    population[worst] = child
        else:
            pool = list(population)
            while time.time() < phase_end:
                low = rng.randrange(0, n - n // 20)
                high = min(n, low + rng.choice((n // 20, n // 8, n // 3)))
                sol = max(pool, key=lambda s: window_key(s, low, high))
                limit, stale = min(phase_end, time.time() + 12), 0
                while time.time() < limit and stale < 1500:
                    new = focused_move(sol, low, rng)
                    old_key, new_key = window_key(sol, low, high), window_key(new, low, high)
                    if new_key >= old_key:
                        stale = 0 if new_key > old_key else stale + 1
                        sol = new
                    else:
                        stale += 1
                archive.add(sol)
                pool = pool[-30:] + [sol]
            best = max(pool, key=lambda s: s.fitness)
            worst = min(range(len(population)), key=lambda i: population[i].fitness)
            population[worst] = best
        cycle += 1
        score = save_submission(output, name, archive)
        print(f"{time.time() - start:7.0f}s  hypervolume {score:,}", flush=True)
    report_bound(save_submission(output, name, archive), n)


def landscape(adj, seed, samples=300):
    """Sample the landscape: random vs greedy points and neighbour quality."""
    rng, n = random.Random(seed), len(adj)
    print(f"nodes {n}; search space n!*n ~ 10^{(math.lgamma(n + 1) + math.log(n)) / math.log(10):.0f}")
    randoms = [Solution(adj, rng.sample(range(n), n)).fitness[0] for _ in range(3)]
    sol = Solution(adj, greedy_order(adj, rng))
    print(f"mean area of random permutations: {sum(randoms) / len(randoms):,.0f}")
    print(f"area of min-degree permutation  : {sol.fitness[0]:,}")
    counts = {"better": 0, "equal": 0, "worse": 0}
    for _ in range(samples):
        area = try_move(sol, rng).fitness[0]
        key = "better" if area > sol.fitness[0] else "equal" if area == sol.fitness[0] else "worse"
        counts[key] += 1
    print(f"{samples} random neighbours of min-degree:", counts)


def main():
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("compare", "solve", "improve", "landscape"))
    parser.add_argument("graph")
    parser.add_argument("--time", type=float, default=60, help="seconds per algorithm")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--name", default="small-graph")
    parser.add_argument("--algorithm", choices=ALGORITHMS, default="grasp")
    parser.add_argument("--output", default=None)
    here = os.path.dirname(os.path.abspath(__file__))
    default = ["landscape", os.path.join(here, "data", "easy.gr")]
    args = parser.parse_args(sys.argv[1:] or default)   # no arguments: quick test
    adj = read_graph(args.graph)
    if args.command == "compare":
        compare(adj, args.time, args.seed)
    elif args.command == "improve":
        improve(adj, args.time, args.seed, args.name,
                args.output or f"submission_{args.name}.json")
    elif args.command == "landscape":
        landscape(adj, args.seed)
    else:
        solve(adj, args.time, args.seed, args.name, args.algorithm,
              args.output or f"submission_{args.name}.json")


if __name__ == "__main__":
    main()