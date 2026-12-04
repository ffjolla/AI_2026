"""A small CDCL SAT solver (pure Python, no libraries).
Clauses are lists of non-zero integers, e.g. [1, -2] means x1 OR NOT x2."""


def solve(num_vars, clauses):
    """Return the set of true variables, or None if unsatisfiable."""
    value = [0] * (num_vars + 1)      # 1 true, -1 false, 0 unassigned
    level = [0] * (num_vars + 1)
    reason = [None] * (num_vars + 1)
    phase = [-1] * (num_vars + 1)
    activity = [0.0] * (num_vars + 1)
    watches = {}
    trail, marks = [], []
    head = 0
    bump = 1.0

    def lit_value(l):
        """Value of a literal: 1 true, -1 false, 0 unassigned."""
        return value[l] if l > 0 else -value[-l]

    def assign(l, why):
        """Make literal l true and remember the clause that forced it."""
        v = abs(l)
        value[v] = 1 if l > 0 else -1
        level[v], reason[v] = len(marks), why
        trail.append(l)

    def watch(c):
        """Watch the first two literals of a clause."""
        watches.setdefault(c[0], []).append(c)
        watches.setdefault(c[1], []).append(c)

    def propagate():
        """Unit propagation. Returns a conflicting clause or None."""
        nonlocal head
        while head < len(trail):
            false_lit = -trail[head]
            head += 1
            old = watches.get(false_lit, [])
            kept = watches[false_lit] = []
            for i, c in enumerate(old):
                if c[0] == false_lit:
                    c[0], c[1] = c[1], c[0]
                if lit_value(c[0]) == 1:
                    kept.append(c)
                    continue
                for k in range(2, len(c)):
                    if lit_value(c[k]) != -1:          # new literal to watch
                        c[1], c[k] = c[k], c[1]
                        watches.setdefault(c[1], []).append(c)
                        break
                else:
                    kept.append(c)
                    if lit_value(c[0]) == -1:
                        kept.extend(old[i + 1:])
                        return c
                    assign(c[0], c)
        return None

    for c in clauses:
        c = list(dict.fromkeys(c))
        if len(c) == 1:
            if lit_value(c[0]) == -1:
                return None
            if lit_value(c[0]) == 0:
                assign(c[0], None)
        else:
            watch(c)

    conflicts, restart_at = 0, 100
    while True:
        conflict = propagate()
        if conflict:
            if not marks:
                return None                              # UNSAT
            conflicts += 1
            # first-UIP conflict analysis
            learnt, seen, pending = [], set(), 0
            clause, i, p = conflict, len(trail) - 1, None
            while True:
                for q in clause:
                    v = abs(q)
                    if q != p and v not in seen and level[v] > 0:
                        seen.add(v)
                        activity[v] += bump
                        if level[v] == len(marks):
                            pending += 1
                        else:
                            learnt.append(q)
                while abs(trail[i]) not in seen:
                    i -= 1
                p = trail[i]
                i -= 1
                pending -= 1
                if pending == 0:
                    break
                clause = reason[abs(p)]
            learnt.insert(0, -p)
            bump *= 1.05
            if bump > 1e100:
                activity[:] = [a * 1e-100 for a in activity]
                bump *= 1e-100
            back = max((level[abs(q)] for q in learnt[1:]), default=0)
            if len(learnt) > 1:
                k = next(k for k in range(1, len(learnt)) if level[abs(learnt[k])] == back)
                learnt[1], learnt[k] = learnt[k], learnt[1]
            undo_to = back
        elif conflicts >= restart_at:
            restart_at = conflicts + int(restart_at ** 0.5) * 20
            learnt, undo_to = None, 0
        else:
            free = [v for v in range(1, num_vars + 1) if value[v] == 0]
            if not free:
                return {v for v in range(1, num_vars + 1) if value[v] == 1}
            v = max(free, key=activity.__getitem__)
            marks.append(len(trail))
            assign(v * phase[v], None)
            continue
        # backjump (or restart)
        if len(marks) > undo_to:
            for l in trail[marks[undo_to]:]:
                v = abs(l)
                phase[v], value[v] = value[v], 0
            del trail[marks[undo_to]:]
            del marks[undo_to:]
        head = len(trail)
        if conflict:
            if len(learnt) > 1:
                watch(learnt)
            assign(learnt[0], learnt if len(learnt) > 1 else None)