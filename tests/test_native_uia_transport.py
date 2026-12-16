import queue,unittest
from unittest.mock import Mock
from native_find_control import NativeFindControl,SCRIPT,valid_ready
class TransportTests(unittest.TestCase):
    def client(self,message):
        c=object.__new__(NativeFindControl);c.messages=queue.Queue();c.errors=[];c.process=Mock();c.process.poll.return_value=0;c.close=Mock()
        if message is not ...:c.messages.put(message)
        return c
    def test_ready_is_exact_json_object(self):
        self.assertEqual(self.client('{"ready":true}\n')._receive(),{'ready':True})
    def test_eof_reports_exit_and_stops(self):
        c=self.client(None)
        with self.assertRaisesRegex(RuntimeError,'UIA_EOF exit=0'):c._receive()
        c.close.assert_called_once()
    def test_timeout_reports_exit_and_stderr(self):
        c=self.client(...);c.errors=['controlled startup failure']
        with self.assertRaisesRegex(RuntimeError,'UIA_TIMEOUT exit=0 stderr=controlled startup failure'):c._receive(.001)
        c.close.assert_called_once()
    def test_malformed_reply_fails_closed(self):
        for value in ('not-json','[]','null'):
            c=self.client(value)
            with self.assertRaises(RuntimeError):c._receive()
            c.close.assert_called_once()
    def test_wrong_apartment_or_forged_readiness_rejected(self):
        for reply in ({'ready':True,'apartment':'STA'},{'ready':'true','apartment':'MTA'},{'ready':True},None):
            self.assertFalse(valid_ready(reply))
        self.assertTrue(valid_ready({'ready':True,'apartment':'MTA'}))
    def test_no_security_override_and_file_protocol(self):
        import inspect
        source=inspect.getsource(NativeFindControl.__init__)
        self.assertIn("'-Mta'",source);self.assertIn("'-File'",source);self.assertNotIn("'-Command'",source)
        self.assertNotIn('ExecutionPolicy',source);self.assertNotIn('Bypass',source)
        self.assertIn('Out.Flush()',SCRIPT)
