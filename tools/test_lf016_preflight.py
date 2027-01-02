import importlib.util, tempfile, unittest, pathlib, numpy as np
from unittest.mock import patch
from types import SimpleNamespace
spec=importlib.util.spec_from_file_location("render",pathlib.Path(__file__).with_name("render_life_lf016.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class FakeASR:
    def __init__(self, transcripts): self.transcripts=iter(transcripts)
    def transcribe(self,*args,**kwargs): return [SimpleNamespace(text=next(self.transcripts))],None
class PreflightTests(unittest.TestCase):
    def test_actual_sample_rate(self):
        class FakeVoice:
            sample_rate=24000
            def infer(self,*args,**kwargs):
                return np.ones(24000,dtype=np.float32)*.1
        s,tempo=m.voice(FakeVoice(),"test",5)
        self.assertAlmostEqual(len(s)/m.RATE,1/0.86,delta=0.08)
        self.assertEqual(tempo,1)
    def test_first_pass_preserved(self):
        s=np.ones(70000,dtype=np.float32)*.1
        with tempfile.TemporaryDirectory() as tmp,patch.object(m,"voice",return_value=(s,1.0)) as v:
            p=pathlib.Path(tmp)
            out,tempo,proof=m.select_voice(None,FakeASR(["Đang làm việc thì máy tính hiện thông báo sắp hết pin."]),5,m.SCENES[0][2],0,p)
            self.assertEqual(v.call_count,1); self.assertIs(out,s)
            self.assertTrue(proof[0]["pass"]); self.assertTrue((p/"cue-1-1.wav").exists())
            self.assertFalse((p/"cue-1-2.wav").exists())
    def test_retry_once_then_hold(self):
        s=np.ones(70000,dtype=np.float32)*.1
        with tempfile.TemporaryDirectory() as tmp,patch.object(m,"voice",return_value=(s,1.0)) as v:
            with self.assertRaisesRegex(ValueError,"VOICE_PREFLIGHT_HOLD_CUE_1"):
                m.select_voice(None,FakeASR(["không đúng","không đúng"]),5,m.SCENES[0][2],0,pathlib.Path(tmp))
            self.assertEqual(v.call_count,2)
    def test_only_passed_second_returned(self):
        s=np.ones(70000,dtype=np.float32)*.1;t=np.ones(71000,dtype=np.float32)*.2
        with tempfile.TemporaryDirectory() as tmp,patch.object(m,"voice",side_effect=[(s,1.0),(t,1.0)]) as v:
            chosen,tempo,proof=m.select_voice(None,FakeASR(["không đúng","Đang làm việc thì máy tính hiện thông báo sắp hết pin."]),5,m.SCENES[0][2],0,pathlib.Path(tmp))
            self.assertIs(chosen,t);self.assertEqual(v.call_count,2);self.assertFalse(proof[0]["pass"]);self.assertTrue(proof[1]["pass"])
if __name__=="__main__": unittest.main()

