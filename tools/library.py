#!/usr/bin/env python3
"""The steal library: real work, with pictures, and what to take from each piece.

    ddr library kinds                                     # the audiences and kinds
    ddr library deal --kind table --for operator [--seed 7]    # a hand to steal from: dealt, not ranked, with an outsider
    ddr library open                                          # for you: every picture, with love, like, not for us
    ddr library find --kind table --for operator [--gives interaction] [--q words] [-n 8] [--json]
    ddr library sheet --kind table --for operator [-n 6] [--out sheet.jpg]   # one image to LOOK at
    ddr library show <id>                                 # every move, its values and its pictures
    ddr library add <entry.json> | add -                  # refuses an entry with no picture or no values
    ddr library pictures --for operator --kind table -n 8  # photograph the best ones this machine has no picture of
    ddr library check | stats

Entries ship in library/steal/refs/. Your votes, your own entries and every picture live in ~/.design-director/steal, on top.
No picture of anybody's work is in the repo: `pictures` takes them on your machine, from the entry's url. An entry nobody has looked at is not a reference.
"""
from __future__ import annotations

import argparse
import difflib
import collections
import contextlib
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "skills" / "design-director"
LIB = Path(os.environ.get("DD_LIBRARY") or Path(os.environ.get("DDR_HOME") or Path.home() / ".design-director") / "steal")
HOME_SHOTS = LIB / "shots"
PARTS = SKILL / "kit" / "parts"
BASE = HERE.parent / "library" / "steal"            # ships with the repo and is read, never written: your own layer sits on top, entry by entry
GRADES = ("S", "A", "B")
VERDICTS = ("loved", "liked", "rejected")
LAZY = re.compile(r"\b(clean|modern|sleek|beautiful|stunning|intuitive|nice|polished|premium feel|user-friendly|minimalist)\b", re.I)


def roots() -> list:
    return [LIB, *([BASE] if BASE else [])]


def tax() -> dict:
    return json.loads(next(f for r in roots() if (f := r / "taxonomy.json").is_file()).read_text(encoding="utf-8"))


def kinds(t: dict) -> dict:
    return {k: fam for fam, ks in t["kinds"].items() for k in ks}


KIND_WORDS = {
    "landing": "website site homepage home-page landing-page hero web page", "product-page": "feature feature-page", "docs-site": "docs documentation", "article": "blog post essay",
    "shop": "store ecommerce pdp product-detail cart basket checkout", "launch": "event announcement", "onboarding": "signup sign-up welcome", "application": "form long-form intake wizard",
    "sign-in": "login log-in auth password", "money": "payment payments billing invoice-list draw", "assistant": "chat chatbot ai agent copilot", "mobile": "phone ios android mobile-app",
    "empty-error": "empty error 404 loading-page", "ops-home": "admin internal-tool internal tool console control-room", "table": "list index", "record": "detail detail-page profile case account",
    "queue": "inbox review triage", "pipeline": "kanban board crm", "analytics": "charts metrics report-page stats", "explorer": "graph map lineage network", "command": "search command-palette",
    "timeline": "activity log audit-log history feed", "rules": "workflow workflows config permissions", "explainer": "html-explainer walkthrough", "system-map": "diagram architecture flow flowchart",
    "one-pager": "onepager one-page", "partner-brief": "brief", "comparison": "compare versus", "proposal": "scope", "guide": "how-to tutorial runbook", "statement": "invoice contract agreement",
    "pitch": "pitch-deck investor-deck", "deck": "slides slide presentation talk keynote", "identity": "brand branding", "logo": "wordmark icon mark", "mascot": "character", "type": "font typeface",
    "field": "input text-field textarea", "select": "dropdown combobox picker", "data-table": "grid datagrid", "dialog": "modal popup sheet drawer", "nav": "navigation sidebar header menu-bar",
    "stat": "kpi metric tile", "status": "badge pill chip tag", "list-row": "row", "micro": "animation microinteraction hover", "transition": "page-transition", "email": "newsletter mail", "social": "og-image share-image ad",
}
READER_WORDS = {
    "operator": "staff admin internal analyst underwriter ops agent employee support", "brand-founder": "founder merchant borrower seller small-business smb owner", "consumer": "customer user users shopper visitor buyer-online",
    "business-buyer": "buyer cfo b2b enterprise procurement", "investor": "investors vc fund angel", "partner": "provider vendor lender funder lawyer supplier", "team": "cofounder colleagues company",
    "yours": "me self myself", "learner": "me self myself student", "developer": "dev engineer developers", "public": "press candidate everyone anyone", "player": "gamer players",
}


VAGUE = {"page", "web", "site", "screen", "view", "tool", "hero", "icon", "mark", "row", "form"}       # says nothing beside a better word


def meant(word: str, known, words: dict) -> str | None:
    """The word we use for what was asked: ours, one that means it, the part of it we know, or a near spelling."""
    w = re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-")
    alias = {x: k for k, v in words.items() for x in v.split() if k in known}
    ours = lambda x: x if x in known else alias.get(x)                                                             # noqa: E731
    short = re.sub(r"-(?:page|screen|view)s?$", "", w)
    bits = [b for b in reversed(short.split("-")) if len(b) > 2]
    for x in (w, short, w.rstrip("s"), *(b for b in bits if b in known), *(b for b in bits if b not in VAGUE), *bits):
        if ours(x):
            return ours(x)
    near = difflib.get_close_matches(w, [*known, *alias], 1, .78)
    return ours(near[0]) if near else None


def kind_meant(word: str, who: str | None, t: dict) -> str | None:
    w = re.sub(r"[^a-z0-9]+", "-", word.lower()).strip("-")
    if w not in kinds(t) and not any(w in v.split() for v in KIND_WORDS.values()) and re.search(r"dashboard|overview|home-?screen|product-?ui|^app$|-app$", w):      # one word, two different things
        return "home" if who in ("brand-founder", "consumer", "business-buyer", "public") else "ops-home"
    return meant(word, kinds(t), KIND_WORDS)


def shot(rid: str, name: str) -> Path | None:
    """A picture by name, from this checkout or from the main one (pictures are not in git)."""
    for root in (LIB / "shots", HOME_SHOTS):
        p = root / rid / name
        if p.is_file():
            return p
    return None


def picture(e: dict) -> Path | None:
    """Its cover, or the first screen when that is all this machine took."""
    return shot(e["id"], e.get("cover") or "desktop.jpg") or shot(e["id"], "desktop.jpg")


def measured(rid: str) -> Path | None:
    return next((f for r in roots() if (f := r / "anatomy" / f"{rid}.json").is_file()), None)


def ref(rid: str) -> Path | None:
    """Where an entry is read from: ours first, then the shipped one."""
    return next((f for r in roots() if (f := r / "refs" / f"{rid}.json").is_file()), None) if re.fullmatch(r"[a-z0-9][a-z0-9-]*", rid or "") else None


@contextlib.contextmanager
def alone(folder: Path):
    """One writer at a time in this folder."""
    try:
        import fcntl
    except ImportError:                    # Windows: saved whole all the same, without the queue
        fcntl = None
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / ".lock", "w") as lock:
        if fcntl:
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


@contextlib.contextmanager
def editing(rid: str):
    """An entry, to change and have saved whole: two votes at once used to lose one or leave half a file."""
    (LIB / "refs").mkdir(parents=True, exist_ok=True)
    with alone(LIB):
        was = ref(rid)
        e = json.loads(was.read_text(encoding="utf-8")) if was else {}
        yield e
        new = LIB / "refs" / f".{rid}.new"
        new.write_text(json.dumps(e, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(new, LIB / "refs" / f"{rid}.json")


def load() -> list:
    out = []
    files = {f.name: f for r in reversed(roots()) for f in (r / "refs").glob("[!.]*.json")}
    for f in (files[n] for n in sorted(files)):
        try:
            out.append(json.loads(f.read_text(encoding="utf-8")))
        except ValueError as e:
            print(f"unreadable: {f.name}: {e}", file=sys.stderr)
    return out


def score(e: dict) -> int:
    """How much this should shape the next job, 0 to 100. Your own verdict moves it: you outrank the curators."""
    n = (e.get("place") or {}).get("score", {"S": 88, "A": 68, "B": 45}.get(e.get("grade"), 40))
    v = (e.get("yours") or {}).get("verdict")
    return max(n, 78) if v == "loved" else max(n, 60) if v == "liked" else min(n, 20) if v == "rejected" else n


def fit(e: dict, who: str | None) -> int:
    """0 to 5: how well this suits that reader."""
    if not who:
        return 3
    placed = {f["who"]: f["fit"] for f in (e.get("place") or {}).get("for", [])}
    return placed.get(who, 3 if not placed and who in e["audiences"] else 0)


def best(entries: list, who: str | None, kind: str | None = None) -> list:
    """The library in order, for one reader and one kind of work if you name them."""
    fam = kinds(tax())
    got = [e for e in entries if (e.get("yours") or {}).get("verdict") != "rejected" and fit(e, who)
           and (not kind or kind in e["kinds"] or any(fam[k] == kind for k in e["kinds"]))]
    return sorted(got, key=lambda e: (-(score(e) - 9 * (5 - fit(e, who)) * bool(who)), e["id"]))


def place_problems(p: dict, t: dict) -> list:
    bad = []
    if not isinstance(p.get("score"), int) or not 0 <= p["score"] <= 100:
        bad.append("score is a whole number, 0 to 100")
    rows = p.get("for") or []
    if not rows or any(f.get("who") not in t["audiences"] or f.get("fit") not in (1, 2, 3, 4, 5) or not f.get("because") for f in rows):
        bad.append("for needs a reader from the taxonomy, a fit of 1 to 5 and why, best first")
    bad += [f"{k} is empty" for k in ("score_why", "use_when", "not_for") if not str(p.get(k) or "").strip()]
    if any(not r.get("asset") or not r.get("how") for r in p.get("recreate") or []):
        bad.append("recreate: name the asset and how")
    if any(not r.get("made_with") or not r.get("effort") for r in p.get("recreate") or []):
        bad.append("recreate: say what it is made_with and the effort")
    return bad


def problems(e: dict, t: dict, pictures: bool = True) -> list:
    bad, ks = [], kinds(t)
    for k in ("id", "name", "url", "why", "better", "basis"):
        if not str(e.get(k) or "").strip():
            bad.append(f"{k} is empty")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,70}", str(e.get("id", ""))):
        bad.append("id must be a-z, 0-9 and hyphens")
    for key, allowed in (("kinds", ks), ("audiences", t["audiences"]), ("gives", t["gives"])):
        v = e.get(key) or []
        if not v:
            bad.append(f"{key} is empty")
        bad += [f"{key}: '{x}' is not in the taxonomy" for x in v if x not in allowed]
    if e.get("grade") not in GRADES:
        bad.append("grade is S, A or B")
    if e.get("yours") and e["yours"].get("verdict") not in VERDICTS:
        bad.append("yours.verdict is loved, liked or rejected, and only from the person's own words or votes")
    steal = e.get("steal") or []
    if len(steal) < 2 and not (e.get("yours") or {}).get("verdict") == "rejected":
        bad.append("steal needs at least two moves")
    for i, m in enumerate(steal):
        if not m.get("move") or not m.get("how"):
            bad.append(f"steal[{i}] needs move (what it does for the person) and how (the values that make it)")
        elif not re.search(r"\d|#[0-9a-f]{3}", m["how"], re.I):
            bad.append(f"steal[{i}].how has no value in it: a size, a colour, a time, a count")
        if pictures and m.get("shot") and not shot(e["id"], m["shot"]):
            bad.append(f"steal[{i}].shot: no picture {m['shot']}")
    if e.get("place"):
        bad += ["place: " + x for x in place_problems(e["place"], t)]
    if len(LAZY.findall(str(e.get("why", "")))) > 1:
        bad.append("why leans on adjectives; say what the person sees and what it does to them")
    if pictures and not (e.get("cover") and shot(e["id"], e["cover"])):
        bad.append("cover must name a picture that exists: capture it first")
    return bad


FONTS = ("/System/Library/Fonts/Supplemental/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")


def montage(rows: list, out: Path) -> bool:
    """Labelled pictures on one sheet, big enough to judge. Without ImageMagick it says no, and the caller names the pictures."""
    if not shutil.which("magick"):
        return False
    cols = 1 if len(rows) == 1 else 2 if len(rows) <= 4 else 3
    cmd = ["magick", "montage", "-pointsize", "20"]
    font = next((f for f in FONTS if Path(f).exists()), None)
    if font:
        cmd += ["-font", font]
    w = 1800 // cols
    for label, p in rows:                                      # shrunk first, so a row is as tall as its pictures and no taller
        cmd += ["(", "-label", label if font else "", str(p), "-resize", f"{w}x1000>", ")"]
    try:
        subprocess.run([*cmd, "-tile", f"{cols}x", "-geometry", "+10+10", "-background", "white", "-quality", "84", str(out)], check=True)
    except subprocess.CalledProcessError:                      # an ImageMagick with no fonts of its own
        return False
    return True


def cmd_add(a) -> int:
    raw = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8")
    data, t, code = json.loads(raw), tax(), 0
    for e in data if isinstance(data, list) else [data]:
        bad = problems(e, t)
        if bad:
            print(f"refused {e.get('id')}: " + "; ".join(bad))
            code = 1
            continue
        with editing(e["id"]) as saved:
            old = dict(saved)
            keep = ("yours", "history", "added", "place") if old else ()          # a verdict and the placing outlive a recapture: a file may be older than they are
            saved.clear()
            saved.update({k: v for k, v in e.items() if k not in keep or k == "place" and k not in old} | {k: old[k] for k in keep if k in old})
            saved.setdefault("added", dt.date.today().isoformat())
        print(f"{'updated' if old else 'added'} {e['id']}")
    return code


def rank(entries: list, a) -> list:
    t, words = tax(), [w for w in re.findall(r"[a-z0-9]+", (a.q or "").lower()) if len(w) > 2]
    fam = kinds(t)
    out = []
    for e in entries:
        v = (e.get("yours") or {}).get("verdict")
        if v == "rejected" and not a.rejected:
            continue
        if a.rejected and v != "rejected":
            continue
        s = score(e) / 33 + {"loved": 4, "liked": 2}.get(v, 0)
        if a.kind:
            if a.kind in e["kinds"]:
                s += 6
            elif a.kind in t["kinds"] and any(fam[k] == a.kind for k in e["kinds"]):
                s += 5
            elif not a.near or fam.get(a.kind) not in {fam[k] for k in e["kinds"]}:
                continue
        if a.audience:
            if fit(e, a.audience):
                s += .6 * fit(e, a.audience)
            elif not a.near:
                s -= 2
        if a.gives:
            if a.gives not in e["gives"]:
                continue
            s += 1
        if words:
            blob = json.dumps(e, ensure_ascii=False).lower()
            hit = sum(w in blob for w in words)
            if not hit:
                continue
            s += 2 * hit
        out.append((s, e["id"], e))
    out.sort(key=lambda x: (-x[0], x[1]))
    return [e for _, _, e in out[: a.n]]


def used(n: int = 24) -> list:
    """The donors of the last few jobs, newest last: held back from the next deal so our pages don't converge."""
    try:
        return [json.loads(x)["id"] for x in (LIB / "used.jsonl").read_text(encoding="utf-8").splitlines()][-n:]
    except (OSError, ValueError):
        return []


def note_used(ids: list, kind: str) -> None:
    LIB.mkdir(parents=True, exist_ok=True)
    with open(LIB / "used.jsonl", "a") as fh:
        for i in ids:
            fh.write(json.dumps({"id": i, "kind": kind, "date": dt.date.today().isoformat()}) + "\n")


def deal(entries: list, kind: str, audience: str | None, n: int, seed: int) -> list:
    """Three quarters from this kind of work, the rest outsiders. Ranking gave every table the same donor (2026-12-23);
    a model asked to be different isn't, and code that chooses for it is."""
    rnd, t, held = random.Random(seed), tax(), set(used())
    fam = kinds(t)
    good = [e for e in entries if (e.get("yours") or {}).get("verdict") != "rejected"]

    def weight(e):
        w = (score(e) / 60) ** 3 * {"loved": 1.5, "liked": 1.2}.get((e.get("yours") or {}).get("verdict"), 1)
        return w * fit(e, audience) / 3 * (.15 if e["id"] in held else 1) * (1 if picture(e) else .05)      # nobody can steal from what they can't see

    def draw(pool, k, got):
        pool = [e for e in pool if e not in got]
        suits = [e for e in pool if fit(e, audience) >= 3]             # a quarter of some hands was for somebody else, and 35 of 48 dealt went unused (2026-12-23)
        pool = suits if len(suits) >= k else sorted(pool, key=lambda e: -fit(e, audience))[:max(k * 3, 6)]
        while pool and k > 0:
            e = rnd.choices(pool, [weight(x) + 1e-6 for x in pool])[0]
            pool.remove(e)
            if e.get("made_by") and sum(x.get("made_by") == e["made_by"] for x in got) >= 2:
                continue
            got.append(e)
            k -= 1
        return k

    got: list = []
    exact = [e for e in good if kind in e["kinds"]]
    near = [e for e in good if e not in exact and any(fam[k] == fam.get(kind, kind) for k in e["kinds"])]
    inside = max(1, round(n * .75))
    few = min(inside, max(2, (sum(fit(e, audience) >= 3 for e in exact) + 1) // 2))      # half a thin shelf at most, or every hand is the same hand
    draw(near, inside - few + draw(exact, few, got), got)
    draw(exact, inside - len(got), got)
    away = [e for e in good if e not in exact and e not in near]
    draw(away, n - len(got), got)
    draw(near, n - len(got), got)
    draw(exact, n - len(got), got)
    return got


def cmd_deal(a) -> int:
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10_000)
    got = deal(load(), a.kind, a.audience, a.n, seed)
    print(f"dealt with seed {seed}")
    return show_list(got)


def cmd_find(a) -> int:
    got = rank(load(), a)
    if a.json:
        print(json.dumps(got, indent=1, ensure_ascii=False))
        return 0
    return show_list(got)


def placed(e: dict) -> None:
    p = e.get("place")
    if not p:
        return
    print("    for: " + "; ".join(f"{f['who']} {f['fit']}/5, {f['because']}" for f in p["for"]))
    print(f"    use it when: {p['use_when']}\n    not for: {p['not_for']}")
    if p.get("ours"):
        print(f"    ours: {p['ours']}")
    for r in p.get("recreate") or []:
        print(f"    can rebuild: {r['asset']} ({r['made_with']}, {r['effort']}{'; needs ' + r['needs'] if r.get('needs') else ''})")


def cmd_best(a) -> int:
    got = best(load(), a.audience, a.kind)
    print(f"{len(got)} in order" + (f" for {a.audience}" if a.audience else "") + (f", {a.kind}" if a.kind else ""))
    for i, e in enumerate(got[: a.n], 1):
        print(f"\n{i}. {e['id']}  {score(e)}  {e['name']}" + (f"  [You {e['yours']['verdict']}]" if e.get("yours") else ""))
        placed(e)
    return 0 if got else 1


def cmd_place(a) -> int:
    """Curators' placings, {id: {score, for, use_when, not_for, ours, recreate}}, put on the entries. Verdicts stay."""
    t, code = tax(), 0
    for rid, p in json.loads(Path(a.file).read_text(encoding="utf-8")).items():
        bad = place_problems(p, t) if ref(rid) else ["no such entry"]
        if bad:
            print(f"refused {rid}: " + "; ".join(bad))
            code = 1
            continue
        with editing(rid) as e:
            e["place"], e["audiences"] = p, [x["who"] for x in p["for"]]
    return code


def parts() -> list:
    try:
        return [p for p in json.loads((PARTS / "parts.json").read_text(encoding="utf-8")) if (PARTS / f"{p['slug']}.html").is_file()]
    except (OSError, ValueError):
        return []


def cmd_parts(a) -> int:
    """Working pieces we rebuilt from the library: lift the code, change the content."""
    words = re.findall(r"[a-z0-9]+", (a.q or "").lower())
    got = [p for p in parts() if (not a.audience or p["for"] == a.audience) and (not a.family or p["family"] == a.family)
           and (not words or any(w in json.dumps(p).lower() for w in words))]
    for p in got:
        print(f"{p['slug']}  {p['name']} ({p['made_with']}, for {p['for']}, after {p['from']})\n    use it for: {p['use']}\n    {PARTS / (p['slug'] + '.html')}")
    if not got:
        print("No working piece for that yet.")
    return 0 if got else 1


def show_list(got: list) -> int:
    for e in got:
        f = e.get("yours") or {}
        said = f"  [You {f['verdict']}{': ' + f['words'] if f.get('words') else ''}]" if f else ""
        print(f"{e['id']}  ({e['grade']})  {e['name']}  gives {', '.join(e['gives'])}{said}\n    {e['why']}")
        for m in e.get("steal", [])[:3]:
            print(f"    - {m['move']}: {m['how']}")
        placed(e)
        p = picture(e)
        print(f"    look: {p or 'no picture here; capture.mjs ' + e['id'] + ' ' + e['url']}")
    if not got:
        print("Nothing in the library for that. Go and find three, capture them, add them, then design.")
    return 0 if got else 1


def show_hand(got: list) -> None:
    """Enough to choose from: the pictures do the talking, and `show` has the rest for the ones worth taking."""
    for e in got:
        f = e.get("yours") or {}
        why = re.split(r"(?<=[.!?])\s", e["why"])[0]
        print(f"\n{e['id']}  {e['name']}" + (f"  [You {f['verdict']}]" if f else "") + f"\n  {why}")
        print("  take: " + " | ".join(m["move"] for m in e.get("steal", [])[:3]))
        p = e.get("place") or {}
        if p.get("not_for"):
            print(f"  not for: {p['not_for']}")
        print(f"  {picture(e) or 'no picture here: capture.mjs ' + e['id'] + ' ' + e['url']}")


def cmd_show(a) -> int:
    f = ref(a.id)
    if not f:
        print(f"no entry {a.id}", file=sys.stderr)
        return 1
    e = json.loads(f.read_text(encoding="utf-8"))
    print(json.dumps(e, indent=1, ensure_ascii=False))
    print("\npictures:")
    for root in (LIB / "shots", HOME_SHOTS):
        if (root / a.id).is_dir():
            print("\n".join(f"  {p}" for p in sorted((root / a.id).iterdir())))
            break
    print(f"measured: {measured(a.id) or 'nothing measured'}")
    return 0


def cmd_sheet(a) -> int:
    if a.ids:
        by = {e["id"]: e for e in load()}
        got = [by[i] for i in a.ids.split(",") if i in by]
    else:
        got = rank(load(), a)
    pics = [(e, p) for e in got if (p := picture(e))]
    if not pics:
        print("no pictures to show for that", file=sys.stderr)
        return 1
    out = Path(a.out or "steal-sheet.jpg").resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not montage([(f"{e['id']} ({e['grade']})", p) for e, p in pics], out):
        print("No sheet without a working ImageMagick. Open these instead:\n" + "\n".join(f"  {e['id']}  {p}" for e, p in pics), file=sys.stderr)
        return 1
    print(f"{out}\nOpen it and look. Then `ddr library show <id>` for the ones you will steal from.")
    return 0


def cmd_kinds(a) -> int:
    t = tax()
    print("For whom:")
    print("\n".join(f"  {k:15} {v}" for k, v in t["audiences"].items()))
    for fam, ks in t["kinds"].items():
        print(f"\n{fam}: " + ", ".join(ks))
    print("\ngives: " + ", ".join(t["gives"]))
    return 0


def cmd_check(a) -> int:
    t, bad = tax(), 0
    got = [e for e in load() if not a.ids or e["id"] in a.ids]
    for i in set(a.ids) - {e["id"] for e in got}:
        print(f"{i}: no such entry")
        bad += 1
    for e in got:
        for p in problems(e, t, pictures=not a.no_pictures):
            print(f"{e.get('id')}: {p}")
            bad += 1
    print(f"{len(got)} entries, {bad} problems")
    return 1 if bad else 0


def cmd_stats(a) -> int:
    es, t = [e for e in load() if (e.get("yours") or {}).get("verdict") != "rejected"], tax()
    c = collections.Counter(k for e in es for k in e["kinds"])
    w = collections.Counter(k for e in es for k in e["audiences"])
    print(f"{len(es)} references; {sum(len(e.get('steal', [])) for e in es)} moves; "
          f"{sum(1 for e in load() if e.get('yours'))} with your own verdict")
    for fam, ks in t["kinds"].items():
        print(f"{fam:7} " + "  ".join(f"{k} {c[k]}" for k in ks))
    print("for     " + "  ".join(f"{k} {w[k]}" for k in t["audiences"]))
    thin = [k for k in kinds(t) if c[k] < 3]
    print("thin (under 3): " + (", ".join(thin) or "none"))
    return 0


# ------------------------------------------------------------------ for your eyes: look, and vote
def vote(rid: str, verdict: str, words: str, keep: bool = False) -> dict:
    """Your verdict, kept on the entry. The same button twice takes it back; saving words (keep) never does."""
    if not ref(rid) or verdict not in VERDICTS:
        raise ValueError("no such entry or verdict")
    with editing(rid) as e:
        old = e.get("yours")
        same = bool(old) and old["verdict"] == verdict and old.get("words", "") == words
        if not (keep and same):
            e.pop("yours", None)
            if old:
                e.setdefault("history", []).append(old)
            if not same:
                e["yours"] = {"verdict": verdict, "words": words[:600], "date": dt.date.today().isoformat()}
    return {"yours": e.get("yours"), "score": score(e)}


def camera(e: dict) -> bool:
    try:
        r = subprocess.run(["node", str(HERE / "capture.mjs"), e["id"], e["url"], "--full", "--scroll", "2"], env={**os.environ, "DD_LIBRARY": str(LIB)}, capture_output=True, text=True, encoding="utf-8", timeout=240)
    except (OSError, subprocess.TimeoutExpired) as x:
        print(f"  {x}", file=sys.stderr)
        return False
    if r.returncode:
        try:
            got = json.loads(r.stdout)
        except ValueError:
            got = {}
        said = [x for x in (r.stderr or r.stdout).strip().splitlines() if x.strip()]
        print("  " + str(got.get("blocked") or got.get("error") or next((x for x in said if "rror" in x or "not found" in x), said[0] if said else "it failed and said nothing"))[:200], file=sys.stderr)
    return r.returncode == 0


def cmd_pictures(a) -> int:
    """Photograph the best entries this machine has no picture of, from their own addresses. Pictures stay here, never in git."""
    want = [e for e in best(load(), a.audience, a.kind) if re.match(r"https?://", e["url"]) and not picture(e)]
    note, got = LIB / "shots" / ".missed.json", 0
    try:
        missed = json.loads(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        missed = []
    for e in sorted(want, key=lambda e: e["id"] in missed)[: a.n * 3]:          # a site that turned us away goes to the back, and never blocks the next one
        if got == a.n:
            break
        ok = camera(e)
        got += ok
        missed = [i for i in missed if i != e["id"]] + ([] if ok else [e["id"]])
        print(f"{'took' if ok else 'could not take'} {e['id']}  {e['url']}", flush=True)
    if want:
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(json.dumps(missed), encoding="utf-8")
    print(f"{got} of {min(a.n, len(want))} photographed" if want else "Every entry for that already has a picture.")
    return 0 if got or not want else 1


def handler(port: int):
    from http.server import BaseHTTPRequestHandler
    types = {".jpg": "image/jpeg", ".png": "image/png", ".woff2": "font/woff2"}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def say(self, code, body, kind="text/plain; charset=utf-8"):
            self.send_response(code)
            self.send_header("content-type", kind)
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def local(self):          # another site open in the browser must not be able to read this or vote
            return self.headers.get("host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def do_GET(self):
            if not self.local():
                return self.say(403, b"no")
            path = self.path.split("?")[0]
            if path == "/":
                return self.say(200, (HERE / "gallery.html").read_bytes(), "text/html; charset=utf-8")
            if path == "/library.json":
                def pics(e):
                    first = picture(e)
                    names = [first.name if first else None, *(m.get("shot") for m in e.get("steal", []))]
                    return [n for n in dict.fromkeys(names) if n and shot(e["id"], n)]
                good = [{**e, "rank": i, "score": score(e), "pics": pics(e)} for i, e in enumerate(sorted(load(), key=lambda e: (-score(e), e["id"])), 1)]
                return self.say(200, json.dumps({"entries": good, "tax": tax(), "parts": parts()}).encode(), "application/json")
            piece = re.fullmatch(r"/(parts|packs)/([A-Za-z0-9-]+)(\.(?:html|jpg|webp|woff2))", path)
            if piece and (f := PARTS.parent / piece[1] / (piece[2] + piece[3])).is_file():
                return self.say(200, f.read_bytes(), {".html": "text/html; charset=utf-8", ".webp": "image/webp"}.get(f.suffix) or types[f.suffix])
            m = re.fullmatch(r"/(?:kit|shots/([a-z0-9][a-z0-9-]*))/([A-Za-z0-9_][A-Za-z0-9_.-]*)", path)      # one name, no folders, so no way out
            f = None if not m else shot(m[1], m[2]) if m[1] else SKILL / "kit" / m[2]
            if not f or f.suffix not in types or not f.is_file():
                return self.say(404, b"not here")
            self.say(200, f.read_bytes(), types[f.suffix])

        def do_POST(self):
            if not self.local() or self.headers.get("x-library") != "1" or self.path != "/vote":
                return self.say(403, b"no")
            try:
                d = json.loads(self.rfile.read(min(int(self.headers.get("content-length", 0)), 5000)))
                self.say(200, json.dumps(vote(d["id"], d["verdict"], str(d.get("words", "")), d.get("keep") is True)).encode(), "application/json")
            except (ValueError, KeyError, TypeError) as x:
                self.say(400, str(x).encode())
    return H


def cmd_open(a) -> int:
    """The library as pictures, on this machine only. Every vote goes straight on the entry, and the next deal knows it."""
    from http.server import ThreadingHTTPServer
    import webbrowser
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), handler(a.port))
    print(f"http://127.0.0.1:{a.port}/   1 love, 2 like, 3 not for us, arrows move. Ctrl-C stops it.", flush=True)
    if not a.quiet:
        webbrowser.open(f"http://127.0.0.1:{a.port}/")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def utf8() -> None:
    """Print any language on any machine: Windows writes its own encoding down a pipe, and dies on an arrow."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")


def main(argv=None) -> int:
    utf8()
    ap = argparse.ArgumentParser(prog="ddr library", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("find", "sheet"):
        p = sub.add_parser(name)
        p.add_argument("--kind")
        p.add_argument("--for", dest="audience")
        p.add_argument("--gives")
        p.add_argument("--q")
        p.add_argument("-n", type=int, default=6)
        p.add_argument("--near", action="store_true", help="also other kinds in the same family")
        p.add_argument("--rejected", action="store_true", help="what you turned down, to know what to avoid")
        if name == "find":
            p.add_argument("--json", action="store_true")
        else:
            p.add_argument("--out")
            p.add_argument("--ids", help="comma-separated entry ids instead of a search")
    p = sub.add_parser("deal")
    p.add_argument("--kind", required=True)
    p.add_argument("--for", dest="audience")
    p.add_argument("-n", type=int, default=6)
    p.add_argument("--seed", type=int)
    p = sub.add_parser("best", help="the library in order, for a reader and a kind of work")
    p.add_argument("--for", dest="audience")
    p.add_argument("--kind")
    p.add_argument("-n", type=int, default=12)
    p = sub.add_parser("pictures", help="photograph the best ones this machine has no picture of")
    p.add_argument("--for", dest="audience")
    p.add_argument("--kind")
    p.add_argument("-n", type=int, default=8)
    p = sub.add_parser("parts", help="working pieces we have already rebuilt")
    p.add_argument("--for", dest="audience")
    p.add_argument("--family")
    p.add_argument("--q")
    sub.add_parser("place").add_argument("file")
    sub.add_parser("add").add_argument("file")
    sub.add_parser("show").add_argument("id")
    p = sub.add_parser("check")
    p.add_argument("ids", nargs="*", help="only these entries")
    p.add_argument("--no-pictures", action="store_true")
    p = sub.add_parser("open", help="look through it and vote, in a browser")
    p.add_argument("--port", type=int, default=8793)
    p.add_argument("--quiet", action="store_true", help="don't open the browser")
    sub.add_parser("kinds")
    sub.add_parser("stats")
    a = ap.parse_args(argv)
    t = tax()
    for name, took in (("audience", lambda w: meant(w, t["audiences"], READER_WORDS)), ("kind", lambda w: w if w in t["kinds"] else kind_meant(w, a.audience, t))):
        said = getattr(a, name, None)
        if said:
            setattr(a, name, took(said))
            if not getattr(a, name):
                ap.error(f"no idea what '{said}' is: ddr library kinds lists what there is")
            if getattr(a, name) != said:
                print(f"(took '{said}' as {getattr(a, name)})", file=sys.stderr)
    return globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    sys.exit(main())
