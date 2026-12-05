from __future__ import annotations

import pytest

from render_worker import WorkerInputError, validate_https_url, validate_worker_inputs


HOSTS = "github.com,raw.githubusercontent.com,objects.githubusercontent.com"


def valid_inputs(**changes):
    values = {"edl_url": "https://github.com/tradegic-death-06/repo/releases/download/v1/assembly.json",
              "output_name": "studio-render", "quality_profile": "visually_lossless",
              "max_size_mb": "29", "max_duration_seconds": "600", "allowed_hosts": HOSTS}
    values.update(changes)
    return values


def test_accepts_valid_owner_configured_dispatch_inputs():
    result = validate_worker_inputs(**valid_inputs())
    assert result["max_size_mb"] == 29
    assert result["max_duration_seconds"] == 600
    assert result["video_crf"] == 16
    assert result["output_name"] == "studio-render"


@pytest.mark.parametrize("url", [
    "http://github.com/owner/repo/file.edl",
    "ftp://github.com/file.edl",
    "https://github.com.evil.example/file.edl",
    "https://github.com@evil.example/file.edl",
    "https://github.com:444/file.edl",
    "https://127.0.0.1/file.edl",
    "https://[::1]/file.edl",
    "https://gіthub.com/file.edl",
    "https://github.com\\@evil.example/file.edl",
    "https://github.com/file.edl\n;curl",
    "https://github.com/file.edl#fragment",
])
def test_rejects_unsafe_urls(url):
    with pytest.raises(WorkerInputError):
        validate_https_url(url, HOSTS)


@pytest.mark.parametrize("output_name", [
    "../escape", "/tmp/output", "$(touch /tmp/pwned)", chr(96) + "id" + chr(96),
    "name;curl", "line\nbreak", "Ｕｎｉｃｏｄｅ", ".hidden", "bad/name",
])
def test_rejects_output_name_injection_and_path_traversal(output_name):
    with pytest.raises(WorkerInputError):
        validate_worker_inputs(**valid_inputs(output_name=output_name))


@pytest.mark.parametrize("quality", ["high;curl", "$(id)", chr(96) + "uname" + chr(96), "VISUALLY_LOSSLESS", ""])
def test_quality_is_a_strict_enum(quality):
    with pytest.raises(WorkerInputError):
        validate_worker_inputs(**valid_inputs(quality_profile=quality))


@pytest.mark.parametrize("size", ["0", "513", "29\n;curl", "$(id)", chr(96) + "id" + chr(96), "٢٩", "1.5"])
def test_size_cap_rejects_injection_and_out_of_range_values(size):
    with pytest.raises(WorkerInputError):
        validate_worker_inputs(**valid_inputs(max_size_mb=size))


@pytest.mark.parametrize("duration", ["0", "1801", "30\n" + chr(96) + "id" + chr(96), "$(id)", "６００", "-1", "1.2"])
def test_duration_cap_rejects_injection_and_out_of_range_values(duration):
    with pytest.raises(WorkerInputError):
        validate_worker_inputs(**valid_inputs(max_duration_seconds=duration))


def test_allowlist_is_exact_and_does_not_accept_wildcards_or_unicode():
    with pytest.raises(WorkerInputError):
        validate_https_url("https://sub.github.com/file", HOSTS)
    with pytest.raises(WorkerInputError):
        validate_worker_inputs(**valid_inputs(allowed_hosts="*.github.com"))
    with pytest.raises(WorkerInputError):
        validate_worker_inputs(**valid_inputs(allowed_hosts="gіthub.com"))


def test_empty_allowlist_configuration_uses_explicit_github_host_defaults():
    result = validate_worker_inputs(**valid_inputs(allowed_hosts=None))
    assert result["allowed_hosts"] >= {"github.com", "raw.githubusercontent.com"}
