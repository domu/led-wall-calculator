import unittest
from export_filename import pdf_filename


class ExportFilenameTests(unittest.TestCase):
    def test_customer_and_timestamp(self):
        name = pdf_filename("preventivo-led-wall", "Rossi / Srl")
        self.assertRegex(name, r"^preventivo-led-wall_Rossi_Srl_[0-9a-f]{12}_\d{8}_\d{6}_\d{6}\.pdf$")

    def test_anonymous_and_unique(self):
        first = pdf_filename("schema-led-wall")
        second = pdf_filename("schema-led-wall")
        self.assertNotEqual(first, second)
        self.assertRegex(first, r"^schema-led-wall_[0-9a-f]{12}_\d{8}_\d{6}_\d{6}\.pdf$")

    def test_unsafe_customer(self):
        self.assertNotIn("/", pdf_filename("preventivo-led-wall", "../A/B"))
