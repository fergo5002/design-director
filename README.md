# design-director

Design skill for coding agents: Claude Code, Codex, Cursor, Gemini CLI.

Left alone, every model makes the same page. This one makes your agent look at great work first, take
specific moves with their real values, fit them to whoever is going to read the page, and then check
its own work beside the original.

![Twelve of the working pieces that ship with it](docs/pieces.jpg)

```bash
ddr direct start --kind landing --for brand-founder --ask "a front page for a bakery supplier"
```

That prints who is looking and what they want to know, one page on how the best do that kind of thing, and
six pieces of real work to steal from, dealt so your pages don't all come out alike. Then:

| Step | Command |
|---|---|
| See them at full size, on your own machine | `ddr library pictures --for brand-founder --kind landing` |
| Say what you're taking, and how yours will be better | `ddr direct steal "<id>:<gives>:<the move and its values>" ... --better "..." --says "..."` |
| Build, then see it beside what you stole from | `ddr direct look --file page.html` |
| Ask a fresh agent, blind, which is better | `ddr direct judge` |
| Keep what the person said, so the next one starts from it | `ddr direct said liked "their words"` |

Only broken things stop it: cut-off words, overlaps, unreadable text, sideways scroll, missing pictures,
script errors. Taste is advice.

## What's in it

- **279 pieces of great work, ranked**, from bank apps and packaging to 1930s maps and games. Each says who it is
  for, when to use it, who it would put off, the moves worth taking with their measured sizes, colours and
  timings, and what you can rebuild. `ddr library open` shows them in a browser, where you can vote.
- **23 working pieces** rebuilt from them, one HTML file each: a slider whose answer is the headline, a ruler you
  drag, a table for money, a Cmd K window, charts, a small platform game. `ddr library parts` lists them.
- **Eleven readers and ten one-page playbooks**: what a founder, an investor or someone at a desk all day looks for
  first, and how the best make a site, an app, a deck, a document or a game for them.
- **Everything from before**: guides to type, colour, UX and evidence, design domains with a confidence score, 936
  verified sources, and the `ddr` tools for linting, measuring and screenshots.

No pictures of other people's work are in this repo. The entries hold links and measurements, and the tool takes the
pictures on your machine. Take the move, never the logo, the words or the images.

## Install

You need git and Python 3.9+. Node 18+ takes the pictures, and most of this is about looking, so install it too.
ImageMagick is optional: with it, pictures come side by side on one sheet, and each control is shown at rest,
hovered, pressed and focused.

```bash
git clone https://github.com/fergo5002/design-director ~/design-director
cd ~/design-director
python3 tools/ddr.py install                 # Claude Code, Codex and ~/.agents
npm install && npx playwright install chromium   # takes the pictures
ddr doctor
```

`install` does four things, and `ddr uninstall` undoes exactly those four:

1. Symlinks the skills into `~/.claude/skills`, `~/.codex/skills` and `~/.agents/skills`.
   It never overwrites a skill you already have; use `--prefix` if a name clashes.
   Symlinks mean `git pull` updates everything (where symlinks are unavailable it
   copies, and running `install` again refreshes the copies).
2. Adds a short, fenced routing block to `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`
   telling the agent to load design-director for design work. Skills on their own
   trigger unreliably, and this is the difference between the skill being installed
   and being used. Skip it with `--no-routing`.
3. Puts a `ddr` command in `~/.local/bin`.
4. Creates `~/.design-director/domains`, where the agent's expertise accumulates
   (set `DDR_HOME` to keep it somewhere else, a synced folder for instance).

`ddr doctor` then checks all of it, and lists anything that competes: other design
skills, and lines in your own instruction files that set design defaults ("always use
Inter", a fixed palette for everything). Those are the usual reason an agent ignores a
design skill. Keep the specific ones; delete the generic ones.

Cursor and Gemini CLI read per-project files, so run this in each project you use them in:

```bash
ddr install --agent cursor,gemini --project ~/code/my-app
```

**Claude Code plugin**, if you prefer:

```
/plugin marketplace add fergo5002/design-director
/plugin install design-director@design-director
```

(The plugin gives you the skills. Clone the repo too if you want the `ddr` tools.)

Then, in any project:

```bash
ddr init        # creates .design/ with your house taste, a reference ledger and lint config
```

## Expertise by domain

```bash
ddr domain match "a booking site for self-catering cottages near Dublin"
#  Sector   independent-stays   confidence  76/100 strong   (matched: self catering, cottage)
#  Pattern  onboarding ...
ddr domain brief independent-stays     # dossier, best exemplars and their takes, counter-examples, ledger
ddr domain status independent-stays    # the score, every part of it, and what would raise it
```

A domain is a folder: a dossier (who it is for, what the best do, the conventions to
keep and to break, the category's slop, its visual language), a reference library
where every entry records how it was seen and when, and a ledger of what shipped and
how it was judged. Confidence comes from that evidence and decays with a one-year
half-life, so stale expertise stops counting. A search result counts for a quarter of
a visit; a screenshot the agent actually looked at counts for more; a walked flow most.
Until three real references have been looked at the score cannot pass 25, and until
the category's slop is written down it cannot pass 60.

The agent creates domains as briefs need them, relates the ones that inform each other,
merges two that turn out to be one, and retires references that have dated (they stay
in a graveyard so they are never quietly re-added). `ddr domain audit --online` finds
stale, weak, dead, moved and contradictory entries and overlapping domains.

The repo ships starter domains in `domains/`, researched with the same loop. Writing to
one gives you your own layer on top of it: your references, retirements, notes and ledger
live in your home, and the starter's research is read live underneath, so `git pull`
keeps improving it without ever overwriting your judgement. `ddr domain resolve` closes a
rejection once it has produced a rule, and `ddr domain edit` changes a domain's keywords.

## What you get

**Skills** (in `skills/`, read by your agent automatically once installed)

| Skill | What it does |
|---|---|
| `design-director` | The lead. Works out who is looking, deals great work to steal from, has you name the moves and beat them, then looks at yours beside the original. |
| `design-research` | The expertise loop: maps the best work in a category, looks at it properly, tears it down, hunts the category's slop, writes the dossier, retires what has dated, and re-scores until the agent has earned the right to design. |
| `design-review` | Lint, render, measure, then one fresh critic: a cold read of the first screen before it sees the ask, the ask checked in the asker's words, defects worst first, no scores. Must-fixes close on evidence. |
| `design-taste` | Logs praise, rejections, what shipped and process errors, so the next piece starts from them. |

**Guides** (in `skills/design-director/`): `SLOP.md` (five tests that separate generated
slop from a real design language), `UX.md` (how a screen works: the NN/g, WCAG 2.2 and
GOV.UK canon with pattern pages an agent can fetch), `UI.md` (how it looks: hierarchy,
spacing, depth, components and motion numbers from Refactoring UI, Apple HIG and Practical
Typography), `TYPE.md`, `COLOUR.md`, `CRAFT.md`
(spacing, motion, interaction), `DASHBOARDS.md`, `EVIDENCE.md` (making sure the page
tells the truth), `SPECIMENS.md` (nine torn-down reference sites and the technique
each one is the best example of), `RESEARCH.md`, and `CHECKLIST.md`, the gate.

**The catalogue** (`library/`, browsable as [`library/SOURCES.md`](library/SOURCES.md)):
reference galleries, product-UI libraries like Mobbin and Refero, award sites, type
foundries, free fonts, colour, imagery, studios, critique, newsletters, component
registries, motion, 3D and chart libraries, testing tools, MCP servers, agent skills
and AI design tools. Every entry records cost, how an agent can get at it (MCP, API,
RSS, or "browse only, no scraping"), a 1 to 5 signal score, what to take, what to
avoid, and how it was verified.

**The toolkit** (`ddr`, standard-library Python):

| Command | What it does |
|---|---|
| `ddr direct start/steal/look/judge/said` | The seven steps in the skill: the reader, the hand, the moves, the check, the verdict. |
| `ddr library best/find/show/pictures/open/parts` | The ranked library and the working pieces, by reader and by kind. Your votes and additions live in `~/.design-director/steal`, on top of what ships. |
| `ddr domain match "<brief>"` | Which domains a brief falls in and how much the agent knows about each. |
| `ddr domain brief/status/plan` | The dossier and best references; the score and its gaps; what the stakes need. |
| `ddr domain new/edit/ref/relate/merge/resolve/audit` | Build, curate and share the expertise. |
| `ddr taste brief` | What was rejected, what landed, what is **saturated**, and three directions to make. |
| `ddr taste win/miss/shipped/error` | Log outcomes as they happen; `--domain <slug>` also feeds that domain's experience. |
| `ddr sources search "<need>" -v` | Search the catalogue. `--kind mcp`, `--category product-ui`, `--min-signal 4`. |
| `ddr sources shuffle -n 3` | A random high-signal draw across disciplines, for a direction that is not your default. |
| `ddr lint src/` | Catches default fonts, purple-blue gradients, eyebrows, emoji icons, generated copy, removed focus rings, blocked zoom, default form controls, motion without a reduced-motion path. |
| `ddr shots <url> --full` | Playwright at desktop, phone and 320px, with and without reduced motion: screenshots, sideways scroll with culprits, small tap targets, fonts that fell back, axe violations, word load. |
| `ddr ux --file <page>` or `--url <url>` | The UX rules a script can count, at a phone and a desktop size: unlabelled fields, wrong input types and autofill, vague buttons, clickable divs, small targets, sideways scroll or cut-off content, misaligned numbers, pre-ticked consent. |
| `ddr teardown <url> --into <domain>` | Look at a reference like a designer and measure what a designer would guess: folds, full page, scroll frames, faces and sizes by text set, palette by painted area, radii, spacing, motion, stack, calls to action, slop tells. `--walk "Book now>Dates"` clicks through a journey and never submits. |
| `ddr sheet --domain <slug> --with yours.png` | Your work beside the category's best exemplars, same width, one image. |
| `ddr history <url>` | Wayback captures by year, to see how old a look really is and how a reference changed. |
| `ddr palette ramp/check/blend` | Perceptually even OKLCH ramps and measured contrast, including over tints. |
| `ddr fonts` | Download, subset and inline a webfont for sandboxed pages. |
| `ddr mcp` | Recommended MCP servers by tier, with setup for Claude Code, Codex and Cursor. |
| `ddr radar` | What changed in the tools you depend on, dead links, and new design MCPs and skills to look at. |
| `ddr eval run --arm old=<dir> --arm new=<dir>` | Run two versions of a skill headless on the same real briefs and grade outputs and transcripts with counted checks, no taste judge. `ddr eval sheet` puts the arms side by side for a person. See [docs/evals.md](docs/evals.md). |
| `ddr doctor` / `ddr uninstall` | Check the install and what competes with it; remove exactly what install added. |

## Taste without a house style

Most "learn my taste" setups converge: whatever got praised once gets made forever.
The ledger counts what you praise **and what you ship**, lets old weight decay (half
every 120 days), and flags any tag holding more than 30% of recent work as saturated.
The brief then asks for three directions: one may reuse proven moves, one must avoid
every saturated tag, and one starts from a random draw from the catalogue. Praise makes
a move available. It never makes it mandatory.

Rejections need a reason, and the skill asks for the rule that allowed the mistake to
be edited. Process errors are logged with how far the diagnosis actually got
(guessed, observed, reproduced, isolated, explained, fixed), so a guess is never
written up as a cause.

## Connectors and MCP servers

`ddr mcp` prints the recommended set. In short:

- **Research** (`ddr mcp --research`): Exa for search by description, Brave Search for local businesses and images, Tavily, Firecrawl's branding extraction, Mobbin and Refero for real product screens, and Playwright or Chrome DevTools for looking
- **Core** (free, worth having on every machine): Playwright MCP, Chrome DevTools MCP, Context7, shadcn MCP and registries
- **Recommended** (free or freemium, big gains for most work): Exa MCP, Figma MCP, 21st.dev Magic MCP, Firecrawl MCP, Storybook MCP addon, Excalidraw MCP App
- **Optional** (paid or specialist): Mobbin MCP, Refero MCP and refero-design skill, Framer MCP, Webflow MCP, Penpot MCP, Paper MCP, Canva MCP, Adobe for creativity, fal MCP, Recraft MCP, Untitled UI MCP, Argos MCP, MCP for Blender, Brave Search MCP, Tavily MCP

Each one is in the catalogue with cost, auth, maintenance state and security notes.
`ddr mcp --tier core --agent claude --apply` adds the core set to Claude Code; for
Codex and Cursor it prints the config blocks to paste.

## Staying current

A GitHub Action runs `ddr radar` every Monday and opens an issue: releases and feed
changes in the libraries and sites the catalogue watches, dead links, entries not
re-verified in six months, and new design-related MCP servers and skills from GitHub
and the official MCP registry. Leads are never added automatically; someone verifies
each one and adds it with `ddr sources add`. Run `ddr radar` locally any time.

## Contributing

Sources, lessons, rules and tools are all welcome. The bar is in
[CONTRIBUTING.md](CONTRIBUTING.md): you visited it, the signal is honest, the take is
specific. Every change goes through a reviewed pull request.

## Licence

MIT for everything in this repo except the fonts in `skills/design-director/kit`, which are under the SIL Open Font
License (see `OFL.txt` there). Sources in the catalogue are links, each under its
own terms; the catalogue records licences for code, fonts and assets, and marks sites
whose terms forbid scraping.
