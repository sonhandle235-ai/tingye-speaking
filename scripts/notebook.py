"""Append English practice notes to a chosen vault, or export a single practice ZIP."""
import argparse
import datetime as dt
import hashlib
import html
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import zipfile

FOLDER = "英语口语练习"
SKILL = Path(__file__).resolve().parents[1]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:24]


def require_text(value, name):
    check(isinstance(value, str) and value.strip(), f"{name} 需要非空文本")


def clean(value):
    # Keep user-provided links and Markdown constructs inert inside tables and callouts.
    return re.sub(r"([\\\[\]|*\x60_~])", r"\\\1", html.escape(" ".join(value.split()), quote=False))


def date_of(text):
    if not text:
        return dt.date.today()
    require_text(text, "date")
    check(re.fullmatch(r"\d{4}-\d{2}-\d{2}", text), "日期格式为 YYYY-MM-DD")
    return dt.date.fromisoformat(text)


def week_of(day):
    monday = day - dt.timedelta(days=day.weekday())
    year, number, _ = day.isocalendar()
    return f"{year}-W{number:02d}", f"{monday} 至 {monday+dt.timedelta(days=6)}"


def paths_available():
    """Discover vault names only when asked. Never choose one implicitly."""
    home = Path.home()
    if sys.platform == "darwin":
        base = home / "Library" / "Application Support"
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", home / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
    registry = base / "obsidian" / "obsidian.json"
    if not registry.is_file():
        return []
    settings = json.loads(registry.read_text(encoding="utf-8-sig"))
    entries = settings.get("vaults", {}) if isinstance(settings, dict) else {}
    check(isinstance(entries, dict), "未识别的笔记库配置")
    return sorted({e["path"] for e in entries.values()
                   if isinstance(e, dict) and isinstance(e.get("path"), str)
                   and e["path"] and Path(e["path"]).is_dir()})


class Notes:
    """Stage edits in memory. Preserve older notes and append once per logical entry."""

    def __init__(self, vault, folder=FOLDER):
        self.vault = Path(vault).expanduser().resolve(strict=True)
        check(self.vault.is_dir(), "请选择已有的笔记库")
        check(folder and all(p.strip() and p not in (".", "..") and not p.startswith(".")
                             for p in folder.split("/"))
              and not re.search(r'[\\:\x00-\x1f*?"<>|#^%\[\]]', folder),
              "练习目录应是库内的相对目录，如 学习/口语")
        self.root = self.vault / folder
        check(self.root != SKILL and SKILL not in self.root.parents, "请在 Skill 目录之外保存笔记")
        self.folder = folder
        self.text = {}
        self.original = {}
        self.safe(self.root)

    def safe(self, path):
        here = self.vault
        for part in path.relative_to(self.vault).parts:
            check(part not in ("..", "."), "目录位置无效")
            here = here / part
            check(not here.is_symlink(), "笔记路径包含符号链接，请使用实际目录")
        check(self.vault in path.resolve().parents, "目标超出当前笔记库")
        return path

    def link(self, rel, label):
        return f"[[{self.folder}/{rel}|{label}]]"

    def page(self, rel, title):
        if rel not in self.text:
            file = self.safe(self.root / (rel + ".md"))
            before = file.read_bytes() if file.exists() else None
            self.original[rel] = before
            self.text[rel] = before.decode("utf-8") if before is not None else f"# {title}\n"
        return self.text[rel]

    def add(self, rel, key, body, slot="", heading="", sort=""):
        """Add a bounded block. Handwritten text outside the block stays intact."""
        marker = f"<!-- ty:{digest(key)} -->"
        current = self.text[rel]
        if marker in current:
            return
        content = marker + "\n" + body + "\n"
        if slot:
            anchor = f"<!-- tingye-{slot} -->"
            if anchor not in current:
                current += "\n" + (f"## {heading}\n\n" if heading else "") + anchor + "\n"
            offset = current.index(anchor) + len(anchor)
            if sort:
                for match in re.finditer(r"<!-- ty-date:(\d{4}-\d{2}-\d{2}) -->", current[offset:]):
                    if match[1] > sort:
                        continue
                    offset += match.start()
                    break
                else:
                    offset = len(current)
                content = f"<!-- ty-date:{sort} -->\n" + content
            self.text[rel] = current[:offset] + "\n" + content + current[offset:]
        else:
            self.text[rel] = current + "\n" + content

    def commit(self):
        prepared = []
        try:
            for rel, text in self.text.items():
                data = text.encode("utf-8")
                old = self.original[rel]
                if data == old:
                    continue
                path = self.safe(self.root / (rel + ".md"))
                path.parent.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                    temp = Path(stream.name)
                    prepared.append((path, old, temp))
                    stream.write(data)
                if old is not None:
                    temp.chmod(stat.S_IMODE(path.stat().st_mode))
            for path, old, temp in prepared:
                self.safe(path)
                same = path.read_bytes() == old if path.exists() else old is None
                check(same, "笔记刚被其他窗口修改，请重新读取再保存")
                os.replace(temp, path)
            return [str(path.relative_to(self.vault)) for path, _, _ in prepared]
        finally:
            for _, _, temp in prepared:
                temp.unlink(missing_ok=True)

    def check_record(self, rel, stamp, data):
        """An exact retry is safe. A different payload must use a fresh id."""
        if "id" not in data:
            return
        tag = digest(["payload", stamp])
        signature = digest(data)
        marker = f"<!-- ty-record:{tag}:"
        current = self.text[rel]
        if marker in current:
            check(marker+signature+" -->" in current,
                  "这个日期和 id 已保存过不同的内容。补充或新一轮练习请用新 id")
        else:
            self.text[rel] += "\n" + marker + signature + " -->\n"

    def init(self):
        self.page("INDEX", "我的口语练习")
        for rel, label in (("单词本/INDEX", "单词本"), ("周复盘/INDEX", "周复盘"), ("待办清单", "待办清单")):
            self.page(rel, label)
            if self.folder + "/" + rel not in self.text["INDEX"]:
                self.add("INDEX", rel, "- " + self.link(rel, label))

    def start_week(self, day):
        key, span = week_of(day)
        rel = f"周复盘/{key}"
        self.page(rel, f"{key} · {span}")
        self.add("周复盘/INDEX", key, "- " + self.link(rel, span), "weeks")
        for slot, title in [("mood", "一周的状态"), ("test", "换个场景考自己"),
                            ("work", "表达和改进"), ("todo", "跟进事项"),
                            ("summary", "回看这一周"), ("focus", "下周练什么")]:
            anchor = f"<!-- tingye-{slot} -->"
            if anchor not in self.text[rel]:
                self.text[rel] += f"\n## {title}\n\n{anchor}\n"
        return rel

    def recent(self):
        base = self.safe(self.root / "对话记录")
        if base.is_dir():
            for path in sorted(base.glob("????-??-??/对话记录.md"), reverse=True):
                text = self.safe(path).read_text(encoding="utf-8")
                nexts = re.findall(r"^下次从这里继续　(.+)$", text, re.M)
                if nexts:
                    value = re.sub(r"\\([\\\[\]|*\x60_~])", r"\1", nexts[-1])
                    return {"date": path.parent.name, "next": html.unescape(value)}
        return {"next": None}


def table(headers, values):
    lines = [headers, ["---"] * len(headers)] + values
    return "\n".join("| " + " | ".join(cols) + " |" for cols in lines)


def block(text):
    fence = "~" * max(3, max((len(x) for x in re.findall(r"~+", text)), default=0)+1)
    return fence + "\n" + text + ("" if text.endswith("\n") else "\n") + fence


def validate(data, weekly=False):
    check(isinstance(data, dict), "需要一个 JSON 对象")
    fields = {"date", "id", "summary"}
    lists = {}
    if weekly:
        lists.update(answers=3, focus=1)
        require_text(data.get("summary"), "summary")
    else:
        fields.update({"topic", "next", "source", "mood", "transcript", "complete", "stats", "closing"})
        lists.update(words=4, corrections=4, wins=3, tasks=1)
        require_text(data.get("topic"), "topic")
        require_text(data.get("next"), "next")
        check(type(data.get("complete", False)) is bool, "complete 需要布尔值")
        check(not data.get("complete") or data.get("transcript"), "完整记录必须提供实际逐字稿")
    check(not set(data).difference(fields, lists), "存在未识别的字段，请按记录说明核对")
    for field in fields.intersection(data) - {"complete"}:
        require_text(data[field], field)
    for field, width in lists.items():
        items = data.get(field, [])
        check(isinstance(items, list), field+" 应是列表")
        if field == "focus":
            check(len(items) <= 2, "下周最多选两个重点")
        for item in items:
            if width == 1:
                require_text(item, field)
            else:
                check(isinstance(item, list) and len(item) == width, f"{field} 每条应有 {width} 项")
                for cell in item:
                    require_text(cell, field)
    return date_of(data.get("date"))


def save(notes, data):
    day = validate(data)
    date = day.isoformat()
    notes.init()
    week = notes.start_week(day)
    stamp = [date, data.get("id") or digest(data)]
    topic = clean(data["topic"])
    base = f"对话记录/{date}"
    page = base + "/对话记录"
    notes.page(page, f"{date} · 口语记录")
    notes.check_record(page, stamp, data)
    notes.add("INDEX", date, "- " + notes.link(page, date), "days", "练习日历", date)
    notes.add(week, [date, "link"], "- " + notes.link(page, date + " 练习记录"), "work")

    def section(name, content):
        parts.append("### " + name + "\n\n" + content)

    parts = ["## " + topic]
    if "source" in data:
        parts.append("本次材料　" + clean(data["source"]))
    if "summary" in data:
        parts.append(clean(data["summary"]))
    if "transcript" in data:
        name = "完整逐字稿" if data.get("complete") else "对话摘录"
        rel = base + "/" + name
        notes.page(rel, f"{date} · {name}")
        notes.add(rel, ["raw", stamp], "## " + topic + "\n\n" + block(data["transcript"]))
        parts.append(notes.link(rel, name))
    if "stats" in data:
        parts.append("练习量　" + clean(data["stats"]))
    if "mood" in data:
        mood = clean(data["mood"])
        parts.append("当时的感受　" + mood)
        notes.add(week, ["mood", stamp], f"- {date} · {mood}", "mood")
    if data.get("tasks"):
        notes.add(week, [date, "tasks"], "- " + notes.link("待办清单", date + " 的练习安排"), "todo")
        for task in data["tasks"]:
            notes.add("待办清单", [date, task.strip().casefold()],
                      f"- [ ] {clean(task)} · " + notes.link(page, date))
        section("准备去做", "\n".join("- "+clean(t) for t in dict.fromkeys(data["tasks"])))
    if data.get("corrections"):
        lines = [[clean(v) for v in r] for r in data["corrections"]]
        section("值得再说一遍", lines[0][2]+"\n\n"+table(["当时说的", "换个说法", "原因", "练习点"], lines))
    if data.get("wins"):
        lines = [[clean(v) for v in r] for r in data["wins"]]
        section("已经能做到", lines[0][1]+"\n\n"+table(["你的原话", "做得好的地方", "下次试试"], lines))
    if data.get("words"):
        vocab = "单词本/" + date
        notes.page(vocab, date+" · 在对话中遇到的表达")
        notes.add("单词本/INDEX", date, "- " + notes.link(vocab, date), "days", "按日期找", date)
        parts.append(notes.link(vocab, "回到当天的生词和句型"))
        for original in data["words"]:
            term, kind, sense, use = [clean(v) for v in original]
            word_key = [term.casefold(), sense.casefold()]
            notes.add(vocab, word_key, "## " + term + "\n\n" +
                      table(["表达", "类型", "中文意思", "在对话里怎么用"], [[term, kind, sense, use]]))
            card = f"**{date}**　试着用英语表达“{sense}”。\n\n> [!answer]- 说完再看\n> **{term}** · {kind}\n>\n> {use}"
            notes.add(week, ["word", word_key], card, "test")
    if "closing" in data:
        parts.append(clean(data["closing"]))
    parts.append("下次从这里继续　" + clean(data["next"]))
    notes.add(page, ["session", stamp], "\n\n".join(parts))
    return {"note": page+".md", "week": week+".md"}


def review(notes, data):
    day = validate(data, weekly=True)
    notes.init()
    rel = notes.start_week(day)
    key = [day.isoformat(), data.get("id", digest(data))]
    notes.check_record(rel, key, data)
    if data.get("answers"):
        rows = [[clean(v) for v in r] for r in data["answers"]]
        notes.add(rel, ["quiz", key], table(["当时的问题", "实际回答", "核对结果"], rows), "work")
    notes.add(rel, ["review", key], f"**{day}**　" + clean(data["summary"]), "summary")
    if data.get("focus"):
        notes.add(rel, ["focus", key], "\n".join("- [ ] "+clean(v) for v in data["focus"]), "focus")
    return {"week": rel+".md"}


def read_data(path):
    source = sys.stdin if path == "-" else Path(path).open(encoding="utf-8-sig")
    try:
        return json.load(source)
    finally:
        if source is not sys.stdin:
            source.close()


def export(data, dest, weekly=False):
    """Use a fresh directory so unrelated notes in a personal vault cannot enter the ZIP."""
    check(dest.suffix.lower() == ".zip", "需要 .zip 文件名")
    check(SKILL not in dest.resolve().parents, "请把练习 ZIP 保存在 Skill 目录之外")
    with tempfile.TemporaryDirectory() as folder:
        notes = Notes(folder)
        (review if weekly else save)(notes, data)
        paths = notes.commit()
        with zipfile.ZipFile(dest, mode="x", compression=zipfile.ZIP_DEFLATED) as archive:
            for rel in paths:
                archive.write(Path(folder)/rel, Path(rel).as_posix())
    return {"export": str(dest), "files": len(paths)}


def run(argv=None):
    parser = argparse.ArgumentParser(description="保存口语记录。仅修改你指定的本地目录")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("vaults", help="只列出本机 Obsidian 笔记库，不写入")
    pack = commands.add_parser("export", help="单独导出这次记录，无需笔记库")
    pack.add_argument("output", type=Path)
    pack.add_argument("--input", default="-")
    pack.add_argument("--weekly", action="store_true")
    for name in ("init", "save", "recent", "review"):
        cmd = commands.add_parser(name)
        cmd.add_argument("vault", type=Path)
        cmd.add_argument("--folder", default=FOLDER, help="库内口语目录，默认为英语口语练习")
        if name in ("save", "review"):
            cmd.add_argument("--input", default="-", help="本次 JSON 文件，默认从标准输入读取")
    args = parser.parse_args(argv)
    if args.command == "vaults":
        return paths_available()
    if args.command == "export":
        return export(read_data(args.input), args.output, args.weekly)
    notes = Notes(args.vault, args.folder)
    if args.command == "recent":
        return notes.recent()
    if args.command == "init":
        notes.init()
        result = {}
    else:
        fn = save if args.command == "save" else review
        result = fn(notes, read_data(args.input))
    result["updated"] = notes.commit()
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, OverflowError, RecursionError, zipfile.BadZipFile) as exc:
        sys.exit(f"未能处理本次记录。{exc}")
