import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

USERNAME = "U-ARUN07"
PROFILE_REPO = "U-ARUN07"

README_PATH = Path("README.md")
START_MARKER = "<!-- REPO-LIST:START -->"
END_MARKER = "<!-- REPO-LIST:END -->"


def fetch_repositories():
    """Fetch all public repositories owned by the configured user."""
    repositories = []
    page = 1

    while True:
        query = urllib.parse.urlencode({
            "type": "owner",
            "sort": "updated",
            "direction": "desc",
            "per_page": 100,
            "page": page,
        })

        url = f"https://api.github.com/users/{USERNAME}/repos?{query}"

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"{USERNAME}-profile-readme-updater",
        }

        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"

        request = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"GitHub API returned HTTP {error.code}: {details}"
            ) from error
        except urllib.error.URLError as error:
            raise RuntimeError(
                f"Could not connect to GitHub API: {error}"
            ) from error

        if not isinstance(data, list):
            raise RuntimeError("Unexpected response received from GitHub API.")

        if not data:
            break

        repositories.extend(data)

        if len(data) < 100:
            break

        page += 1

    return repositories


def escape_markdown(value):
    """Escape characters that could break a Markdown table or link."""
    value = str(value or "")
    for character in ("\\", "`", "*", "_", "{", "}", "[", "]", "(", ")", "|", "<", ">", "#"):
        value = value.replace(character, f"\\{character}")
    return value.replace("\r", " ").replace("\n", " ").strip()


def build_repository_section(repositories):
    """Create a readable list of public repositories."""
    public_repositories = [
        repo for repo in repositories
        if not repo.get("private", True)
        and repo.get("name", "").lower() != PROFILE_REPO.lower()
        and not repo.get("archived", False)
    ]

    if not public_repositories:
        return "_No public repositories found yet._"

    lines = []

    for repo in public_repositories:
        name = escape_markdown(repo.get("name", "Repository"))
        url = repo.get("html_url", "")
        description = escape_markdown(
            repo.get("description") or "No description provided."
        )

        stars = repo.get("stargazers_count", 0)
        language = escape_markdown(repo.get("language") or "Not specified")

        lines.append(
            f"- **[{name}]({url})** — {description} "
            f"`⭐ {stars}` ` {language} `"
        )

    return "\n".join(lines)


def update_readme(section_content):
    """Replace the repository section without changing the rest of README."""
    if not README_PATH.exists():
        raise FileNotFoundError("README.md was not found in the repository root.")

    content = README_PATH.read_text(encoding="utf-8")

    if content.count(START_MARKER) != 1 or content.count(END_MARKER) != 1:
        raise RuntimeError(
            "README.md must contain exactly one start marker and one end marker."
        )

    start = content.index(START_MARKER) + len(START_MARKER)
    end = content.index(END_MARKER)

    if start >= end:
        raise RuntimeError("README repository markers are in the wrong order.")

    updated_content = (
        content[:start]
        + "\n"
        + section_content
        + "\n"
        + content[end:]
    )

    if updated_content != content:
        README_PATH.write_text(updated_content, encoding="utf-8")
        print("README.md updated successfully.")
    else:
        print("README.md is already up to date.")


def main():
    try:
        print(f"Fetching public repositories for {USERNAME}...")
        repositories = fetch_repositories()

        print(f"Fetched {len(repositories)} repositories.")
        section = build_repository_section(repositories)
        update_readme(section)

    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
