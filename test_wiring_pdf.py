import re
import unittest

from wiring_pdf import build_layout_pdf, build_project_pdf, build_wiring_pdf


class WiringPdfTests(unittest.TestCase):
    def test_builds_a4_pdf_with_copyright(self):
        data = {
            "wall_width_mm": 1000,
            "wall_height_mm": 500,
            "panel_width_mm": 500,
            "panel_height_mm": 500,
            "panels": [
                {"id": "P1-1", "row": 1, "column": 1},
                {"id": "P1-2", "row": 1, "column": 2},
            ],
            "panel_segment_details": {"P1-1": "S1 1/2"},
            "points": [
                {"id": "AC-1", "kind": "power", "x": 0.0, "y": 0.5},
                {"id": "AC-2", "kind": "power", "x": 1.0, "y": 0.5},
                {"id": "NET-1", "kind": "network", "x": 0.0, "y": 0.0},
            ],
            "routes": [
                {
                    "id": "AC-R-1",
                    "kind": "power",
                    "start_point_id": "AC-1",
                    "end_point_id": "AC-2",
                    "waypoints": [{"x": 0.5, "y": 0.7}],
                }
            ],
            "network_paths": [
                {
                    "segment_id": "S1",
                    "role": "M",
                    "port_label": "ETH 1",
                    "points": [
                        {"x": 0.0, "y": 0.0},
                        {"x": 0.25, "y": 0.5},
                    ],
                },
                {
                    "segment_id": "S1",
                    "role": "B",
                    "port_label": "ETH 2",
                    "points": [
                        {"x": 0.0, "y": 0.0},
                        {"x": 0.25, "y": 0.5},
                    ],
                },
            ],
            "power_paths": [
                {
                    "segment_id": "AC1",
                    "source_point_id": "AC-1",
                    "points": [
                        {"x": 0.0, "y": 0.5},
                        {"x": 0.25, "y": 0.5},
                        {"x": 0.75, "y": 0.5},
                    ],
                }
            ],
            "port_assignments": [
                {
                    "segment_id": "S1",
                    "role": "M",
                    "port_type": "ethernet",
                    "port": 1,
                },
                {
                    "segment_id": "S1",
                    "role": "B",
                    "port_type": "ethernet",
                    "port": 2,
                },
            ],
            "matrix_model": "MCTRL R5",
        }

        pdf_data = build_wiring_pdf(data, title="Schema LED wall")

        self.assertTrue(pdf_data.startswith(b"%PDF-"))
        self.assertRegex(
            pdf_data,
            rb"/MediaBox\s+\[\s*0 0 841\.8898 595\.2756\s*\]",
        )
        self.assertIn(b"Davide Pedretti Biagioni", pdf_data)
        self.assertIn(b"S1 1/2", pdf_data)
        self.assertIn(b"AC1", pdf_data)
        self.assertIn(b"MCTRL R5", pdf_data)
        self.assertIn(b"Main", pdf_data)
        self.assertIn(b"Backup", pdf_data)
        self.assertTrue(pdf_data.endswith(b"%%EOF\n"))

    def test_rejects_non_positive_wall_dimensions(self):
        with self.assertRaisesRegex(ValueError, "dimensioni del wall"):
            build_wiring_pdf(
                {
                    "wall_width_mm": 0,
                    "wall_height_mm": 500,
                    "panel_width_mm": 500,
                    "panel_height_mm": 500,
                },
                title="Schema LED wall",
            )

    def test_builds_layout_only_pdf_without_cabling_overlays(self):
        data = {
            "wall_width_mm": 500,
            "wall_height_mm": 500,
            "panel_width_mm": 500,
            "panel_height_mm": 500,
            "panels": [{"id": "P1-1", "row": 1, "column": 1}],
            "points": [{"id": "AC-1", "kind": "power", "x": 0.5, "y": 0.5}],
            "routes": [],
            "network_paths": [],
        }

        pdf_data = build_layout_pdf(data, title="Layout LED wall")

        self.assertIn(b"Davide Pedretti Biagioni", pdf_data)
        self.assertNotIn(b"AC-1", pdf_data)

    def test_builds_layout_power_and_network_pages_in_one_pdf(self):
        data = {
            "wall_width_mm": 1000,
            "wall_height_mm": 500,
            "panel_width_mm": 500,
            "panel_height_mm": 500,
            "panels": [
                {"id": "P1-1", "row": 1, "column": 1},
                {"id": "P1-2", "row": 1, "column": 2},
            ],
            "points": [
                {"id": "AC-1", "kind": "power", "x": 0.25, "y": 0.5},
                {"id": "NET-1", "kind": "network", "x": 0.25, "y": 0.5},
            ],
            "power_paths": [
                {
                    "segment_id": "AC1",
                    "points": [
                        {"x": 0.25, "y": 0.5},
                        {"x": 0.75, "y": 0.5},
                    ],
                }
            ],
            "network_paths": [
                {
                    "segment_id": "S1",
                    "role": "M",
                    "port_label": "ETH 1",
                    "points": [
                        {"x": 0.25, "y": 0.5},
                        {"x": 0.75, "y": 0.5},
                    ],
                }
            ],
            "project_summary": [
                {
                    "title": "Configurazione",
                    "lines": [
                        "Pannelli: 2 x 1",
                        "Dimensioni wall: 1000 x 500 mm",
                        "Risoluzione totale: 1920 x 1080 px",
                        "Pixel totali: 2,000",
                    ],
                },
                {
                    "title": "Specifiche pannello",
                    "lines": [
                        "Dimensioni: 500 x 500 mm",
                        "Risoluzione: 960 x 1080 px",
                    ],
                },
                {
                    "title": "Assorbimento massimo",
                    "lines": [
                        "Per pannello: 250 W",
                        "Totale stimato: 500 W",
                    ],
                },
            ],
        }

        pdf_data = build_project_pdf(data, title="Progetto LED")

        self.assertTrue(pdf_data.startswith(b"%PDF-"))
        self.assertEqual(len(re.findall(rb"/Type /Page\b", pdf_data)), 3)
        self.assertIn(b"Schema di rete", pdf_data)
        self.assertIn(b"Schema di corrente", pdf_data)
        self.assertLess(
            pdf_data.index(b"Schema di rete"),
            pdf_data.index(b"Schema di corrente"),
        )
        self.assertEqual(pdf_data.count(b"AC-1"), 1)
        self.assertEqual(pdf_data.count(b"NET-1"), 1)
        self.assertEqual(pdf_data.count(b"ETH 1 M - S1"), 1)
        self.assertIn(b"Pixel totali: 2,000", pdf_data)
        self.assertIn(b"Dimensioni wall: 1000 x 500 mm", pdf_data)
        self.assertIn(b"Risoluzione totale: 1920 x 1080 px", pdf_data)
        self.assertIn(b"Specifiche pannello", pdf_data)
        self.assertIn(b"Dimensioni: 500 x 500 mm", pdf_data)
        self.assertIn(b"Risoluzione: 960 x 1080 px", pdf_data)
        self.assertIn(b"Assorbimento massimo", pdf_data)
        self.assertIn(b"Per pannello: 250 W", pdf_data)
        self.assertIn(b"Totale stimato: 500 W", pdf_data)

    def test_builds_only_layout_page_when_no_schemes_are_present(self):
        data = {
            "wall_width_mm": 500,
            "wall_height_mm": 500,
            "panel_width_mm": 500,
            "panel_height_mm": 500,
            "panels": [{"id": "P1-1", "row": 1, "column": 1}],
        }

        pdf_data = build_project_pdf(data, title="Progetto LED")

        self.assertEqual(len(re.findall(rb"/Type /Page\b", pdf_data)), 1)

    def test_draws_network_segment_path_without_port_assignment(self):
        data = {
            "wall_width_mm": 1000,
            "wall_height_mm": 500,
            "panel_width_mm": 500,
            "panel_height_mm": 500,
            "panels": [
                {"id": "P1-1", "row": 1, "column": 1},
                {"id": "P1-2", "row": 1, "column": 2},
            ],
            "network_segments": [
                {
                    "id": "S1",
                    "entry_panel_id": "P1-1",
                    "panel_ids": ["P1-1", "P1-2"],
                    "preset": "horizontal_straight",
                }
            ],
            "network_paths": [
                {
                    "segment_id": "S1",
                    "role": "M",
                    "port_label": "",
                    "points": [
                        {"x": 0.25, "y": 0.5},
                        {"x": 0.75, "y": 0.5},
                    ],
                }
            ],
        }

        pdf_data = build_project_pdf(data, title="Progetto LED")

        self.assertIn(b"Schema di rete", pdf_data)
        self.assertIn(b"S1", pdf_data)


if __name__ == "__main__":
    unittest.main()
