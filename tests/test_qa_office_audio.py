"""No ASR model, network, publisher or real video needed for identity regressions."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('office_audio',Path(__file__).resolve().parents[1]/'tools/qa_office_audio.py')
qa=importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)

class ExportNarrationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.path=self.root/'MX101_ANHKHOI_DO.mp4';self.path.write_bytes(b'fake unit-test export, not playable')
        self.meta={'video_id':'MX101','video_sha256':hashlib.sha256(self.path.read_bytes()).hexdigest(),
                   'pacing':[{'line':'Corrected narration from the export.'}]}
        self.save()
    def save(self):
        (self.root/'MX101.json').write_text(json.dumps(self.meta))
    def test_corrected_export_does_not_use_old_series_narration(self):
        (self.root/'series').mkdir()
        (self.root/'series/office_anh_khoi_20261213.json').write_text('{"videos":[{"id":"MX101","scenes":[[0,0,0,"stale old narration"]]}]}')
        _,digest,text=qa.exact_input(self.root,'MX101')
        self.assertEqual(text,'Corrected narration from the export.')
        self.assertEqual(digest,self.meta['video_sha256'])
    def test_changed_video_requires_fresh_metadata(self):
        self.path.write_bytes(b'changed export')
        with self.assertRaisesRegex(ValueError,'HASH_MISMATCH'):qa.exact_input(self.root,'MX101')
    def test_wrong_id_rejected(self):
        self.meta['video_id']='MX102';self.save()
        with self.assertRaisesRegex(ValueError,'HASH_MISMATCH'):qa.exact_input(self.root,'MX101')
    def test_missing_metadata_never_falls_back_to_series(self):
        (self.root/'MX101.json').unlink()
        with self.assertRaises(FileNotFoundError):qa.exact_input(self.root,'MX101')
    def test_empty_or_invalid_narration_rejected(self):
        for bad in [None,[],[{'line':''}],[{'line':123}],['wrong']]:
            with self.subTest(bad=bad):
                self.meta['pacing']=bad;self.save()
                with self.assertRaisesRegex(ValueError,'NARRATION_MISSING'):qa.exact_input(self.root,'MX101')
    def test_unexpected_id_cannot_choose_another_path(self):
        with self.assertRaisesRegex(ValueError,'UNSUPPORTED_OFFICE_ID'):qa.exact_input(self.root,'../MX101')

class NumericDiagnosticTests(unittest.TestCase):
    expected='Chọn ô B năm, từ B hai đến B bốn. Một trăm hai mươi cộng một trăm tám mươi cộng một trăm bằng bốn trăm. Nếu B ba là chữ, tổng hai trăm hai mươi.'
    actual='Chọn OB5, từ B2 đến B4. 120 cộng 180 cộng 100 bằng 400. Nếu B3 là chữ, tổng 220.'
    def test_digit_and_spoken_forms_equivalent_but_never_approval(self):
        raw,d=qa.comparison(self.expected,self.actual)
        self.assertLess(raw,.94)
        self.assertEqual(d['similarity'],1.0)
        self.assertTrue(d['facts_match'])
        self.assertFalse(d['publication_approved'])
    def test_wrong_total_is_not_hidden_by_normalization(self):
        _,d=qa.comparison(self.expected,self.actual.replace('400','500'))
        self.assertFalse(d['facts_match'])
    def test_wrong_range_or_cell_is_not_hidden(self):
        for old,new in [('B2','B3'),('B4','B6'),('OB5','OB6'),('B3','B2')]:
            with self.subTest(new=new):
                _,d=qa.comparison(self.expected,self.actual.replace(old,new))
                self.assertFalse(d['facts_match'])
    def test_wrong_operand_is_not_hidden(self):
        _,d=qa.comparison(self.expected,self.actual.replace('180','190'))
        self.assertFalse(d['facts_match'])
    def test_reordered_values_stay_different(self):
        _,d=qa.comparison(self.expected,self.actual.replace('120 cộng 180','180 cộng 120'))
        self.assertFalse(d['facts_match'])
    def test_unhandled_large_number_keeps_digits(self):
        self.assertIn('1000',qa.numeric_surface('1000'))
        with self.assertRaises(ValueError):qa.number_words(1000)

if __name__=='__main__':unittest.main()
