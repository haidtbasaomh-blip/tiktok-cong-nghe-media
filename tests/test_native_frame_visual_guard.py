import unittest,ast
from pathlib import Path
from PIL import Image
from native_window_focus import controlled_light_frame,checked_frame
class RealFrameRegressionTests(unittest.TestCase):
    def fixture(self,name):return Image.open(Path(__file__).parent/'fixtures'/name).convert('RGB')
    def test_real_wsl_overlay_is_rejected(self):
        self.assertFalse(controlled_light_frame(self.fixture('native-wsl-overlay.jpg')))
    def test_real_clean_snap_is_accepted(self):
        self.assertTrue(controlled_light_frame(self.fixture('native-clean-snap.jpg')))
    def test_rejected_frame_is_discarded_before_next_clean_frame(self):
        dirty=self.fixture('native-wsl-overlay.jpg');clean=self.fixture('native-clean-snap.jpg');frames=iter([dirty,clean])
        self.assertIs(checked_frame(lambda:None,lambda:next(frames),lambda:False,frame_valid=controlled_light_frame),clean)
    def test_truthy_guard_cannot_approve_frame(self):
        with self.assertRaises(RuntimeError):checked_frame(lambda:None,lambda:'frame',lambda:False,frame_valid=lambda f:'true')
    def test_actual_recorder_uses_image_guard(self):
        source=(Path(__file__).parents[1]/'tools/capture_red_tips.py').read_text();tree=ast.parse(source)
        record=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='record')
        calls=[n for n in ast.walk(record) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='locked_frame']
        self.assertTrue(any(any(k.arg=='frame_valid' and isinstance(k.value,ast.Name) and k.value.id=='controlled_light_frame' for k in n.keywords) for n in calls))
