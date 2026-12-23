# Art direction: pictures that look made, not generated

Blender works when it is directed and fails when it stands in for a photographer and an art
director. Flat vector concepts, blank packs, invented brands and stock montages all read as
generated. The tool is rarely the problem on its own. The direction is. To find a tool for the
job: `ddr sources search "<what you need>"`.

## What to reach for first

1. **Real photographs of the real thing**: the customer's own products, phone photos of real
   packaging, a physical shoot. Get permission for anything that isn't yours.
2. **Real archive images** given a print finish: public-domain photographs, paintings, labels,
   ephemera (MADE.md).
3. **Renders with real materials and a photographer's light**: Blender with scanned textures, a
   lighting plan and the realism checklist below, or image-to-3D (Trellis 2, Hunyuan3D v3) re-lit
   in Blender. Never the raw model.
4. **Generated stills at the top of their ability**: Krea v3 and Seedream 5.5 read most
   photographed in one side-by-side test (November 2026); briefed as a shot row, four or more seeds, retouched, real type
   composited. Best for plates (grounds, textures, places) with a real or rendered product on top.
5. **Generated motion** only from a still that has been approved: Kling v4 image-to-video for a 3 to 5
   second slow move (faithful to labels), type as an HTML overlay. It can carry a quiet loop, not a
   brand film.

Never: flat or animated vector "concepts" standing in for pictures, a product floating in a gradient
void, invented brands where real ones exist, free stock clips of offices and warehouses.

## What expensive pictures share

From looking at still-life and product photographers' own sites (Sam Hofman, Thomas Albdorf,
Sinziana Velicescu, Maurizio Di Iorio):

1. **One light you can point at**, its shadow falling the other way. Never an even glow.
2. **Hard or soft chosen per surface**: strip lights on chrome and glass, one big soft source on
   matte, daylight for objects in the street.
3. **Two opposed hues**, key and accent (magenta and cobalt, red and gold). Not a rainbow.
4. **A real ground**: a flat named colour with the shadow cast on it, or a real place.
5. **Imperfection kept**: a fold, a petal, tape on concrete, dust, grain.
6. **A decided crop**: something runs off the frame; the subject is not dead centre.
7. **Depth stated**: all sharp (f/8 to f/11) or one plane sharp. Mid-blur everywhere is the tell.

## Brief every picture as a shot

Write the shot before making anything, and show a full-size still before any batch,
animation or render farm. One row per frame:

```
Shot | Purpose on the page | Subject and angle | Frame (ratio, crop) | Lens mm + aperture | Camera height, tilt
Light (setup) | Ground | Props (three at most, one slightly wrong) | Key hue, accent hue, grade
What is sharp | Grain, dust, motion | Do not (floating, gradient void, glow, invented label)
```

Lighting plan, one block per setup: key (type, size, distance, clock position, height, colour),
fill or bounce and ratio (4:1 contrasty, 2:1 soft), rim for glass and metal edges, flags and
negative fill, background light, shadow direction and hardness, and the reference it copies from.

Lens vocabulary: packshot 85 to 105 mm from 1.5 m, environmental 35 or 50 mm, macro only for
detail. Aperture f/8 to f/11 for a packshot, f/2.8 to f/4 for a one-plane hero.

## Realism checklist (renders and generated images)

Run it at a 100 per cent crop, beside a real photograph of the same kind of thing.

1. **One light story**: a Poly Haven HDRI chosen for the story plus one key; for a generator,
   name one hard light and its direction.
2. **Colour pipeline**: AgX in Blender; grade and grain in post, never in the prompt.
3. **Camera like a photographer**: 50 to 135 mm, f/2.8 to f/5.6, focus set, slight tilt,
   off-centre, something cut by the frame.
4. **Real materials**: scanned textures (ambientCG, Poly Haven), roughness broken by smudges,
   bevels of 0.2 to 1 mm at real scale, objects at real size in metres.
5. **Imperfection**: dust, fingerprints, creases, a lopsided row, wear at contact edges.
6. **Context**: a contact shadow, a believable surface, a soft background layer.
7. **Text**: exact words in quotes, or none; small print replaced by real type in post or HTML.
   Generators invent brand names unless given the exact label words.
8. **Consistency**: an inserted element matches the scene's focus, grain, tone and gamut.
9. **No fake analogue**: no printed film-stock names, rebates or borders from a model.
10. **Restraint**: one subject.
11. **Pick from several**: four seeds and a contact sheet beat perfecting the first.
12. **Check the back and the edges**: orphaned parts, hands, text, the underside of 3D objects.

## Image treatments that read as made

Dither (Atkinson reads as letterpress), halftone in two inks with slight
misregistration, duotone in the brand's inks, risograph grain from real scans, cut-out collage of
real photographs, a hand-drawn mark traced with potrace. Recipes in MADE.md. A finish is not a concept: halftone on a weak picture is still a weak picture.

## Sourcing real pictures

Open archives with APIs that worked in November 2026: The Met (`/v1.1/search`; `/v1/search` was retired
on 1 Oct 2026; check `isPublicDomain` per object), Smithsonian Open Access (CC0 filter), the
Rijksmuseum linked-art API, Wellcome (`locations.license=pdm`), Europeana (public-domain rights
filter), Openverse and Wikimedia Commons (licence per file). Write the object id, licence and
source URL to a `credits.json` beside every image. Paid stock worth it for art-directed sets: Death
to Stock ($20 a month; extended licence $179 an image). Unsplash and Pexels read as stock: never a
hero. A real brand's logo or product photograph is theirs; use it only with permission.
