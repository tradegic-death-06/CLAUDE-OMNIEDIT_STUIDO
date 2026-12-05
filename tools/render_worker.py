"""Owner-only, allowlisted EDL download and render worker for GitHub Actions."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from omniedit_brain.edl import validate_edl
from omniedit_render.engine import LocalBackend
from omniedit_render.errors import RenderError
from omniedit_render.planner import compile_render_plan


DEFAULT_ALLOWED_HOSTS = {
    "github.com", "raw.githubusercontent.com",
    "objects.githubusercontent.com", "release-assets.githubusercontent.com",
}
QUALITY_CRF = {"visually_lossless": 16, "preview": 22}
MAX_EDL_BYTES = 1_000_000
CHUNK_BYTES = 64 * 1024


class WorkerInputError(ValueError):
    """A dispatch input or downloaded EDL/media asset violates worker policy."""


def _allowed_hosts(value: str | set[str] | None) -> set[str]:
    if value is None or value == "":
        return set(DEFAULT_ALLOWED_HOSTS)
    raw = value.split(",") if isinstance(value, str) else list(value)
    hosts = set()
    for item in raw:
        host = str(item).strip().lower()
        if not host or not host.isascii() or not re.fullmatch(r"[a-z0-9.-]{1,253}", host):
            raise WorkerInputError("The HTTPS host allowlist contains an invalid host")
        if host.startswith(".") or host.endswith(".") or ".." in host or "*" in host:
            raise WorkerInputError("Wildcard or malformed allowlist hosts are not supported")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise WorkerInputError("IP-address hosts are not permitted")
        hosts.add(host)
    if not hosts:
        raise WorkerInputError("The HTTPS host allowlist cannot be empty")
    return hosts


def validate_https_url(value: str, allowed_hosts: str | set[str] | None = None) -> str:
    """Validate an HTTPS URL against exact host names; never accept userinfo or IPs."""
    if not isinstance(value, str) or not value or len(value) > 2048:
        raise WorkerInputError("URL must be non-empty text of at most 2048 characters")
    if not value.isascii() or any(ord(ch) < 33 or ord(ch) == 127 for ch in value) or "\\" in value:
        raise WorkerInputError("URL contains whitespace, control characters, backslashes or Unicode")
    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise WorkerInputError("URL syntax is invalid") from exc
    if parsed.scheme.lower() != "https" or not host:
        raise WorkerInputError("Only HTTPS URLs are permitted")
    if parsed.username is not None or parsed.password is not None:
        raise WorkerInputError("URL userinfo is not permitted")
    if port not in (None, 443):
        raise WorkerInputError("Only the default HTTPS port is permitted")
    if parsed.fragment:
        raise WorkerInputError("URL fragments are not permitted")
    normalized = _allowed_hosts(allowed_hosts)
    if host.lower() not in normalized:
        raise WorkerInputError("URL host is not on the configured HTTPS allowlist")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise WorkerInputError("IP-address URLs are not permitted")
    return value


def _bounded_integer(value: Any, label: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool):
        raise WorkerInputError(f"{label} must be an integer")
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and re.fullmatch(r"[0-9]{1,9}", value):
        number = int(value)
    else:
        raise WorkerInputError(f"{label} must contain ASCII decimal digits only")
    if number < minimum or number > maximum:
        raise WorkerInputError(f"{label} must be between {minimum} and {maximum}")
    return number


def validate_worker_inputs(*, edl_url: str, output_name: str, quality_profile: str,
                           max_size_mb: Any, max_duration_seconds: Any,
                           allowed_hosts: str | set[str] | None = None) -> dict[str, Any]:
    """Pure validator for workflow_dispatch inputs; safe to unit-test without network."""
    hosts = _allowed_hosts(allowed_hosts)
    url = validate_https_url(edl_url, hosts)
    if not isinstance(output_name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", output_name):
        raise WorkerInputError("output_name must be 1-64 ASCII letters, digits, dots, underscores or hyphens")
    if output_name in {".", ".."} or output_name.endswith("."):
        raise WorkerInputError("output_name is not a safe file stem")
    if quality_profile not in QUALITY_CRF:
        raise WorkerInputError("quality_profile must be visually_lossless or preview")
    size = _bounded_integer(max_size_mb, "max_size_mb", 1, 512)
    duration = _bounded_integer(max_duration_seconds, "max_duration_seconds", 1, 1800)
    return {"edl_url": url, "output_name": output_name,
            "quality_profile": quality_profile, "video_crf": QUALITY_CRF[quality_profile],
            "max_size_mb": size, "max_duration_seconds": duration,
            "allowed_hosts": hosts}


class _AllowlistRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: set[str]):
        super().__init__()
        self.allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_https_url(newurl, self.allowed_hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download(url: str, destination: Path, *, max_bytes: int,
              allowed_hosts: set[str]) -> int:
    validate_https_url(url, allowed_hosts)
    opener = urllib.request.build_opener(_AllowlistRedirectHandler(allowed_hosts))
    request = urllib.request.Request(url, headers={"User-Agent": "OMNIEDIT-RenderWorker/1.0"})
    total = 0
    try:
        with opener.open(request, timeout=30) as response, destination.open("wb") as output:
            validate_https_url(response.geturl(), allowed_hosts)
            content_length = response.headers.get("Content-Length")
            if content_length is not None:
                if not re.fullmatch(r"[0-9]{1,12}", content_length):
                    raise WorkerInputError("Download has an invalid Content-Length")
                if int(content_length) > max_bytes:
                    raise WorkerInputError("Download exceeds the configured size cap")
            while True:
                chunk = response.read(CHUNK_BYTES)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise WorkerInputError("Download exceeds the configured size cap")
                output.write(chunk)
    except WorkerInputError:
        destination.unlink(missing_ok=True)
        raise
    except (OSError, urllib.error.URLError, TimeoutError, ValueError) as exc:
        destination.unlink(missing_ok=True)
        raise WorkerInputError("HTTPS download failed or timed out") from exc
    if total == 0:
        destination.unlink(missing_ok=True)
        raise WorkerInputError("Downloaded file is empty")
    return total


def _probe_duration(path: Path) -> float:
    try:
        result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                 "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
                                capture_output=True, text=True, timeout=30, check=True)
        duration = float(result.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise WorkerInputError("A downloaded source could not be probed") from exc
    if not 0 < duration < float("inf"):
        raise WorkerInputError("A downloaded source has an invalid duration")
    return duration


def run_worker(inputs: dict[str, Any], *, output_root: Path | None = None) -> dict[str, Any]:
    """Download allowlisted EDL assets, render locally and leave only run artifacts."""
    root = (output_root or Path("worker-output")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    scratch = root / "_inputs"
    scratch.mkdir(parents=True, exist_ok=True)
    total_cap = inputs["max_size_mb"] * 1_000_000
    total_downloaded = 0
    edl_path = scratch / "assembly.edl.json"
    total_downloaded += _download(inputs["edl_url"], edl_path,
                                  max_bytes=min(MAX_EDL_BYTES, total_cap),
                                  allowed_hosts=inputs["allowed_hosts"])
    try:
        edl = json.loads(edl_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise WorkerInputError("Downloaded EDL is not valid UTF-8 JSON") from exc
    issues = validate_edl(edl)
    if issues:
        codes = ", ".join(sorted({item["code"] for item in issues}))
        raise WorkerInputError(f"Downloaded EDL failed structural validation: {codes}")
    sources = edl.get("sources")
    if not isinstance(sources, list) or not sources:
        raise WorkerInputError("EDL must contain at least one source")
    for source in sources:
        if not isinstance(source, dict):
            raise WorkerInputError("EDL source entries must be objects")
        uri = validate_https_url(source.get("uri"), inputs["allowed_hosts"])
        digest = hashlib.sha256(uri.encode("ascii")).hexdigest()
        suffix = Path(urlsplit(uri).path).suffix.lower()
        if not re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
            suffix = ".media"
        local_path = scratch / f"{digest}{suffix}"
        remaining = total_cap - total_downloaded
        if remaining <= 0:
            raise WorkerInputError("Total input downloads exceed max_size_mb")
        total_downloaded += _download(uri, local_path, max_bytes=remaining,
                                       allowed_hosts=inputs["allowed_hosts"])
        actual_duration = _probe_duration(local_path)
        if actual_duration > inputs["max_duration_seconds"]:
            raise WorkerInputError("A source exceeds max_duration_seconds")
        source["uri"] = str(local_path)
        source["duration_seconds"] = actual_duration

    options = edl.setdefault("render_options", {})
    if not isinstance(options, dict):
        raise WorkerInputError("EDL render_options must be an object")
    requested_crf = options.get("video_crf", inputs["video_crf"])
    if (isinstance(requested_crf, bool) or not isinstance(requested_crf, (int, float))
            or not float(requested_crf).is_integer()):
        raise WorkerInputError("EDL video_crf must be an integer")
    options["video_crf"] = min(int(requested_crf), inputs["video_crf"])
    size_cap = inputs["max_size_mb"] * 1_000_000
    existing_cap = options.get("max_output_size_bytes", size_cap)
    if (isinstance(existing_cap, bool) or not isinstance(existing_cap, (int, float))
            or not float(existing_cap).is_integer()):
        raise WorkerInputError("EDL max_output_size_bytes must be an integer")
    options["max_output_size_bytes"] = min(int(existing_cap), size_cap)

    output_path = root / f"{inputs['output_name']}.mp4"
    plan = compile_render_plan(edl, output=str(output_path))
    if plan["duration_seconds"] > inputs["max_duration_seconds"]:
        raise WorkerInputError("Rendered timeline exceeds max_duration_seconds")
    report = LocalBackend(max_output_size_bytes=size_cap).execute(edl, output_path)
    if not report.get("passed"):
        raise WorkerInputError("Rendered output did not pass integrity verification")

    split = report.get("size_limit", {}).get("split")
    if split and split.get("parts"):
        parts_dir = output_path.with_name(output_path.stem + "_parts")
        moved_parts = []
        for index, part in enumerate(split["parts"], start=1):
            source_part = Path(part["path"])
            destination = root / f"{inputs['output_name']}-part-{index:03d}{source_part.suffix}"
            shutil.move(str(source_part), str(destination))
            part["path"] = str(destination)
            moved_parts.append(str(destination))
        shutil.rmtree(parts_dir, ignore_errors=True)
        output_path.unlink(missing_ok=True)
        report["path"] = None
        report["output_parts"] = moved_parts
    report["input_bytes_downloaded"] = total_downloaded
    report["max_duration_seconds"] = inputs["max_duration_seconds"]
    report["max_size_mb"] = inputs["max_size_mb"]
    report_path = root / f"{inputs['output_name']}.verification.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                           encoding="utf-8")
    shutil.rmtree(scratch, ignore_errors=True)
    return report


def main() -> int:
    try:
        inputs = validate_worker_inputs(
            edl_url=os.environ.get("EDL_URL", ""),
            output_name=os.environ.get("OUTPUT_NAME", ""),
            quality_profile=os.environ.get("QUALITY_PROFILE", ""),
            max_size_mb=os.environ.get("MAX_SIZE_MB", ""),
            max_duration_seconds=os.environ.get("MAX_DURATION_SECONDS", ""),
            allowed_hosts=os.environ.get("ALLOWED_HOSTS") or None,
        )
        report = run_worker(inputs)
        print(f"Render completed. Verified: {report['passed']}. Output artifacts are in worker-output/.")
        return 0
    except (WorkerInputError, RenderError, OSError, ValueError) as exc:
        print(f"render-worker: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
