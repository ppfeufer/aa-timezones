#!/usr/bin/env python3

"""
Update the generated changelog section in README.md.

The latest stable release section is the first "##" section in CHANGELOG.md
whose version header is a stable semantic version. It is copied between the
changelog generated markers.
"""

# Standard Library
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHANGELOG_FILE = ROOT / "CHANGELOG.md"
README_FILE = ROOT / "README.md"
START_MARKER = "<!-- changelog:generated:start -->"
END_MARKER = "<!-- changelog:generated:end -->"
CONFIG_FILE = ROOT / ".make/config.ini"
CONFIG_OVERRIDE_FILE = ROOT / ".make/config-overrides.ini"
PARSE_CONFIG_FILE = ROOT / ".make/parse_config.py"

VERSION_HEADER = re.compile(r"^## \[([^]]+)]")
STABLE_VERSION = re.compile(r"^\d+\.\d+\.\d+(?:\+[0-9A-Za-z.-]+)?$")
VERSION_LINK = re.compile(r"^\[([^]]+)]:\s+(?:<([^>]+)>|(\S+))(?:\s+\"[^\"]*\")?\s*$")


def get_changelog_url() -> str:
    """
    Get the full changelog URL from the config files.

    :return: The full URL to the changelog file.
    """

    config_files = [CONFIG_FILE]

    if CONFIG_OVERRIDE_FILE.exists():
        config_files.append(CONFIG_OVERRIDE_FILE)

    result = subprocess.run(
        [
            sys.executable,
            str(PARSE_CONFIG_FILE),
            "--mode=env",
            *(str(config_file) for config_file in config_files),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    config = dict(
        line.split("=", 1) for line in result.stdout.splitlines() if "=" in line
    )
    repository = config["GIT__GIT_REPOSITORY"].rstrip("/")

    return f"{repository}/blob/master/CHANGELOG.md"


def latest_released_changes(changelog: str) -> str:
    """
    Extract the latest released changelog section from CHANGELOG.md.

    :param changelog: The content of the CHANGELOG.md file.
    :return: The latest released changelog section.
    """

    lines = changelog.splitlines()
    version_links = {}

    for line in lines:
        match = VERSION_LINK.match(line)

        if match:
            version_links[match.group(1).lower()] = match.group(2) or match.group(3)

    for index, line in enumerate(lines):
        match = VERSION_HEADER.match(line)
        version = match.group(1).strip() if match else ""

        if not STABLE_VERSION.fullmatch(version):
            continue

        section = [line]

        for following_line in lines[index + 1 :]:
            if VERSION_HEADER.match(following_line):
                break

            section.append(following_line)

        section_text = "\n".join(
            re.sub(r"^(#+)(?=\s)", lambda match: match.group(1) + "#", line)
            for line in section
        ).strip()

        version_url = version_links.get(version.lower())
        if version_url:
            section_text = re.sub(
                rf"^(###) \[{re.escape(version)}\]",
                rf"\1 [{version}]({version_url})",
                section_text,
                count=1,
            )

        return section_text

    raise RuntimeError("No released changelog section found in CHANGELOG.md")


def generated_block(section: str) -> str:
    """
    Generate the changelog block to be inserted into README.md.

    :param section: The latest released changelog section.
    :return: The generated changelog block.
    """

    full_changelog_url = get_changelog_url()

    return "\n".join(
        [
            START_MARKER,
            "",
            '## Changelog<a name="changelog"></a>',
            "",
            section,
            "",
            f"See the [full changelog]({full_changelog_url}).",
            "",
            END_MARKER,
        ]
    )


def update_readme(readme: str, block: str) -> str:
    """
    Update the changelog section in README.md with the generated block.

    :param readme: The content of the README.md file.
    :param block: The generated changelog block.
    :return: The updated README.md content with the changelog block replaced.
    """

    start = readme.find(START_MARKER)
    end = readme.find(END_MARKER)

    if start == -1 or end == -1 or end < start:
        raise RuntimeError("Changelog generated markers not found in README.md")

    end += len(END_MARKER)

    return readme[:start] + block + readme[end:]


def main() -> None:
    """
    Main function to update the changelog section in README.md from CHANGELOG.md.

    :return:
    """

    changelog = CHANGELOG_FILE.read_text(encoding="utf-8")
    readme = README_FILE.read_text(encoding="utf-8")
    updated = update_readme(readme, generated_block(latest_released_changes(changelog)))

    if updated != readme:
        README_FILE.write_text(updated, encoding="utf-8")

    print("Updated README.md Changelog section from CHANGELOG.md")


if __name__ == "__main__":
    main()
