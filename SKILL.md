---
name: speaking-obsidian
description: 英语口语场景陪练、按课文或语法练习开展对话、纠错与生词收集、Obsidian 每日记录和每周复盘。用户说开始口语练习、按这道题练口语、整理今天的对话或复习生词时使用。
---

# 听页 · 英语口语与 Obsidian

## 开始对话

可以独立使用。按用户的水平和话题，用一句中文介绍场景和双方角色，随后用自然英语一次问一个简短问题，等待回答。根据回应继续追问，卡住时再给提示。未指定话题时从朋友聚会自我介绍开始，用到 she’s、they’re、it isn’t、that’s、I’m not、you aren’t。不要替用户回答。

## 按课陪练

按用户提供的课文、录音或已有资料查课。只有课号而没有对应资料时，请用户提供该课内容。

按用户指定的句号、时间点或原句定位，句号含标题与听前问题，时间点取相应起止区间。默认提取正文中的人物、场景和目标句型，跳过标题及听前指令。先简短标明课号和角色，再用一个英文问题开场，等待用户作答。优先按原情景轮流对话，熟练后替换人物或物品迁移练习。用户要求逐句跟读时才展示当句，需要时提供中文。用户要求听原音时，若有对应录音且环境支持则播放或以可下载附件提供对应 MP3。无法播放时使用已有文本和时间戳，不声称听过用户发音。

结束时在学习记录中写明实际练到的课号、标题、句号或时间段和下次起点。继续练习时先查对话或可用的上次记录，没有进度则询问课号。

## 配合独立课件

用户指定剑桥语法练习时，优先依据其题目截图、批改记录或可访问的独立课件 grammar.js。用实际错题设计情景，避免推测作答和得分。

## 记录与复盘

用户要求连接、记录或结束练习时，先判断能否直接读写用户电脑的文件。仅在实际有本机文件权限时使用技能目录的 scripts/vault.py，可将用户指定的仓库绝对路径作为首个参数。发现多个候选仓库时让用户选择。按 references/record-schema.md 保存，保留已有内容，同日追加且去重。只归档明确对应本次练习的截图。

网页版或隔离运行环境无法直接写入本机时，按同一结构生成可下载的 Markdown 笔记或 ZIP，根目录为英语口语练习。避免覆盖同名历史记录，独立导出文件名加上本次时间。无法生成文件时提供可复制的 Markdown。说明如何导入 Obsidian，只有实际写入才报告已同步。周复盘依据可访问或用户提供的记录，缺失时明确范围。

## During the conversation

- Let the user finish thoughts. Correct only important, reusable issues; do not treat pauses, stutters, or normal oral repair as mistakes.
- Quietly collect words, phrases, and sentence patterns the user explicitly asks about or clearly struggles to use. If the user says “record it now,” update the notebook immediately; otherwise batch the capture at the end.
- Prefer one primary English expression for one Chinese request unless alternatives are needed for meaning or register.
- Be proactive about recording requested language without making the user repeat the instruction.

## Recording mode

When the user says they are recording, rehearsing for a video, or clearly switches into a scripted take, enter recording mode. Do not interrupt, correct, collect vocabulary, or write any of that take into the practice system. Resume normal capture only when the user says the recording is over or explicitly asks to save material from it. If intent is unclear, keep listening rather than guessing that the take belongs in the record.

## Close a daily session

Create or update the day’s `对话记录` and `完整逐字稿`, then update the daily index, vocabulary index, master to-do list, and current weekly review.

- Preserve the raw transcript exactly as available: do not translate, polish, remove repetition, or turn English into Chinese. If an exact transcript is unavailable, say so and do not label a reconstruction as complete.
- In the daily summary, separate Chinese life/event record, practice stats, emotion tags, to-do items, improvement feedback, progress feedback, and a short daily closing. Use the order in [record schema](references/record-schema.md).
- Every feedback or progress-tag section begins with one concise summary sentence, then the supporting table.
- Use emotion tags only when supported by the conversation, including a clearly expressed or evident motivational state. Do not default to “not stated” when the user is plainly excited, anxious, tired, or calm.
- Keep daily vocabulary selective when a session is mostly Chinese: record only items that were actually discussed and are worth reusing.
- Update a connected life journal only for a meaningful event, decision, or durable insight. Follow that system’s own rules if it has them.

## Weekly review

Open or create the weekly review on Sunday when the user asks to begin it. Put the mood timeline first, then vocabulary retest, English tags, to-do check, weekly reflection, and two next-week priorities. Generate retest questions from that week’s notebook and make answers independently revealable using Obsidian-native collapsed callouts; do not claim internal links work unless they were verified.

Read [record schema](references/record-schema.md) before creating or materially changing the daily or weekly format.

