import json
import tempfile
import unittest
from pathlib import Path

from panel_archive import (
    calculate_total_max_absorption,
    load_panel_archive,
    save_panel_profile,
    update_panel_profile,
)


class PanelArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.archive_path = Path(self.temp_dir.name) / "panels.json"
        self.archive_path.write_text("[]\n", encoding="utf-8")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_saves_and_reloads_a_panel_profile(self):
        profile = {
            "name": "Indoor 2.5",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 4,
            "panels_down": 3,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
        }

        saved = save_panel_profile(profile, self.archive_path)

        self.assertEqual(saved, [profile])
        self.assertEqual(load_panel_archive(self.archive_path), [profile])
        self.assertEqual(json.loads(self.archive_path.read_text(encoding="utf-8")), [profile])

    def test_legacy_profile_receives_default_layout_counts(self):
        legacy_profile = {
            "name": "Legacy panel",
            "manufacturer": "MRLED",
            "project": "Legacy project",
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
        }
        self.archive_path.write_text(
            json.dumps([legacy_profile]),
            encoding="utf-8",
        )

        loaded_profile = load_panel_archive(self.archive_path)[0]

        self.assertEqual(loaded_profile["panels_across"], 4)
        self.assertEqual(loaded_profile["panels_down"], 3)

    def test_saves_and_reloads_project_wiring(self):
        profile = {
            "name": "Wired wall",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 2,
            "panels_down": 1,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
            "wiring": {
                "points": [
                    {"id": "NET-1", "kind": "network", "x": 0.0, "y": 0.5},
                    {"id": "NET-2", "kind": "network", "x": 1.0, "y": 0.5},
                    {"id": "AC-1", "kind": "power", "x": 0.0, "y": 0.75},
                ],
                "routes": [
                    {
                        "id": "NET-R-1",
                        "kind": "network",
                        "start_point_id": "NET-1",
                        "end_point_id": "NET-2",
                        "segment_id": "S1",
                        "waypoints": [{"x": 0.5, "y": 0.25}],
                    }
                ],
                "panel_segments": {"P1-1": "S1", "P1-2": "S1"},
                "matrix_model": "MCTRL R5",
                "port_assignments": [
                    {
                        "port_type": "ethernet",
                        "port": 1,
                        "role": "M",
                        "segment_id": "S1",
                    },
                    {
                        "port_type": "optical",
                        "port": 1,
                        "role": "B",
                        "segment_id": "S1",
                    },
                ],
                "network_segments": [
                    {
                        "id": "S1",
                        "preset": "horizontal_snake_up",
                        "entry_panel_id": "P1-1",
                        "panel_ids": ["P1-1", "P1-2"],
                    }
                ],
                "power_segments": [
                    {
                        "id": "AC1",
                        "source_point_id": "AC-1",
                        "preset": "horizontal_snake_up",
                        "entry_panel_id": "P1-1",
                        "panel_ids": ["P1-1", "P1-2"],
                    }
                ],
            },
        }

        saved = save_panel_profile(profile, self.archive_path)

        self.assertEqual(saved, [profile])
        self.assertEqual(load_panel_archive(self.archive_path), [profile])

    def test_rejects_duplicate_panel_profile(self):
        profile = {
            "name": "Indoor 2.5",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 4,
            "panels_down": 3,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
        }
        save_panel_profile(profile, self.archive_path)

        with self.assertRaisesRegex(ValueError, "già presente"):
            save_panel_profile({**profile, "name": " indoor 2.5 "}, self.archive_path)

    def test_updates_existing_panel_profile(self):
        profile = {
            "name": "Indoor 2.5",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 4,
            "panels_down": 3,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
        }
        save_panel_profile(profile, self.archive_path)
        updated_profile = {
            **profile,
            "width_mm": 1000,
            "max_absorption_w": 600,
            "panels_across": 6,
            "panels_down": 2,
        }

        updated_archive = update_panel_profile(0, updated_profile, self.archive_path)

        self.assertEqual(updated_archive, [updated_profile])
        self.assertEqual(load_panel_archive(self.archive_path), [updated_profile])

    def test_rejects_edit_that_duplicates_another_profile(self):
        original = {
            "name": "Indoor 2.5",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 4,
            "panels_down": 3,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
        }
        other = {**original, "name": "Outdoor 3.9"}
        save_panel_profile(original, self.archive_path)
        save_panel_profile(other, self.archive_path)

        with self.assertRaisesRegex(ValueError, "Esiste già"):
            update_panel_profile(0, other, self.archive_path)

    def test_rejects_non_positive_maximum_absorption(self):
        profile = {
            "name": "Indoor 2.5",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 4,
            "panels_down": 3,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 0,
        }

        with self.assertRaisesRegex(ValueError, "maggiore di zero"):
            save_panel_profile(profile, self.archive_path)

    def test_rejects_non_positive_panel_counts(self):
        profile = {
            "name": "Indoor 2.5",
            "manufacturer": "MRLED",
            "project": "Bicocca",
            "panels_across": 0,
            "panels_down": 3,
            "width_mm": 960,
            "height_mm": 640,
            "pixel_pitch_mm": 2.5,
            "max_absorption_w": 500,
        }

        with self.assertRaisesRegex(ValueError, "intero maggiore di zero"):
            save_panel_profile(profile, self.archive_path)

    def test_calculates_total_maximum_absorption(self):
        self.assertEqual(calculate_total_max_absorption(12, 500), 6000)

    def test_rejects_invalid_absorption_calculation(self):
        with self.assertRaises(ValueError):
            calculate_total_max_absorption(12, 0)


if __name__ == "__main__":
    unittest.main()
