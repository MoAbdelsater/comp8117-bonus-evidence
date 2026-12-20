"""H2: check the hand answers written into h2_challenges.md. Qiskit is the judge; the engine only names the end state."""
import re
from game import *

text = open("h2_challenges.md", encoding="utf-8").read()
key = [int(n) for n in re.findall(r"\((\d+) cards\)", open("results/h2_key.txt", encoding="utf-8").read())]
blocks = re.findall(r"## Challenge (\d+)\n+- Start: Sleep: (\S+), Awake: (\S+)\n- Allowed cards: (.+)\n"
                    r"- My sequence:(.*)\n- Final state I traced:(.*)\n", text)
parse_tok = lambda s: EMPTY if s == "-" else tok(*s.split("+"))
correct = 0
for (i, sl, aw, allowed, seq, traced), shortest in zip(blocks, key):
    start = {SLEEP: parse_tok(sl), AWAKE: parse_tok(aw)}
    cards = re.findall(r"[XYZSH]", seq.upper())
    illegal = sorted(set(cards) - set(re.findall(r"[XYZSH]", allowed)))
    q = qiskit_state(cards, value(start))
    win = abs(q[0]) < 1e-9 and abs(q[1].imag) < 1e-9 and q[1].real > 1e-9
    end = run(cards, start, missing=set())
    if win and not illegal:
        verdict = "correct" + (" (fewest cards)" if len(cards) == shortest else f" ({len(cards)} cards, fewest {shortest})")
        correct += 1
    elif illegal:
        verdict = f"uses cards not allowed: {illegal}"
    elif abs(q[0]) < 1e-9:
        verdict = "PHASE error: right state, wrong colour"
    else:
        verdict = "WRONG-STATE error: a token is on Sleep"
    print(f"Challenge {i}: {', '.join(cards) or '(none)'} -> {show(end)} | traced:{traced.strip() or ' (blank)'} | {verdict}")
print(f"{correct} of {len(blocks)} correct")
