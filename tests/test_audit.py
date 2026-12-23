"""ddr audit against a page holding every fault it measures (faulty.html) and its clean twin (clean.html).

Real Chromium; skipped cleanly when Node, `npm install` or a Playwright Chromium is missing (as in CI).
"""
import http.server
import json
import pathlib
import subprocess
import sys
import threading
import time
import unittest

try:
    from test_shots import READY
except ImportError:  # run as tests.test_audit
    from tests.test_shots import READY

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "audit"
VPS = "mac-1512x820,phone-390x844"


def audit(*args, timeout=300):
    return subprocess.run([sys.executable, str(ROOT / "tools" / "ddr.py"), "audit", *map(str, args)],
                          cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)


def report(page, *extra):
    p = audit("--file", FIX / page, "--viewports", VPS, "--json", *extra)
    try:
        return p, json.loads(p.stdout)
    except ValueError:
        raise AssertionError(f"no JSON from ddr audit (exit {p.returncode}): {p.stderr[-800:]} {p.stdout[-400:]}")


def items(rep, vp, check):
    v = next(v for v in rep["viewports"] if v["viewport"] == vp)
    return v["checks"].get(check, {}).get("items", [])


def vp_of(rep, vp):
    return next(v for v in rep["viewports"] if v["viewport"] == vp)


@unittest.skipUnless(READY, "needs node, npm install and a playwright chromium")
class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bad_proc, cls.bad = report("faulty.html")
        cls.good_proc, cls.good = report("clean.html")

    def test_shape(self):
        self.assertEqual(self.bad["tool"], "audit")
        self.assertEqual([v["viewport"] for v in self.bad["viewports"]], VPS.split(","))
        for it in items(self.bad, "mac-1512x820", "clip.text"):
            for k in ("selector", "text", "rect", "stop"):
                self.assertIn(k, it)
            self.assertEqual(len(it["rect"]), 4)

    def test_reports_by_default_and_exits_0(self):
        self.assertEqual(self.bad_proc.returncode, 0, self.bad_proc.stderr)
        self.assertGreater(self.bad["total"], 0)

    # (a) clipped text
    def test_descender_cut_by_a_tight_mask(self):
        hits = [i for i in items(self.bad, "mac-1512x820", "clip.text") if "July" in i["text"]]
        self.assertTrue(hits, items(self.bad, "mac-1512x820", "clip.text"))
        self.assertIn("span.word", hits[0]["selector"])
        self.assertIn("mask", hits[0]["clipper"])
        self.assertGreaterEqual(hits[0]["cut"]["bottom"], 10)

    def test_caps_in_the_same_tight_mask_are_not_cut(self):
        # A content-box check would flag MAIN too: its line box is 0.9em in a 1.12em font box. Only ink counts.
        self.assertEqual(items(self.good, "mac-1512x820", "clip.text"), [])
        self.assertEqual(items(self.good, "phone-390x844", "clip.text"), [])

    def test_a_visible_ellipsis_is_a_choice_and_a_cut_is_not(self):
        # overflow: hidden clips both ways, so the ellipsis must excuse the side it covers and nothing else
        hits = items(report("ellipsis.html", "--max-items", "50")[1], "mac-1512x820", "clip.text")
        found = " ".join(i["selector"] + " " + i["clipper"] for i in hits)
        for cut in ("#low", "#hard", "#hardspan", "#flex", "#outer", "#tight", "#dead"):      # no dots there, or the dots don't cover it
            self.assertIn(cut, found)
        self.assertTrue(all("#" in i["selector"] + i["clipper"] for i in hits), hits)          # the ones without an id are choices
        low = next(i for i in hits if "#low" in i["selector"])
        self.assertEqual(low["cut"]["right"], 0)
        self.assertGreater(low["cut"]["bottom"], 1)

    def test_card_too_short_for_its_words(self):
        hits = items(self.bad, "mac-1512x820", "clip.box")
        self.assertTrue(any("div.card" in i["selector"] for i in hits), hits)

    # (b) off the viewport
    def test_heading_cut_at_the_phone_edge_with_sideways_scroll_hidden(self):
        hits = items(self.bad, "phone-390x844", "offscreen")
        self.assertTrue(any("h2.wide" in i["selector"] and "Inventory" in i["text"] for i in hits), hits)
        self.assertFalse(any("h2.wide" in i["selector"] for i in items(self.bad, "mac-1512x820", "offscreen")))

    def test_sideways_page_scroll(self):
        p = audit("--file", ROOT / "tests" / "fixtures" / "shots" / "wide.html", "--viewports", "phone-390x844", "--json")
        rep = json.loads(p.stdout)
        hits = items(rep, "phone-390x844", "page.sideways")
        self.assertTrue(hits, rep)
        self.assertGreater(hits[0]["px"], 700)

    # (c) overlapping text, found below the first screen
    def test_overlap_found_at_a_later_scroll_stop(self):
        hits = items(self.bad, "mac-1512x820", "overlap")
        hit = next((i for i in hits if "Cash for stock" in i["text"]), None)
        self.assertIsNotNone(hit, hits)
        self.assertIn("Paid back", hit["other"]["text"])
        self.assertGreater(hit["stop"], 0)

    # (d) tap targets, phone only
    def test_small_and_crowded_tap_targets_on_the_phone(self):
        small = items(self.bad, "phone-390x844", "tap.small")
        self.assertTrue(any('aria-label="Menu"' in i["selector"] or "Menu" in i["text"] for i in small), small)
        close = items(self.bad, "phone-390x844", "tap.close")
        self.assertTrue(close, close)
        self.assertLess(close[0]["gap"], 8)

    def test_no_tap_checks_on_a_laptop(self):
        self.assertEqual(items(self.bad, "mac-1512x820", "tap.small"), [])
        self.assertEqual(items(self.bad, "mac-1512x820", "tap.close"), [])

    # (e) contrast on the pixels
    def test_contrast_measured_on_pixels_not_tokens(self):
        hits = {i["text"]: i for i in items(self.bad, "mac-1512x820", "contrast")}
        over = next((i for t, i in hits.items() if "Apply in minutes" in t), None)
        self.assertIsNotNone(over, hits)   # its tokens say white on black, 21:1
        self.assertLess(over["ratio"], 2)
        self.assertEqual(over["needs"], 4.5)
        faint = next((i for t, i in hits.items() if "Indicative" in t), None)
        self.assertIsNotNone(faint, hits)
        self.assertLess(faint["ratio"], 2.5)

    # (f) line length and small text on the phone
    def test_line_too_long_on_a_laptop(self):
        hits = items(self.bad, "mac-1512x820", "line.length")
        self.assertTrue(any("p.long" in i["selector"] and i["chars"] > 85 for i in hits), hits)

    def test_text_under_16px_on_the_phone(self):
        hits = items(self.bad, "phone-390x844", "text.small")
        self.assertTrue(any("p.tiny" in i["selector"] and i["px"] == 12 for i in hits), hits)
        self.assertEqual(items(self.bad, "mac-1512x820", "text.small"), [])

    # (g) the first screen
    def test_first_screen_counts(self):
        bad, good = vp_of(self.bad, "mac-1512x820")["fold"], vp_of(self.good, "mac-1512x820")["fold"]
        self.assertEqual(bad["headings"], 2)
        self.assertEqual(bad["primaryActions"], 3)
        self.assertEqual(good["headings"], 1)
        self.assertEqual(good["primaryActions"], 1)
        self.assertEqual(bad["largest"]["px"], 240)
        self.assertGreater(good["words"], 5)

    def test_every_scroll_stop_is_walked(self):
        self.assertGreaterEqual(vp_of(self.bad, "mac-1512x820")["stops"], 3)

    # the twin
    def test_clean_twin_has_no_findings(self):
        found = {(v["viewport"], k): c["items"] for v in self.good["viewports"] for k, c in v["checks"].items() if c["count"]}
        self.assertEqual(found, {})
        self.assertEqual(self.good["total"], 0)


@unittest.skipUnless(READY, "needs node, npm install and a playwright chromium")
class AuditReview(unittest.TestCase):
    """Faults an independent review reproduced on 2026-11-17, each on its own planted page."""

    def test_text_under_a_solid_sticky_header_is_not_a_contrast_failure(self):
        p, rep = report("sticky-header.html")
        for vp in VPS.split(","):
            self.assertEqual(items(rep, vp, "contrast"), [], vp)

    def test_a_page_that_scrolls_inside_a_container_is_walked(self):
        p, rep = report("inner-scroll.html")
        desk = vp_of(rep, "mac-1512x820")
        self.assertGreaterEqual(desk["stops"], 3, desk)
        hits = items(rep, "mac-1512x820", "contrast")
        self.assertTrue(any("Pale grey" in i["text"] and i["stop"] > 0 for i in hits), hits)

    def test_smooth_scroll_behaviour_walks_the_page_not_a_small_box(self):
        p, rep = report("smooth-scroll.html")
        desk = vp_of(rep, "mac-1512x820")
        self.assertEqual(desk["scroller"], "window", desk)
        self.assertGreaterEqual(desk["stops"], 8, desk)

    def test_words_passing_under_a_floating_thing_are_not_unreadable(self):
        """A mascot drawn on a canvas that lets clicks through: 51 of 53 "unreadable" lines in real use were its own body
        standing over the words (2026-12-23)."""
        p, rep = report("floating.html")
        for vp in VPS.split(","):
            self.assertEqual(items(rep, vp, "contrast"), [], vp)

    def test_a_fixed_patch_behind_the_words_still_counts(self):
        p, rep = report("floating-ground.html")
        self.assertTrue(any("dark patch" in i["text"] for i in items(rep, "mac-1512x820", "contrast")))

    def test_a_faded_line_says_it_was_faded_and_its_colour_is_the_one_on_screen(self):
        p, rep = report("faded.html")
        by = {i["text"][:4]: i for i in items(rep, "mac-1512x820", "contrast")}
        self.assertLess(by["Stop"]["opacity"], 0.5)
        self.assertNotIn("#0d1e35", by["Stop"]["detail"])
        self.assertEqual(by["Pale"]["opacity"], 1)

    def test_a_page_with_a_strict_content_policy_can_be_looked_at(self):
        class Strict(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'self'")
                self.end_headers()
                self.wfile.write(b"<!doctype html><title>t</title><h1>Hello</h1>")

            def log_message(self, *a):
                pass
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Strict)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            r = audit("--url", f"http://127.0.0.1:{srv.server_port}/", "--viewports", "mac-1512x820", "--json", timeout=60)
            v = json.loads(r.stdout)["viewports"][0]
            self.assertNotIn("error", v)
            self.assertIn("contrast", v["checks"])
        finally:
            srv.shutdown()

    def test_words_painted_another_way_are_read_off_the_ink(self):
        """The stylesheet says near black on black and a blend paints them white: Linear's own banner was called unreadable."""
        p, rep = report("blend.html")
        for vp in VPS.split(","):
            self.assertEqual([i["text"] for i in items(rep, vp, "contrast")], ["Really too dark to read"], vp)

    # from the full review of 23 December: what a looser check must still catch
    def test_a_film_of_grain_or_an_empty_box_on_top_hides_nothing_from_the_check(self):
        p, rep = report("overlay.html")
        for vp in VPS.split(","):
            self.assertTrue(any("Pale words" in i["text"] for i in items(rep, vp, "contrast")), vp)

    def test_a_cut_table_a_finished_entrance_and_a_short_card_are_still_faults(self):
        p, rep = report("not-crops-2.html")
        hits = [i for i in items(rep, "mac-1512x820", "clip.text") + items(rep, "mac-1512x820", "clip.box") if not i.get("cropped")]
        for want in ("td", "p.done", "div.short"):
            self.assertTrue(any(want in i["selector"] for i in hits), (want, hits))
        self.assertEqual(len(items(rep, "mac-1512x820", "overlap")), 1)            # "Order" sits on "Order 1234", and is no sheen

    def test_a_rail_that_runs_off_the_window_is_a_crop(self):
        p, rep = report("rail-off-window.html")
        for vp in VPS.split(","):
            hits = items(rep, vp, "offscreen") + items(rep, vp, "clip.text")
            self.assertEqual([i["text"] for i in hits if not i.get("cropped")], [], vp)

    def test_something_moving_behind_the_words_is_not_their_ink(self):
        p, rep = report("moving-ground.html")
        self.assertTrue(any("Pale words" in i["text"] for i in items(rep, "mac-1512x820", "contrast")))

    def test_a_name_shortened_with_dots_inside_a_box_is_a_choice(self):
        p, rep = report("dots-inside.html")
        hits = items(rep, "mac-1512x820", "clip.text")
        self.assertTrue(hits)
        self.assertEqual({i["selector"] for i in hits if "bad" not in i["selector"]}, set(), hits)      # the outer box cuts the dots off that one

    def test_dots_may_shorten_a_name_but_not_a_figure_or_down_to_a_letter(self):
        """A tablet list showed every amount as "$..." and every supplier as "H...", and it passed (23 December)."""
        p, rep = report("dots-too-far.html")
        hits = {i["selector"].split("#")[-1] for i in items(rep, "mac-1512x820", "clip.text") if not i.get("cropped")}
        self.assertEqual(hits, {"fig", "one"})

    def test_words_under_a_notice_in_a_shadow_root_are_covered(self):
        p, rep = report("sealed-notice.html")
        self.assertEqual([i["text"] for i in items(rep, "mac-1512x820", "contrast")], ["Pale words well clear of it"])

    # from the last check of 23 December: ways a real fault could be excused
    def test_pale_words_that_move_or_have_just_settled_are_still_unreadable(self):
        p, rep = report("pale-movers.html")
        got = " ".join(i["text"] for i in items(rep, "mac-1512x820", "contrast") if not i.get("moving"))
        self.assertIn("settling", got)
        self.assertIn("sliding", got)

    def test_a_shut_menu_or_a_blended_film_covers_nothing(self):
        p, rep = report("false-covers.html")
        self.assertEqual({i["text"] for i in items(rep, "mac-1512x820", "contrast")}, {"Pale under a shut menu", "Pale under a film"})

    def test_a_ruled_page_is_not_a_floating_thing(self):
        p, rep = report("ruled.html")
        self.assertEqual([i["text"] for i in items(rep, "mac-1512x820", "contrast")], ["Pale on a ruled page"])

    def test_a_rail_inside_a_layout_table_is_still_a_rail(self):
        p, rep = report("rail-in-cell.html")
        self.assertEqual([i["text"] for i in items(rep, "mac-1512x820", "clip.text") if not i.get("cropped")], [])

    def test_a_long_preview_is_a_choice_and_a_cut_sum_in_any_currency_is_not(self):
        p, rep = report("dots-more.html")
        self.assertEqual({i["selector"].split("#")[-1] for i in items(rep, "mac-1512x820", "clip.text")}, {"eur", "usd"})

    def test_a_dimmer_covers_nothing_and_a_notice_two_roots_deep_covers(self):
        p, rep = report("sealed-dimmer.html")
        self.assertEqual([i["text"] for i in items(rep, "mac-1512x820", "contrast")], ["Pale words under a dimmer"])

    def test_a_bar_in_layers_is_one_floating_thing(self):
        p, rep = report("layered-bar.html")
        self.assertEqual(items(rep, "mac-1512x820", "contrast"), [])
        self.assertTrue(vp_of(rep, "mac-1512x820")["under"])

    def test_a_label_on_the_move_is_never_called_unreadable(self):
        p, rep = report("moving-label.html")
        for vp in VPS.split(","):
            self.assertEqual([i for i in items(rep, vp, "contrast") if not i.get("moving")], [], vp)

    def test_a_solid_tip_and_a_pill_in_a_bare_wrapper_stop_nothing(self):
        p, rep = report("floats-2.html")
        self.assertEqual(items(rep, "mac-1512x820", "overlap"), [])
        self.assertEqual([i for i in items(rep, "mac-1512x820", "contrast") if i["median"] < 3], [])      # part of a line under a tip is a note
        self.assertTrue(any("under a pill" in u["text"] for u in vp_of(rep, "mac-1512x820")["under"]))

    def test_a_cut_cell_is_never_a_crop_however_the_table_is_built(self):
        p, rep = report("cut-cells.html")
        hits = [i for i in items(rep, "mac-1512x820", "clip.text") if "214" in i["text"]]
        self.assertEqual(len(hits), 2, hits)
        self.assertFalse(any(i.get("cropped") for i in hits), hits)

    def test_words_only_ever_seen_under_a_floating_thing_are_named(self):
        p, rep = report("floating.html")
        self.assertTrue(any("1 Dec 2026" in u["text"] for u in vp_of(rep, "mac-1512x820")["under"]))
        p, rep = report("sticky-header.html")
        self.assertEqual(vp_of(rep, "mac-1512x820")["under"], [])

    def test_the_same_words_laid_over_themselves_are_an_effect(self):
        p, rep = report("double.html")
        for vp in VPS.split(","):
            self.assertEqual([i["text"] for i in items(rep, vp, "overlap")], ["One thing"], vp)

    def test_a_whole_thing_cropped_on_purpose_says_so(self):
        """Seven of eight sites everybody admires came back broken for a moving strip, a rail of cards or a cropped picture
        of the product (2026-12-23)."""
        p, rep = report("crops.html")
        for vp in VPS.split(","):
            hits = items(rep, vp, "clip.text") + items(rep, vp, "clip.box")
            self.assertTrue(hits, vp)
            self.assertEqual([i["text"] for i in hits if not i.get("cropped")], [], vp)

    def test_words_that_do_not_fit_are_never_called_a_crop(self):
        p, rep = report("not-crops.html")
        for vp in VPS.split(","):
            hits = [i for i in items(rep, vp, "clip.text") + items(rep, vp, "clip.box") if not i.get("cropped")]
            self.assertTrue(any("div.pill" in i["selector"] for i in hits), (vp, hits))
            self.assertTrue(any("A card that" in i["text"] for i in hits), (vp, hits))
        desk = [i for i in items(rep, "mac-1512x820", "clip.text") if not i.get("cropped")]
        self.assertTrue(any("div.two" in i["selector"] for i in desk), desk)      # two columns that never folded are not a rail

    def test_line_length_counts_characters_on_each_row(self):
        # three full rows of exactly 80 characters: inside 45 to 85
        p, rep = report("line-80.html")
        self.assertEqual(items(rep, "mac-1512x820", "line.length"), [])


class _Stall(http.server.BaseHTTPRequestHandler):
    """A page whose web font never answers."""
    def do_GET(self):
        if self.path.startswith("/font"):
            time.sleep(90)
            return
        body = (b"<!doctype html><html lang='en'><head><style>@font-face{font-family:Never;src:url(/font.woff2)}"
                b"body{font:18px Never,Arial}</style></head><body><main><h1>Waiting on a font</h1></main></body></html>")
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@unittest.skipUnless(READY, "needs node, npm install and a playwright chromium")
class AuditDeadline(unittest.TestCase):
    def test_a_font_that_never_answers_does_not_hold_the_audit(self):
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Stall)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            t = time.monotonic()
            p = audit("--url", f"http://127.0.0.1:{server.server_address[1]}/", "--viewports", "mac-1512x820", "--json",
                      timeout=120)
            took = time.monotonic() - t
        finally:
            server.shutdown()
            server.server_close()
        self.assertLess(took, 45, p.stderr)
        self.assertEqual(json.loads(p.stdout)["viewports"][0]["stops"], 1)

    def test_an_overall_deadline_stops_the_walk_and_keeps_what_was_measured(self):
        p, rep = report("faulty.html", "--deadline", "0")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(rep.get("stoppedAtDeadline"), rep)


@unittest.skipUnless(READY, "needs node, npm install and a playwright chromium")
class AuditCli(unittest.TestCase):
    def test_items_are_capped_and_the_cut_is_counted(self):
        p, rep = report("faulty.html", "--max-items", "1")
        for v in rep["viewports"]:
            for name, c in v["checks"].items():
                self.assertLessEqual(len(c["items"]), 1, name)
                self.assertEqual(c["cut"], c["count"] - len(c["items"]), name)

    def test_strict_exits_1_on_findings(self):
        p = audit("--file", FIX / "faulty.html", "--viewports", "phone-390x844", "--strict")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("tap.small", p.stdout)

    def test_strict_clean_exits_0(self):
        p = audit("--file", FIX / "clean.html", "--viewports", "phone-390x844", "--strict")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_missing_file_is_exit_2(self):
        p = audit("--file", FIX / "nope.html")
        self.assertEqual(p.returncode, 2)

    def test_unknown_viewport_is_exit_2(self):
        p = audit("--file", FIX / "clean.html", "--viewports", "fridge-1x1")
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main()
