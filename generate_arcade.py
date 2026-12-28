"""Build the Data Quest contribution replay from the public GitHub contribution calendar."""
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

def make_svg(rows, phase=None):
    """Data Quest: a chronological replay of actual public contribution months.
    phase (0..1) renders a static preview of the same animation for QA.
    """
    from collections import defaultdict
    first, last = min(rows), max(rows)
    total = sum(n for _, n in rows.values())
    active = sum(n > 0 for _, n in rows.values())
    best = max(n for _, n in rows.values())
    level = 1 + total // 50
    next_xp = 50 - total % 50
    months = defaultdict(int)
    for day, (_, count) in sorted(rows.items()):
        months[day.replace(day=1)] += count
    buckets = sorted(months.items())
    if len(buckets) < 12 or len(buckets) > 13:
        raise ValueError("Unexpected number of month buckets")
    W,H=1440,528
    # Illustrative orbital route, NOT a chart of month count height.
    ys = [273,235,278,252,291,232,265,238,286,250,282,233,269]
    points = [(76 + i * (1288/(len(buckets)-1)), ys[i]) for i in range(len(buckets))]
    route = [(36,272)] + points + [(1402,272)]
    lengths=[0.]
    for a,b in zip(route,route[1:]): lengths.append(lengths[-1]+math.dist(a,b))
    times = [x / lengths[-1] for x in lengths]
    fractions=times[1:-1]
    duration=22
    totals=[0]
    for _,n in buckets:totals.append(totals[-1]+n)
    # collect at exact checkpoint visit; all values are direct sums of public days
    meter_times = [0.]+fractions+[1.]
    meter_values = [0]+totals[1:]+[total]
    if phase is not None:
        phase=max(0.,min(.999999,phase))
        index=max(i for i,t in enumerate(meter_times) if phase>=t)
        score=meter_values[index]
        distance=phase*lengths[-1]
        k=max(i for i,l in enumerate(lengths[:-1]) if l<=distance)
        r=(distance-lengths[k])/(lengths[k+1]-lengths[k])
        px=route[k][0]+r*(route[k+1][0]-route[k][0])
        py=route[k][1]+r*(route[k+1][1]-route[k][1])
    def q(v):return f'{v:.4f}'
    items=[
      '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="528" viewBox="0 0 1440 528" role="img" aria-labelledby="title desc">',
      '<title id="title">Data Quest: Contribution Odyssey</title>',
      f'<desc id="desc">{total} public contributions equal {total} game XP. {active} active days. Best day {best}. Level {level}, one level per 50 XP. A starship replays the monthly contributions in chronological order; dates {first.isoformat()} through {last.isoformat()}.</desc>',
      '<defs><linearGradient id="space" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#081727"/><stop offset=".58" stop-color="#15293a"/><stop offset="1" stop-color="#10222c"/></linearGradient><linearGradient id="meter"><stop stop-color="#51eacc"/><stop offset="1" stop-color="#ffe18c"/></linearGradient><radialGradient id="planet"><stop stop-color="#537f9b"/><stop offset="1" stop-color="#253b5d"/></radialGradient><pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#204255" stroke-opacity=".24"/></pattern></defs>',
      '<style>text{font-family:Arial,sans-serif}.mono{font-family:monospace;letter-spacing:.8px}.motion{display:inline}@media(prefers-reduced-motion:reduce){.motion{display:none}.still{display:inline!important}}</style>',
      '<rect width="1440" height="528" rx="22" fill="url(#space)"/><rect x="1" y="1" width="1438" height="526" rx="21" fill="none" stroke="#3a6575" stroke-width="2"/>',
      '<rect x="42" y="28" width="11" height="11" fill="#ffdc8c"/><text x="66" y="39" class="mono" font-size="15" fill="#9dbac9">MISSION  /  PUBLIC GITHUB ACTIVITY</text>',
      '<text x="40" y="83" font-size="43" font-weight="800" fill="#f4fcff">DATA QUEST</text>',
      '<text x="344" y="82" font-size="22" font-weight="600" fill="#6fefce">CONTRIBUTION ODYSSEY</text>',
      '<rect x="1174" y="28" width="222" height="48" rx="24" fill="#133e43" stroke="#2c827c"/><circle cx="1198" cy="52" r="5" fill="#6fefce"/><text x="1214" y="58" font-size="18" font-weight="700" fill="#adffeb">GAME LEVEL</text>',
      f'<text x="1375" y="59" text-anchor="end" font-size="25" font-weight="800" fill="#ffdc8c">{level:02d}</text>',
      '<path d="M42 100H1398" stroke="#426276"/>',
    ]
    for x,val,lab,col in [(42,total,"TOTAL XP","#f6fcff"),(523,active,"ACTIVE DAYS","#f6fcff"),(1004,best,"BEST DAY","#f6fcff")]:
        items.append(f'<text x="{x}" y="152" font-size="45" font-weight="800" fill="{col}">{val:,}</text>')
        items.append(f'<text x="{x+157}" y="147" font-size="17" class="mono" fill="#a7c5d4">{lab}</text>')
    items += [
      '<path d="M493 114V160M974 114V160" stroke="#355466"/>',
      '<rect x="24" y="176" width="1392" height="230" rx="14" fill="#0b1c2b" stroke="#36576a"/><rect x="25" y="177" width="1390" height="228" rx="13" fill="url(#grid)"/>',
      '<text x="44" y="198" font-size="14" class="mono" fill="#8ca9ba">MONTHLY CHECKPOINTS  /  ORBITAL ROUTE</text>',
      '<text x="1395" y="198" text-anchor="end" font-size="14" class="mono" fill="#ffdf91">1 CONTRIBUTION = 1 GAME XP</text>'
    ]
    # decorative stars, deterministic, in playfield only
    for j in range(52):
        x = 40 + (j * 137.7) % 1355
        y = 214 + (j * 61.3) % 112
        items.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{1.0 if j%4 else 1.7}" fill="#80c4d9" opacity="{.16 if j%4 else .37}"/>')
    path = "M "+" L ".join(f"{x:.2f} {y:.2f}" for x,y in route)
    items.append(f'<path d="{path}" fill="none" stroke="#3c657a" stroke-width="3" stroke-dasharray="4 8"/>')
    # Checkpoints: monthly count and label always visible, even in reduced-motion mode.
    for idx,((month,n),(x,y),t) in enumerate(zip(buckets,points,fractions)):
        active_month=n>0
        base="#5ef2d1" if active_month else "#527183"
        items.append(f'<path d="M{x:.2f} {y+19} V335" fill="none" stroke="#355364" stroke-dasharray="2 5"/>')
        items.append(f'<circle cx="{x:.2f}" cy="{y}" r="{18 if active_month else 11}" fill="#102c39" stroke="{base}" stroke-width="2"><title>{month:%B %Y}: {n} contributions</title></circle>')
        if active_month:
            items.append(f'<circle cx="{x:.2f}" cy="{y}" r="25" opacity=".25" fill="none" stroke="#6fe8cc" stroke-width="2"/>')
            # loot gem appears until checkpoint visit. Static center remains on collected planet.
            gem=f'<path d="M{x:.2f} {y-13} l10 10 -10 16 -10 -16Z" fill="#ffd978" stroke="#fff0c5" stroke-width="1.6"/>'
            if phase is None:
                a=max(.0001,t-.004);b=min(.9999,t+.004)
                items.append(f'<g class="motion">{gem}<animate attributeName="opacity" dur="{duration}s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;{q(a)};{q(b)};1"/></g>')
                items.append(f'<g class="still" style="display:none">{gem}</g>')
                items.append(f'<circle class="motion" cx="{x:.2f}" cy="{y}" r="22" fill="none" stroke="#ffdc8c" opacity="0"><animate attributeName="opacity" dur="{duration}s" repeatCount="indefinite" values="0;0;.95;0;0" keyTimes="0;{q(max(.0001,t-.015))};{q(t)};{q(min(.999,t+.025))};1"/><animate attributeName="r" dur="{duration}s" repeatCount="indefinite" values="22;22;31;22" keyTimes="0;{q(t)};{q(min(.999,t+.025))};1"/></circle>')
            elif phase<t:items.append(gem)
            else:items.append(f'<circle cx="{x:.2f}" cy="{y}" r="5" fill="#83f9dc"/>')
            items.append(f'<text x="{x:.2f}" y="355" text-anchor="middle" font-size="22" font-weight="800" fill="#ffe29d">+{n:,}</text>')
        else:
            items.append(f'<circle cx="{x:.2f}" cy="{y}" r="3.5" fill="#577584"/>')
            items.append(f'<text x="{x:.2f}" y="355" text-anchor="middle" font-size="19" fill="#8ea8b5">0</text>')
        items.append(f'<text x="{x:.2f}" y="382" text-anchor="middle" class="mono" font-size="15" fill="#c2d7df">{month:%b} {month:%y}</text>')
    # original stylized pixel rocket. Flight motion is purely illustrative.
    ship='<g><path d="M-34 -4H-20V-11H-11V-19H6V-12H17V-6H27V6H17V12H6V19H-11V11H-20V4H-34Z" fill="#091521" stroke="#0b1420" stroke-width="4"/><path d="M-20 -8H-10V-16H6V-10H16V-5H25V5H16V10H6V16H-10V8H-20Z" fill="#d7f7ef" stroke="#77e2d1" stroke-width="1.5"/><path d="M-9 -15H3V-23H-8L-17 -15Z M-9 15H3V23H-8L-17 15Z" fill="#32a9b9"/><path d="M3 -5H13V5H3Z" fill="#224c78"/><path d="M-20 -5H-28V-3H-41V3H-28V5H-20Z" fill="#f8d36e"/><path d="M-31 -2H-49V2H-31Z" fill="#f08a55"/><path d="M-7 -2H-2V2H-7Z" fill="#0e636b"/></g>'
    if phase is None:items.append(f'<g class="motion">{ship}<animateMotion dur="{duration}s" repeatCount="indefinite" path="{path}"/></g>')
    else:items.append(f'<g transform="translate({px:.2f} {py:.2f})">{ship}</g>')
    # XP bar: accurate cumulative monthly values, not proficiency or skill score.
    items += ['<text x="42" y="436" font-size="15" class="mono" fill="#8ca9ba">MISSION REPLAY / XP COLLECTED</text>',
              '<rect x="42" y="452" width="922" height="17" rx="8.5" fill="#233c4c" stroke="#31566a"/>']
    denom=max(total,1)
    if phase is None:
        widths=";".join(f'{922*n/denom:.2f}' for n in meter_values)
        ts=";".join(q(x) for x in meter_times)
        items.append(f'<rect class="motion" x="42" y="452" width="0" height="17" rx="8.5" fill="url(#meter)"><animate attributeName="width" dur="{duration}s" repeatCount="indefinite" calcMode="discrete" values="{widths}" keyTimes="{ts}"/></rect>')
        items.append(f'<rect class="still" style="display:none" x="42" y="452" width="{922*total/denom:.2f}" height="17" rx="8.5" fill="url(#meter)"/>')
        # dynamic score text shown in each time window.
        for k,n in enumerate(meter_values[:-1]):
            a,b=meter_times[k],meter_times[k+1]
            if k==0: vals='1;0;0'; tms=f'0;{q(b)};1'
            elif b>=1:vals='0;1;1';tms=f'0;{q(a)};1'
            else:vals='0;1;0;0';tms=f'0;{q(a)};{q(b)};1'
            items.append(f'<text class="motion" x="964" y="436" text-anchor="end" fill="#ffdf91" font-size="16" font-weight="700" opacity="{1 if k==0 else 0}">{n:,} / {total:,} XP<animate attributeName="opacity" dur="{duration}s" repeatCount="indefinite" calcMode="discrete" values="{vals}" keyTimes="{tms}"/></text>')
        items.append(f'<text class="still" style="display:none" x="964" y="436" text-anchor="end" fill="#ffdf91" font-size="16" font-weight="700">{total:,} XP</text>')
    else:
        items.append(f'<rect x="42" y="452" width="{922*score/denom:.2f}" height="17" rx="8.5" fill="url(#meter)"/>')
        items.append(f'<text x="964" y="436" text-anchor="end" fill="#ffdf91" font-size="16" font-weight="700">{score:,} / {total:,} XP</text>')
    items += ['<path d="M992 423V478" stroke="#355466"/>',
      f'<text x="1023" y="436" font-size="15" class="mono" fill="#8ca9ba">NEXT LEVEL / {level+1:02d}</text>',
      f'<text x="1023" y="466" font-size="25" font-weight="800" fill="#ffdf91">{next_xp} XP to level up</text>',
      f'<text x="42" y="502" font-size="15" fill="#98b4c0">{first:%d %b %Y} — {last:%d %b %Y}  ·  Rolling public calendar</text>',
      '<text x="1396" y="502" text-anchor="end" font-size="15" fill="#98b4c0">Animated replay  /  Game levels every 50 contributions</text>',
      '</svg>']
    return "\n".join(items)+"\n"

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
