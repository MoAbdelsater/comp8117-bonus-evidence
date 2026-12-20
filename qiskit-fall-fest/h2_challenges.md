# H2 challenges (seed 1114)

Goal for each: a sequence of the allowed cards (any length, each card can be used any number of times) that ends with a single blue token on Awake and nothing on Sleep.
Allowed: the two rules sheets (colour legend, interference table) and the card list below. Not allowed: notes, a simulator, the answer key.

Cards (from -> to, path colour):

- X: Sleep -> Awake (blue); Awake -> Sleep (blue)
- Y: Sleep -> Awake (green); Awake -> Sleep (gold)
- Z: Sleep -> Sleep (blue); Awake -> Awake (red)
- S: Sleep -> Sleep (blue); Awake -> Awake (green)
- H: Sleep -> Sleep (blue); Sleep -> Awake (blue); Awake -> Sleep (blue); Awake -> Awake (red)

Write the start and end time, then for each challenge your sequence and the final state you traced.

Start time:
End time:

## Challenge 1

- Start: Sleep: red, Awake: green
- Allowed cards: Y, S, H
- My sequence: S, H, Y, S
- Final state I traced: Sleep: empty, Awake: single blue token
  (S: Sleep red, Awake red | H: Sleep red+red merge = red, Awake red+blue cancel
  | Y: red moves to Awake as gold | S: gold becomes blue)

## Challenge 2

- Start: Sleep: blue, Awake: gold
- Allowed cards: Y, S, H
- My sequence: S, S, S, H
- Final state I traced: Sleep: empty, Awake: single blue token
  (S x3: Awake gold -> blue -> green -> red | H: Sleep blue+red cancel,
  Awake blue+blue merge = blue)

## Challenge 3

- Start: Sleep: gold, Awake: gold
- Allowed cards: S, H
- My sequence: S, S, H, S
- Final state I traced: Sleep: empty, Awake: single blue token
  (S, S: Awake gold -> blue -> green | H: Sleep gold+green cancel,
  Awake gold+gold merge = gold | S: gold becomes blue)

## Challenge 4

- Start: Sleep: gold, Awake: red
- Allowed cards: S, H
- My sequence: S, S, S, H, S
- Final state I traced: Sleep: empty, Awake: single blue token
  (S x3: Awake red -> gold -> blue -> green | H: Sleep gold+green cancel,
  Awake gold+gold merge = gold | S: gold becomes blue)

## Challenge 5

- Start: Sleep: green, Awake: blue
- Allowed cards: S, H
- My sequence: H, S, S, H, S, H
- Final state I traced: Sleep: empty, Awake: single blue token
  (H: Sleep {blue, green}, Awake {red, green} | S, S: Awake {blue, gold}
  | H: Sleep blue, Awake green | S: Awake red | H: Sleep blue+red cancel,
  Awake blue+blue merge = blue)
