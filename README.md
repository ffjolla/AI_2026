# AI_2026

This repository contains my assignments for the Artificial Intelligence course at the University of Prishtina.

## Detyra 1

The first assignment is about uninformed search techniques. For each problem, the code explains how the problem is modeled, which variables and domains are used, the objective function and the size of the search space (landscape).

### 1. Social Golfers Problem

File: `1_social_golfers.py`

32 golfers play once a week in 8 groups of 4. The goal is to plan as many weeks as possible so that no two golfers play in the same group more than once. The schedule is filled seat by seat using DFS with backtracking: if no player fits a seat, the last choice is undone and the next player is tried. To make the search faster, the program skips schedules that are the same with groups or players renamed, and tries the players in a mixed order. It finds a valid schedule for 7 weeks.

### 2. Sudoku Solver

File: `2_sudoku_bfs.py`

The program solves three Sudoku puzzles: easy, medium and hard. It uses BFS, keeping partly filled boards in a queue and exploring them level by level. For each board it picks the empty cell with the fewest possible digits and creates a new board for each option. Boards that reach a dead end are dropped, which is the backtracking part. All three puzzles are solved.

### 3. Latin Square

File: `3_latin_square_iddfs.py`

Given a number n, the program builds an n×n grid where every number from 1 to n appears exactly once in each row and column. It uses IDDFS: a depth-limited DFS is run again and again with a growing depth limit until the grid is complete. Numbers that break a rule are skipped, and dead ends are undone. To make the search smaller, the first row and column are filled with 1 to n from the start.

### 4. Search Trees

File: `Search_Trees.pdf`

Hand-drawn search trees for three problems. Each page shows the initial state, the goal state and the tree of possible moves.

- 8-Puzzle: the empty square moves up, down, left or right. The goal is reached in two moves (down, then right).
- Missionaries and Cannibals: three missionaries and three cannibals cross a river without the cannibals ever outnumbering the missionaries. The tree shows both possible first moves, and the solution takes 11 crossings.
- Rotating Workforce Scheduling: a small example with 5 employees and day, afternoon and night shifts. The tree shows the first two days, and branches with forbidden shift sequences (like a night shift followed by a day shift) are crossed out.

## How to run

You only need Python 3. Go to the `Detyra1` folder and run any of the files, for example:

```
python 2_sudoku_bfs.py
```

The Latin Square program will ask you to enter a number n, for example 5.