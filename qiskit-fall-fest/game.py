"""The card game's rules, transcribed literally, and Qiskit as the independent judge.

Sources: data/evidence/rules-colour-legend.png and rules-interference-table.png,
plus the rules text (token colours, H duplication, win condition).
The engine below never uses complex numbers: it moves coloured tokens exactly as
the cards say. Complex numbers appear only in `value()`, to compare with Qiskit.
"""
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
import numpy as np

SLEEP, AWAKE = "Sleep", "Awake"
B, R, G, Y = "blue", "red", "green", "gold"          # Y = gold (yellow on the sheet)
VALUE = {B: 1, R: -1, G: 1j, Y: -1j}                  # rules text: blue 1+0i ... gold 0-i

# Colour legend (image 1): LEGEND[path colour][token colour] -> new token colour
LEGEND = {
    B: {B: B, R: R, G: G, Y: Y},
    R: {B: R, R: B, G: Y, Y: G},
    G: {B: G, R: Y, G: R, Y: B},
    Y: {B: Y, R: G, G: B, Y: R},
}

def tok(*colours):                                    # a token: one colour, or two stacked
    return frozenset(colours)

EMPTY = None
# Interference table (image 2), unordered pairs. EMPTY = the crossed-out circle.
TABLE = {
    frozenset([tok(B)]): tok(B), frozenset([tok(B), tok(R)]): EMPTY,
    frozenset([tok(B), tok(G)]): tok(B, G), frozenset([tok(B), tok(Y)]): tok(B, Y),
    frozenset([tok(R)]): tok(R), frozenset([tok(R), tok(G)]): tok(R, G),
    frozenset([tok(R), tok(Y)]): tok(R, Y), frozenset([tok(G)]): tok(G),
    frozenset([tok(G), tok(Y)]): EMPTY, frozenset([tok(Y)]): tok(Y),
    # bottom panel: two-colour tokens
    frozenset([tok(B, G), tok(B, Y)]): tok(B), frozenset([tok(B, G), tok(R, G)]): tok(G),
    frozenset([tok(R, G), tok(B, Y)]): EMPTY, frozenset([tok(R, G), tok(R, Y)]): tok(R),
    frozenset([tok(R, Y), tok(B, Y)]): tok(Y), frozenset([tok(R, Y), tok(B, G)]): EMPTY,
}

# Gate cards: (from, to, path colour). X, Z, H are confirmed by the handout's worked
# examples (Z: Awake keeps its place on a red path; X: Awake -> Sleep on a blue path;
# H: four paths, red on Awake -> Awake). Y and S are the standard gates in the same
# notation (assumption, see the report's limits).
CARDS = {
    "X": [(SLEEP, AWAKE, B), (AWAKE, SLEEP, B)],
    "Y": [(SLEEP, AWAKE, G), (AWAKE, SLEEP, Y)],
    "Z": [(SLEEP, SLEEP, B), (AWAKE, AWAKE, R)],
    "S": [(SLEEP, SLEEP, B), (AWAKE, AWAKE, G)],
    "H": [(SLEEP, SLEEP, B), (SLEEP, AWAKE, B), (AWAKE, SLEEP, B), (AWAKE, AWAKE, R)],
}

class MissingRule(Exception):
    pass

def play(card, state, missing=None, used=None):
    """Move every token along the card's paths; resolve collisions with TABLE."""
    arrivals = {SLEEP: [], AWAKE: []}
    for src, dst, path in CARDS[card]:
        t = state.get(src)
        if t is not EMPTY:
            arrivals[dst].append(frozenset(LEGEND[path][c] for c in t))
    out = {}
    for pos, toks in arrivals.items():
        if not toks:
            out[pos] = EMPTY
        elif len(toks) == 1:
            out[pos] = toks[0]
        else:
            key = frozenset(toks)
            if used is not None:
                used.add(key)
            if key not in TABLE:
                if missing is None:
                    raise MissingRule(f"{name(toks[0])} + {name(toks[1])} is not in the table")
                missing.add(key)
                # natural extension: two identical tokens give one
                out[pos] = toks[0] if toks[0] == toks[1] else None
            else:
                out[pos] = TABLE[key]
    return out

def run(cards, state, **kw):
    for c in cards:
        state = play(c, state, **kw)
    return state

def name(t):
    return "-" if t is EMPTY else "+".join(sorted(t))

def show(state):
    return f"Sleep: {name(state[SLEEP])}, Awake: {name(state[AWAKE])}"

def value(state, awake_is_one=True):
    """Game state as a vector in Qiskit's order (index 0 = |0>)."""
    v = lambda t: 0 if t is EMPTY else sum(VALUE[c] for c in t)
    s, a = v(state[SLEEP]), v(state[AWAKE])
    return np.array([s, a] if awake_is_one else [a, s], dtype=complex)

def qiskit_state(cards, start_vec):
    qc = QuantumCircuit(1)
    for c in cards:
        getattr(qc, c.lower())(0)
    return Statevector(start_vec).evolve(qc).data

def same_up_to_positive_scale(game_vec, q_vec, tol=1e-9):
    k = np.vdot(game_vec, q_vec) / np.vdot(game_vec, game_vec)   # least-squares scale
    return abs(k.imag) < tol and k.real > tol and np.allclose(k * game_vec, q_vec, atol=tol)

def wins(state):
    return state[SLEEP] is EMPTY and state[AWAKE] == tok(B)
