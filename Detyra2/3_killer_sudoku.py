"""Task 3: Killer Sudoku as a CSP.

Variables   : 81 cells
Domains     : 1..9
Constraints : different values in each row, column, box and cage;
              the values of each cage add up to the cage sum.
Objective   : find a complete grid with 0 violated constraints.
Landscape   : 9^81, about 2 x 10^77, complete grids before any pruning.
Method      : backtracking + constraint propagation + MRV (smallest domain first).
To solve another puzzle from sudoku.com/killer, edit CAGES: (sum, "rc rc ...").
"""
from itertools import combinations

CAGES = [
    (3, "11 12"), (15, "13 14 15"), (22, "16 25 26 35"), (4, "17 27"), (16, "18 28"),
    (15, "19 29 39 49"), (25, "21 22 31 32"), (17, "23 24"), (9, "33 34 44"),
    (8, "36 46 56"), (20, "37 38 47"), (6, "41 51"), (14, "42 43"), (17, "45 55 65"),
    (17, "48 57 58"), (13, "52 53 62"), (20, "54 64 74"), (12, "59 69"),
    (27, "61 71 81 91"), (6, "63 72 73"), (20, "66 76 77"), (6, "67 68"),
    (10, "75 84 85 94"), (14, "78 79 88 89"), (8, "82 92"), (16, "83 93"),
    (15, "86 87"), (13, "95 96 97"), (17, "98 99"),
]

CELLS = [(r, c) for r in range(9) for c in range(9)]
cages = [(total, [(int(p[0]) - 1, int(p[1]) - 1) for p in text.split()])
         for total, text in CAGES]
assert sorted(cell for _, cs in cages for cell in cs) == CELLS, "cages must cover every cell once"
assert sum(total for total, _ in cages) == 405, "cage sums must add up to 405"

# neighbours = cells that must hold a different value
neighbours = {
    a: {b for b in CELLS if b != a and (
        a[0] == b[0] or a[1] == b[1] or (a[0] // 3, a[1] // 3) == (b[0] // 3, b[1] // 3))}
    for a in CELLS}
for _, cs in cages:
    for a in cs:
        neighbours[a] |= set(cs) - {a}


def prune_cage(domains, total, cs):
    """Keep only digits that belong to some valid digit set for this cage."""
    fixed = {next(iter(domains[c])) for c in cs if len(domains[c]) == 1}
    possible = set().union(*(domains[c] for c in cs))
    allowed = set()
    for combo in combinations(sorted(possible), len(cs)):
        if sum(combo) == total and fixed <= set(combo) \
                and all(domains[c] & set(combo) for c in cs):
            allowed |= set(combo)
    for c in cs:
        domains[c] = domains[c] & allowed


def propagate(domains):
    """Apply the constraints until nothing changes. False = contradiction."""
    while True:
        before = sum(map(len, domains.values()))
        for cell in CELLS:
            if len(domains[cell]) == 1:
                for other in neighbours[cell]:
                    domains[other] = domains[other] - domains[cell]
        for total, cs in cages:
            prune_cage(domains, total, cs)
        if not all(domains.values()):
            return False
        if sum(map(len, domains.values())) == before:
            return True


nodes = 0


def search(domains):
    """Backtracking search; return solved domains or None."""
    global nodes
    if not propagate(domains):
        return None
    open_cells = [c for c in CELLS if len(domains[c]) > 1]
    if not open_cells:
        return domains
    cell = min(open_cells, key=lambda c: len(domains[c]))    # MRV
    for value in sorted(domains[cell]):
        nodes += 1
        result = search({**domains, cell: {value}})
        if result:
            return result
    return None


if __name__ == "__main__":
    solution = search({c: set(range(1, 10)) for c in CELLS})
    if not solution:
        print("No solution")
    else:
        grid = {c: next(iter(solution[c])) for c in CELLS}
        # independent check
        assert all(grid[a] != grid[b] for a in CELLS for b in neighbours[a])
        assert all(sum(grid[c] for c in cs) == total for total, cs in cages)
        for r in range(9):
            if r in (3, 6):
                print("------+-------+------")
            print(" | ".join(" ".join(str(grid[r, c]) for c in range(k, k + 3)) for k in (0, 3, 6)))
        print("Search nodes:", nodes, "- solution verified.")