"""Codex process integration without model calls or user credentials."""
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/bilingual-paper/scripts'))
import alignment


class ProgressTest(unittest.TestCase):
    def test_reports_only_lifecycle_events(self):
        log = io.BytesIO(b'\n'.join([
            b'{"type":"thread.started","id":"private thread"}',
            b'not a JSON event',
            b'{"type":"turn.started"}',
            b'{"type":"item.completed","item":{"type":"reasoning","text":"private data"}}',
            b'{"type":"error","message":"private diagnostic"}',
            b'{"type":"turn.completed"}',
        ]))
        phases = []
        alignment.report_progress(log, phases.append)
        self.assertEqual(len(set(phases)), 3)
        self.assertNotIn('private', ''.join(phases))

    def test_isolated_chat(self):
        roots = []
        snapshots = []
        item = dict(id='p1',rev=0,heading='Aim',en='Can a cat write?',zh='猫会写字吗？',
                    tokens=[],need='ok')
        jobs = alignment.Sync(lambda:dict(rows=[item]),None,None,None)
        def run(cmd, **kwargs):
            root = Path(kwargs['env']['CODEX_SQLITE_HOME'])
            roots.append(root)
            self.assertEqual(root,kwargs['cwd'])
            self.assertTrue((root/'schema.json').exists())
            self.assertIn('--ephemeral',cmd)
            self.assertIn('--ignore-user-config',cmd)
            self.assertIn('--json',cmd)
            kwargs['stdout'].write(b'{"type":"turn.started"}\n')
            (root/'result.json').write_text(json.dumps(dict(answer='Good question.',zh='',en='')))
            return alignment.subprocess.CompletedProcess(cmd,0)
        def observe(stream,progress):
            def collect(phase):
                snapshots.append(jobs.conversation('p1'))
                progress(phase)
                snapshots.append(jobs.conversation('p1'))
            original(stream,collect)
        original = alignment.report_progress
        with patch.object(alignment.shutil,'which',return_value='codex'), \
             patch.object(alignment.subprocess,'run',side_effect=run), \
             patch.object(alignment,'report_progress',side_effect=observe):
            turn = dict(seq=1,rev=0,message='Which cat?',quote='')
            jobs.threads['p1'] = dict(seq=1,busy=True,turns=[turn])
            jobs.respond([item],0,[],turn,1)
        self.assertFalse(roots[0].exists())
        self.assertNotIn('progress',snapshots[0])
        self.assertTrue(snapshots[1]['progress'])
        self.assertEqual(snapshots[1]['seq'],1)
        self.assertNotIn('progress',jobs.conversation('p1'))
        self.assertEqual(jobs.conversation('p1')['turns'][0]['answer'],'Good question.')

    def test_model_and_effort(self):
        with patch.object(alignment,'model_catalog',return_value={'demo-model':['low','medium']}):
            item=dict(id='p1',rev=0,heading='Aim',en='A cat.',zh='猫。',tokens=[],need='ok')
            jobs=alignment.Sync(lambda:dict(rows=[item]),None,None,None)
        body=dict(id='p1',rev=0,seq=0,message='Why?',model='demo-model',effort='medium')
        for invalid in (dict(model='unknown'),dict(effort='xhigh'),dict(model='--help')):
            with self.assertRaises(ValueError):
                jobs.chat(dict(body,**invalid))

        def fake(cmd,root,prompt,progress):
            self.assertEqual(cmd[cmd.index('--model')+1],'demo-model')
            self.assertIn('model_reasoning_effort="medium"',cmd)
            (root/'result.json').write_text(json.dumps(dict(answer='OK',zh='',en='')))
            return alignment.subprocess.CompletedProcess(cmd,0)
        with patch.object(alignment.threading.Thread,'start',lambda t:t.run()), \
             patch.object(alignment.shutil,'which',return_value='codex'), \
             patch.object(alignment,'run_codex',side_effect=fake):
            jobs.chat(body)
        turn=jobs.conversation('p1')['turns'][-1]
        self.assertEqual(turn['answer'],'OK')
        self.assertEqual(turn['model'],'demo-model')
        self.assertEqual(turn['effort'],'medium')
        self.assertGreaterEqual(turn['seconds'],0)
