"""Run with python3 -m unittest discover -s tests."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/bilingual-paper/scripts/paper.py'
spec = importlib.util.spec_from_file_location('paper', SCRIPT)
paper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paper)


class ProofTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.work = self.root / 'proof'
        self.main = self.root / 'main.tex'
        self.main.write_text(r"""\documentclass[11pt,twocolumn]{article}
\begin{document}
\begin{abstract}
A short example for testing.
\end{abstract}
\section{Setup}
\label{sec:setup}
\input{part}
\section*{Limitations}
This study focuses on paired passages.
\end{document}
""")
        (self.root / 'part.tex').write_text(r"""We test 12 examples with $a+b$.
See Section~\ref{sec:setup}.

The second paragraph contains an \emph{important} observation.
""")
        paper.init(self.work, self.main, 'auto', 1, False)

    def change(self):
        return paper.apply(self.work, [dict(id="p2", rev=0, zh="测试 13 个例子，保留 ⟦1⟧，见 ⟦2⟧。")])

    def test_revision_and_number_checks(self):
        r = self.change()["rows"][0]
        self.assertTrue(r["check"])
        self.assertEqual(r["need"], 'en')
        with self.assertRaises(ValueError):
            self.change()
        result = paper.apply(self.work, [dict(id="p2", rev=1, en="Test 13 examples with ⟦1⟧. See ⟦2⟧.", sync=True)])
        self.assertEqual(result["rows"][0]["need"], 'ok')
        self.assertFalse(result["rows"][0]["check"])

    def test_atomic_validation(self):
        with self.assertRaises(ValueError):
            paper.apply(self.work, [dict(id="p1", rev=0, zh="待保存"), dict(id="p2", rev=0, en="Missing tokens.")])
        db = paper.read(self.work / "draft.json")
        self.assertEqual(db['version'], 1)
        self.assertEqual(db['rows'][0]['zh'], '')
        self.assertFalse(db['rows'][-1]['body'])

    def test_export(self):
        original = self.main.read_bytes()
        self.change()
        dst = self.root / 'translation'
        paper.project(self.work, paper.read(self.work / "draft.json"), 'zh', dst)
        self.assertIn(r"测试 13 个例子，保留 $a+b$，见 ~\ref{sec:setup}。", (dst / "part.tex").read_text())
        self.assertEqual(original, self.main.read_bytes())

    def test_two_column_build(self):
        self.change()
        pub = paper.build(self.work)
        self.assertEqual(pub['version'], 2)
        meta = paper.read(self.work / 'v2/info.json')
        for lang in ('zh','en'):
            self.assertFalse(meta[lang]['unresolved'])
            self.assertEqual(meta[lang]['missing'],0)
            self.assertEqual(meta[lang]['pos']['p2'][0],1)
            self.assertEqual(meta[lang]['body'],1)
            self.assertTrue((self.work / f'v2/{lang}.pdf').read_bytes().startswith(b'%PDF'))
        paper.apply(self.work, [dict(id='p1', rev=0, zh='第一段。')])
        from unittest.mock import patch
        with patch.object(paper, 'typeset', side_effect=ValueError('Build failed')):
            with self.assertRaises(ValueError):
                paper.build(self.work)
        self.assertEqual(paper.current(self.work)['version'], 2)


if __name__ == '__main__':
    unittest.main()
