import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import notebook as n

SAMPLE = {
    "date": "2027-01-02",
    "topic": "取快递",
    "source": "自编练习",
    "summary": "核对取件码。",
    "next": "从包裹的颜色继续",
    "words": [["pick up", "短语", "领取", "Can I pick up my parcel?"]],
    "tasks": ["核对颜色怎么说"],
    "corrections": [["a orange bag", "an orange bag", "注意元音。", "#口语改进/冠词"]],
    "wins": [["Is it mine?", "能自然确认。", "问尺寸。"]],
    "mood": "很放松",
    "transcript": "Me: a orange bag\r\nCoach: Try again.\r\n~~front~~\n~~~\n![](example.png)"
}


class RecordTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.vault = self.base / "我的笔记"
        self.vault.mkdir()
        self.root = self.vault / n.FOLDER

    def save(self, **kwargs):
        notes = n.Notes(self.vault)
        n.save(notes, dict(SAMPLE, **kwargs))
        return notes.commit()

    def test_new_folder_and_no_writes_on_lookup(self):
        self.assertIsNone(n.run(["recent", str(self.vault)])["next"])
        self.assertFalse(self.root.exists())
        self.assertEqual(len(n.run(["init", str(self.vault)])["updated"]), 4)
        self.assertEqual(n.run(["init", str(self.vault)])["updated"], [])

    def test_initial_roundtrip_and_raw(self):
        self.save()
        listing = list(self.root.rglob("*.md"))
        self.assertTrue(any(f.name == "对话摘录.md" for f in listing))
        self.assertFalse(any(f.name == "完整逐字稿.md" for f in listing))
        raw = next(self.root.rglob("对话摘录.md")).read_bytes().decode()
        self.assertIn("~~~~\n"+SAMPLE["transcript"]+"\n~~~~", raw)
        self.assertEqual(n.Notes(self.vault).recent(), {"date": SAMPLE["date"], "next": SAMPLE["next"]})
        for page in listing:
            text = page.read_text(encoding="utf-8")
            for link in re.findall(r"\[\[([^|\]]+)\|", text):
                self.assertTrue((self.vault/(link+".md")).is_file(), link)

    def test_complete_mode(self):
        self.save(complete=True)
        self.assertEqual(len(list(self.root.rglob("完整逐字稿.md"))), 1)
        with self.assertRaises(ValueError):
            n.validate({"topic": "a", "next": "b", "complete": True})

    def test_user_notes_are_never_replaced(self):
        self.root.mkdir()
        todo = self.root/"待办清单.md"
        starter = b"# To-do\r\n\r\n- [x] previous task\r\n"
        todo.write_bytes(starter)
        self.save()
        self.assertTrue(todo.read_bytes().startswith(starter))
        todo.write_bytes(todo.read_bytes().replace(b"- [ ]", b"- [x]"))
        self.assertEqual(self.save(), [])
        self.save(topic="再次取件", next="询问营业时间")
        self.assertEqual(todo.read_text(encoding="utf-8").count("- [x]"), 2)
        self.assertNotIn("- [ ]", todo.read_text(encoding="utf-8"))
        self.assertEqual(n.Notes(self.vault).recent()["next"], "询问营业时间")
        self.assertEqual((self.root/"单词本/2027-01-02.md").read_text(encoding="utf-8").count("## pick up"), 1)

    def test_vocabulary_index_descending_and_one_entry_per_day(self):
        for dt in ("2026-12-31", "2027-01-02", "2026-12-30", "2027-01-01", "2027-01-02"):
            self.save(date=dt)
        index = (self.root/"单词本/INDEX.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"\|([0-9-]+)\]\]", index),
                         ["2027-01-02", "2027-01-01", "2026-12-31", "2026-12-30"])
        self.assertEqual(n.Notes(self.vault).recent()["date"], "2027-01-02")
        week = (self.root/"周复盘/2026-W53.md").read_text(encoding="utf-8")
        self.assertEqual(week.count("[!answer]-"), 1)
        self.assertNotIn("独立答对", week)

    def test_two_sessions_and_review(self):
        self.save(id="morning")
        self.save(id="evening", topic="柜台", next="继续第二句")
        self.assertEqual(self.save(id="evening", topic="柜台", next="继续第二句"), [])
        week = {"date": "2027-01-03", "answers": [["领取", "pick up", "独立答出"]],
                "summary": "本周练习过一次取件对话", "focus": ["练颜色", "练时间"]}
        for count in (1, 0):
            notes = n.Notes(self.vault)
            n.review(notes, week)
            self.assertEqual(len(notes.commit()), count)
        text = (self.root/"周复盘/2026-W53.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("独立答出"), 1)
        self.assertEqual(text.count("练颜色"), 1)
        self.assertEqual(n.Notes(self.vault).recent()["next"], "继续第二句")

    def test_export_isolated_from_existing_vault_and_safe_retry(self):
        self.save(topic="unrelated personal content")
        dest = self.base / "only-this-session.zip"
        n.export(SAMPLE, dest)
        with zipfile.ZipFile(dest) as archive:
            self.assertIsNone(archive.testzip())
            self.assertTrue(all(name.startswith(n.FOLDER+"/") and name.endswith(".md") for name in archive.namelist()))
            self.assertTrue(all("unrelated" not in archive.read(name).decode() for name in archive.namelist()))
        original = dest.read_bytes()
        with self.assertRaises(FileExistsError):
            n.export(SAMPLE, dest)
        self.assertEqual(dest.read_bytes(), original)

    def test_invalid_record_does_not_write(self):
        for invalid in [dict(topic=None), dict(date="2024-13-02"), dict(unknown=1),
                        dict(words=["abc"]), dict(corrections=[["a","b"]]), dict(complete="yes")]:
            with self.assertRaises(ValueError):
                self.save(**invalid)
        self.assertFalse(self.root.exists())

    def test_custom_folder_and_embedded_markup(self):
        data = dict(SAMPLE, topic="A | B", summary="![](https://example.invalid/q) <script>", next="背表达")
        path = self.base/"input.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        n.run(["save", str(self.vault), "--folder", "外语/晨练", "--input", str(path)])
        self.assertFalse(self.root.exists())
        text = next((self.vault/"外语/晨练").rglob("对话记录.md")).read_text(encoding="utf-8")
        self.assertNotIn("<script>", text)
        self.assertNotIn("![](", text)
        self.assertIn("外语/晨练/单词本", text)

    def test_refuse_paths_outside_the_vault(self):
        for name in ("../target", "/tmp", "notes/../other", ".obsidian", "notes\\other", ""):
            with self.assertRaises(ValueError):
                n.Notes(self.vault, name)
        with self.assertRaises(ValueError):
            n.Notes(ROOT)
        self.root.mkdir()
        try:
            (self.root/"周复盘").symlink_to(self.base, target_is_directory=True)
        except OSError:
            self.skipTest("This platform needs permission to create symlinks")
        with self.assertRaises(ValueError):
            self.save()
        self.assertFalse((self.base/"INDEX.md").exists())

    def test_same_id_cannot_silently_discard_an_update(self):
        self.save(id="round-1", next="unit_2 [A] <tag> & B")
        self.assertEqual(n.Notes(self.vault).recent()["next"], "unit_2 [A] <tag> & B")
        with self.assertRaisesRegex(ValueError, "id"):
            self.save(id="round-1", next="different", words=[["hello", "感叹词", "问好", "Hello."]])
        self.assertNotIn("hello", (self.root/"单词本/2027-01-02.md").read_text(encoding="utf-8"))

    def test_manual_edits_during_write_are_preserved(self):
        self.save()
        notes = n.Notes(self.vault)
        notes.page("待办清单", "tasks")
        notes.add("待办清单", "new entry", "add a word")
        file = self.root/"待办清单.md"
        file.write_text("updated\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            notes.commit()
        self.assertEqual(file.read_bytes(), b"updated\n")

    def test_examples_can_be_saved(self):
        source = (ROOT/"references/notes.md").read_text(encoding="utf-8")
        examples = re.findall(r"\x60{3}json\n(.*?)\n\x60{3}", source, re.S)
        self.assertEqual(len(examples), 2)
        for item, fn in zip(examples, [n.save, n.review]):
            notes = n.Notes(self.vault)
            fn(notes, json.loads(item))
            self.assertTrue(notes.commit())


if __name__ == "__main__":
    unittest.main()
