"""
Task 2 - Sudoku Solver
Algorithm: Breadth First Search (BFS) with Backtracking (pruning)

Representation
- The board is a list of 81 numbers (9 rows x 9 columns, row by row).
  0 means "empty cell".
- Variable : every EMPTY cell
- Domain   : the digits {1, ..., 9}
- Constraints: a digit may appear only once in each
               row, each column and each 3x3 box.
"""

import time
from collections import deque

PUZZLES = {
    "Easy": "530070000600195000098000060800060003400803001700020006060000280000419005000080079",
    "Medium": "020608000580009700000040000370000500600000004008000013000020000009800036000306090",
    "Hard": "800000000003600000070090200050007000000045700000100030001000068008500010090000400",
}


def parse(text):
    return [int(ch) for ch in text]


def print_board(board):
    for r in range(9):
        if r in (3, 6):
            print("  ------+-------+------")
        row = ""
        for c in range(9):
            if c in (3, 6):
                row += "| "
            v = board[r * 9 + c]
            row += (str(v) if v else ".") + " "
        print("  " + row)


def candidates(board, idx):
    """Digits that can legally go into cell idx (row, column, box check)."""
    r, c = divmod(idx, 9)
    taken = set()
    for k in range(9):
        taken.add(board[r * 9 + k])                # same row
        taken.add(board[k * 9 + c])                # same column
    br, bc = 3 * (r // 3), 3 * (c // 3)
    for i in range(br, br + 3):
        for j in range(bc, bc + 3):
            taken.add(board[i * 9 + j])            # same 3x3 box
    return [d for d in range(1, 10) if d not in taken]


# ---------------------------------------------------------------
# Objective function: number of rule violations.
# For every row, column and box: count duplicate digits and
# empty cells. A solved Sudoku has value 0 (we MINIMIZE).
# ---------------------------------------------------------------
def objective(board):
    units = []
    for i in range(9):
        units.append([i * 9 + k for k in range(9)])            # rows
        units.append([k * 9 + i for k in range(9)])            # columns
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            units.append([(br + i) * 9 + bc + j for i in range(3) for j in range(3)])
    penalty = 0
    for unit in units:
        digits = [board[i] for i in unit if board[i] != 0]
        penalty += (9 - len(digits))                 # empty cells
        penalty += len(digits) - len(set(digits))    # duplicates
    return penalty


# ---------------------------------------------------------------
# Landscape: each empty cell can hold 1..9, so
#       search space = 9 ^ (number of empty cells)
# (a fully empty board would be 9^81)
# ---------------------------------------------------------------
def landscape(board):
    empty = board.count(0)
    return empty, 9 ** empty


# ---------------------------------------------------------------
# BFS with backtracking
# A "state" is a (partly filled) board.
# - Start: the puzzle goes into a queue (FIFO = first in, first out).
# - Take the oldest board out of the queue.
# - Choose one empty cell (the one with the fewest legal digits).
# - For every legal digit create a new board and add it to the END
#   of the queue.
# - If a board has an empty cell with NO legal digit it is a dead end:
#   we drop it (this is the backtracking/pruning part - we never
#   continue a branch that already breaks a rule).
# Because of the FIFO queue the tree is explored LEVEL BY LEVEL.
# ---------------------------------------------------------------
def solve_bfs(board):
    queue = deque([board])
    expanded = 0
    max_queue = 1
    while queue:
        state = queue.popleft()
        expanded += 1

        empties = [i for i in range(81) if state[i] == 0]
        if not empties:                           # no empty cell -> solved
            return state, expanded, max_queue

        # choose the most constrained empty cell
        best_cell, best_options = None, None
        for i in empties:
            opts = candidates(state, i)
            if best_options is None or len(opts) < len(best_options):
                best_cell, best_options = i, opts
            if len(opts) == 0:
                break
        if not best_options:                      # dead end -> backtrack (drop it)
            continue

        for digit in best_options:                # children = next level
            child = state[:]
            child[best_cell] = digit
            queue.append(child)
        max_queue = max(max_queue, len(queue))
    return None, expanded, max_queue


if __name__ == "__main__":
    for level, text in PUZZLES.items():
        board = parse(text)
        empty, space = landscape(board)
        print(f"=============== {level} ===============")
        print_board(board)
        print(f"Empty cells: {empty}   Landscape: 9^{empty} = {space:.3e}")
        print(f"Objective before: {objective(board)}")

        t = time.time()
        solution, expanded, max_queue = solve_bfs(board)
        secs = time.time() - t

        if solution:
            print("\nSolution:")
            print_board(solution)
            print(f"Objective after: {objective(solution)}  (0 = solved)")
        else:
            print("No solution.")
        print(f"States expanded: {expanded:,}   Biggest queue: {max_queue:,}   Time: {secs:.3f}s\n")