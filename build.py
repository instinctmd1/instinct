#!/usr/bin/env python3
"""Compile content/*.json into data.js (the game's question bank) and check every file.

Run:  python3 build.py            (uses content/)
      python3 build.py tests/fixtures   (uses another folder)

content/meta.json  = which units count as "Current units" + when Schoology was last read
content/added.json = the date each prompt was first added (filled in automatically)
"""
import json, sys, pathlib, unicodedata, re, datetime

ORDER = ["bio", "econ", "gp", "eng", "math", "span", "tok"]
FLOOR = {"prompts": 5, "cards": 10, "quiz": 4}   # minimum per unit so every unit is covered
root = pathlib.Path(__file__).parent
src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else root / "content"
meta_f, added_f = src / "meta.json", src / "added.json"
meta = json.loads(meta_f.read_text()) if meta_f.exists() else {}
added = json.loads(added_f.read_text()) if added_f.exists() else {}
CURRENT = meta.get("current", {})
today = datetime.date.today().isoformat()

# privacy guard: the site is public. Generic patterns here; private names live outside the repo.
PRIVATE = [r"[\w.+-]+@[\w-]+\.[\w.]+", r"schoology\.com", r"\+?\d[\d -]{9,}\d"]
terms_f = root.parent / "instinct-sync" / "private-terms.txt"
if terms_f.exists():
    PRIVATE += [r"\b" + re.escape(t.strip()) + r"\b" for t in terms_f.read_text().splitlines()
                if t.strip() and not t.startswith("#")]
PRIVATE_RE = re.compile("|".join(PRIVATE), re.I)

def norm(s):
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9.\-+%/^ ]+", " ", s)
    s = re.sub(r"^(the|a|an|el|la|los|las|un|una) ", "", " ".join(s.split()))
    return s

def texts(x):
    if isinstance(x, dict): return [t for v in x.values() for t in texts(v)]
    if isinstance(x, list): return [t for v in x for t in texts(v)]
    return [x] if isinstance(x, str) else []

problems, gaps, subjects, topics = [], [], [], []
files = sorted([p for p in src.glob("*.json") if p.name not in ("meta.json", "added.json")],
               key=lambda p: ORDER.index(p.stem) if p.stem in ORDER else 99)
topic_files = sorted((src / "topics").glob("*.json")) if (src / "topics").is_dir() else []
for f in files + topic_files:
    is_topic = f in topic_files
    try:
        d = json.loads(f.read_text())
    except Exception as e:
        problems.append(f"{f.name}: invalid JSON ({e})"); continue
    for t in texts(d):
        m = PRIVATE_RE.search(t)
        if m: problems.append(f"{f.name}: private info '{m.group(0)}' in: {t[:60]}")
    unit_ids = {u["id"] for u in d.get("units", [])}
    seen_ids = set()
    for p in d.get("prompts", []):
        pid = p.get("id")
        if pid in seen_ids: problems.append(f"{f.name}: duplicate prompt id {pid}")
        seen_ids.add(pid)
        if pid not in added: added[pid] = today
        p["added"] = added[pid]
        if p.get("unit") not in unit_ids: problems.append(f"{f.name} {pid}: unknown unit {p.get('unit')}")
        ans = p.get("answers", [])
        if len(ans) < 5: problems.append(f"{f.name} {pid}: only {len(ans)} answers")
        keys = {}
        for i, a in enumerate(ans):
            if a.get("tier") not in (1, 2, 3, 4, 5): problems.append(f"{f.name} {pid}: bad tier on {a.get('text')}")
            if not a.get("why"): problems.append(f"{f.name} {pid}: no 'why' on {a.get('text')}")
            for t in [a.get("text", "")] + list(a.get("alias", [])):
                k = norm(t)
                if k in keys and keys[k] != i:
                    problems.append(f"{f.name} {pid}: '{t}' matches two answers")
                keys[k] = i
    for q in d.get("quiz", []):
        if not (isinstance(q.get("answer"), int) and 0 <= q["answer"] < len(q.get("choices", []))):
            problems.append(f"{f.name}: quiz answer out of range: {q.get('q','')[:50]}")
        if len(q.get("choices", [])) != 4: problems.append(f"{f.name}: quiz needs 4 choices: {q.get('q','')[:50]}")
        if q.get("unit") not in unit_ids: problems.append(f"{f.name}: quiz with unknown unit: {q.get('q','')[:40]}")
    for c in d.get("cards", []):
        if c.get("unit") not in unit_ids: problems.append(f"{f.name}: card with unknown unit: {c.get('front','')[:40]}")
    if is_topic:
        if not str(d.get("subject", "")).startswith("t-"): problems.append(f"topics/{f.name}: subject code must start with 't-'")
        if len(d.get("prompts", [])) < 8 or len(d.get("cards", [])) < 15 or len(d.get("quiz", [])) < 10:
            gaps.append(f"topics/{f.stem}: needs at least 8 prompts, 15 cards, 10 quiz questions")
        topics.append(d)
        print(f"topic {f.stem:20} prompts={len(d.get('prompts',[])):3} cards={len(d.get('cards',[])):3} quiz={len(d.get('quiz',[])):3}")
        continue
    for u in d.get("units", []):
        n = {k: sum(1 for x in d.get(k, []) if x.get("unit") == u["id"]) for k in FLOOR}
        short = [f"{k} {n[k]}/{FLOOR[k]}" for k in FLOOR if n[k] < FLOOR[k]]
        if short: gaps.append(f"{f.stem}/{u['id']} ({u['name']}): " + ", ".join(short))
    cur = [u for u in CURRENT.get(d.get("subject"), []) if u in unit_ids]
    if cur: d["current"] = cur
    subjects.append(d)
    print(f"{f.stem:5} prompts={len(d.get('prompts',[])):3} answers={sum(len(p['answers']) for p in d.get('prompts',[])):4} cards={len(d.get('cards',[])):3} quiz={len(d.get('quiz',[])):3}  units={[u['id'] for u in d.get('units',[])]}")

out = root / "data.js"
payload = {"subjects": subjects, "topics": topics, "synced": meta.get("synced"), "built": today}
out.write_text("window.INSTINCT_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n")
if src == root / "content":
    added_f.write_text(json.dumps(added, indent=0, sort_keys=True) + "\n")
print(f"\nwrote {out.name} ({out.stat().st_size/1024:.0f} KB)")
if gaps:
    print(f"\n{len(gaps)} unit(s) below the coverage floor (fill these next):"); [print(" -", g) for g in gaps]
if problems:
    print(f"\n{len(problems)} problem(s):"); [print(" -", p) for p in problems]
    sys.exit(1)
print("all checks passed")
