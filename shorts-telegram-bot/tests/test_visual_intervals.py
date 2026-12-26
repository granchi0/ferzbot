import unittest
from src.visual_montage import overlaps, plan_options, clip_rows

def option(key,start,span,score=5):
    return {"item":{"id":key},"start":start,"span":span,"score":score}

class IntervalTests(unittest.TestCase):
    def test_json_formats(self):
        rows=[{"index":0}]
        self.assertEqual(clip_rows(rows),rows)
        self.assertEqual(clip_rows({"clips":rows}),rows)
        with self.assertRaises(ValueError):
            clip_rows("invalid")

    def test_overlap(self):
        self.assertTrue(overlaps(2,5,[(4,7)]))
        self.assertFalse(overlaps(7,9,[(4,7)]))

    def test_reuse_distinct_intervals(self):
        plan,remaining=plan_options([option("a",0,4),option("a",5,4)],4,{"a":[(0,4)]})
        self.assertAlmostEqual(remaining,0)
        self.assertEqual(plan[0][0]["start"],5)

    def test_no_duplicate_in_one_scene(self):
        plan,remaining=plan_options([option("a",0,4),option("a",1,4)],8,{})
        self.assertEqual(len(plan),1)
        self.assertAlmostEqual(remaining,4)

    def test_different_sources(self):
        plan,remaining=plan_options([option("a",0,4),option("b",0,4)],8,{})
        self.assertEqual(len(plan),2)
        self.assertAlmostEqual(remaining,0)

if __name__=="__main__":
    unittest.main()
