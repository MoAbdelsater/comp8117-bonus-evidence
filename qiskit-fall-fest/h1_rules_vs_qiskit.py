"""H1: transcription contract (H1a) and the printed rules vs Qiskit on every reachable state (H1b, H1c)."""
from collections import deque
from game import *

print("H1a. Handout examples, both mappings")
start = {SLEEP: EMPTY, AWAKE: tok(B)}                       # blue cat on Awake
g = run(["Z", "X"], start)
print("  game  Z,X from blue on Awake ->", show(g), "(handout: red cat on Sleep)")
for awake_is_one in (True, False):
    q = qiskit_state(["Z", "X"], value(start, awake_is_one))
    label = "Awake=|1>" if awake_is_one else "Awake=|0>"
    print(f"  Qiskit {label}: {np.round(q, 3)}  matches handout: "
          f"{same_up_to_positive_scale(value(g, awake_is_one), q)}")
start = {SLEEP: tok(B), AWAKE: EMPTY}
g = run(["H", "H"], start)
for awake_is_one in (True, False):
    q = qiskit_state(["H", "H"], value(start, awake_is_one))
    print(f"  H,H  Awake={'|1>' if awake_is_one else '|0>'}: game {show(g)}, matches Qiskit: "
          f"{same_up_to_positive_scale(value(g, awake_is_one), q)}")

print("\nH1b/H1c. Breadth-first search over every state reachable from a blue token on Sleep")
start = {SLEEP: tok(B), AWAKE: EMPTY}
key = lambda s: (s[SLEEP], s[AWAKE])
seen, path_to, queue = {key(start): start}, {key(start): []}, deque([start])
transitions = agree = 0
missing_first = {}
used = set()
while queue:
    s = queue.popleft()
    for c in CARDS:
        missing = set()
        t = play(c, s, missing=missing, used=used)
        for m in missing:
            missing_first.setdefault(m, path_to[key(s)] + [c])
        transitions += 1
        agree += same_up_to_positive_scale(value(t), qiskit_state([c], value(s)))
        if key(t) not in seen:
            seen[key(t)] = t
            path_to[key(t)] = path_to[key(s)] + [c]
            queue.append(t)

one = sum(1 for s in seen.values() if (s[SLEEP] is EMPTY) != (s[AWAKE] is EMPTY))
print(f"  reachable states: {len(seen)} ({one} with one occupied position, {len(seen) - one} with both)")
print(f"  transitions checked: {transitions}; equal to Qiskit up to a positive scale: {agree}")
print(f"  printed table entries used: {len(used & set(TABLE))} of {len(TABLE)}")
mixed_meets_single = [k for k in used if len({len(t) for t in k}) > 1]
print(f"  collisions of a one-colour with a two-colour token: {len(mixed_meets_single)}")
print(f"  collisions NOT in the printed table: {len(missing_first)}")
for m, p in sorted(missing_first.items(), key=lambda kv: len(kv[1])):
    t = next(iter(m))
    print(f"    {name(t)} + {name(t)}  first reached by {', '.join(p)} ({len(p)} cards)")
wins_at = [p for k, p in path_to.items() if wins(seen[k])]
print(f"  shortest win from a blue token on Sleep: {', '.join(wins_at[0])}")
