#!/usr/bin/env python3
"""Lint skill content depth, structure, specificity, placeholders and similarity."""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = "video-editing"
MIN_BODY_WORDS = 250
MIN_SECTION_WORDS = 20
MIN_SECTION_LEXICAL_DIVERSITY = 0.35
MIN_CONCRETE_SPECIFICS = 3
MIN_CONCRETE_SPECIFIC_DENSITY = 0.008
MAX_GENERIC_PHRASE_RATIO = 0.20
SECTION_SPECIFIC_MINIMUMS = {
    "purpose": 1,
    "workflow": 1,
    "input contract": 2,
    "executable implementation": 2,
    "editorial review and safeguards": 1,
}
SECTION_SPECIFICITY_HEADINGS = {
    "purpose": ("purpose", "mission", "objective", "role", "operating model",
                "editorial taxonomy", "editorial workflow"),
    "workflow": ("workflow", "procedure", "sequence", "operating model",
                 "operational sequence"),
    "input contract": ("input contract", "input schema", "json input",
                       "data contract", "configuration"),
    "executable implementation": ("executable implementation", "python toolkit",
                                   "python api", "module map", "cli", "implementation"),
    "editorial review and safeguards": ("editorial review", "editorial safeguards",
                                        "safeguards", "safety", "diagnostic",
                                        "quality gate", "editorial rules",
                                        "interpretation safeguards",
                                        "editorial distinctions"),
}
BODY_JACCARD_LIMIT = 0.30
BODY_CONTAINMENT_LIMIT = 0.70
DESCRIPTION_JACCARD_LIMIT = 0.45
DESCRIPTION_CONTAINMENT_LIMIT = 0.75

TOKEN_RE = re.compile(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", re.IGNORECASE)
NUMBER_SPECIFIC_RE = re.compile(r"\b\d+(?:\.\d+)?(?:\s*(?:fps|frames?|seconds?|secs?|s|ms|dB|LUFS|px|pixels?|%)?)\b", re.I)
TECHNIQUE_RE = re.compile(
    r"\b(?:J[- ]cut|L[- ]cut|match cut|smash cut|cutting on action|crossfade|"
    r"dip to black|dip to white|optical flow|scene detection|shot boundary|"
    r"eyeline match|graphic match|audio bridge|timecode|keyframe|inpainting|"
    r"delogo|BM25|FFprobe|FFmpeg|OpenCV|EDL|RMS|LUFS|jump cut|cutaway|B[- ]roll)\b",
    re.I,
)
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|FIXME|TBD|TBC|XXX|lorem\s+ipsum|coming\s+soon)\b"
    r"|(?:replace\s+(?:this|me|with)|your\s+(?:content|text|description)\s+here"
    r"|insert\s+(?:content|text|details)|to\s+be\s+(?:written|completed))",
    re.IGNORECASE,
)
GENERIC_DESCRIPTION_RE = re.compile(
    r"^(?:a\s+)?(?:general\s+)?(?:video\s+editing\s+)?(?:skill|tool|utility)"
    r"(?:\s+for\s+video\s+editing)?[.!]?$",
    re.IGNORECASE,
)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "into", "is", "it", "of", "on", "or", "the", "to", "use", "when",
    "with", "this", "that", "these", "those", "your", "their", "its",
    "using", "using", "based", "supplied", "provided", "across", "within",
}
EXCLUDED_DEPTH_HEADINGS = {
    "references", "python package installation", "module map", "cli",
    "runtime constraints",
}
REQUIRED_GROUPS = {
    "purpose": ("purpose", "mission", "objective", "role", "operating model",
                "editorial taxonomy"),
    "workflow": ("workflow", "procedure", "sequence", "operating model"),
    "input contract": ("input", "contract", "json", "configuration",
                       "data model", "dimensions", "annotation"),
    "executable implementation": ("executable", "implementation", "python", "cli", "toolkit",
                                   "api", "operations", "scoring"),
    "editorial review and safeguards": ("safeguard",
        "diagnostic", "interpretation", "editorial rules", "quality gate",
        "reporting", "error handling", "runtime constraints", "safety",
        "editorial distinctions", "validation"),
}
BOILERPLATE_PHRASES = (
    "this skill helps with video editing",
    "this skill is a comprehensive solution for all editing tasks",
    "follow these steps to edit any video",
    "the user can customize this template",
    "add your own content below",
    "this section will be completed later",
)


def tokens(text: str) -> list[str]:
    return [word.lower() for word in TOKEN_RE.findall(text)]


def shingles(text: str, width: int) -> set[str]:
    words = tokens(text)
    return {" ".join(words[i:i + width]) for i in range(max(0, len(words) - width + 1))}


def similarity(left: set[str], right: set[str]) -> tuple[float, float, float]:
    if not left or not right:
        return 0.0, 0.0, 0.0
    overlap = len(left & right)
    union = len(left | right)
    jaccard = overlap / union if union else 0.0
    containment = overlap / min(len(left), len(right))
    return max(jaccard, containment), jaccard, containment


def parse_document(path: Path) -> tuple[dict[str, str], str, str]:
    raw = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(raw)
    if not match:
        return {}, raw, raw
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip(chr(34) + chr(39))
    return fields, match.group(2), raw


def section_blocks(body: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"^##\s+(.+?)\s*$", body, re.MULTILINE))
    blocks = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        blocks.append((match.group(1).strip(), body[match.end():end]))
    return blocks


def _heading_matches(heading: str, terms: Iterable[str]) -> bool:
    normalized = re.sub(r"[^a-z0-9 ]+", " ", heading.lower())
    return any(term in normalized for term in terms)


@dataclass
class SkillDocument:
    name: str
    path: Path
    description: str
    body: str
    raw: str


def load_documents(root: Path) -> tuple[list[SkillDocument], list[str]]:
    catalog_path = root / "skill-catalog.json"
    errors: list[str] = []
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return [], [f"Cannot read skill catalog: {exc}"]
    if not isinstance(catalog, dict) or not isinstance(catalog.get("skills"), list):
        return [], ["skill-catalog.json must contain a skills array"]
    docs: list[SkillDocument] = []
    for entry in catalog["skills"]:
        if not isinstance(entry, dict):
            errors.append("Catalog contains a non-object skill entry")
            continue
        name, relative = entry.get("name"), entry.get("path")
        if not isinstance(name, str) or not isinstance(relative, str):
            errors.append("Catalog skill entries require string name and path")
            continue
        rel = Path(relative)
        if rel.is_absolute() or ".." in rel.parts or "\\" in relative:
            errors.append(f"{name}: unsafe catalog path {relative!r}")
            continue
        path = root / rel / "SKILL.md"
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(root.resolve())
            fields, body, raw = parse_document(resolved)
        except (OSError, UnicodeError, RuntimeError, ValueError) as exc:
            errors.append(f"{name}: cannot safely load {relative}/SKILL.md: {exc}")
            continue
        docs.append(SkillDocument(name=name, path=resolved,
                                  description=fields.get("description", ""),
                                  body=body, raw=raw))
    return docs, errors


def _package_symbols(root: Path | None) -> set[str]:
    """Return real Python module, class and function names from this repository."""
    if root is None or not root.exists():
        return set()
    symbols: set[str] = set()
    excluded = {".git", ".venv", "__pycache__", "node_modules", "site-packages"}
    for path in root.rglob("*.py"):
        if any(part in excluded for part in path.parts):
            continue
        if len(path.stem) >= 4:
            symbols.add(path.stem.lower())
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        symbols.update(name.lower() for name in re.findall(
            r"^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M
        ))
        symbols.update(name.lower() for name in re.findall(
            r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)\b", source, re.M
        ))
    return symbols


def _section_repetition_errors(label: str, heading: str, content: str) -> list[str]:
    fence = chr(96) * 3
    fenced_code = r"(?ms)^\s*" + re.escape(fence) + r".*?^\s*" + re.escape(fence) + r"\s*"
    prose = re.sub(fenced_code, "", content)
    fragments = re.split(r"(?<=[.!?])\s+|\n+", prose)
    sentences = []
    for fragment in fragments:
        words = tokens(fragment)
        if len(words) >= 7:
            sentences.append((fragment.strip(), set(words)))
    errors = []
    seen: set[str] = set()
    for index, (original, word_set) in enumerate(sentences):
        normalized = " ".join(tokens(original))
        if normalized in seen:
            errors.append(f"{label}: repeated sentence in section {heading!r}")
            break
        seen.add(normalized)
        for _, other_set in sentences[:index]:
            union = word_set | other_set
            score = len(word_set & other_set) / len(union) if union else 0.0
            if score >= 0.90 and min(len(word_set), len(other_set)) >= 7:
                errors.append(f"{label}: near-identical sentences in section {heading!r}")
                break
        if errors and heading in errors[-1]:
            break
    return errors


def _load_generic_phrases(root: Path | None) -> list[str]:
    candidates = ([root / "tools" / "generic_skill_phrases.json"] if root else [])
    candidates.append(Path(__file__).resolve().parent / "generic_skill_phrases.json")
    for path in candidates:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        phrases = data.get("phrases") if isinstance(data, dict) else None
        if isinstance(phrases, list):
            return [item.strip().lower() for item in phrases
                    if isinstance(item, str) and item.strip()]
    return []


def _package_identifiers(skill_doc: Path) -> set[str]:
    """Collect real package symbols, fields, files and CLI options; ignore tests."""
    package_root = skill_doc.parent
    identifiers: set[str] = set()
    excluded = {"tests", "__pycache__", ".pytest_cache", "build", "dist"}
    for path in package_root.rglob("*"):
        if not path.is_file() or any(part in excluded for part in path.parts):
            continue
        relative = path.relative_to(package_root).as_posix().lower()
        identifiers.add(relative)
        identifiers.add(path.name.lower())
        if len(path.stem) >= 4:
            identifiers.add(path.stem.lower())
        if path.suffix.lower() != ".py":
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        identifiers.update(name.lower() for name in re.findall(
            r"^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", source, re.M
        ))
        identifiers.update(name.lower() for name in re.findall(
            r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)\b", source, re.M
        ))
        identifiers.update(name.lower() for name in re.findall(
            r"^([A-Z][A-Z0-9_]{2,})\s*=", source, re.M
        ))
        identifiers.update(name.lower() for name in re.findall(
            r"\b[A-Z][A-Z0-9_]{3,}\b", source
        ))
        identifiers.update(option.lower() for option in re.findall(
            r"\.add_argument\(\s*['\"](--[A-Za-z0-9][A-Za-z0-9_-]*)",
            source,
        ))
    for path in package_root.rglob("*.json"):
        if any(part in excluded for part in path.parts):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        def visit(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    if isinstance(key, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{2,}", key):
                        identifiers.add(key.lower())
                    visit(child)
            elif isinstance(value, list):
                for child in value:
                    visit(child)
        visit(data)
    pyproject = package_root / "pyproject.toml"
    try:
        project_text = pyproject.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        project_text = ""
    identifiers.update(item.lower() for item in re.findall(
        r"^([A-Za-z_][A-Za-z0-9_-]+)\s*=", project_text, re.M
    ))
    return identifiers


def _section_specifics(content: str, package_identifiers: set[str]) -> tuple[int, int, int]:
    """Return distinct numeric thresholds, package identifiers and failure clauses."""
    numbers = {match.group(0).strip().lower() for match in NUMBER_SPECIFIC_RE.finditer(content)
               if re.search(r"(?:fps|frames?|seconds?|secs?|s|ms|db|lufs|px|pixels?|%)", match.group(0), re.I)
               or re.search(r"\b(?:at least|at most|no more than|less than|greater than|minimum|maximum|threshold)\s+\d", content[max(0, match.start()-24):match.end()+4], re.I)}
    lowered = content.lower()
    identifiers = {symbol for symbol in package_identifiers
                   if re.search(rf"(?<![a-z0-9_]){re.escape(symbol)}(?![a-z0-9_])", lowered)}
    # Named editing operations are concrete, skill-specific identifiers in the editorial contract.
    identifiers.update(
        f"editorial:{match.group(0).lower()}"
        for match in TECHNIQUE_RE.finditer(content)
    )
    failure_patterns = (
        r"\bfails?\s+when\b", r"\breject\s+if\b", r"\bdo\s+not\s+use\b",
        r"\bdo\s+not\b", r"\bmust\s+not\b", r"\bnever\b",
        r"\bwithout\s+explicit\s+permission\b", r"\bexplicit\s+approval\b",
        r"\bbefore\b", r"\bonly\s+when\b", r"\bno\s+code\s+path\b",
        r"\bnot\s+proof\b", r"\binsufficient\b", r"\bnot\s+supported\b",
        r"\bdoes\s+not\b", r"\bcannot\b",
    )
    failures = {pattern for pattern in failure_patterns if re.search(pattern, content, re.I)}
    return len(numbers), len(identifiers), len(failures)


def specificity_blocks(body: str) -> list[tuple[str, str]]:
    """Return level-two and level-three heading blocks for targeted section checks."""
    matches = list(re.finditer(r"^(#{2,3})\s+(.+?)\s*$", body, re.MULTILINE))
    blocks = []
    for index, match in enumerate(matches):
        level = len(match.group(1))
        end = len(body)
        for following in matches[index + 1:]:
            if len(following.group(1)) <= level:
                end = following.start()
                break
        blocks.append((match.group(2).strip(), body[match.end():end]))
    return blocks


def _generic_phrase_count(content: str, phrases: list[str]) -> tuple[int, int, float]:
    fence = chr(96) * 3
    fenced_code = r"(?ms)^\s*" + re.escape(fence) + r".*?^\s*" + re.escape(fence) + r"\s*"
    prose = re.sub(fenced_code, "", content)
    sentences = [part for part in re.split(r"(?<=[.!?])\s+|\n+", prose) if tokens(part)]
    generic_sentences = 0
    for sentence in sentences:
        lowered = sentence.lower()
        if any(re.search(
            rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", lowered
        ) for phrase in phrases):
            generic_sentences += 1
    total = max(1, len(sentences))
    return generic_sentences, total, generic_sentences / total


def _document_errors(doc: SkillDocument, package_identifiers: set[str] | None = None,
                     generic_phrases: list[str] | None = None) -> list[str]:
    errors: list[str] = []
    label = doc.name
    description = doc.description.strip()
    words = tokens(description)
    if len(words) < 12:
        errors.append(f"{label}: description needs at least 12 words (found {len(words)})")
    meaningful = {word for word in words if word not in STOP_WORDS}
    if len(meaningful) < 6:
        errors.append(f"{label}: description is not specific enough (fewer than 6 distinct content terms)")
    if GENERIC_DESCRIPTION_RE.fullmatch(description):
        errors.append(f"{label}: generic description is not allowed")

    body_words = tokens(doc.body)
    if len(body_words) < MIN_BODY_WORDS:
        errors.append(f"{label}: body needs at least {MIN_BODY_WORDS} words (found {len(body_words)})")
    if PLACEHOLDER_RE.search(doc.raw):
        errors.append(f"{label}: TODO/placeholder marker found")
    lowered = doc.raw.lower()
    for phrase in BOILERPLATE_PHRASES:
        if phrase in lowered:
            errors.append(f"{label}: boilerplate phrase found: {phrase!r}")

    blocks = section_blocks(doc.body)
    headings = [heading for heading, _ in blocks]
    all_headings = re.findall(r"^#{2,3}\s+(.+?)\s*$", doc.body, re.MULTILINE)
    intro = doc.body.split("\n## ", 1)[0]
    has_purpose = _heading_matches(" ".join(all_headings), REQUIRED_GROUPS["purpose"]) or len(tokens(intro)) >= 25
    for group, alternatives in REQUIRED_GROUPS.items():
        if group == "purpose" and has_purpose:
            continue
        if not any(_heading_matches(heading, alternatives) for heading in all_headings):
            errors.append(f"{label}: required section missing ({group})")
    for heading, content in blocks:
        normalized = re.sub(r"[^a-z0-9 ]+", " ", heading.lower()).strip()
        if normalized in EXCLUDED_DEPTH_HEADINGS:
            continue
        section_words = tokens(content)
        count = len(section_words)
        if count < MIN_SECTION_WORDS:
            errors.append(
                f"{label}: section {heading!r} is too shallow "
                f"({count} words; minimum {MIN_SECTION_WORDS})"
            )
        if count >= MIN_SECTION_WORDS:
            diversity = len(set(section_words)) / count
            if diversity < MIN_SECTION_LEXICAL_DIVERSITY:
                errors.append(
                    f"{label}: low lexical diversity in section {heading!r} "
                    f"({diversity:.3f}; minimum {MIN_SECTION_LEXICAL_DIVERSITY:.2f})"
                )
        errors.extend(_section_repetition_errors(label, heading, content))

    for heading, content in specificity_blocks(doc.body):
        matching_types = [group for group, alternatives in SECTION_SPECIFICITY_HEADINGS.items()
                          if _heading_matches(heading, alternatives)]
        for section_type in matching_types:
            numeric_count, identifier_count, failure_count = _section_specifics(
                content, package_identifiers or set()
            )
            measured = numeric_count + identifier_count + failure_count
            minimum = SECTION_SPECIFIC_MINIMUMS[section_type]
            if measured < minimum:
                errors.append(
                    f"{label}: section {heading!r} ({section_type}) concrete specifics "
                    f"measured {measured} (numbers={numeric_count}, "
                    f"package_identifiers={identifier_count}, "
                    f"failure_conditions={failure_count}; minimum {minimum})"
                )
        phrase_count, sentence_count, ratio = _generic_phrase_count(
            content, generic_phrases or []
        )
        if ratio > MAX_GENERIC_PHRASE_RATIO:
            errors.append(
                f"{label}: section {heading!r} generic-phrase ratio {ratio:.3f} "
                f"({phrase_count}/{sentence_count} sentences; maximum "
                f"{MAX_GENERIC_PHRASE_RATIO:.2f})"
            )

    specifics = _section_specifics(doc.body, package_identifiers or set())
    total_specifics = sum(specifics)
    density = total_specifics / max(1, len(body_words))
    if total_specifics < MIN_CONCRETE_SPECIFICS or density < MIN_CONCRETE_SPECIFIC_DENSITY:
        errors.append(
            f"{label}: document concrete specifics are too sparse "
            f"({total_specifics} measured; density {density:.3f}; "
            f"need at least {MIN_CONCRETE_SPECIFICS} and density "
            f"{MIN_CONCRETE_SPECIFIC_DENSITY:.3f})"
        )
    return errors


def lint_documents(docs: list[SkillDocument], root: Path | None = None) -> dict:
    errors: list[str] = []
    nearest: dict[str, dict] = {}
    generic_phrases = _load_generic_phrases(root)
    for doc in docs:
        errors.extend(_document_errors(doc, _package_identifiers(doc.path), generic_phrases))

    body_sets = {doc.name: shingles(
        re.sub(r"(?ms)^##\s+Python package installation\b.*\Z", "", doc.body), 3
    ) for doc in docs}
    description_sets = {doc.name: shingles(doc.description, 2) for doc in docs}
    duplicate_pairs: set[tuple[str, str, str]] = set()

    for doc in docs:
        nearest_score = -1.0
        nearest_item = None
        for other in docs:
            if other.name == doc.name:
                continue
            body_score, body_jaccard, body_containment = similarity(
                body_sets[doc.name], body_sets[other.name]
            )
            desc_score, desc_jaccard, desc_containment = similarity(
                description_sets[doc.name], description_sets[other.name]
            )
            combined = max(body_score, desc_score)
            if combined > nearest_score:
                nearest_score = combined
                nearest_item = {
                    "name": other.name,
                    "score": round(combined, 4),
                    "body_score": round(body_score, 4),
                    "description_score": round(desc_score, 4),
                }
            body_duplicate = (body_jaccard >= BODY_JACCARD_LIMIT
                              or body_containment >= BODY_CONTAINMENT_LIMIT)
            description_duplicate = (desc_jaccard >= DESCRIPTION_JACCARD_LIMIT
                                     or desc_containment >= DESCRIPTION_CONTAINMENT_LIMIT)
            if body_duplicate or description_duplicate:
                pair = tuple(sorted((doc.name, other.name))) + (
                    "body" if body_duplicate else "description",
                )
                if pair not in duplicate_pairs:
                    duplicate_pairs.add(pair)
                    errors.append(
                        f"{doc.name}: too similar to {other.name} "
                        f"(body={body_score:.3f}, description={desc_score:.3f})"
                    )
        if nearest_item:
            nearest[doc.name] = nearest_item
    return {"passed": not errors, "errors": errors, "nearest": nearest,
            "skill_count": len(docs)}


def lint_repository(root: Path | str = ROOT) -> dict:
    root_path = Path(root).resolve()
    docs, load_errors = load_documents(root_path)
    result = lint_documents(docs, root_path)
    result["errors"] = load_errors + result["errors"]
    result["passed"] = not result["errors"]
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    result = lint_repository(args.root)
    for name, item in sorted(result["nearest"].items()):
        print(f"NEAREST {name}: {item['name']} "
              f"(combined={item['score']:.3f}, body={item['body_score']:.3f}, "
              f"description={item['description_score']:.3f})")
    if result["errors"]:
        print("SKILL QUALITY LINT FAILED")
        for error in result["errors"]:
            print(f"- {error}")
        return 1
    print(f"SKILL QUALITY LINT PASSED: {result['skill_count']} skills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
