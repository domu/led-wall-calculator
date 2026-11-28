import unittest

from wall_layout import (
    build_panel_layout,
    calculate_display_cell_size,
    find_panel_at,
)


class WallLayoutTests(unittest.TestCase):
    def test_display_size_preserves_vertical_panel_proportions(self):
        self.assertEqual(calculate_display_cell_size(500, 1000, 100), (64, 128))

    def test_display_size_preserves_horizontal_panel_proportions(self):
        self.assertEqual(calculate_display_cell_size(1000, 500, 100), (64, 32))

    def test_zoom_range_includes_zero_and_stops_at_one_hundred(self):
        self.assertEqual(calculate_display_cell_size(500, 500, 0), (1, 1))
        with self.assertRaisesRegex(ValueError, "tra 0 e 100"):
            calculate_display_cell_size(500, 500, 101)

    def test_builds_stable_panel_ids_and_coordinates(self):
        layout = build_panel_layout(2, 2, 500, 300, 250, 150, 400)

        self.assertEqual([panel["id"] for panel in layout], ["P1-1", "P1-2", "P2-1", "P2-2"])
        self.assertEqual((layout[1]["x_mm"], layout[1]["y_mm"]), (500, 0))
        self.assertEqual((layout[2]["x_mm"], layout[2]["y_mm"]), (0, 300))
        self.assertEqual(layout[3]["pixel_count"], 37_500)

    def test_rejects_non_positive_wall_size(self):
        with self.assertRaises(ValueError):
            build_panel_layout(0, 2, 500, 300, 250, 150, None)

    def test_supports_many_columns_without_losing_panel_coordinates(self):
        layout = build_panel_layout(30, 1, 960, 640, 384, 256, 500)

        self.assertEqual(len(layout), 30)
        self.assertEqual(layout[-1]["id"], "P1-30")
        self.assertEqual(layout[-1]["x_mm"], 27_840)

    def test_find_panel_at_normalized_layout_position(self):
        layout = build_panel_layout(2, 2, 500, 300, 250, 150, None)

        self.assertEqual(find_panel_at(layout, 0.75, 0.75), "P2-2")
        self.assertIsNone(find_panel_at(layout, 1.0, 0.5))
        self.assertIsNone(find_panel_at(layout, -0.01, 0.5))


if __name__ == "__main__":
    unittest.main()
