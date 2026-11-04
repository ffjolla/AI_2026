"""
Task 3 - Latin Square
Algorithm: Iterative Deepening Depth First Search (IDDFS) with Backtracking

A Latin square of size n is an n x n grid filled with the numbers 1 to n,
where every number appears exactly once in each row and each column.

How we represent the problem:
- The grid is a list of n rows. A 0 means the cell is still empty.
- Variable: every cell of the grid (n * n cells).
- Domain: the numbers 1 to n.
- Constraints: no number may repeat in a row or in a column.
- Shortcut: we fill the first row and the first column with 1, 2, ..., n
  right away. Any Latin square can be rearranged to start like this, so we
  don't lose any answers, and there are far fewer cells left to search.
- The remaining (n-1) * (n-1) cells are filled from left to right, top to
  bottom. The "depth" in the search tree is how many of them are filled.
"""

import math
import time


# Objective function
# Counts the conflicts: for every row and every column, how many numbers
# are repeated or missing. A correct Latin square has 0 conflicts.
def objective(grid):
    n = len(grid)
    conflicts = 0
    for i in range(n):
        row = [v for v in grid[i] if v]
        col = [grid[r][i] for r in range(n) if grid[r][i]]
        conflicts += n - len(set(row))
        conflicts += n - len(set(col))
    return conflicts


# Landscape (how big the search space is), counted three ways:
# - any number in any cell:                     n^(n*n)
# - every row already uses each number once:    (n!)^n
# - first row and column fixed (what we search): n^((n-1)^2)
def landscape(n):
    free = (n - 1) * (n - 1)
    return n ** (n * n), math.factorial(n) ** n, n ** free


# Checks whether a number can go into a cell, i.e. it is not
# already in the same row or the same column
def is_valid(grid, r, c, value):
    n = len(grid)
    for k in range(n):
        if grid[r][k] == value or grid[k][c] == value:
            return False
    return True


# Creates an empty grid with the first row and first column already filled
def start_grid(n):
    grid = [[0] * n for _ in range(n)]
    for i in range(n):
        grid[0][i] = i + 1
        grid[i][0] = i + 1
    return grid


# Depth Limited Search (DLS)
# This is a normal DFS that is not allowed to go deeper than `limit`.
# For the next empty cell it tries 1, 2, ..., n and skips numbers that break
# a rule. If a choice leads to a dead end, it erases the number again
# (backtracking) and tries the next one.
# It returns "found" (the grid is complete), "cutoff" (it stopped because of
# the depth limit), or "failure" (there is no solution at all).
def dls(grid, free_cells, depth, limit, stats):
    n = len(grid)
    if depth == len(free_cells):           # every cell is filled
        return "found"
    if depth == limit:                     # we are not allowed to go deeper
        return "cutoff"
    r, c = free_cells[depth]               # the next cell to fill
    cutoff_happened = False
    for value in range(1, n + 1):
        if is_valid(grid, r, c, value):
            stats["nodes"] += 1
            grid[r][c] = value             # try this number
            result = dls(grid, free_cells, depth + 1, limit, stats)
            if result == "found":
                return "found"
            if result == "cutoff":
                cutoff_happened = True
            grid[r][c] = 0                 # undo it (backtracking)
    return "cutoff" if cutoff_happened else "failure"


# IDDFS
# Runs DLS again and again with a growing limit: 0, 1, 2, ...
# Every round starts from the empty grid but may go one level deeper.
# This way it uses as little memory as DFS but explores level by level like BFS.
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
        n = 5                              # use 5 if the input is not a number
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