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
colors = ["#a855f7", "#fbd38d", "#6366f1", "#ec4899", "#93a4c7"]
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
<defs><linearGradient id="edge" x1="0" x2="1"><stop stop-color="#a855f7"/><stop offset="1" stop-color="#fbd38d"/></linearGradient></defs>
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

# "Profile scan": a terminal-style card inspired by the README walkthrough video.
profile = get(f"https://api.github.com/users/{USER}")
stars = sum(r.get("stargazers_count", 0) for r in repos)
forks = sum(r.get("forks_count", 0) for r in repos)
rows = [
    ("user", USER),
    ("followers", str(profile.get("followers", 0))),
    ("public_repos", str(len(repos))),
    ("stars_earned", str(stars)),
    ("forks", str(forks)),
    ("top_languages", ", ".join(name for name, _ in top[:4]) or "collecting data"),
]
lines = []
for i, (key, value) in enumerate(rows):
    y = 62 + i * 22
    lines.append(f'<text x="28" y="{y}" class="key">{escape(key)}</text><text x="190" y="{y}" class="val">{escape(value)}</text>')
scan = f'''<svg xmlns="http://www.w3.org/2000/svg" width="960" height="210" viewBox="0 0 960 210" role="img" aria-labelledby="scan-title">
<title id="scan-title">Profile scan for {escape(USER)}</title>
<style>
.bg{{fill:#0c0c0d;stroke:#2a2a2e}} .bar{{fill:#161618}} .dot{{fill:#ff5f56}} .dot2{{fill:#ffbd2e}} .dot3{{fill:#27c93f}}
.prompt{{font:13px ui-monospace,Consolas,monospace;fill:#f5b942}} .key{{font:13px ui-monospace,Consolas,monospace;fill:#a3a3a3}} .val{{font:600 13px ui-monospace,Consolas,monospace;fill:#f5f5f4}} .ok{{font:12px ui-monospace,Consolas,monospace;fill:#f5b942}}
</style>
<rect class="bg" x="1" y="1" width="958" height="208" rx="14"/>
<rect class="bar" x="1" y="1" width="958" height="28" rx="14"/>
<circle class="dot" cx="20" cy="15" r="5"/><circle class="dot2" cx="38" cy="15" r="5"/><circle class="dot3" cx="56" cy="15" r="5"/>
<text class="ok" x="480" y="19" text-anchor="middle">profile scan</text>
<text class="prompt" x="28" y="48">$ scan --user {escape(USER)} --refreshed {escape(datetime.now(timezone.utc).strftime("%Y-%m-%d"))}</text>
{''.join(lines)}
<text class="ok" x="28" y="200">&gt; status: building in public. Updated daily by GitHub Actions.</text>
</svg>
'''
Path("assets/profile-scan.svg").write_text(scan, encoding="utf-8")
