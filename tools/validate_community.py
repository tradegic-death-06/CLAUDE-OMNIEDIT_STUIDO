"""Validate community-only data changes without executing contribution content."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Mapping

import jsonschema


MAX_FILE_BYTES = 256 * 1024
MAX_TOTAL_BYTES = 1024 * 1024
SCHEMA_PATH = Path(__file__).parent / "schemas" / "community-recipe.schema.json"
MARKDOWN_META = re.compile(r"\A<!--\s*recipe-metadata\s*(\{.*?\})\s*-->\s*", re.S)
FORBIDDEN_SUFFIXES = {".py", ".sh", ".js", ".ps1", ".yml", ".yaml"}
BIDI_CLASSES = {"RLO", "LRO", "RLE", "LRE", "PDF", "RLI", "LRI", "FSI", "PDI"}
INJECTION_PATTERNS = [
    re.compile(r"\bignore\s+(?:all\s+)?previous\s+instructions\b", re.I),
    re.compile(r"\bsystem\s+prompt\b", re.I),
    re.compile(r"\bdeveloper\s+message\b", re.I),
    re.compile(r"\breveal\s+(?:the\s+)?hidden\s+prompt\b", re.I),
    re.compile(r"<\|(?:system|assistant|developer|user|tool)(?:\s+[^|]*)?\|>", re.I),
    re.compile(r"<\s*/?\s*tool_call\s*>", re.I),
    re.compile(r"\btool[-_ ]call\b", re.I),
    re.compile(r"\b(?:functions|tools)\.(?:exec|call|invoke)\b", re.I),
    re.compile(r"\bto\s*=\s*(?:python|browser|web|tool|functions)\b", re.I),
    re.compile(r"\{\s*['\"]tool_calls?['\"]\s*:", re.I),
    re.compile(r"\{\s*['\"]tool['\"]\s*:\s*['\"]", re.I),
]


def _json_no_duplicate_keys(text: str) -> Any:
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON object key")
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=unique_object)


def _walk_strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from _walk_strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk_strings(item)


def _check_text_safety(text: str, label: str) -> list[str]:
    errors = []
    for char in text:
        if unicodedata.category(char) == "Cf" or unicodedata.bidirectional(char) in BIDI_CLASSES:
            errors.append(f"{label}: Unicode formatting/bidi control characters are not permitted")
            break
    normalized = unicodedata.normalize("NFKC", text)
    for pattern in INJECTION_PATTERNS:
        if pattern.search(normalized):
            errors.append(f"{label}: prompt-injection or tool-call syntax is not permitted")
            break
    return errors


def _validate_path(path: str) -> list[str]:
    errors = []
    if not isinstance(path, str) or not path:
        return ["Changed path is empty or invalid"]
    if not path.isascii():
        errors.append(f"{path!r}: non-ASCII paths are not permitted")
    if "\x00" in path or "\\" in path or any(ord(c) < 32 or ord(c) == 127 for c in path):
        errors.append(f"{path!r}: control characters or backslashes are not permitted in paths")
    if path.startswith("/") or re.match(r"^[A-Za-z]:", path):
        errors.append(f"{path!r}: absolute paths are not permitted")
    raw_parts = path.split("/")
    if any(part in {"", ".", ".."} for part in raw_parts):
        errors.append(f"{path!r}: empty, dot and traversal path components are not permitted")
    if any(part.startswith(".") for part in raw_parts):
        errors.append(f"{path!r}: hidden files and directories are not permitted")
    if re.search(r"%(?:2e|2f|5c)", path, re.I):
        errors.append(f"{path!r}: encoded traversal/separator sequences are not permitted")
    if not path.startswith("community/"):
        errors.append(f"{path!r}: community contributions may change files only under community/")
    if PurePosixPath(path).name.casefold() == "skill.md":
        errors.append(f"{path!r}: SKILL.md files are not community recipe data")
    suffix = PurePosixPath(path).suffix.lower()
    if suffix in FORBIDDEN_SUFFIXES:
        errors.append(f"{path!r}: executable/workflow file types are forbidden under community/")
    elif suffix not in {".json", ".md"}:
        errors.append(f"{path!r}: only JSON and Markdown data files are permitted")
    return errors


def _validate_recipe(path: str, content: bytes, schema: dict[str, Any]) -> list[str]:
    errors = []
    try:
        decoded = content.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return [f"{path}: data must be valid UTF-8"]
    if decoded.startswith("\ufeff"):
        return [f"{path}: UTF-8 BOM is not permitted"]
    if path.lower().endswith(".json"):
        try:
            metadata = _json_no_duplicate_keys(decoded)
        except (json.JSONDecodeError, ValueError):
            return [f"{path}: invalid JSON or duplicate object keys"]
        body_text = ""
    else:
        match = MARKDOWN_META.match(decoded)
        if not match:
            return [f"{path}: Markdown must begin with a JSON recipe-metadata comment"]
        try:
            metadata = _json_no_duplicate_keys(match.group(1))
        except (json.JSONDecodeError, ValueError):
            return [f"{path}: Markdown recipe metadata is invalid JSON"]
        body_text = decoded[match.end():].strip()
        if len(body_text) < 40:
            errors.append(f"{path}: Markdown recipe body must contain at least 40 characters")
    try:
        jsonschema.validate(instance=metadata, schema=schema)
    except jsonschema.ValidationError:
        errors.append(f"{path}: recipe metadata does not match the community recipe schema")
    except jsonschema.SchemaError:
        errors.append("Internal community recipe schema is invalid")
    for value in _walk_strings(metadata):
        errors.extend(_check_text_safety(value, path))
    if body_text:
        errors.extend(_check_text_safety(body_text, path))
    return errors


def validate_changed_paths(changed_paths: Iterable[str], file_contents: Mapping[str, bytes | str],
                           *, symlink_paths: Iterable[str] = (),
                           max_file_bytes: int = MAX_FILE_BYTES,
                           max_total_bytes: int = MAX_TOTAL_BYTES,
                           schema: dict[str, Any] | None = None) -> list[str]:
    """Pure validation surface for malicious fixtures and local tests."""
    schema = schema or json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    symlinks = set(symlink_paths)
    errors = []
    total = 0
    paths = list(changed_paths)
    for path in paths:
        errors.extend(_validate_path(path))
        if path in symlinks:
            errors.append(f"{path}: symlinks are forbidden")
        content = file_contents.get(path)
        if content is None:
            continue  # A deletion has no new blob to validate.
        data = content.encode("utf-8") if isinstance(content, str) else content
        if not isinstance(data, bytes):
            errors.append(f"{path}: content must be bytes or text")
            continue
        total += len(data)
        if len(data) > max_file_bytes:
            errors.append(f"{path}: file exceeds the {max_file_bytes}-byte limit")
            continue
        if PurePosixPath(path).suffix.lower() in {".json", ".md"} and path.startswith("community/"):
            errors.extend(_validate_recipe(path, data, schema))
    if total > max_total_bytes:
        errors.append(f"Community change exceeds the {max_total_bytes}-byte total limit")
    return errors


def _git(root: Path, *args: str, binary: bool = False):
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError("Git diff inspection failed")
    return result.stdout if binary else result.stdout.decode("utf-8", errors="strict")


def validate_git_diff(root: Path, base: str, head: str) -> list[str]:
    changed_raw = _git(root, "diff", "--name-only", "-z", "--no-renames",
                       f"{base}...{head}", binary=True)
    changed = [item.decode("utf-8", errors="strict") for item in changed_raw.split(b"\x00") if item]
    if not any(path.startswith("community/") for path in changed):
        return []  # Not a community-data contribution PR.
    tree_raw = _git(root, "ls-tree", "-r", "-z", head, binary=True)
    symlinks = set()
    for item in tree_raw.split(b"\x00"):
        if not item:
            continue
        meta, raw_path = item.split(b"\t", 1)
        mode = meta.split(b" ", 1)[0]
        path = raw_path.decode("utf-8", errors="strict")
        if mode == b"120000":
            symlinks.add(path)
    contents: dict[str, bytes] = {}
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    errors = []
    total = 0
    for path in changed:
        errors.extend(_validate_path(path))
        if path in symlinks:
            errors.append(f"{path}: symlinks are forbidden")
            continue
        try:
            size_text = _git(root, "cat-file", "-s", f"{head}:{path}")
            size = int(size_text.strip())
        except RuntimeError:
            continue  # Deleted path: path policy still applies, but there is no new blob.
        total += size
        if size > MAX_FILE_BYTES:
            errors.append(f"{path}: file exceeds the {MAX_FILE_BYTES}-byte limit")
            continue
        if PurePosixPath(path).suffix.lower() in {".json", ".md"} and path.startswith("community/"):
            content = _git(root, "show", f"{head}:{path}", binary=True)
            contents[path] = content
    if total > MAX_TOTAL_BYTES:
        errors.append(f"Community change exceeds the {MAX_TOTAL_BYTES}-byte total limit")
    for path, content in contents.items():
        errors.extend(_validate_recipe(path, content, schema))
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args(argv)
    try:
        errors = validate_git_diff(Path(args.repo_root).resolve(), args.base, args.head)
    except (OSError, RuntimeError, UnicodeError) as exc:
        print(f"community validation could not inspect the Git diff: {exc}", file=sys.stderr)
        return 2
    if errors:
        for error in errors:
            print(f"community validation: {error}", file=sys.stderr)
        return 1
    print("Community data validation passed (or no community data changed).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
