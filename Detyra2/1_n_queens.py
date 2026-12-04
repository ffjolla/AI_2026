"""Task 1: Blocked N-Queens solved with A*.

MODEL
    Variables   : q[r] = column of the queen in row r, r = 1..N.
    Domain      : columns 1..N whose square in row r is not blocked.
    Constraints : no two queens share a column or a diagonal (one queen per row
                  is built into the model); no queen on a blocked square.
    State       : tuple of columns, filled from the top row. g(n) = number of
                  queens placed (every placement costs 1). Goal = N queens.
    Objective   : minimise f(n) = g(n) + h(n); as optimisation, minimise the
                  number of queens still unplaced (0 at a solution).
    Landscape   : N^N assignments with one queen per row (8^8 = 16,777,216),
                  fewer with blocked squares. All goals are at depth N, so the
                  heuristic affects how fast a goal is found, not its cost.

HEURISTICS (true cost is N - g if a solution is reachable, otherwise infinity)
    h1 remaining      admissible
    h2 unsafe squares admissible (each empty row adds at most 1)
    h3 tight rows     NOT admissible (each empty row adds more than 1)
    h4 proposed       admissible

Usage:  python 1_n_queens.py              (compare heuristics)
        python 1_n_queens.py input.txt    (facts: num(1). ... block(1,2). ...)
"""
import heapq
import random
import re
import sys
import time

INF = float("inf")


def safe_columns(state, row, n, blocked):
    """Columns in `row` that are not blocked and not attacked."""
    return [c for c in range(n)
            if (row, c) not in blocked
            and all(c != qc and abs(c - qc) != row - qr for qr, qc in enumerate(state))]


# ---------- heuristics ----------
def h1_remaining(state, n, blocked):
    """Queens still to be placed. Admissible, but gives no guidance."""
    return n - len(state)


def h2_unsafe_squares(state, n, blocked):
    """Unusable squares in the empty rows, divided by n. Admissible:
    each empty row adds at most n/n = 1, so h <= queens still to place."""
    rows = range(len(state), n)
    return sum(n - len(safe_columns(state, r, n, blocked)) for r in rows) / n


def h3_tight_rows(state, n, blocked):
    """Rows with few options cost more (sum of 1/options). NOT admissible."""
    total = 0
    for r in range(len(state), n):
        options = len(safe_columns(state, r, n, blocked))
        if options == 0:
            return INF
        total += 1 + 1 / options
    return total


def h4_admissible(state, n, blocked):
    """Proposed heuristic: remaining queens, or infinity for a dead end.
    The true cost is exactly n-len(state) if a solution is reachable and
    infinity otherwise. We return infinity only when some empty row has no
    safe square (no solution possible), so h never overestimates."""
    for r in range(len(state), n):
        if not safe_columns(state, r, n, blocked):
            return INF
    return n - len(state)


def astar(n, blocked, h, tie=None, limit=200_000):
    """Priority = (f = g+h, tie-breaker, -g). Returns (solution, expanded)."""
    frontier = [(0, 0, 0, ())]
    expanded = 0
    while frontier and expanded < limit:
        state = heapq.heappop(frontier)[3]
        if len(state) == n:
            return state, expanded
        expanded += 1
        row = len(state)
        for c in safe_columns(state, row, n, blocked):
            child = state + (c,)
            value = h(child, n, blocked)
            if value == INF:
                continue
            second = tie(child, n, blocked) if tie else 0
            heapq.heappush(frontier, (len(child) + value, second, -len(child), child))
    return None, expanded


def read_instance(path):
    """Read num(i) and block(r,c) facts; return (n, blocked squares)."""
    text = open(path).read()
    n = max(int(i) for i in re.findall(r"num\((\d+)\)", text))
    blocked = {(int(r) - 1, int(c) - 1) for r, c in re.findall(r"block\((\d+),(\d+)\)", text)}
    return n, blocked


def random_instance(n, share, seed):
    """Random blocked board that is guaranteed to have a solution."""
    rng = random.Random(seed)
    cols = []

    def place():                       # random normal N-queens solution
        """Fill the remaining rows by backtracking in random column order."""
        if len(cols) == n:
            return True
        for c in rng.sample(range(n), n):
            if c in safe_columns(cols, len(cols), n, set()):
                cols.append(c)
                if place():
                    return True
                cols.pop()
        return False

    place()
    free = [(r, c) for r in range(n) for c in range(n) if cols[r] != c]
    return n, set(rng.sample(free, int(share * n * n)))


def show(solution, n, blocked):
    """Print the board and the queen(r,c) facts."""
    for r in range(n):
        print(" ".join("Q" if solution[r] == c else "#" if (r, c) in blocked else "."
                       for c in range(n)))
    print(" ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(solution)))


METHODS = [
    ("h1 remaining", h1_remaining, None),
    ("h2 unsafe squares", h2_unsafe_squares, None),
    ("h3 tight rows", h3_tight_rows, None),
    ("h4 admissible", h4_admissible, None),
    ("h4 + h2 tie-break", h4_admissible, h2_unsafe_squares),
]

if __name__ == "__main__":
    if len(sys.argv) > 1:
        n, blocked = read_instance(sys.argv[1])
        solution, expanded = astar(n, blocked, h4_admissible, h2_unsafe_squares)
        if solution is None:
            print("No solution found, expanded:", expanded)
        else:
            show(solution, n, blocked)
    else:
        for size in (8, 10, 12, 14):
            n, blocked = random_instance(size, 0.15, seed=size)
            print(f"\nN={n}, blocked squares={len(blocked)}")
            for name, h, tie in METHODS:
                start = time.time()
                solution, expanded = astar(n, blocked, h, tie)
                status = "solved" if solution else "no solution within limit"
                print(f"  {name:20s} expanded={expanded:7d}  time={time.time() - start:7.2f}s  {status}")
        n, blocked = random_instance(8, 0.15, seed=8)
        print("\nExample solution (N=8):")
        show(astar(n, blocked, h4_admissible, h2_unsafe_squares)[0], n, blocked)