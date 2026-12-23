# Phone, tablet and big-screen fit (every web surface)

A page is done when it reads well on a phone with Reduce Motion on, on a 1512 by 820 laptop and on
a big monitor, not merely when it fits.

## What goes wrong

- **A big screen left small.** A narrow strip of small text in the middle of a monitor, hard to
  read and mostly blank. A dashboard should fill the page and adapt to the screen.
- **Having to scroll one step.** An onboarding step or a login should sit whole in one frame.
- **A squeezed desktop on a phone.** One text size, plus a live caption, a 3D ornament, a drawn map
  and two screens of badges. The fix is a phone edition.
- **Heavy 3D on a phone.** If it looks poor there or muddles the page, take it off phones.
- **A heavy or jumpy page.** It eats memory, lags while loading, and weaker computers can't run it.

## Before you build

1. Write the phone edition down, block by block: what a phone reader needs, and what is cut.
2. Every 3D model, canvas, video and blur gets a phone decision: a still, a lighter one, nothing.
3. Say which steps must fit one frame with no scroll (an onboarding step, a login, a hero).
4. Say what a monitor gets: more columns or larger type, never a narrow strip in blank space.

## Measure

- **Every page that ships, at every format:** phones 320x568, 390x844, 430x932, 844x390, 932x430;
  tablets 744x1133, 820x1180, 1024x768, 1366x1024; laptops 1280x720, 1440x780, 1512x820; monitors
  1920x1080, 2560x1440, 3440x1440, 3840x2160. `ddr gate` renders 1920x1080 by default, and
  `ddr shots --viewports` also knows `monitor-2560x1440` and `tablet-820x1180`. Do the rest by
  resizing a real browser, checking `clientWidth` really changed.
- **Fields and targets:** no field shorter than its button, no touch target under 44 px.
- **No sideways scroll:** `documentElement.scrollWidth <= clientWidth`.
- **One-frame steps:** container and document `scrollHeight <= clientHeight` at 320x568, 390x844,
  844x390, 1280x720 and 1440x780. Use `svh`, not `vh`.
- **Phone type:** more than one size shows; reading text at least 16 px. Where the project's own
  design system names a size, it wins.
- **Weight:** a page with no canvas or blur costs what a blank one does. Each canvas gets a pixel
  budget, and anything sized from the window is checked at 2560 and 3840 wide. Read the memory in
  the browser's own task manager.
- **Load and resize:** record a real load and a live window drag. Nothing jumps, flashes or
  vanishes for a frame. Stills can't show it.
- **Walk the phone as a reader,** a screenful at a time, with motion and with Reduce Motion. No
  scene holds the scroll on touch.
- **A phone-only change leaves the desktop pixel-identical** at 1512x820.
- Open it in Safari's Responsive Design Mode, then on a real phone. Give the person you're working
  for the live link and name the screens to check. Say what was not run.

More on weight and speed: CRAFT.md, "Performance".
