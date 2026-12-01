"""Builds the GitHub profile hero: the portfolio octopus typing at a keyboard
while a terminal beside it fills in. Pure SVG + SMIL so it animates inside
GitHub's <img> (no scripts, no external fonts). Run: python3 build.py"""

from pathlib import Path

OUT = Path(__file__).parent / "assets"
CYCLE = 14.0          # seconds for the whole loop
TYPE_MS = 0.075       # per typed character
P = 12                # px per sprite pixel

BG, PANEL, BORDER = "#0d1117", "#161b22", "#30363d"
HOOD, BODY, EYE = "#3b5998", "#f4977f", "#25242b"
KEY, KEY_HI, KEY_LIT = "#9aa0a6", "#c9ced3", "#8fb0f0"
TXT, MUTED, PATH, OK = "#e6edf3", "#8b949e", "#8fb0f0", "#3fb950"

# Same sprite as src/components/mascot/poses.js `typing`, minus the leg row
# (row 8), which is drawn per frame below.
BASE = [
    "...BBBBBBB...",
    "..BBBBBBBBB..",
    "..BSSSSSSSB..",
    "..BSSSSSSSB..",
    "..BSSSSSSSB..",
    ".BBBBBBBBBBB.",
    ".SBBBBBBBBBS.",
    ".S.S.S.S.S.S.",
    ".............",
    "ggggggggggggg",
    "gGgGgGgGgGgGg",
]
LEGS_TYPING = ["...S...S.....", ".....S...S...", "...S.....S...", ".....S.S....."]
LEGS_IDLE = "....S...S...."
EYES = {"center": (3, 7), "right": (4, 8)}

# Terminal script: (kind, text). "cmd" is typed, "out" appears at once.
SCRIPT = [
    ("cmd", "whoami"),
    ("out", [("Daniel Lim. I plan it, build it and ship it.", TXT)]),
    ("cmd", "ls ~/projects"),
    ("out", [("marshmallow  quadly  rustyfinder  orbit  dopamine-zero", PATH)]),
    ("cmd", "git push origin main"),
    ("out", [("✓ ", OK), ("another one shipped", MUTED)]),
    ("cmd", "echo $MOTTO"),
    ("out", [("let me make something cool", BODY)]),
]

FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
FS, ADV, LH = 15, 9.05, 25


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def rects(rows, ox, oy, pal, skip_dot=True):
    out = []
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c == "." and skip_dot:
                continue
            out.append(f'<rect x="{ox + x * P}" y="{oy + y * P}" width="{P}" height="{P}" fill="{pal[c]}"/>')
    return "".join(out)


def visibility(windows, total=CYCLE):
    """SMIL discrete visibility over the cycle for a list of (start, end)."""
    times, vals = [0.0], ["hidden"]
    for a, b in sorted(windows):
        times += [a, b]
        vals += ["visible", "hidden"]
    # collapse duplicate times (later wins), keep 0..1 keyTimes
    pts = {}
    for t, v in zip(times, vals):
        pts[round(min(max(t, 0), total), 4)] = v
    ks = sorted(pts)
    kt = ";".join(f"{k / total:.5f}" for k in ks)
    vs = ";".join(pts[k] for k in ks)
    return (f'<animate attributeName="visibility" dur="{total}s" repeatCount="indefinite" '
            f'calcMode="discrete" keyTimes="{kt}" values="{vs}"/>')


def build_timeline():
    """Walk the script and return line placements plus typing/idle windows."""
    t, lines, typing = 0.8, [], []
    for kind, payload in SCRIPT:
        if kind == "cmd":
            n = len(payload)
            lines.append(("cmd", payload, t, TYPE_MS))
            typing.append((t, t + n * TYPE_MS))
            t += n * TYPE_MS + 0.35
        else:
            lines.append(("out", payload, t, 0))
            t += 1.1
    end = t
    return lines, typing, end


def hero():
    W, H = 880, 340
    lines, typing, end = build_timeline()
    assert end < CYCLE - 2, end

    # ---- octopus -------------------------------------------------------
    ox, oy = 60, 104
    pal = {"B": HOOD, "S": BODY, "E": EYE, "g": KEY, "G": KEY_HI}
    parts = [rects(BASE, ox, oy, pal)]

    # leg frames: cycle through typing frames while typing, idle otherwise
    frame_windows = {i: [] for i in range(len(LEGS_TYPING))}
    idle_windows, step = [], 0.15
    cur = 0.0
    for a, b in typing:
        if a > cur:
            idle_windows.append((cur, a))
        t, i = a, 0
        while t < b:
            frame_windows[i % 4].append((t, min(t + step, b)))
            t += step
            i += 1
        cur = b
    idle_windows.append((cur, CYCLE))

    for i, legs in enumerate(LEGS_TYPING):
        g = rects([legs], ox, oy + 8 * P, pal)
        # light the key under each leg
        for x, c in enumerate(legs):
            if c == "S":
                g += f'<rect x="{ox + x * P}" y="{oy + 10 * P}" width="{P}" height="{P}" fill="{KEY_LIT}"/>'
        parts.append(f'<g visibility="hidden">{g}{visibility(frame_windows[i])}</g>')
    parts.append(f'<g visibility="hidden">{rects([LEGS_IDLE], ox, oy + 8 * P, pal)}{visibility(idle_windows)}</g>')

    # eyes: look at the screen (right) while output shows, blink now and then
    out_windows = [(s, s + 0.9) for k, _, s, _ in lines if k == "out"]
    blinks = [(2.9, 3.03), (end + 1.2, end + 1.33), (end + 1.5, end + 1.63)]
    def eye_rects(cols, rows=(3, 4)):
        return "".join(f'<rect x="{ox + c * P}" y="{oy + r * P}" width="{P}" height="{P}" fill="{EYE}"/>'
                       for c in cols for r in rows)
    center_w = []
    cur = 0.0
    for a, b in sorted(out_windows + blinks):
        if a > cur:
            center_w.append((cur, a))
        cur = max(cur, b)
    center_w.append((cur, CYCLE))
    parts.append(f'<g visibility="hidden">{eye_rects(EYES["center"])}{visibility(center_w)}</g>')
    parts.append(f'<g visibility="hidden">{eye_rects(EYES["right"])}{visibility(out_windows)}</g>')
    parts.append(f'<g visibility="hidden">{eye_rects(EYES["center"], rows=(4,))}{visibility(blinks)}</g>')

    # desk line under the keyboard
    parts.append(f'<rect x="{ox - 24}" y="{oy + 11 * P + 4}" width="{13 * P + 48}" height="4" rx="2" fill="{BORDER}"/>')

    # ---- terminal ------------------------------------------------------
    tx, ty, tw, th = 300, 28, 552, 284
    term = [
        f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="10" fill="{PANEL}" stroke="{BORDER}"/>',
        f'<path d="M{tx} {ty + 34}h{tw}" stroke="{BORDER}"/>',
    ]
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"]):
        term.append(f'<circle cx="{tx + 20 + i * 18}" cy="{ty + 17}" r="5.5" fill="{c}"/>')
    term.append(f'<text x="{tx + tw / 2}" y="{ty + 22}" fill="{MUTED}" font-size="12" text-anchor="middle">daniel — zsh</text>')

    lx, ly = tx + 20, ty + 62
    prompt = [("~ ", PATH), ("$ ", BODY)]
    plen = sum(len(s) for s, _ in prompt)

    def spans(segs, x0):
        out, x = [], x0
        for s, col in segs:
            xs = " ".join(f"{x + j * ADV:.2f}" for j in range(len(s)))
            out.append(f'<tspan x="{xs}" fill="{col}">{esc(s)}</tspan>')
            x += len(s) * ADV
        return "".join(out)

    caret_moves = []  # (time, x, y) for the block cursor
    for idx, (kind, payload, start, per) in enumerate(lines):
        y = ly + idx * LH
        if kind == "cmd":
            # prompt appears with the line, command is revealed char by char
            term.append(f'<g visibility="hidden"><text y="{y}">{spans(prompt, lx)}</text>{visibility([(0 if idx == 0 else start - 0.25, CYCLE)])}</g>')
            cid = f"c{idx}"
            n = len(payload)
            cx = lx + plen * ADV
            kt = ";".join(f"{(start + j * per) / CYCLE:.5f}" for j in range(n + 1))
            ws = ";".join(f"{j * ADV:.2f}" for j in range(n + 1))
            term.append(
                f'<clipPath id="{cid}"><rect x="{cx}" y="{y - 18}" height="26" width="0">'
                f'<animate attributeName="width" dur="{CYCLE}s" repeatCount="indefinite" calcMode="discrete" '
                f'keyTimes="0;{kt}" values="0;{ws}"/></rect></clipPath>'
            )
            term.append(f'<g clip-path="url(#{cid})"><text y="{y}">{spans([(payload, TXT)], cx)}</text></g>')
            caret_moves.append((start - 0.25, cx, y, 0, 0))
            caret_moves.append((start, cx, y, n, per))
        else:
            term.append(f'<g visibility="hidden"><text y="{y}">{spans(payload, lx)}</text>{visibility([(start, CYCLE)])}</g>')

    # final prompt + blinking cursor
    fy = ly + len(lines) * LH
    term.append(f'<g visibility="hidden"><text y="{fy}">{spans(prompt, lx)}</text>{visibility([(end - 0.2, CYCLE)])}</g>')
    caret_moves.append((end - 0.2, lx + plen * ADV, fy, 0, 0))

    # caret position track (discrete), blink only while resting
    times, xs, ys = [], [], []
    for (t0, x0, y0, n, per) in caret_moves:
        for j in range(n + 1):
            times.append(t0 + j * per)
            xs.append(x0 + j * ADV)
            ys.append(y0 - 14)
    times = [0.0] + times
    xs = [xs[0]] + xs
    ys = [ys[0]] + ys
    kt = ";".join(f"{t / CYCLE:.5f}" for t in times)
    caret = (
        f'<rect width="{ADV:.2f}" height="18" fill="{BODY}" opacity="0.85">'
        f'<animate attributeName="x" dur="{CYCLE}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{";".join(f"{x:.2f}" for x in xs)}"/>'
        f'<animate attributeName="y" dur="{CYCLE}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{";".join(f"{y:.2f}" for y in ys)}"/>'
        f'<animate attributeName="opacity" dur="1s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;0.5" values="0.85;0"/>'
        f'</rect>'
    )
    term.append(caret)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="A pixel octopus in a blue hoodie typing at a keyboard while a terminal fills in">
<title>Daniel Lim</title>
<rect width="{W}" height="{H}" rx="16" fill="{BG}"/>
<g shape-rendering="crispEdges">{"".join(parts)}</g>
<g font-family="{FONT}" font-size="{FS}">{"".join(term)}</g>
</svg>
'''
    return svg


def avatar():
    """Square, typing-only loop: usable as a GitHub avatar source or a small badge."""
    s = 13 * P + 2 * 24
    ox, oy = 24, 24 + 6
    pal = {"B": HOOD, "S": BODY, "E": EYE, "g": KEY, "G": KEY_HI}
    eyes = "".join(f'<rect x="{ox + c * P}" y="{oy + r * P}" width="{P}" height="{P}" fill="{EYE}"/>'
                   for c in EYES["center"] for r in (3, 4))
    frames = []
    for i, legs in enumerate(LEGS_TYPING):
        g = rects([legs], ox, oy + 8 * P, pal)
        for x, c in enumerate(legs):
            if c == "S":
                g += f'<rect x="{ox + x * P}" y="{oy + 10 * P}" width="{P}" height="{P}" fill="{KEY_LIT}"/>'
        kt = f"0;{i / 4:.2f};{(i + 1) / 4:.2f}" if i else "0;0.25"
        vals = "hidden;visible;hidden" if i else "visible;hidden"
        frames.append(f'<g>{g}<animate attributeName="visibility" dur="0.6s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/></g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s} {s}" width="{s}" height="{s}" role="img" aria-label="A pixel octopus in a blue hoodie typing">
<rect width="{s}" height="{s}" rx="20" fill="{BG}"/>
<g shape-rendering="crispEdges">{rects(BASE, ox, oy, pal)}{eyes}{"".join(frames)}</g>
</svg>
'''


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "hero.svg").write_text(hero())
    (OUT / "octopus-typing.svg").write_text(avatar())
    print("wrote", *sorted(p.name for p in OUT.iterdir()))
