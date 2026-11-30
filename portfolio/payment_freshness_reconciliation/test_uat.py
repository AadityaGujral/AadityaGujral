import json
import unittest
from run import ROOT, execute, generate


class AcceptanceTests(unittest.TestCase):
    def status(self, source, target, cut=24):
        return execute(source,target,[cut])[0]

    def test_late_arrival_not_visible_early(self):
        row=self.status([(1,0,0,0,10000),(1,1,10,30,9000)],[(24,1,0,10000)])
        self.assertEqual(row['status'],'matched')

    def test_exact_observation_boundary(self):
        row=self.status([(1,0,0,0,10000),(1,1,20,24,9000)],[(24,1,0,10000)])
        self.assertEqual((row['status'],row['stale_age_hours'],row['gap_cents']),('stale',0,1000))

    def test_same_version_corruption(self):
        self.assertEqual(self.status([(1,0,0,0,10000)],[(24,1,0,10500)])['status'],'value_mismatch')

    def test_missing_is_not_zero(self):
        row=self.status([(1,0,0,0,0)],[])
        self.assertEqual((row['status'],row['target_cents'],row['gap_cents']),('missing',None,None))

    def test_unexpected_version(self):
        self.assertEqual(self.status([(1,0,0,0,10000)],[(24,1,1,10000)])['status'],'unexpected_version')

    def test_stale_masks_amount_corruption_by_design(self):
        row=self.status([(1,0,0,0,10000),(1,1,5,5,9000)],[(24,1,0,10500)])
        self.assertEqual(row['status'],'stale')

    def test_reproducible_generator(self):
        self.assertEqual(generate(),generate())


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AcceptanceTests))
    (ROOT/'outputs').mkdir(exist_ok=True)
    (ROOT/'outputs'/'uat.json').write_text(json.dumps(dict(tests_run=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),passed=result.wasSuccessful()),indent=2)+'\n')
    raise SystemExit(not result.wasSuccessful())
