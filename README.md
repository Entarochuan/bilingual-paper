# Bilingual Paper · 双语校阅

[English](README.en.md) · [猫咪论文 PDF](docs/cat-paper.pdf) · [技能说明](skills/bilingual-paper/SKILL.md)

在浏览器里改中文，让 Codex 接着改英文。两份 PDF 随稿件一起更新。

![中英文段落并排编辑，右侧显示猫咪论文的实时排版](docs/editor.png)

## 一条命令试用

下载仓库，在仓库根目录运行

```bash
python3 install.py --demo
```

打开终端打印的地址。试着把第二段的「24 次」改成「25 次」，停笔后点「核对数字」。英文同步后点「确认对齐」，再点「前后对比」看两次排版。点右侧预览里的正文，可以跳回附近的段落。

示例里的猫叫橘子，它负责全选、删除，并建议大修。

## 点一下，同步另一种语言

本机已安装并登录 Codex CLI 时，可用下面的命令开启网页中的「同步英文」和「同步中文」。

```bash
python3 install.py --demo --agent
```

改完一栏，点击要更新的语言。Codex 会读取该段的中英文、章节名和相邻两段的节选。译文写回后，两份 PDF 一起更新。你可以点「撤回译文」。如果等待时又改了这一段、两栏都待核对，或译文中的数字有出入，页面会先展示候选译文。

每次点击使用当前登录账号的 Codex 额度。开启按钮后，请把编辑链接留给自己。普通模式可以手动编辑，也可以直接在 Codex 对话中要求同步。

## 在自己的论文里使用

安装到个人 Codex 技能目录只需运行 `python3 install.py`。也可以直接复制 [skills/bilingual-paper](skills/bilingual-paper) 到 `$CODEX_HOME/skills/`，默认目录为 `~/.codex/skills/`。打开项目，在新的 Codex 会话里说

> 用 $bilingual-paper 打开 main.tex，开启网页一键同步，先对齐摘要和引言的中文。正文目标 8 页，把校阅页和两份 PDF 发给我。

之后可以和 Codex 一起改

> 我刚改了中文结论。按最新中文同步英文，保留引用。等两版 PDF 更新后，告诉我结论最后一行在哪一页。

- **逐段对齐**　单侧修改后标记待同步的语言。两边同时编辑时显示对应版本，方便合并。
- **保留排版**　公式、引用和部分行内命令用 ⟦1⟧ 一类标记表示。展开段落下的「公式与引用」查看原文。
- **两版一起更新**　中英文都编译完成后同时切换。页面显示稿件与 PDF 的版本，支持对比最近两次成功排版。
- **独立校阅**　编辑器在本地副本中工作。定稿时可让 Codex 把英文或中文工程导出到新目录。

## 运行环境

使用 Linux、macOS 或 WSL，Python 3.10+，TeX Live 和 Poppler。Python 代码只用标准库。示例用到 pdfLaTeX、XeLaTeX、ctex、Fandol、Latin Modern、TikZ、booktabs 和 SyncTeX。建议安装 latexmk。

Ubuntu / Debian 上可安装

```bash
sudo apt install python3 latexmk texlive-latex-extra texlive-xetex texlive-lang-chinese texlive-pictures lmodern poppler-utils
```

英文项目以主文件所在文件夹为根目录，支持空行分段的正文和单独成行的 `\input`、`\include`。复杂宏、图表和公式环境沿用源稿。中文译文由你或 Codex 填写，空白段暂时显示英文。页面用中英文数字差异提醒人工核对，末段页码通过 SyncTeX 定位。

服务绑定本机回环地址，远程开发时使用私有端口转发。网页链接允许编辑，分享演示时请使用独立示例。工作目录保存稿件副本和版本记录。使用你信任的 TeX 工程。

运行测试用 `python3 -m unittest discover -s tests -v`。
