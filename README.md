# 听页 · 英语口语与 Obsidian

[下载口语 Skill](https://github.com/sonhandle235-ai/tingye-speaking/archive/refs/heads/main.zip)　·　[口语陪练指令](SKILL.md)　·　[记录模板](references/record-schema.md)

## 用 AI 练口语

仓库根目录是一个名为 `speaking-obsidian` 的技能包。使用支持 `SKILL.md` 的工具时，将仓库下载并解压，把含有 [SKILL.md](SKILL.md) 的目录命名为 `speaking-obsidian`，放入该工具的技能目录。请保留 `agents/`、`references/` 和 `scripts/` 的相对位置。

在 Codex 中也可用 Git 安装。

```sh
git clone https://github.com/sonhandle235-ai/tingye-speaking.git ~/.codex/skills/speaking-obsidian
```

启用技能后，可以直接这样说。

> 使用 $speaking-obsidian 带我练一段英语口语，结束时整理成 Obsidian 笔记。

默认从朋友聚会自我介绍开始。按课陪练时请提供自己的课文或录音。也可以发来题目截图或批改记录，按实际错题练习。

### 把练习记录放进 Obsidian

如果希望在已有 Obsidian 库中创建学习目录，先在本地仓库根目录运行下列命令，把路径替换成自己的库目录。此步骤需要 Python 3 和本地文件权限。

```powershell
python scripts/vault.py "D:\Notes\我的英语库"
```

脚本在指定库的 `英语口语练习/` 下创建对话记录、单词本、周复盘和缺失的索引文件，保留已有笔记。它只负责初始化目录。练习内容可按[记录模板](references/record-schema.md)整理，在没有本地写入权限的环境中可手动导入 Markdown。建议将个人笔记放在本仓库之外。

## 来源与许可

听页自行编写的部分采用 [MIT 许可](LICENSE)。`SKILL.md` 中从 “During the conversation” 起的英文指令和 [记录模板](references/record-schema.md) 沿用 [caibucaiAI 的 Obsidian Speaking Practice](https://github.com/caibucaiAI/caicai-english-buddy)。这两部分的权利归原作者，本项目的 MIT 许可不涵盖这些内容。
