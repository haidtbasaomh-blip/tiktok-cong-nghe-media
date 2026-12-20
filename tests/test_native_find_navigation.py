import unittest
from unittest.mock import Mock
from native_find_control import perform_find_key
class FindNavigationTests(unittest.TestCase):
    def test_valid_navigation_focus_then_send(self):
        order=[]
        result=perform_find_key(('enter',),lambda:order.append('focus') or True,lambda:order.append('verify') or {'foreground_verified':True,'edit_focus_verified':True},lambda keys:order.append(('send',keys)),Mock())
        self.assertEqual(order,['focus','verify',('send',('enter',))]);self.assertTrue(result['foreground_verified'])
    def test_all_supported_keys_preserved(self):
        for keys in (('enter',),('shift','enter'),('escape',)):
            send=Mock();perform_find_key(keys,lambda:True,lambda:{'foreground_verified':True,'edit_focus_verified':True},send,Mock());send.assert_called_once_with(keys)
    def test_unknown_key_no_focus_or_input(self):
        focus=Mock();send=Mock()
        with self.assertRaises(ValueError):perform_find_key(('ctrl','w'),focus,Mock(),send,Mock())
        focus.assert_not_called();send.assert_not_called()
    def test_missing_edit_focus_blocks_input(self):
        for value in (False,None,'true'):
            send=Mock()
            with self.assertRaises(RuntimeError):perform_find_key(('enter',),lambda:value,Mock(),send,Mock())
            send.assert_not_called()
    def test_failed_foreground_proof_blocks_input(self):
        for proof in ({'foreground_verified':False,'edit_focus_verified':True},{'foreground_verified':True,'edit_focus_verified':False},{'foreground_verified':'true','edit_focus_verified':True},{}):
            send=Mock()
            with self.assertRaises(RuntimeError):perform_find_key(('enter',),lambda:True,lambda:proof,send,Mock())
            send.assert_not_called()
    def test_foreground_verifier_error_blocks_input(self):
        send=Mock()
        with self.assertRaises(RuntimeError):perform_find_key(('enter',),lambda:True,Mock(side_effect=RuntimeError('wrong owner')),send,Mock())
        send.assert_not_called()
