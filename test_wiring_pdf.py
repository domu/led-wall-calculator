import unittest

from wiring_pdf import build_layout_pdf, build_wiring_pdf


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


if __name__ == "__main__":
    unittest.main()
