import unittest
from unittest.mock import Mock
from native_window_focus import checked_frame,locked_frame
import threading

class FrameDiagnostics(unittest.TestCase):
    def test_visual_failure_classified_and_never_returned(self):
        diagnostic=Mock();settle=Mock();grab=Mock(side_effect=['bad','good'])
        result=checked_frame(Mock(),grab,lambda:False,frame_valid=lambda f:f=='good',diagnostic=diagnostic,settle=settle)
        self.assertEqual(result,'good')
        self.assertEqual(diagnostic.call_args.args[0]['reason'],'visual_guard')
        self.assertFalse(diagnostic.call_args.args[0]['frame_accepted'])
        settle.assert_called_once_with(.15)

    def test_focus_failure_does_not_claim_pixel_validation(self):
        validate=Mock(return_value=True);diag=Mock()
        with self.assertRaises(RuntimeError):
            checked_frame(Mock(),Mock(),lambda:True,frame_valid=validate,diagnostic=diag)
        validate.assert_not_called()
        self.assertEqual([c.args[0]['reason'] for c in diag.call_args_list],['popup_or_focus']*2)

    def test_two_visual_failures_still_fail_closed(self):
        grab=Mock();settle=Mock()
        with self.assertRaises(RuntimeError):
            checked_frame(Mock(),grab,lambda:False,frame_valid=lambda f:False,settle=settle)
        self.assertEqual(grab.call_count,2);settle.assert_called_once()

    def test_success_no_diagnostic_or_wait(self):
        diag=Mock();settle=Mock()
        self.assertEqual(checked_frame(Mock(),lambda:'clean',lambda:False,diagnostic=diag,settle=settle),'clean')
        diag.assert_not_called();settle.assert_not_called()

    def test_invalid_bound_does_not_capture(self):
        for n in [0,3,True,1.5]:
            grab=Mock()
            with self.assertRaises(ValueError):checked_frame(Mock(),grab,lambda:False,attempts=n)
            grab.assert_not_called()

    def test_ensure_failure_propagates_without_capture(self):
        grab=Mock()
        with self.assertRaisesRegex(RuntimeError,'focus missing'):
            checked_frame(Mock(side_effect=RuntimeError('focus missing')),grab,lambda:False)
        grab.assert_not_called()

    def test_locked_capture_forwards_diagnostics(self):
        diag=Mock()
        with self.assertRaises(RuntimeError):
            locked_frame(threading.RLock(),Mock(),Mock(),lambda:False,frame_valid=lambda f:None,diagnostic=diag)
        self.assertEqual(diag.call_count,2)

if __name__=='__main__':unittest.main()
