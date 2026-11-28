"""Task 4: ESA SpOC-3 Torso Decompositions with hill climbing (local search).

Solution : permutation of the nodes + threshold t (nodes from position t = torso).
Goals    : small t (big torso) and small width (max out-degree inside the torso).
Score    : -hypervolume of at most 20 (t, width) points, reference (n, 501).
Usage    : python task4_torso.py data/easy.gr --seconds 180
"""
import argparse
import heapq
import json
import random
import time

LIMIT = 501        # reference width
STEP = 50          # a checkpoint is stored every STEP positions


# ---------- graph ----------
def read_graph(path):
    """Neighbourhoods as bit masks: bit v of adj[u] is 1 if edge u-v exists."""
    edges = [tuple(map(int, line.split()[:2])) for line in open(path)
             if line.strip() and line[0].isdigit()]
    n = max(max(e) for e in edges) + 1
    adj = [0] * n
    for u, v in edges:
        adj[u] |= 1 << v
        adj[v] |= 1 << u
    return adj


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


# ---------- evaluation code ----------
def evaluate(adj, perm, start=0, checkpoint=None):
    """Eliminate the nodes in order and return (out-degrees, checkpoints).
    Positions before `start` are reused from an earlier evaluation."""
    if checkpoint is None:
        graph, remaining, degrees = adj[:], (1 << len(adj)) - 1, []
    else:
        graph, remaining, degrees = checkpoint[0][:], checkpoint[1], checkpoint[2][:start]
    saved = {}
    for i in range(start, len(perm)):
        if i % STEP == 0:
            saved[i] = (graph[:], remaining, degrees[:])
        u = perm[i]
        remaining &= ~(1 << u)
        later = graph[u] & remaining          # neighbours that come after u
        degree = later.bit_count()
        if degree >= LIMIT:                   # too wide: stop early
            degrees += [LIMIT] * (len(perm) - i)
            break
        degrees.append(degree)
        for v in bits(later):                 # make them a clique
            graph[v] |= later
    return degrees, saved


def widths(degrees):
    """width[t] = largest out-degree from position t to the end."""
    result, biggest = [0] * len(degrees), 0
    for t in range(len(degrees) - 1, -1, -1):
        biggest = max(biggest, degrees[t])
        result[t] = biggest
    return result


def fitness(degrees):
    """Area under the whole trade-off curve of one permutation (bigger = better).
    The sum of degrees breaks ties, so flat regions still give a direction."""
    return (sum(LIMIT - w for w in widths(degrees)), -sum(degrees))


# ---------- start solution ----------
def min_degree_order(adj):
    """Greedy: always eliminate the node that currently has the fewest neighbours."""
    graph, remaining = adj[:], (1 << len(adj)) - 1
    heap = [(m.bit_count(), v) for v, m in enumerate(adj)]
    heapq.heapify(heap)
    order = []
    while heap:
        degree, u = heapq.heappop(heap)
        if not remaining >> u & 1:
            continue
        current = (graph[u] & remaining).bit_count()
        if current != degree:                 # outdated entry
            heapq.heappush(heap, (current, u))
            continue
        order.append(u)
        remaining &= ~(1 << u)
        later = graph[u] & remaining
        for v in bits(later):
            graph[v] |= later
            heapq.heappush(heap, ((graph[v] & remaining & ~(1 << v)).bit_count(), v))
    return order


# ---------- 4 simple operators ----------
# Each returns (new permutation, first changed position).
def swap(p, degrees):
    i = random.randrange(len(p) - 1)
    j = min(len(p) - 1, i + random.randint(1, 50))
    q = p[:]
    q[i], q[j] = q[j], q[i]
    return q, i


def insert(p, degrees):
    i = random.randrange(len(p))
    j = max(0, min(len(p) - 1, i + random.randint(-100, 100)))
    q = p[:]
    q.insert(j, q.pop(i))
    return q, min(i, j)


def reverse(p, degrees):
    i = random.randrange(len(p) - 1)
    j = min(len(p), i + random.randint(2, 20))
    return p[:i] + p[i:j][::-1] + p[j:], i


def move_bottleneck(p, degrees):
    """Find the node that limits the width of some torso and move it:
    later (it may get fewer neighbours) or earlier (it leaves the torso)."""
    t = random.randrange(len(p))
    i = max(range(t, len(p)), key=degrees.__getitem__)
    if random.random() < 0.5:
        j = random.randint(i, len(p) - 1)
    else:
        j = random.randint(0 if random.random() < 0.5 else max(0, i - 300), i)
    q = p[:]
    q.insert(j, q.pop(i))
    return q, min(i, j)


OPERATORS = [swap, insert, reverse, move_bottleneck]


# ---------- Pareto archive and score ----------
def update_archive(archive, perm, degrees):
    """archive[width] = (smallest t found for that width, permutation)."""
    previous = None
    for t, w in enumerate(widths(degrees)):
        if w != previous and w < LIMIT:
            if w not in archive or t < archive[w][0]:
                archive[w] = (t, perm)
        previous = w


def best_points(archive, n, k=20):
    """Choose at most k points with the largest hypervolume (dynamic programming)."""
    front, best_t = [], n
    for w in sorted(archive):
        if archive[w][0] < best_t:
            best_t = archive[w][0]
            front.append((w, best_t))
    # table[i] = (area, chosen indices) where i is the smallest-width point chosen
    area = lambda i, next_w: (next_w - front[i][0]) * (n - front[i][1])
    table = [(area(i, LIMIT), [i]) for i in range(len(front))]
    best = max(table)
    for _ in range(k - 1):
        table = [max([table[i]] + [(table[j][0] + area(i, front[j][0]), [i] + table[j][1])
                                   for j in range(i + 1, len(front))])
                 for i in range(len(front))]
        best = max(table)
    return best[0], [front[i] for i in best[1]]


# ---------- hill climbing ----------
def hill_climb(adj, seconds, seed=0):
    random.seed(seed)
    n = len(adj)
    start_time = time.time()
    perm = min_degree_order(adj)
    degrees, saved = evaluate(adj, perm)
    score = fitness(degrees)
    archive = {}
    update_archive(archive, perm, degrees)
    print(f"start (min-degree order): score = {-best_points(archive, n)[0]:,}")
    iterations = accepted = 0
    report = start_time + 30
    while time.time() - start_time < seconds:
        new_perm, first = random.choice(OPERATORS)(perm, degrees)
        base = first - first % STEP
        new_degrees, new_saved = evaluate(adj, new_perm, base, saved[base])
        new_score = fitness(new_degrees)
        iterations += 1
        if new_score >= score:                       # accept equal or better
            perm, degrees, score = new_perm, new_degrees, new_score
            saved.update(new_saved)
            accepted += 1
            update_archive(archive, perm, degrees)
        if time.time() > report:
            print(f"{time.time() - start_time:5.0f}s  iterations={iterations}  "
                  f"accepted={accepted}  score = {-best_points(archive, n)[0]:,}", flush=True)
            report += 30
    print(f"end: iterations={iterations}  accepted={accepted}")
    return archive


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("graph")
    args.add_argument("--seconds", type=float, default=180)
    args.add_argument("--seed", type=int, default=0)
    args = args.parse_args()

    adj = read_graph(args.graph)
    n = len(adj)
    name = args.graph.replace("\\", "/").split("/")[-1].split(".")[0]
    problem = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}.get(name, name)
    print(f"{name}: {n} nodes")

    archive = hill_climb(adj, args.seconds, args.seed)
    volume, points = best_points(archive, n)
    vectors = [archive[w][1] + [t] for w, t in points]

    # verify every submitted vector from scratch
    for (w, t), x in zip(points, vectors):
        assert sorted(x[:-1]) == list(range(n))
        assert max(evaluate(adj, x[:-1])[0][t:]) == w

    with open(f"submission_{name}.json", "w") as out:
        json.dump([{"decisionVector": vectors, "problem": problem,
                    "challenge": "spoc-3-torso-decompositions"}], out)
    print("(width, torso size):", [(w, n - t) for w, t in points])
    print(f"FINAL score = {-volume:,}  ->  submission_{name}.json")