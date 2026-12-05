
import json
import urllib.request
from datetime import datetime, timezone

USERNAME = "U-ARUN07"
README_FILE = "README.md"

START_MARKER = "<!-- REPO-LIST:START -->"
END_MARKER = "<!-- REPO-LIST:END -->"


def fetch_repositories():
    repositories = []
    page = 1

    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&sort=updated&direction=desc"
            f"&per_page=100&page={page}"
        )

        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "GitHub-Profile-Updater"
            }
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))

        if not data:
            break

        repositories.extend(data)

        if len(data) < 100:
            break

        page += 1

    return repositories


def generate_repository_list(repositories):
    content = []

    content.append(
        f"### 📚 Total Public Repositories: {len(repositories)}"
    )
    content.append("")

    updated = datetime.now(timezone.utc).strftime(
        "%d %B %Y, %H:%M UTC"
    )

    content.append(f"*Last updated: {updated}*")
    content.append("")

    repositories.sort(
        key=lambda repo: repo.get("pushed_at") or "",
        reverse=True
    )

    for repo in repositories:
        name = repo["name"]
        url = repo["html_url"]

        description = (
            repo.get("description") or "No description provided."
        )

        description = (
            description.replace("\n", " ")
            .replace("\r", " ")
            .replace("|", "\\|")
        )

        language = repo.get("language") or "Not specified"
        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)

        content.append(f"### 📁 [{name}]({url})")
        content.append("")
        content.append(description)
        content.append("")
        content.append(
            f"**Language:** {language} | "
            f"⭐ {stars} | 🍴 {forks}"
        )
        content.append("")
        content.append("---")
        content.append("")

    if not repositories:
        content.append("No public repositories found.")

    return "\n".join(content)


def update_readme(repository_content):
    with open(README_FILE, "r", encoding="utf-8") as file:
        readme = file.read()

    if START_MARKER not in readme or END_MARKER not in readme:
        raise ValueError(
            "Repository markers are missing from README.md"
        )

    before, remaining = readme.split(START_MARKER, 1)
    _, after = remaining.split(END_MARKER, 1)

    updated_readme = (
        before
        + START_MARKER
        + "\n\n"
        + repository_content
        + "\n"
        + END_MARKER
        + after
    )

    with open(README_FILE, "w", encoding="utf-8") as file:
        file.write(updated_readme)


def main():
    print("Fetching GitHub repositories...")

    repositories = fetch_repositories()

    repository_content = generate_repository_list(repositories)

    update_readme(repository_content)

    print(
        f"Successfully updated README with "
        f"{len(repositories)} public repositories."
    )


if __name__ == "__main__":
    main()
