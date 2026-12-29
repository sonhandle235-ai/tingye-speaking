"""Exercise the public CLI against tiny fictional local inputs."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import materials as m


class LocalLessons(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)

    def text(self, name, content):
        path = self.root / name
        path.write_text(content, encoding="utf-8-sig")
        return str(path)

    def archive(self, lessons, audio=None, version=1):
        path = self.root / "复习.tingye.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            info = {"format": "tingye-local", "version": version, "lessons": lessons}
            z.writestr("manifest.json", json.dumps(info))
            if audio:
                z.writestr("audio/0.wav", audio)
            z.writestr("../unrelated.txt", "unrelated")
        return str(path)

    def test_plain(self):
        filename = self.text("dialogue.txt", "A cup of ice.\n一杯冰。\nLet's go. | 走吧。\nWait for us!")
        rows = m.run([filename, "--take", "10"])["lines"]
        self.assertEqual([s["zh"] for s in rows], ["一杯冰。", "走吧。", ""])
        self.assertEqual(m.run([filename, "--find", "LET’S GO"])["lines"][0]["line"], 2)

    def test_csv_and_tsv(self):
        for name, text in [("v.csv", 'en,zh\n"Yes, please",好的\n'), ("v.tsv", "英文\t中文\nYes, please\t好的\n")]:
            result = m.run([self.text(name, text)])
            self.assertEqual(result["lines"], [{"line": 1, "en": "Yes, please", "zh": "好的"}])

    def test_timing(self):
        for name, content in [
            ("tea.srt", "1\n00:00:01,000 --> 00:00:02,000\nTea?\n喝茶吗？\n\n2\n00:00:02,000 --> 00:00:03,400\nYes, please."),
            ("tea.vtt", "WEBVTT\n\n00:01.000 --> 00:02.000\n<i>Tea?</i> | 喝茶吗？\n\n00:02.000 --> 00:03.400 align:start\nYes, please.")]:
            path = self.text(name, content)
            self.assertEqual(m.run([path, "--at", "00:01.999"])["lines"][0]["zh"], "喝茶吗？")
            self.assertEqual(m.run([path, "--at", "2"])["lines"][0]["en"], "Yes, please.")
            for value in ["0", "3.4", "00:67", "nan", "1:00:60"]:
                with self.assertRaises(ValueError):
                    m.run([path, "--at", value])

    def test_lrc_multiple_cues(self):
        path = self.text("test.lrc", "[ar:Reader]\n[00:01.5][00:04.0]Ready?\n[00:03.0]No.")
        self.assertEqual(m.run([path, "--at", "3.5"])["lines"][0]["en"], "No.")
        with self.assertRaisesRegex(ValueError, "多处"):
            m.run([path, "--find", "ready"])

    def test_course_folder_numbers(self):
        self.text("book-10.md", "## 第 11–12 课 · Moon Garden\nA star!")
        self.text("book-2.md", "## 第 3–4 课 · My Garden\n原音编号 28 · [自备](../sound/003.wav)\n1. 00:01.25–00:02.60　I like this hat.　我喜欢这顶帽子。\n## Lesson 6 · Sweet Peas\nSome seeds.")
        self.text("book-index.md", "# Lesson 100\nUnrelated index")
        self.text("README.md", "Not a lesson")
        d = str(self.root)
        results = m.run([d, "--list", "--grammar-units", "7"])
        self.assertEqual([r["grammar"] for r in results], [[1, 2], [3, 4], [5, 7]])
        self.assertEqual([r["lessons"] for r in results], [[3, 4], [6, 6], [11, 12]])
        self.assertEqual(m.run([d, "--lesson", "4"])["audio"], "003.wav")
        self.assertEqual(m.run([d, "--track", "28", "--at", "1.4"])["lines"][0]["en"], "I like this hat.")
        self.assertEqual(m.run([d, "--title", "peas"])["item"], 2)
        with self.assertRaisesRegex(ValueError, "多个候选"):
            m.run([d, "--title", "garden"])
        with self.assertRaisesRegex(ValueError, "没有该课"):
            m.run([d, "--lesson", "7"])

    def test_zip_selection(self):
        rows = [{"en": "Look left.", "zh": "向左看。", "start": 0, "end": 1},
                {"en": "Look right.", "zh": "向右看。", "start": 1, "end": 2}]
        path = self.archive([{"title": "Lesson 17", "audioName": "../../chosen.wav",
                              "lines": rows, "progress": {"guess": "skip this"}},
                             {"title": "Lesson 22", "lines": rows}], b"sound data")
        self.assertEqual(len(m.run([path, "--list"])), 2)
        item = m.run([path, "--item", "1", "--line", "2"])
        self.assertNotIn("progress", item)
        self.assertEqual(item["audio"], "audio/0.wav")
        self.assertEqual(item["lines"][0]["line"], 2)
        self.assertEqual(len(list(self.root.iterdir())), 1)
        dest = self.root / "selected.wav"
        m.run([path, "--lesson", "17", "--audio-out", str(dest)])
        self.assertEqual(dest.read_bytes(), b"sound data")
        self.assertEqual(len(list(self.root.iterdir())), 2)
        with self.assertRaises(ValueError):
            m.run([path, "--lesson", "17", "--audio-out", str(dest)])
        with self.assertRaises(ValueError):
            m.run([path, "--item", "1", "--audio-out", str(self.root / "new.mp3")])

    def test_zip_audio_only(self):
        path = self.archive([{"title": "My recording", "audioName": "voice.wav", "lines": []}], b"sound")
        self.assertEqual(m.run([path])["lines"], [])
        with self.assertRaisesRegex(ValueError, "句号"):
            m.run([path, "--line", "1"])

    def test_reject_invalid_sources(self):
        for lessons in [
            [{"title": "", "lines": []}],
            [{"title": "a", "lines": [{"en": 1}]}],
            [{"title": "b", "lines": [{"en": "test", "start": 9, "end": 5}]}],
            [{"title": "c", "lines": [], "audioName": "fake.wav"}],
            [{"title": "d", "lines": [{"en": "test", "start": float("inf")}]}],
        ]:
            with self.assertRaises(ValueError):
                m.run([self.archive(lessons)])
        with self.assertRaises(ValueError):
            m.run([self.archive([], version=4)])
        path = self.text("unlabelled.txt", "Just one line.")
        for selector in [("--line", "0"), ("--item", "2"), ("--lesson", "1"), ("--find", "missing"), ("--take", "-2")]:
            with self.assertRaises(ValueError):
                m.run([path, *selector])


if __name__ == "__main__":
    unittest.main()
