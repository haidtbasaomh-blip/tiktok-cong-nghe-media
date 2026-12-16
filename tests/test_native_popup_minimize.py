import unittest
from unittest.mock import Mock
from native_window_focus import minimize_verified_popups
class MinimizeTests(unittest.TestCase):
    title=r'C:\Windows\system32\wsl.exe'
    def test_only_exact_known_window_minimized(self):
        api=Mock();api.IsIconic.side_effect=[False,True]
        seen=set()
        self.assertEqual(minimize_verified_popups([(9,self.title,'CASCADIA_HOSTING_WINDOW_CLASS')],api,r'C:\Windows',seen),[9])
        api.ShowWindow.assert_called_once_with(9,6);self.assertEqual(seen,{9})
    def test_unrelated_terminal_and_spoofed_title_untouched(self):
        api=Mock()
        self.assertEqual(minimize_verified_popups([(1,self.title,'Other'),(2,self.title+' dangerous','ConsoleWindowClass'),(3,'PowerShell','ConsoleWindowClass')],api,r'C:\Windows',set()),[])
        api.ShowWindow.assert_not_called()
    def test_already_minimized_not_touched(self):
        api=Mock();api.IsIconic.return_value=True
        self.assertEqual(minimize_verified_popups([(1,self.title,'ConsoleWindowClass')],api,r'C:\Windows',set()),[])
        api.ShowWindow.assert_not_called()
    def test_failed_minimize_blocks_capture(self):
        api=Mock();api.IsIconic.return_value=False;seen=set()
        with self.assertRaisesRegex(RuntimeError,'not verified'):minimize_verified_popups([(1,self.title,'ConsoleWindowClass')],api,r'C:\Windows',seen)
        self.assertFalse(seen)
    def test_identity_limit_not_raised(self):
        api=Mock();api.IsIconic.return_value=False
        with self.assertRaisesRegex(RuntimeError,'identity limit'):minimize_verified_popups([(6,self.title,'ConsoleWindowClass')],api,r'C:\Windows',set(range(1,6)))
        api.ShowWindow.assert_not_called()
    def test_same_window_reappears_not_new_identity(self):
        api=Mock();api.IsIconic.side_effect=[False,True];seen={1}
        self.assertEqual(minimize_verified_popups([(1,self.title,'ConsoleWindowClass')],api,r'C:\Windows',seen),[])
        self.assertEqual(seen,{1});api.ShowWindow.assert_called_once_with(1,6)
