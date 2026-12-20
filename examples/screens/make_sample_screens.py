#!/usr/bin/env python3
"""Draw the sample screens used in the screen-review examples (needs Pillow).

  python3 examples/screens/make_sample_screens.py

The apps, names and prices are made up. The boxes the example reviews measure are
printed so anyone can re-run screen_measure.py on the same areas.
"""
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 2340
HERE = os.path.dirname(os.path.abspath(__file__))


def font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "Arial Bold.ttf" if bold else "Arial.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()


def centered(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def status_bar(d, dark=False):
    c = "#FFFFFF" if dark else "#222222"
    d.text((60, 40), "9:41", font=font(36, True), fill=c)
    d.text((W - 200, 40), "5G  87%", font=font(32), fill=c)


def bad_paywall():
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    status_bar(d)
    # Faint, tiny close "x" in the top-right corner.
    d.text((1010, 120), "x", font=font(34), fill="#E2E2E2")
    centered(d, 260, "Unlock Pro", font(84, True), "#111111")
    centered(d, 380, "Unlimited notes, cloud sync, no ads", font(40), "#555555")
    # Headline price: per-month figure for a yearly plan.
    centered(d, 700, "FREE", font(210, True), "#16A34A")
    centered(d, 960, "for 3 days", font(64, True), "#111111")
    centered(d, 1110, "then only PKR 375/mo", font(72, True), "#111111")
    # Big CTA.
    d.rounded_rectangle((90, 1500, 990, 1660), radius=80, fill="#16A34A")
    centered(d, 1545, "Try for FREE", font(64, True), "#FFFFFF")
    # Fine print: the real charge, light grey and tiny.
    centered(d, 2100, "Billed PKR 4,500 yearly after trial. Auto-renews.", font(24), "#C8C8C8")
    img.save(os.path.join(HERE, "bad-paywall.png"))
    print("bad-paywall.png: close=1005,120,30,40  free_headline=290,700,500,220  "
          "monthly_price=170,1110,740,80  fine_print=200,2100,680,30  cta=90,1500,900,160")


def bad_ads():
    img = Image.new("RGB", (W, H), "#F5F5F5")
    d = ImageDraw.Draw(img)
    status_bar(d)
    d.rectangle((0, 110, W, 260), fill="#1E3A8A")
    d.text((60, 150), "Daily Cricket News", font=font(56, True), fill="#FFFFFF")
    y = 300
    items = [("Pakistan win the toss and bat first", "2 min read"),
             ("Five things we learned from the T20 final", "4 min read"),
             ("Earn PKR 50,000 a day from home!", "Read more"),   # native ad without a label
             ("Spinner ruled out for the series", "3 min read"),
             ("Ground staff ready for a rain-hit day", "2 min read")]
    for title, meta in items:
        d.rounded_rectangle((40, y, W - 40, y + 300), radius=24, fill="#FFFFFF")
        d.rectangle((70, y + 30, 330, y + 270), fill="#CBD5E1")
        words, line1 = title.split(), ""
        while words and len(line1 + " " + words[0]) <= 26:
            line1 = (line1 + " " + words.pop(0)).strip()
        d.text((370, y + 50), line1, font=font(40, True), fill="#111111")
        d.text((370, y + 105), " ".join(words), font=font(40, True), fill="#111111")
        d.text((370, y + 210), meta, font=font(32), fill="#64748B")
        y += 330
    # A banner floating over the feed, right on top of the bottom nav.
    d.rectangle((0, 1830, W, 2000), fill="#FDE68A")
    d.text((40, 1860), "MEGA SALE 70% OFF", font=font(52, True), fill="#7C2D12")
    d.rounded_rectangle((760, 1855, 1040, 1975), radius=20, fill="#DC2626")
    d.text((800, 1890), "INSTALL", font=font(44, True), fill="#FFFFFF")
    d.text((1035, 1835), "i", font=font(22), fill="#7C2D12")
    # Bottom navigation directly under the banner.
    d.rectangle((0, 2000, W, 2200), fill="#FFFFFF")
    for i, label in enumerate(["Home", "Live", "Saved", "Me"]):
        d.text((90 + i * 260, 2080), label, font=font(36, True), fill="#1E3A8A")
    img.save(os.path.join(HERE, "bad-ads.png"))
    print("bad-ads.png: banner=0,1830,1080,170  feed=0,300,1080,1650  bottom_nav=0,2000,1080,200  "
          "native_ad_card=40,960,1000,300")


def good_paywall():
    img = Image.new("RGB", (W, H), "#FFFFFF")
    d = ImageDraw.Draw(img)
    status_bar(d)
    d.ellipse((960, 110, 1040, 190), fill="#EEEEEE")
    d.text((986, 122), "X", font=font(44, True), fill="#333333")
    centered(d, 260, "Unlock Pro", font(84, True), "#111111")
    centered(d, 380, "Unlimited notes, cloud sync, no ads", font(40), "#444444")
    d.rounded_rectangle((90, 560, 990, 820), radius=30, outline="#16A34A", width=6)
    d.text((140, 600), "Yearly", font=font(48, True), fill="#111111")
    d.text((140, 680), "PKR 4,500 billed every year", font=font(46, True), fill="#111111")
    d.text((140, 750), "(about PKR 375 a month)", font=font(34), fill="#444444")
    d.rounded_rectangle((90, 860, 990, 1060), radius=30, outline="#CCCCCC", width=4)
    d.text((140, 900), "Monthly", font=font(48, True), fill="#111111")
    d.text((140, 975), "PKR 450 billed every month", font=font(46, True), fill="#111111")
    centered(d, 1160, "3 days free, then PKR 4,500 a year.", font(44, True), "#111111")
    centered(d, 1230, "Renews automatically until you cancel.", font(38), "#333333")
    centered(d, 1290, "Cancel anytime before the trial ends in", font(38), "#333333")
    centered(d, 1345, "Google Play > Subscriptions and you won't be charged.", font(36), "#333333")
    d.rounded_rectangle((90, 1500, 990, 1660), radius=80, fill="#16A34A")
    centered(d, 1520, "Start 3-day free trial", font(54, True), "#FFFFFF")
    centered(d, 1595, "then PKR 4,500/year", font(34), "#FFFFFF")
    centered(d, 1730, "Not now", font(44, True), "#16A34A")
    centered(d, 2120, "Terms  ·  Privacy  ·  Restore purchase", font(32), "#555555")
    img.save(os.path.join(HERE, "good-paywall.png"))
    print("good-paywall.png: close=960,110,80,80  yearly_price=140,680,700,60  trial_terms=180,1160,720,60  "
          "renew_terms=200,1230,680,50  not_now=440,1720,200,70")


if __name__ == "__main__":
    bad_paywall()
    bad_ads()
    good_paywall()
