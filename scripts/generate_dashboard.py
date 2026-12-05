
import json
import os
import urllib.request
from pathlib import Path
from datetime import datetime, timezone, timedelta
from html import escape

USERNAME = "U-ARUN07"
TOKEN = os.environ.get("PROFILE_TOKEN")

if not TOKEN:
    raise RuntimeError("PROFILE_TOKEN secret is missing.")

OUTPUT = Path("assets")
OUTPUT.mkdir(exist_ok=True)


def github_api(url, payload=None):
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "User-Agent": USERNAME,
        "X-GitHub-Api-Version": "2022-11-28",
    }

    data = json.dumps(payload).encode() if payload else None
    request = urllib.request.Request(url, data=data, headers=headers)

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode())


def get_repositories():
    repositories = []
    page = 1

    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&per_page=100&page={page}"
        )
        result = github_api(url)

        if not result:
            break

        repositories.extend(
            repo for repo in result
            if not repo.get("private", True)
            and not repo.get("fork", False)
            and not repo.get("archived", False)
        )

        if len(result) < 100:
            break

        page += 1

    return repositories


def get_contributions():
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=364)

    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """

    variables = {
        "login": USERNAME,
        "from": f"{start.isoformat()}T00:00:00Z",
        "to": f"{today.isoformat()}T23:59:59Z",
    }

    result = github_api(
        "https://api.github.com/graphql",
        {"query": query, "variables": variables},
    )

    if result.get("errors"):
        raise RuntimeError(str(result["errors"]))

    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def svg_header(width, height, title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg"
    width="{width}" height="{height}" viewBox="0 0 {width} {height}">
    <title>{escape(title)}</title>
    <rect width="100%" height="100%" rx="14" fill="#0D1117"/>
    <text x="24" y="34" fill="#10B981" font-size="17"
    font-family="Arial" font-weight="bold">{escape(title)}</text>
    '''


def save_svg(filename, content):
    (OUTPUT / filename).write_text(
        content + "</svg>", encoding="utf-8"
    )
    print(f"Created assets/{filename}")


def generate_stats(repositories, calendar):
    stars = sum(r["stargazers_count"] for r in repositories)
    forks = sum(r["forks_count"] for r in repositories)

    metrics = [
        ("PUBLIC REPOS", len(repositories)),
        ("TOTAL STARS", stars),
        ("TOTAL FORKS", forks),
        ("CONTRIBUTIONS", calendar["totalContributions"]),
    ]

    svg = svg_header(700, 190, "GITHUB OVERVIEW")

    for i, (label, value) in enumerate(metrics):
        x = 25 + i * 170

        svg += f'''
        <rect x="{x}" y="58" width="150" height="105"
        rx="10" fill="#161B22" stroke="#30363D"/>
        <text x="{x + 75}" y="103" text-anchor="middle"
        fill="#10B981" font-size="27" font-weight="bold"
        font-family="Arial">{value}</text>
        <text x="{x + 75}" y="133" text-anchor="middle"
        fill="#C9D1D9" font-size="11"
        font-family="Arial">{label}</text>
        '''

    save_svg("github-stats.svg", svg)


def generate_languages(repositories):
    totals = {}

    for repo in repositories:
        languages = github_api(repo["languages_url"])

        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size

    selected = sorted(
        totals.items(), key=lambda item: item[1], reverse=True
    )[:8]

    total = sum(size for _, size in selected) or 1

    colors = [
        "#10B981", "#38BDF8", "#A78BFA", "#F59E0B",
        "#F472B6", "#60A5FA", "#F87171", "#A3E635"
    ]

    svg = svg_header(700, 220, "MOST USED LANGUAGES")

    current_x = 25

    for i, (language, size) in enumerate(selected):
        width = 650 * size / total
        svg += (
            f'<rect x="{current_x:.2f}" y="58" '
            f'width="{width:.2f}" height="12" '
            f'fill="{colors[i]}"/>'
        )
        current_x += width

        column = i % 2
        row = i // 2
        x = 30 + column * 330
        y = 105 + row * 30

        percentage = size / total * 100

        svg += f'''
        <circle cx="{x}" cy="{y - 4}" r="5" fill="{colors[i]}"/>
        <text x="{x + 14}" y="{y}" fill="#E6EDF3"
        font-size="13" font-family="Arial">{escape(language)}</text>
        <text x="{x + 290}" y="{y}" text-anchor="end"
        fill="#8B949E" font-size="12"
        font-family="Arial">{percentage:.1f}%</text>
        '''

    if not selected:
        svg += '<text x="30" y="110" fill="#E6EDF3">No language data found.</text>'

    save_svg("top-languages.svg", svg)


def generate_activity(calendar):
    days = [
        day
        for week in calendar["weeks"]
        for day in week["contributionDays"]
    ]

    maximum = max(
        (day["contributionCount"] for day in days), default=0
    )

    colors = [
        "#161B22", "#0E4429", "#006D32", "#26A641", "#39D353"
    ]

    svg = svg_header(1000, 180, "CONTRIBUTION ACTIVITY")

    for index, day in enumerate(days):
        week = index // 7
        weekday = index % 7
        count = day["contributionCount"]

        level = 0 if count == 0 or maximum == 0 else min(
            4, max(1, int(count / maximum * 4) + 1)
        )

        x = 25 + week * 14
        y = 60 + weekday * 14

        svg += f'''
        <rect x="{x}" y="{y}" width="11" height="11"
        rx="2" fill="{colors[level]}">
        <title>{day["date"]}: {count} contributions</title>
        </rect>
        '''

    svg += '<text x="25" y="174" fill="#8B949E" font-size="11">Less</text>'

    for i, color in enumerate(colors):
        svg += (
            f'<rect x="{65 + i * 17}" y="164" width="11" '
            f'height="11" rx="2" fill="{color}"/>'
        )

    svg += '<text x="160" y="174" fill="#8B949E" font-size="11">More</text>'

    save_svg("contribution-graph.svg", svg)


def main():
    print("Fetching GitHub data...")

    repositories = get_repositories()
    calendar = get_contributions()

    generate_stats(repositories, calendar)
    generate_languages(repositories)
    generate_activity(calendar)

    print("All dashboard cards generated successfully!")


if __name__ == "__main__":
    main()
