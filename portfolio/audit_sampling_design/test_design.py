"""Enumerate every possible sample on a small frame; no Monte Carlo tolerance."""
import itertools
import statistics
import unittest
from study import estimate


class DesignTests(unittest.TestCase):
    def test_exact_sampling_distribution(self):
        pop = [[0,0,0,1,1],[0,1,1]]
        samples = itertools.product(itertools.combinations(range(5),2),
                                    itertools.combinations(range(3),2))
        estimates = [estimate(pop, draw) for draw in samples]
        rates = [p for p,_,_ in estimates]
        self.assertEqual(len(rates),30)
        self.assertAlmostEqual(statistics.mean(rates),4/8)
        self.assertAlmostEqual(statistics.pvariance(rates),
                               statistics.mean(se**2 for _,se,_ in estimates))

    def test_census(self):
        self.assertEqual(estimate([[0,1],[1,1]], [[0,1],[0,1]]),(.75,0.,3))

if __name__=='__main__': unittest.main(verbosity=2)
