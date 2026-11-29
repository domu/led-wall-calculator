import unittest

from wall_layout import build_panel_layout
from wiring_plan import (
    ETHERNET_PORT_PIXEL_CAPACITY,
    NETWORK_ROUTE_PRESETS,
    calculate_ethernet_port_usage,
    empty_wiring_plan,
    next_network_segment_id,
    next_power_segment_id,
    order_selected_panels,
    order_network_panels,
    panel_center_path,
    power_segment_path,
    validate_wiring_plan,
)


class WiringPlanTests(unittest.TestCase):
    def test_normalizes_missing_plan_to_empty_collections(self):
        self.assertEqual(validate_wiring_plan(None), empty_wiring_plan())

    def test_discards_legacy_matrix_position(self):
        result = validate_wiring_plan(
            {
                "matrix_point_id": "NET-1",
                "matrix_model": "MCTRL R5",
            }
        )

        self.assertNotIn("matrix_point_id", result)

    def test_generates_next_unused_segment_id(self):
        self.assertEqual(
            next_network_segment_id([{"id": "S1"}, {"id": "S3"}]),
            "S2",
        )
        self.assertEqual(next_network_segment_id([]), "S1")
        self.assertEqual(
            next_power_segment_id([{"id": "AC1"}, {"id": "AC3"}]),
            "AC2",
        )

    def test_calculates_pixel_usage_per_ethernet_port(self):
        usage = calculate_ethernet_port_usage(
            [
                {"id": "P1-1", "pixel_count": 400_000},
                {"id": "P1-2", "pixel_count": 300_000},
            ],
            [{"id": "S1", "panel_ids": ["P1-1", "P1-2"]}],
            [
                {
                    "port_type": "ethernet",
                    "port": 1,
                    "role": "M",
                    "segment_id": "S1",
                },
                {
                    "port_type": "ethernet",
                    "port": 2,
                    "role": "B",
                    "segment_id": "S1",
                },
                {
                    "port_type": "optical",
                    "port": 1,
                    "role": "M",
                    "segment_id": "S1",
                },
            ],
            2,
        )

        self.assertEqual(
            [row["pixel_count"] for row in usage],
            [700_000, 700_000],
        )
        self.assertEqual(
            [row["remaining_pixels"] for row in usage],
            [
                ETHERNET_PORT_PIXEL_CAPACITY - 700_000,
                ETHERNET_PORT_PIXEL_CAPACITY - 700_000,
            ],
        )
        self.assertAlmostEqual(
            usage[0]["utilization_percent"],
            700_000 / ETHERNET_PORT_PIXEL_CAPACITY * 100,
        )

    def test_validates_points_routes_and_panel_segments(self):
        plan = {
            "points": [
                {"id": "AC-1", "kind": "power", "x": -0.05, "y": 0.5},
                {"id": "AC-2", "kind": "power", "x": 1.05, "y": 0.5},
                {"id": "NET-1", "kind": "network", "x": 0.0, "y": 0.0},
                {"id": "NET-2", "kind": "network", "x": 1.0, "y": 1.0},
            ],
            "routes": [
                {
                    "id": "AC-R-1",
                    "kind": "power",
                    "start_point_id": "AC-1",
                    "end_point_id": "AC-2",
                    "waypoints": [{"x": 0.5, "y": 0.75}],
                },
                {
                    "id": "NET-R-1",
                    "kind": "network",
                    "start_point_id": "NET-1",
                    "end_point_id": "NET-2",
                    "segment_id": "S1",
                    "waypoints": [],
                },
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
            "power_segments": [],
        }

        self.assertEqual(validate_wiring_plan(plan), plan)

    def test_orders_panel_sequences_for_each_supported_preset(self):
        layout = build_panel_layout(3, 2, 500, 300, 250, 150, None)
        panel_ids = [str(panel["id"]) for panel in layout]

        self.assertEqual(
            order_network_panels(layout, panel_ids, "horizontal_straight"),
            ["P1-1", "P1-2", "P1-3", "P2-1", "P2-2", "P2-3"],
        )
        self.assertEqual(
            order_network_panels(layout, panel_ids, "vertical_straight"),
            ["P1-1", "P2-1", "P1-2", "P2-2", "P1-3", "P2-3"],
        )
        self.assertEqual(
            order_network_panels(layout, panel_ids, "horizontal_snake_up"),
            ["P2-1", "P2-2", "P2-3", "P1-3", "P1-2", "P1-1"],
        )
        self.assertEqual(
            order_network_panels(
                layout,
                panel_ids,
                "horizontal_straight",
                "P1-2",
            ),
            ["P1-2", "P1-3", "P2-1", "P2-2", "P2-3", "P1-1"],
        )

    def test_preserves_selected_panel_sequence_from_entry_panel(self):
        self.assertEqual(
            order_selected_panels(
                ["P2-2", "P1-1", "P2-1"],
                "P1-1",
            ),
            ["P1-1", "P2-1", "P2-2"],
        )

    def test_builds_shared_panel_center_path_in_segment_order(self):
        layout = build_panel_layout(2, 2, 500, 300, 250, 150, None)

        self.assertEqual(
            panel_center_path(layout, ["P2-1", "P2-2", "P1-2"]),
            [
                {"x": 0.25, "y": 0.75},
                {"x": 0.75, "y": 0.75},
                {"x": 0.75, "y": 0.25},
            ],
        )

    def test_power_path_starts_at_source_without_repeating_entry_panel(self):
        layout = build_panel_layout(2, 2, 500, 300, 250, 150, None)

        self.assertEqual(
            power_segment_path(
                layout,
                ["P2-1", "P2-2", "P1-2"],
                {"x": 0.25, "y": 0.75},
            ),
            [
                {"x": 0.25, "y": 0.75},
                {"x": 0.75, "y": 0.75},
                {"x": 0.75, "y": 0.25},
            ],
        )

    def test_normalizes_entry_panel_as_first_panel_in_segment(self):
        plan = {
            "network_segments": [
                {
                    "id": "S1",
                    "preset": "horizontal_straight",
                    "entry_panel_id": "P1-2",
                    "panel_ids": ["P1-1", "P1-2", "P1-3"],
                }
            ]
        }

        result = validate_wiring_plan(plan)

        self.assertEqual(
            result["network_segments"][0],
            {
                "id": "S1",
                "preset": "horizontal_straight",
                "entry_panel_id": "P1-2",
                "panel_ids": ["P1-2", "P1-3", "P1-1"],
            },
        )

    def test_legacy_segments_default_entry_to_their_first_panel(self):
        result = validate_wiring_plan(
            {
                "network_segments": [
                    {
                        "id": "S1",
                        "preset": "horizontal_straight",
                        "panel_ids": ["P1-1", "P1-2"],
                    }
                ]
            }
        )

        self.assertEqual(
            result["network_segments"][0]["entry_panel_id"],
            "P1-1",
        )

    def test_rejects_entry_panel_not_in_segment(self):
        plan = {
            "network_segments": [
                {
                    "id": "S1",
                    "preset": "horizontal_straight",
                    "entry_panel_id": "P2-1",
                    "panel_ids": ["P1-1", "P1-2"],
                }
            ]
        }

        with self.assertRaisesRegex(ValueError, "appartenere al segmento"):
            validate_wiring_plan(plan)

    def test_rejects_panel_assigned_to_multiple_segments(self):
        plan = {
            "network_segments": [
                {
                    "id": "S1",
                    "preset": "horizontal_straight",
                    "panel_ids": ["P1-1", "P1-2"],
                },
                {
                    "id": "S2",
                    "preset": "horizontal_straight",
                    "panel_ids": ["P1-2", "P1-3"],
                },
            ]
        }

        with self.assertRaisesRegex(ValueError, "già assegnato"):
            validate_wiring_plan(plan)

    def test_validates_power_segments_and_allows_network_reuse(self):
        result = validate_wiring_plan(
            {
                "points": [
                    {"id": "AC-1", "kind": "power", "x": 0.1, "y": 0.1},
                ],
                "network_segments": [
                    {
                        "id": "S1",
                        "preset": "horizontal_straight",
                        "panel_ids": ["P1-1"],
                    }
                ],
                "power_segments": [
                    {
                        "id": "AC1",
                        "source_point_id": "AC-1",
                        "preset": "horizontal_straight",
                        "panel_ids": ["P1-1"],
                    }
                ],
            }
        )

        self.assertEqual(result["power_segments"][0]["entry_panel_id"], "P1-1")
        self.assertEqual(result["power_segments"][0]["panel_ids"], ["P1-1"])

    def test_rejects_panel_assigned_to_multiple_power_segments(self):
        with self.assertRaisesRegex(ValueError, "già assegnato"):
            validate_wiring_plan(
                {
                    "points": [
                        {"id": "AC-1", "kind": "power", "x": 0.1, "y": 0.1},
                    ],
                    "power_segments": [
                        {
                            "id": "AC1",
                            "source_point_id": "AC-1",
                            "preset": "horizontal_straight",
                            "panel_ids": ["P1-1"],
                        },
                        {
                            "id": "AC2",
                            "source_point_id": "AC-1",
                            "preset": "horizontal_straight",
                            "panel_ids": ["P1-1"],
                        },
                    ],
                }
            )

    def test_rejects_matrix_port_above_selected_models_ethernet_count(self):
        plan = {
            "matrix_model": "MCTRL300",
            "port_assignments": [
                {"port": 3, "role": "M", "segment_id": "S1"},
            ],
        }

        with self.assertRaisesRegex(ValueError, "non è disponibile"):
            validate_wiring_plan(plan)

    def test_rejects_optical_port_when_selected_model_has_none(self):
        plan = {
            "matrix_model": "MCTRL300",
            "port_assignments": [
                {
                    "port_type": "optical",
                    "port": 1,
                    "role": "M",
                    "segment_id": "S1",
                },
            ],
        }

        with self.assertRaisesRegex(ValueError, "non è disponibile"):
            validate_wiring_plan(plan)

    def test_rejects_duplicate_primary_ports_for_one_segment(self):
        plan = {
            "matrix_model": "MCTRL R5",
            "port_assignments": [
                {"port": 1, "role": "M", "segment_id": "S1"},
                {"port": 2, "role": "M", "segment_id": "S1"},
            ],
        }

        with self.assertRaisesRegex(ValueError, "più di una porta M"):
            validate_wiring_plan(plan)

    def test_rejects_route_with_mismatched_point_type(self):
        plan = {
            "points": [
                {"id": "AC-1", "kind": "power", "x": 0.0, "y": 0.0},
                {"id": "NET-1", "kind": "network", "x": 1.0, "y": 1.0},
            ],
            "routes": [
                {
                    "id": "AC-R-1",
                    "kind": "power",
                    "start_point_id": "AC-1",
                    "end_point_id": "NET-1",
                }
            ],
        }

        with self.assertRaisesRegex(ValueError, "stesso tipo"):
            validate_wiring_plan(plan)

    def test_rejects_points_outside_canvas_margin(self):
        plan = {
            "points": [
                {"id": "AC-1", "kind": "power", "x": -0.2, "y": 0.5},
            ]
        }

        with self.assertRaisesRegex(ValueError, "coordinata"):
            validate_wiring_plan(plan)


if __name__ == "__main__":
    unittest.main()
