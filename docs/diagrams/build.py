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

    def card(self, x, y, w, h, icon, title, sub, key=False, mono=False):
        """Glyph on the left, title and one line of explanation. key: the card that matters most."""
        self.rect(x, y, w, h, fill=self.c["key"] if key else None, stroke=self.c["key_line"] if key else None)
        self.icon(icon, x + 14, y + h / 2 - 12, 24)
        self.text(x + 51, y + h / 2 - 4, title, 15 if mono else 16, weight=600, mono=mono)
        self.text(x + 51, y + h / 2 + 16, sub, 15, "muted")

    def pane(self, x, y, w, h, title, logo=None, side="", side_logos=()):
        self.rect(x, y, w, h, "pane", r=12)
        if logo:
            self.icon(logo, x + 16, y + 14, 28, logo if logo in self.c else "glyph")
        self.text(x + (56 if logo else 16), y + 34, title, 18, weight=650)
        right = x + w - 16
        for name in reversed(side_logos):
            self.icon(name, right - 21, y + 18, 21, name if name in self.c else "glyph")
            right -= 30
        if side:
            self.text(right, y + 34, side, 15, "muted", anchor="end")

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
    s = Svg(W, 1112, theme, "MetaMove chain: Quest 3 app, ROS 2 in Docker, EGM bridge, OmniCore controller, "
                            "with the protocol and rate of every link")
    P, PW = 14, W - 28                      # panes
    A, CW, B = 28, 246, 286                 # two columns of cards
    FULL = B + CW - A
    down, up = 184, 376

    def link(y, icon, name, port, down_lines, up_lines, h=88):
        s.arrow([(down, y), (down, y + h)])
        s.arrow([(up, y + h), (up, y)], "back", dashed=True)
        s.icon(icon, W / 2 - 11, y + 7, 22)
        s.text(W / 2, y + 48, name, 16, "strong", 600, "middle")
        s.text(W / 2, y + 68, port, 15, "muted", anchor="middle")
        for x, lines, anchor, color in ((down - 14, down_lines, "end", "strong"), (up + 14, up_lines, "start", "muted")):
            for i, ln in enumerate(lines):
                s.text(x, y + h / 2 + 5 + 20 * (i - (len(lines) - 1) / 2), ln, 15, color, anchor=anchor)

    s.pane(P, 14, PW, 172, "Meta Quest 3", "meta", "Unity 6", ("unity",))
    for i, (icon, title, sub) in enumerate((("ruler", "Head distance", "to the robot base"),
                                            ("ghost", "Ghost robot", "drag, press OK"),
                                            ("gauge", "HUD", "speed, reason"))):
        x = 28 + i * 171
        s.rect(x, 72, 162, 100)
        s.icon(icon, x + 68, 86, 26)
        s.text(x + 81, 138, title, 16, weight=600, anchor="middle")
        s.text(x + 81, 159, sub, 15, "muted", anchor="middle")

    link(186, "cable", "ROS-TCP", "TCP 10000", ["distance 20 Hz", "ghost, OK", "start, home"],
         ["joints 50 Hz", "speed factor", "status, reason"])

    s.pane(P, 274, PW, 408, "ROS 2 Jazzy", "ros", "Docker", ("docker",))
    s.card(A, 332, CW, 62, "repeat", "dpp_playback", "AUTO: taught path", mono=True)
    s.card(B, 332, CW, 62, "square-check", "preview_confirm", "MANUAL: after OK", mono=True)
    s.arrow([(151, 394), (151, 422)])
    s.arrow([(409, 394), (409, 422)])
    s.card(A, 422, FULL, 62, "route", "MoveIt 2", "plans the path, solves IK, checks for collisions")
    s.card(A, 512, CW, 62, "ruler", "distance_speed_scaler", "0 at 1.1 m, full 2.5 m", mono=True)
    s.arrow([(409, 484), (409, 606)])
    s.text(423, 549, "trajectory", 15, "muted")
    s.arrow([(151, 574), (151, 606)])
    s.text(165, 595, "live_speed 0..1", 15, "muted")
    s.card(A, 606, FULL, 62, "timer", "jtc_servo_relay", "plays it at live_speed, tool at most 0.38 m/s", key=True, mono=True)

    link(682, "plug", "rosbridge", "WebSocket 9090", ["joint targets", "50 Hz"], ["joint states 50 Hz", "bridge status"])

    s.pane(P, 770, PW, 134, "EGM bridge", "python", "Windows and Linux", ("windows", "linux"))
    s.card(A, 828, CW, 62, "shield-check", "Command guard", "blocks jumps, old data")
    s.card(B, 828, CW, 62, "lock", "Hold", "no command: same pose")

    link(904, "radio", "EGM", "UDP 6515", ["joint targets", "250 Hz"], ["measured joints", "motor state"], h=76)

    s.pane(P, 980, PW, 118, "ABB OmniCore, GoFa CRB 15000", "abb", "RobotWare 7.20")
    s.card(A, 1034, CW, 52, "file-code", "RAPID", "one loop in joint EGM")
    s.card(B, 1034, CW, 52, "shield", "SafeMove", "independent of MetaMove")
    return s


def speed_scaling(theme: str) -> Svg:
    s = Svg(W, 356, theme, "Speed factor over distance: zero up to 1.1 m, rising linearly to the set maximum at 2.5 m")
    s.pane(14, 14, W - 28, 328, "Speed follows the distance", "ruler")
    x0, y0, y1 = 72, 262, 96
    px = lambda d: x0 + d * 134          # noqa: E731
    s.rect(px(0), y1, px(1.1) - px(0), y0 - y1, fill=s.c["card"], stroke=s.c["card_line"], r=0)
    s.path(f"M{x0} {y0} H{px(3.4)}", "back", 1.5)
    s.path(f"M{x0} {y0} V{y1 - 10}", "back", 1.5)
    s.path(f"M{px(2.5)} {y1} V{y0}", "back", 1, dashed=True)
    s.path(f"M{px(0)} {y0} H{px(1.1)} L{px(2.5)} {y1} H{px(3.4)}", "go", 3)
    s.icon("hand", px(0.55) - 12, 128, 24, "stop")
    s.text(px(0.55), 178, "Stop", 17, "stop", 650, "middle")
    s.text(px(0.55), 199, "at once, no ramp", 15, "muted", anchor="middle")
    s.text(px(1.6), 122, "Slower", 16, "strong", 600, "middle")
    s.text(px(1.6), 143, "when closer", 15, "muted", anchor="middle")
    s.text(px(2.96), 132, "Full speed", 16, "strong", 600, "middle")
    s.text(px(2.96), 153, "up to the limit", 15, "muted", anchor="middle")
    for d, t in ((0, "0 m"), (1.1, "1.1 m"), (2.5, "2.5 m")):
        s.text(px(d), y0 + 23, t, 15, "strong", anchor="middle")
    s.text(px(3.4), y0 + 23, "distance", 15, "muted", anchor="end")
    s.text(x0 - 9, y0 + 5, "0", 15, "muted", anchor="end")
    s.text(x0 - 9, y1 + 6, "max", 15, "muted", anchor="end")
    s.text(30, 322, "No distance for 0.5 s (headset off, tracking lost): the robot stops.", 15, "muted")
    return s


def modes(theme: str) -> Svg:
    s = Svg(W, 326, theme, "Two modes: AUTO drives the taught path with distance scaling, MANUAL moves only after OK")
    for x, title, logo, steps in (
            (14, "AUTO", "repeat", (("mouse-pointer-click", "Press Automatik", "nothing moves before"),
                                    ("house", "Home, then path", "taught points, loop"),
                                    ("ruler", "Distance", "sets the speed"))),
            (287, "MANUAL", "hand-grab", (("ghost", "Drag the ghost", "the robot stands still"),
                                          ("move-3d", "Check", "IK, working area"),
                                          ("square-check", "Press OK", "straight line, then hold")))):
        s.pane(x, 14, 259, 298, title, logo)
        for i, (icon, a, b) in enumerate(steps):
            y = 68 + i * 82
            s.card(x + 10, y, 239, 60, icon, a, b, key=i == (0 if title == "AUTO" else 2))
            if i:
                s.arrow([(x + 129, y - 22), (x + 129, y)])
    return s


if __name__ == "__main__":
    for fn in (architecture, speed_scaling, modes):
        for theme in THEMES:
            p = OUT / f"{fn.__name__.replace('_', '-')}-{theme}.svg"
            p.write_text(fn(theme).render(), encoding="utf-8", newline="\n")
            print(p.relative_to(OUT.parent.parent).as_posix())
