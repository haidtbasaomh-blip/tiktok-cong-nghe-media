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
