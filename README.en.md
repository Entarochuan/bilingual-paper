<p align="center">
  <img src="skills/bilingual-paper/assets/icon.svg" alt="🐯 reading a bilingual paper" width="104">
</p>
<h1 align="center">Bilingual Paper</h1>
<p align="center">
  Edit a LaTeX paper side by side in Chinese and English.<br>
  Let Codex sync the other language and preview both PDFs.
</p>
<p align="center">
  <a href="README.md">中文</a> · <a href="#quick-start">Quick start</a> · <a href="docs/cat-paper.pdf">Read the paper by 🐯</a>
</p>

![Chinese and English paragraphs beside a PDF preview of the selected passage](docs/editor.png)

## Quick start

Sign in to Codex CLI, then install the skill and launch the demo from the repository root.

```bash
python3 install.py --demo --agent
```

Open the link in your terminal. In the final paragraph, change “recommends major revisions” to “requests 3 more experiments.” Click **同步中文** to update the Chinese text. Once both PDFs are ready, click **前后对比** to see how much work 🐯 just assigned the student.

## Use your own paper

Start a new Codex session in your project and try this prompt.

> Use `$bilingual-paper` with `main.tex`. Translate the abstract and introduction into Chinese and enable one-click sync. The main text has an eight-page limit. Send me the editor and both PDF links.

- **待同步** filters paragraphs that need a translation update.
- **核对数字** flags numbers that differ across languages.
- **Click a sentence in the PDF preview** to jump to the nearest paragraph.

The editor works on a copy. Ask Codex to export either language to a new LaTeX project when you finish.

<details>
<summary>Requirements and installation</summary>

Use Linux, macOS or WSL with Python 3.10+, TeX Live and Poppler. On Ubuntu or Debian, run

```bash
sudo apt install python3 latexmk texlive-latex-extra texlive-xetex texlive-lang-chinese texlive-pictures lmodern poppler-utils
```

To install just the skill, run `python3 install.py`. For a manual editing demo, use `python3 install.py --demo`.

</details>

<details>
<summary>LaTeX support and translation</summary>

The editor reads English paragraphs separated by blank lines and follows standalone `\input` and `\include` commands. Figures and complex environments stay in the source. Inline math and citations appear as markers like `⟦1⟧`. The Chinese proof uses English for untranslated paragraphs.

Each sync uses your Codex CLI account and sends both versions of the paragraph, its heading and excerpts from neighboring paragraphs. If you edit the paragraph during translation or the numbers differ, you get a suggestion first. You can undo a translation.

Keep the editor link private. Use private port forwarding on remote machines.

</details>
