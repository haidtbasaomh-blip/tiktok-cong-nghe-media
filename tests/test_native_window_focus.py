import unittest
import ast
import itertools
from pathlib import Path
from unittest.mock import Mock
from native_window_focus import focus_verified,unique_window,on_verified_window,is_runner_wsl_popup,checked_frame,verified_find_query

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
        self.api.GetForegroundWindow.side_effect=[99,99,99,123]
        self.assertEqual(self.run_focus()['attempts'],2)
        self.assertEqual(self.alt.call_count,1)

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
        self.api.IsWindow.side_effect=itertools.chain([True],itertools.repeat(False))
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

    def test_foreground_already_correct_does_not_send_alt(self):
        self.assertEqual(self.run_focus()['attempts'],0)
        self.alt.assert_not_called()
        self.api.SetForegroundWindow.assert_not_called()

    def test_popup_steals_focus_before_input(self):
        self.api.GetForegroundWindow.side_effect=[999,123]
        refocus=Mock();action=Mock()
        on_verified_window(123,self.api,refocus,action)
        refocus.assert_called_once_with(123);action.assert_called_once()

    def test_popup_not_recovered_no_keyboard_action(self):
        self.api.GetForegroundWindow.return_value=999
        action=Mock()
        with self.assertRaisesRegex(RuntimeError,'action foreground'):
            on_verified_window(123,self.api,Mock(),action)
        action.assert_not_called()

    def test_action_missing_target_no_refocus_or_keyboard(self):
        self.api.IsWindow.return_value=False
        refocus=Mock();action=Mock()
        with self.assertRaises(RuntimeError):on_verified_window(123,self.api,refocus,action)
        refocus.assert_not_called();action.assert_not_called()

class PopupAndFindTests(unittest.TestCase):
    def test_only_exact_runner_wsl_window_is_closeable(self):
        self.assertTrue(is_runner_wsl_popup(r'C:\Windows\system32\wsl.exe','ConsoleWindowClass',r'C:\Windows'))
        self.assertTrue(is_runner_wsl_popup(r'Administrator: C:\Windows\system32\wsl.exe','CASCADIA_HOSTING_WINDOW_CLASS',r'C:\Windows'))
        for title,cls in [(r'C:\Windows\system32\wsl.exe','Chrome_WidgetWin_1'),('Personal document','ConsoleWindowClass'),('Windows Terminal','CASCADIA_HOSTING_WINDOW_CLASS'),(r'D:\Other\wsl.exe','ConsoleWindowClass')]:
            self.assertFalse(is_runner_wsl_popup(title,cls,r'C:\Windows'))

    def test_contaminated_frame_is_discarded(self):
        ensure=Mock();grab=Mock(side_effect=['bad','good']);bad=Mock(side_effect=[True,False])
        self.assertEqual(checked_frame(ensure,grab,bad),'good')
        self.assertEqual(ensure.call_count,2)

    def test_repeated_popup_cannot_pass_frame(self):
        grab=Mock()
        with self.assertRaisesRegex(RuntimeError,'contaminated'):checked_frame(Mock(),grab,lambda:True)
        self.assertEqual(grab.call_count,2)

    def test_find_value_verified_and_clipboard_reset(self):
        key=Mock();write=Mock();clear=Mock()
        r=verified_find_query('SAO LUU',key,write,clear,lambda:'SAO LUU',Mock())
        self.assertTrue(r['native_edit_value_verified']);clear.assert_called_once()
        write.assert_called_once_with('SAO LUU')
        self.assertEqual(key.call_args_list[-1].args,(('ctrl','c'),))

    def test_wrong_find_value_retries_bounded(self):
        clear=Mock();read=Mock(side_effect=['wrong','SAO LUU'])
        self.assertEqual(verified_find_query('SAO LUU',Mock(),Mock(),clear,read,Mock())['attempts'],2)
        self.assertEqual(clear.call_count,2)

    def test_empty_wrong_or_page_clipboard_not_a_find_match(self):
        for value in (None,'','CHECKLIST BAO TRI SAO LUU','SAO LUUU'):
            with self.subTest(value=value),self.assertRaisesRegex(RuntimeError,'Find query value'):
                verified_find_query('SAO LUU',Mock(),Mock(),Mock(),lambda:value,Mock())

    def test_find_rejects_control_text(self):
        key=Mock()
        with self.assertRaises(ValueError):verified_find_query('x\ny',key,Mock(),Mock(),Mock(),Mock())
        key.assert_not_called()

    def test_missing_foreground_stops_search_keys(self):
        key=Mock(side_effect=RuntimeError('focus unavailable'));write=Mock()
        with self.assertRaises(RuntimeError):verified_find_query('SAO LUU',key,write,Mock(),Mock(),Mock())
        write.assert_not_called()

if __name__=='__main__':unittest.main()
