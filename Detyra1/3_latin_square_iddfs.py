"""
Task 3 - Latin Square
Algorithm: Iterative Deepening Depth First Search (IDDFS) + Backtracking

A Latin square of size n is an n x n grid filled with numbers 1..n
so that every number appears exactly once in each row and each column.

Representation
- The grid is a list of n lists (rows), 0 = empty cell.
- Variable : every cell (row, col)  -> n*n variables
- Domain   : {1, 2, ..., n}
- Constraints: no repeated number in a row, no repeated number in a column.
- Symmetry trick: we fix the first row AND the first column to 1, 2, ..., n.
  Any Latin square can be renamed/reordered into this form, so we lose
  nothing, but the search becomes much smaller.
- The other (n-1)*(n-1) cells are filled in a fixed order: left to right,
  top to bottom. So "depth" in the search tree = how many of those
  free cells are already filled.
"""

import math
import time


# ---------------------------------------------------------------
# Objective function: number of conflicts.
# For each row and each column count how many numbers are repeated
# (or missing). A correct Latin square has 0 conflicts (MINIMIZE).
# ---------------------------------------------------------------
def objective(grid):
    n = len(grid)
    conflicts = 0
    for i in range(n):
        row = [v for v in grid[i] if v]
        col = [grid[r][i] for r in range(n) if grid[r][i]]
        conflicts += n - len(set(row))      # duplicates + missing in row
        conflicts += n - len(set(col))      # duplicates + missing in column
    return conflicts


# ---------------------------------------------------------------
# Landscape
# - every cell can be any of n numbers:          n^(n*n)
# - if every row is already a permutation:       (n!)^n
# - with first row + column fixed (what we search): n^((n-1)^2)
# ---------------------------------------------------------------
def landscape(n):
    free = (n - 1) * (n - 1)
    return n ** (n * n), math.factorial(n) ** n, n ** free


def is_valid(grid, r, c, value):
    n = len(grid)
    for k in range(n):
        if grid[r][k] == value or grid[k][c] == value:
            return False
    return True


def start_grid(n):
    """Empty grid with first row and first column = 1..n (symmetry trick)."""
    grid = [[0] * n for _ in range(n)]
    for i in range(n):
        grid[0][i] = i + 1
        grid[i][0] = i + 1
    return grid


# ---------------------------------------------------------------
# Depth Limited Search (DLS) = DFS that is not allowed to go deeper
# than `limit`. Backtracking: if a number breaks a rule we skip it,
# and when a branch fails we erase the number (undo) and try the next.
# Returns:  "found", "cutoff" (hit the limit), or "failure".
# ---------------------------------------------------------------
def dls(grid, free_cells, depth, limit, stats):
    n = len(grid)
    if depth == len(free_cells):           # all cells filled -> goal
        return "found"
    if depth == limit:                     # not allowed to go deeper
        return "cutoff"
    r, c = free_cells[depth]               # next cell to fill
    cutoff_happened = False
    for value in range(1, n + 1):
        if is_valid(grid, r, c, value):
            stats["nodes"] += 1
            grid[r][c] = value             # choose
            result = dls(grid, free_cells, depth + 1, limit, stats)
            if result == "found":
                return "found"
            if result == "cutoff":
                cutoff_happened = True
            grid[r][c] = 0                 # backtrack (undo)
    return "cutoff" if cutoff_happened else "failure"


# ---------------------------------------------------------------
# IDDFS: run DLS with limit 0, 1, 2, ... until a solution is found.
# Each round starts again from the empty grid, but can go one level
# deeper than before. It combines the low memory of DFS with the
# level-by-level behaviour of BFS.
# ---------------------------------------------------------------
def iddfs(n, verbose=True):
    stats = {"nodes": 0}
    free_cells = [(r, c) for r in range(1, n) for c in range(1, n)]
    for limit in range(len(free_cells) + 1):
        grid = start_grid(n)
        before = stats["nodes"]
        result = dls(grid, free_cells, 0, limit, stats)
        if verbose:
            print(f"  limit {limit:3}: {result:8} nodes this round = {stats['nodes'] - before:,}")
        if result == "found":
            return grid, stats["nodes"]
        if result == "failure":
            return None, stats["nodes"]
    return None, stats["nodes"]


if __name__ == "__main__":
    try:
        n = int(input("Enter n: "))
    except (ValueError, EOFError):
        n = 5
    print(f"\nLatin square n = {n}")
    raw, rows_perm, fixed = landscape(n)
    print(f"Landscape: n^(n*n) = {raw:.3e}   (n!)^n = {rows_perm:.3e}")
    print(f"With first row/column fixed: n^((n-1)^2) = {fixed:.3e}\n")

    t = time.time()
    grid, nodes = iddfs(n)
    secs = time.time() - t

    if grid:
        print("\nResult:")
        for row in grid:
            print(" ".join(str(v) for v in row))
        print(f"\nObjective (conflicts): {objective(grid)}")
    else:
        print("No solution.")
    print(f"Total nodes: {nodes:,}   Time: {secs:.3f}s")