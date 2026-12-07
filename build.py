"""Builds the GitHub profile art from sprites.json (exported from the Figma
character file, boards 24-28):
  hero.svg     Daniel coding at a laptop while a terminal beside him fills in
  moments.svg  a small loop through a few of the 51 moments
Pure SVG + SMIL so it animates inside GitHub's <img> (no scripts, no
external fonts). Run: python3 build.py"""

import json
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "assets"
SPR = json.loads((HERE / "sprites.json").read_text())
PAL = SPR["pal"]
CYCLE = 14.0          # seconds for the whole loop
TYPE_MS = 0.075       # per typed character
P = 8                 # px per sprite pixel

BG, PANEL, BORDER = "#0d1117", "#161b22", "#30363d"
SKIN, EYE, ACCENT = PAL["S"], PAL["E"], PAL["Y"]
TXT, MUTED, PATH, OK = "#e6edf3", "#8b949e", "#8fb0f0", "#3fb950"

# Terminal script: (kind, text). "cmd" is typed, "out" appears at once.
SCRIPT = [
    ("cmd", "whoami"),
    ("out", [("Daniel Lim. I plan it, build it and ship it.", TXT)]),
    ("cmd", "ls ~/projects"),
    ("out", [("marshmallow  quadly  rustyfinder  orbit  dopamine-zero", PATH)]),
    ("cmd", "git push origin main"),
    ("out", [("✓ ", OK), ("another one shipped", MUTED)]),
    ("cmd", "echo $MOTTO"),
    ("out", [("let me make something cool", ACCENT)]),
]

FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"
FS, ADV, LH = 15, 9.05, 25


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def rects(rows, ox, oy, p=P, skip="."):
    """One rect per run of a colour on a row."""
    out = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            c, j = row[x], x
            while j < len(row) and row[j] == c:
                j += 1
            if c not in skip:
                out.append(f'<rect x="{ox + x * p}" y="{oy + y * p}" width="{(j - x) * p}" height="{p}" fill="{PAL[c]}"/>')
            x = j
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

    # ---- Daniel at the laptop -----------------------------------------
    rows = SPR["coding"]
    ox, oy = (300 - len(rows[0]) * P) // 2, (H - len(rows) * P) // 2
    parts = [rects(rows, ox, oy, skip=".E")]
    eyes = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == "E"]

    # eyes: on the laptop while typing, glance right at the terminal while
    # output shows, blink now and then
    out_windows = [(s, s + 0.9) for k, _, s, _ in lines if k == "out"]
    blinks = [(2.9, 3.03), (end + 1.2, end + 1.33), (end + 1.5, end + 1.63)]
    def eye_rects(dx=0, low_only=False):
        bottom = max(y for _, y in eyes)
        return "".join(f'<rect x="{ox + (x + dx) * P}" y="{oy + y * P}" width="{P}" height="{P}" fill="{EYE}"/>'
                       for x, y in eyes if not low_only or y == bottom)
    # the skin under a glancing eye
    skin = "".join(f'<rect x="{ox + x * P}" y="{oy + y * P}" width="{P}" height="{P}" fill="{SKIN}"/>' for x, y in eyes)
    center_w, cur = [], 0.0
    for a, b in sorted(out_windows + blinks):
        if a > cur:
            center_w.append((cur, a))
        cur = max(cur, b)
    center_w.append((cur, CYCLE))
    parts.append(skin)
    parts.append(f'<g visibility="hidden">{eye_rects()}{visibility(center_w)}</g>')
    parts.append(f'<g visibility="hidden">{eye_rects(dx=1)}{visibility(out_windows)}</g>')
    parts.append(f'<g visibility="hidden">{eye_rects(low_only=True)}{visibility(blinks)}</g>')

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
    prompt = [("~ ", PATH), ("$ ", ACCENT)]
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
        f'<rect width="{ADV:.2f}" height="18" fill="{ACCENT}" opacity="0.85">'
        f'<animate attributeName="x" dur="{CYCLE}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{";".join(f"{x:.2f}" for x in xs)}"/>'
        f'<animate attributeName="y" dur="{CYCLE}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{";".join(f"{y:.2f}" for y in ys)}"/>'
        f'<animate attributeName="opacity" dur="1s" repeatCount="indefinite" calcMode="discrete" keyTimes="0;0.5" values="0.85;0"/>'
        f'</rect>'
    )
    term.append(caret)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="3606, Daniel's pixel alter ego, coding at a laptop while a terminal fills in">
<title>Daniel Lim and 3606</title>
<rect width="{W}" height="{H}" rx="16" fill="{BG}"/>
<g shape-rendering="crispEdges">{"".join(parts)}</g>
<g font-family="{FONT}" font-size="{FS}">{"".join(term)}</g>
</svg>
'''
    return svg


def moments(step=1.4):
    """A few of the 51 moments, one after another, on a transparent square."""
    p, n = 3, len(SPR["cycle"])
    side = 48 * p
    dur = step * n
    frames = []
    for i, (name, rows) in enumerate(SPR["cycle"]):
        a, b = i / n, (i + 1) / n
        kt = f"0;{a:.4f};{b:.4f}" if i else f"0;{b:.4f}"
        vals = "hidden;visible;hidden" if i else "visible;hidden"
        frames.append(f'<g>{rects(rows, 0, 0, p)}<animate attributeName="visibility" dur="{dur}s" '
                      f'repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/></g>')
    names = ", ".join(n for n, _ in SPR["cycle"])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}" width="{side}" height="{side}" role="img" aria-label="3606, Daniel's pixel alter ego, in a few moments: {names}">
<g shape-rendering="crispEdges">{"".join(frames)}</g>
</svg>
'''


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "hero.svg").write_text(hero())
    (OUT / "moments.svg").write_text(moments())
    print("wrote", *sorted(p.name for p in OUT.iterdir()))
