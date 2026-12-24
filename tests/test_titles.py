"""Exercise editable LaTeX titles with independent source and output directories."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/bilingual-paper/scripts'))
import paper


class TitleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        src = self.root / "source"
        src.mkdir()
        self.main = src / "main.tex"
        self.main.write_text(r"""\documentclass{article}
\title{The small
cat study}
\author{Anonymous}
\begin{document}
\maketitle
\section[Setup]{Original setup}\label{sec:setup}
A cat sits on the keyboard.
\input{part}
\end{document}
""", encoding="utf-8")
        (src / "part.tex").write_text(r"""\subsection*{An \emph{unexpected} result}
The author takes a break. See Section~\ref{sec:setup}.
""", encoding="utf-8")
        self.work = self.root / "work"
        paper.init(self.work, self.main, 'auto', 0, False)
        self.draft = self.work / "draft.json"

    def test_titles_in_both_exports_and_proofs(self):
        original = self.main.read_bytes()
        paper.apply(self.work, [
            dict(id="t1", rev=0, en="Office Cats", zh="办公室里的猫", sync=True),
            dict(id="h1", rev=0, en="Pens & Paws", zh="笔和爪子", sync=True),
            dict(id="h2", rev=0, en="An ⟦1⟧ pause", zh="一次⟦1⟧休息", sync=True),
        ])
        db = paper.read(self.draft)
        rows = paper.ordered(db)
        self.assertEqual([r["id"] for r in rows], ["t1", "h1", "p1", "h2", "p2"])
        self.assertEqual(rows[2]["heading"], "笔和爪子")
        self.assertEqual(rows[4]["heading"], "一次⟦1⟧休息")
        self.assertEqual([r["rev"] for r in db["rows"]], [0, 0])
        self.assertEqual(paper.build(self.work)["version"], 2)
        for lang, title, heading, sub in [
            ("en", "Office Cats", r"Pens \& Paws", r"An \emph{unexpected} pause"),
            ("zh", "办公室里的猫", "笔和爪子", r"一次\emph{unexpected}休息"),
        ]:
            with self.subTest(lang=lang):
                out = self.root / lang
                paper.project(self.work, db, lang, out)
                main = (out / "main.tex").read_text(encoding="utf-8")
                self.assertIn(r"\title{" + title + "}", main)
                self.assertIn(r"\section[Setup]{" + heading + r"}\label{sec:setup}", main)
                part = (out / "part.tex").read_text(encoding="utf-8")
                self.assertIn(r"\subsection*{" + sub + "}", part)
                pdf = self.work / "v2" / (lang + ".pdf")
                proof = subprocess.check_output(["pdftotext", str(pdf), "-"], encoding="utf-8")
                self.assertIn(title.replace(" ", ""), "".join(proof.split()))
                self.assertNotIn("??", proof)
        self.assertEqual(original, self.main.read_bytes())

    def test_rejected_title_edits_are_atomic(self):
        original = self.draft.read_bytes()
        with self.assertRaises(ValueError):
            paper.apply(self.work, [
                dict(id="t1", rev=0, en="Different title"),
                dict(id="h2", rev=0, en="Dropped markup"),
            ])
        self.assertEqual(original, self.draft.read_bytes())
        paper.apply(self.work, [dict(id="h1", rev=0, en="New setup")])
        with self.assertRaises(ValueError):
            paper.apply(self.work, [dict(id="h1", rev=0, en="Stale setup")])
        self.assertEqual(paper.ordered(paper.read(self.draft))[2]["heading"], "New setup")

    def test_legacy_draft_preserves_existing_titles(self):
        db = paper.read(self.draft)
        db.pop("titles")
        for r in db["rows"]:
            r.pop("heading_id")
        paper.write(self.draft, db)
        self.assertEqual([r["id"] for r in paper.ordered(db)], ["p1", "p2"])
        paper.apply(self.work, [dict(id="p1", rev=0, en="A cat takes a nap.")])
        out = self.root / "legacy"
        paper.project(self.work, paper.read(self.draft), "en", out)
        expected = self.main.read_text().replace("A cat sits on the keyboard.", "A cat takes a nap.")
        self.assertEqual((out / "main.tex").read_text(), expected)
