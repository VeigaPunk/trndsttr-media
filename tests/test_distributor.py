"""Offline tests for distributor handoff surfaces: no network, no credentials.

The distributor module only reads a local release report and returns the shared
``operator_required`` envelope; nothing here contacts a distributor.
"""

from __future__ import annotations

import inspect
import json
from urllib.parse import urlsplit

import pytest

from trndsttr_media.clients import common, distributor

OFFICIAL_HOSTS = {
    "cdbaby": {"cdbaby.com", "www.cdbaby.com"},
    "distrokid": {"distrokid.com", "www.distrokid.com"},
    "routenote": {"routenote.com", "www.routenote.com"},
    "tunecore": {"tunecore.com", "www.tunecore.com"},
}
FORBIDDEN_NAMES = ("token", "secret", "password", "api_key", "apikey", "client_secret", "access_key")


def report(tracks=3, platform="spotify", kind="media-release", schema_version=1):
    return {
        "kind": kind,
        "schema_version": schema_version,
        "platform": platform,
        "artist": "Ol' Fan",
        "source": "/music/ost",
        "out": "/music/ost/out",
        "normalize": False,
        "tracks": [
            {
                "index": index,
                "source": f"/music/ost/{index:02d}.mp3",
                "title": f"Track {index}",
                "sha256": "0" * 64,
                "deliverable": f"audio/{index:02d} - Track {index}.wav",
                "ok": True,
            }
            for index in range(1, tracks + 1)
        ],
        "checks": {},
        "evidence": "documented",
    }


def write_release(tmp_path, name="out", payload=None, text=None, tracks=3):
    out = tmp_path / name
    out.mkdir()
    body = text if text is not None else json.dumps(report(tracks=tracks) if payload is None else payload)
    (out / "release.json").write_text(body, encoding="utf-8")
    return out


def test_providers_shape_and_official_https_portals():
    entries = distributor.providers()
    assert [entry["id"] for entry in entries] == ["cdbaby", "distrokid", "routenote", "tunecore"]
    for entry in entries:
        assert set(entry) == {"id", "name", "portal", "handoff", "note"}
        assert entry["name"]
        assert entry["handoff"] == "web"
        assert "no distributor api" in entry["note"].lower()
        parts = urlsplit(entry["portal"])
        assert parts.scheme == "https"
        assert parts.hostname in OFFICIAL_HOSTS[entry["id"]]
        assert parts.path == "/" and not parts.query and not parts.fragment
    assert {entry["id"]: entry["name"] for entry in entries} == {
        "cdbaby": "CD Baby",
        "distrokid": "DistroKid",
        "routenote": "RouteNote",
        "tunecore": "TuneCore",
    }


def test_providers_returns_fresh_dicts():
    first = distributor.providers()
    first[0]["portal"] = "https://example.invalid/"
    assert distributor.providers()[0]["portal"] == distributor.PROVIDERS["cdbaby"]["portal"]


def test_field_catalog_marks_isrc_and_upc_optional():
    assert distributor.REQUIRED_FIELDS == (
        "artist", "title", "cover", "audio", "explicit",
        "language", "genre", "release_date", "territory", "rights",
    )
    assert distributor.OPTIONAL_FIELDS == ("isrc", "upc")
    assert not set(distributor.REQUIRED_FIELDS) & set(distributor.OPTIONAL_FIELDS)


def test_unknown_provider_is_invalid_arguments(tmp_path):
    out = write_release(tmp_path)
    with pytest.raises(common.UploadError) as caught:
        distributor.validate_provider("bandcamp")
    assert caught.value.code == "invalid_arguments"
    assert caught.value.details["providers"] == ["cdbaby", "distrokid", "routenote", "tunecore"]

    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("bandcamp", out)
    assert caught.value.code == "invalid_arguments"

    for empty in (None, ""):
        with pytest.raises(common.UploadError) as caught:
            distributor.validate_provider(empty)
        assert caught.value.code == "invalid_arguments"


def test_handoff_is_always_operator_required(tmp_path):
    out = write_release(tmp_path, tracks=4)
    for entry in distributor.providers():
        result = distributor.handoff(entry["id"], out)
        assert result["success"] is False
        assert result["code"] == "operator_required"
        assert result["provider"] == entry["id"]
        assert result["provider_name"] == entry["name"]
        assert result["portal"] == entry["portal"]
        assert entry["portal"] in result["message"]
        assert result["required_fields"] == list(distributor.REQUIRED_FIELDS)
        assert result["optional_fields"] == ["isrc", "upc"]
        assert result["package"] == {
            "path": str((out / "release.json").resolve()),
            "platform": "spotify",
            "tracks": 4,
        }
        assert result["docs"] == distributor.INGESTION_DOC
        assert result["evidence"] == "operator_required"
        assert common.exit_code_for(result) == common.EXIT_STOPPED == 3
        lowered = result["message"].lower()
        for claim in ("published", "uploaded", "delivered successfully", "api key"):
            assert claim not in lowered


def test_handoff_accepts_the_report_file_or_its_directory(tmp_path):
    out = write_release(tmp_path)
    by_dir = distributor.handoff("tunecore", out)
    by_file = distributor.handoff("tunecore", out / "release.json")
    assert by_dir == by_file


def test_package_missing_is_invalid_arguments(tmp_path):
    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("distrokid", None)
    assert caught.value.code == "invalid_arguments"

    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("distrokid", "")
    assert caught.value.code == "invalid_arguments"

    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("distrokid", tmp_path / "missing")
    assert caught.value.code == "invalid_arguments"

    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("distrokid", empty)
    assert caught.value.code == "invalid_arguments"

    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("distrokid", {"kind": "media-release"})
    assert caught.value.code == "invalid_arguments"


@pytest.mark.parametrize(
    "payload,text",
    [
        (None, "{not json"),
        (report(kind="media-render"), None),
        (report(schema_version=2), None),
        (report(platform=""), None),
        ({**report(), "tracks": "four"}, None),
    ],
    ids=["bad-json", "wrong-kind", "wrong-schema", "no-platform", "bad-tracks"],
)
def test_malformed_release_report_is_invalid_arguments(tmp_path, payload, text):
    out = write_release(tmp_path, payload=payload, text=text)
    with pytest.raises(common.UploadError) as caught:
        distributor.handoff("cdbaby", out)
    assert caught.value.code == "invalid_arguments"
    assert caught.value.message


def test_no_token_or_secret_parameters(tmp_path):
    out = write_release(tmp_path)
    forbidden = set(FORBIDDEN_NAMES) | {f"{name}_env" for name in FORBIDDEN_NAMES}
    for name in ("providers", "validate_provider", "handoff"):
        parameters = set(inspect.signature(getattr(distributor, name)).parameters)
        assert not parameters & forbidden

    result = distributor.handoff("routenote", out)
    keys = set()

    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                keys.add(key.lower())
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    walk(result)
    for name in forbidden:
        assert name not in keys
