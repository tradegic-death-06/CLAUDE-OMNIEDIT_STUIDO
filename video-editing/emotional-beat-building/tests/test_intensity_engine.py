import unittest
from scripts.intensity_engine import analyze_intensity

class IntensityTests(unittest.TestCase):
    def test_duration_weighted_mean_and_peak(self):
        beats=[{"id":"a","duration_seconds":2,"intensity":2,"start_seconds":0,"end_seconds":2},
               {"id":"b","duration_seconds":1,"intensity":8,"start_seconds":2,"end_seconds":3}]
        result=analyze_intensity(beats,3)
        self.assertEqual(result["duration_weighted_mean"],4.0)
        self.assertEqual(result["peak_beats"],["b"])
        self.assertEqual(result["annotation_coverage_ratio"],1.0)
    def test_gap_is_excluded_from_weighted_mean_and_reported(self):
        beats=[{"id":"a","duration_seconds":1,"intensity":8,"start_seconds":0,"end_seconds":1},
               {"id":"b","duration_seconds":1,"intensity":2,"start_seconds":3,"end_seconds":4}]
        result=analyze_intensity(beats,4)
        self.assertEqual(result["duration_weighted_mean"],5.0)
        self.assertEqual(result["annotation_coverage_ratio"],0.5)
        self.assertEqual(result["unannotated_duration_seconds"],2.0)
    def test_intensity_slope(self):
        beats=[{"id":"a","duration_seconds":1,"intensity":2,"start_seconds":0,"end_seconds":1},
               {"id":"b","duration_seconds":1,"intensity":8,"start_seconds":2,"end_seconds":3}]
        self.assertEqual(analyze_intensity(beats)["changes"][0]["intensity_change_per_second"],4.0)
    def test_flat_curve(self):
        beats=[{"id":"a","duration_seconds":1,"intensity":3,"start_seconds":0,"end_seconds":1}]
        self.assertEqual(analyze_intensity(beats)["changes"],[])

if __name__=="__main__": unittest.main()
