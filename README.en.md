# Bilingual Paper

[中文](README.md) · [Read the cat paper](docs/cat-paper.pdf) · [Skill instructions](skills/bilingual-paper/SKILL.md)

Edit Chinese and English LaTeX paragraphs side by side. Ask Codex to sync the other language, then compare the resulting pages.

![The bilingual editor and a typeset page from the cat paper](docs/editor.png)

## Try the demo

From the repository root, run

```bash
python3 install.py --demo
```

Open the local link printed by the command. In the second paragraph, change 24 to 25 on one side. The editor flags the number and marks the other language for review. Edit both, confirm the pair and compare the last two PDFs. Click a paragraph in the page preview to find its text.

The corresponding author is a cat. Its contributions include selecting all, deleting the manuscript and recommending major revisions.

## Sync with one click

With Codex CLI installed and signed in, enable the two translation buttons.

```bash
python3 install.py --demo --agent
```

Edit one side and click the button for the other language. Codex receives both versions of that paragraph, its section heading and excerpts of its two neighbors. The page saves the translation, rebuilds both PDFs and offers undo. If you edit the same paragraph while the task runs, both languages are pending, or numbers differ, the translation appears as a suggestion.

Each click uses the signed-in Codex account. Keep this editor link private. The default mode supports manual editing and syncing through a Codex conversation.

## Work on your paper

Run `python3 install.py` to install just the skill, or copy [skills/bilingual-paper](skills/bilingual-paper) into `$CODEX_HOME/skills/` (default `~/.codex/skills/`). Start a new Codex session in the project and try this prompt.

> Use $bilingual-paper with main.tex. Translate the abstract and introduction into Chinese. My main text budget is eight pages. Send me the editor and both PDF links.

After editing, ask Codex to sync the paragraphs you changed. The editor flags numeric discrepancies, preserves inline LaTeX tokens and checks for concurrent edits. Both PDFs switch together after a successful build. Each session uses a separate project copy. Ask Codex to export either language to a fresh directory when you finish.

## Requirements

Use Linux, macOS or WSL with Python 3.10+, TeX Live and Poppler. Python uses the standard library. The example uses pdfLaTeX, XeLaTeX, ctex, Fandol, Latin Modern, TikZ, booktabs and SyncTeX. Install latexmk for automated build passes.

On Ubuntu or Debian, run

```bash
sudo apt install python3 latexmk texlive-latex-extra texlive-xetex texlive-lang-chinese texlive-pictures lmodern poppler-utils
```

The main file's folder is the project root. The reader extracts English prose separated by blank lines and follows standalone `\input` and `\include` commands. Complex macros, floats and display environments stay in the source. You or Codex supply translations. The Chinese proof uses English for pending paragraphs. SyncTeX locates the final body paragraph for a page budget check.

The server listens on loopback. Use private port forwarding for a remote machine. Anyone with access to the editor link can make changes. Keep work directories private and compile trusted LaTeX projects.

Run `python3 -m unittest discover -s tests -v` to test the workflow.
