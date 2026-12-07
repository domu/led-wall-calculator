import unittest

from streamlit.testing.v1 import AppTest


class LEDCalculatorAppTests(unittest.TestCase):
    def test_public_startup(self):
        app = AppTest.from_file("led_calculator.py")
        app.secrets["engineering_accounts"] = {}
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.radio(key="portal_area").value, "Commerciale · pubblica")

    def test_manual_download_is_available_and_network_selection_keeps_rendering(self):
        app = AppTest.from_file("led_calculator.py")
        app.secrets["engineering_accounts"] = {"test-tech": {"role": "technician", "pdf": True}}
        app.session_state["portal_area"] = "Progetto · riservata"
        app.session_state["portal_user"] = {"username": "test-tech", "role": "technician", "pdf": True}
        app.session_state["ui_language"] = "it"
        app.run()
        self.assertFalse(app.exception)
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
