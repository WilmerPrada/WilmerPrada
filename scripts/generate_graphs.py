"""Genera gráficas SVG del perfil con animación en bucle infinito.

Los datos vienen de la API de GitHub; un workflow de Actions vuelve a
ejecutar este script a diario para que no queden desactualizados.
"""
import json
import os
import urllib.request
from collections import Counter
from datetime import date
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "WilmerPrada")
TOKEN = os.environ["GITHUB_TOKEN"]
BG, FG, MUTED, ACCENT = "#1a1b27", "#c0caf5", "#565f89", "#7aa2f7"
STYLE = """
text{font-family:'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#c0caf5}
.title{font-size:17px;font-weight:700;fill:#7aa2f7}
.label{font-size:13px}.value{font-size:14px;font-weight:700}.muted{font-size:11px;fill:#565f89}
.draw{stroke-dasharray:1400;animation:draw 7s ease-in-out infinite}
@keyframes draw{0%{stroke-dashoffset:1400}45%{stroke-dashoffset:0}80%{stroke-dashoffset:0}100%{stroke-dashoffset:-1400}}
.area{animation:fade 7s ease-in-out infinite}
@keyframes fade{0%,100%{opacity:.05}45%,80%{opacity:.28}}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.2s ease-in-out infinite}
@keyframes pulse{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.45);opacity:.55}}
.bar{transform-box:fill-box;transform-origin:left center;animation:grow 5s ease-in-out infinite}
@keyframes grow{0%{transform:scaleX(0)}55%,85%{transform:scaleX(1)}100%{transform:scaleX(0)}}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 9s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.spin-rev{transform-box:fill-box;transform-origin:center;animation:spin-rev 7s linear infinite}
@keyframes spin-rev{to{transform:rotate(-360deg)}}
.orbit{transform-box:fill-box;transform-origin:center;animation:spin 6s linear infinite}
.float{animation:float 3.5s ease-in-out infinite}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
"""


def fetch():
    query = """query($login:String!){user(login:$login){
      followers{totalCount} pullRequests{totalCount} issues{totalCount}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false){
        totalCount nodes{stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){
          edges{size node{name color}}}}}
      contributionsCollection{totalCommitContributions restrictedContributionsCount
        contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f"<style>{STYLE}</style>"
            f'<rect width="{w}" height="{h}" rx="10" fill="{BG}"/>'
            f'<text class="title" x="25" y="34">{escape(title)}</text>{body}</svg>')


def activity(days):
    last = days[-31:]
    peak = max([d["contributionCount"] for d in last] + [1])
    pts = [(55 + i * 29, 235 - d["contributionCount"] / peak * 165) for i, d in enumerate(last)]
    line = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    dots = "".join(
        f'<circle class="pulse" style="animation-delay:{i * 0.12:.2f}s" cx="{x:.0f}" cy="{y:.0f}" r="3.5" fill="#bb9af7"/>'
        for i, (x, y) in enumerate(pts))
    body = (
        f'<path class="area" d="{line} L{pts[-1][0]:.0f},245 L{pts[0][0]:.0f},245 Z" fill="{ACCENT}"/>'
        f'<path class="draw" d="{line}" fill="none" stroke="{ACCENT}" stroke-width="3" stroke-linejoin="round"/>'
        f"{dots}"
        f'<circle r="6" fill="#f7768e"><animateMotion dur="7s" repeatCount="indefinite" path="{line}"/></circle>'
        f'<text class="muted" x="55" y="268">{last[0]["date"]}</text>'
        f'<text class="muted" x="880" y="268">{last[-1]["date"]}</text>'
        f'<text class="muted" x="25" y="60">máx. {peak}/día</text>')
    return card(950, 285, f"{USER}'s Contribution Graph", body)


def stats(user, total_contrib):
    repos = user["repositories"]["nodes"]
    rows = [
        ("Total Stars Earned", sum(r["stargazerCount"] for r in repos)),
        ("Total Commits (last year)", user["contributionsCollection"]["totalCommitContributions"]
         + user["contributionsCollection"]["restrictedContributionsCount"]),
        ("Total PRs", user["pullRequests"]["totalCount"]),
        ("Total Issues", user["issues"]["totalCount"]),
        ("Followers", user["followers"]["totalCount"]),
        ("Repositories", user["repositories"]["totalCount"]),
    ]
    body = "".join(
        f'<circle class="pulse" style="animation-delay:{i * 0.25:.2f}s" cx="38" cy="{62 + i * 24}" r="4" fill="#9ece6a"/>'
        f'<text class="label" x="55" y="{67 + i * 24}">{name}:</text>'
        f'<text class="value" x="285" y="{67 + i * 24}">{value}</text>'
        for i, (name, value) in enumerate(rows))
    body += (
        f'<circle cx="415" cy="118" r="46" fill="none" stroke="#292e42" stroke-width="7"/>'
        f'<circle class="spin" cx="415" cy="118" r="46" fill="none" stroke="{ACCENT}" '
        f'stroke-width="7" stroke-dasharray="70 220" stroke-linecap="round"/>'
        f'<text class="value" x="415" y="116" text-anchor="middle">{total_contrib}</text>'
        f'<text class="muted" x="415" y="134" text-anchor="middle">contrib.</text>')
    return card(495, 215, f"{USER}'s GitHub Stats", body)


def languages(user):
    sizes, colors = Counter(), {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] += edge["size"]
            colors[name] = edge["node"]["color"] or ACCENT
    top = sizes.most_common(5)
    total = sum(sizes.values()) or 1
    body = ""
    for i, (name, size) in enumerate(top):
        pct = size / total * 100
        y = 58 + i * 30
        body += (
            f'<text class="label" x="25" y="{y + 13}">{escape(name)}</text>'
            f'<rect x="130" y="{y}" width="255" height="14" rx="7" fill="#292e42"/>'
            f'<rect class="bar" style="animation-delay:{i * 0.35:.2f}s" x="130" y="{y}" '
            f'width="{max(255 * pct / 100, 8):.0f}" height="14" rx="7" fill="{colors[name]}"/>'
            f'<text class="value" x="400" y="{y + 13}">{pct:.1f}%</text>')
    return card(495, 215, "Most Used Languages", body)


def streak(days, total):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    for c in reversed(counts if counts and counts[-1] else counts[:-1]):
        if not c:
            break
        current += 1
    cols = [("Total Contributions", total, days[0]["date"] + " – " + days[-1]["date"]),
            ("Current Streak", current, "days"),
            ("Longest Streak", longest, "days")]
    colors = ["#7aa2f7", "#f7768e", "#9ece6a"]
    body = ""
    for i, (name, value, sub) in enumerate(cols):
        x = 95 + i * 175
        color = colors[i]
        # Los tres círculos se mueven en bucle continuo, cada uno con su
        # ritmo y fase para que nunca queden sincronizados ni estáticos:
        # arco exterior girando, arco interior en sentido contrario y un
        # punto orbitando con pulso sobre el anillo. El círculo termina en
        # y=142 y las etiquetas van debajo (y=164/182), sin solaparse.
        body += (
            f'<circle cx="{x}" cy="96" r="46" fill="none" stroke="#292e42" stroke-width="5"/>'
            f'<circle class="spin" style="animation-duration:{8 + i * 1.7:.1f}s;'
            f'animation-delay:{-i * 2.7:.1f}s" cx="{x}" cy="96" r="46" fill="none" '
            f'stroke="{color}" stroke-width="5" stroke-dasharray="76 213" stroke-linecap="round"/>'
            f'<circle class="spin-rev" style="animation-duration:{6.5 + i * 1.3:.1f}s;'
            f'animation-delay:{-i * 1.9:.1f}s" cx="{x}" cy="96" r="38" fill="none" '
            f'stroke="{color}" stroke-width="3" stroke-dasharray="37 202" '
            f'stroke-linecap="round" opacity=".45"/>'
            f'<g class="orbit" style="animation-duration:{6 + i * 1.4:.1f}s;'
            f'animation-delay:{-i * 2.1:.1f}s">'
            f'<circle cx="{x}" cy="96" r="46" fill="none" stroke="transparent"/>'
            f'<circle class="pulse" style="animation-delay:{i * 0.4:.1f}s" '
            f'cx="{x}" cy="50" r="4.5" fill="{color}"/></g>')
        if i == 1:
            body += f'<text class="float" x="{x}" y="72" text-anchor="middle" font-size="22">🔥</text>'
        body += (f'<text class="value" x="{x}" y="110" text-anchor="middle" font-size="28">{value}</text>'
                 f'<text class="label" x="{x}" y="164" text-anchor="middle">{name}</text>'
                 f'<text class="muted" x="{x}" y="182" text-anchor="middle">{sub}</text>')
    return card(545, 195, "GitHub Streak", body)


def productive():
    hours = Counter()
    for page in (1, 2, 3):
        req = urllib.request.Request(
            f"https://api.github.com/users/{USER}/events/public?per_page=100&page={page}",
            headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req) as resp:
            events = json.load(resp)
        if not isinstance(events, list) or not events:
            break
        for event in events:
            if event.get("type") == "PushEvent":
                commits = len(event.get("payload", {}).get("commits", [])) or 1
                hours[int(event["created_at"][11:13])] += commits
    groups = [("🌅 Morning", range(6, 12), "#e0af68"),
              ("☀️ Afternoon", range(12, 18), "#9ece6a"),
              ("🌆 Evening", range(18, 24), "#bb9af7"),
              ("🌙 Night", range(0, 6), "#7aa2f7")]
    total = sum(hours.values()) or 1
    body = '<text class="muted" x="330" y="34">commits by hour (UTC)</text>'
    for i, (name, span, color) in enumerate(groups):
        pct = sum(hours[h] for h in span) / total * 100
        y = 58 + i * 32
        body += (
            f'<text class="label" x="25" y="{y + 13}">{name}</text>'
            f'<rect x="150" y="{y}" width="235" height="14" rx="7" fill="#292e42"/>'
            f'<rect class="bar" style="animation-delay:{i * 0.35:.2f}s" x="150" y="{y}" '
            f'width="{max(235 * pct / 100, 8):.0f}" height="14" rx="7" fill="{color}"/>'
            f'<text class="value" x="400" y="{y + 13}">{pct:.1f}%</text>')
    return card(495, 195, "Productive Hours", body)


def main():
    user = fetch()
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for week in cal["weeks"] for d in week["contributionDays"]]
    days = [d for d in days if d["date"] <= date.today().isoformat()]
    os.makedirs("assets", exist_ok=True)
    files = {
        "assets/activity-graph.svg": activity(days),
        "assets/github-stats.svg": stats(user, cal["totalContributions"]),
        "assets/top-languages.svg": languages(user),
        "assets/streak.svg": streak(days, cal["totalContributions"]),
        "assets/productive-hours.svg": productive(),
    }
    for path, content in files.items():
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        print("wrote", path)


if __name__ == "__main__":
    main()
