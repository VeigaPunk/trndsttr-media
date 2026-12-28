"""Schema and honesty checks for the platform catalog (platforms/*.json, docs/platforms/*.md)."""

import copy
import json
import math
import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

from trndsttr_media.platforms import PlatformError, list_platforms, load_platform, validate_platform

ROOT = Path(__file__).resolve().parents[1]
PLATFORM_DIR = ROOT / "platforms"
DOCS_DIR = ROOT / "docs" / "platforms"

EXPECTED_IDS = {
    "youtube", "vimeo", "pornhub", "tiktok", "x", "spotify", "instagram", "facebook", "linkedin", "bluesky", "mastodon",
    "telegram", "dailymotion", "peertube",
}
TOP_KEYS = {
    "schema_version", "id", "sources", "accepted_containers", "video_codecs", "audio_codecs",
    "max_bytes", "max_duration_seconds", "metadata", "profiles", "default_frame", "api", "notes",
    "generation", "music",
}
# `music` is optional per the frozen contract: a profile without it stays video-only, and a profile
# that carries it is validated by MusicBlockTest.
OPTIONAL_KEYS = {"rewards", "cut", "surfaces", "music"}
REQUIRED_KEYS = TOP_KEYS - OPTIONAL_KEYS
SURFACE_KEYS = {
    "accepted_containers", "video_codecs", "max_bytes", "max_duration_seconds", "min_frame",
    "max_side_px", "fps_range", "source", "section", "claims", "note",
}
METADATA_KEYS = {"title_max_chars", "description_max_chars", "tags_max_chars"}
FRAMES = {"landscape", "portrait", "square"}
CLAIMS = {"documented", "environment_observed", "empirically_tested", "unavailable"}
TOKEN_NAME = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
MUSIC_ROLES = {"distributor", "wrap_video", "unsupported"}
MUSIC_INGESTION = {"distributor", "upload", "none"}


def load_all():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(PLATFORM_DIR.glob("*.json"))}


def _profile(platform_id="spotify", **overrides):
    data = {
        "schema_version": 1,
        "id": platform_id,
        "sources": [
            {
                "url": "https://example.test/music-delivery",
                "accessed": "2026-12-12",
                "section": "Music delivery",
                "claims": "documented",
            }
        ],
        "accepted_containers": ["mp4"],
        "video_codecs": ["h264"],
        "audio_codecs": ["aac"],
        "max_bytes": None,
        "max_duration_seconds": None,
        "metadata": {"title_max_chars": None, "description_max_chars": None, "tags_max_chars": None},
        "profiles": {
            "landscape": {"width": 1920, "height": 1080},
            "portrait": {"width": 1080, "height": 1920},
            "square": {"width": 1080, "height": 1080},
        },
        "default_frame": "square",
        "api": {"documented": False, "docs_url": "https://example.test/music-delivery"},
        "notes": ["schema fixture"],
    }
    data.update(overrides)
    return data


def _music_source():
    return {
        "url": "https://support.spotify.com/us/artists/article/getting-music-on-spotify",
        "accessed": "2026-12-12",
        "section": "Getting music on Spotify",
        "claims": "documented",
    }


def _music_distributor():
    return {
        "role": "distributor",
        "ingestion": "distributor",
        "accepted_containers": ["wav", "flac"],
        "audio_codecs": ["pcm_s24le", "pcm_s16le", "flac"],
        "sample_rate": 44100,
        "bit_depth": 24,
        "loudness_lufs": -14,
        "true_peak_dbtp": -1,
        "cover": {"width": 3000, "height": 3000, "formats": ["jpg", "png"], "max_bytes": None},
        "wrap": None,
        "notes": ["Spotify ingests audio only through distributors and labels."],
        "sources": [_music_source()],
    }


def _music_wrap():
    return {
        "role": "wrap_video",
        "ingestion": "upload",
        "accepted_containers": ["mp4"],
        "audio_codecs": ["aac"],
        "sample_rate": 48000,
        "bit_depth": None,
        "loudness_lufs": None,
        "true_peak_dbtp": None,
        "cover": {"width": 3000, "height": 3000, "formats": ["jpg", "png"], "max_bytes": 2097152},
        "wrap": {"frame": "square", "container": "mp4"},
        "notes": ["Audio files need a still cover to become a video."],
        "sources": [
            {
                "url": "https://support.google.com/youtube/troubleshooter/2888402",
                "accessed": "2026-12-12",
                "section": "Supported file formats",
                "claims": "documented",
            }
        ],
    }


def _music_unsupported():
    return {
        "role": "unsupported",
        "ingestion": "none",
        "accepted_containers": [],
        "audio_codecs": [],
        "sample_rate": None,
        "bit_depth": None,
        "loudness_lufs": None,
        "true_peak_dbtp": None,
        "cover": None,
        "wrap": None,
        "notes": [],
        "sources": [],
    }


def _without(block, *keys):
    trimmed = dict(block)
    for key in keys:
        trimmed.pop(key, None)
    return trimmed


def _nested(block, section, **changes):
    changed = copy.deepcopy(block)
    changed[section].update(changes)
    return changed


def is_https(url):
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc)


def is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


class PlatformCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platforms = load_all()

    def test_exactly_the_expected_targets(self):
        self.assertEqual(set(self.platforms), EXPECTED_IDS)

    def test_contract_shape(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                self.assertEqual(set(data) - OPTIONAL_KEYS, REQUIRED_KEYS)
                self.assertEqual(data["schema_version"], 1)
                self.assertEqual(data["id"], pid)
                self.assertEqual(set(data["metadata"]), METADATA_KEYS)
                self.assertEqual(set(data["api"]), {"documented", "docs_url"})
                self.assertIsInstance(data["api"]["documented"], bool)
                self.assertTrue(is_https(data["api"]["docs_url"]))

    def test_sources_are_dated_primary_https_sections(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                self.assertTrue(data["sources"])
                urls = [s["url"] for s in data["sources"]]
                self.assertEqual(len(urls), len(set(urls)), "duplicate source URL")
                for source in data["sources"]:
                    self.assertEqual(set(source), {"url", "accessed", "section", "claims"})
                    self.assertTrue(is_https(source["url"]), source["url"])
                    self.assertRegex(source["accessed"], r"^20\d{2}-\d{2}-\d{2}$")
                    self.assertTrue(source["section"].strip())
                    self.assertIn(source["claims"], CLAIMS)

    def test_docs_url_is_backed_by_a_source_host(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                hosts = {urlparse(s["url"]).netloc for s in data["sources"]}
                self.assertIn(urlparse(data["api"]["docs_url"]).netloc, hosts)

    def test_codec_and_container_lists_are_normalised(self):
        for pid, data in self.platforms.items():
            for key in ("accepted_containers", "video_codecs", "audio_codecs"):
                with self.subTest(platform=pid, key=key):
                    values = data[key]
                    self.assertIsInstance(values, list)
                    self.assertEqual(len(values), len(set(values)))
                    for value in values:
                        self.assertRegex(value, TOKEN_NAME)
            with self.subTest(platform=pid, key="accepted_containers"):
                self.assertTrue(data["accepted_containers"], "an upload target needs at least one container")

    def test_limits_are_positive_or_unknown(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                max_bytes = data["max_bytes"]
                self.assertTrue(max_bytes is None or is_positive_int(max_bytes))
                duration = data["max_duration_seconds"]
                self.assertTrue(
                    duration is None
                    or (isinstance(duration, (int, float)) and not isinstance(duration, bool) and duration > 0)
                )
                for key, value in data["metadata"].items():
                    self.assertTrue(value is None or is_positive_int(value), f"{key}={value!r}")

    def test_profiles_are_oriented_render_options(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                profiles = data["profiles"]
                # A distributor-role profile renders only the cover frame (Spotify's square 3000),
                # so it is not required to declare landscape/portrait video targets.
                role = (data.get("music") or {}).get("role")
                expected_frames = {data["default_frame"]} if role == "distributor" else set(FRAMES)
                self.assertEqual(set(profiles), expected_frames)
                for frame, size in profiles.items():
                    self.assertEqual(set(size), {"width", "height"})
                    w, h = size["width"], size["height"]
                    self.assertTrue(is_positive_int(w) and is_positive_int(h))
                    # yuv420p H.264 targets need even dimensions
                    self.assertEqual((w % 2, h % 2), (0, 0), frame)
                if "landscape" in profiles:
                    self.assertGreater(profiles["landscape"]["width"], profiles["landscape"]["height"])
                if "portrait" in profiles:
                    self.assertGreater(profiles["portrait"]["height"], profiles["portrait"]["width"])
                if "square" in profiles:
                    self.assertEqual(profiles["square"]["width"], profiles["square"]["height"])
                self.assertIn(data["default_frame"], profiles)

    def test_notes_are_nonempty_strings(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                self.assertTrue(data["notes"])
                for note in data["notes"]:
                    self.assertIsInstance(note, str)
                    self.assertTrue(note.strip())

    def test_surfaces_are_cited_bounded_and_api_matches_top_level(self):
        for pid, data in self.platforms.items():
            surfaces = data.get("surfaces")
            if surfaces is None:
                continue
            source_urls = {s["url"] for s in data["sources"]}
            for name, surface in surfaces.items():
                with self.subTest(platform=pid, surface=name):
                    self.assertEqual(set(surface), SURFACE_KEYS)
                    self.assertIn(surface["source"], source_urls)
                    self.assertIn(surface["claims"], CLAIMS)
                    for key in ("accepted_containers", "video_codecs"):
                        for value in surface[key]:
                            self.assertRegex(value, TOKEN_NAME)
                    for key in ("max_bytes", "max_duration_seconds", "max_side_px"):
                        self.assertTrue(surface[key] is None or is_positive_int(surface[key]), key)
                    frame = surface["min_frame"]
                    if frame is not None:
                        self.assertEqual(set(frame), {"width", "height"})
                        self.assertTrue(is_positive_int(frame["width"]) and is_positive_int(frame["height"]))
                    fps = surface["fps_range"]
                    if fps is not None:
                        self.assertEqual(len(fps), 2)
                        self.assertTrue(0 < fps[0] <= fps[1])
            if "api" in surfaces:
                with self.subTest(platform=pid, surface="api-vs-top-level"):
                    api = surfaces["api"]
                    self.assertEqual(api["max_bytes"], data["max_bytes"])
                    self.assertEqual(api["max_duration_seconds"], data["max_duration_seconds"])
                    self.assertEqual(sorted(api["accepted_containers"]), sorted(data["accepted_containers"]))
                    self.assertEqual(sorted(api["video_codecs"]), sorted(data["video_codecs"]))


class GenerationBlockTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platforms = load_all()

    def test_every_shipped_profile_validates_with_the_block(self):
        for pid in self.platforms:
            with self.subTest(platform=pid):
                data = load_platform(pid, PLATFORM_DIR)
                self.assertEqual(data["generation"], self.platforms[pid]["generation"], "returned verbatim")

    def test_exact_keys_and_honest_labels(self):
        for pid, data in self.platforms.items():
            gen = data["generation"]
            with self.subTest(platform=pid):
                self.assertEqual(set(gen), {"disclosure", "targets"})
                disclosure = gen["disclosure"]
                self.assertEqual(set(disclosure), {"field", "value", "surface", "evidence", "notes", "source"})
                self.assertTrue(is_https(disclosure["source"]))
                if disclosure["surface"] == "none":
                    self.assertIsNone(disclosure["field"])
                    self.assertEqual(disclosure["evidence"], "unavailable")
                else:
                    self.assertEqual(disclosure["evidence"], "documented")
                self.assertEqual(set(gen["targets"]), {"cover", "clip"})
                cover = gen["targets"]["cover"]
                if cover is not None:
                    self.assertEqual(
                        set(cover),
                        {"width", "height", "formats", "max_bytes", "api_field", "evidence", "source", "notes"},
                    )
                    self.assertTrue(is_https(cover["source"]))
                    self.assertIn(cover["evidence"], CLAIMS)
                    for fmt in cover["formats"]:
                        self.assertRegex(fmt, TOKEN_NAME)

    def test_clip_target_follows_default_frame(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                clip = data["generation"]["targets"]["clip"]
                frame = data["profiles"][data["default_frame"]]
                self.assertEqual((clip["width"], clip["height"]), (frame["width"], frame["height"]))
                divisor = math.gcd(clip["width"], clip["height"])
                self.assertEqual(clip["aspect"], f"{clip['width'] // divisor}:{clip['height'] // divisor}")

    def test_documented_api_disclosure_fields(self):
        expected = {"youtube": "status.containsSyntheticMedia", "tiktok": "post_info.is_aigc", "x": "made_with_ai"}
        for pid, field in expected.items():
            with self.subTest(platform=pid):
                disclosure = self.platforms[pid]["generation"]["disclosure"]
                self.assertEqual((disclosure["field"], disclosure["value"], disclosure["surface"]), (field, True, "api"))

    def test_docs_have_generated_assets_section_citing_sources(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                text = (DOCS_DIR / f"{pid}.md").read_text(encoding="utf-8")
                self.assertIn("## Generated assets", text)
                section = text.split("## Generated assets", 1)[1].split("\n## ", 1)[0]
                self.assertIn(data["generation"]["disclosure"]["source"], section)
                cover = data["generation"]["targets"]["cover"]
                if cover is not None:
                    self.assertIn(cover["source"], section)


class MusicBlockTest(unittest.TestCase):
    """The optional `music` block: role-dependent audio, wrap and evidence rules."""

    def assert_rejected(self, music):
        with self.assertRaises(PlatformError) as caught:
            validate_platform(_profile(music=music), "spotify")
        message = str(caught.exception)
        self.assertTrue(message.startswith("platform spotify:"), message)
        self.assertIn("music", message)

    def test_absent_block_keeps_video_only_behavior(self):
        validated = validate_platform(_profile(), "spotify")
        self.assertNotIn("music", validated)

    def test_null_block_makes_no_music_claim(self):
        validated = validate_platform(_profile(music=None), "spotify")
        self.assertIsNone(validated["music"])

    def test_distributor_block_round_trips(self):
        block = _music_distributor()
        validated = validate_platform(_profile(music=block), "spotify")
        self.assertEqual(validated["music"], block)

    def test_wrap_video_block_round_trips(self):
        block = _music_wrap()
        validated = validate_platform(_profile("youtube", music=block), "youtube")
        self.assertEqual(validated["music"], block)

    def test_wrap_container_may_come_from_platform_containers(self):
        block = _music_wrap()
        block["accepted_containers"] = ["wav", "flac"]
        validated = validate_platform(_profile("youtube", music=block), "youtube")
        self.assertEqual(validated["music"]["wrap"]["container"], "mp4")

    def test_wrap_video_audio_allowlist_is_optional(self):
        block = _music_wrap()
        block.pop("accepted_containers")
        block.pop("audio_codecs")
        validate_platform(_profile("youtube", music=block), "youtube")

    def test_unsupported_block_accepts_null_cover_and_empty_citations(self):
        block = _music_unsupported()
        validated = validate_platform(_profile("pornhub", music=block), "pornhub")
        self.assertEqual(validated["music"], block)

    def test_notes_and_sources_may_be_empty(self):
        block = _music_distributor()
        block["notes"] = []
        block["sources"] = []
        validate_platform(_profile(music=block), "spotify")

    def test_every_shipped_profile_still_loads(self):
        for pid in EXPECTED_IDS:
            with self.subTest(platform=pid):
                data = load_platform(pid, PLATFORM_DIR)
                self.assertEqual(data["id"], pid)

    def test_every_shipped_music_block_validates(self):
        for pid, raw in load_all().items():
            with self.subTest(platform=pid):
                validated = load_platform(pid, PLATFORM_DIR)
                if raw.get("music") is None:
                    self.assertIsNone(validated.get("music"))
                else:
                    self.assertIn(validated["music"]["role"], MUSIC_ROLES)
                    self.assertIn(validated["music"]["ingestion"], MUSIC_INGESTION)

    def test_temp_directory_profile_with_music_loads(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "spotify.json").write_text(
                json.dumps(_profile(music=_music_distributor())), encoding="utf-8"
            )
            self.assertEqual(list_platforms(directory), ["spotify"])
            data = load_platform("spotify", directory)
            self.assertEqual(data["music"]["role"], "distributor")

    def test_invalid_music_blocks_are_rejected(self):
        cases = [
            ("role is missing", _without(_music_distributor(), "role")),
            ("role is unknown", {**_music_distributor(), "role": "upload"}),
            ("ingestion is missing", _without(_music_distributor(), "ingestion")),
            ("ingestion is unknown", {**_music_distributor(), "ingestion": "webbridge"}),
            ("distributor carries a wrap", {**_music_distributor(), "wrap": {"frame": "square", "container": "mp4"}}),
            ("distributor has no cover", {**_music_distributor(), "cover": None}),
            ("distributor has no containers", _without(_music_distributor(), "accepted_containers")),
            ("distributor has empty containers", {**_music_distributor(), "accepted_containers": []}),
            ("distributor has empty codecs", {**_music_distributor(), "audio_codecs": []}),
            ("distributor has no sample rate", _without(_music_distributor(), "sample_rate")),
            ("distributor sample rate is zero", {**_music_distributor(), "sample_rate": 0}),
            ("distributor sample rate is text", {**_music_distributor(), "sample_rate": "44100"}),
            ("distributor bit depth is negative", {**_music_distributor(), "bit_depth": -24}),
            ("distributor bit depth is a bool", {**_music_distributor(), "bit_depth": True}),
            ("cover width is odd", _nested(_music_distributor(), "cover", width=3001)),
            ("cover height is zero", _nested(_music_distributor(), "cover", height=0)),
            ("cover width is a float", _nested(_music_distributor(), "cover", width=3000.0)),
            ("cover formats are empty", _nested(_music_distributor(), "cover", formats=[])),
            ("cover formats are not a list", _nested(_music_distributor(), "cover", formats="jpg")),
            ("cover max_bytes is zero", _nested(_music_distributor(), "cover", max_bytes=0)),
            ("cover max_bytes is text", _nested(_music_distributor(), "cover", max_bytes="2MB")),
            ("loudness is text", {**_music_distributor(), "loudness_lufs": "loud"}),
            ("true peak is a bool", {**_music_distributor(), "true_peak_dbtp": True}),
            ("wrap_video has no wrap", {**_music_wrap(), "wrap": None}),
            ("wrap_video has no cover", {**_music_wrap(), "cover": None}),
            ("wrap frame is unknown", _nested(_music_wrap(), "wrap", frame="wide")),
            ("wrap container is not accepted", _nested(_music_wrap(), "wrap", container="mov")),
            ("wrap container is not a string", _nested(_music_wrap(), "wrap", container=5)),
            ("unsupported ingests uploads", {**_music_unsupported(), "ingestion": "upload"}),
            ("unsupported carries a wrap", {**_music_unsupported(), "wrap": {"frame": "square", "container": "mp4"}}),
            ("notes contain an empty string", {**_music_distributor(), "notes": ["ok", ""]}),
            ("notes are not a list", {**_music_distributor(), "notes": "note"}),
            ("sources are not a list", {**_music_distributor(), "sources": {"url": "https://example.test"}}),
            ("source is not an object", {**_music_distributor(), "sources": ["https://example.test"]}),
            (
                "source url is plain http",
                {
                    **_music_distributor(),
                    "sources": [
                        {"url": "http://example.test", "accessed": "2026-12-12", "section": "x", "claims": "documented"}
                    ],
                },
            ),
            (
                "source claims are unknown",
                {
                    **_music_distributor(),
                    "sources": [
                        {"url": "https://example.test", "accessed": "2026-12-12", "section": "x", "claims": "verified"}
                    ],
                },
            ),
            (
                "source section is empty",
                {
                    **_music_distributor(),
                    "sources": [
                        {
                            "url": "https://example.test",
                            "accessed": "2026-12-12",
                            "section": "  ",
                            "claims": "documented",
                        }
                    ],
                },
            ),
            ("music is a list", ["distributor"]),
            ("music is a string", "distributor"),
        ]
        for label, block in cases:
            with self.subTest(case=label):
                self.assert_rejected(block)


class PlatformDocsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platforms = load_all()

    def test_each_platform_has_docs_citing_every_catalog_source(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                doc = DOCS_DIR / f"{pid}.md"
                self.assertTrue(doc.is_file(), doc)
                text = doc.read_text(encoding="utf-8")
                for source in data["sources"]:
                    self.assertIn(source["url"], text)

    def test_docs_never_inline_bearer_secrets(self):
        auth_header = re.compile(r"Authorization:\s*(?:bearer|Bearer)\s+(\S+)")
        for doc in sorted(DOCS_DIR.glob("*.md")):
            text = doc.read_text(encoding="utf-8")
            for match in auth_header.finditer(text):
                with self.subTest(doc=doc.name, value=match.group(1)):
                    self.assertTrue(match.group(1).startswith("$"), "token must come from an environment variable")

    def test_index_links_every_platform_page(self):
        index = (DOCS_DIR / "README.md").read_text(encoding="utf-8")
        for pid in self.platforms:
            self.assertIn(f"({pid}.md)", index)

    def test_each_platform_doc_defines_three_success_tiers(self):
        for pid in self.platforms:
            with self.subTest(platform=pid):
                text = (DOCS_DIR / f"{pid}.md").read_text(encoding="utf-8")
                self.assertIn("## Success evidence", text)
                section = text.split("## Success evidence", 1)[1].split("\n## ", 1)[0]
                for tier in ("| Transferred |", "| Processed |", "| Public |"):
                    self.assertIn(tier, section)


if __name__ == "__main__":
    unittest.main()
