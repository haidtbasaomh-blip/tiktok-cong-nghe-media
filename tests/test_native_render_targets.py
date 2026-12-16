import unittest
from render_red_tips import target_for_frame,PINNED_FIND_CAPTURE_SHA
class TargetTests(unittest.TestCase):
    def test_enter_marks_next_arrow_not_close(self):
        r=target_for_frame(PINNED_FIND_CAPTURE_SHA,'find',3,(550,55,1020,155))
        self.assertTrue(r[0]<=717<=r[2]);self.assertLess(r[2],789)
    def test_shift_enter_marks_previous_arrow(self):
        r=target_for_frame(PINNED_FIND_CAPTURE_SHA,'find',4,(550,55,1020,155))
        self.assertTrue(r[0]<=680<=r[2]);self.assertLess(r[2],717)
    def test_query_marks_actual_edit(self):
        r=target_for_frame(PINNED_FIND_CAPTURE_SHA,'find',2,(550,55,1020,155))
        self.assertTrue(r[0]<=507 and r[2]>=622);self.assertLess(r[2],680)
    def test_other_capture_not_assumed_same_geometry(self):
        r=(1,2,3,4);self.assertEqual(target_for_frame('different','find',3,r),r)
    def test_other_kinds_unchanged(self):
        r=(1,2,3,4)
        for kind in ['snap','restore']:self.assertEqual(target_for_frame(PINNED_FIND_CAPTURE_SHA,kind,3,r),r)
    def test_non_find_scenes_unchanged(self):
        r=(1,2,3,4)
        for scene in [0,6]:self.assertEqual(target_for_frame(PINNED_FIND_CAPTURE_SHA,'find',scene,r),r)
