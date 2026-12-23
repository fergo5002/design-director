**Start from a good working part, then make it your own.** shadcn/ui, Base UI, Radix and 21st.dev are free and get the behaviour right: focus, keyboard, screen readers. Their looks are the most copied in the world, so the look comes from a measured donor, never the defaults.

- `kit/` in this skill is a working set, built from measured donors: `index.html` runs it, and the first block of `kit.css` turns it into another brand. Lift a part from it, then steal something better for the one that matters.
- Take every state with its numbers: rest, hover, pressed, focus, disabled, waiting, wrong, done. Measure them in the browser, on the live donor.
- **Button.** One main one a view. Height 36 to 40 in a tool, 48 to 56 for a customer. The label is a verb and its thing. Pressing it moves it. No gradient, no glow, no arrow by habit. Optical padding: a little less on the icon's side.
- **Table.** See the ops playbook. The table is the design, not the box round it.
- **Field.** The label stays put, the hint sits under it, the border is dark enough to find, the error says what to do.
- **Menu, select, dialog.** Grows from what opened it in 120 to 200ms, leaves faster than it came. Escape closes it and focus goes home.
- **Toast.** Says what happened and offers undo. Never for something they must read.
- **Status.** A word first. A tick or a clock helps. A dot on its own, or one that pulses, doesn't.
- **Stat.** The figure, what it's against, and one tiny drawing chosen for that figure. Not four of the same.
- Corners inside corners: the inner radius is the outer one less the gap.
- Build it once in the project's own kit and use it everywhere.
