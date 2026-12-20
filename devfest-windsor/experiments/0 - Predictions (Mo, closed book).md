# Whiteboard defense of the signature animation: predictions (closed book)

Write this file yourself, before any variant is run. Claude has not run any of the
changes below and will not show you results until this file is saved and frozen.
After you save it, do not edit it again: corrections go in a new file.

## Rules

1. Closed book. Do not open the code (src/components/Signature, Navbar, Hero), the
   README in local/signature, decision 0015, the site in a browser, or ask an AI.
   Answer from what you remember of the system you shipped.
2. Short answers are fine. "I don't know" is a valid answer and is scored as failed.
3. For each item write:
    - **See:** what a visitor sees, and when or where (hero or navbar, during the
      writing or in the finished name).
    - **Why:** one line, why the code is the way it is today (the decision behind it).
    - **Confidence:** sure / likely / guess.
4. Scoring (fixed now, applied after the runs, judged by the running site):
    - held: the visible effect is right, and so is when or where it shows;
    - partly: the effect is right, the timing or place is wrong (or the reverse);
    - failed: wrong effect, or "I don't know".
      "Why" is scored separately, against the code comments, the README and decision
      0015 (the record written when the system was built): matches / partly / no.

## Before you start

- Start time (clock): 3:27 pm
- How many of the 12 "See" predictions do you expect to score held?
- How many of the 12 "Why" answers do you expect to match?

## Background (true facts you may use)

The hero writes "Mo Abdelsater" once on load. The navbar collapses to "Mo." on
scroll down and writes "Abdelsater" back in on scroll up. Both use the Signature
component: Pacifico letter outlines drawn through an SVG mask, revealed by brush
strokes (SVG paths) animated with stroke-dasharray and stroke-dashoffset.

## Baseline questions (no change)

B1. How many seconds from page load until the hero's last stroke is drawn?

- See: 2 seconds
- Why (where does that number come from): A stroke speed variable
- Confidence: likely

B2. With the OS setting "reduce motion" on: what does the hero show on load, and
what does the navbar do when you scroll back up?

- See: Final view, without a write signature
- Why: The code respects the OS setting
- Confidence: likely

## Changes (one at a time, everything else as shipped)

C1. Remove `pathLength={1}` from each brush stroke path (Signature.tsx).

- See: The timing would break, it wouldn't be calibrated to our length. It might also break as in, it would only animate one pixel at the start of the animation.
- Why is it there: To calibrate the path size/distance.
- Confidence: likely

C2. Change `stroke-dasharray: 1 2` to `stroke-dasharray: 1 1` (Signature.css).

- See: Humanlike signature with waiting time/gaps
- Why is it 1 2: Increase the gaps
- Confidence: Guess

C3. Remove `visibility: hidden` from the writing rule (`.signature--write .signature-pens path`), and from the keyframes.

- See: Fixed solid signature with no animation
- Why is it there: The text is hidden until it's written by the pen
- Confidence: Likely

C4. Change the mask's paint order: draw the crossbar covers after the crossbar
pens instead of before them (today: word pens, then covers, then crossbar pens).

- See:
- Why is the order what it is:
- Confidence:

C5. Remove the crossbar covers from the mask entirely.

- See:
- Why do they exist:
- Confidence:

C6. Give the navbar signature the same mask id as the hero (`id="sig-hero"` in
Navbar.tsx; both render on the home page).

- See (hero and navbar):
- Why does each one get its own id:
- Confidence:

C7. In the hero, use the regular cover instead of the bold cover (ignore the `bold`
flag when choosing the cover).

- See:
- Why are there two covers:
- Confidence:

C8. In the hero timing, double `speed` (0.42 to 0.84) and change nothing else.

- See (new answer to B1, in seconds):
- Why does that number change the way it does:
- Confidence:

C9. Remove the `verticalAlign` line from the SVG's style (Signature.tsx).

- See:
- Why is it there:
- Confidence:

C10. In Navbar.css, change the collapse rule's pen-lift delay from 0.95 s to 0 s
(`.logo-wordmark.scrolled .wm-tail .signature-pens path`).

- See (on scroll down, and on the next scroll up):
- Why is it 0.95 s:
- Confidence:

## After you finish

- End time (clock):
- Anything you wanted to look up while answering (list it; this is data):
