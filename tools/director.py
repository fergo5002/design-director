#!/usr/bin/env python3
"""The design harness: who it is for, what we steal, does it stand up beside the original, is anything broken.

    ddr direct start --kind landing --for brand-founder --ask "<their words>" [--brand acme] [--keep "..."]
    ddr direct steal "<id>:<gives>:<the move, its values, and where it lands on ours>" ... --better "<how ours beats them>" --says "<first screen, in a sentence>"
    ddr direct look --file page.html | --url http://localhost:8000/x [--src dir ...] [--storage-state s.json]
    ddr direct look --before --url ...    # first, on a page that already exists: its old faults are not yours
    ddr direct judge                      # a blind pair for a fresh agent: ours against a donor, asked in both orders
    ddr direct judged a|b|even --why "..."
    ddr direct said loved|liked|rejected "<their exact words>" [--why "..."]     # goes in the library, with its picture
    ddr direct verify [--files ...]       # for a hook or CI: exit 1 when something is broken, 3 when nobody has looked
    ddr direct skip --why "..." --files ...
    ddr direct status

State is in .design/director/ beside the work. Any model can run it: everything it needs is printed or is a picture.
Taste never blocks. A cut word, an overlap, unreadable text, sideways scroll, a missing picture or a script error does.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import library  # noqa: E402

SKILL = library.SKILL
AUDIT = HERE / "audit.py"
PACKS = library.LIB.parent / "brands"
BROKEN = ("clip.text", "clip.box", "offscreen", "page.sideways", "overlap")
HAIR = 4              # px: an edge or an overlap thinner than this can't be seen
UNREADABLE = 3.0      # contrast under this stops a ship; between this and AA is advice
VIEWS = "mac-1512x820,tablet-820x1180,phone-390x844"
DESIGN = {".html", ".htm", ".css", ".scss", ".sass", ".less", ".jsx", ".tsx", ".vue", ".svelte", ".astro", ".mdx", ".js", ".mjs", ".ts"}
ASSETS = {".svg", ".png", ".jpg", ".jpeg", ".webp", ".avif", ".gif", ".woff", ".woff2", ".ttf", ".otf", ".mp4", ".webm"}    # no line count says how big these are
FACES = ("inter", "geist", "space grotesk", "instrument", "fraunces", "playfair", "dm sans", "syne", "plus jakarta", "outfit", "manrope", "sora")
SKIP = {"node_modules", ".git", ".next", "dist", ".design", "__pycache__", "coverage"}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def home(a) -> Path:
    return Path(a.project).resolve() / ".design" / "director"


def read(p: Path, d=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return d


def write(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def section(path: Path, name: str) -> str:
    """The '## name' section of a markdown file, without its heading."""
    try:
        m = re.search(rf"^## {re.escape(name)}\b[^\n]*\n(.*?)(?=^## |\Z)", path.read_text(encoding="utf-8"), re.M | re.S)
    except OSError:
        return ""
    return m.group(1).strip() if m else ""


def private(d: Path) -> None:
    """Pictures of other people's work, and of our signed-in screens, never go in a commit."""
    d.mkdir(parents=True, exist_ok=True)
    if not (d / ".gitignore").exists():
        (d / ".gitignore").write_text("look/\npair/\n*.jpg\n.lock\n", encoding="utf-8")


def turn(d: Path) -> int:
    """The next look's number, with its folder made at once: two looks started together never share one."""
    private(d)
    (d / "look").mkdir(exist_ok=True)
    n = max([int(p.name) for p in (d / "look").iterdir() if p.name.isdigit()] or [0]) + 1
    while True:
        try:
            (d / "look" / f"{n:02d}").mkdir()
            return n
        except FileExistsError:
            n += 1


def shown(d: Path, n: int | None):
    """One look: the one asked for, or the newest."""
    return read(d / "look" / f"{n:02d}" / "look.json") if n else read(d / "look.json")


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


# ------------------------------------------------------------------ brief
def cmd_start(a) -> int:
    t = library.tax()
    fam, asked = library.kinds(t), (a.kind, a.audience)
    a.audience = library.meant(a.audience, t["audiences"], library.READER_WORDS)
    a.kind = library.kind_meant(asked[0], a.audience, t)
    if not a.kind or not a.audience:
        print(f"No idea what '{asked[0] if not a.kind else asked[1]}' is. The nearest of these will do:\n", file=sys.stderr)
        library.cmd_kinds(a)
        return 2
    for said, took in zip(asked, (a.kind, a.audience)):
        if said != took:
            print(f"(took '{said}' as {took}; ddr library kinds lists the others)")
    d, old = home(a), read(home(a) / "brief.json")
    if old and old.get("ask") != a.ask:
        keep = d / "past" / re.sub(r"\W", "", old.get("at", "old"))
        keep.mkdir(parents=True, exist_ok=True)
        done = max([old.get("at") or "", (read(d / "look.json", {}) or {}).get("at") or ""])                          # the last job's last sign of life
        before = {t: x for t, x in read(d / "before.json", {}).items() if isinstance(x, dict) and x.get("at", "") > done}      # taken for this job, just ahead of its brief
        for f in d.glob("*.json"):
            if f.name not in ("looks.json", "skip.json"):          # what has been looked at stays looked at: it is about files, not jobs
                shutil.move(str(f), keep / f.name)
        if before:
            write(d / "before.json", before)
    private(d)
    brief = {"at": now(), "kind": a.kind, "family": fam[a.kind], "for": a.audience, "ask": a.ask, "brand": a.brand, "keep": a.keep or []}
    write(d / "brief.json", brief)
    print(f"# {a.kind} for {a.audience}\n\n{t['audiences'][a.audience]}\n")
    print(section(SKILL / "AUDIENCES.md", a.audience) or "")
    print(f"\n# How the best do {fam[a.kind]}\n")
    book = SKILL / "playbooks" / f"{fam[a.kind]}.md"
    print(book.read_text(encoding="utf-8").strip() if book.exists() else "(no playbook for this family yet)")
    if a.brand:
        pack = PACKS / a.brand
        print(f"\n# Brand: {a.brand}\n" + (f"{pack}/: the top of graphic-language.md is what holds today, tokens.json the colours and faces, voice.md the words. "
              "What they ask for now wins." if pack.is_dir() else f"No pack at {pack}. This brand is open: find it in the donors."))
    seed = a.seed if a.seed is not None else random.SystemRandom().randrange(10_000)
    hand = library.deal(library.load(), a.kind, a.audience, 6, seed)
    brief["seed"], brief["dealt"] = seed, [e["id"] for e in hand]
    write(d / "brief.json", brief)
    print(f"\n# Your hand (seed {seed}): dealt, not ranked, so our pages don't all steal from the same place\n")
    exact = sum(a.kind in e["kinds"] for e in library.load())
    if exact < 3:
        print(f"THE LIBRARY IS THIN HERE: {exact} of kind {a.kind}, so most of this hand is from its neighbours. Search by idea "
              f"(ddr library find --q \"<word>\"), and capture and add the best {a.kind} you can find before you steal.\n")
    pics = [(e["id"], library.picture(e)) for e in hand if library.picture(e)]
    if pics:
        one = library.montage(pics, d / "sheet.jpg")
        print(f"LOOK at {d / 'sheet.jpg'} now, then open two or three at full size.\n" if one else
              "LOOK at these now, at full size (with ImageMagick installed they come on one sheet):\n" + "\n".join(f"  {p}" for _, p in pics) + "\n")
    elif hand:
        print("NO PICTURES of these on this machine, and no picture means no design. Capture two or three first (no picture is in git):\n"
              + "\n".join(f"  node {HERE}/capture.mjs {e['id']} {e['url']}" for e in hand) + "\n")
    library.show_hand(hand)
    ns = argparse.Namespace(kind=a.kind, audience=a.audience, gives=None, q=None, n=3, near=True, rejected=True)
    bad = library.rank(library.load(), ns)
    if bad:
        print("\n# You turned these down\n" + "\n".join("- " + " ".join(e["why"].split()[:28]) for e in bad))
    print("\nNext: open the sheet and two or three full pictures. Write your own idea in one line, then take only the moves it needs (`ddr library show <id>` has their values) with ddr direct steal. "
          "Weak hand? Search (ddr library find --q), or find better work, capture it and add it. "
          "`ddr library parts` lists working pieces, for when the idea needs one.")
    return 0


def cmd_steal(a) -> int:
    d, brief = home(a), read(home(a) / "brief.json")
    if not brief:
        print("no brief here: ddr direct start first", file=sys.stderr)
        return 2
    t, by, donors, notes = library.tax(), {e["id"]: e for e in library.load()}, [], []
    for x in a.donors:
        rid, gives, move = (x.split(":", 2) + ["", ""])[:3]
        if rid not in by:
            notes.append(f"{rid} is not in the library, so it is not in the plan: capture it and add it, or use another")
            continue
        if gives not in t["gives"]:
            gives, move = by[rid]["gives"][0], f"{gives}: {move}".strip(": ") if gives else move
        donors.append({"id": rid, "gives": gives, "move": move.strip()})
        if not re.search(r"\d|#[0-9a-f]{3}", move, re.I):
            notes.append(f"{rid}: no value in that one. Its real sizes and colours are below; build from those, not by eye")
    if not donors:
        print("\n".join(notes), file=sys.stderr)
        return 1
    if len(donors) > 3:
        notes.append(f"{len(donors)} moves is a lot for one page: which of them does the idea need?")
    write(d / "steal.json", {"at": now(), "donors": donors, "better": a.better, "says": a.says})
    library.note_used(sorted({x["id"] for x in donors}), brief["kind"])
    for x in donors:
        e = by[x["id"]]
        print(f"\n{e['name']} gives the {x['gives']}: {x['move']}\n  look: {library.picture(e)}\n  measured: {library.measured(e['id']) or 'nothing measured'}")
        if e.get("avoid"):
            print(f"  leave: {e['avoid']}")
    print("".join(f"\nnote: {x}" for x in notes))
    print("\nBuild the first screen and the hardest part first, with real content and real pictures. Then ddr direct look.")
    return 0


# ------------------------------------------------------------------ look
def own_faces(brand: str | None) -> str:
    """What the brand's own pack says, so its real typeface is never called a machine's default."""
    d = PACKS / brand if brand else None
    return "\n".join((d / f).read_text(encoding="utf-8", errors="replace") for f in ("tokens.json", "graphic-language.md") if d and (d / f).is_file()).lower()


def tells(sources: list, brand: str | None = None) -> list:
    """Generated-looking habits found in the source. Advice only: one is nothing, a stack of them is a look."""
    out = []
    text = "\n".join(p.read_text(encoding="utf-8", errors="replace")[:400_000] for p in sources if p.suffix in DESIGN)
    for s in read(next((f for r in library.roots() if (f := r / "notes" / "slop-signals.json").is_file()), Path("none")), []) or []:
        det = s.get("detect")
        if not det or not det.get("pattern"):
            continue
        try:
            hits = [m.group(0).lower() for m in re.finditer(det["pattern"], text, re.I)]
            if s["id"] == "default-font" and brand:
                pack = own_faces(brand)
                hits = [h for h in hits if not any(f in h and f in pack for f in FACES)]
            n = len(hits)
        except re.error:
            continue
        if n >= int(det.get("min", 1)):
            out.append({"id": s["id"], "tell": s["tell"], "instead": s["instead"], "weight": s.get("weight", 1), "count": n})
    return sorted(out, key=lambda x: -x["weight"])


def ratio(item: dict) -> float:
    m = re.search(r"(\d+(?:\.\d+)?)\s*(?::1|to 1)", f"{item.get('detail', '')}")
    return float(item.get("ratio") or (m.group(1) if m else 0) or 0)


def sort_known(stop: list, before: list) -> tuple:
    """What was there before, what is new, and the sizes nobody saw: those are never old news, however often they time out."""
    gap = [x for x in stop if GAP in x]
    old, new = split_known([x for x in stop if GAP not in x], before)
    return old, new, gap


def split_known(lines: list, before: list) -> tuple:
    """(already there, new). One old fault excuses one new line, never several. The same place counts as the same fault when
    only its measurements or words moved; the same words count when something was added above and the numbering moved."""
    place = lambda x: x.split('"')[0].strip()                                                              # noqa: E731
    words = lambda x: (re.sub(r":nth-[a-z-]+\(\d+\)", "", place(x)), x.split('"')[1]) if x.count('"') > 1 else x      # noqa: E731
    pool, known, new = list(before), [], []
    for same in (place, words):
        rest = []
        for x in (lines if same is place else new):
            hit = next((p for p in pool if same(p) == same(x)), None)
            if hit is None:
                rest.append(x)
            else:
                pool.remove(hit)
                known.append(x)
        new = rest
    return [x for x in lines if x in known], new


def unseen(v: dict) -> str:
    """Why this screen size was not really looked at, or nothing."""
    if v.get("error") or v.get("stoppedAtDeadline") or v.get("stops", 1) == 0:
        return str(v.get("error") or v.get("why") or "it ran out of time")
    return ""


def unreadable(it: dict) -> bool:
    """Words nobody can read, over most of the ground behind them. A lone sign, or a row faded because it is off or gone, is a choice."""
    return 0 < ratio(it) and float(it.get("median") or ratio(it)) < UNREADABLE and it.get("opacity", 1) > .95 and len(str(it.get("text") or "words").strip()) > 1


def hairline(check: str, it: dict) -> bool:
    m = re.search(r"by (\d+)x\d+px", str(it.get("detail", "")))
    if check == "overlap" and m:                           # by width only: its height is of the middles of the lines, so a small one can be a real collision
        return int(m[1]) < HAIR
    return check == "offscreen" and 0 < float(it.get("px") or 0) < HAIR


def grouped(advice: list) -> list:
    """One line for each sort of thing, with its count: 1,800 lines of the same note is no note. What was seen once is named, each time."""
    by: dict = {}
    for x in advice:
        m = re.match(r"\S+: (\S+)", x)
        by.setdefault(x if x.startswith("seen once") else m[1] if m else x[:30], []).append(x)
    order = {"contrast": 1, "cropped": 2, "under": 2}
    return [xs[0] + (f"   (and {len(xs) - 1} more like it)" if len(xs) > 1 else "")
            for k, xs in sorted(by.items(), key=lambda kv: 0 if kv[0].startswith("seen once") else order.get(kv[0], 3))]


GAP = ": could not be looked at"      # nobody saw that size, which is not the same as seeing something broken


def broken(report: dict, rec: dict) -> tuple:
    """(what stops a ship, what is only advice) from the audit report and the capture."""
    stop, advice = [], []
    for v in report.get("viewports", []):
        if unseen(v):
            stop.append(f"{v['viewport']}{GAP} ({unseen(v)})")
        for check, c in (v.get("checks") or {}).items():
            for it in c.get("items", []):
                line = f"{v['viewport']}: {'cropped' if it.get('cropped') else check} {it.get('selector', '')} \"{it.get('text', '')}\" {it.get('detail', '')}".strip()
                hard = unreadable(it) and not it.get("moving") if check == "contrast" else check in BROKEN and not it.get("cropped") and not hairline(check, it)
                (stop if hard else advice).append(line)
        advice += [f"{v['viewport']}: under {u.get('selector', '')} \"{u.get('text', '')}\" is only ever seen beneath something that floats" for u in v.get("under") or []]
    stop += [f"script error, {e}" for e in rec.get("errors") or []]
    stop += [f"missing picture, {m}" for m in rec.get("missing") or []]
    return stop, advice


def confirmed(stop: list, again: dict | None) -> tuple:
    """Nothing stops a ship on one reading: a busy Mac can move the page between the measuring and the picture.
    (what stands, seen once). A second reading that failed clears nothing, and a size only the second one saw counts from there."""
    kept, once = list(stop), []
    for v in (again or {}).get("viewports", []):
        view = v["viewport"] + ":"
        if unseen(v):
            continue
        mine, found = [x for x in kept if x.startswith(view)], broken({"viewports": [v]}, {})[0]
        if any(x.startswith(v["viewport"] + GAP) for x in mine):
            stay = found
        else:
            stay = split_known(mine, found)[0]
            once += [x for x in mine if x not in stay]
        kept = [x for x in kept if not x.startswith(view)] + stay
    return kept, once


def address(t: str):
    """Which page an address is, wherever it is served: its path, its query and its #/route, without the numbers that only beat a cache."""
    if not re.match(r"https?://", t):
        return None
    u = urlsplit(t)
    keep = tuple(sorted(q for q in u.query.split("&") if q and not re.fullmatch(r"(?:v|t|ts|_|cb)=[\d.]*", q)))
    return u.path.rstrip("/"), keep, u.fragment if u.fragment.startswith("/") else ""


def baseline(was: dict, target: str, named: str | None = None) -> dict:
    """The faults that were there before: of this page, or of the page named with --was. Another page's faults excuse nothing."""
    if named:
        return was.get(named) or was.get(str(Path(named).resolve())) or {}
    same = [t for t in was if address(t) and address(t) == address(target)]                                     # the live page and the same one on localhost
    return was.get(target) or (was[same[-1]] if same else {})


def locked_out(target: str, landed: str | None) -> bool:
    """Asked for a page and got its sign-in instead: an old session, and nobody has seen the page."""
    door = re.compile(r"/(?:(?:wp-)?log[-_]?in|sign[-_]?in|sso|auth|sessions?/new)(?:/|\.|$)|^(?:accounts|login|signin|sso|auth)\.", re.I)
    a, z = urlsplit(target), urlsplit(landed or target)
    return bool(door.search(z.path) or door.search(z.hostname or "")) and not (door.search(a.path) or door.search(a.hostname or ""))


def sources(paths: list) -> list:
    out = []
    for p in map(Path, paths):
        if p.is_file():
            out.append(p.resolve())
        elif p.is_dir():                                   # a folder that is named is wanted, even one called dist
            out += [f.resolve() for f in p.rglob("*") if f.is_file() and f.suffix.lower() in DESIGN | ASSETS and not SKIP & set(f.relative_to(p).parts)]
    return sorted(set(out))


def cmd_look(a) -> int:
    if not shutil.which("node"):
        print("look takes pictures, so it needs Node 18+ and Playwright: install Node, then run npm install && npx playwright install chromium where the tools are.", file=sys.stderr)
        return 2
    sizes = re.findall(r"^\s*'?([\w-]+)'?: \{ width", (AUDIT.parent / "viewports.mjs").read_text(encoding="utf-8"), re.M) if (AUDIT.parent / "viewports.mjs").is_file() else []
    if sizes and (odd := [v for v in a.viewports.split(",") if v not in sizes]):
        print(f"no size called {', '.join(odd)}. There are: {', '.join(sizes)}", file=sys.stderr)
        return 2
    d = home(a)
    brief, plan = read(d / "brief.json", {}), read(d / "steal.json", {})
    target = str(Path(a.file).resolve()) if a.file else a.url
    n, started = turn(d), time.time()
    env = {**os.environ, "DD_LIBRARY": str(d / "look" / f"{n:02d}"),
           "DD_BROWSERS": os.environ.get("DD_BROWSERS", "5")}   # a look never queues behind library captures, which keep to three
    out = d / "look" / f"{n:02d}"
    args = ["node", str(HERE / "capture.mjs"), "ours", target, "--parts", "--full", "--scroll", "4", "--wait", str(a.wait)]
    root, files = Path(a.project).resolve(), sources(([a.file] if a.file else []) + (a.src or []))
    inputs = {os.path.relpath(f, root): digest(f) for f in files}      # taken now: an edit made while this runs was not looked at
    for o in a.open or []:
        args += ["--open", o]
    if a.storage_state:
        args += ["--storage-state", str(Path(a.storage_state).resolve())]
    cap = subprocess.Popen(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")

    def audit(views):
        return subprocess.run([sys.executable, str(AUDIT.parent / "ddr.py"), "audit", "--file" if a.file else "--url", target, "--viewports", views, "--max-items", "200", "--json"]
                              + (["--storage-state", a.storage_state] if a.storage_state else []),
                              capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})      # Windows would write its own
    aud = audit(a.viewports)
    cap_out, cap_err = cap.communicate()
    rec = read(out / "anatomy" / "ours.json")
    try:
        report = json.loads(aud.stdout)
    except ValueError:
        report = None
    if cap.returncode or rec is None or rec.get("error") or not report or not report.get("viewports"):
        print(f"could not look, which is never a pass.\n{(cap_err or cap_out)[-500:]}\n{(aud.stderr or aud.stdout)[-500:]}", file=sys.stderr)
        return 2
    landed = [x for x in [rec.get("landed"), *(v.get("finalUrl") for v in report["viewports"])] if x] if a.url else []
    if any(locked_out(target, x) for x in landed):
        print(f"could not look, which is never a pass: it landed on {next(x for x in landed if locked_out(target, x))}. Sign in again and save a new --storage-state.", file=sys.stderr)
        return 2
    for f in (Path(x) for x in rec.get("loaded") or [] if a.file):      # the stylesheets, scripts and pictures the page itself asked for
        if f.is_file() and f.suffix.lower() in DESIGN | ASSETS:
            inputs.setdefault(os.path.relpath(f.resolve(), root), digest(f) if f.stat().st_mtime <= started else "changed while it was being looked at")
    stop, advice = broken(report, rec)
    first = stop
    doubt = [v["viewport"] for v in report["viewports"] if any(x.startswith(v["viewport"] + ":") for x in stop)]
    if doubt:
        try:
            stop, once = confirmed(stop, json.loads(audit(",".join(doubt)).stdout))
        except ValueError:
            once = []
        advice = [f"seen once and not the second time, so look yourself: {x}" for x in once] + advice
    if a.before:
        with library.alone(d):
            was = read(d / "before.json", {})              # every fault seen even once: it was there before you
            was.pop(target, None)
            write(d / "before.json", {**was, target: {"at": now(), "faults": stop + [x for x in first if x not in stop], "shots": str(out / "shots" / "ours")}})
        print(f"{len(stop)} fault(s) already on the page: they will not stop your ship. Its picture is the 'before': {out / 'shots' / 'ours' / 'desktop.jpg'}")
        return 0
    was = read(d / "before.json", {})
    prior = baseline(was, target, a.was)
    if was and not prior:
        print("No picture of this page from before. If it replaces one you took with --before, name it: --was " + " or ".join(list(was)[-3:]))
    old, stop, gap = sort_known(stop, prior.get("faults", []))
    found = tells(files, brief.get("brand")) if files else []
    shots = out / "shots" / "ours"
    by = {e["id"]: e for e in library.load()}
    rows = [("OURS", shots / "desktop.jpg")]
    if prior.get("shots") and (Path(prior["shots"]) / "desktop.jpg").exists():
        rows.append(("BEFORE", Path(prior["shots"]) / "desktop.jpg"))
    for x in plan.get("donors", []):
        p = library.picture(by.get(x["id"], {"id": x["id"]}))
        if p:
            rows.append((f"{x['id']} gave {x['gives']}", p))
    one = library.montage(rows, out / "beside.jpg")
    parts = sorted(shots.glob("part-*.jpg"))
    if parts and one:
        subprocess.run(["magick", *map(str, parts), "-background", "white", "-append", "-quality", "86", str(out / "controls.jpg")], check=True)
    record = {"at": now(), "target": target, "n": n, "stop": stop, "gap": gap, "old": old, "advice": advice, "tells": found, "shots": str(shots), "inputs": inputs}
    write(out / "look.json", record)
    with library.alone(d):
        write(d / "look.json", record)                     # the newest, for judge and said
        looks = read(d / "looks.json", {})
        looks.pop(target, None)
        write(d / "looks.json", {**looks, target: {k: record[k] for k in ("at", "stop", "gap", "advice", "inputs")}})        # one for each page, newest last, for verify
    moved = [f for f, was_ in inputs.items() if not (root / f).is_file() or digest(root / f) != was_]
    print(f"# Look, with your eyes, in this order\n1. {out / 'beside.jpg' if one else ' and '.join(str(p) for _, p in rows)}   ours beside what we stole from: is it as good? where is it plainly worse?")
    print(f"2. {shots / 'full.jpg'} and {shots / 'phone-full.jpg'}   the whole page: does each part earn its place, does the phone hold together to the foot?")
    if parts:
        print(f"3. {out / 'controls.jpg' if one else ', '.join(map(str, parts))}   every control at rest, hover, pressed, focus: does it answer the hand?")
    print("4. the scroll stops: " + ", ".join(p.name for p in sorted(shots.glob("scroll-*.jpg"))))
    opened = sorted([*shots.glob("open-*.jpg"), *shots.glob("phone-open-*.jpg")])
    if opened:
        print("5. what opens when it is used: " + ", ".join(p.name for p in opened))
    elif not rec.get("unopened"):
        print("5. nothing was opened. If it has a menu, dialog, opened row or toast, look again with --open \"<css> >> <css>\" for each")
    for x in rec.get("unopened") or []:
        print(f"   could not open {x}")
    if rec.get("parts_lost"):
        print(f"   some controls were not photographed: {rec['parts_lost']}")
    if gap:
        print("\nNOT SEEN, so look again: " + "; ".join(gap))
    if plan.get("says"):
        print(f"\nCover the plan and read the first screen as {brief.get('for')}. Does it say: {plan['says']}")
        print("Is each stolen move really there? A quarter of planned moves never get built.\n" + "\n".join(f"- {x['move']} ({x['id']})" for x in plan.get("donors", [])))
    if not inputs:
        print("\nNo files named, so nothing here can tell when this page changes. --src <the folder that ships> fixes that.")
    if moved:
        print(f"\nCHANGED WHILE IT WAS BEING LOOKED AT: {', '.join(moved[:6])}. These pictures are of the version before, so look again.")
    print(f"\n# Broken ({len(stop)}): these stop a ship" + "".join(f"\n- {x}" for x in stop[:20]))
    if old:
        print(f"\n# There before you ({len(old)}): say so in the report, fix only if asked" + "".join(f"\n- {x}" for x in old[:6]))
    if found:
        w = sum(x["weight"] for x in found)
        print(f"\n# Generated-looking habits ({w} points; at 6 look hard at the structure, though good sites reach that too)" + "".join(f"\n- {x['tell']} (x{x['count']}). Instead: {x['instead']}" for x in found[:10]))
    if advice:
        print("\n# Worth a glance, never a reason to stop" + "".join(f"\n- {x}" for x in grouped(advice)))
    return 1 if stop else 3 if gap else 0


# ------------------------------------------------------------------ blind pair
def shrink(src: Path, to: Path) -> None:
    if shutil.which("magick"):
        subprocess.run(["magick", str(src), "-resize", "1512x", "-strip", str(to)], check=True)
    else:
        shutil.copyfile(src, to)


def best_look(log: list) -> int:
    return max(log, key=lambda x: ({"ours": 2, "even": 1, "theirs": 0}[x["won"]], x["look"]))["look"]


def cmd_judge(a) -> int:
    d = home(a)
    brief, plan, seen = read(d / "brief.json"), read(d / "steal.json"), shown(d, a.look)
    if not (brief and seen and (plan or a.against)):
        print("needs a brief, a look, and something to stand beside: a steal plan, or --against <id>", file=sys.stderr)
        return 2
    by, waiting = {e["id"]: e for e in library.load()}, read(d / "pair.json")
    half = waiting if waiting and waiting.get("first") and waiting["n"] == seen["n"] else None
    rid = half["against"] if half else a.against or plan["donors"][0]["id"]
    theirs = library.picture(by.get(rid, {"id": rid}))
    if not theirs:
        print(f"no picture for {rid}", file=sys.stderr)
        return 1
    ours, pair = Path(seen["shots"]) / "desktop.jpg", d / "pair"
    pair.mkdir(parents=True, exist_ok=True)
    side = {"a": "b", "b": "a"}[half["first"].get("ours", half["ours"])] if half else random.choice("ab")     # models lean to one side, so ask both ways
    for name, src in ((side, ours), ("b" if side == "a" else "a", theirs)):
        shrink(src, pair / f"{name}.jpg")
    write(d / "pair.json", {"ours": side, "against": rid, "at": now(), "n": seen["n"], "first": half["first"] if half else None})
    t = library.tax()
    print(f"""Give a fresh agent exactly this, and nothing about which is ours ({"second" if half else "first"} of two, sides swapped):

---
Two screens, by different teams: {pair / 'a.jpg'} and {pair / 'b.jpg'}. Open both at full size.
You are {brief['for']}: {t['audiences'][brief['for']]}
First, for each on its own: what is this, who is it for, what would you do next, what did your eye go to first?
Then: which is better made, A or B? Say what in the picture shows it. Judge the making, not the subject.
Then at most three faults in the weaker one, worst first: the region, what is wrong, the exact change. Say if either looks machine-made and what gives it away.
---

Then: ddr direct judged a|b|even --why "<its reasons>".""")
    return 0


def cmd_judged(a) -> int:
    d = home(a)
    pair = read(d / "pair.json")
    if not pair:
        print("no pair waiting: ddr direct judge first", file=sys.stderr)
        return 2
    won = "even" if a.winner == "even" else "ours" if a.winner == pair["ours"] else "theirs"
    if not pair.get("first"):
        write(d / "pair.json", {**pair, "first": {"won": won, "why": a.why, "ours": pair["ours"]}})
        print(f"Noted. Now the same pair the other way round, to a new agent: ddr direct judge --look {pair['n']}")
        return 0
    both = won if won == pair["first"]["won"] else "even"
    log = read(d / "judged.json", [])
    log.append({"at": now(), "against": pair["against"], "look": pair["n"], "won": both, "why": [pair["first"]["why"], a.why]})
    write(d / "judged.json", log)
    (d / "pair.json").unlink()
    print({"ours": "Ours won both ways, blind.", "even": "Even: the two orders disagree or it was close.", "theirs": f"{pair['against']} won both ways, blind."}[both]
          + f" Round {len(log)} of 3 at most; the best so far is look {best_look(log):02d}, and show the best, not the last."
          + ("" if both == "ours" else " Fix the faults both named, look again, and keep the change only if it is better.")
          + "\nThis clears out broken and generic work. It says nothing about whether the person will like it.")
    return 0


# ------------------------------------------------------------------ what they said
def cmd_said(a) -> int:
    d = home(a)
    brief, plan, seen, log = read(d / "brief.json"), read(d / "steal.json", {}), shown(d, a.look), read(d / "judged.json", [])
    if seen and not a.look and log and log[-1]["look"] == seen.get("n"):      # judged to the end, so it was the best one that was shown
        seen = shown(d, best_look(log)) or seen
    if not (brief and seen):
        print("needs a brief and a look, so the words are kept with their picture", file=sys.stderr)
        return 2
    today = dt.date.today().isoformat()
    rid = a.id or re.sub(r"[^a-z0-9]+", "-", f"own-{brief.get('brand') or Path(a.project).resolve().name}-{brief['kind']}-{today}".lower()).strip("-")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", rid):
        print(f"'{rid}' can't be an id: small letters, figures and hyphens", file=sys.stderr)
        return 2
    held = read(library.ref(rid) or Path("none"), {})
    if a.id and held and not (held.get("look") or rid.startswith("own-")):
        print(f"{rid} is somebody else's work, and this would paint our page over it. Vote on it in ddr library open, or leave --id out to keep these words with our page.", file=sys.stderr)
        return 2
    base, i = rid, 2
    while not a.id and (read(library.LIB / "refs" / f"{rid}.json") or {"look": seen.get("at")}).get("look") != seen.get("at"):
        rid, i = f"{base}-{i}", i + 1                      # another round is another picture: a rejected one is never painted over
    dst = library.LIB / "shots" / rid
    dst.mkdir(parents=True, exist_ok=True)
    for p in Path(seen["shots"]).glob("*.jpg"):
        shutil.copy2(p, dst / p.name)
    f = library.LIB / "refs" / f"{rid}.json"
    e = read(f) or {"id": rid, "name": f"Ours: {brief['kind']} for {brief['for']}, {today}", "url": seen["target"], "kinds": [brief["kind"]], "audiences": [brief["for"]],
                    "gives": sorted({x["gives"] for x in plan.get("donors", [])}) or ["structure"], "cover": "desktop.jpg", "steal": [], "added": today, "history": []}
    if e.get("yours"):
        e.setdefault("history", []).append(e["yours"])
    e["yours"] = {"verdict": a.verdict, "words": a.words, "date": today}
    e["grade"] = {"loved": "S", "liked": "A", "rejected": "B"}[a.verdict]
    e["why"] = a.why or f"Their words: {a.words}"
    e["better"] = plan.get("better") or "Keep what they named."
    e["basis"] = f"Said on {today}: '{a.words}'"
    e["from"], e["look"] = plan.get("donors", []), seen.get("at")
    write(f, e)
    print(f"With the picture from look {seen.get('n', '?')}; --look N if another round was shown.")
    print(f"{rid}: {a.verdict}, kept with its picture. It now comes up first for {brief['kind']}." if a.verdict != "rejected" else
          f"{rid}: kept as a warning for {brief['kind']}, with its picture. Not a rule for every brief.")
    if a.verdict != "rejected":
        print(f"Now name the moves that earned it, with values, in {f} (steal: move, how, shot), and run ddr library check {rid}.")
    return 0


# ------------------------------------------------------------------ ship
def cmd_skip(a) -> int:
    d, root = home(a), Path(a.project).resolve()
    files = sources(a.files) + [(Path(f) if os.path.isabs(f) else root / f).resolve() for f in a.files if not Path(f).exists() and not (root / f).exists()]      # gone on purpose counts too
    if not files:
        print("name the files it covers", file=sys.stderr)
        return 2
    was = read(d / "skip.json", {})
    write(d / "skip.json", {"at": now(), "why": a.why, "all": was.get("all", []) + [{"at": now(), "why": a.why, "files": [os.path.relpath(f, root) for f in files]}],
                            "inputs": {**was.get("inputs", {}), **{os.path.relpath(f, root): digest(f) if f.is_file() else 0 for f in files}}})
    print(f"skipped for {len(files)} file(s): {a.why}. Say so when you report.")
    return 0


def cmd_verify(a) -> int:
    """0 ready, 1 broken (the only one that stops a ship), 2 cannot tell, 3 not looked at as it is now."""
    d, root = home(a), Path(a.project).resolve()
    skip = read(d / "skip.json", {}).get("inputs", {})
    looks = {t: r for t, r in read(d / "looks.json", {}).items() if not t.startswith("/") or Path(t).is_file()}      # a page that is gone can't ship
    name = lambda f: os.path.relpath(f.resolve(), root)                                                            # noqa: E731
    held = {}

    def now_(n):                                           # each file is read once, however many pages use it
        if n not in held:
            held[n] = digest(root / n) if (root / n).is_file() else None
        return held[n]
    files = [root / f if not os.path.isabs(f) else Path(f) for f in a.files or []]
    covers = lambda f: [t for t, r in looks.items() if f in r["inputs"]]                                           # noqa: E731
    files = [name(f) for f in files if (f.is_file() or covers(name(f))) and f.suffix.lower() in DESIGN | ASSETS]   # a file that is gone still counts where a page was seen with it
    files = [f for f in files if skip.get(f) != (now_(f) or 0)]
    if a.files and not files:
        print("ready: nothing here needs a look")
        return 0
    wanted, order = {t for f in files for t in covers(f)} if a.files else set(), list(looks)
    fresh = {t for t in wanted if all(was == now_(f) or skip.get(f) == (now_(f) or 0) for f, was in looks[t]["inputs"].items())}
    again = lambda t: address(t) and any(address(x) == address(t) and x in fresh for x in order[order.index(t) + 1:])      # noqa: E731  the same page, seen since at another port
    count = {t for t in wanted if t in fresh or looks[t]["stop"] and not again(t)}
    used = {} if a.files else looks
    for f in files if a.files else []:                     # every page that uses it: seen as it is now, or left broken; else the last one that was looked at
        mine = covers(f)
        used.update({t: looks[t] for t in [t for t in mine if t in count] or mine[-1:]})
    never = [f for f in files if not covers(f)]
    stale = [f for r in used.values() for f, was in r["inputs"].items() if was != now_(f) and skip.get(f) != (now_(f) or 0)]
    bad = [x for r in used.values() for x in r["stop"] if GAP not in x]
    gap = [x for r in used.values() for x in [*r.get("gap", []), *(y for y in r["stop"] if GAP in y)]]
    if bad:
        print(f"{len(bad)} broken when it was last looked at" + (", and changed since: " + ", ".join(sorted(set(stale))[:8]) + ". If that fixed it, look again (ddr direct look)" if stale else "")
              + ":\n" + "\n".join("  " + x for x in bad[:12]))
        return 1
    if never or not used:
        print("not looked at yet" + (": " + ", ".join(never[:8]) if never else "") + f". From {root}:\n  ddr direct look --file <page> | --url <running page> --src <what ships>")
        return 3
    if stale:
        print("changed since the last look: " + ", ".join(sorted(set(stale))[:8]) + "\n  look again (ddr direct look), naming them with --src")
        return 3
    if gap:
        print("not all of it was seen: " + "; ".join(gap[:6]) + "\n  look again (ddr direct look)")
        return 3
    blind = [t for t, r in used.items() if not r["inputs"]]
    if blind:
        print(f"cannot tell: the look at {', '.join(blind[:4])} named no files, so nothing says whether it has changed. Look again with --src <the folder that ships>.")
        return 2
    print(f"ready: looked at {max(r['at'] for r in used.values())}, nothing broken")
    return 0


def cmd_status(a) -> int:
    d = home(a)
    for name in ("brief", "steal", "look", "judged"):
        x = read(d / f"{name}.json")
        if name == "look" and x:
            x = {k: x[k] for k in ("at", "target", "stop")} | {"tells": [t["id"] for t in x["tells"]]}
        print(f"{name}: {json.dumps(x, ensure_ascii=False) if x else 'not yet'}")
    return 0


def main(argv=None) -> int:
    library.utf8()
    ap = argparse.ArgumentParser(prog="ddr direct", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".", help="the folder that holds the work")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start")
    p.add_argument("--kind", required=True)
    p.add_argument("--for", dest="audience", required=True)
    p.add_argument("--ask", required=True)
    p.add_argument("--brand")
    p.add_argument("--keep", action="append")
    p.add_argument("--seed", type=int)
    p = sub.add_parser("steal")
    p.add_argument("donors", nargs="+")
    p.add_argument("--better", default="", help="how ours beats them")
    p.add_argument("--says", default="", help="the first screen, in a sentence")
    p = sub.add_parser("look")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--file")
    g.add_argument("--url")
    p.add_argument("--src", nargs="*")
    p.add_argument("--open", action="append", help="a state that only shows in use: '<css> >> <css> >> key:Enter', once for each")
    p.add_argument("--before", action="store_true")
    p.add_argument("--was", help="the page this one replaces, as it was given to --before")
    p.add_argument("--viewports", default=VIEWS)
    p.add_argument("--wait", type=int, default=1200, help="ms for an opening animation to finish before the first picture")
    p.add_argument("--storage-state")
    p = sub.add_parser("judge")
    p.add_argument("--against")
    p.add_argument("--look", type=int, help="which round, when it isn't the newest")
    p = sub.add_parser("judged")
    p.add_argument("winner", choices=("a", "b", "even"))
    p.add_argument("--why", required=True)
    p = sub.add_parser("said")
    p.add_argument("verdict", choices=library.VERDICTS)
    p.add_argument("words")
    p.add_argument("--why")
    p.add_argument("--id")
    p.add_argument("--look", type=int, help="the round that was shown, when it isn't the best or the newest")
    p = sub.add_parser("skip")
    p.add_argument("--why", required=True)
    p.add_argument("--files", nargs="+", required=True)
    p = sub.add_parser("verify")
    p.add_argument("--files", nargs="*")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    return globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    sys.exit(main())
