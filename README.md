# 听页 · 英语口语陪练

用你刚学过的课文、一道错题，或者今天发生的小事，和 AI 练一段英语。每次只接一句话，等你开口，再顺着你的回答往下聊。

[下载 Skill](https://github.com/sonhandle235-ai/tingye-speaking/archive/refs/heads/main.zip) · [查看陪练指令](SKILL.md) · [用听页导入资料](https://sonhandle235-ai.github.io/tingye/learn.html) · [MIT 许可](LICENSE)

## 先试一句

把下面这段话发给支持文字或语音的 AI 助手，没装 Skill 也可以试。

> 你是学校义卖摊的同学，我想买一盆小植物送给妈妈，只有五块钱。请用适合小学生的英语陪我练习。每次只问一个问题，等我回答。先别给答案。要是我卡住，给我一个关键词。等我说完，再帮我改一句，换个场景让我自己再说一次。结束时写下我学会的说法和下次的起点。

想把练习规则保存下来，可以按下面的方式安装。支持上传文件的聊天工具也可以直接附上 [SKILL.md](https://raw.githubusercontent.com/sonhandle235-ai/tingye-speaking/main/SKILL.md)，说明“请按附件里的陪练规则开始”。网页聊天工具能否读取附件、处理语音或写入笔记，取决于实际支持的功能。

## 在 Codex 中使用

将解压后的文件夹改名为 `tingye-speaking`，放进 `~/.codex/skills/`，确认里面直接包含 `SKILL.md`。如果自定义了 `CODEX_HOME`，请使用其下的 `skills` 目录。也可以使用 Git 安装。

```sh
git clone https://github.com/sonhandle235-ai/tingye-speaking.git ~/.codex/skills/tingye-speaking
```

在 Windows PowerShell 中可把最后一个路径写成 `"$HOME\.codex\skills\tingye-speaking"`。安装后新建一次会话，若未识别则重启 Codex。语音可用时可以直接说，文字练习同样适用。

| 想练什么 | 把这句话发给 Codex |
| --- | --- |
| 初次对话 | 用 $tingye-speaking 和我练自我介绍，我是四年级学生。 |
| 按课文练习 | 用 $tingye-speaking 读我上传的听页备份，先练第 2 课。我演顾客，你演店员。 |
| 跟读 | 用 $tingye-speaking 从这份字幕的 00:12 开始，先读一句，等我跟读。 |
| 错题纠正 | 用 $tingye-speaking 看这张批改图，把第一道错题变成对话，等我回答再讲解。 |
| 续练 | 用 $tingye-speaking 继续上次的情景，先考我一个上次没说出来的表达。 |
| 保存练习 | 用 $tingye-speaking 把这次口语练习记进我指定的 Obsidian 库。只保留实际对话，标出下次从哪句开始。 |
| 周末回考 | 用 $tingye-speaking 按本周笔记考我生词和句型，一题一题来，最后帮我选下周的两个重点。 |

## 带上自己的资料

- **没有课本也能练。** 直接说场景和角色，或打开[原创小对话](examples/market.md)，练习买植物、找零钱。
- **已有听页资料。** 在听页的课文右上角点「··· → 导出本课」，选择生成的 `.tingye.zip`。还可以直接提供双语 TXT、Markdown、SRT、VTT、LRC、CSV 或 TSV。见[资料格式与定位](references/materials.md)。
- **想听录音。** 请一并提供有权使用的录音。只有文字时可以练表达，无法据此判断发音。公开包不含教材、配套录音或第三方题库。

## 练完以后

告诉陪练“只口头总结”“保存到我的笔记库”或“只导出今天这次练习”。记录包括中文回顾、实际说过的句子、纠错、进步、生词和下次起点。周复盘的答案默认折叠。笔记库里已有的手写内容会保留。

| 功能 | 需要什么 |
| --- | --- |
| 场景对话、提示、纠错 | 能读取指令的 AI 助手 |
| 在资料中定位原句、保存 Markdown、生成 ZIP | 允许读写本机文件的环境及 Python 3.9+，无需安装第三方 Python 库 |
| 直接更新 Obsidian | 上述本机能力，以及你选定且可写的笔记库目录 |

[记录格式和用法](references/notes.md) · [资料读取脚本](scripts/materials.py) · [笔记脚本](scripts/notebook.py)

本地脚本不访问网络。你主动提供给 AI 的文件、语音和文字仍按所使用的 AI 服务处理。只提供练习需要的片段。ZIP、逐字稿和课堂截图可能含个人信息，请勿上传到公开仓库。笔记和个人材料应放在本项目目录之外。

## 许可和测试

本项目的陪练指令、代码与原创示例采用 [MIT 许可](LICENSE)。允许修改、分发和商用，保留版权与许可声明。用户另行导入的资料由其权利人决定使用范围。

开发者可在项目根目录执行 `python3 -m unittest discover -s tests -v`。测试使用临时生成的课程与笔记，不需要连接真实笔记库。
