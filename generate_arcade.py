"""Build a contribution arcade SVG from the public GitHub contribution calendar."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import argparse
import re
import math
import urllib.request

USERNAME = "Ahmed-Analyst25"
URL = f"https://github.com/users/{USERNAME}/contributions"

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells = {}
        self.tips = {}
        self.tip = None
        self.buf = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and {"data-date", "data-level", "id"} <= a.keys():
            self.cells[a["id"]] = (date.fromisoformat(a["data-date"]), int(a["data-level"]))
        elif tag == "tool-tip" and a.get("for", "").startswith("contribution-day-component"):
            self.tip = a["for"]
            self.buf = []
    def handle_data(self, data):
        if self.tip is not None:
            self.buf.append(data)
    def handle_endtag(self, tag):
        if tag == "tool-tip" and self.tip is not None:
            self.tips[self.tip] = " ".join(self.buf).strip()
            self.tip = None

def parse(raw):
    p = Calendar()
    p.feed(raw)
    if not 350 <= len(p.cells) <= 371:
        raise ValueError(f"Unexpected calendar: {len(p.cells)} days; refusing to overwrite output")
    rows = {}
    for key, (day, level) in p.cells.items():
        tip = p.tips.get(key, "")
        match = re.match(r"^(No|[\d,]+) contributions? on ", tip)
        if not match or not 0 <= level <= 4:
            raise ValueError(f"Missing or invalid contribution count on {day}")
        count = 0 if match[1] == "No" else int(match[1].replace(",", ""))
        if (level == 0) != (count == 0) or day in rows:
            raise ValueError(f"Invalid contribution day: {day}")
        rows[day] = (level, count)
    if (max(rows) - min(rows)).days + 1 != len(rows):
        raise ValueError("Calendar dates not contiguous")
    return rows

def make_svg(rows):
    first, last = min(rows), max(rows)
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    total = sum(count for _, count in rows.values())
    active = sum(count > 0 for _, count in rows.values())
    best = max(count for _, count in rows.values())
    # Fixed chart geometry: one tile per day, one vertical column per week.
    x0, y0, step = 73, 208, 20
    def xy(d):
        n = (d - start).days
        return x0 + n // 7 * step, y0 + n % 7 * step
    colors = ("#192b40", "#176d72", "#27a896", "#64e0be", "#baffdd")
    items = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="422" viewBox="0 0 1200 422" role="img" aria-labelledby="title desc">',
             '<title id="title">Contribution Arcade</title>',
             f'<desc id="desc">{total} public-profile contributions, {active} active days, best day {best}. An animated game character visits contribution tiles.</desc>',
             '<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#0b1526"/><stop offset="1" stop-color="#112c3c"/></linearGradient></defs>',
             '<style>text{font-family:Inter,Arial,sans-serif}.mono{font-family:monospace}.runner{display:inline}@media(prefers-reduced-motion:reduce){.runner,.spark{display:none}}</style>',
             '<rect width="1200" height="422" rx="24" fill="url(#bg)"/><rect x="1" y="1" width="1198" height="420" rx="23" fill="none" stroke="#294a58" stroke-width="2"/>',
             '<rect x="42" y="32" width="8" height="30" rx="4" fill="#6de4bd"/>',
             '<text x="66" y="56" fill="#f5fcff" font-size="31" font-weight="700">Contribution Arcade</text>',
             '<text x="66" y="83" font-size="15" fill="#a5bac8">ANALYST QUEST  /  Collect a point for every active coding day.</text>',
             '<rect x="965" y="36" width="191" height="32" rx="16" fill="#143f3b" stroke="#28645b"/>',
             '<circle cx="986" cy="52" r="5" fill="#70f7c3"/><text x="999" y="57" font-size="13" font-weight="700" fill="#9bfbd8">REAL PROFILE DATA</text>']
    for i, (value, label) in enumerate([(total,"CONTRIBUTIONS"),(active,"ACTIVE DAYS"),(best,"BEST DAY")]):
        x = 44 + i * 368
        items.extend([f'<rect x="{x}" y="107" width="352" height="73" rx="13" fill="#132638" stroke="#294254"/>',
                      f'<text x="{x+19}" y="152" font-size="38" font-weight="700" fill="#eaf8f9">{value:,}</text>',
                      f'<text x="{x+133}" y="149" font-size="14" letter-spacing="1" fill="#9ec9c9" font-weight="700">{label}</text>'])
    for day in sorted(rows):
        if day.day == 1:
            x, _ = xy(day)
            items.append(f'<text x="{x}" y="194" font-size="10" fill="#7895a9">{day:%b}</text>')
    for label, ind in (("SUN",0),("WED",3),("SAT",6)):
        items.append(f'<text x="41" y="{y0+ind*step+4}" font-size="10" fill="#7895a9" text-anchor="middle">{label}</text>')
    for day, (level, count) in sorted(rows.items()):
        x, y = xy(day)
        items.append(f'<rect x="{x-7}" y="{y-7}" width="14" height="14" rx="3" fill="{colors[level]}"><title>{day.isoformat()}: {count} contributions</title></rect>')
    active_points = [xy(d) for d, (_, n) in sorted(rows.items()) if n > 0]
    if active_points:
        # Chronological arcade route. Travel only between contribution tiles.
        points = " ".join(f"{x},{y}" for x, y in active_points)
        path = "M " + " L ".join(f"{x} {y}" for x, y in active_points)
        if len(active_points) == 1:
            x, y = active_points[0]
            path += f" L {x+1} {y}"
        items.append(f'<polyline points="{points}" fill="none" stroke="#78e9c4" stroke-width="1.1" stroke-dasharray="2 7" opacity="0.28"/>')
        lengths = [0.0]
        for a, b in zip(active_points, active_points[1:]):
            lengths.append(lengths[-1] + math.dist(a, b))
        for (x, y), length in zip(active_points, lengths):
            frac = min(0.995, length / lengths[-1]) if lengths[-1] else 0
            before = max(0.0001, frac - 0.004)
            after = min(1, frac + 0.004)
            # Visible dots are collected sequentially and reset when the replay loops.
            items.append(f'<circle class="spark" cx="{x}" cy="{y}" r="4" fill="#ffec9e"><animate attributeName="opacity" dur="16s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;{before:.5f};{after:.5f};1"/></circle>')
        items.append('<g class="runner"><circle r="12" fill="#68f0c4" opacity=".22"/><path d="M-8 -7 L10 0 L-8 7 L-4 0Z" fill="#fff2ab" stroke="#0d2630" stroke-width="1.5"/><circle cx="-1" cy="0" r="1.7" fill="#244d47"/>')
        items.append(f'<animateMotion dur="16s" repeatCount="indefinite" path="{path}" rotate="auto"/></g>')
    items.extend([f'<text x="43" y="367" fill="#b8cbd4" font-size="14">{first:%b %d, %Y} — {last:%b %d, %Y}</text>',
                  '<text x="43" y="392" fill="#7899ac" font-size="13">One tile = one day · Brighter tiles = more contributions · Arcade replay</text>',
                  '<text x="922" y="367" fill="#b8cbd4" font-size="13">LESS</text>'])
    for i, color in enumerate(colors):
        items.append(f'<rect x="{968+i*24}" y="354" width="17" height="17" rx="4" fill="{color}"/>')
    items.extend(['<text x="1090" y="367" fill="#b8cbd4" font-size="13">MORE</text>', '</svg>'])
    return "\n".join(items) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, help="Use a previously downloaded public calendar for reproducible tests")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.html:
        raw = args.html.read_text(encoding="utf-8")
    else:
        req = urllib.request.Request(URL, headers={"User-Agent": f"{USERNAME}-public-profile-arcade/1.0", "Accept-Language": "en-US,en;q=0.9"})
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read(2_000_000).decode("utf-8")
    rows = parse(raw)
    svg = make_svg(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")
    print(f"{min(rows)} to {max(rows)} — {sum(n for _,n in rows.values())} contributions, {sum(n>0 for _,n in rows.values())} active days, best day {max(n for _,n in rows.values())}")
if __name__ == "__main__":
    main()
