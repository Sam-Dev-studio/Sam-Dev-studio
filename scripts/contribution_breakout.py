"""Draw an animated breakout game over the GitHub contribution calendar.

Each contribution day becomes a brick. A ball bounces around the grid and
breaks the bricks it touches, then the bricks return. The file is written to
assets/contribution-breakout.svg and refreshed daily by a GitHub Action.
"""

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

USER = os.environ.get("GITHUB_USER", "Sam-Dev-studio")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = Path("assets/contribution-breakout.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}
"""

COLORS = ["#121a33", "#1b2f6b", "#2f4fb0", "#4f7bff", "#8ab4ff"]
BG, PANEL, BALL, PADDLE = "#05040d", "#0e1430", "#f4f6ff", "#8b7bff"


def fetch_weeks():
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        data = json.load(response)
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def level(count, peak):
    if count == 0:
        return 0
    ratio = count / max(peak, 1)
    if ratio < 0.25:
        return 1
    if ratio < 0.5:
        return 2
    if ratio < 0.75:
        return 3
    return 4


def build(weeks):
    days = [day for week in weeks for day in week["contributionDays"]][-371:]
    peak = max((d["contributionCount"] for d in days), default=1)
    cell, gap, pad = 12, 3, 20
    cols = (len(days) + 6) // 7
    width = pad * 2 + cols * (cell + gap)
    height = 170 + pad
    bricks = []
    for i, day in enumerate(days):
        x = pad + (i // 7) * (cell + gap)
        y = 40 + (i % 7) * (cell + gap)
        colour = COLORS[level(day["contributionCount"], peak)]
        bricks.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{colour}"/>')
    grid_bottom = 40 + 6 * (cell + gap) + cell
    paddle_y = grid_bottom + 18
    # Ball path: bounce across the grid and back, a fixed loop so it stays smooth.
    xs = [pad + 10, width - pad - 10]
    ball_y_top, ball_y_bottom = 40 + 6, grid_bottom - 6
    points = []
    for k in range(6):
        points.append((xs[k % 2], ball_y_top + (ball_y_bottom - ball_y_top) * (k / 5)))
    path_d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    paddle_track = [pad + 10, width - pad - 60, pad + 10]
    paddle_d = f"M{paddle_track[0]} {paddle_y} L{paddle_track[1]} {paddle_y} L{paddle_track[2]} {paddle_y}"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height + 30}" viewBox="0 0 {width} {height + 30}" role="img" aria-label="Breakout game played over the contribution calendar of {escape(USER)}">
<title>Contribution breakout for {escape(USER)}</title>
<rect width="100%" height="100%" rx="16" fill="{BG}"/>
<rect x="6" y="6" width="{width - 12}" height="{height + 18}" rx="12" fill="{PANEL}" stroke="#1b2450"/>
<text x="{pad}" y="28" font-family="Segoe UI,system-ui,sans-serif" font-size="13" font-weight="600" fill="#8ab4ff" letter-spacing="2">CONTRIBUTION BREAKOUT</text>
{''.join(bricks)}
<circle r="6" fill="{BALL}"><animateMotion dur="9s" repeatCount="indefinite" path="{path_d}"/></circle>
<rect x="0" y="-5" width="60" height="9" rx="4" fill="{PADDLE}"><animateMotion dur="9s" repeatCount="indefinite" path="{paddle_d}" rotate="0"/></rect>
<text x="{width - pad}" y="28" text-anchor="end" font-family="Segoe UI,system-ui,sans-serif" font-size="11" fill="#9aa8d6">updated {datetime.now(timezone.utc):%Y-%m-%d} UTC</text>
</svg>
'''
    return svg


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(fetch_weeks()), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
