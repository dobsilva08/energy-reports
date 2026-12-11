import unittest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from scripts.gas import fetch_prices


class EIAHenryHubTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 11, tzinfo=timezone.utc)

    def test_parse_latest_valid_observation(self):
        payload = {"response": {"data": [
            {"period": "2026-12-09", "value": "3.12"},
            {"period": "2026-12-10", "value": "3.25"},
        ]}}
        result = fetch_prices.parse_eia_v2_response(payload, now=self.now)
        self.assertEqual(result["henry_hub_spot"], 3.25)
        self.assertEqual(result["front_month"], 3.25)
        self.assertEqual(result["observed_at"], "2026-12-10")
        self.assertEqual(result["unit"], "USD/MMBtu")

    def test_empty_response_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "no usable"):
            fetch_prices.parse_eia_v2_response({"response": {"data": []}}, now=self.now)

    def test_stale_observation_is_rejected(self):
        payload = {"response": {"data": [{"period": "2026-12-01", "value": "3.1"}]}}
        with self.assertRaisesRegex(RuntimeError, "stale"):
            fetch_prices.parse_eia_v2_response(payload, now=self.now)

    def test_future_observation_is_rejected(self):
        payload = {"response": {"data": [{"period": "2026-12-12", "value": "3.1"}]}}
        with self.assertRaisesRegex(RuntimeError, "stale"):
            fetch_prices.parse_eia_v2_response(payload, now=self.now)

    def test_non_positive_and_non_finite_values_are_rejected(self):
        for value in ("0", "-1", "nan", "inf"):
            with self.subTest(value=value):
                payload = {"response": {"data": [{"period": "2026-12-10", "value": value}]}}
                with self.assertRaisesRegex(RuntimeError, "non-positive or non-finite"):
                    fetch_prices.parse_eia_v2_response(payload, now=self.now)

    @patch.dict("os.environ", {"EIA_SERIES_ID": "NG.RNGWHHD.D"})
    @patch("scripts.gas.fetch_prices.requests.get")
    def test_fetch_uses_v2_route_and_maps_legacy_series_id(self, mock_get):
        fetch_prices.EIA_KEY = "test-key"
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "response": {"data": [{"period": "2026-12-10", "value": "3.25"}]}
        }
        mock_get.return_value = response

        result = fetch_prices.fetch_from_eia()

        self.assertEqual(result["henry_hub_spot"], 3.25)
        args, kwargs = mock_get.call_args
        self.assertEqual(args[0], "https://api.eia.gov/v2/natural-gas/pri/fut/data/")
        self.assertEqual(kwargs["params"]["facets[series][]"], "RNGWHHD")
        self.assertEqual(kwargs["params"]["frequency"], "daily")
        self.assertEqual(kwargs["params"]["data[0]"], "value")


if __name__ == "__main__":
    unittest.main()
