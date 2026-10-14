# ═════════════════════════════ API Contract Detective — scenes ═════════════════════════════
# Assembled into scenes.py by build_scenes.py (iso_kit + the four approved props used here + this file).
# Every body beat carries the CONSTRUCTED — PROPOSED tag: all pages, fields and reports are synthetic
# illustrations of a PROPOSED workflow that has not been built or tested.

TAG_TEXT = "CONSTRUCTED — PROPOSED"
EDGE = "#9C8462"      # deep kraft for cables (ink-edged connectors fuse with what they join under GATE T)
G = 0.36              # midpoint guard margin (s): GATE T and Gate V sample each clip at its midpoint


def tag():
    t = T(TAG_TEXT, 38)
    t.move_to([-6.15 + t.width / 2, 3.02, 0])
    return t


def P(self, *anims, rt=0.8):
    """play(), but never across the clip midpoint ± G."""
    bid = type(self).__name__.split("_")[0]
    mid = _TARGET.get(bid, 10) / 2
    now = _elapsed(self)
    if now < mid + G and now + rt > mid - G:
        self.wait(max(0.02, mid + G - now))
    self.play(*anims, run_time=rt)


def doc(x, y, w=2.3, h=2.9, n=4, gap=0.5):
    """A source page (React file or OpenAPI spec): flat sheet with handwriting lines, never glyphs."""
    pg = paper(x, y, w, h)
    # amp 0.085 (kit default 0.07): GATE T §8.1 reads handwriting lines as text runs, and at 0.07 the
    # short last line measured 40px at 4K, under the 41px floor.
    lw = w - 0.6
    lines = VGroup(*[scribble(x - lw / 2, y + h / 2 - 0.4 - i * gap, lw * (0.62 if i == n - 1 else 1.0), amp=0.085)
                     for i in range(n)])
    g = VGroup(pg, lines)
    g.lines = lines
    g.cx, g.cy, g.w, g.h = x, y, w, h
    return g


def line_y(d, i, gap=0.5):
    """y of the i-th handwriting line on a doc() page (matches scribbles_on)."""
    return d.cy + d.h / 2 - 0.3 - 0.1 - i * gap


def cable(a, b):
    return Line(np.array(a, dtype=float), np.array(b, dtype=float), color=EDGE, stroke_width=8)


def card(x, y, w=1.0, h=0.66, pin=True):
    """A finding tag: kraft card, ink outline, one terracotta pin inside its face."""
    body = Rectangle(width=w, height=h, fill_color=BOX_TOP, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0])
    g = VGroup(body)
    if pin:
        g.add(Dot([x - w / 2 + 0.2, y + h / 2 - 0.18, 0], radius=0.07, color=TERRA))
    return g


def dashed_card(x, y, w=1.0, h=0.66):
    """A finding nobody has confirmed: kraft card with a dashed grey border."""
    body = Rectangle(width=w, height=h, fill_color=BOX_TOP, fill_opacity=1, stroke_width=0).move_to([x, y, 0])
    c = [[x - w / 2, y - h / 2, 0], [x + w / 2, y - h / 2, 0], [x + w / 2, y + h / 2, 0], [x - w / 2, y + h / 2, 0]]
    edges = VGroup(*[DashedLine(c[i], c[(i + 1) % 4], color=INK, stroke_width=4, dash_length=0.12) for i in range(4)])
    return VGroup(body, edges)


def frame_scanner(x, y, w=1.5, h=1.7):
    """The checker: a flat scanner window (thick ink frame) with a lamp that lights terracotta."""
    fr = Rectangle(width=w, height=h, stroke_color=INK, stroke_width=10, fill_opacity=0).move_to([x, y, 0])
    base = Rectangle(width=w + 0.6, height=0.22, fill_color=BAR1, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y - h / 2 - 0.11, 0])
    lamp = Dot([x, y + h / 2 + 0.2, 0], radius=0.11, color=GHOST)
    g = VGroup(fr, base, lamp)
    g.lamp = lamp
    return g


def bin_(x, y, w=1.3, h=0.9):
    """Rejected: a kraft bin; its front sits above whatever drops in."""
    front = Polygon([x - w / 2, y + h / 2, 0], [x + w / 2, y + h / 2, 0], [x + w * 0.38, y - h / 2, 0], [x - w * 0.38, y - h / 2, 0],
                    fill_color=BOX_R, fill_opacity=1, stroke_color=INK, stroke_width=4)
    front.set_z_index(3)
    return front


def shelf(x, y, w=1.7):
    """Unverified: a plank the finding waits on."""
    plank = Rectangle(width=w, height=0.2, fill_color=BOX_L, fill_opacity=1, stroke_color=INK, stroke_width=4).move_to([x, y, 0])
    leg1 = Line([x - w / 2 + 0.2, y - 0.1, 0], [x - w / 2 + 0.2, y - 0.5, 0], color=INK, stroke_width=5)
    leg2 = Line([x + w / 2 - 0.2, y - 0.1, 0], [x + w / 2 - 0.2, y - 0.5, 0], color=INK, stroke_width=5)
    return VGroup(plank, leg1, leg2)


def lens(x, y, r=0.38):
    """Manual review: a magnifier (ring + handle)."""
    ring = Circle(radius=r, stroke_color=INK, stroke_width=7, fill_color=CARD, fill_opacity=1).move_to([x, y, 0])
    handle = Line([x + r * 0.7, y - r * 0.7, 0], [x + r * 1.7, y - r * 1.7, 0], color=INK, stroke_width=10)
    return VGroup(handle, ring)


def mini_pair(x, y, dot=False, s=1.0):
    """A synthetic example: a small React page and a small spec page side by side."""
    a = paper(x - 0.36 * s, y, 0.62 * s, 0.82 * s)
    b = paper(x + 0.36 * s, y, 0.62 * s, 0.82 * s)
    g = VGroup(a, b)
    if dot:
        g.add(Dot([x - 0.36 * s, y + 0.16 * s, 0], radius=0.07, color=TERRA))
    return g


# ─────────────────────────────── B00 · what it is ───────────────────────────────
class B00_TwoPages(Scene):
    def construct(self):
        self.add(tag())
        R, S = doc(-3.4, 0.25), doc(3.4, 0.25)
        lR, lS = T("React", 44).move_to([-3.4, -1.75, 0]), T("OpenAPI contract", 44).move_to([3.4, -1.75, 0])
        self.wait(0.2)
        P(self, FadeIn(R, shift=DOWN * 0.6), rt=0.7)
        P(self, FadeIn(lR), rt=0.4)
        until(self, "OpenAPI spec")
        P(self, FadeIn(S, shift=DOWN * 0.6), rt=0.7)
        P(self, FadeIn(lS), rt=0.4)
        until(self, "reports response fields")
        cab = cable([-2.25, 0.25, 0], [2.25, 0.25, 0])
        P(self, Create(cab), rt=0.9)
        until(self, "doesn't define")
        P(self, GrowFromCenter(Dot([0, 0.25, 0], radius=0.11, color=TERRA)), rt=0.4)
        finish(self)


# ─────────────────────────────── B01 · a constructed mismatch ───────────────────────────────
class B01_Gap(Scene):
    def construct(self):
        R, S = doc(-3.4, 0.25), doc(3.4, 0.25)
        cab = cable([-2.25, 0.25, 0], [2.25, 0.25, 0])
        self.add(tag(), R, S, cab)
        until(self, "full name in camel case")
        d1 = Dot([-4.3, line_y(R, 1) + 0.18, 0], radius=0.08, color=TERRA)
        l1 = T("fullName", 44).move_to([-3.4, -1.75, 0])
        P(self, GrowFromCenter(d1), FadeIn(l1), rt=0.6)
        until(self, "underscore")
        d2 = Dot([2.5, line_y(S, 1) + 0.18, 0], radius=0.08, color=TERRA)
        l2 = T("full_name", 44).move_to([3.4, -1.75, 0])
        P(self, GrowFromCenter(d2), FadeIn(l2), rt=0.6)
        until(self, "That's a mismatch")
        left, right = cable([-2.25, 0.25, 0], [-0.55, 0.25, 0]), cable([0.55, 0.25, 0], [2.25, 0.25, 0])
        P(self, FadeOut(cab), FadeIn(left), FadeIn(right), rt=0.6)
        ends = VGroup(Dot([-0.55, 0.25, 0], radius=0.1, color=TERRA), Dot([0.55, 0.25, 0], radius=0.1, color=TERRA))
        P(self, GrowFromCenter(ends[0]), GrowFromCenter(ends[1]), rt=0.4)
        finish(self)


# ─────────────────────────────── B02 · verified / rejected / unverified ───────────────────────────────
class B02_Outcomes(Scene):
    def construct(self):
        sc = frame_scanner(-1.0, 0.0)
        self.add(tag(), sc)
        cards = [card(-5.0, y) for y in (1.2, 0.0, -1.2)]
        P(self, LaggedStart(*[FadeIn(c, shift=RIGHT * 0.4) for c in cards], lag_ratio=0.25), rt=1.0)
        until(self, "checks what it can")
        ok_spot, bn, sh = [2.4, 1.55, 0], bin_(2.4, -0.25), shelf(2.4, -1.75, w=1.5)
        labels = VGroup(T("verified", 44).move_to([4.75, 1.55, 0]), T("rejected", 44).move_to([4.75, -0.25, 0]),
                        T("unverified", 44).move_to([4.75, -1.75, 0]))
        P(self, FadeIn(bn), FadeIn(sh), FadeIn(labels), rt=0.8)
        until(self, "Verified means")
        P(self, cards[0].animate.move_to([-1.0, 0.0, 0]), sc.lamp.animate.set_color(TERRA), rt=0.6)
        P(self, cards[0].animate.move_to(ok_spot), rt=0.6)
        P(self, Create(check(3.25, 1.55, s=0.22)), rt=0.35)
        until(self, "Rejected means")
        P(self, cards[1].animate.move_to([-1.0, 0.0, 0]), rt=0.6)
        P(self, cards[1].animate.move_to([2.4, 0.45, 0]), rt=0.5)
        P(self, cards[1].animate.move_to([2.4, -0.35, 0]), rt=0.35)
        until(self, "Unverified means")
        P(self, cards[2].animate.move_to([-1.0, 0.0, 0]), rt=0.6)
        P(self, cards[2].animate.move_to([2.4, -1.32, 0]), rt=0.6)
        finish(self)


# ─────────────────────────────── B03 · why care ───────────────────────────────
class B03_Drift(Scene):
    def construct(self):
        R, S = doc(-3.4, 0.25), doc(3.4, 0.25)
        cab = cable([-2.25, 0.25, 0], [2.25, 0.25, 0])
        self.add(tag(), R, S, cab)
        until(self, "drift apart")
        slack = ArcBetweenPoints(np.array([-2.85, 0.25, 0]), np.array([2.85, 0.25, 0]), angle=0.9, color=EDGE, stroke_width=8)
        P(self, R.animate.shift(LEFT * 0.6), S.animate.shift(RIGHT * 0.6), FadeOut(cab), FadeIn(slack), rt=1.0)
        until(self, "show a blank")
        scr = RoundedRectangle(width=2.6, height=1.6, corner_radius=0.08, fill_color=CARD, fill_opacity=1,
                               stroke_color=INK, stroke_width=4).move_to([0, -1.55, 0])
        bar = Rectangle(width=2.6, height=0.3, fill_color=DARK_TOP, fill_opacity=1, stroke_width=0).move_to([0, -0.9, 0])
        rows = VGroup(Rectangle(width=1.7, height=0.2, fill_color=BAR1, fill_opacity=1, stroke_width=0).move_to([-0.25, -1.4, 0]),
                      Rectangle(width=1.1, height=0.32, fill_color=STAGE, fill_opacity=1, stroke_color=TERRA, stroke_width=5).move_to([-0.55, -1.9, 0]))
        lbl = T("blank", 44).move_to([2.05, -1.9, 0])
        P(self, FadeIn(scr), FadeIn(bar), FadeIn(rows), FadeIn(lbl), rt=0.7)
        until(self, "tracing fields by hand")
        lz = lens(-4.0, 0.95)
        P(self, FadeIn(lz), rt=0.4)
        P(self, lz.animate.move_to([3.6, 0.95, 0]), rt=1.6)
        finish(self)


# ─────────────────────────────── B04 · the real alternatives ───────────────────────────────
class B04_Alternatives(Scene):
    def construct(self):
        self.add(tag())
        until(self, "Manual review")
        lz = lens(-0.2, 2.05, r=0.32)
        P(self, FadeIn(lz), rt=0.5)
        P(self, lz.animate.shift(RIGHT * 0.5), rt=0.6)
        names = ("generated types", "Pact", "Spectral")
        cues = ("Types generated", "Contract testing with Pact", "Spectral lints")
        for i, (nm, cue) in enumerate(zip(names, cues)):
            x = -4.1 + 4.1 * i
            blk = make_original("tool-block", height=1.9, x=x, y=0.15)
            tool = blk.parts["tool"]
            tool.shift(blk.action_vectors["tool"])          # starts lifted out of its dock
            until(self, cue)
            P(self, FadeIn(blk, shift=DOWN * 0.4), FadeIn(T(nm, 44).move_to([x, -1.55, 0])), rt=0.7)
            P(self, tool.animate.shift(-blk.action_vectors["tool"]), rt=0.6)
        finish(self)


# ─────────────────────────────── B05 · readers and the first minute ───────────────────────────────
class B05_FirstMinute(Scene):
    def construct(self):
        self.add(tag())
        ws = make_original("agent-workstation", height=3.0, x=-3.2, y=-0.1)
        P(self, FadeIn(ws, shift=DOWN * 0.4), rt=0.8)
        until(self, "first minute")
        hero = T("1 min", 110).move_to([3.2, 1.75, 0])
        P(self, FadeIn(hero), rt=0.6)
        until(self, "run one synthetic example")
        P(self, ws.parts["tool"].animate.shift(ws.action_vectors["tool"]), rt=0.7)
        until(self, "open the report")
        sheet = paper(3.2, -0.75, 2.4, 1.9)
        P(self, FadeIn(sheet, shift=UP * 0.3), FadeIn(T("report", 44).move_to([3.2, -2.15, 0])), rt=0.6)
        rows = VGroup()
        for k, yy in enumerate((-0.25, -0.75, -1.25)):
            rows.add(Rectangle(width=1.3, height=0.18, fill_color=(BAR1, BAR2, BAR1)[k], fill_opacity=1, stroke_width=0).move_to([3.5, yy, 0]))
        marks = VGroup(check(2.45, -0.25, s=0.14, w=6),
                       Circle(radius=0.11, stroke_color=INK, stroke_width=5).move_to([2.5, -0.75, 0]),
                       Dot([2.5, -1.25, 0], radius=0.08, color=TERRA))
        P(self, LaggedStart(*[FadeIn(VGroup(r, m)) for r, m in zip(rows, marks)], lag_ratio=0.3), rt=1.0)
        finish(self)


# ─────────────────────────────── B06 · skills and planned evidence ───────────────────────────────
class B06_Bench(Scene):
    def construct(self):
        self.add(tag())
        bench = make_original("experiment-bench", height=2.8, x=-2.9, y=-0.2)
        P(self, FadeIn(bench, shift=DOWN * 0.4), rt=0.8)
        pairs = [mini_pair(x, 1.15) for x in (1.7, 3.3, 4.9)]
        P(self, LaggedStart(*[FadeIn(p) for p in pairs], lag_ratio=0.25), FadeIn(T("synthetic", 44).move_to([3.3, 0.15, 0])), rt=0.9)
        until(self, "deterministic checks")
        P(self, bench.parts["sample"].animate.shift(bench.action_vectors["sample"]), rt=0.7)
        until(self, "expected findings")
        P(self, GrowFromCenter(Dot([1.34, 1.31, 0], radius=0.07, color=TERRA)),
              GrowFromCenter(Dot([4.54, 1.31, 0], radius=0.07, color=TERRA)), rt=0.4)
        until(self, "a log")
        log = paper(3.3, -1.6, 2.2, 1.2)
        P(self, FadeIn(log, shift=UP * 0.3), FadeIn(T("log", 44).move_to([5.0, -1.6, 0])), rt=0.6)
        finish(self)


# ─────────────────────────────── B07 · in / out of scope ───────────────────────────────
class B07_Scope(Scene):
    def construct(self):
        gate = make_original("permission-gate", height=2.6, x=0.0, y=-0.1)
        barrier = gate.parts["barrier"]
        barrier.shift(gate.action_vectors["barrier"])       # raised
        self.add(tag(), gate)
        pair = mini_pair(-4.4, 0.3, s=1.3)
        P(self, FadeIn(pair), rt=0.5)
        until(self, "In scope")
        P(self, pair.animate.move_to([3.9, 0.3, 0]), rt=1.4)
        P(self, FadeIn(T("in", 48).move_to([3.9, -0.85, 0])), rt=0.4)
        until(self, "Not in scope")
        iso = Iso(-4.6, -1.2, 0.55)
        crates = VGroup(iso.box(0, 0, 0, 1.4, 1.4, 1.2), iso.box(1.9, -0.4, 0, 1.2, 1.2, 1.0))
        P(self, FadeIn(crates, shift=DOWN * 0.3), FadeIn(T("out", 48).move_to([-4.3, -2.35, 0])), rt=0.6)
        P(self, barrier.animate.shift(-gate.action_vectors["barrier"]), rt=0.6)
        finish(self)


# ─────────────────────────────── B08 · first milestone ───────────────────────────────
class B08_Milestone(Scene):
    def construct(self):
        self.add(tag())
        pair = mini_pair(-4.4, 0.35, dot=True, s=1.4)
        P(self, FadeIn(pair), FadeIn(T("1 example", 44).move_to([-4.4, -0.95, 0])), rt=0.7)
        until(self, "machine-readable report")
        rep = doc(0.0, 0.35, w=2.0, h=2.4, n=3, gap=0.45)
        cab = cable([-3.35, 0.35, 0], [-1.0, 0.35, 0])
        P(self, Create(cab), FadeIn(rep), FadeIn(T("report", 44).move_to([0.0, -1.3, 0])), rt=0.8)
        until(self, "names the field")
        pins = VGroup(Dot([-0.75, line_y(rep, 0, 0.45) + 0.16, 0], radius=0.08, color=TERRA),
                      Dot([-0.75, line_y(rep, 1, 0.45) + 0.16, 0], radius=0.08, color=TERRA))
        P(self, GrowFromCenter(pins[0]), GrowFromCenter(pins[1]), rt=0.4)
        until(self, "the same way every run")
        twin = VGroup(rep.copy(), pins.copy()).shift(RIGHT * 3.6)
        P(self, FadeIn(twin, shift=RIGHT * 0.4), rt=0.7)
        finish(self)


# ─────────────────────────────── B09 · the concrete risk ───────────────────────────────
class B09_Risk(Scene):
    def construct(self):
        R = doc(-4.6, 0.45, w=2.0, h=2.6, n=4, gap=0.45)
        sc = frame_scanner(0.6, 0.45, w=1.4, h=1.6)
        bn, sh = bin_(2.9, 1.15), shelf(2.9, -1.35, w=1.5)
        labels = VGroup(T("rejected", 44).move_to([4.95, 1.15, 0]), T("unverified", 44).move_to([5.1, -1.35, 0]))
        self.add(tag(), R, sc)
        P(self, FadeIn(bn), FadeIn(sh), FadeIn(labels), rt=0.7)
        until(self, "links the wrong variable")
        wrong = Dot([-5.4, line_y(R, 2, 0.45) + 0.16, 0], radius=0.08, color=TERRA)
        link = cable([-3.55, line_y(R, 2, 0.45) + 0.16, 0], [-2.35, 0.45, 0])
        P(self, GrowFromCenter(wrong), Create(link), rt=0.6)
        until(self, "reports a mismatch")
        f1 = dashed_card(-1.8, 0.45)
        P(self, FadeIn(f1), rt=0.5)
        until(self, "Checks confirm or reject")
        P(self, f1.animate.move_to([0.6, 0.45, 0]), sc.lamp.animate.set_color(TERRA), rt=0.6)
        P(self, f1.animate.move_to([2.9, 1.85, 0]), rt=0.6)
        P(self, f1.animate.move_to([2.9, 1.05, 0]), rt=0.35)
        until(self, "can't settle")
        f2 = dashed_card(-1.8, 0.45)
        P(self, FadeIn(f2), rt=0.4)
        P(self, f2.animate.move_to([0.6, 0.45, 0]), rt=0.5)
        P(self, f2.animate.move_to([2.9, -0.92, 0]), rt=0.6)
        until(self, "test cases expose")
        P(self, FadeIn(mini_pair(-4.6, -2.0)), rt=0.5)
        finish(self)


# ─────────────────────────────── B10 · why this project ───────────────────────────────
class B10_Shelves(Scene):
    def construct(self):
        left, right = shelf(-3.0, -0.55, w=6.0), shelf(3.5, -0.55, w=4.2)
        self.add(tag(), left, right)
        P(self, FadeIn(T("learning", 44).move_to([3.5, -1.55, 0])), rt=0.5)
        until(self, "already work with")
        names, xs = ("React", "TypeScript", "Express"), (-5.2, -3.0, -0.8)
        blocks, labs = VGroup(), VGroup()
        for nm, x in zip(names, xs):
            blocks.add(Iso(x, -0.45, 0.42).box(-0.9, -0.9, 0, 1.8, 1.8, 1.4))
            labs.add(T(nm, 40).move_to([x, 1.8 if nm == "TypeScript" else 1.2, 0]))
        P(self, LaggedStart(*[FadeIn(b, shift=DOWN * 0.4) for b in blocks], lag_ratio=0.2), FadeIn(labs), rt=1.0)
        until(self, "grounding")
        pin = VGroup(Circle(radius=0.32, stroke_color=INK, stroke_width=6, fill_color=CARD, fill_opacity=1),
                     Dot(radius=0.11, color=TERRA)).move_to([2.2, -0.05, 0])
        P(self, FadeIn(pin, shift=DOWN * 0.3), rt=0.5)
        until(self, "verifying them")
        fr = Rectangle(width=0.8, height=0.9, stroke_color=INK, stroke_width=8).move_to([3.5, 0.0, 0])
        P(self, FadeIn(fr, shift=DOWN * 0.3), rt=0.5)
        until(self, "measuring")
        lg = paper(4.8, 0.0, 0.8, 0.95)
        P(self, FadeIn(lg, shift=DOWN * 0.3), rt=0.5)
        finish(self)


# ─────────────────────────────── BOUT · student end card ───────────────────────────────
class BOUT_EndCard(Scene):
    def construct(self):
        title = T("API Contract Detective", 84).move_to([0, 0.55, 0])
        course = T("INFO 7375 · Varun T", 48).move_to([0, -0.75, 0])
        self.wait(0.1)
        P(self, FadeIn(title), rt=0.6)
        P(self, Create(Line([-2.6, -0.2, 0], [2.6, -0.2, 0], color=INK, stroke_width=5)), rt=0.4)
        P(self, FadeIn(course), rt=0.5)
        P(self, GrowFromCenter(Dot([2.9, -0.2, 0], radius=0.09, color=TERRA)), rt=0.3)
        finish(self)
