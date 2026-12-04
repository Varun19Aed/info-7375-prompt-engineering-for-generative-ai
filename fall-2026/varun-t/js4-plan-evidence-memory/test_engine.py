import unittest
from engine import score,load
class Tests(unittest.TestCase):
    def s(self,t,d=''):return score(dict(title=t,description=d))
    def test_direct(self):self.assertEqual(self.s('Frontend Engineer')['score'],5)
    def test_general(self):self.assertEqual(self.s('Software Engineer','React Angular')['score'],5)
    def test_false_friend(self):self.assertFalse(self.s('Sales Manager','React quickly')['keep'])
    def test_repetition(self):self.assertEqual(self.s('Software Engineer','React '*20)['score'],4)
    def test_cap(self):self.assertEqual(self.s('Software Engineer','React Angular TypeScript JavaScript Node.js')['score'],7)
    def test_penalties(self):self.assertEqual(self.s('Senior Frontend Intern')['score'],-1)
    def test_missing(self):self.assertEqual(self.s('Software Engineer')['score'],3)
    def test_exclusive(self):self.assertEqual(self.s('Frontend Software Engineer')['score'],5)
    def test_snapshot(self):self.assertEqual(len(load()),1332)
if __name__=='__main__':unittest.main()
