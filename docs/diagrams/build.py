# /// script
# requires-python = ">=3.10"
# ///
"""Draws the diagrams of the README and the documentation.

    python docs/diagrams/build.py        # writes docs/images/<name>-dark.svg and -light.svg

One source, two themes: the README shows the dark files on their own background, the manual
prints the light ones. The icons in icons/ are embedded, nothing is loaded from elsewhere.
No dependencies. Numbers in the drawings are the defaults from the code; when they change
there (config/robot_profile.yaml, egm_bridge_servo.py), change them here too.
"""
import re
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "images"
FONT = "ui-sans-serif, -apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Consolas, 'Liberation Mono', monospace"
W = 560          # drawing units; with 15 units as the smallest text it stays readable on a phone
SHOWN = 620      # natural width in pixels
LAYER, CARD, DETAIL = 25, 19, 15    # the three text sizes

# Neutral greys only. Colour comes from the logos, and red marks the stop.
THEMES = {
    "light": dict(canvas=None, canvas_line=None, pane="#f6f6f6", pane_line="#d9d9d9", card="#ffffff",
                  card_line="#dcdcdc", key="#ececec", key_line="#8c8c8c", strong="#1f1f1f", muted="#5e5e5e",
                  glyph="#4a4a4a", go="#2b2b2b", back="#8a8a8a", stop="#b42318",
                  meta="#0467df", unity="#1f1f1f", docker="#1d7fd0", ros="#22314e", linux="#1f1f1f", abb="#ff000f"),
    "dark": dict(canvas="#0e0e0e", canvas_line="#2a2a2a", pane="#161616", pane_line="#2c2c2c", card="#1f1f1f",
                 card_line="#363636", key="#2d2d2d", key_line="#7a7a7a", strong="#f0f0f0", muted="#adadad",
                 glyph="#cfcfcf", go="#e2e2e2", back="#8c8c8c", stop="#f0776c",
                 meta="#2b93ff", unity="#ffffff", docker="#2496ed", ros="#ffffff", linux="#ffffff", abb="#ff2a36"),
}


class Svg:
    def __init__(self, w: int, h: int, theme: str, label: str) -> None:
        self.w, self.h, self.c, self.label = w, h, THEMES[theme], label
        self.parts: list[str] = []

    def rect(self, x, y, w, h, kind="card", r=8, stroke=None, fill=None, sw=1):
        c = self.c
        fill = fill or c[kind]
        stroke = stroke or c[f"{kind}_line"]
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=14, color="strong", weight=400, anchor="start", mono=False):
        self.parts.append(f'<text x="{x}" y="{y}" font-family="{MONO if mono else FONT}" font-size="{size}" '
                          f'font-weight="{weight}" fill="{self.c.get(color, color)}" text-anchor="{anchor}">'
                          f'{escape(s)}</text>')

    def icon(self, name, x, y, size, color="glyph"):
        """Embeds an icon from icons/. Files with colours of their own keep them."""
        raw = (HERE / "icons" / f"{name}.svg").read_text(encoding="utf-8")
        body = re.sub(r"<!--.*?-->|<title>.*?</title>", "", raw, flags=re.S)
        body = re.sub(r"\s+", " ", re.search(r"<svg[^>]*>(.*)</svg>", body, re.S)[1]).strip()
        box = float(re.search(r'viewBox="0 0 (\d+)', raw)[1])
        col = self.c.get(color, color)
        if 'stroke="currentColor"' in raw:
            paint = f' fill="none" stroke="{col}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
        else:
            paint = "" if "fill=" in body else f' fill="{col}"'
        self.parts.append(f'<g transform="translate({x:.4g} {y:.4g}) scale({size / box:.4g})"{paint}>{body}</g>')

    def card(self, x, y, w, h, icon, title, detail="", key=False, mono=False, value=None):
        """Glyph, title, and a short detail only where the title does not say it already.

        value: (number, what it is) on the right. key: the card that matters most."""
        self.rect(x, y, w, h, fill=self.c["key"] if key else None, stroke=self.c["key_line"] if key else None)
        self.icon(icon, x + 15, y + h / 2 - 13, 26)
        rows = [(x + 55, "start", title, detail, mono)]
        if value:
            rows.append((x + w - 18, "end", *value, False))
        for tx, anchor, big, small, m in rows:
            self.text(tx, y + h / 2 + (-2 if small else 7), big, CARD, weight=600, anchor=anchor)
            if small:
                self.text(tx, y + h / 2 + 20, small, DETAIL, "muted", anchor=anchor, mono=m)

    def pane(self, x, y, w, h, title, logo=None, side="", side_logos=()):
        self.rect(x, y, w, h, "pane", r=12)
        if logo:
            self.icon(logo, x + 16, y + 15, 30, logo if logo in self.c else "glyph")
        self.text(x + (58 if logo else 16), y + 39, title, LAYER, weight=700)
        right = x + w - 16
        for name in reversed(side_logos):
            self.icon(name, right - 22, y + 19, 22, name if name in self.c else "glyph")
            right -= 31
        if side:
            self.text(right, y + 36, side, DETAIL, "muted", anchor="end")

    def term(self, x, y, word, number="", anchor="start"):
        """A term next to an arrow, its number in bold."""
        num = f'<tspan font-size="17" font-weight="700" fill="{self.c["strong"]}">{escape(number)}</tspan>'
        self.parts.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{DETAIL}" fill="{self.c["muted"]}" '
                          f'text-anchor="{anchor}">{escape(word)}{" " + num if number else ""}</text>')

    def arrow(self, pts, color="go", dashed=False, sw=2):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        dash = ' stroke-dasharray="5 5"' if dashed else ""
        self.parts.append(f'<path d="{d}" fill="none" stroke="{self.c[color]}" stroke-width="{sw}" '
                          f'stroke-linejoin="round" marker-end="url(#a-{color})"{dash}/>')

    def path(self, d, color="go", sw=2.5, dashed=False, fill="none"):
        dash = ' stroke-dasharray="4 5"' if dashed else ""
        self.parts.append(f'<path d="{d}" fill="{fill}" stroke="{self.c[color]}" stroke-width="{sw}" '
                          f'stroke-linecap="round" stroke-linejoin="round"{dash}/>')

    def render(self) -> str:
        c = self.c
        marks = "".join(
            f'<marker id="a-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0 1 L9 5 L0 9 z" fill="{c[k]}"/></marker>'
            for k in ("go", "back"))
        back = (f'<rect x="0.5" y="0.5" width="{self.w - 1}" height="{self.h - 1}" rx="14" fill="{c["canvas"]}" '
                f'stroke="{c["canvas_line"]}"/>' if c["canvas"] else "")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{SHOWN}" '
                f'height="{round(self.h * SHOWN / self.w)}" role="img" aria-label="{escape(self.label, {chr(34): "&quot;"})}">'
                f'<defs>{marks}</defs>' + back + "".join(self.parts) + "</svg>\n")


def architecture(theme: str) -> Svg:
    s = Svg(W, 1074, theme, "MetaMove chain: Quest 3 app, ROS 2 in Docker, EGM bridge, OmniCore controller, "
                            "with the protocol and rate of every link")
    P, PW = 14, W - 28                      # panes
    A, CW, B, H = 28, 246, 286, 64          # two columns of cards
    FULL = B + CW - A
    left, right = A + CW / 2, B + CW / 2
    down, up = 184, 376

    def link(y, icon, name, port, down_terms, up_terms, h=72):
        s.arrow([(down, y), (down, y + h)])
        s.arrow([(up, y + h), (up, y)], "back", dashed=True)
        s.icon(icon, 208, y + h / 2 - 12, 24)
        s.text(243, y + h / 2 - 2, name, CARD, weight=600)
        s.text(243, y + h / 2 + 19, port, DETAIL, "muted")
        for x, terms, anchor in ((down - 15, down_terms, "end"), (up + 15, up_terms, "start")):
            for i, term in enumerate(terms):
                s.term(x, y + h / 2 + 6 + 23 * (i - (len(terms) - 1) / 2), *term, anchor=anchor)

    s.pane(P, 14, PW, 152, "Meta Quest 3", "meta", "Unity 6", ("unity",))
    for i, (icon, title) in enumerate((("ruler", "Head distance"), ("ghost", "Ghost robot"), ("gauge", "HUD"))):
        x = 28 + i * 171
        s.rect(x, 74, 162, 78)
        s.icon(icon, x + 67, 85, 28)
        s.text(x + 81, 138, title, CARD, weight=600, anchor="middle")

    link(166, "cable", "ROS-TCP", "TCP 10000", [("distance", "20 Hz"), ("commands",)], [("joints", "50 Hz"), ("status",)])

    s.pane(P, 238, PW, 402, "ROS 2 Jazzy", "ros", "Docker", ("docker",))
    s.card(A, 298, CW, H, "repeat", "AUTO path", "dpp_playback", mono=True)
    s.card(B, 298, CW, H, "square-check", "MANUAL move", "preview_confirm", mono=True)
    s.arrow([(left, 362), (left, 386)])
    s.arrow([(right, 362), (right, 386)])
    s.card(A, 386, FULL, H, "route", "MoveIt 2", "move_group", mono=True)
    s.arrow([(right, 450), (right, 562)])
    s.card(A, 474, CW, H, "ruler", "Speed scaling", "distance_speed_scaler", mono=True)
    s.arrow([(left, 538), (left, 562)])
    s.card(A, 562, FULL, H, "timer", "Trajectory relay", "jtc_servo_relay", key=True, mono=True,
           value=("0.38 m/s", "tool limit"))

    link(640, "plug", "rosbridge", "WebSocket 9090", [("targets", "50 Hz")], [("joints", "50 Hz"), ("status",)])

    s.pane(P, 712, PW, 138, "EGM bridge", "python", "Windows and Linux", ("windows", "linux"))
    s.card(A, 772, CW, H, "shield-check", "Command guard")
    s.card(B, 772, CW, H, "lock", "Hold pose", "without a command")

    link(850, "radio", "EGM", "UDP 6515", [("targets", "250 Hz")], [("joints", "250 Hz"), ("motor state",)])

    s.pane(P, 922, PW, 138, "ABB OmniCore", "abb", "GoFa CRB 15000")
    s.card(A, 982, CW, H, "file-code", "RAPID loop")
    s.card(B, 982, CW, H, "shield", "SafeMove", "independent")
    return s


def speed_scaling(theme: str) -> Svg:
    s = Svg(W, 324, theme, "Speed factor over distance: zero up to 1.1 m, rising linearly to the set maximum at 2.5 m")
    s.pane(14, 14, W - 28, 296, "Speed by distance", "ruler")
    x0, y0, y1 = 72, 262, 92
    px = lambda d: x0 + d * 134          # noqa: E731
    s.rect(px(0), y1, px(1.1) - px(0), y0 - y1, fill=s.c["card"], stroke=s.c["card_line"], r=0)
    s.path(f"M{x0} {y0} H{px(3.4)}", "back", 1.5)
    s.path(f"M{x0} {y0} V{y1 - 10}", "back", 1.5)
    s.path(f"M{px(2.5)} {y1} V{y0}", "back", 1, dashed=True)
    s.path(f"M{px(0)} {y0} H{px(1.1)} L{px(2.5)} {y1} H{px(3.4)}", "go", 3)
    s.icon("hand", px(0.55) - 14, 138, 28, "stop")
    s.text(px(0.55), 192, "Stop", CARD, "stop", 600, "middle")
    s.text(px(1.62), 136, "Slower", CARD, "strong", 600, "middle")
    s.text(px(2.96), 136, "Full speed", CARD, "strong", 600, "middle")
    for d, t in ((1.1, "1.1 m"), (2.5, "2.5 m")):
        s.text(px(d), y0 + 26, t, 17, "strong", 700, "middle")
    s.text(x0, y0 + 25, "0", DETAIL, "muted", anchor="middle")
    s.text(px(3.4), y0 + 25, "distance", DETAIL, "muted", anchor="end")
    s.text(x0 - 9, y1 + 6, "max", DETAIL, "muted", anchor="end")
    return s


def modes(theme: str) -> Svg:
    s = Svg(W, 340, theme, "Two modes: AUTO drives the taught path with distance scaling, MANUAL moves only after OK")
    for x, title, logo, steps in (
            (14, "AUTO", "repeat", (("mouse-pointer-click", "Press Automatik", ""),
                                    ("house", "Drive home", ""),
                                    ("route", "Run the path", "speed by distance"))),
            (287, "MANUAL", "hand-grab", (("ghost", "Drag the ghost", "robot stands still"),
                                          ("move-3d", "Check the pose", ""),
                                          ("square-check", "Press OK", "robot moves")))):
        s.pane(x, 14, 259, 312, title, logo)
        for i, (icon, a, b) in enumerate(steps):
            y = 74 + i * 87
            s.card(x + 10, y, 239, 64, icon, a, b, key=i == (0 if title == "AUTO" else 2))
            if i:
                s.arrow([(x + 129, y - 23), (x + 129, y)])
    return s


if __name__ == "__main__":
    for fn in (architecture, speed_scaling, modes):
        for theme in THEMES:
            p = OUT / f"{fn.__name__.replace('_', '-')}-{theme}.svg"
            p.write_text(fn(theme).render(), encoding="utf-8", newline="\n")
            print(p.relative_to(OUT.parent.parent).as_posix())
