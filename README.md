<p align="center">
  <img src="skills/bilingual-paper/assets/icon.svg" alt="小虎在读双语论文" width="104">
</p>
<h1 align="center">Bilingual Paper</h1>
<p align="center">
  用 Codex 对照修改中英文 LaTeX 论文。<br>
  一键同步译文，实时预览两版 PDF。
</p>
<p align="center">
  <a href="README.en.md">English</a> · <a href="#快速开始">快速开始</a> · <a href="docs/cat-paper.pdf">小虎的论文</a>
</p>

![中英文逐段对照，右侧预览选中段落的排版](docs/editor.png)

## 快速开始

登录 Codex CLI 后，在仓库根目录安装技能并启动示例。

```bash
python3 install.py --demo --agent
```

打开终端里的链接，把「作者贡献」中的「建议大修」改成「要求补做 3 组实验」，点 **同步英文**。两份 PDF 更新后，点 **前后对比**，看看通讯作者小虎给博士生加了多少工作。

## 用自己的论文

在论文项目里新开一个 Codex 会话，试试这句话。

> 用 `$bilingual-paper` 打开 `main.tex`，先翻译摘要和引言，开启一键同步。正文限 8 页，把校阅页和两份 PDF 发给我。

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

英文正文以空行分段，支持单独成行的 `\input` 和 `\include`。图表和复杂环境沿用源稿。公式和引用在编辑时显示为 `⟦1⟧` 等标记。未译段落暂用英文。

同步时，Codex CLI 读取当前段的中英文、章节名和相邻段落节选，使用登录账号的额度。若数字有出入或期间有人改了该段，先显示候选译文。已写回的译文可以撤回。

编辑链接请留作私用。远程开发时使用私有端口转发。

</details>
