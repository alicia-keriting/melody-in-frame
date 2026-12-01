#!/usr/bin/env python3
"""Render the make.fun entry image for "Melody in Frame: Show Your SYMPHONY Prelude Notes".

The entry is one 1024x1024 picture of the Your Melody section: the entrant's
eight notes drawn on the staff exactly the way symphony-opus.pages.dev draws
them (same step mapping, same staff geometry, same flag for a half beat) with
the Melody No. legible beside the title.

The melody itself is derived with the site's published Open Score recipe from
the 20-byte sheet address of this entry:

    seed    = b"make.fun melody-in-frame sheet of noble-puffin-66-1201 #300"
    address = keccak256(seed)[-20:]
    b       = keccak256(address)                     # 32 bytes
    note i  = SCALE[b[i] % 10]                       # C-major pentatonic, 2 octaves
    beats i = 0.5 if b[8+i] is even else 1.0         # 1 beat = 0.45 s

Run:  python3 generate/entry.py [outfile]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- data
# Derived once with the recipe above; kept literal so the picture the repo
# ships is exactly the picture this script draws.
SHEET_ADDRESS = "0x067521b94df6fec91d149b53b879757cea698bb9"
MELODY_NO = "782"
NOTES = [
    {"name": "A4", "midi": 69, "beats": 1.0},
    {"name": "C4", "midi": 60, "beats": 1.0},
    {"name": "D4", "midi": 62, "beats": 0.5},
    {"name": "E5", "midi": 76, "beats": 0.5},
    {"name": "E5", "midi": 76, "beats": 1.0},
    {"name": "G4", "midi": 67, "beats": 0.5},
    {"name": "G5", "midi": 79, "beats": 1.0},
    {"name": "C5", "midi": 72, "beats": 1.0},
]

# ---------------------------------------------------------------- palette
NAVY = (10, 17, 40)          # #0a1128  page ground
NAVY_GLOW = (24, 34, 70)     # centre lift behind the card
IVORY = (248, 243, 228)      # #f8f3e4  the card, the site's Ivory Score
IVORY_DEEP = (242, 234, 211)  # #f2ead3  staff panel
PANEL_EDGE = (223, 211, 178)
GOLD = (212, 175, 55)        # #d4af37
GOLD_DEEP = (168, 127, 31)   # #a87f1f  note heads
GOLD_INK = (122, 95, 22)     # #7a5f16
GOLD_PALE = (151, 131, 79)
INK = (20, 20, 20)           # #141414
INK_NAVY = (28, 36, 52)      # #1c2434
STAFF = (58, 54, 68)         # #3a3644
STEM = (46, 42, 34)          # #2e2a22
LABEL = (107, 90, 46)        # note names under the staff
MUTED = (94, 106, 124)       # #5e6a7c
CAPTION = (110, 98, 70)

# ---------------------------------------------------------------- geometry
SS = 2                        # supersample factor: draw at 2048, down to 1024
SIZE = 1024
W = H = SIZE * SS

FRAME_INSET = 32 * SS
CARD = (64 * SS, 96 * SS, 960 * SS, 928 * SS)
CARD_R = 28 * SS
PAD = 56 * SS                 # card content inset

PANEL = (120 * SS, 400 * SS, 904 * SS, 770 * SS)
PANEL_R = 16 * SS

STAFF_X0 = 150 * SS
STAFF_X1 = 874 * SS
STEP = 22 * SS                # one staff space
STAFF_TOP = (434 * SS)        # y of step 12 (ledger above the staff)

PC_STEP = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}

F = "/usr/share/fonts/truetype/noto/"
SANS = "/usr/share/fonts/truetype/dejavu/"
FONT_DISPLAY_BLACK = F + "NotoSerifDisplay-Black.ttf"
FONT_DISPLAY_BOLD = F + "NotoSerifDisplay-Bold.ttf"
FONT_DISPLAY_SEMI = F + "NotoSerifDisplay-SemiBold.ttf"
FONT_SANS_BOLD = SANS + "DejaVuSans-Bold.ttf"
FONT_SANS = SANS + "DejaVuSans.ttf"


def font(path: str, px: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, px * SS)


def step_of(midi: int) -> int:
    """The site's staff step: pitch class inside the octave, plus octaves of 7."""
    pc = midi % 12
    octave = midi // 12 - 1
    return (octave - 4) * 7 + PC_STEP[pc]


def y_of_step(step: int) -> int:
    return STAFF_TOP + (12 - step) * STEP


def tracked(draw: ImageDraw.ImageDraw, xy, text: str, fnt, fill, track: int, anchor: str = "la"):
    """Letter-spaced text; Pillow has no tracking, so place it glyph by glyph."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill, anchor="la")
        x += w + track
    return total


def rounded(draw: ImageDraw.ImageDraw, box, radius: int, fill=None, outline=None, width: int = 1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def ellipse_points(cx: float, cy: float, rx: float, ry: float, deg: float, n: int = 72):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        px, py = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    return pts


def quad(p0, p1, p2, n: int = 24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def flag_polygon(sx: float, sy: float, up: bool):
    """The eighth-note flag: a full leaf welded to the stem tip.

    SMuFL draws flag8thDown as the vertical mirror of flag8thUp, so a down
    stem sweeps up-right from its tip and an up stem sweeps down-right; both
    start one pixel inside the stem so they survive the downscale attached.
    """
    if up:
        p0 = (sx - 1 * SS, sy)
        outer = quad(p0, (sx + 33 * SS, sy + 5 * SS), (sx + 26 * SS, sy + 37 * SS))
        inner = quad((sx + 26 * SS, sy + 37 * SS), (sx + 12 * SS, sy + 31 * SS),
                     (sx + 2 * SS, sy + 17 * SS))
        return outer + inner
    p0 = (sx - 1 * SS, sy)
    outer = quad(p0, (sx + 33 * SS, sy - 5 * SS), (sx + 26 * SS, sy - 37 * SS))
    inner = quad((sx + 26 * SS, sy - 37 * SS), (sx + 12 * SS, sy - 31 * SS),
                 (sx + 2 * SS, sy - 17 * SS))
    return outer + inner


# ---------------------------------------------------------------- sections
def draw_ground(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([0, 0, W, H], fill=NAVY)
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-W * 0.2, -H * 0.35, W * 1.2, H * 0.9], fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(180 * SS))
    img.paste(Image.new("RGB", (W, H), NAVY_GLOW), (0, 0), glow)

    # one hairline frame with short corner ticks: tidy, never loud
    f = FRAME_INSET
    draw.rectangle([f, f, W - f, H - f], outline=GOLD + (150,), width=max(1, SS))
    tick = 26 * SS
    for x0, y0, dx, dy in ((f, f, 1, 1), (W - f, f, -1, 1), (f, H - f, 1, -1), (W - f, H - f, -1, -1)):
        draw.line([x0, y0, x0 + dx * tick, y0], fill=GOLD, width=2 * SS)
        draw.line([x0, y0, x0, y0 + dy * tick], fill=GOLD, width=2 * SS)


def draw_card(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    # soft shadow so the card sits on the ground rather than being pasted on
    shadow = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([CARD[0], CARD[1] + 10 * SS, CARD[2], CARD[3] + 14 * SS],
                         radius=CARD_R, fill=120)
    shadow = shadow.filter(ImageFilter.GaussianBlur(26 * SS))
    img.paste(Image.new("RGB", (W, H), (0, 0, 0)), (0, 0), shadow)
    rounded(draw, CARD, CARD_R, fill=IVORY, outline=GOLD, width=max(2, 2 * SS))

    left = CARD[0] + PAD
    right = CARD[2] - PAD

    # running head
    tracked(draw, (left, 146 * SS), "SYMPHONY IDENTITY",
            font(FONT_DISPLAY_BOLD, 21), GOLD_INK, track=4 * SS)
    tracked(draw, (right, 146 * SS), "MUSIC PASSPORT · RHAPSODY No. 1",
            font(FONT_DISPLAY_BOLD, 19), GOLD_PALE, track=3 * SS, anchor="ra")
    draw.line([left, 192 * SS, right, 192 * SS], fill=PANEL_EDGE, width=max(1, SS))

    # title: the section's own name, so the subject reads at a glance.
    # Measured at 74 px the line ends at x≈611 and the badge starts at 664,
    # so the two never touch.
    draw.text((left, 244 * SS), "Your Melody", font=font(FONT_DISPLAY_BLACK, 74),
              fill=INK, anchor="la")

    # Melody No. badge
    bx0, by0, bx1, by1 = right - 240 * SS, 216 * SS, right, 376 * SS
    rounded(draw, (bx0, by0, bx1, by1), 20 * SS, fill=IVORY_DEEP, outline=GOLD, width=max(2, 2 * SS))
    cx = (bx0 + bx1) / 2
    tracked(draw, (cx, by0 + 22 * SS), "MELODY No.", font(FONT_SANS_BOLD, 19),
            GOLD_INK, track=4 * SS, anchor="ma")
    draw.text((cx, by0 + 50 * SS), MELODY_NO, font=font(FONT_DISPLAY_BLACK, 80),
              fill=INK_NAVY, anchor="ma")
    tracked(draw, (cx, by1 - 26 * SS), "PRELUDE PASS", font(FONT_SANS_BOLD, 14),
            GOLD_PALE, track=3 * SS, anchor="ma")


def draw_staff(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    rounded(draw, PANEL, PANEL_R, fill=IVORY_DEEP, outline=PANEL_EDGE, width=max(1, SS))

    # the five lines, then the barline the site closes every staff with
    for s in (2, 4, 6, 8, 10):
        y = y_of_step(s)
        draw.line([STAFF_X0, y, STAFF_X1, y], fill=STAFF, width=2 * SS)
    bar_x = STAFF_X1 - 20 * SS
    draw.line([bar_x, y_of_step(10), bar_x, y_of_step(2)], fill=STAFF, width=max(1, 2 * SS))
    draw.rectangle([bar_x + 6 * SS, y_of_step(10), bar_x + 9 * SS, y_of_step(2)], fill=STAFF)

    # Eight slots across the staff: uniform spacing keeps every label clear
    # of its neighbour (beat-based spacing crowded D4 against E5), while the
    # flags still carry the rhythm.
    usable = (STAFF_X1 - STAFF_X0) - 70 * SS
    slot = usable / len(NOTES)
    x0 = STAFF_X0 + 40 * SS
    stem_len = int(3.5 * STEP)          # one octave of stem, the engraver's rule
    for i, note in enumerate(NOTES):
        step = step_of(note["midi"])
        x = x0 + slot * (i + 0.5)
        y = y_of_step(step)

        # ledger lines under C4 and above A5, exactly where the site draws them
        if step <= 0:
            draw.line([x - 14 * SS, y_of_step(0), x + 14 * SS, y_of_step(0)],
                      fill=STAFF, width=2 * SS)
        if step >= 12:
            draw.line([x - 14 * SS, y_of_step(12), x + 14 * SS, y_of_step(12)],
                      fill=STAFF, width=2 * SS)

        up = step <= 5
        sx = x + 8 * SS if up else x - 8 * SS
        sy = y - stem_len if up else y + stem_len
        draw.line([sx, y, sx, sy], fill=STEM, width=max(2, 3 * SS))
        if note["beats"] == 0.5:
            draw.polygon(flag_polygon(sx, sy, up), fill=STEM)

        draw.polygon(ellipse_points(x, y, 16 * SS, 11 * SS, -18), fill=GOLD_DEEP)
        draw.text((x, y_of_step(0) + 34 * SS), note["name"],
                  font=font(FONT_SANS_BOLD, 25), fill=LABEL, anchor="ma")


def draw_footer(img: Image.Image) -> None:
    draw = ImageDraw.Draw(img, "RGBA")
    left = CARD[0] + PAD
    right = CARD[2] - PAD

    # one quiet caption line under the staff: secondary by size and colour
    caption = "8 notes · C-major pentatonic · one beat = 0.45 s"
    tracked(draw, (W / 2, 802 * SS), caption, font(FONT_SANS, 21), MUTED,
            track=1 * SS, anchor="ma")

    # the section's play control, kept small and secondary
    chip = (left, 848 * SS, left + 300 * SS, 900 * SS)
    rounded(draw, chip, 26 * SS, fill=INK_NAVY)
    cx, cy = chip[0] + 34 * SS, (chip[1] + chip[3]) / 2
    draw.polygon([(cx - 7 * SS, cy - 11 * SS), (cx - 7 * SS, cy + 11 * SS), (cx + 12 * SS, cy)],
                 fill=GOLD)
    tracked(draw, (chip[0] + 56 * SS, cy - 11 * SS), "Play my melody",
            font(FONT_SANS_BOLD, 21), (247, 224, 138), track=1 * SS)

    tracked(draw, (W / 2, 952 * SS),
            "symphony-opus.pages.dev  ·  Open Score: every note on-chain",
            font(FONT_SANS, 20), MUTED, track=1 * SS, anchor="ma")


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "assets" / "entry.png"
    img = Image.new("RGB", (W, H), NAVY)
    draw_ground(img)
    draw_card(img)
    draw_staff(img)
    draw_footer(img)

    final = img.resize((SIZE, SIZE), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    final.save(out, "PNG", optimize=True)
    size = out.stat().st_size
    print(f"wrote {out} {final.size[0]}x{final.size[1]} {size} bytes")
    if size > 1_048_576:
        raise SystemExit(f"entry too large for the gate: {size} > 1048576")


if __name__ == "__main__":
    main()
