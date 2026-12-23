"""Exercise the optional translator without sending any text to a model."""
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/bilingual-paper/scripts'))
import alignment
import paper


class SyncTest(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id='p1', rev=3, need='en', zh='总计 24 次。', en='We tried 23 times.', tokens=[])]
        self.changes=[]
        def save(batch):
            self.changes.extend(batch)
            if batch[0]['rev']!=self.rows[0]['rev']:
                raise ValueError('Changed')
            return {'rows':[{'rev':4}]}
        self.jobs=alignment.Sync(lambda:dict(rows=self.rows),save,paper.numbers)

    def check(self,text):
        with patch.object(alignment,'translate',return_value=text):
            self.jobs.process([dict(self.rows[0])],0,'en')
        return self.jobs.status()['p1']

    def test_save(self):
        self.assertEqual(self.check('We tried 24 times.')['status'],'done')
        self.assertEqual(self.changes,[dict(id='p1',rev=3,sync=True,en='We tried 24 times.')])

    def test_mismatch(self):
        self.assertEqual(self.check('We tried 25 times.')['status'],'suggestion')
        self.assertFalse(self.changes)

    def test_stale(self):
        before=[dict(self.rows[0])]
        self.rows[0]['rev']+=1
        with patch.object(alignment,'translate',return_value='A total of 24.'):
            self.jobs.process(before,0,'en')
        self.assertEqual(self.jobs.status()['p1']['status'],'suggestion')
        self.assertEqual(self.rows[0]['en'],'We tried 23 times.')

    def test_two_edits(self):
        self.rows[0]['need']='both'
        self.assertEqual(self.check('A total of 24.')['status'],'suggestion')
        self.assertFalse(self.changes)

    def test_missing_markup(self):
        self.rows[0]['tokens']=[r'\cite{example}']
        self.assertEqual(self.check('A total of 24.')['status'],'error')
        self.assertFalse(self.changes)
