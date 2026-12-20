#!/usr/bin/env python3
"""Measure a screenshot so a paywall or ad review rests on numbers, not impressions.

You (or the AI agent) mark boxes on the screenshot; this script reports how much each
ad covers content or controls, how close ads sit to buttons, how big close buttons are,
and how readable disclosure text is. Standard library only; uses Pillow when installed
to read text colours straight from the image.

Boxes are  x,y,w,h  in image pixels, or in percent of the image ("10%,80%,80%,8%").

  python3 screen_measure.py --image paywall.png \
      --ad banner=0,1800,1080,170 \
      --content list=0,200,1080,1700 \
      --control tab_bar=0,1970,1080,150 --control close=990,60,50,50 \
      --text price_main=120,900,840,120 --text trial_terms=200,1500,680,36 \
      --contrast trial_terms=#B0B0B0,#FFFFFF

Prints a short report, or JSON with --json. Exit code is always 0; the output lists
signals with the checklist id they support. Thresholds marked "heuristic" are this
tool's own rules of thumb, not numbers from Google.
"""
import argparse
import json
import struct
import sys

# Heuristic thresholds (ours, not Google's). Google gives no distance or size numbers
# for banner separation; these flag things worth a human look.
NEAR_GAP_DP = 8          # ad closer than this to a control
MIN_TOUCH_DP = 48        # Android's recommended minimum touch target (reported, not flagged)
MIN_VISIBLE_DISMISS_DP = 24  # a close/skip control drawn smaller than this is easy to miss
ADS_SHARE_LIMIT = 0.30   # non-full-screen ads covering more of the screen than this
FINE_PRINT_RATIO = 0.4   # disclosure text height vs the main price/headline
CONTRAST_HARD = 3.0      # below this text is hard to read (WCAG large-text minimum)
CONTRAST_BODY = 4.5      # WCAG AA minimum for body text
DISMISS_WORDS = ("close", "dismiss", "skip", "not_now", "notnow", "x_button", "back")


# ---------- image size from the file header (PNG, JPEG, GIF, WebP) ----------

def image_size(path):
    with open(path, "rb") as f:
        head = f.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", head[16:24])
            return w, h
        if head[:6] in (b"GIF87a", b"GIF89a"):
            w, h = struct.unpack("<HH", head[6:10])
            return w, h
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            chunk = head[12:16]
            f.seek(0)
            data = f.read(64)
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(data[24:27], "little")
                h = 1 + int.from_bytes(data[27:30], "little")
                return w, h
            if chunk == b"VP8 ":
                w, h = struct.unpack("<HH", data[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if chunk == b"VP8L":
                b = data[21:25]
                w = 1 + (((b[1] & 0x3F) << 8) | b[0])
                h = 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
                return w, h
        if head[:2] == b"\xff\xd8":
            f.seek(2)
            while True:
                marker = f.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    break
                code = marker[1]
                if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                    continue
                length = struct.unpack(">H", f.read(2))[0]
                if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    f.read(1)
                    h, w = struct.unpack(">HH", f.read(4))
                    return w, h
                f.seek(length - 2, 1)
    raise ValueError("Can't read the size of %s (PNG, JPEG, GIF and WebP are supported); pass --size WxH." % path)


# ---------- boxes ----------

def parse_box(spec, size):
    """'name=x,y,w,h' -> (name, (x, y, w, h)) in pixels."""
    if "=" not in spec:
        raise ValueError("Box needs a name: name=x,y,w,h (got %r)" % spec)
    name, nums = spec.split("=", 1)
    parts = [p.strip() for p in nums.split(",")]
    if len(parts) != 4:
        raise ValueError("Box %r needs four numbers x,y,w,h" % name)
    W, H = size
    out = []
    for i, p in enumerate(parts):
        ref = W if i in (0, 2) else H
        if p.endswith("%"):
            out.append(float(p[:-1]) / 100.0 * ref)
        else:
            out.append(float(p))
    x, y, w, h = out
    if w <= 0 or h <= 0:
        raise ValueError("Box %r has no area" % name)
    return name.strip(), (x, y, w, h)


def area(b):
    return b[2] * b[3]


def intersect(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    if x2 <= x1 or y2 <= y1:
        return 0.0
    return (x2 - x1) * (y2 - y1)


def gap(a, b):
    """Shortest edge-to-edge distance in px (0 when touching or overlapping)."""
    dx = max(b[0] - (a[0] + a[2]), a[0] - (b[0] + b[2]), 0)
    dy = max(b[1] - (a[1] + a[3]), a[1] - (b[1] + b[3]), 0)
    return (dx * dx + dy * dy) ** 0.5


# ---------- colour and contrast ----------

def hex_rgb(s):
    s = s.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        raise ValueError("Colour must be #RRGGBB, got %r" % s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def luminance(rgb):
    def ch(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg, bg):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def sample_colours(path, box):
    """With Pillow: background = most common colour in the box, text = the colour
    in the box that differs most from it. Returns (fg, bg) or None."""
    try:
        from PIL import Image  # optional
    except Exception:
        return None
    try:
        img = Image.open(path).convert("RGB")
    except Exception:
        return None
    x, y, w, h = (int(round(v)) for v in box)
    crop = img.crop((x, y, x + w, y + h))
    if crop.width * crop.height > 250000:
        # Shrink big boxes without blending colours, so text keeps its real colour.
        crop = crop.resize((min(crop.width, 500), min(crop.height, 500)), Image.NEAREST)
    colours = crop.getcolors(maxcolors=crop.width * crop.height) or []
    if not colours:
        return None
    colours.sort(reverse=True)
    bg = colours[0][1]
    total = sum(c for c, _ in colours)
    # Ignore anti-aliasing noise: candidate text colours must cover at least 0.5% of the box.
    candidates = [rgb for c, rgb in colours if c >= max(1, total * 0.005) and rgb != bg]
    if not candidates:
        return None
    fg = max(candidates, key=lambda rgb: contrast(rgb, bg))
    return fg, bg


def rgb_hex(rgb):
    return "#%02X%02X%02X" % tuple(rgb)


# ---------- analysis ----------

def analyse(size, ads, contents, controls, texts, contrasts, width_dp, image=None, fullscreen_ads=(), main_text=None):
    W, H = size
    dp = width_dp / float(W)  # dp per pixel, assuming the screenshot spans the screen width
    screen = W * H
    out = {"image_px": [W, H], "assumed_width_dp": width_dp, "dp_per_px": round(dp, 4),
           "ads": [], "controls": [], "texts": [], "signals": []}

    def signal(check, level, msg):
        out["signals"].append({"check": check, "level": level, "message": msg})

    ad_share = 0.0
    for name, box in ads:
        share = area(box) / screen
        if name not in fullscreen_ads:
            ad_share += share
        entry = {"name": name, "screen_share_pct": round(share * 100, 1),
                 "size_dp": [round(box[2] * dp), round(box[3] * dp)],
                 "covers": [], "near": []}
        for cname, cbox in contents:
            ov = intersect(box, cbox)
            if ov > 0:
                pct = ov / area(cbox) * 100
                entry["covers"].append({"what": cname, "kind": "content", "pct_of_it": round(pct, 1)})
                signal("AD-OVERLAP", "VIOLATION",
                       "Ad '%s' covers %.1f%% of content '%s'. Ads must not float over app content." % (name, pct, cname))
        for cname, cbox in controls:
            ov = intersect(box, cbox)
            if ov > 0:
                pct = ov / area(cbox) * 100
                entry["covers"].append({"what": cname, "kind": "control", "pct_of_it": round(pct, 1)})
                signal("AD-COVERS-CONTROLS", "VIOLATION",
                       "Ad '%s' covers %.1f%% of control '%s'." % (name, pct, cname))
            else:
                g = gap(box, cbox) * dp
                entry["near"].append({"control": cname, "gap_dp": round(g, 1)})
                if g < NEAR_GAP_DP and name not in fullscreen_ads:
                    signal("AD-NEAR-CONTROL", "POTENTIAL ISSUE",
                           "Ad '%s' is %.1fdp from control '%s' (heuristic: under %ddp invites accidental clicks)."
                           % (name, g, cname, NEAR_GAP_DP))
        out["ads"].append(entry)
    if ad_share > ADS_SHARE_LIMIT:
        signal("AD-ADS-OUTWEIGH", "POTENTIAL ISSUE",
               "Non-full-screen ads cover %.0f%% of the screen (heuristic limit %d%%)." % (ad_share * 100, ADS_SHARE_LIMIT * 100))
    out["ads_screen_share_pct"] = round(ad_share * 100, 1)

    for name, box in controls:
        wdp, hdp = box[2] * dp, box[3] * dp
        entry = {"name": name, "size_dp": [round(wdp), round(hdp)]}
        out["controls"].append(entry)
        if any(w in name.lower() for w in DISMISS_WORDS):
            if min(wdp, hdp) < MIN_VISIBLE_DISMISS_DP:
                signal("PW-DISMISS / INT-NO-DISMISS", "POTENTIAL ISSUE",
                       "Dismiss control '%s' is drawn about %dx%ddp; under %ddp it's easy to miss (heuristic). "
                       "Its tap area should also be at least %ddp; check that in code."
                       % (name, wdp, hdp, MIN_VISIBLE_DISMISS_DP, MIN_TOUCH_DP))

    heights = {}
    for name, box in texts:
        hdp = box[3] * dp
        heights[name] = hdp
        entry = {"name": name, "height_dp": round(hdp, 1)}
        if image:
            sampled = sample_colours(image, box)
            if sampled:
                fg, bg = sampled
                c = contrast(fg, bg)
                entry.update({"text_colour": rgb_hex(fg), "background": rgb_hex(bg), "contrast": round(c, 2)})
                _contrast_signal(signal, name, c)
        out["texts"].append(entry)

    for name, fg, bg in contrasts:
        c = contrast(fg, bg)
        found = next((t for t in out["texts"] if t["name"] == name), None)
        if found is None:
            found = {"name": name}
            out["texts"].append(found)
        found.update({"text_colour": rgb_hex(fg), "background": rgb_hex(bg), "contrast": round(c, 2)})
        _contrast_signal(signal, name, c)

    if len(heights) >= 2:
        big_name = main_text if main_text in heights else max(heights, key=heights.get)
        for name, h in heights.items():
            if name == big_name:
                continue
            ratio = h / heights[big_name]
            if ratio < FINE_PRINT_RATIO and heights[big_name] > 0:
                signal("PW-TRIAL-EMPHASIS / PW-MONTHLY-BREAKDOWN", "POTENTIAL ISSUE",
                       "Text '%s' is %.0f%% the height of '%s' (heuristic: under %d%% reads as fine print). "
                       "If it holds the real charge or renewal terms, it may count as hidden."
                       % (name, ratio * 100, big_name, FINE_PRINT_RATIO * 100))
    return out


def _contrast_signal(signal, name, c):
    if c < CONTRAST_HARD:
        signal("PW-TRIAL-EMPHASIS / legibility", "POTENTIAL ISSUE",
               "Text '%s' has contrast %.2f:1, below 3:1: hard to read. If it holds price, renewal or trial terms, "
               "treat it as hidden." % (name, c))
    elif c < CONTRAST_BODY:
        signal("legibility", "POTENTIAL ISSUE",
               "Text '%s' has contrast %.2f:1, below the 4.5:1 body-text minimum." % (name, c))


def render_text(r):
    lines = ["Screenshot %dx%d px, assumed %d dp wide (%.3f dp/px)."
             % (r["image_px"][0], r["image_px"][1], r["assumed_width_dp"], r["dp_per_px"])]
    for a in r["ads"]:
        lines.append("Ad %s: %.1f%% of screen, %dx%d dp." % (a["name"], a["screen_share_pct"], a["size_dp"][0], a["size_dp"][1]))
        for c in a["covers"]:
            lines.append("  covers %s %s: %.1f%% of it" % (c["kind"], c["what"], c["pct_of_it"]))
        for n in a["near"]:
            lines.append("  gap to %s: %.1f dp" % (n["control"], n["gap_dp"]))
    for c in r["controls"]:
        lines.append("Control %s: %dx%d dp." % (c["name"], c["size_dp"][0], c["size_dp"][1]))
    for t in r["texts"]:
        bits = []
        if "height_dp" in t:
            bits.append("%.1f dp tall" % t["height_dp"])
        if "contrast" in t:
            bits.append("contrast %.2f:1 (%s on %s)" % (t["contrast"], t["text_colour"], t["background"]))
        lines.append("Text %s: %s." % (t["name"], ", ".join(bits) or "no data"))
    if any("contrast" not in t for t in r["texts"]):
        lines.append("(No colour data for some text: install Pillow, or pass --contrast name=#fg,#bg.)")
    if r["signals"]:
        lines.append("")
        lines.append("Signals (confirm each by looking at the screen):")
        for s in r["signals"]:
            lines.append("- [%s] %s: %s" % (s["level"], s["check"], s["message"]))
    else:
        lines.append("")
        lines.append("No measurement signals.")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--image", help="screenshot file (PNG, JPEG, GIF, WebP)")
    p.add_argument("--size", help="WxH in pixels when there is no image file")
    p.add_argument("--width-dp", type=float, default=411,
                   help="screen width in dp the screenshot covers (default 411, a typical phone; 360 for small phones, 600+ for tablets)")
    p.add_argument("--ad", action="append", default=[], help="name=x,y,w,h of an ad (banner, native, interstitial)")
    p.add_argument("--fullscreen-ad", action="append", default=[], help="name=x,y,w,h of a full-screen ad (not counted in screen share or gap checks)")
    p.add_argument("--content", action="append", default=[], help="name=x,y,w,h of app content (text, list, game board)")
    p.add_argument("--control", action="append", default=[], help="name=x,y,w,h of a button, tab bar, input or close control")
    p.add_argument("--text", action="append", default=[], help="name=x,y,w,h of a text line to measure (height, and colour with Pillow)")
    p.add_argument("--main", help="name of the --text box to compare fine print against (default: the tallest)")
    p.add_argument("--contrast", action="append", default=[], help="name=#fg,#bg to measure contrast by hand")
    p.add_argument("--json", action="store_true", help="print JSON")
    a = p.parse_args(argv)

    if a.image:
        size = image_size(a.image)
    elif a.size:
        w, h = a.size.lower().split("x")
        size = (int(w), int(h))
    else:
        p.error("give --image or --size")

    ads = [parse_box(s, size) for s in a.ad]
    full = [parse_box(s, size) for s in a.fullscreen_ad]
    contents = [parse_box(s, size) for s in a.content]
    controls = [parse_box(s, size) for s in a.control]
    texts = [parse_box(s, size) for s in a.text]
    contrasts = []
    for spec in a.contrast:
        name, cols = spec.split("=", 1)
        fg, bg = cols.split(",")
        contrasts.append((name.strip(), hex_rgb(fg), hex_rgb(bg)))

    r = analyse(size, ads + full, contents, controls, texts, contrasts, a.width_dp,
                image=a.image, fullscreen_ads={n for n, _ in full}, main_text=a.main)
    print(json.dumps(r, indent=2) if a.json else render_text(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
