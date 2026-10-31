"""
Task 1 - Social Golfers Problem
Algorithm: Depth First Search (DFS) with Backtracking

n = g * p golfers play once a week in g groups of p players.
Goal: build a schedule for w weeks so that no two golfers
are ever in the same group more than once.

Representation
- A schedule is a list of weeks; each week is a list of g groups;
  each group is a list of p player numbers (0 .. n-1).
- Variable : one "slot" = (week, group, position in group)
- Domain   : the players {0, 1, ..., n-1}
- Constraints:
    1) every player plays exactly once per week
    2) two players may share a group at most once over all weeks
"""

import math
import sys
import time

sys.setrecursionlimit(10000)


# ---------------------------------------------------------------
# Objective function
# Counts how many times a pair of players meets AGAIN (repeated
# meetings) plus how many times a player is missing/duplicated in
# a week. A perfect schedule has value 0.  We want to MINIMIZE it.
# ---------------------------------------------------------------
def objective(schedule, n):
    penalty = 0
    met = {}
    for week in schedule:
        players = [x for group in week for x in group]
        penalty += n - len(set(players))           # missing / duplicated players
        for group in week:
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    pair = (min(group[i], group[j]), max(group[i], group[j]))
                    met[pair] = met.get(pair, 0) + 1
    penalty += sum(count - 1 for count in met.values() if count > 1)
    return penalty


# ---------------------------------------------------------------
# Landscape (size of the search space)
# Number of ways to split n players into g groups of p (one week):
#        n! / ( (p!)^g * g! )
# For w weeks this number is raised to the power w.
# ---------------------------------------------------------------
def landscape(g, p, w):
    n = g * p
    one_week = math.factorial(n) // (math.factorial(p) ** g * math.factorial(g))
    return one_week, one_week ** w


# ---------------------------------------------------------------
# DFS with backtracking
# We fill the slots one by one: week 0 group 0 pos 0, pos 1, ...
# For each slot we try every player. If the player breaks a rule
# we skip it. If we reach a dead end we UNDO (backtrack) the last
# choice and try the next player.
# ---------------------------------------------------------------
def solve_dfs(g, p, w, time_limit=20):
    n = g * p
    schedule = [[[] for _ in range(g)] for _ in range(w)]
    used = [[False] * n for _ in range(w)]        # used[week][player]
    met = [[False] * n for _ in range(n)]          # met[a][b] -> already played together?
    stats = {"nodes": 0}
    start = time.time()

    def allowed(week, group, player):
        if used[week][player]:                     # already plays this week
            return False
        members = schedule[week][group]
        if not members:
            # symmetry breaking: a group always starts with the smallest
            # free player (the order of groups does not matter)
            smallest_free = next(x for x in range(n) if not used[week][x])
            return player == smallest_free
        if player < members[-1]:                   # symmetry breaking: players sorted in group
            return False
        for other in members:                      # pair already met?
            if met[player][other]:
                return False
        return True

    def dfs(slot):
        if time.time() - start > time_limit:
            raise TimeoutError
        week, rest = divmod(slot, n)
        if week == w:                              # all slots filled -> solution
            return True
        group = rest // p
        for player in range(n):
            if allowed(week, group, player):
                stats["nodes"] += 1
                members = schedule[week][group]
                # --- make the choice ---
                for other in members:
                    met[player][other] = met[other][player] = True
                members.append(player)
                used[week][player] = True
                # --- go deeper ---
                if dfs(slot + 1):
                    return True
                # --- backtrack: undo the choice ---
                used[week][player] = False
                members.pop()
                for other in members:
                    met[player][other] = met[other][player] = False
        return False

    try:
        found = dfs(0)
    except TimeoutError:
        found = None                               # unknown (ran out of time)
    return found, schedule, stats["nodes"], time.time() - start


def print_schedule(schedule):
    for i, week in enumerate(schedule):
        print(f"  Week {i + 1:2}: " + " | ".join(",".join(str(x) for x in grp) for grp in week))


def max_weeks(g, p, time_limit=20, max_w=10):
    """Try w = 1, 2, 3, ... with DFS until it fails or runs out of time."""
    best = None
    for w in range(1, max_w + 1):
        found, schedule, nodes, secs = solve_dfs(g, p, w, time_limit)
        status = {True: "FOUND", False: "IMPOSSIBLE", None: "TIMEOUT"}[found]
        print(f"w = {w:2}: {status:10} nodes = {nodes:>10,}  time = {secs:.2f}s")
        if found:
            best = (w, schedule)
        else:
            break
    return best


if __name__ == "__main__":
    # ---- Small example first: 9 golfers, 3 groups of 3 ----
    # Small enough that DFS can check EVERY possibility,
    # so it can also prove when something is impossible.
    print("Small example: 9 players, 3 groups of 3")
    w, schedule = max_weeks(3, 3, time_limit=20, max_w=5)
    print_schedule(schedule)
    print()

    g, p = 8, 4                                    # 32 golfers, groups of 4
    n = g * p
    print(f"Social Golfers: {n} players, {g} groups of {p}\n")

    one_week, _ = landscape(g, p, 1)
    print(f"Landscape: ways to form ONE week = {one_week:,}")
    print(f"           for w weeks = ({one_week:.3e})^w\n")

    # Upper bound: each player meets p-1 new players per week and there are
    # only n-1 other players, so w <= (n-1)/(p-1)
    print(f"Upper bound on weeks: (n-1)/(p-1) = {(n - 1) // (p - 1)}\n")

    best = max_weeks(g, p, time_limit=20, max_w=10)

    if best:
        w, schedule = best
        print(f"\nBest schedule found by DFS: {w} weeks")
        print_schedule(schedule)
        print(f"Objective value (0 = perfect): {objective(schedule, n)}")