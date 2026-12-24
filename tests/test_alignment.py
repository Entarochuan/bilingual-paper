"""Exercise the optional translator and paragraph conversations without sending any text to a model."""
import json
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
        self.jobs=alignment.Sync(lambda:dict(rows=self.rows),save,paper.numbers,paper.validate_text)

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


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id='p1',rev=1,heading='Result',en='We ran 24 trials.',zh='我们做了 24 次试验。',
                        tokens=[],need='ok',file='private.tex',original='unrelated original'),
                   dict(id='p2',rev=0,heading='Discussion',en='See ⟦1⟧.',zh='见 ⟦1⟧。',
                        tokens=['secret-citation'],need='ok')]
        self.changes=[]
        self.jobs=alignment.Sync(lambda:dict(rows=self.rows),self.changes.extend,paper.numbers,paper.validate_text)
        self.body=dict(id='p1',rev=1,seq=0,quote='24',message='这句怎么理解？')

    def submit(self, body, answer, zh='', en=''):
        # Run the worker inline to make each transition deterministic.
        with patch.object(alignment.threading.Thread,'start',lambda t:t.run()), \
             patch.object(alignment,'complete',return_value=dict(answer=answer,zh=zh,en=en)) as call:
            self.jobs.chat(body)
        self.assertFalse(self.jobs.chat_status()[body['id']]['busy'])
        self.assertEqual(self.changes,[])
        return json.loads(call.call_args.args[0].split('\n',1)[1])

    def test_discuss_follow_up_and_clear(self):
        prompt=self.submit(self.body,'两个方向')
        self.assertEqual(prompt['selected_quote'],'24')
        self.assertNotIn('private.tex',str(prompt))
        self.assertNotIn('secret-citation',str(prompt))
        self.assertEqual(self.jobs.conversation('p1')['turns'][0]['proposal'],{})
        prompt=self.submit(dict(self.body,seq=2,message='按第二种改'), '改得短一些', en='We ran 24 tests.')
        self.assertEqual(prompt['history'][0]['answer'],'两个方向')
        result=self.jobs.conversation('p1')['turns'][-1]
        self.assertEqual(result['proposal'],{'en':'We ran 24 tests.'})
        self.assertFalse(result['numbersChanged'])
        self.assertEqual(result['rev'],1)
        self.assertEqual(self.jobs.conversation('p2')['turns'],[])
        self.assertNotIn('turns',self.jobs.chat_status()['p1'])
        with self.assertRaises(ValueError):
            self.jobs.chat(self.body,clear=True)
        self.jobs.chat(dict(self.body,seq=4),clear=True)
        self.assertEqual(self.jobs.conversation('p1')['turns'],[])

    def test_numbers_and_markers(self):
        self.submit(self.body,'建议',en='We ran 23 trials.')
        self.assertTrue(self.jobs.conversation('p1')['turns'][0]['numbersChanged'])
        self.submit(dict(id='p2',rev=0,seq=0,message='精简'), '建议',en='See table.')
        self.assertIn('error',self.jobs.conversation('p2')['turns'][0])

    def test_stale_or_busy(self):
        for edit in (dict(id='p3'),dict(rev=0),dict(message=' '),dict(quote='not selected'),dict(seq=1)):
            with self.assertRaises(ValueError):
                self.jobs.chat(dict(self.body,**edit))
        with patch.object(alignment.threading.Thread,'start'):
            self.jobs.chat(self.body)
            with self.assertRaises(ValueError):
                self.jobs.start(dict(id='p1',rev=1,lang='en'))
            with self.assertRaises(ValueError):
                self.jobs.chat(dict(self.body,seq=1))
        self.assertTrue(self.jobs.chat_status()['p1']['busy'])
        self.assertEqual(self.changes,[])
