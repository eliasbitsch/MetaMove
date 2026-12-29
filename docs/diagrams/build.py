# /// script
# requires-python = ">=3.10"
# ///
"""Draws the diagrams of the README and the documentation.

    python docs/diagrams/build.py        # writes docs/images/<name>-light.svg and -dark.svg

One source, two themes: GitHub picks the file through <picture> and prefers-color-scheme.
No dependencies. Numbers in the drawings are the defaults from the code; when they change
there (config/robot_profile.yaml, egm_bridge_servo.py), change them here too.
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / "images"
FONT = "ui-sans-serif, -apple-system, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "light": dict(pane="#f6f8fa", pane_line="#d8dee4", card="#ffffff", card_line="#dfe4ea",
                  strong="#1b2027", muted="#59636e", line="#7c8792", accent="#0f766e",
                  accent_soft="#e3f3f1", stop="#b42318", shadow="#1f2933", s1=0.10, s2=0.07),
    "dark": dict(pane="#161b22", pane_line="#2b323b", card="#21272f", card_line="#363e48",
                 strong="#eef1f4", muted="#a3adb8", line="#7f8b97", accent="#5cc4b8",
                 accent_soft="#1c3835", stop="#ff8f85", shadow="#000000", s1=0.45, s2=0.30),
}


class Svg:
    def __init__(self, w: int, h: int, theme: str, label: str) -> None:
        self.w, self.h, self.c, self.label = w, h, THEMES[theme], label
        self.parts: list[str] = []

    def rect(self, x, y, w, h, kind="card", r=10, stroke=None, fill=None, sw=1):
        c = self.c
        fill = fill or c[kind]
        stroke = stroke or c[f"{kind}_line"]
        flt = ' filter="url(#depth)"' if kind == "card" else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="{sw}"{flt}/>')

    def text(self, x, y, s, size=14, color="strong", weight=400, anchor="start", mono=False):
        self.parts.append(f'<text x="{x}" y="{y}" font-family="{MONO if mono else FONT}" font-size="{size}" '
                          f'font-weight="{weight}" fill="{self.c.get(color, color)}" text-anchor="{anchor}">'
                          f'{escape(s)}</text>')

    def card(self, x, y, w, h, title, lines=(), accent=False, mono=False):
        self.rect(x, y, w, h, stroke=self.c["accent"] if accent else None, sw=1.5 if accent else 1)
        ty = y + (h - 19 * len(lines)) / 2 + 5
        self.text(x + w / 2, ty, title, 15 if not mono else 14, weight=600, anchor="middle", mono=mono)
        for i, ln in enumerate(lines):
            self.text(x + w / 2, ty + 19 * (i + 1), ln, 13, "muted", anchor="middle")

    def pane(self, x, y, w, h, title, where=""):
        self.rect(x, y, w, h, "pane", r=14)
        self.text(x + 18, y + 27, title, 16, weight=650)
        if where:
            self.text(x + w - 18, y + 27, where, 13, "muted", anchor="end")

    def arrow(self, pts, color="line", dashed=False, sw=2):
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        dash = ' stroke-dasharray="5 5"' if dashed else ""
        self.parts.append(f'<path d="{d}" fill="none" stroke="{self.c[color]}" stroke-width="{sw}" '
                          f'stroke-linejoin="round" marker-end="url(#a-{color})"{dash}/>')

    def path(self, d, color="accent", sw=2.5, dashed=False, fill="none"):
        dash = ' stroke-dasharray="4 5"' if dashed else ""
        self.parts.append(f'<path d="{d}" fill="{fill}" stroke="{self.c[color]}" stroke-width="{sw}" '
                          f'stroke-linecap="round" stroke-linejoin="round"{dash}/>')

    def render(self) -> str:
        c = self.c
        marks = "".join(
            f'<marker id="a-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0 1 L9 5 L0 9 z" fill="{c[k]}"/></marker>'
            for k in ("line", "accent", "stop"))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
                f'height="{self.h}" role="img" aria-label="{escape(self.label, {chr(34): "&quot;"})}">'
                f'<defs>{marks}<filter id="depth" x="-10%" y="-20%" width="120%" height="150%">'
                f'<feDropShadow dx="0" dy="1" stdDeviation="1" flood-color="{c["shadow"]}" flood-opacity="{c["s1"]}"/>'
                f'<feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="{c["shadow"]}" flood-opacity="{c["s2"]}"/>'
                f'</filter></defs>' + "".join(self.parts) + "</svg>\n")


def architecture(theme: str) -> Svg:
    s = Svg(720, 902, theme, "MetaMove chain: Quest 3 app, ROS 2 in Docker, EGM bridge, OmniCore controller, "
                             "with the protocol and rate of every link")
    L, W = 10, 700
    down, up = 230, 490

    def link(y, h, proto, down_lines, up_lines):
        s.arrow([(down, y), (down, y + h)], "accent")
        s.arrow([(up, y + h), (up, y)], "line")
        for i, ln in enumerate(down_lines):
            s.text(down - 14, y + h / 2 + 5 + 18 * (i - (len(down_lines) - 1) / 2), ln, 13, "strong", anchor="end")
        s.text((down + up) / 2, y + h / 2 - 4, proto[0], 14, "strong", 600, "middle")
        s.text((down + up) / 2, y + h / 2 + 15, proto[1], 13, "muted", anchor="middle")
        for i, ln in enumerate(up_lines):
            s.text(up + 14, y + h / 2 + 5 + 18 * (i - (len(up_lines) - 1) / 2), ln, 13, "muted")

    s.pane(L, 10, W, 122, "Meta Quest 3", "Unity 6, passthrough, hand tracking")
    s.card(28, 52, 208, 62, "Distance to robot", ["head to QR-anchored base"])
    s.card(256, 52, 208, 62, "Ghost robot", ["drag, preview, press OK"])
    s.card(484, 52, 208, 62, "HUD and twin", ["status, speed, real pose"])

    link(132, 86, ("ROS-TCP", "TCP 10000"), ["distance 20 Hz", "ghost target, OK", "start, home, mode"],
         ["joint feedback 50 Hz", "speed factor", "status and reason"])

    s.pane(L, 218, W, 300, "ROS 2 Jazzy", "Docker in WSL2 or Linux")
    s.card(28, 262, 208, 66, "distance_speed_scaler", ["1.1 m stop, 2.5 m full"], mono=True)
    s.card(256, 262, 208, 66, "dpp_playback", ["AUTO: taught path"], mono=True)
    s.card(484, 262, 208, 66, "preview_confirm", ["MANUAL: ghost, then OK"], mono=True)
    s.card(256, 358, 436, 52, "MoveIt 2 move_group", ["plans, IK, collision check"])
    s.card(28, 446, 664, 56, "jtc_servo_relay", ["replays the trajectory at live_speed, TCP speed capped at 0.38 m/s"],
           accent=True, mono=True)
    s.arrow([(360, 328), (360, 358)], "accent")
    s.arrow([(588, 328), (588, 358)], "accent")
    s.arrow([(474, 410), (474, 446)], "accent")
    s.arrow([(132, 328), (132, 446)], "accent")
    s.text(146, 392, "live_speed 0..1", 13, "strong")

    link(518, 80, ("rosbridge", "WebSocket 9090"), ["joint targets 50 Hz", "/servo_node/commands"],
         ["/joint_states 50 Hz", "bridge status"])

    s.pane(L, 598, W, 96, "EGM bridge", "Python, native on Windows or Linux")
    s.card(28, 638, 320, 42, "Command guard: jumps, stale, motors off")
    s.card(372, 638, 320, 42, "No command: echo the measured pose")

    link(694, 80, ("EGM, protobuf", "UDP 6515, 250 Hz"), ["joint correction (deg)"], ["measured joints", "RAPID and motor state"])

    s.pane(L, 774, W, 118, "ABB OmniCore, GoFa CRB 15000", "RobotWare 7.20, EGM option")
    s.card(28, 816, 320, 60, "MetaMoveJointStream.mod", ["EGMActJoint, EGMRunJoint, 4 ms"], mono=True)
    s.card(372, 816, 320, 60, "SafeMove", ["independent of this software"])
    return s


def speed_scaling(theme: str) -> Svg:
    s = Svg(720, 330, theme, "Speed factor over distance: zero up to 1.1 m, rising linearly to the set maximum at 2.5 m")
    s.pane(10, 10, 700, 310, "Speed follows the distance", "defaults in config/robot_profile.yaml")
    x0, y0, y1 = 80, 252, 84
    px = lambda d: x0 + d * 176          # noqa: E731
    s.rect(px(0), y1, px(1.1) - px(0), y0 - y1, fill=s.c["card"], stroke=s.c["card_line"], r=0)
    s.path(f"M{x0} {y0} H{px(3.4)}", "line", 1.5)
    s.path(f"M{x0} {y0} V{y1 - 10}", "line", 1.5)
    s.path(f"M{px(2.5)} {y1} V{y0}", "line", 1, dashed=True)
    s.path(f"M{px(0)} {y0} H{px(1.1)} L{px(2.5)} {y1} H{px(3.4)}", "accent", 3)
    s.text(px(0.55), 160, "Stop", 16, "stop", 650, "middle")
    s.text(px(0.55), 181, "at once, no ramp", 13, "muted", anchor="middle")
    s.text(px(1.62), 118, "Slower", 15, "strong", 600, "middle")
    s.text(px(1.62), 138, "the closer you are", 13, "muted", anchor="middle")
    s.text(px(2.95), 118, "Full speed", 15, "strong", 600, "middle")
    s.text(px(2.95), 138, "up to the set limit", 13, "muted", anchor="middle")
    for d, t in ((0, "0 m"), (1.1, "1.1 m"), (2.5, "2.5 m")):
        s.text(px(d), y0 + 22, t, 13, "strong", anchor="middle")
    s.text(px(3.4), y0 + 22, "distance", 13, "muted", anchor="end")
    s.text(x0 - 10, y0 + 4, "0", 13, "muted", anchor="end")
    s.text(x0 - 10, y1 + 5, "max", 13, "muted", anchor="end")
    s.text(28, 306, "No distance for 0.5 s (headset off, tracking lost): stop. Speeding up is limited to 0.6 per second.",
           13, "muted")
    return s


def modes(theme: str) -> Svg:
    s = Svg(720, 300, theme, "Two modes: AUTO drives the taught path with distance scaling, MANUAL moves only after OK")
    s.pane(10, 10, 342, 280, "AUTO")
    s.pane(368, 10, 342, 280, "MANUAL")
    for x, steps in ((28, (("Press Automatik", "nothing moves before"), ("Home, then the path", "taught waypoints, loop"),
                           ("Distance sets the speed", "headset off: path pauses"))),
                     (386, (("Drag the ghost", "the real robot stands still"), ("Inverse kinematics, box", "the ghost shows the result"),
                            ("Press OK", "straight line, then hold")))):
        for i, (a, b) in enumerate(steps):
            y = 52 + i * 78
            s.card(x, y, 306, 58, a, [b], accent=i == (0 if x == 28 else 2))
            if i:
                s.arrow([(x + 153, y - 20), (x + 153, y)], "accent")
    return s


if __name__ == "__main__":
    for fn in (architecture, speed_scaling, modes):
        for theme in THEMES:
            p = OUT / f"{fn.__name__.replace('_', '-')}-{theme}.svg"
            p.write_text(fn(theme).render(), encoding="utf-8", newline="\n")
            print(p.relative_to(OUT.parent.parent))
