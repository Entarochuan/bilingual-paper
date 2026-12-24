<p align="center">
  <img src="skills/bilingual-paper/assets/icon.svg" alt="小虎在读双语论文" width="104">
</p>
<h1 align="center">Bilingual Paper</h1>
<p align="center">
  在浏览器里对照修改中英文 LaTeX 论文。<br>
  逐段同步译文，选中一句和 Codex 讨论，实时预览两版 PDF。
</p>
<p align="center">
  <a href="README.en.md"><img src="docs/nav/english.svg" alt="English" height="40"></a>&nbsp;&nbsp;
  <a href="#快速开始"><img src="docs/nav/start-zh.svg" alt="快速开始" height="40"></a>
</p>

![左上是原段落，左下是 Codex 给出的中英文改稿，右侧是对应的 PDF 页面](docs/editor.png)

## 快速开始

准备好 Python 3.10+、TeX Live 和 Poppler，登录本机 Codex CLI 后运行以下命令。

```bash
git clone https://github.com/Entarochuan/bilingual-paper.git
cd bilingual-paper
python3 install.py --demo --agent
```

打开终端里的链接，在示例论文的「结果」一节选中「哪里有人干活，哪里就有猫」，点 **讨论**，输入你的修改要求。

> 这句话说得有点满。中英文都改得谨慎一点，保留笑点。

在浮窗里可以继续追问，或展开 **对照原文** 查看改动。点击 **采用中英文** 后，两份 PDF 会自动更新。点 **前后对比** 可以查看修改前后的排版。

只想手动改稿和预览 PDF，最后一行换成 `python3 install.py --demo` 即可。只安装 Codex 技能用 `python3 install.py`。

## 用自己的论文

在论文目录里新开一个 Codex 会话，告诉它从哪里开始。

> 用 `$bilingual-paper` 打开 `main.tex`，先翻译摘要和引言，开启段落讨论和一键同步。正文限 8 页，把校阅页和两份 PDF 的链接发给我。

| 改稿时 | 在校阅页里 |
| --- | --- |
| 标题或某句话读着不顺 | 直接编辑，或选中文字点 **讨论**。每段保留各自的对话。 |
| 中文改好了，英文还没跟上 | 点 **同步英文**。也可以从英文 **同步中文**，或点 **撤回译文**。 |
| 想找出漏改的地方 | 用 **待同步** 筛出需要核对的段落，用 **核对数字** 检查两栏的数值。 |
| 想看改完有没有超页 | 点 **定位 PDF** 看排版，或点击 PDF 里的句子跳回对应段落附近。 |

校阅在副本中进行。定稿后，让 Codex 把英文或中文 LaTeX 工程导出到新目录。

<details>
<summary>在 Claude Code 或 OpenCode 里使用</summary>

将仓库中的 `skills/bilingual-paper` 整个目录复制到论文项目里，按所用工具选择目标路径。

| 工具 | 项目内的目标目录 | 在新会话里试试 |
| --- | --- | --- |
| Claude Code | `.claude/skills/bilingual-paper/` | `/bilingual-paper 打开示例，修改中英文作者贡献，给我校阅页和两份 PDF。` |
| OpenCode | `.opencode/skills/bilingual-paper/` | `加载 bilingual-paper，打开示例，修改中英文作者贡献，给我校阅页和两份 PDF。` |

我们通过临时适配器让两个客户端调用同一个 GPT 模型，实测了加载技能、修改中英文、启动校阅页和生成两份 PDF。网页里的 **讨论** 和 **一键同步** 仍由本机 Codex CLI 提供。

</details>

<details>
<summary>运行环境与依赖</summary>

支持 Linux、macOS 和 WSL。Ubuntu / Debian 可运行

```bash
sudo apt install python3 latexmk texlive-latex-extra texlive-xetex texlive-lang-chinese texlive-pictures lmodern poppler-utils
```

</details>

<details>
<summary>讨论浮窗与模型选择</summary>

拖动标题栏移动浮窗，拖动四角调整大小，双击标题栏放大或还原。右侧 PDF 可以随时翻页。

在输入框下方选择模型和推理强度。初始设置为 Codex 默认模型和 `low`。回复逐步显示，完成后会标出模型设置和耗时。

</details>

<details>
<summary>LaTeX 支持与同步范围</summary>

英文正文以空行分段，支持单独成行的 `\input` 和 `\include`。常规论文标题、章节和子节标题都能单独编辑。图表和复杂环境沿用源稿。公式和引用显示为 `⟦1⟧` 等标记。未译段落暂用英文。

同步会用到当前段的中英文、章节名和相邻段落节选。如果两栏都改过、数字有出入或同步期间又有修改，编辑器会先显示候选译文。

开启 `--agent` 后，编辑器会复用本机 Codex 进程，每次请求使用独立的临时会话和已登录账号的额度。无法复用时，编辑器会按次启动 Codex。

讨论还会带上选中的文字和本段最近几轮对话。每段最近 24 轮对话保存在服务内存里，刷新网页后可以接着聊。点 **清空** 删除本段对话，重启服务清空全部对话。导出时只包含稿件和排版素材。

校阅链接可直接编辑稿件，请留作私用。远程开发时使用私有端口转发。

</details>
