import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave

from core import Archive, Invalid, segments_from


def row(start, end, text='words', **extra):
    return {'text': text, 'offsets': {'from': start, 'to': end}, **extra}


class SourceTimeline(unittest.TestCase):
    def test_exact_milliseconds_gaps_overlap_and_ignored_tokens(self):
        result = {'transcription': [
            row(0, 0, '  '),
            row(187, 1234, ' one ', timestamps={'from':'00:00:00,187', 'to':'00:00:01,234'}),
            row(1200, 1500, 'two', tokens=[{'offsets': {'from': 999000, 'to': 999999}}]),
            row(60667, 61000, 'three', timestamps={'from':'00:01:00,667','to':'00:01:01,000'}),
        ]}
        self.assertEqual(segments_from(result, 61000), [
            (1,187,1234,'one','one'), (2,1200,1500,'two','two'), (3,60667,61000,'three','three')])
        self.assertEqual(segments_from({'transcription':[]},1000), [])

    def test_reject_inconsistent_or_unanchorable_results_as_a_whole(self):
        for bad in [None, 4, {}, {'transcription':{}}, {'transcription':[None]},
                    *({'transcription':[row(30,80),r]} for r in [
                        row(20,90), row(-1,1), row(90,501), row(600,650), row(100,90),
                        row(101,101), row(True,400), row(70,111.0), row('100',200),
                        row(100,110,text=None), row(100,110,text={}),
                        {'text':'oops','offsets':None}, {'text':'oops','tokens':[]},
                        row(100,110,timestamps={'from':'00:00:00,100','to':'00:00:00,120'}),
                        row(100,110,timestamps=None)])]:
            with self.subTest(result=bad), self.assertRaises(Invalid):
                segments_from(bad,500)

    def test_bad_run_keeps_original_atomic_and_retry_uses_its_own_file(self):
        with TemporaryDirectory() as folder:
            root=Path(folder); arc=Archive(root); wav=root/'source.wav'
            with wave.open(str(wav),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','not compressed'))
                w.writeframes(bytes(16000))
            original=wav.read_bytes()
            mid=arc.create(wav,'Review','example.wav','en')
            runs=iter([[row(0,250,'first'),row(2000,5000)],None,[row(20,120,'recovered')]])
            def invoke(args, **kwargs):
                output=Path(args[args.index('-of')+1]+'.json')
                emitted=next(runs)
                if emitted is not None:
                    output.write_text(json.dumps({'transcription':emitted}),'utf-8')
                return SimpleNamespace(returncode=0)
            with patch('core.ENGINE',arc.path(mid)), patch('core.MODEL',arc.path(mid)), patch('core.subprocess.run',invoke):
                arc.transcribe(mid)
                detail=arc.detail(mid)
                self.assertEqual(detail['status'],'error')
                self.assertIn('Nenhuma fala foi salva.',detail['notice'])
                self.assertEqual(detail['phrases'],[])
                self.assertEqual(arc.path(mid).read_bytes(),original)
                with self.assertRaises(Invalid):
                    arc.export(mid)
                old=root/(mid+'.asr.json')
                old.write_text(json.dumps({'transcription':[row(0,400,'stale')]}),'utf-8')
                arc.retry(mid);arc.transcribe(mid)
                self.assertEqual(arc.detail(mid)['status'],'error')
                self.assertEqual(arc.detail(mid)['phrases'],[])
                arc.retry(mid);arc.transcribe(mid)
                self.assertEqual(arc.detail(mid)['status'],'ready')
                self.assertEqual([r['text'] for r in arc.detail(mid)['phrases']],['recovered'])
