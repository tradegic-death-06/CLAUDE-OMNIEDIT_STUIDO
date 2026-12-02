import unittest
from scripts.progression_engine import analyze_progression

class ProgressionTests(unittest.TestCase):
    def test_building_shape_and_peak(self):
        beats=[{"id":"a","emotions":["calm"],"intensity":1,"start_seconds":0,"end_seconds":1},
               {"id":"b","emotions":["tension"],"intensity":4,"start_seconds":1,"end_seconds":2},
               {"id":"c","emotions":["anger"],"intensity":8,"start_seconds":2,"end_seconds":3}]
        result=analyze_progression(beats,[{"intensity_delta":3},{"intensity_delta":4}])
        self.assertEqual(result["sequence_shape"],"predominantly_building")
        self.assertEqual(result["annotated_peak_beats"],["c"])
    def test_fluctuating_shape(self):
        beats=[{"id":str(i),"emotions":["x"],"intensity":v,"start_seconds":i,"end_seconds":i+1} for i,v in enumerate((2,8,3))]
        result=analyze_progression(beats,[{"intensity_delta":6},{"intensity_delta":-5}])
        self.assertEqual(result["sequence_shape"],"fluctuating")
    def test_single_beat(self):
        beat={"id":"x","emotions":["calm"],"intensity":1,"start_seconds":0,"end_seconds":1}
        self.assertEqual(analyze_progression([beat],[])["sequence_shape"],"single_beat")

if __name__=="__main__": unittest.main()
