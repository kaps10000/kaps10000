"""Draw the profile cards (stats, top languages, activity) as static SVGs.

    python cards/make_cards.py

Needs the GitHub CLI, signed in (`gh auth status`). The public card services
(github-readme-stats, github-readme-activity-graph) were paused or paywalled in
Dec 2026, so the cards are drawn here and committed. Rerun to refresh them.
Languages count public, non-fork repositories only.
"""

import json
import subprocess
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

USER = "kaps10000"
OUT = Path(__file__).parent
BLUE, TEXT, MUTED, LINE = "#58A6FF", "#C9D1D9", "#8B949E", "#30363D"
FONT = "font-family='Segoe UI, Ubuntu, Helvetica, Arial, sans-serif'"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10) { edges { size node { name color } } }
      }
    }
  }
}
"""


def fetch() -> dict:
    raw = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"login={USER}"],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(raw)["data"]["user"]


def svg(width: int, height: int, body: str, label: str) -> str:
    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
        f"viewBox='0 0 {width} {height}' role='img' aria-label='{escape(label)}'>\n{body}\n</svg>\n"
    )


def stats_card(u: dict) -> str:
    c = u["contributionsCollection"]
    rows = [
        ("Contributions, last 12 months", c["contributionCalendar"]["totalContributions"]),
        ("Commits, last 12 months", c["totalCommitContributions"]),
        ("Pull requests and reviews", c["totalPullRequestContributions"] + c["totalPullRequestReviewContributions"]),
        ("Public repositories", u["repositories"]["totalCount"]),
        ("Stars on public repositories", sum(n["stargazerCount"] for n in u["repositories"]["nodes"])),
        ("Followers", u["followers"]["totalCount"]),
    ]
    body = [f"<text x='20' y='32' fill='{BLUE}' font-size='17' font-weight='600' {FONT}>GitHub stats</text>"]
    for i, (name, value) in enumerate(rows):
        y = 64 + i * 25
        body.append(f"<text x='20' y='{y}' fill='{TEXT}' font-size='13' {FONT}>{escape(name)}</text>")
        body.append(f"<text x='330' y='{y}' fill='{TEXT}' font-size='13' font-weight='600' "
                    f"text-anchor='end' {FONT}>{value:,}</text>")
    body.append(f"<text x='20' y='{64 + len(rows) * 25}' fill='{MUTED}' font-size='10' {FONT}>"
                f"Updated {date.today():%d %b %Y}</text>")
    return svg(350, 64 + len(rows) * 25 + 12, "\n".join(body), "GitHub stats")


def languages_card(u: dict, top: int = 6) -> str:
    sizes: dict[str, list] = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            entry = sizes.setdefault(e["node"]["name"], [0, e["node"]["color"] or MUTED])
            entry[0] += e["size"]
    total = sum(s for s, _ in sizes.values()) or 1
    ranked = sorted(sizes.items(), key=lambda kv: -kv[1][0])[:top]
    body = [f"<text x='20' y='32' fill='{BLUE}' font-size='17' font-weight='600' {FONT}>Top languages</text>"]
    x = 20.0
    for name, (size, color) in ranked:
        w = 310 * size / total
        body.append(f"<rect x='{x:.1f}' y='46' width='{w:.1f}' height='8' fill='{color}'/>")
        x += w
    for i, (name, (size, color)) in enumerate(ranked):
        cx, cy = 20 + (i % 2) * 160, 78 + (i // 2) * 24
        body.append(f"<circle cx='{cx + 5}' cy='{cy - 4}' r='5' fill='{color}'/>")
        body.append(f"<text x='{cx + 16}' y='{cy}' fill='{TEXT}' font-size='12' {FONT}>"
                    f"{escape(name)} {100 * size / total:.1f}%</text>")
    height = 78 + ((len(ranked) + 1) // 2) * 24
    body.append(f"<text x='20' y='{height - 4}' fill='{MUTED}' font-size='10' {FONT}>"
                f"Public repositories, by bytes of code</text>")
    return svg(350, height + 6, "\n".join(body), "Top languages")


def activity_card(u: dict, days: int = 31) -> str:
    weeks = u["contributionsCollection"]["contributionCalendar"]["weeks"]
    counts = [d for w in weeks for d in w["contributionDays"]][-days:]
    width, height, left, top, plot_h = 720, 220, 44, 40, 140
    step = (width - left - 20) / (len(counts) - 1)
    peak = max(max(d["contributionCount"] for d in counts), 1)
    pts = [(left + i * step, top + plot_h - plot_h * d["contributionCount"] / peak) for i, d in enumerate(counts)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{left},{top + plot_h} {line} {pts[-1][0]:.1f},{top + plot_h}"
    body = [
        f"<text x='{left}' y='24' fill='{BLUE}' font-size='16' font-weight='600' {FONT}>"
        f"Contributions, last {days} days</text>",
        f"<line x1='{left}' y1='{top + plot_h}' x2='{width - 20}' y2='{top + plot_h}' stroke='{LINE}'/>",
        f"<text x='{left - 8}' y='{top + 4}' fill='{MUTED}' font-size='10' text-anchor='end' {FONT}>{peak}</text>",
        f"<text x='{left - 8}' y='{top + plot_h}' fill='{MUTED}' font-size='10' text-anchor='end' {FONT}>0</text>",
        f"<polygon points='{area}' fill='{BLUE}' fill-opacity='0.18'/>",
        f"<polyline points='{line}' fill='none' stroke='{BLUE}' stroke-width='2'/>",
    ]
    body += [f"<circle cx='{x:.1f}' cy='{y:.1f}' r='2.5' fill='{TEXT}'/>" for x, y in pts]
    for i in (0, len(counts) // 2, len(counts) - 1):
        d = date.fromisoformat(counts[i]["date"])
        body.append(f"<text x='{pts[i][0]:.1f}' y='{top + plot_h + 18}' fill='{MUTED}' font-size='10' "
                    f"text-anchor='middle' {FONT}>{d:%d %b}</text>")
    return svg(width, height, "\n".join(body), f"Contributions over the last {days} days")


def main() -> None:
    u = fetch()
    (OUT / "stats.svg").write_text(stats_card(u), encoding="utf-8")
    (OUT / "languages.svg").write_text(languages_card(u), encoding="utf-8")
    (OUT / "activity.svg").write_text(activity_card(u), encoding="utf-8")
    print("wrote", ", ".join(str(OUT / n) for n in ("stats.svg", "languages.svg", "activity.svg")))


if __name__ == "__main__":
    main()
