import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_USER", "Sam-Dev-studio")
TOKEN = os.environ["GITHUB_TOKEN"]
HEADERS = {"Accept": "application/vnd.github+json", "Authorization": f"Bearer {TOKEN}", "X-GitHub-Api-Version": "2022-11-28"}

def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.load(response)

repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=updated&type=owner")
repos = [r for r in repos if not r.get("fork") and not r.get("archived")]
languages = {}
for repo in repos[:100]:
    try:
        for name, size in get(repo["languages_url"]).items():
            languages[name] = languages.get(name, 0) + size
    except Exception:
        continue
top = sorted(languages.items(), key=lambda pair: pair[1], reverse=True)[:5]
total = sum(languages.values()) or 1
colors = ["#a855f7", "#22d3ee", "#6366f1", "#ec4899", "#93a4c7"]
segments = []
x = 42
bar_width = 876
for index, (name, size) in enumerate(top):
    width = bar_width * size / total
    segments.append(f'<rect x="{x:.2f}" y="55" width="{width:.2f}" height="8" rx="4" fill="{colors[index]}"/>')
    x += width
legend = []
for i, (name, size) in enumerate(top):
    legend.append(f'<circle cx="{45 + i*180}" cy="92" r="4" fill="{colors[i]}"/><text x="{56 + i*180}" y="96" class="label">{escape(name)} · {size/total*100:.0f}%</text>')
if not legend:
    legend.append('<text x="44" y="96" class="label">Language data will appear after the next public code push.</text>')
summary = ", ".join(f"{name} {size/total*100:.0f}%" for name, size in top) or "No language data yet"
stamp = datetime.now(timezone.utc).strftime("%b %d, %Y")
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="120" viewBox="0 0 960 120" role="img" aria-labelledby="title desc">
<title id="title">Sam's language mix</title>
<desc id="desc">{escape(summary)}</desc>
<defs><linearGradient id="edge" x1="0" x2="1"><stop stop-color="#a855f7"/><stop offset="1" stop-color="#22d3ee"/></linearGradient></defs>
<style>
.bg{{fill:#0b1020;stroke:#27304b}} .title{{font:600 15px system-ui,sans-serif;fill:#f3f4ff}} .label{{font:12px system-ui,sans-serif;fill:#b8c0d9}} .cap{{font:10px system-ui,sans-serif;fill:#8f9ab8;letter-spacing:1.1px}}
</style>
<rect class="bg" x="1" y="1" width="958" height="118" rx="16"/>
<rect x="1" y="1" width="958" height="2" rx="1" fill="url(#edge)"/>
<text class="title" x="28" y="35">{len(repos)} PUBLIC REPOSITORIES</text><text class="cap" x="932" y="35" text-anchor="end">UPDATED {escape(stamp.upper())} UTC</text>
<rect x="42" y="55" width="876" height="8" rx="4" fill="#1b2238"/>{''.join(segments)}{''.join(legend)}
</svg>
'''
Path("assets/profile-pulse.svg").write_text(svg, encoding="utf-8")
