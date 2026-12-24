<p align="center">
  <img src="skills/bilingual-paper/assets/icon.svg" alt="🐯 reading a bilingual paper" width="104">
</p>
<h1 align="center">Bilingual Paper</h1>
<p align="center">
  Edit a LaTeX paper in Chinese and English side by side.<br>
  Sync translations, discuss a sentence with Codex and preview both PDFs.
</p>
<p align="center">
  <a href="README.md"><img src="docs/nav/chinese.svg" alt="中文" height="40"></a>&nbsp;&nbsp;
  <a href="#quick-start"><img src="docs/nav/start-en.svg" alt="Quick start" height="40"></a>
</p>

![The original paragraph and a bilingual revision from Codex next to the corresponding PDF page](docs/editor.png)

## Quick start

With Python 3.10+, TeX Live and Poppler installed, sign in to Codex CLI and run the following commands.

```bash
git clone https://github.com/Entarochuan/bilingual-paper.git
cd bilingual-paper
python3 install.py --demo --agent
```

Open the link in your terminal. Under *Results*, select “Where there is work, there is a cat.” Click **讨论** (Discuss) and try this prompt.

> That sounds a little too certain. Soften the claim in both languages and keep the joke.

Ask a follow-up or expand **对照原文** to compare the suggestion with the original. Click **采用中英文** to accept both versions. Both PDFs update automatically. Click **前后对比** to compare the layout before and after the edit.

For manual editing and PDF previews, use `python3 install.py --demo` as the last command. To install just the Codex skill, run `python3 install.py`.

## Use your own paper

Start a new Codex session in your paper directory and tell it where to begin.

> Use `$bilingual-paper` to open `main.tex`. Translate the abstract and introduction into Chinese and enable paragraph chat and one-click sync. The main text has an eight-page limit. Send me links to the editor and both PDFs.

| When you want to… | In the editor |
| --- | --- |
| Rework a title or sentence | Edit it directly or select text and click **讨论**. Each paragraph has its own conversation. |
| Update a translation | Click **同步英文** to update the English or **同步中文** to update the Chinese. Use **撤回译文** to undo a translation. |
| Catch missed edits | Use **待同步** to find paragraphs that need review and **核对数字** to flag numbers that differ. |
| Check the page limit | Click **定位 PDF** to see the typeset passage. Click a sentence in the PDF to jump back to a nearby paragraph. |

The editor works on a copy. When you finish, ask Codex to export either language as a new LaTeX project.

<details>
<summary>Use Claude Code or OpenCode</summary>

Copy the entire `skills/bilingual-paper` directory from this repository to the path for your tool, relative to your paper project.

| Tool | Destination | Try in a new session |
| --- | --- | --- |
| Claude Code | `.claude/skills/bilingual-paper/` | `/bilingual-paper Open the demo, revise the author contributions and send me the editor and both PDFs.` |
| OpenCode | `.opencode/skills/bilingual-paper/` | `Load bilingual-paper, open the demo, revise the author contributions and send me the editor and both PDFs.` |

We tested both clients with the same GPT model through a temporary adapter. Each client loaded the skill, edited both languages, started the editor and produced both PDFs. The browser’s **Discuss** and **Sync** buttons use a local Codex CLI installation.

</details>

<details>
<summary>Requirements and dependencies</summary>

Use Linux, macOS or WSL. On Ubuntu or Debian, run

```bash
sudo apt install python3 latexmk texlive-latex-extra texlive-xetex texlive-lang-chinese texlive-pictures lmodern poppler-utils
```

</details>

<details>
<summary>Chat window and model settings</summary>

Drag the title bar to move the window or a corner to resize it. Double-click the title bar to expand or restore the window alongside the PDF.

Choose a model and reasoning effort below the input. Chat starts with the default Codex model and `low` effort. Replies stream in as they arrive and show your settings and elapsed time when complete.

</details>

<details>
<summary>LaTeX support and sync behavior</summary>

The editor reads English paragraphs separated by blank lines and follows standalone `\input` and `\include` commands. You can edit standard titles, section headings and subsection headings individually. Figures and complex environments stay in the source. Inline math and citations appear as markers like `⟦1⟧`. The Chinese PDF uses English for untranslated paragraphs.

Each sync sends both versions of the paragraph, its heading and excerpts from neighboring paragraphs. If both sides have changed, the numbers differ or you edit the paragraph during translation, you see a suggestion first.

With `--agent`, the editor reuses a local Codex process. Each request uses a separate temporary session and counts toward your signed-in account’s usage. If the process cannot be reused, the editor starts Codex for each request.

Chat also sends the selected passage and recent turns from the current paragraph. The server keeps up to 24 turns per paragraph in memory across page reloads. Click **清空** to clear one thread or restart the server to clear all conversations. Only the manuscript and its assets go into the export.

Anyone with access to the editor link can edit the draft. Keep it private and use private port forwarding on remote machines.

</details>
