"""
Task 2 - Sudoku Solver
Algorithm: Breadth First Search (BFS) with Backtracking

How we represent the problem:
- The board is a list of 81 numbers, read row by row (9 rows x 9 columns).
  A 0 means the cell is empty.
- Variable: every empty cell.
- Domain: the digits 1 to 9.
- Constraints: each digit can appear only once in every row,
  every column and every 3x3 box.
"""

import time
from collections import deque

PUZZLES = {
    "Easy": "530070000600195000098000060800060003400803001700020006060000280000419005000080079",
    "Medium": "020608000580009700000040000370000500600000004008000013000020000009800036000306090",
    "Hard": "800000000003600000070090200050007000000045700000100030001000068008500010090000400",
}


# Turns the 81-character puzzle string into a list of numbers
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


# Returns the digits that can still go into a cell, i.e. the ones
# not already used in its row, its column or its 3x3 box
def candidates(board, idx):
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


# Objective function
# Counts the problems on the board: empty cells and repeated digits
# in every row, column and box. A solved Sudoku scores 0.
def objective(board):
    units = []
    for i in range(9):
        units.append([i * 9 + k for k in range(9)])            # rows
        units.append([k * 9 + i for k in range(9)])            # columns
    for br in range(0, 9, 3):
        for bc in range(0, 9, 3):
            units.append([(br + i) * 9 + bc + j for i in range(3) for j in range(3)])   # boxes
    penalty = 0
    for unit in units:
        digits = [board[i] for i in unit if board[i] != 0]
        penalty += (9 - len(digits))                 # empty cells
        penalty += len(digits) - len(set(digits))    # repeated digits
    return penalty


# Landscape (how big the search space is)
# Every empty cell could hold any of the 9 digits, so there are
# 9 ^ (number of empty cells) possible ways to fill the board.
def landscape(board):
    empty = board.count(0)
    return empty, 9 ** empty


# BFS with backtracking
# Each board in the queue is a partly filled Sudoku.
# 1. Start with the puzzle in a queue (first in, first out).
# 2. Take the oldest board out of the queue.
# 3. Pick the empty cell that has the fewest possible digits.
# 4. For every possible digit, make a copy of the board with that digit
#    and add it to the back of the queue.
# 5. If some empty cell has no possible digit at all, the board can never
#    be solved, so we throw it away (this is the backtracking part).
# Because new boards always go to the back of the queue, the search
# looks at all boards of one level before going one level deeper.
def solve_bfs(board):
    queue = deque([board])
    expanded = 0
    max_queue = 1
    while queue:
        state = queue.popleft()
        expanded += 1

        empties = [i for i in range(81) if state[i] == 0]
        if not empties:                           # no empty cells left: solved
            return state, expanded, max_queue

        # find the empty cell with the fewest options
        best_cell, best_options = None, None
        for i in empties:
            opts = candidates(state, i)
            if best_options is None or len(opts) < len(best_options):
                best_cell, best_options = i, opts
            if len(opts) == 0:
                break
        if not best_options:                      # dead end: drop this board
            continue

        for digit in best_options:                # each option becomes a new board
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