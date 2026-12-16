import unittest,threading,ast
from pathlib import Path
from native_window_focus import locked_frame
class FrameAtomicityTests(unittest.TestCase):
    def test_capture_and_check_share_popup_lock(self):
        lock=threading.RLock();owned=[]
        def check(label,value=None):
            self.assertTrue(lock._is_owned());owned.append(label);return value
        self.assertEqual(locked_frame(lock,lambda:check('ensure'),lambda:check('grab','frame'),lambda:check('check',False)),'frame')
        self.assertEqual(owned,['ensure','grab','check']);self.assertFalse(lock._is_owned())
    def test_reentrant_ensure_and_failed_frame_release_lock(self):
        lock=threading.RLock()
        def ensure():
            with lock:pass
        with self.assertRaises(RuntimeError):locked_frame(lock,ensure,lambda:'dirty',lambda:True)
        self.assertFalse(lock._is_owned())
    def test_actual_recorder_uses_reentrant_atomic_frame(self):
        source=(Path(__file__).parents[1]/'tools/capture_red_tips.py').read_text()
        self.assertIn('POPUP_LOCK=threading.RLock()',source)
        tree=ast.parse(source);record=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='record')
        calls=[n for n in ast.walk(record) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)]
        self.assertTrue(any(n.func.id=='locked_frame' and isinstance(n.args[0],ast.Name) and n.args[0].id=='POPUP_LOCK' for n in calls))
