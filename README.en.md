<p align="center">
  <img src="skills/bilingual-paper/assets/icon.svg" alt="🐯 reading a bilingual paper" width="104">
</p>
<h1 align="center">Bilingual Paper</h1>
<p align="center">
  Edit a LaTeX paper side by side in Chinese and English.<br>
  Discuss a sentence with Codex, revise a paragraph and preview both PDFs.
</p>
<p align="center">
  <a href="README.md"><img src="docs/nav/chinese.svg" alt="中文" height="40"></a>&nbsp;&nbsp;
  <a href="#quick-start"><img src="docs/nav/start-en.svg" alt="Quick start" height="40"></a>
</p>

![Chinese and English paragraphs beside a PDF preview of the selected passage](docs/editor.png)

## Quick start

Sign in to Codex CLI, then install the skill and launch the demo from the repository root.

```bash
python3 install.py --demo --agent
```

Open the link in your terminal. In the results paragraph, select “Where there is work, there is a cat.” Click **讨论** and ask “Is that too broad? Give me two approaches before rewriting.” Follow up with “Try the second one in both languages. Keep the joke.”

Choose the model and reasoning effort below the input. Chat starts with the default Codex model and low effort. Each reply shows your selection and elapsed time.

Drag the title bar to move the chat window or a corner to resize it. Double-click the title bar to expand or restore the window alongside the PDF. Click **采用中英文** to apply the revision and rebuild both PDFs. Use **前后对比** to see what 🐯 changed.

## Use your own paper

Start a new Codex session in your project and try this prompt.

> Use `$bilingual-paper` with `main.tex`. Translate the abstract and introduction into Chinese and enable paragraph chat and one-click sync. The main text has an eight-page limit. Send me the editor and both PDF links.

- **论文标题 and 章节标题** let you edit titles and section headings or discuss alternatives with Codex.
- **同步英文 / 同步中文** updates one language from your edits to the other.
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

The editor reads English paragraphs separated by blank lines and follows standalone `\input` and `\include` commands. New workspaces pick up standard titles, sections and subsections. Figures and complex environments stay in the source. Inline math and citations appear as markers like `⟦1⟧`. The Chinese proof uses English for untranslated paragraphs.

Each sync uses your Codex CLI account and sends both versions of the paragraph, its heading and excerpts from neighboring paragraphs. If you edit the paragraph during translation or the numbers differ, you get a suggestion first. You can undo a translation.

The editor starts one local Codex process and reuses it for chat and translation. Each request gets a separate ephemeral session. Answers appear as they arrive. Revisions become available after validation. If the local setup does not support process reuse, the editor starts Codex for each request.

Chat also sends the selected passage and recent turns from this paragraph. The server keeps up to 24 turns per paragraph in memory across page reloads. Clear a thread with **清空** or restart the server to clear all conversations. Only the manuscript and its assets go into the export.

Keep the editor link private. Use private port forwarding on remote machines.

</details>
