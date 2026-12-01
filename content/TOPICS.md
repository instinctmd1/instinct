# "Any topic" packs — how to make one

Any topic (school or not: "Math: modelling", "Formula 1", "World War 2", "Photosynthesis") can become its own game.
Packs live in `content/topics/<slug>.json` and show up on the home page under **Any topic**, in the lobby's subject
list, and in Flashcards, Quiz and the Answer bank. They are separate from the 7 IB subjects.

## Where requests come from
- Medhansh asks in a Claude chat ("make an Instinct game on X"), or
- the **Request** box on the site, which opens a GitHub issue titled `Topic: <text>` on instinctmd1/instinct.
  The scheduled refresh builds these. Only build issues opened by **instinctmd1** (anyone can open an issue on a
  public repo); close the issue with a comment when the pack is live.

## File shape
Exactly the shape in `SCHEMA.md` (units, prompts, cards, quiz), with these differences:
- `"subject": "t-<slug>"` (slug = lowercase words joined by hyphens, e.g. `t-math-modelling`), `"topic": true`,
  `"name"`: short display name ≤ 24 chars (e.g. "Math: modelling"), `"request"`: the original request text.
- Prompt ids `t-<slug>-01`, `t-<slug>-02`, …
- 2–5 units that split the topic sensibly.
- At least **12 prompts** (6–16 answers each, honest tiers 1–5, aliases, `why` ≤ 150 chars), **25 cards**, **15 quiz**
  questions. Build checks fail below 8 / 15 / 10.
- If the topic belongs to one of his IB subjects, match the IB syllabus and his class's level (see the subject's
  JSON for style). Otherwise aim at a curious 16-year-old: correct, specific, fun deep cuts at tiers 4–5.
- Same privacy rules: nothing personal, the site is public.

## Steps
1. Write `content/topics/<slug>.json`.
2. `python3 build.py` → must end "all checks passed".
3. Commit `content data.js` and push (the person asked for it to go live). Live in ~1 minute at
   https://instinctmd1.github.io/instinct/
