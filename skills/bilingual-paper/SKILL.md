---
name: bilingual-paper
description: 在浏览器中逐段讨论、修改和校阅中英文 LaTeX 论文，跟进作者单侧修改，生成两种语言的 PDF，检查排版并对照版本。Use for a bilingual Chinese and English editing workspace, paragraph chat, translation, or live PDF proofing of a LaTeX paper.
---

# 双语校阅

将当前技能目录下的 `scripts/paper.py` 作为工具入口。以下示例从技能目录运行，也可以用脚本绝对路径。工作目录选在目标项目旁边，后续沿用同一个目录。

## 启动

用 Python 3.10+、TeX Live（pdfLaTeX、XeLaTeX、ctex、Fandol、TikZ、Latin Modern）、Poppler（pdfinfo、pdftoppm、pdftotext）和 SyncTeX。优先使用 latexmk。运行环境为 Linux 或 macOS。只编译可信的本地 TeX 工程。

体验虚构的猫咪论文时，新建一个工作目录并启动服务。

```bash
python3 scripts/paper.py demo --work /path/to/new-demo --limit 1
python3 scripts/paper.py serve --work /path/to/new-demo
```

使用作者的英文 LaTeX 项目时，找到主文件和编译引擎。以下示例中的 8 是正文页数目标，按实际需要填写或省略。初始化会复制主文件所在目录的排版素材，保留原稿。正文以空行分段，递归读取单独成行的 `\input{...}` 和 `\include{...}`。公式、引用和排版命令显示为带编号的标记，普通的 `\title`、`\section` 和子节标题可独立编辑，编号如 t1、h1。短标题和标签保留在 TeX 中。复杂环境、图表和自定义排版沿用源稿。

```bash
python3 scripts/paper.py init --main /path/to/project/main.tex --work /path/to/new-proof --limit 8
python3 scripts/paper.py inspect --work /path/to/new-proof --pending
python3 scripts/paper.py serve --work /path/to/new-proof
```

复用已有工作目录时直接运行 serve。保持服务运行，读取终端打印的本机地址，保留完整随机路径和末尾斜杠。远程工作区可用当前会话已提供的端口转发地址，替换主机和端口，路径原样保留。打开 state 查看 version 和 published，在中英文 PDF 均生成后把网页和 PDF 链接发给作者。链接可编辑，私下交给作者。公开演示使用单独的虚构项目。

## 段落讨论和一键同步

作者希望在网页里讨论段落或自动翻译时，在 serve 命令末尾加上 `--agent`。确认当前环境有可用的 Codex CLI 和登录状态。开启后服务预先启动本机 Codex，通过标准输入输出复用进程。对话回答逐步显示，改稿校验完再展示。若 CLI 或本机配置不支持复用，自动按次运行 codex exec。每次请求使用独立的临时只读会话，使用已登录账号的额度，传入当前段的中英文字、章节名和相邻段节选。只在私有编辑页开启。普通手工校阅用默认模式。

点「讨论」打开浮窗，可先选中一句话。输入框下方可选择对话模型和推理强度，默认用 CLI 默认模型和 low。可选模型来自本机 Codex 的模型列表。选择保存在当前网页标签内，只影响后续对话。Codex 还会收到选中文字和本段最近几轮对话。对话按段保存在服务内存中，重启服务后清空。改稿需作者点「采用」才写入副本。正文已有新修改时，请按最新文字重新提出修改。

作者修改一侧，点击「同步英文」或「同步中文」。段落版本稳定、数字一致时，译文自动写回并更新两版 PDF，可点击「撤回译文」。版本已变化、两栏均改或数字有差别时先显示备选译文。网页已在同步的段落，等该任务完成再接着编辑。

## 逐段同步

1. 用 inspect 查看正在修改的段落、相邻上下文和 rev。首次导入时，按用户指定范围补全中文，可从已有中文稿对齐。未翻译的段落在中文 PDF 中沿用英文。
2. 尊重作者现有文字。用户只改一栏时，将实质修改同步到另一栏。两侧都改动时先对照原意，保留新增信息。遇到结论、数字或实验条件冲突，列出具体差别。用户想先看措辞时，在对话中给出候选稿。
3. 用自然语言编辑正文。原样保留每个 ⟦编号⟧ 一次。对照 tokens 里的公式和引用调整位置。把拟保存字段写成 JSON 数组，从标准输入交给 apply。用当前段落 rev 进行版本检查。核对中英文的数值、比较对象和结论后加上 sync。保存冲突时重读这一段，合并作者的新修改。
4. 服务会自动编译。等待 published 与 version 一致，检查两版的页数、字形、引用和段落位置。英文版的末段位置用于提示正文长度，结合 PDF 确认实际分页与图表位置。给出段落链接（页面地址后加 `#p1`）和对应的 PDF 页码。以原稿为准的部分按作者要求导出。

示例只演示请求格式。实际修改使用 inspect 返回的 id、rev 和对应译文。

```bash
echo '[{"id":"p1","rev":0,"zh":"研究者在两把键盘之间观察猫的选择。"}]' | python3 scripts/paper.py apply --work /path/to/new-proof
```

## 交付

未启动网页时用 `python3 scripts/paper.py build --work /path/to/new-proof` 构建一对 PDF。成功版本保存在工作目录的 v数字 子目录。编译失败时阅读对应语言的日志，上一版仍可打开。

使用 `python3 scripts/paper.py export --work /path/to/new-proof --lang en --out /path/to/new-export` 将当前版本写入新目录，中文使用 `--lang zh`。导出的工程来自初始化时的副本。合稿前先比较原项目后续改动，逐项合并。分享技能时只打包技能目录中的脚本、界面、元数据和虚构示例。
