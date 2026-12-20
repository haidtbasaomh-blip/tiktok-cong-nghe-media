import unittest
from unittest.mock import Mock
from native_find_control import verify_edit_foreground
class StabilityTests(unittest.TestCase):
    def test_exact_window_and_edit_required(self):
        self.assertTrue(verify_edit_foreground(10,lambda:10,lambda:True,Mock())['foreground_verified'])
    def test_transient_zero_then_exact_window(self):
        wait=Mock();get=Mock(side_effect=[0,10,10])
        self.assertEqual(verify_edit_foreground(10,get,lambda:True,wait)['attempts'],2)
        wait.assert_called_once_with(.1)
    def test_wrong_window_fails_bounded(self):
        get=Mock(return_value=11);wait=Mock()
        with self.assertRaisesRegex(RuntimeError,'observed='):verify_edit_foreground(10,get,lambda:True,wait)
        self.assertEqual(get.call_count,4);self.assertEqual(wait.call_count,3)
    def test_foreground_changes_after_edit_read(self):
        with self.assertRaises(RuntimeError):verify_edit_foreground(10,Mock(side_effect=[10,11]*4),lambda:True,Mock())
    def test_edit_focus_must_be_true_boolean(self):
        for value in (False,None,'true'):
            with self.assertRaises(RuntimeError):verify_edit_foreground(10,lambda:10,lambda:value,Mock())

class PopupOwnershipTests(unittest.TestCase):
    def test_owner_pid_class_all_required(self):
        from native_find_control import owned_find_popup
        self.assertTrue(owned_find_popup(20,10,lambda x:10,lambda x:5,lambda x:'Chrome_WidgetWin_1'))
        self.assertFalse(owned_find_popup(20,10,lambda x:11,lambda x:5,lambda x:'Chrome_WidgetWin_1'))
        self.assertFalse(owned_find_popup(20,10,lambda x:10,lambda x:x,lambda x:'Chrome_WidgetWin_1'))
        self.assertFalse(owned_find_popup(20,10,lambda x:10,lambda x:0,lambda x:'Chrome_WidgetWin_1'))
        self.assertFalse(owned_find_popup(20,10,lambda x:10,lambda x:5,lambda x:'ConsoleWindowClass'))
    def test_verified_owner_still_requires_exact_edit_focus(self):
        with self.assertRaises(RuntimeError):verify_edit_foreground(10,lambda:20,lambda:False,Mock(),owned_foreground=lambda a,e:True)
    def test_unverified_owner_cannot_pass(self):
        with self.assertRaises(RuntimeError):verify_edit_foreground(10,lambda:20,lambda:True,Mock(),owned_foreground=lambda a,e:'true')
    def test_verified_popup_with_edit_focus_and_stable_handle(self):
        self.assertTrue(verify_edit_foreground(10,lambda:20,lambda:True,Mock(),owned_foreground=lambda a,e:True)['foreground_verified'])
