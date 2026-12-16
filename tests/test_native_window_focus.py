import unittest
import ast
from pathlib import Path
from unittest.mock import Mock
from native_window_focus import focus_verified,unique_window

class FocusTests(unittest.TestCase):
    def setUp(self):
        self.api=Mock()
        self.api.IsWindow.return_value=True
        self.api.IsWindowVisible.return_value=True
        self.api.IsIconic.return_value=False
        self.api.GetForegroundWindow.return_value=123
        self.alt=Mock();self.sleep=Mock();self.diag=Mock()

    def run_focus(self):return focus_verified(123,self.api,self.alt,self.sleep,self.diag)

    def test_verified_foreground(self):
        self.assertTrue(self.run_focus()['foreground_verified'])
        self.diag.assert_not_called()

    def test_transient_foreground_retries(self):
        self.api.GetForegroundWindow.side_effect=[99,123]
        self.assertEqual(self.run_focus()['attempts'],2)
        self.assertEqual(self.alt.call_count,2)

    def test_permanent_mismatch_still_fails(self):
        self.api.GetForegroundWindow.return_value=99
        with self.assertRaisesRegex(RuntimeError,'bounded retries'):self.run_focus()
        self.assertEqual(self.api.SetForegroundWindow.call_count,3)
        self.diag.assert_called_once()

    def test_missing_window_no_keyboard(self):
        self.api.IsWindow.return_value=False
        with self.assertRaisesRegex(RuntimeError,'missing or hidden'):self.run_focus()
        self.alt.assert_not_called();self.api.SetForegroundWindow.assert_not_called()

    def test_hidden_window_no_keyboard(self):
        self.api.IsWindowVisible.return_value=False
        with self.assertRaises(RuntimeError):self.run_focus()
        self.alt.assert_not_called()

    def test_restore_only_when_minimized(self):
        self.run_focus();self.api.ShowWindow.assert_not_called()
        self.api.IsIconic.return_value=True
        self.run_focus();self.api.ShowWindow.assert_called_once_with(123,9)

    def test_destroyed_window_cannot_be_verified(self):
        self.api.IsWindow.side_effect=[True,False,False]
        with self.assertRaises(RuntimeError):self.run_focus()

    def test_invalid_handle(self):
        for h in (None,0,-1,'123'):
            with self.subTest(h=h),self.assertRaises(ValueError):
                focus_verified(h,self.api,self.alt,self.sleep,self.diag)

    def test_selection_uses_exact_owned_token_and_browser_class(self):
        rows=[(1,'Microsoft Edge','Chrome_WidgetWin_1'),(2,'VIGLACERA-TARGET-a','Chrome_WidgetWin_1'),(3,'VIGLACERA-TARGET-a','Other')]
        self.assertEqual(unique_window(rows,'VIGLACERA-TARGET-a'),2)

    def test_ambiguous_windows_fail(self):
        with self.assertRaisesRegex(RuntimeError,'ambiguous'):
            unique_window([(1,'token','Chrome_WidgetWin_1'),(2,'token','Chrome_WidgetWin_1')],'token')

    def test_missing_token_does_not_choose_first_browser(self):
        self.assertIsNone(unique_window([(1,'Edge','Chrome_WidgetWin_1')],'target-x'))

    def test_empty_token_refused(self):
        with self.assertRaises(ValueError):unique_window([], '')

    def test_video_sequences_cannot_select_unbound_global_browser(self):
        tree=ast.parse((Path(__file__).parents[1]/'tools/capture_red_tips.py').read_text())
        loops=[n for n in ast.walk(tree) if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='video']
        self.assertEqual(len(loops),1)
        calls=[n for n in ast.walk(loops[0]) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='edge_window']
        self.assertEqual(calls,[], 'Per-video HWNDs must come from their CDP target, not global window selection')

if __name__=='__main__':unittest.main()
