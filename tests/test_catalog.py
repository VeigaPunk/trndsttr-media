import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "catalog" / "tools.json").read_text(encoding="utf-8"))
TOOLS = CATALOG["tools"]
BY_ID = {tool["id"]: tool for tool in TOOLS}

TIERS = {"documented", "environment_observed", "empirically_tested", "unavailable"}
VERDICTS = {"adopt", "optional", "reject", "defer"}
REQUIRED = {"id", "version", "license", "source_url", "docs_url", "cli", "niche", "verdict", "evidence"}
ALLOWED = REQUIRED | {"fallback"}

# The 31 research lanes plus the FFmpeg baseline; ids renamed in the catalog are mapped.
RESEARCH_LANES = {
    "ffmpeg", "lavfi", "zscale", "libplacebo", "gpac", "mp4box", "shaka-packager", "bento4",
    "ffmpeg-nvenc", "ffmpeg-vaapi", "svt-av1", "rav1e", "x265", "mkvtoolnix", "gstreamer",
    "mlt-melt", "opentimelineio", "remotion", "moviepy", "losslesscut", "vapoursynth",
    "mediainfo", "exiftool", "imagemagick", "libvips", "sox", "bs1770gain", "whisper-cpp",
    "whisperkit", "subtitleedit-seconv", "aeneas", "ffmpeg-libvmaf",
}


class CatalogShape(unittest.TestCase):
    def test_header(self):
        self.assertEqual(CATALOG["schema_version"], 1)
        self.assertEqual(CATALOG["accessed"], "2026-12-09")
        self.assertEqual(set(CATALOG), {"schema_version", "accessed", "tools"})

    def test_entries_have_exact_fields(self):
        for tool in TOOLS:
            with self.subTest(tool=tool.get("id")):
                self.assertLessEqual(REQUIRED, set(tool))
                self.assertLessEqual(set(tool), ALLOWED)
                self.assertIsInstance(tool["cli"], bool)
                self.assertIn(tool["verdict"], VERDICTS)
                self.assertTrue(tool["source_url"].startswith("https://"))
                self.assertTrue(tool["docs_url"].startswith("https://"))
                self.assertTrue(tool["niche"].strip())

    def test_ids_unique_and_lanes_covered(self):
        ids = [tool["id"] for tool in TOOLS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(RESEARCH_LANES), 32)
        self.assertLessEqual(RESEARCH_LANES, set(ids))
        for extra in ("moneyprinterturbo", "ges", "ab-av1"):
            self.assertIn(extra, ids)

    def test_docs_urls_unique(self):
        urls = [tool["docs_url"] for tool in TOOLS]
        self.assertEqual(len(urls), len(set(urls)))

    def test_evidence_labels(self):
        for tool in TOOLS:
            with self.subTest(tool=tool["id"]):
                self.assertTrue(tool["evidence"])
                for item in tool["evidence"]:
                    self.assertLessEqual(set(item), {"tier", "detail", "command", "result"})
                    self.assertIn(item["tier"], TIERS)
                    self.assertTrue(item["detail"].strip())
                    if item["tier"] == "empirically_tested":
                        self.assertTrue(item.get("command"), "tested claims need the command")
                        self.assertTrue(item.get("result"), "tested claims need the observed result")
                    if item["tier"] == "environment_observed":
                        self.assertTrue(item.get("command"), "observations need the command")

    def test_no_host_paths_in_evidence(self):
        text = json.dumps(CATALOG)
        for marker in ("/home/", "/fast/scratch", "/tmp/"):
            self.assertNotIn(marker, text)


class Verdicts(unittest.TestCase):
    def test_adopt_and_optional_rest_on_positive_evidence(self):
        for tool in TOOLS:
            if tool["verdict"] not in {"adopt", "optional"}:
                continue
            with self.subTest(tool=tool["id"]):
                tiers = {item["tier"] for item in tool["evidence"]}
                self.assertTrue(tiers & {"documented", "environment_observed", "empirically_tested"})

    def test_adopt_requires_local_execution(self):
        for tool in TOOLS:
            if tool["verdict"] == "adopt":
                with self.subTest(tool=tool["id"]):
                    self.assertIn("empirically_tested", {item["tier"] for item in tool["evidence"]})

    def test_uninstalled_tools_are_not_adopted(self):
        for tool in TOOLS:
            if "not installed" in tool["version"]:
                with self.subTest(tool=tool["id"]):
                    self.assertNotEqual(tool["verdict"], "adopt")

    def test_ffmpeg_is_the_adopted_baseline(self):
        self.assertEqual(BY_ID["ffmpeg"]["verdict"], "adopt")

    def test_documented_native_differentiators(self):
        # Each pairs an adopt/optional verdict with the concrete capability FFmpeg lacks here.
        cases = {
            "mlt-melt": "MLT XML",
            "opentimelineio": "interchange",
            "shaka-packager": "DRM",
            "mkvtoolnix": "in place",
            "exiftool": "XMP",
            "whisper-cpp": "SRT",
            "rav1e": "--film-grain-table",
            "libvips": "dzsave",
        }
        for tool_id, phrase in cases.items():
            with self.subTest(tool=tool_id):
                self.assertIn(BY_ID[tool_id]["verdict"], {"adopt", "optional"})
                self.assertIn(phrase, BY_ID[tool_id]["niche"])

    def test_whisper_model_gap_is_unavailable_not_tested(self):
        tiers = {item["tier"] for item in BY_ID["whisper-cpp"]["evidence"]}
        self.assertIn("unavailable", tiers)
        self.assertNotIn("empirically_tested", tiers)

    def test_ges_deferred_because_not_installed(self):
        ges = BY_ID["ges"]
        self.assertEqual(ges["verdict"], "defer")
        self.assertIn("unavailable", {item["tier"] for item in ges["evidence"]})

    def test_vmaf_is_a_measurement_not_a_badge(self):
        self.assertIn("not a quality badge", BY_ID["ffmpeg-libvmaf"]["niche"])

    def test_moneyprinterturbo_runtime_rejected_with_primary_citations(self):
        mpt = BY_ID["moneyprinterturbo"]
        self.assertEqual(mpt["verdict"], "reject")
        details = " ".join(item["detail"] for item in mpt["evidence"])
        self.assertIn("upload-post", details)
        self.assertIn("immutable revisions", details)

    def test_rejections_state_a_reason(self):
        for tool in TOOLS:
            if tool["verdict"] in {"reject", "defer"}:
                with self.subTest(tool=tool["id"]):
                    self.assertGreater(len(tool["niche"]), 40)


if __name__ == "__main__":
    unittest.main()
