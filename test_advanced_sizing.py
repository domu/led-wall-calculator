import unittest
from advanced_sizing import cabinet_count, viewing_distances, annual_energy


class AdvancedSizingTests(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(cabinet_count(2250, 500, "within"), 4)
        self.assertEqual(cabinet_count(2250, 500, "cover"), 5)
        self.assertEqual(cabinet_count(2250, 500, "nearest"), 5)
        self.assertEqual(cabinet_count(100, 500, "within"), 0)

    def test_viewing(self):
        minimum, acuity = viewing_distances(2.5)
        self.assertEqual(minimum, 2.5)
        self.assertAlmostEqual(acuity, 8.594, places=2)

    def test_energy(self):
        kwh, cost = annual_energy(4000, .35, 12, 365, .28)
        self.assertAlmostEqual(kwh, 6132)
        self.assertAlmostEqual(cost, 1716.96)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            cabinet_count(0, 500)
        with self.assertRaises(ValueError):
            annual_energy(100, 1.1, 12, 365, .28)


if __name__ == "__main__":
    unittest.main()
