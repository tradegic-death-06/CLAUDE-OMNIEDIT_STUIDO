"""Repository documentation consistency checks (no network or media tools required)."""
from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
DOC_PATHS = (
    "README.md", "CONTRIBUTING.md", "STATUS.md", "CHANGELOG.md", "SECURITY.md",
    "video-editing/README.md", "animation/README.md", "media/README.md",
    "brain/README.md", "render/README.md", "perception/README.md",
    "docs/COMMUNITY_CONTRIBUTIONS.md", "docs/ISEKAI_HARVEST.md", "docs/OWNER_SETUP_CHECKLIST.md",
    "docs/SAFETY_AND_USAGE_LIMITS.md",
)
COMMAND_RE = re.compile(r"\b(?:omniedit-[a-z-]+|media-annotate)\b")
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
INLINE_CODE_RE = re.compile(r"\x60([^\x60\n]+)\x60")
FENCED_CODE_RE = re.compile(r"\x60{3}[^\n]*\n(.*?)\x60{3}", re.DOTALL)
PYTHON_VERSION_RE = re.compile(r"\bPython\s+(\d+)\.(\d+)\b", re.IGNORECASE)
SKILL_COUNT_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\d+)"
    r"\s+(?:(?:independent|existing|catalogued)\s+)?(?:Claude\s+)?"
    r"(?:skills\b|skill(?=\s*(?:[.,;:!?)]|$)|\s+(?:is|exists|available|in|currently|total)\b))",
    re.IGNORECASE,
)
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
}


def _code_contexts(text: str):
    """Yield code-only text from fenced blocks and inline spans."""
    for match in FENCED_CODE_RE.finditer(text):
        for line in match.group(1).splitlines():
            yield line
    fenced_spans = [match.span() for match in FENCED_CODE_RE.finditer(text)]
    for match in INLINE_CODE_RE.finditer(text):
        if any(start <= match.start() < end for start, end in fenced_spans):
            continue
        yield match.group(1)


def load_project_metadata(root: Path) -> tuple[set[str], set[str]]:
    """Return declared console scripts and package distribution names."""
    scripts: set[str] = set()
    package_names: set[str] = set()
    for pyproject in root.rglob("pyproject.toml"):
        if any(part in {".git", ".venv", "venv", "build", "dist"} for part in pyproject.parts):
            continue
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, tomllib.TOMLDecodeError):
            continue
        project = data.get("project", {})
        scripts.update(project.get("scripts", {}).keys())
        name = project.get("name")
        if isinstance(name, str):
            package_names.add(name)
    return scripts, package_names


def check_unknown_commands(
    text: str, scripts: set[str], package_names: set[str] | None = None, source: str = "<text>"
) -> list[str]:
    """Check CLI-looking tokens in code only; package names exempt only in install/name context."""
    package_names = package_names or set()
    errors: list[str] = []
    seen: set[tuple[str, str]] = set()
    for context in _code_contexts(text):
        for match in COMMAND_RE.finditer(context):
            token = match.group(0)
            prefix = context[:match.start()]
            package_install = bool(re.search(r"\bpip\s+install\b", prefix, re.IGNORECASE))
            package_name_assignment = bool(re.search(r"^\s*name\s*=\s*['\"]?$", prefix, re.IGNORECASE))
            if token in package_names and (package_install or package_name_assignment):
                continue
            key = (token, context)
            if token not in scripts and key not in seen:
                errors.append(f"{source}: undocumented console command {token!r}")
                seen.add(key)
    return errors


def check_relative_links(text: str, root: Path, source_path: str, source: str | None = None) -> list[str]:
    """Require each relative Markdown link target to exist; anchors are ignored."""
    errors: list[str] = []
    source_file = root / source_path
    for match in MARKDOWN_LINK_RE.finditer(text):
        target = match.group(1).strip()
        if target.startswith("<") and ">" in target:
            target = target[1:target.index(">")]
        else:
            target = target.split()[0] if target else ""
        target = unquote(target.split("#", 1)[0])
        if not target or re.match(r"^(?:https?://|mailto:)", target, re.IGNORECASE):
            continue
        if target.startswith("//"):
            continue
        resolved = (source_file.parent / target).resolve()
        try:
            resolved.relative_to(root.resolve())
        except ValueError:
            errors.append(f"{source or source_path}: link escapes repository: {match.group(1)!r}")
            continue
        if not resolved.exists():
            errors.append(f"{source or source_path}: broken relative link {match.group(1)!r}")
    return errors


def check_python_versions(root: Path, package_readmes: dict[str, str] | None = None) -> list[str]:
    """Ensure stated Python versions meet each package's declared requires-python floor."""
    package_readmes = package_readmes or {
        "media": "media/README.md", "brain": "brain/README.md", "render": "render/README.md",
        "perception": "perception/README.md",
    }
    errors: list[str] = []
    for package, relative_readme in package_readmes.items():
        pyproject = root / package / "pyproject.toml"
        readme = root / relative_readme
        if not pyproject.is_file() or not readme.is_file():
            continue
        try:
            project = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("project", {})
            requirement = project.get("requires-python", "")
            floor_match = re.search(r">=\s*(\d+)\.(\d+)", requirement)
            text = readme.read_text(encoding="utf-8")
        except (OSError, UnicodeError, tomllib.TOMLDecodeError) as exc:
            errors.append(f"{relative_readme}: cannot read Python requirement metadata: {exc}")
            continue
        if not floor_match:
            continue
        floor = (int(floor_match.group(1)), int(floor_match.group(2)))
        for major, minor in PYTHON_VERSION_RE.findall(text):
            stated = (int(major), int(minor))
            if stated < floor:
                errors.append(
                    f"{relative_readme}: Python {stated[0]}.{stated[1]} is below "
                    f"{package}/pyproject.toml requires-python {requirement}"
                )
        if package == "render" and not re.search(r"\bPython\s+3\.11\b", text, re.IGNORECASE):
            errors.append("render/README.md: renderer documentation must state Python 3.11")
    return errors


def check_skill_counts(text: str, catalog_count: int, source: str = "<text>") -> list[str]:
    errors = []
    for match in SKILL_COUNT_RE.finditer(text):
        raw = match.group(1).lower()
        count = int(raw) if raw.isdigit() else NUMBER_WORDS[raw]
        if count != catalog_count:
            errors.append(f"{source}: says {count} skills but skill-catalog.json contains {catalog_count}")
    return errors


def check_stale_phrases(text: str, source: str = "<text>") -> list[str]:
    errors = []
    lowered = text.lower()
    if re.search(r"phase\s*4.{0,100}(?:not started|not implemented)", lowered, re.DOTALL):
        errors.append(f"{source}: stale claim says Phase 4 is not started or not implemented")
    if re.search(r"renderer.{0,100}future|future.{0,100}renderer", lowered, re.DOTALL):
        errors.append(f"{source}: stale claim describes the renderer as future work")
    if source.lower().endswith("changelog.md") and "has not been merged" in lowered:
        errors.append(f"{source}: changelog says work has not been merged")
    return errors


def check_status_rendering_contradiction(status_text: str, render_directory_exists: bool) -> list[str]:
    if render_directory_exists and re.search(
        r"(?:render(?:ing)?|renderer).{0,100}(?:missing|not available|not implemented|has not started)",
        status_text, re.IGNORECASE | re.DOTALL,
    ):
        return ["STATUS.md: claims rendering is missing although render/ exists"]
    return []


def documentation_paths(root: Path) -> list[str]:
    paths = [path for path in DOC_PATHS if (root / path).is_file()]
    paths.extend(
        path.relative_to(root).as_posix()
        for path in sorted((root / "docs").glob("*.md")) if path.is_file()
    )
    return sorted(set(paths))


def validate_docs(root: Path | str = ROOT) -> list[str]:
    """Run all consistency checks against a repository root; exposed for isolated tests."""
    root = Path(root).resolve()
    errors: list[str] = []
    scripts, package_names = load_project_metadata(root)
    try:
        catalog_data = json.loads((root / "skill-catalog.json").read_text(encoding="utf-8"))
        skill_count = len(catalog_data["skills"])
    except (OSError, UnicodeError, ValueError, KeyError, TypeError) as exc:
        errors.append(f"skill-catalog.json: cannot determine catalog skill count: {exc}")
        skill_count = 0

    for relative_path in documentation_paths(root):
        try:
            text = (root / relative_path).read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"{relative_path}: cannot read documentation: {exc}")
            continue
        errors.extend(check_unknown_commands(text, scripts, package_names, relative_path))
        errors.extend(check_relative_links(text, root, relative_path))
        errors.extend(check_skill_counts(text, skill_count, relative_path))
        errors.extend(check_stale_phrases(text, relative_path))

    errors.extend(check_python_versions(root))
    status_path = root / "STATUS.md"
    if status_path.is_file():
        errors.extend(check_status_rendering_contradiction(
            status_path.read_text(encoding="utf-8"), (root / "render").is_dir()
        ))
    return errors


def test_unknown_command_checker_detects_failure():
    errors = check_unknown_commands("Run \x60omniedit-not-a-real-command file\x60.", set(), set())
    assert errors and "omniedit-not-a-real-command" in errors[0]


def test_relative_link_checker_detects_failure(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    errors = check_relative_links("[missing](absent.md)", tmp_path, "docs/README.md")
    assert errors and "broken relative link" in errors[0]


def test_python_version_checker_detects_failure(tmp_path: Path):
    package = tmp_path / "media"
    package.mkdir()
    (package / "pyproject.toml").write_text(
        '[project]\nname = "sample-media"\nrequires-python = ">=3.10"\n', encoding="utf-8"
    )
    (package / "README.md").write_text("Python 3.9 is required.", encoding="utf-8")
    errors = check_python_versions(tmp_path, {"media": "media/README.md"})
    assert errors and "below" in errors[0]


def test_skill_count_checker_detects_failure():
    errors = check_skill_counts("This collection has nine skills.", 8)
    assert errors and "contains 8" in errors[0]


def test_stale_phrase_checker_detects_failure():
    errors = check_stale_phrases("Phase 4 execution/rendering has not started.")
    assert errors and "stale claim" in errors[0]


def test_package_names_are_ignored_only_in_package_context():
    packages = {"omniedit-media"}
    assert not check_unknown_commands("Run \x60pip install omniedit-media\x60", set(), packages)
    assert check_unknown_commands("Run \x60omniedit-media input.mp4\x60", set(), packages)


def test_repository_documentation_is_consistent():
    errors = validate_docs(ROOT)
    assert not errors, "\n".join(errors)


def test_every_markdown_file_in_docs_is_covered_by_the_checks():
    listed = {path for path in DOC_PATHS if path.startswith("docs/")}
    found = {f"docs/{path.name}" for path in (ROOT / "docs").glob("*.md")}
    assert found == listed, f"add or remove these in DOC_PATHS: {sorted(found ^ listed)}"
