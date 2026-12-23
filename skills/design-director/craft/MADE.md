# Made, not generated

Blender gives good results because a real tool with its own renderer does the making and the agent only directs it. This guide is the same move for the rest of design: when an element would otherwise be CSS you invented (a gradient blob, a glass card, an icon set, a default sans, a stock-looking photo), make it from a real input with a real tool. All of these are free and run from the command line. Install the ones you need.

Use it for the one or two elements that carry the page, not everywhere. The donors and the brand notes still decide what the page is.

## What to reach for

| The element | Make it with | Why it reads as made |
|---|---|---|
| Hero or section image | a real photograph or public-domain artwork, finished with `magick` or `gmic` (halftone, duotone to the brand's two inks, grain, slight plate misregistration) | the source is real and the finish is a print process, not a filter preset |
| Background and surface | scanned paper or material from ambientCG or Poly Haven (both CC0), or a detail of a public-domain painting | real fibre and light, not noise |
| Arrows, underlines, marks, small icons | drawn on paper, photographed (`imagesnap` on a Mac, or a phone), traced (`potrace` for ink, `vtracer` for colour), tidied with `inkscape --actions` | a hand made the line |
| Diagrams with character | `vpype` on an SVG (plotter-style line work) | a pen-like line with real ordering, not a perfect stroke |
| Anything typeset: a statement, a term sheet, a one-pager, a pricing table | `typst` (justified, hyphenated, old-style figures, real small caps), placed as an image or PDF | a typesetter's rules, not a browser's |
| Headline and numeral faces | a face with character from a foundry whose licence allows it, subset with `pyftsubset` | not the default sans |
| Palette | pulled from one real painting or photograph with `pylette`, moved into OKLCH and stepped evenly (`uv run --with coloraide`) | colours that already sat together in the world |
| Objects, products, scenes | Blender, directed as ART-DIRECTION.md says | a real renderer with real light |

## Recipes

Halftone in two inks with grain (tested on Met object 199352). `-type TrueColor` matters: without it a
grey source stays grey and the inks never land.

```bash
magick photo.jpg -colorspace Gray -ordered-dither h6x6a -colorspace sRGB dots.png
magick dots.png -type TrueColor +level-colors "<ink>","<paper>" duo.png
magick duo.png \( +clone -fill gray50 -colorize 100 -attenuate 0.4 +noise Gaussian -blur 0x0.6 \) -compose Overlay -composite grain.png
```

Work from the full-size `primaryImage` and dither at the size it will be shown, or the dots turn to mush when scaled.

Real imagery, public domain, no key (The Met; worked in November 2026). Search is on `v1.1`, objects on `v1`. The search's
`isPublicDomain=true` still returned an object that was not, so check the field on each object and keep its ID and
credit line beside the file:

```bash
curl -s "https://collectionapi.metmuseum.org/public/collection/v1.1/search?hasImages=true&isPublicDomain=true&q=merchant" | jq '.objectIDs[:12]'
curl -s "https://collectionapi.metmuseum.org/public/collection/v1/objects/<id>" | jq '{title,isPublicDomain,primaryImage,creditLine}'
```

A hand-drawn mark (`-lat` hollowed thick strokes, so blur and use a global threshold instead; the camera line is untested):

```bash
imagesnap -w 1 sketch.jpg
magick sketch.jpg -colorspace Gray -blur 0x1 -threshold 55% sketch.pbm
potrace -s sketch.pbm -o mark.svg -t 20 -a 1.2 -O 0.4
```

Typeset block: write a `.typ` file with `#set par(justify: true)`, `#set text(features: ("onum",))` and `#smallcaps[...]`, then `typst compile --format png --ppi 200 doc.typ page.png` (and `doc.pdf` for print). Don't convert the PDF with `magick` unless Ghostscript is installed: it fails without it. Look at the page before using it.

Font subset: read the licence file first, then `pyftsubset Font.otf --unicodes=U+0020-007E --flavor=woff2 --output-file=font.woff2`, and record the licence in the repo.

## Rules that go with it

- Licence before use, every time. CC0 (ambientCG, Poly Haven), public domain (The Met where `isPublicDomain` is true) and a foundry's written commercial licence are fine. Unsplash and Pexels need credit and hotlinking, so prefer the archives. Fontshare's EULA restricts self-hosting: read it. Never ship a third-party LUT or texture pack with no licence.
- A real brand's logo or product photograph is theirs. Use it only with permission, and as its brand guidelines allow.
- Keep the source and the command beside the output (`.design/made/<name>/`), so the element can be remade at another size.
- A finish is not a concept. Halftone on a weak image is still a weak image. Decide what the image says first.

## Not worth it

Cavalry and Affinity are free but cannot be driven without their window open. Rive's free exports carry a splash screen. TouchDesigner's free licence is non-commercial. Rough.js reads as a whiteboard app. The Krita, GIMP, Inkscape and Photopea MCP servers are wrappers over tools the shell already drives.
