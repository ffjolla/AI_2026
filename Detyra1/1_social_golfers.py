"""
Task 1 - Social Golfers Problem
Algorithm: Depth First Search (DFS) with Backtracking

32 golfers play once a week in 8 groups of 4. We want a schedule for as
many weeks as possible where no two golfers ever play in the same group twice.

How we represent the problem:
- A schedule is a list of weeks. Each week is a list of groups, and each
  group is a list of player numbers (0 to 31).
- Variable: one seat in the schedule (which week, which group, which position).
- Domain: the players 0, 1, ..., 31 (any player could sit in a seat).
- Constraints:
    1) every player plays exactly once per week
    2) two players can be in the same group at most once in the whole schedule
"""

import math
import sys
import time

sys.setrecursionlimit(10000)

G, P = 8, 4            # 8 groups of 4 players = 32 golfers
TIME_LIMIT = 60        # how many seconds DFS may spend on each number of weeks


# Objective function
# Gives a schedule a score: +1 for every time two players meet again,
# and +1 for every player who is missing or appears twice in a week.
# A perfect schedule scores 0, so lower is better.
def objective(schedule, n):
    penalty = 0
    met = {}
    for week in schedule:
        players = [x for group in week for x in group]
        penalty += n - len(set(players))           # missing or duplicated players
        for group in week:
            for i in range(len(group)):
                for j in range(i + 1, len(group)):
                    pair = (min(group[i], group[j]), max(group[i], group[j]))
                    met[pair] = met.get(pair, 0) + 1
    penalty += sum(count - 1 for count in met.values() if count > 1)
    return penalty


# Landscape (how big the search space is)
# The number of ways to split n players into g groups of p for ONE week is
#     n! / ((p!)^g * g!)
# For w weeks you raise this number to the power w.
def landscape(g, p):
    n = g * p
    return math.factorial(n) // (math.factorial(p) ** g * math.factorial(g))


# The order in which DFS tries the players
# If we always tried players 0, 1, 2, ... then in weeks 2-5 the players 0-15
# would only be grouped with each other (and 16-31 with each other). After
# week 5 everyone in each half has met, so week 6 becomes impossible and the
# search gets stuck at 5 weeks.
# To avoid this, each week (from week 3 on) tries the players in a "jumping"
# order: player i gets the key (i * m) % n, and players are tried from the
# smallest key up. Every week uses a different m (3, 5, 7, ...). Because m
# shares no factor with n, every player still appears exactly once.
# Example for m = 3: 0, 11, 22, 1, 12, 23, 2, ...  This mixes the players early.
def stride_order(n, w):
    multipliers = [m for m in range(3, 10 * n) if math.gcd(m, n) == 1]
    order = []
    for k in range(w):
        players = list(range(n))
        if k >= 2:
            m = multipliers[k - 2]
            players.sort(key=lambda i: (i * m) % n)
        order.append(players)
    return order


class Timeout(Exception):
    pass


# DFS with backtracking
# We fill the seats one at a time: week 1 group 1 seat 1, then seat 2, and so on.
# For each seat we try the players one by one and skip any player who breaks a
# rule. If no player fits a seat, we undo the last choice (backtrack) and try
# the next player there.
#
# Many schedules are really the same schedule with the groups, players or
# weeks renamed. These four rules make sure we only search one version of each:
#   S1  the players inside a group are kept in increasing order
#   S2  each group starts with the smallest player who is still free
#       (so week 1 is always 0,1,2,3 | 4,5,6,7 | ...)
#   S3  the first group of week 2 is always 0, 4, 8, 12
#       (one player from each of the first four groups of week 1)
#   S4  the weeks are kept in order of player 0's partner,
#       because the order of the weeks does not matter
def solve_dfs(g, p, w, time_limit):
    n = g * p
    order = stride_order(n, w)
    schedule = [[[] for _ in range(g)] for _ in range(w)]
    used = [[False] * n for _ in range(w)]        # used[week][player]: already plays that week?
    met = [[False] * n for _ in range(n)]          # met[a][b]: have a and b played together?
    stats = {"nodes": 0, "backtracks": 0}
    deadline = time.time() + time_limit

    # Can this player sit in this group right now?
    def allowed(week, group, player):
        if used[week][player]:                     # already plays this week
            return False
        members = schedule[week][group]
        if not members:                            # rule S2
            smallest_free = next(x for x in range(n) if not used[week][x])
            return player == smallest_free
        if player < members[-1]:                   # rule S1
            return False
        for other in members:                      # has already played with someone here
            if met[player][other]:
                return False
        if group == 0:
            seat = len(members)
            if week == 1 and player != seat * p:   # rule S3
                return False
            if week >= 2 and seat == 1 and player <= schedule[week - 1][0][1]:   # rule S4
                return False
        return True

    def dfs(slot):
        if time.time() > deadline:
            raise Timeout
        week, rest = divmod(slot, n)
        if week == w:                              # every seat is filled, so we found a schedule
            return True
        group = rest // p
        for player in order[week]:
            if allowed(week, group, player):
                stats["nodes"] += 1
                members = schedule[week][group]
                # put the player in the seat
                for other in members:
                    met[player][other] = met[other][player] = True
                members.append(player)
                used[week][player] = True
                # move on to the next seat
                if dfs(slot + 1):
                    return True
                # it didn't work out: take the player back out (backtracking)
                stats["backtracks"] += 1
                used[week][player] = False
                members.pop()
                for other in members:
                    met[player][other] = met[other][player] = False
        return False

    try:
        found = dfs(0)
    except Timeout:
        found = None                               # ran out of time, so we don't know
    return found, schedule, stats


def print_schedule(schedule):
    for i, week in enumerate(schedule):
        print(f"  Week {i + 1:2}: " + " | ".join(",".join(str(x) for x in grp) for grp in week))


if __name__ == "__main__":
    n = G * P
    # Each week a player meets p-1 new people and there are only n-1 others,
    # so there can be at most (n-1)/(p-1) weeks.
    upper = (n - 1) // (P - 1)
    print(f"Social Golfers: {n} players, {G} groups of {P}")
    one_week = landscape(G, P)
    print(f"Landscape: ways to form ONE week = {one_week:,}")
    print(f"           for w weeks = ({one_week:.3e})^w")
    print(f"Upper bound on weeks: (n-1)/(p-1) = {upper}\n")

    # Try 1 week, then 2 weeks, and so on, until DFS can't find a schedule
    best = None
    for w in range(1, upper + 1):
        t = time.time()
        found, schedule, stats = solve_dfs(G, P, w, TIME_LIMIT)
        status = {True: "FOUND", False: "IMPOSSIBLE", None: "TIMEOUT"}[found]
        print(f"  w = {w:2}: {status:10} nodes = {stats['nodes']:>11,}  "
              f"backtracks = {stats['backtracks']:>11,}  time = {time.time() - t:6.2f}s")
        if found:
            best = (w, schedule)
        else:
            break

    if best:
        w, schedule = best
        print(f"\nBest schedule found by DFS: {w} weeks")
        print_schedule(schedule)
        print(f"Objective value (0 = perfect): {objective(schedule, n)}")