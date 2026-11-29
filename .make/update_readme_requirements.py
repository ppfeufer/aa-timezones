#!/usr/bin/env python3

"""
This script updates the README.md file with the requirements section based on the pyproject.toml file.
It looks for the markers <!-- requirements:generated:start --> and <!-- requirements:generated:end -->
to replace the content in between with the generated requirements table.
If the markers are not found, it will insert the requirements section before the "## Installation" heading or at the end of the README.md file if the heading is not present.
"""

# Standard Library
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT_FILE = ROOT / "pyproject.toml"
README_FILE = ROOT / "README.md"
START_MARKER = "<!-- requirements:generated:start -->"
END_MARKER = "<!-- requirements:generated:end -->"

# Mapping of known package names to their display names
DEPENDENCY_NAMES = {
    "allianceauth": "Alliance Auth",
    "allianceauth-discordbot": "AA-Discordbot",
    "celery": "Celery",
    "django-ckeditor-5": "Django CKEditor 5",
    "django-esi": "Django ESI",
    "django-eveonline-sde": "Django EVEOnline SDE",
    "unidecode": "Unidecode",
}


def parse_requirement(
    requirement: str,
    comment: str = "",
) -> dict[str, str]:
    """
    Extracts the package name, version constraint, and display name from a requirement string.
    It also includes any associated comment for the requirement.

    :param requirement: The requirement string (e.g., "package>=1.0").
    :param comment: An optional comment associated with the requirement.
    :return: A dictionary containing the name, constraint, package_name, and comment.
    """

    match = re.match(r"^([A-Za-z0-9_.-]+)(.*)$", requirement.strip())

    if not match:
        return {
            "name": requirement,
            "constraint": "",
            "package_name": requirement,
            "comment": comment,
        }

    package_name = match.group(1)
    constraint = match.group(2).strip()
    display_name = DEPENDENCY_NAMES.get(package_name.lower(), package_name)

    return {
        "name": display_name,
        "constraint": constraint,
        "package_name": package_name,
        "comment": comment,
    }


def dependency_comments() -> dict[str, str]:
    """
    Extracts comments associated with dependencies from the pyproject.toml file.

    :return: A dictionary mapping dependency names to their associated comments.
    """

    comments = {}

    for line in PYPROJECT_FILE.read_text(encoding="utf-8").splitlines():
        match = re.match(r'\s*["\']([^"\']+)["\']\s*,?\s*(?:#\s*(.*))?\s*$', line)

        if match and match.group(2):
            comments[match.group(1).strip()] = match.group(2).strip()

    return comments


def link_urls(text: str) -> str:
    """
    Converts URLs in the given text to markdown link format.

    :param text: The text containing URLs.
    :return: The text with URLs converted to markdown link format.
    """

    markdown_link_pattern = r"\[[^\]\n]+\]\([^) \n]+\)"
    url_pattern = r"https?://[^\s|]+"
    parts = re.split(f"({markdown_link_pattern})", text)

    for index, part in enumerate(parts):
        if re.fullmatch(markdown_link_pattern, part):
            continue

        parts[index] = re.sub(
            url_pattern,
            lambda match: f"[{match.group(0)}]({match.group(0)})",
            part,
        )

    return "".join(parts)


def generated_block(project: dict) -> str:
    """
    Generates a markdown block for the requirements section based on the project metadata.

    :param project: The project metadata.
    :return: A markdown block for the requirements section.
    """

    python_requirement = project.get("requires-python")
    dependencies = project.get("dependencies", [])
    comments = dependency_comments()

    # Sort dependencies to ensure that Alliance Auth dependencies are listed first
    allianceauth_dependencies = [
        requirement
        for requirement in dependencies
        if re.match(r"^allianceauth(?:\b|[<=>~!])", requirement.strip(), re.IGNORECASE)
    ]
    other_dependencies = [
        requirement
        for requirement in dependencies
        if not re.match(
            r"^allianceauth(?:\b|[<=>~!])", requirement.strip(), re.IGNORECASE
        )
    ]
    dependencies = allianceauth_dependencies + other_dependencies
    parsed_dependencies = []

    for requirement in dependencies:
        comment = comments.get(requirement.strip(), "")
        parsed_dependencies.append(parse_requirement(requirement, comment))

    has_comments = any(dependency["comment"] for dependency in parsed_dependencies)
    lines = [START_MARKER, "", '## Requirements<a name="requirements"></a>', ""]
    lines.extend(
        [
            "> [!NOTE]",
            ">",
            "> All requirements except Python are installed or updated automatically if needed.",
            ">",
            "> If the required Alliance Auth version is higher than your installed version, update Alliance Auth manually first to prevent issues.",
            "",
            (
                "| Requirement | Version constraint | Comment |"
                if has_comments
                else "| Requirement | Version constraint |"
            ),
            ("| --- | --- | --- |" if has_comments else "| --- | --- |"),
        ]
    )

    if python_requirement:
        lines.append(f"| Python | `{python_requirement}` |")

    for dependency in parsed_dependencies:
        linked_name = (
            f"[{dependency['name']}]"
            f"(https://pypi.org/project/{dependency['package_name']}/)"
        )

        constraint_text = (
            f"`{dependency['constraint']}`" if dependency["constraint"] else "—"
        )
        if has_comments:
            comment_text = link_urls(dependency["comment"])
            lines.append(f"| {linked_name} | {constraint_text} | {comment_text} |")
        else:
            lines.append(f"| {linked_name} | {constraint_text} |")

    lines.extend(["", END_MARKER])

    return "\n".join(lines)


def update_readme(readme: str, block: str) -> str:
    """
    Updates the README.md content by replacing or inserting the requirements section.

    :param readme: The current README.md content.
    :param block: The generated requirements block to insert.
    :return: The updated README.md content.
    """

    start = readme.find(START_MARKER)
    end = readme.find(END_MARKER)

    if start != -1 and end != -1 and end > start:
        end += len(END_MARKER)

        return readme[:start] + block + readme[end:]

    installation_heading = '## Installation<a name="installation"></a>'
    insertion = block + "\n\n"

    if installation_heading in readme:
        return readme.replace(
            installation_heading,
            insertion + installation_heading,
            1,
        )

    if readme and not readme.endswith("\n"):
        readme += "\n"

    return readme + "\n" + insertion


def main() -> None:
    """
    Main function to update the README.md file with the requirements section based on pyproject.toml.

    :return: None
    """

    with PYPROJECT_FILE.open("rb") as pyproject:
        data = tomllib.load(pyproject)

    project = data.get("project", {})
    readme = README_FILE.read_text(encoding="utf-8")
    updated = update_readme(readme, generated_block(project))

    if updated != readme:
        README_FILE.write_text(updated, encoding="utf-8")

    print("Updated README.md Requirements section from pyproject.toml")


if __name__ == "__main__":
    main()
