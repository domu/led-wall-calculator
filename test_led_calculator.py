import unittest

from streamlit.testing.v1 import AppTest


class LEDCalculatorAppTests(unittest.TestCase):
    def test_selecting_network_panels_keeps_the_app_rendering(self):
        app = AppTest.from_file("led_calculator.py").run()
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
