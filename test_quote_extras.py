import unittest
from quote_extras import quote_extras

class QuoteExtrasTests(unittest.TestCase):
    def test_windows(self):
        self.assertEqual(quote_extras("Windows", True, True), {"player": "Windows", "one_off": 700, "annual": 250, "monthly": 60})

    def test_android_no_remote(self):
        self.assertEqual(quote_extras("Android", True, True)["monthly"], 0)
        self.assertEqual(quote_extras("Android")["one_off"], 250)

    def test_no_player(self):
        self.assertEqual(quote_extras("none", False, True)["monthly"], 0)
        self.assertEqual(quote_extras()["one_off"], 0)
