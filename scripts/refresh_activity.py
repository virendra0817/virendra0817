"""Refresh the arcade heatmap from the public GitHub contribution calendar."""
import argparse
from collections import Counter
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and {"data-date", "data-level"} <= attrs.keys():
            day, level = date.fromisoformat(attrs["data-date"]), int(attrs["data-level"])
            if not 0 <= level <= 4:
                raise ValueError("Unexpected GitHub activity level")
            self.days[day] = level


def render(days):
    first, last = min(days), max(days)
    if len(days) < 350 or (last - first).days + 1 != len(days):
        raise ValueError("Incomplete contribution calendar; existing chart left intact")
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    palette = ["#212947", "#3f3871", "#8154be", "#ed72d6", "#74f7db"]
    counts = Counter(days.values())
    nodes = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 292" role="img" aria-labelledby="title desc">
<title id="title">Activity Map — GitHub Arcade</title>
<desc id="desc">Daily contribution levels shown on a neon pixel grid.</desc>
<style>.reveal{animation:reveal 1.2s ease both}.sweep{animation:sweep 8s linear infinite}@keyframes reveal{from{opacity:.25;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}@keyframes sweep{0%{transform:translateX(0);opacity:0}12%{opacity:.36}85%{opacity:.36}100%{transform:translateX(848px);opacity:0}}@media(prefers-reduced-motion:reduce){.reveal{animation:none}.sweep{display:none}}</style>
<defs><linearGradient id="hud"><stop stop-color="#79f7dd" stop-opacity="0"/><stop offset="1" stop-color="#79f7dd"/></linearGradient></defs>
<rect x="2" y="2" width="976" height="288" rx="18" fill="#0d1228" stroke="#4e4273" stroke-width="4"/>
<path d="M25 58V25h32m866 0h32v33m0 176v33h-32m-866 0H25v-33" fill="none" stroke="#65f9e2" stroke-width="3"/>
<g font-family="ui-monospace,Consolas,monospace">
<text x="49" y="54" font-size="26" font-weight="700" fill="#f6f2ff">ACTIVITY MAP</text>
<text x="50" y="79" font-size="14" fill="#9eaedb">GITHUB ARCADE // CONTRIBUTION LEVELS</text>''']
    nodes.append(f'<text x="932" y="54" text-anchor="end" font-size="19" font-weight="700" fill="#74f7db">{len(days)-counts[0]} ACTIVE DAYS</text>')
    for i, name in [(1, "MON"), (3, "WED"), (5, "FRI")]:
        nodes.append(f'<text x="48" y="{135+16*i}" fill="#aab6df" font-size="12">{name}</text>')
    nodes.append('<g class="reveal">')
    month_week = -10
    for day, level in sorted(days.items()):
        week, row = divmod((day - start).days, 7)
        x, y = 88 + 16*week, 124 + 16*row
        if day.day == 1 and week - month_week >= 3:
            nodes.append(f'<text x="{x}" y="111" font-size="12" fill="#aab6df">{day:%b}</text>')
            month_week = week
        nodes.append(f'<rect x="{x}" y="{y}" width="12" height="12" rx="2" fill="{palette[level]}"><title>{day}: activity level {level} of 4</title></rect>')
        if level >= 3:
            nodes.append(f'<path d="M{x+2} {y+3}h8" stroke="#fff" stroke-opacity=".28"/>')
    nodes.append('</g><g class="sweep" pointer-events="none"><rect x="68" y="123" width="20" height="113" fill="url(#hud)"/><path d="M82 115h3v2h3v2h3v3H76v-3h3v-2h3z" fill="#79f7dd"/></g>')
    nodes.append(f'<text x="49" y="261" fill="#aab6df" font-size="14">{first:%d %b %Y} – {last:%d %b %Y}</text>')
    nodes.append('<text x="710" y="261" fill="#aab6df" font-size="13">LESS</text>')
    for i, color in enumerate(palette):
        nodes.append(f'<rect x="{754+i*20}" y="248" width="14" height="14" rx="2" fill="{color}"/>')
    nodes.append('<text x="866" y="261" fill="#aab6df" font-size="13">MORE</text></g></svg>')
    return "\n".join(nodes) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, help="Use a saved contribution calendar instead of fetching")
    args = parser.parse_args()
    fetch = Request("https://github.com/users/virendra0817/contributions", headers={"User-Agent": "ProfileArcade/1.0"})
    if args.html:
        html = args.html.read_text(encoding="utf-8")
    else:
        with urlopen(fetch, timeout=20) as response:
            html = response.read().decode("utf-8")
    calendar = Calendar()
    calendar.feed(html)
    if not calendar.days:
        raise SystemExit("GitHub returned no contribution days")
    output = Path(__file__).resolve().parents[1] / "assets" / "contribution-arcade.svg"
    output.write_text(render(calendar.days), encoding="utf-8")
    print(f"Rendered {len(calendar.days)} contribution days.")
