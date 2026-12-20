"""H2: generate 5 random challenges of the event's form (fixed seed), with a hidden answer key."""
import itertools, random
from collections import deque
from game import *

SEED, N, MIN_LEN, MAX_LEN = 1114, 5, 4, 8          # seed = the event date, Nov 14

def shortest_win(start, allowed):
    key = lambda s: (s[SLEEP], s[AWAKE])
    seen, queue = {key(start)}, deque([(start, [])])
    while queue:
        s, p = queue.popleft()
        if wins(s):
            return p
        if len(p) == MAX_LEN:
            continue
        for c in allowed:
            t = play(c, s, missing=set())
            if key(t) not in seen:
                seen.add(key(t)); queue.append((t, p + [c]))
    return None

colours = [B, R, G, Y]
starts = ([{SLEEP: tok(c), AWAKE: EMPTY} for c in colours] +
          [{SLEEP: EMPTY, AWAKE: tok(c)} for c in colours] +
          [{SLEEP: tok(a), AWAKE: tok(b)} for a in colours for b in colours])
starts = [s for s in starts if not wins(s)]
card_sets = [list(c) for k in (2, 3) for c in itertools.combinations("XYZSH", k)]

rng, chosen = random.Random(SEED), []
while len(chosen) < N:
    s, cards = rng.choice(starts), rng.choice(card_sets)
    p = shortest_win(s, cards)
    if p and MIN_LEN <= len(p) <= MAX_LEN and all(show(s) != show(c[0]) for c in chosen):
        chosen.append((s, cards, p))

with open("h2_challenges.md", "w", encoding="utf-8") as f:
    f.write("# H2 challenges (seed %d)\n\n" % SEED)
    f.write("Goal for each: a sequence of the allowed cards (any length, each card can be used "
            "any number of times) that ends with a single blue token on Awake and nothing on Sleep.\n"
            "Allowed: the two rules sheets (colour legend, interference table) and the card list below. "
            "Not allowed: notes, a simulator, the answer key.\n\n"
            "Cards (from -> to, path colour):\n")
    for c, paths in CARDS.items():
        f.write(f"- {c}: " + "; ".join(f"{a} -> {b} ({col})" for a, b, col in paths) + "\n")
    f.write("\nWrite the start and end time, then for each challenge your sequence and the final state you traced.\n\n")
    for i, (s, cards, p) in enumerate(chosen, 1):
        f.write(f"## Challenge {i}\n- Start: {show(s)}\n- Allowed cards: {', '.join(cards)}\n"
                f"- My sequence:\n- Final state I traced:\n\n")
with open("results/h2_key.txt", "w", encoding="utf-8") as f:
    for i, (s, cards, p) in enumerate(chosen, 1):
        f.write(f"Challenge {i}: shortest answer {', '.join(p)} ({len(p)} cards)\n")
print("wrote h2_challenges.md and results/h2_key.txt")
