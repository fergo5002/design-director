---
name: design-director
description: Use for any design work that changes what a person sees - landing pages and websites, product screens, dashboards and admin tools, tables, buttons and other parts, HTML explainers, records and partner documents, decks, brand and logos, motion, game interfaces, emails, and phone or big-screen fit. It works out who the thing is for, deals the best work of that kind with its measured values, has you steal named moves and beat them, then judges the result beside the originals. Invoke before writing markup, choosing a colour, picking a font or briefing a render. Not for behaviour-only changes nobody can see.
---

# Design Director

**Steal the best, fit it to the reader, make it better.** Left alone, every model makes the same page from memory. So look at great work, take specific moves with their real values, and answer to it.

D is `ddr direct` and the library is `ddr library`. Run both from the work's folder. Without `ddr` installed, use `python3 <repo>/tools/ddr.py` (`<repo>` is two folders above this skill's real one).

**How much of this to do.** Match it to the job. Extra steps on a small one cost time and don't make it better.

| The job | Do |
|--|--|
| A small edit to something settled | Make it, `look`, done |
| Another page or part in a look that already exists | Open the live thing, copy its shell, take one or two moves from the hand, build, `look` |
| A new look, or a customer's or investor's first sight | All of it |

**1. Who and what.** Who is this for, what question do they open it with, and what kind of thing is it? A customer, an investor and someone at their desk all day need three different designs of the same facts. Work it out from the request, the brand and the live product. Ask only if a wrong guess would waste the job.

```bash
ddr direct start --kind landing --for brand-founder --ask "<their words>"     # plain words work: dashboard, founder, slides
```

It prints two pages: the reader, a playbook, a hand of six donors dealt from the library, and working pieces you can lift. `ddr library show <id>` has a donor's values and who it suits. The best in order: `ddr library best --for operator --kind table`. If a page already exists, open the live one first and run `ddr direct look --before --url <url>`: keep what works, list what it holds, and ignore its old faults.

**2. Look.** Entries, measurements and links are shipped, pictures of other companies' work are not. Photograph the best entries on this machine (needs Node and Playwright):

```bash
ddr library pictures --for brand-founder --kind landing
```

Then open two or three at full size with your image tool. This is the step that makes the difference: design from pictures you've opened, with their real numbers, not from a description. If the hand is weak, deal again, search the library, or find better work and add it.

**3. The idea.** One line, yours, from the subject itself: what could only this company, this number or this story say, show or let you do? Donors give you the how, never the what, so if the line is only a list of their moves you don't have it yet. Test: swap in another company's name, and if the page still works, think again. Then carry it, don't repeat it: every screen down the page tells them something new, and a picture that has made its point stops. The kit's ready-made pieces are for an idea that needs them. They aren't one.

**4. Steal.** Only what serves the idea: one or two moves taken properly beat four that each add a gadget. Look outside the category as well as in it.

```bash
ddr direct steal "airbnb-host-estimate:copy:the answer is the 60px headline before any input, mine at 64px" \
  "starface:colour:each product owns one flat field in a 3 column grid, mine in 4 pack colours" \
  --better "theirs guesses, mine starts from the visitor's own number" --says "what you get, and what it costs"
```

Copy closely, then change it for your reader until it's better at the job than the original. Take the move, never the logo, the words or the pictures.

**5. Build.** Real material first: list the photographs, logos, figures and copy you really have, and get what's missing. Then finish the first screen and the hardest part before the rest. New look: up to three versions that differ in idea, made by agents who can't see each other. Settled look: one really good one.

**6. Look again.** `ddr direct look --file page.html`, or `--url <page> --src <the folder that ships>`. It photographs laptop and phone beside the donors and lists what is broken. Add `--open "<css> >> <css>"` for each menu, dialog, opened row or toast. Use it as the reader would, with the worst real data in it. Take away before you add: any bar, tally, tile, filter, tag or second colour nobody would miss goes first. Then fix the weakest thing, up to three rounds, and keep the best round, not the last.

**7. Judge,** when it's a first sight or you can't choose between rounds. `ddr direct judge` prints a blind pair for a fresh agent, asked both ways round. It clears out broken and generic work. It can't tell you whether they'll like it.

**8. Show it early.** Two finished screens before anything is multiplied. Then `ddr direct said loved|liked|rejected "<their exact words>"`, praise as carefully as complaint. If they say busy, dated, boilerplate or slop, change the idea, not the polish.

**Only broken things stop a ship:** cut-off words, overlaps, text you can't read, sideways scroll, missing pictures, script errors. The rest is advice, and what the person you're working for wants now beats it. Never mislead a reader or invent a fact.

## Standing words
The reader's own spelling, plain words. No small capitals above headings, no line explaining a screen, no introduction, and no note about the page itself (version, date, who asked). A fact the reader needs, like "not open yet", is content and goes where they'd ask it.

## Other skills
- **design-research**: you don't know the category well. `ddr domain match "<the brief>"` still says how much is known.
- **design-review**: before you call anything big or public done.
- **design-taste**: someone reacts to a design, it ships, or the process goes wrong.

## Where things are
| | |
|--|--|
| Readers, and how the best do each kind | `AUDIENCES.md`, `playbooks/` |
| The library | `ddr library best, deal, find, show, add, stats` |
| Working buttons, table, fields, menu, dialog, toast | `kit/index.html`, with `kit.css` and `kit.js` |
| Working pieces rebuilt from the best work | `ddr library parts`, files in `kit/parts/` |
| Signs a machine made it | `SLOP.md` |
| Flows and forms; interface detail; dashboards and charts | `UX.md`, `UI.md`, `DASHBOARDS.md` |
| Type, colour, layout and motion | `TYPE.md`, `COLOUR.md`, `CRAFT.md` |
| Pictures, handmade things, screen fit | `craft/ART-DIRECTION.md`, `craft/MADE.md`, `craft/SCREEN-FIT.md` |
| Claims on the page, and about your own work | `EVIDENCE.md`, `CLAIMS.md` |
| Teardowns; new brands; things that have gone wrong before | `SPECIMENS.md`, `RESEARCH.md`, `CHECKLIST.md` |
| Brand notes | `.design/` in the project, or `~/.design-director/brands/<name>/` |
