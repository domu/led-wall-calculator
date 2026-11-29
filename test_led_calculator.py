import unittest

from streamlit.testing.v1 import AppTest


class LEDCalculatorAppTests(unittest.TestCase):
    def test_manual_download_is_available_and_network_selection_keeps_rendering(self):
        app = AppTest.from_file("led_calculator.py").run()
        self.assertIn(
            "Scarica manuale utente (PDF)",
            [widget.label for widget in app.get("download_button")],
        )
        network_panels = next(
            widget
            for widget in app.multiselect
            if widget.label == "Pannelli e ordine del percorso"
        )
        selected_panels = [network_panels.options[-1], network_panels.options[0]]

        network_panels.set_value(selected_panels).run()

        self.assertEqual(
            next(
                widget.value
                for widget in app.multiselect
                if widget.label == "Pannelli e ordine del percorso"
            ),
            selected_panels,
        )
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
