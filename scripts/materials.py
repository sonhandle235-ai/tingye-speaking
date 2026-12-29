"""Select a short practice passage from a learner's local materials (Python 3.9+)."""
import argparse
import csv
import io
import json
import math
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

AUDIO = {"mp3", "m4a", "wav", "ogg", "oga", "aac", "flac", "opus", "webm", "mp4"}
TEXT = {".txt", ".md", ".srt", ".vtt", ".lrc", ".tsv", ".csv"}
TIME = r"(?:\d+:)?\d+:\d\d(?:[.,]\d+)?"
NUMBER = re.compile(r"(?:第\s*|\b(?:lesson|unit)\s*)(\d+)(?:\s*[-–—~至]\s*(\d+))?\s*(?:课|单元)?", re.I)
RANGE = re.compile(r"(?:" + TIME + r")\s*(?:-->|[–—-])\s*(?:" + TIME + r")")
PART = re.compile(r"^#{1,4}\s+((?:第\s*\d+|Lesson\s*\d+|Unit\s*\d+).*)$", re.I | re.M)
MAX_DOC = 20_000_000


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def clock(text):
    units = text.strip().replace(",", ".").split(":")
    ensure(1 <= len(units) <= 3, "时间应为秒数、分:秒或时:分:秒")
    value = 0
    for i, unit in enumerate(units):
        ensure(re.fullmatch(r"\d+(?:\.\d+)?", unit) and
               (i == len(units)-1 or "." not in unit), "时间格式有误")
        amount = float(unit)
        ensure(not i or amount < 60, "秒或分钟超出范围")
        value = 60 * value + amount
    ensure(math.isfinite(value), "无效时间")
    return value


def norm(text):
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def row(en, zh="", start=None, end=None):
    ensure(isinstance(en, str) and isinstance(zh, str), "每行需要英文和可选的中文文本")
    item = {"en": en.strip(), "zh": zh.strip()}
    for field, value in (("start", start), ("end", end)):
        if value is not None:
            ensure(type(value) in (int, float) and math.isfinite(value) and value >= 0, "时间码无效")
            item[field] = value
    ensure(end is None or (start is not None and end > start), "结束时间应晚于开始时间")
    return item


def lesson(title, rows, track="", audio=""):
    ensure(isinstance(title, str) and title.strip(), "缺少课名")
    meta = {"title": title.strip(), "count": len(rows)}
    m = NUMBER.search(title)
    if m:
        lo = int(m[1])
        hi = int(m[2] or m[1])
        ensure(lo <= hi, "课号范围顺序错误")
        meta["lessons"] = [lo, hi]
    if track:
        meta["track"] = track
    if audio:
        meta["audio"] = audio
    return {"meta": meta, "rows": rows}


def entry(archive, name, limit):
    matches = [z for z in archive.infolist() if z.filename == name]
    ensure(len(matches) == 1, "备份缺少所需文件或同名条目重复")
    ensure(matches[0].file_size <= limit, "备份内容过大，请按课导出")
    with archive.open(matches[0]) as stream:
        data = stream.read(limit+1)
    ensure(len(data) <= limit, "备份内容超过上限")
    return data


def backup(path):
    ensure(path.stat().st_size <= 250 * 1024**2, "听页备份须小于等于 250 MB")
    with zipfile.ZipFile(path) as archive:
        doc = json.loads(entry(archive, "manifest.json", MAX_DOC).decode("utf-8-sig"))
        ensure(isinstance(doc, dict) and doc.get("format") == "tingye-local"
               and doc.get("version") == 1 and isinstance(doc.get("lessons"), list),
               "需要听页导出的 v1 资料备份")
        result = []
        for i, data in enumerate(doc["lessons"]):
            ensure(isinstance(data, dict) and isinstance(data.get("lines"), list), "课文结构不完整")
            lines = data["lines"]
            ensure(len(lines) <= 2500 and all(isinstance(x, dict) for x in lines), "请检查备份中的句子")
            rows = [row(x.get("en"), x.get("zh", ""), x.get("start"), x.get("end")) for x in lines]
            audio = ""
            if data.get("audioName"):
                ensure(isinstance(data["audioName"], str), "音频名称格式不正确")
                ext = Path(data["audioName"]).suffix[1:].lower()
                ensure(ext in AUDIO, "不支持的录音类型")
                audio = f"audio/{i}.{ext}"
                ensure(audio in archive.namelist(), "备份中缺少对应的录音")
            result.append(lesson(data.get("title"), rows, audio=audio))
    return result


def pair(text):
    parts = re.split(r"\s*[|\t　]\s*|\s+(?=[\u3400-\u9fff])", text.strip(), maxsplit=1)
    return parts[0], parts[1] if len(parts) == 2 else ""


def subtitles(text):
    rows = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        for i, line in enumerate(lines):
            if "-->" not in line:
                continue
            match = RANGE.search(line)
            ensure(match, "无法解析字幕时间")
            start, end = map(clock, re.findall(TIME, match[0]))
            content = re.sub(r"<[^>]*>", "", " ".join(lines[i+1:])).strip()
            if content:
                rows.append(row(*pair(content), start, end))
            break
    return rows


def lyrics(text):
    rows = []
    for line in text.splitlines():
        times = re.findall(r"\[(" + TIME + r")\]", line)
        content = line.rsplit("]", 1)[-1].strip()
        if times and content:
            rows.extend(row(*pair(content), clock(t)) for t in times)
    rows.sort(key=lambda r: r["start"])
    for a, b in zip(rows, rows[1:]):
        if a["start"] < b["start"]:
            a["end"] = b["start"]
    return rows


def prose(title, body):
    rows, audio, track = [], "", ""
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "<!--", "~~~", "---")):
            continue
        ident = re.match(r"^(?:原音编号|录音编号|track)\s*[：:#]?\s*(\d+)", line, re.I)
        link = re.search(r"\[[^]]*\]\(([^)]+)\)", line)
        if ident:
            track = ident[1]
        if link:
            # Keep only a label. Never follow a path or URL from the material.
            label = Path(link[1].replace("\\", "/")).name
            if Path(label).suffix[1:].lower() in AUDIO:
                audio = label
                continue
        if ident or line.startswith(("|", "http://", "https://")):
            continue
        line = re.sub(r"^\d+[.)、]\s*", "", line)
        match = RANGE.match(line)
        if match:
            times = [clock(t) for t in re.findall(TIME, match[0])]
            en, zh = pair(line[match.end():])
            ensure(en, "时间码后缺少原句")
            rows.append(row(en, zh, *times))
        elif not re.search("[a-z]", line, re.I) and re.search(r"[\u3400-\u9fff]", line):
            if rows and not rows[-1]["zh"]:
                rows[-1]["zh"] = line
        elif re.search("[a-z]", line, re.I):
            rows.append(row(*pair(line)))
    return lesson(title, rows, track, audio)


def parse(path):
    ext = path.suffix.lower()
    if ext == ".zip":
        return backup(path)
    ensure(ext in TEXT, "请使用听页 ZIP、双语文本、字幕或词表")
    ensure(path.stat().st_size <= MAX_DOC, "文本过大，请按课拆开")
    text = path.read_text(encoding="utf-8-sig")
    title = path.stem
    if ext in {".srt", ".vtt"}:
        rows = subtitles(text)
    elif ext == ".lrc":
        rows = lyrics(text)
    elif ext in {".csv", ".tsv"}:
        rows = []
        for cells in csv.reader(io.StringIO(text), delimiter="," if ext == ".csv" else "\t"):
            if not cells or not cells[0].strip():
                continue
            if not rows and cells[0].strip().casefold() in {"en", "english", "英文", "单词"}:
                continue
            rows.append(row(cells[0], cells[1] if len(cells) > 1 else ""))
    else:
        sections = PART.split(text)
        if len(sections) > 1:
            return [prose(t, b) for t, b in zip(sections[1::2], sections[2::2])]
        return [prose(title, text)]
    return [lesson(title, rows)]


def load(source):
    if source.is_dir():
        # An explicit course folder may contain a timetable as well as lesson files.
        paths = sorted((p for p in source.iterdir() if p.is_file() and not p.is_symlink()
                        and p.suffix.lower() in TEXT and not p.name.startswith(".")
                        and p.stem.lower() not in {"index", "readme", "skill", "record-schema"}
                        and not p.stem.lower().endswith("-index")), key=lambda p: [
                            (0, int(s)) if s.isdigit() else (1, s.lower())
                            for s in re.split(r"(\d+)", p.name)])
        ensure(sum(p.stat().st_size for p in paths) <= 50_000_000, "请改为指定单份课文")
        courses = [c for path in paths for c in parse(path) if c["rows"]]
    else:
        courses = parse(source)
    ensure(courses and all(c["rows"] or c["meta"].get("audio") for c in courses),
           "没有找到可练习的句子或录音")
    for i, course in enumerate(courses, 1):
        course["meta"]["item"] = i
    return courses


def select(courses, args):
    if args.item is not None:
        return [c for c in courses if c["meta"]["item"] == args.item]
    if args.lesson is not None:
        return [c for c in courses if "lessons" in c["meta"] and
                c["meta"]["lessons"][0] <= args.lesson <= c["meta"]["lessons"][1]]
    if args.title is not None:
        key = norm(args.title)
        exact = [c for c in courses if norm(c["meta"]["title"]) == key]
        return exact or [c for c in courses if key and key in norm(c["meta"]["title"])]
    if args.track is not None:
        return [c for c in courses if args.track and args.track == c["meta"].get("track")]
    return courses


def segment(rows, args):
    start = 0
    if args.line is not None:
        ensure(1 <= args.line <= len(rows), "句号超出范围")
        start = args.line-1
    if args.at is not None:
        point = clock(args.at)
        hits = [i for i, r in enumerate(rows) if "start" in r and r["start"] <= point and
                (point < r["end"] if "end" in r else
                 (point < rows[i+1]["start"] if i+1 < len(rows) and "start" in rows[i+1]
                  else point == r["start"]))]
        ensure(len(hits) == 1, "该时间没有唯一的句子，请查看字幕时间或按句号查找")
        start = hits[0]
    if args.find is not None:
        key = norm(args.find)
        hits = [i for i, r in enumerate(rows) if key and any(key in norm(r[k]) for k in ("en", "zh"))]
        ensure(hits, "本课没有匹配的句子")
        ensure(len(hits) == 1, f"有多处匹配，请用 --line 指定句号 {[i+1 for i in hits[:20]]}")
        start = hits[0]
    return [dict(line=i+1, **rows[i]) for i in range(start, min(start+args.take, len(rows)))]


def extract(source, audio, dest):
    ensure(source.is_file() and source.suffix.lower() == ".zip" and audio,
           "只支持从听页备份导出所选课的录音")
    ensure(dest.suffix.lower() == Path(audio).suffix, "输出文件的扩展名应与录音一致")
    ensure(Path(__file__).resolve().parents[1] not in dest.resolve().parents,
           "请把个人录音保存在 Skill 目录之外")
    ensure(not dest.exists(), "输出文件已存在，请换个名字")
    with zipfile.ZipFile(source) as archive:
        data = entry(archive, audio, 150 * 1024**2)
    with dest.open("xb") as stream:
        stream.write(data)


def run(argv=None):
    p = argparse.ArgumentParser(description="在用户选定的本机课文中定位句子")
    p.add_argument("source", type=Path)
    p.add_argument("--list", action="store_true", help="只列课名、编号与句数")
    pick = p.add_mutually_exclusive_group()
    pick.add_argument("--item", type=int, help="列表中的序号，从 1 开始")
    pick.add_argument("--lesson", type=int, help="标题中的课号，兼容两课一组")
    pick.add_argument("--title")
    pick.add_argument("--track")
    locate = p.add_mutually_exclusive_group()
    locate.add_argument("--line", type=int)
    locate.add_argument("--find")
    locate.add_argument("--at", help="秒数或分:秒")
    p.add_argument("--take", type=int, default=1, help="连续读取的句数")
    p.add_argument("--grammar-units", type=int, help="按资料组数均分的语法单元总数")
    p.add_argument("--audio-out", type=Path, help="从 ZIP 另存本课原录音")
    args = p.parse_args(argv)
    ensure(1 <= args.take <= 2500, "读取句数应在 1 到 2500 之间")
    courses = load(args.source)
    chosen = select(courses, args)
    ensure(chosen, "没有该课，请先用 --list 查看课号和序号")
    if args.grammar_units is not None:
        total, groups = args.grammar_units, len(courses)
        ensure(total >= groups, "语法单元数应不少于资料组数")
        for course in chosen:
            meta = course["meta"]
            i = meta["item"]
            meta["grammar"] = [(i-1)*total//groups+1, i*total//groups]
    if args.list:
        ensure(args.audio_out is None, "列目录时不能另存录音")
        return [c["meta"] for c in chosen]
    ensure(len(chosen) == 1, "有多个候选，请先用 --list 查看，再用 --item 指定")
    course = chosen[0]
    result = dict(course["meta"], lines=segment(course["rows"], args))
    if args.audio_out:
        extract(args.source, result.get("audio"), args.audio_out)
        result["saved"] = str(args.audio_out)
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, UnicodeError, RuntimeError, zipfile.BadZipFile,
            csv.Error, RecursionError, OverflowError) as error:
        sys.exit(f"未能读取资料。{error}")
