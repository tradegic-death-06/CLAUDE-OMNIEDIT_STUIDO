import unittest
from scripts.intensity_engine import analyze_intensity

class IntensityTests(unittest.TestCase):
    def test_duration_weighted_mean_and_peak(self):
        beats = [
            {"id":"a","duration_seconds":2,"intensity":2},
            {"id":"b","duration_seconds":1,"intensity":8}
        ]
        result = analyze_intensity(beats)
        self.assertEqual(result["duration_weighted_mean"], 4.0)
        self.assertEqual(result["peak_beats"], ["b"])

    def test_flat_curve(self):
        beats = [{"id":"a","duration_seconds":1,"intensity":3}]
        self.assertEqual(analyze_intensity(beats)["changes"], [])

if __name__ == "__main__": unittest.main()
