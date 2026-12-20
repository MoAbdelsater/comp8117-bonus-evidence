# Build-time record: the lines the "Why" answers were scored against

The website repository (moabdelsater.com) is private. These are the lines of its
build-time record that the DevFest report uses, copied verbatim on December 20, 2026.
Line numbers are those of the files on that date. The live site, which judged the
"See" answers, is public: https://moabdelsater.com/

## src/components/Signature/timing.ts

Lines 4 to 8 (file header):

```
// The pens in signature-data.ts are timed for a reference pen speed, and
// `speed` multiplies that timing: 1 is the reference, 0.5 is twice as fast.
// At speed 1, writing the letters takes about 3.5 s for "Mo Abdelsater" and
// 2.5 s for "Abdelsater". The crossbars (the A's, then the t's) come after,
// in real seconds that `speed` doesn't change.
```

Hero and navbar timing:

```
/**
 * Hero: writes "Mo Abdelsater" once on load. About 2.1 s from load to the
 * last crossbar (it was about 3.4 s at speed 0.7, delay 0.4, pause 0.25).
 */
export const HERO_SIGNATURE: SignatureTiming = {
  delay: 0.25,
  speed: 0.42,
  crossbarPause: 0.12,
  crossbarDuration: 0.07,
};

/**
 * Navbar: writes "Abdelsater" back in when the name expands (scrolling back to
 * the top). The delay lets the name start opening first (Navbar.css widens it
 * after 0.25 s). About 2.1 s in total.
 */
export const NAVBAR_SIGNATURE: SignatureTiming = {
  delay: 0.3,
  speed: 0.45,
  crossbarPause: 0.25,
  crossbarDuration: 0.07,
};
```

Used for: B1 (Why: "A stroke speed variable", scored partly: the timing is a delay
plus a speed multiplier on per-stroke timings, see the report, Section 4.3).

## src/components/Signature/Signature.css

Lines 6 to 42:

```
/* Brush strokes in the mask. pathLength=1 makes the dash pattern "the whole
   stroke, then a gap longer than it": offset 1 is undrawn, 0 is fully drawn. */
.signature-pens path {
  fill: none;
  stroke: #fff;
  stroke-linecap: round;
  stroke-linejoin: round;
  stroke-dasharray: 1 2;
  stroke-dashoffset: 0;
}

/* Signs itself once. Each stroke stays hidden until its turn, so the round
   pen tip doesn't show early. */
.signature--write .signature-pens path {
  stroke-dashoffset: 1;
  visibility: hidden;
  animation: signature-write var(--t) linear var(--d) forwards;
}

@keyframes signature-write {
  from {
    stroke-dashoffset: 1;
    visibility: visible;
  }
  to {
    stroke-dashoffset: 0;
    visibility: visible;
  }
}

@media (prefers-reduced-motion: reduce) {
  .signature--write .signature-pens path {
    animation: none;
    stroke-dashoffset: 0;
    visibility: visible;
  }
}
```

Used for: C1 (Why: "To calibrate the path size/distance", match), C2 (Why: "Increase
the gaps", match), B2 (hero part), and the two safeguards tested in Section 4.4
(the gap "longer than it", and `visibility: hidden` "so the round pen tip doesn't
show early").

## src/components/Navbar/Navbar.css

Lines 105 to 113:

```
@media (prefers-reduced-motion: reduce) {
  .wm-tail,
  .wm-dot,
  .wm-tail .signature-pens path,
  .logo-wordmark.scrolled .wm-tail,
  .logo-wordmark.scrolled .wm-tail .signature-pens path {
    transition: none;
  }
}
```

Used for: B2 (navbar part; Why: "The code respects the OS setting", match).

## local/decisions/0015-wordmark-font-pacifico.md

Section "Signature animation (2026-11-22)", lines 28 to 30:

```
letter (loops, pen lifts, the t crossed last). The hero signs "Mo Abdelsater"
on load (about 3 s); the navbar writes "Abdelsater" back in when it expands
on scrolling up (about 1.3 s). Reduced-motion users get the finished name.
```

Section "Custom capital A (2026-11-24)", lines 63 to 66 (a person's name removed):

```
- **Timing:** one file, `src/components/Signature/timing.ts`, with separate
  values for the hero and the navbar. The hero is about 40% faster than before
  (about 2.1 s instead of 3.4 s; [...]); the
  navbar keeps its speed (about 2.1 s, slightly longer than before because of
```

The first section was not corrected after the update: the record gives two timings
for each animation (report, Section 5.1, and Appendix C, item 3).

## local/signature/README.md

Lines 3 to 7:

```
Generate `src/components/Signature/signature-data.ts`: "Mo Abdelsater" in
Pacifico as SVG outlines, plus brush strokes that follow a pen path through
each letter. The site's `Signature` component reveals the letters stroke by
stroke (hero on load; navbar when "Abdelsater" expands). Built 2026-11-22;
decision 0015.
```
