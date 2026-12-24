<p align="center">
  <img src="skills/bilingual-paper/assets/icon.svg" alt="小虎在读双语论文" width="104">
</p>
<h1 align="center">Bilingual Paper</h1>
<p align="center">
  用 Codex 对照修改中英文 LaTeX 论文。<br>
  选一句讨论，逐段改稿，实时预览两版 PDF。
</p>
<p align="center">
  <a href="README.en.md"><img src="docs/nav/english.svg" alt="English" height="40"></a>&nbsp;&nbsp;
  <a href="#快速开始"><img src="docs/nav/start-zh.svg" alt="快速开始" height="40"></a>
</p>

![中英文逐段对照，右侧预览选中段落的排版](docs/editor.png)

## 快速开始

登录 Codex CLI 后，在仓库根目录安装技能并启动示例。

```bash
python3 install.py --demo --agent
```

打开终端里的链接，在「结果」里选中「哪里有人干活，哪里就有猫」，点 **讨论**。试着问「这句是不是说得太满了？给两个方向，先不改。」再接一句「按第二种改，保留笑点。」

在输入框下方选择对话模型和推理强度。默认使用本机 Codex 的默认模型和 `low`，每条回复会显示本次选择和耗时。

拖动标题栏移动浮窗，拖动四角调整大小，双击标题栏放大或还原。右侧 PDF 可以随时翻页。满意后点 **采用中英文**，两份 PDF 会一起更新。想看小虎到底改了什么，点 **前后对比**。

## 用自己的论文

在论文项目里新开一个 Codex 会话，试试这句话。

> 用 `$bilingual-paper` 打开 `main.tex`，先翻译摘要和引言，开启段落讨论和一键同步。正文限 8 页，把校阅页和两份 PDF 发给我。

- **论文标题和章节标题** 可以像正文一样直接编辑，也可以点 **讨论** 推敲措辞。
- **同步英文 / 同步中文** 根据你改过的一栏更新译文。
- **待同步** 找出只改了一栏的段落。
- **核对数字** 找出中英文数值不同的地方。
- **定位原文** 点击 PDF 预览里的句子，跳回附近的段落。

校阅在副本中进行。定稿后，让 Codex 把英文或中文 LaTeX 工程导出到新目录。

<details>
<summary>环境与安装</summary>

Linux、macOS 或 WSL，Python 3.10+、TeX Live 和 Poppler。Ubuntu / Debian 可运行

```bash
sudo apt install python3 latexmk texlive-latex-extra texlive-xetex texlive-lang-chinese texlive-pictures lmodern poppler-utils
```

只安装技能用 `python3 install.py`。手动编辑示例用 `python3 install.py --demo`。

</details>

<details>
<summary>LaTeX 支持与同步范围</summary>

英文正文以空行分段，支持单独成行的 `\input` 和 `\include`。新建校阅稿会识别常规主标题、章节和子节标题。图表和复杂环境沿用源稿。公式和引用在编辑时显示为 `⟦1⟧` 等标记。未译段落暂用英文。

同步时，Codex CLI 读取当前段的中英文、章节名和相邻段落节选，使用登录账号的额度。若数字有出入或期间有人改了该段，先显示候选译文。已写回的译文可以撤回。

开启段落讨论时，编辑器会在本机预先启动一个 Codex 进程。后续请求复用它，每次都使用独立的临时会话。回答会陆续显示，改稿在校验后才可采用。若本机不支持常驻模式，编辑器会按次启动 Codex。

讨论还会带上选中的文字和本段最近几轮对话。服务运行期间，每段在内存中保留最近 24 轮，刷新网页后可以接着聊。点击 **清空** 或重启服务即可清除对话。导出的论文只包含稿件和排版素材。

编辑链接请留作私用。远程开发时使用私有端口转发。

</details>
