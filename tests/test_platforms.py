"""Schema and honesty checks for the platform catalog (platforms/*.json, docs/platforms/*.md)."""

import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PLATFORM_DIR = ROOT / "platforms"
DOCS_DIR = ROOT / "docs" / "platforms"

EXPECTED_IDS = {"youtube", "vimeo", "pornhub", "tiktok", "x"}
TOP_KEYS = {
    "schema_version", "id", "sources", "accepted_containers", "video_codecs", "audio_codecs",
    "max_bytes", "max_duration_seconds", "metadata", "profiles", "default_frame", "api", "notes",
    "generation",
}
OPTIONAL_KEYS = {"surfaces"}
SURFACE_KEYS = {
    "accepted_containers", "video_codecs", "max_bytes", "max_duration_seconds", "min_frame",
    "max_side_px", "fps_range", "source", "section", "claims", "note",
}
METADATA_KEYS = {"title_max_chars", "description_max_chars", "tags_max_chars"}
FRAMES = {"landscape", "portrait", "square"}
CLAIMS = {"documented", "environment_observed", "empirically_tested", "unavailable"}
TOKEN_NAME = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")


def load_all():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(PLATFORM_DIR.glob("*.json"))}


def is_https(url):
    parsed = urlparse(url)
    return parsed.scheme == "https" and bool(parsed.netloc)


def is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


class PlatformCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.platforms = load_all()

    def test_exactly_the_five_targets(self):
        self.assertEqual(set(self.platforms), EXPECTED_IDS)

    def test_contract_shape(self):
        for pid, data in self.platforms.items():
            with self.subTest(platform=pid):
                self.assertEqual(set(data) - OPTIONAL_KEYS, TOP_KEYS)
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
                    self.assertEqual(source["accessed"], "2026-12-09")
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
                self.assertEqual(set(profiles), FRAMES)
                for frame, size in profiles.items():
                    self.assertEqual(set(size), {"width", "height"})
                    w, h = size["width"], size["height"]
                    self.assertTrue(is_positive_int(w) and is_positive_int(h))
                    # yuv420p H.264 targets need even dimensions
                    self.assertEqual((w % 2, h % 2), (0, 0), frame)
                self.assertGreater(profiles["landscape"]["width"], profiles["landscape"]["height"])
                self.assertGreater(profiles["portrait"]["height"], profiles["portrait"]["width"])
                self.assertEqual(profiles["square"]["width"], profiles["square"]["height"])
                self.assertIn(data["default_frame"], FRAMES)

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
        from trndsttr_media.platforms import load_platform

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
                self.assertEqual(clip["aspect"], "16:9" if frame["width"] > frame["height"] else "9:16")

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
