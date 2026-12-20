import unittest
from unittest.mock import Mock
from native_find_control import verify_find_edit,NativeFindControl

class FindEditTests(unittest.TestCase):
    def test_real_edit_value_required(self):
        key=Mock();write=Mock()
        result=verify_find_edit('SAO LUU',key,write,lambda:True,lambda:'SAO LUU',Mock())
        self.assertTrue(result['native_edit_value_verified'])
        write.assert_called_once_with('SAO LUU')

    def test_wrong_edit_focus_blocks_typing(self):
        write=Mock()
        with self.assertRaisesRegex(RuntimeError,'FOCUS_NOT_VERIFIED'):verify_find_edit('SAO LUU',Mock(),write,lambda:False,lambda:'SAO LUU',Mock())
        write.assert_not_called()

    def test_truthy_focus_claim_is_not_boolean_evidence(self):
        with self.assertRaises(RuntimeError):verify_find_edit('SAO LUU',Mock(),Mock(),lambda:'true',lambda:'SAO LUU',Mock())

    def test_empty_or_wrong_value_cannot_pass(self):
        for text in ('','SAO LUUU',None):
            read=Mock(return_value=text)
            with self.subTest(text=text),self.assertRaises(RuntimeError):verify_find_edit('SAO LUU',Mock(),Mock(),lambda:True,read,Mock())
            self.assertEqual(read.call_count,2)

    def test_bounded_reopen_after_lost_edit_focus(self):
        read=Mock(side_effect=['','SAO LUU'])
        self.assertEqual(verify_find_edit('SAO LUU',Mock(),Mock(),lambda:True,read,Mock())['attempts'],2)

    def test_invalid_query_no_keys(self):
        key=Mock()
        with self.assertRaises(ValueError):verify_find_edit('x\ny',key,Mock(),Mock(),Mock(),Mock())
        key.assert_not_called()

    def test_control_query_cannot_request_arbitrary_action(self):
        client=object.__new__(NativeFindControl)
        for action in ('write','execute','close'):
            with self.assertRaises(ValueError):client.query(123,action)

if __name__=='__main__':unittest.main()
