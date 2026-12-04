"""Task 2: SAT formula for seating 100 guests at 10 tables of 10 chairs.

Variable x(g,t) is true if guest g sits at table t.
  (1) every guest sits somewhere:   x(g,1) v ... v x(g,10)
  (2) at most one table per guest:  ~x(g,t) v ~x(g,u)             for t < u
  (3) at most 10 guests per table:  AtMost10{ x(g,t) : all g }
      (100 guests and 100 chairs, so every table then has exactly 10)
  (4) forbidden pair (a,b):         ~x(a,t) v ~x(b,t)
  (5) must-sit-together (a,b):      x(a,t) <-> x(b,t)
  (6) gender: with 10 seats |M-F| <= 3 means M is 4, 5 or 6, so
      AtMost6{ x(m,t) : men }  and  AtMost6{ x(f,t) : women }
AtMost-k is turned into clauses with the sequential counter encoding.

MODEL
    Variables   : x(g,t), 100 guests x 10 tables = 1000, plus auxiliary counter
                  variables created by the encoding.
    Domain      : {True, False}.
    Constraints : clauses (1)-(6) above; the formula is their conjunction.
    Objective   : satisfy every clause, i.e. minimise the number of unsatisfied
                  clauses to 0.
    Landscape   : 2^1000 assignments of x(g,t); 100!/(10!)^10, about 10^92, are
                  seatings with 10 per table. Tables are interchangeable (10!
                  copies of each solution), so symmetry breaking is added.
"""
import random
import time
from itertools import combinations

from sat_solver import solve

GUESTS, TABLES, SEATS, MAX_SAME_GENDER = 100, 10, 10, 6


def x(g, t):
    """DIMACS variable number meaning guest g sits at table t."""
    return g * TABLES + t + 1


class CNF:
    """A formula in conjunctive normal form."""
    def __init__(self):
        """Start with the x(g,t) variables and no clauses."""
        self.num_vars = GUESTS * TABLES
        self.clauses = []

    def new_var(self):
        """Return a fresh auxiliary variable."""
        self.num_vars += 1
        return self.num_vars

    def at_most(self, lits, k):
        """s[j] true means: at least j+1 of the literals seen so far are true."""
        if len(lits) <= k:
            return
        prev = []
        for lit in lits:
            s = [self.new_var() for _ in range(k)]
            self.clauses.append([-lit, s[0]])
            for j in range(len(prev)):
                self.clauses.append([-prev[j], s[j]])
                if j + 1 < k:
                    self.clauses.append([-lit, -prev[j], s[j + 1]])
            if prev:
                self.clauses.append([-lit, -prev[k - 1]])   # would be k+1
            prev = s


def build(men, women, forbidden, together):
    """Build the SAT formula for the given guest lists."""
    f = CNF()
    for g in range(GUESTS):
        f.clauses.append([x(g, t) for t in range(TABLES)])
        for t, u in combinations(range(TABLES), 2):
            f.clauses.append([-x(g, t), -x(g, u)])
    for t in range(TABLES):
        f.at_most([x(g, t) for g in range(GUESTS)], SEATS)
        f.at_most([x(g, t) for g in men], MAX_SAME_GENDER)
        f.at_most([x(g, t) for g in women], MAX_SAME_GENDER)
        for a, b in forbidden:
            f.clauses.append([-x(a, t), -x(b, t)])
        for a, b in together:
            f.clauses.append([-x(a, t), x(b, t)])
            f.clauses.append([x(a, t), -x(b, t)])
    # symmetry breaking: tables are identical, so guest g can use tables 0..g
    f.clauses += [[-x(g, t)] for g in range(TABLES) for t in range(g + 1, TABLES)]
    return f


def sample_data(seed=1):
    """Random example lists, built around a hidden valid seating."""
    rng = random.Random(seed)
    men, women = list(range(0, 50)), list(range(50, 100))
    rng.shuffle(men)
    rng.shuffle(women)
    hidden = {g: i // 5 for group in (men, women) for i, g in enumerate(group)}
    pairs = list(combinations(range(GUESTS), 2))
    together = rng.sample([p for p in pairs if hidden[p[0]] == hidden[p[1]]], 20)
    forbidden = rng.sample([p for p in pairs if hidden[p[0]] != hidden[p[1]]], 150)
    return sorted(men), sorted(women), forbidden, together


def check(tables, men, forbidden, together):
    """Verify a seating directly against the problem statement."""
    table_of = {g: t for t, group in enumerate(tables) for g in group}
    assert sorted(table_of) == list(range(GUESTS))
    assert all(len(group) == SEATS for group in tables)
    assert all(abs(2 * len(set(group) & set(men)) - SEATS) <= 3 for group in tables)
    assert all(table_of[a] != table_of[b] for a, b in forbidden)
    assert all(table_of[a] == table_of[b] for a, b in together)


if __name__ == "__main__":
    men, women, forbidden, together = sample_data()
    f = build(men, women, forbidden, together)
    with open("seating.cnf", "w") as out:       # standard DIMACS format
        out.write(f"p cnf {f.num_vars} {len(f.clauses)}\n")
        out.writelines(" ".join(map(str, c)) + " 0\n" for c in f.clauses)
    print(f"Formula: {f.num_vars} variables, {len(f.clauses)} clauses -> seating.cnf")

    start = time.time()
    model = solve(f.num_vars, f.clauses)
    print(f"Solver time: {time.time() - start:.1f}s")
    if model is None:
        print("UNSATISFIABLE")
    else:
        tables = [[g for g in range(GUESTS) if x(g, t) in model] for t in range(TABLES)]
        check(tables, men, forbidden, together)
        for t, group in enumerate(tables, 1):
            m = len(set(group) & set(men))
            print(f"Table {t:2d} (M={m}, F={SEATS - m}):", " ".join(f"M{g + 1}" for g in group))
        print("All conditions verified.")