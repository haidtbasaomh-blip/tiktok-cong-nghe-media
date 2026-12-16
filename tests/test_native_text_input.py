import ctypes
import unittest
from unittest.mock import Mock
from native_text_input import INPUT, unicode_events, replace_events, send_checked
class NativeInputTests(unittest.TestCase):
    def test_windows_abi_layout(self):
        self.assertEqual(ctypes.sizeof(INPUT),40 if ctypes.sizeof(ctypes.c_void_p)==8 else 28)
        self.assertEqual(INPUT.data.offset,8 if ctypes.sizeof(ctypes.c_void_p)==8 else 4)
    def test_exact_query_down_up_pairs(self):
        events=unicode_events('SAO LUU')
        self.assertEqual(len(events),14)
        for i,ch in enumerate('SAO LUU'):
            for off,flags in ((0,4),(1,6)):
                e=events[2*i+off];self.assertEqual((e.type,e.data.ki.wVk,e.data.ki.wScan,e.data.ki.dwFlags),(1,0,ord(ch),flags))
    def test_clear_and_type_are_one_native_sequence(self):
        e=replace_events('X')
        self.assertEqual(len(e),6)
        self.assertEqual([(x.data.ki.wVk,x.data.ki.dwFlags) for x in e[:4]],[(17,0),(65,0),(65,2),(17,2)])
        self.assertEqual(e[4].data.ki.wScan,ord('X'))
    def test_partial_or_zero_insertion_fails(self):
        for count in (0,1,17):
            with self.assertRaisesRegex(RuntimeError,'INCOMPLETE'):send_checked('SAO LUU',Mock(return_value=count))
    def test_acceptance_is_not_value_verification(self):
        self.assertNotIn('native_edit_value_verified',send_checked('X',Mock(return_value=6)))
    def test_non_tutorial_payload_refused(self):
        for text in ('','x\ny','x'*41,'Tiếng Việt',None):
            send=Mock()
            with self.assertRaises(ValueError):send_checked(text,send)
            send.assert_not_called()
