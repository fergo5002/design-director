# Phone, tablet and big screen

`ddr direct look` already photographs a laptop, a tablet and a phone and finds what is cut, crowded or off the side. This is for what it can't judge.

## What goes wrong

- **A big screen left small.** A narrow strip of small text in the middle of a monitor. Give it more columns or larger type.
- **Having to scroll one step.** An onboarding step or a login should sit whole in one frame. Use `svh`, not `vh`.
- **A squeezed desktop on a phone.** One text size, a live caption, an ornament, a map and two screens of badges. Decide what a phone reader needs and cut the rest.
- **Heavy 3D on a phone.** A still, something lighter, or nothing.
- **A heavy or jumpy page.** It eats memory, and weaker computers can't run it.

## Look at more sizes only when the page needs them

| It is | Add |
|--|--|
| A tool people use at a desk | `ddr direct look --viewports monitor-1920x1080,mac-1512x820`, and `monitor-2560x1440` if it holds a canvas |
| A step that must fit without scrolling | `small-320x568` and `phone-landscape-844x390` |
| A page with a canvas, video or blur | one real load and one window drag in a real browser: nothing jumps or vanishes |
| Something that will be opened on a phone | Reduce Motion, so the finished state has to be good by itself |
