import unittest
from unittest.mock import patch, MagicMock
import hmac
import hashlib
from urllib.parse import parse_qs, urlparse

from bot.client import BinanceFuturesClient, BinanceConfigError, BinanceAPIError
from bot import validators
from bot.orders import place_order, format_order_summary

class TestBinanceValidators(unittest.TestCase):
    def test_validate_symbol(self):
        self.assertEqual(validators.validate_symbol("btcusdt"), "BTCUSDT")
        self.assertEqual(validators.validate_symbol("  ethusdt  "), "ETHUSDT")
        with self.assertRaises(ValueError):
            validators.validate_symbol("")
        with self.assertRaises(ValueError):
            validators.validate_symbol("BTC-USDT")  # invalid chars

    def test_validate_side(self):
        self.assertEqual(validators.validate_side("buy"), "BUY")
        self.assertEqual(validators.validate_side("SELL"), "SELL")
        with self.assertRaises(ValueError):
            validators.validate_side("HOLD")

    def test_validate_order_type(self):
        self.assertEqual(validators.validate_order_type("market"), "MARKET")
        self.assertEqual(validators.validate_order_type("LIMIT"), "LIMIT")
        self.assertEqual(validators.validate_order_type("stop_market"), "STOP_MARKET")
        with self.assertRaises(ValueError):
            validators.validate_order_type("STOP_LIMIT")

    def test_validate_quantity(self):
        self.assertEqual(validators.validate_quantity(0.5), 0.5)
        self.assertEqual(validators.validate_quantity("1.23"), 1.23)
        with self.assertRaises(ValueError):
            validators.validate_quantity(0)
        with self.assertRaises(ValueError):
            validators.validate_quantity(-1.5)
        with self.assertRaises(ValueError):
            validators.validate_quantity("abc")

    def test_validate_price(self):
        self.assertEqual(validators.validate_price(100.5), 100.5)
        self.assertEqual(validators.validate_price("200"), 200.0)
        self.assertIsNone(validators.validate_price(None, is_required=False))
        with self.assertRaises(ValueError):
            validators.validate_price(None, is_required=True)
        with self.assertRaises(ValueError):
            validators.validate_price(-10.0)

    def test_validate_stop_price(self):
        self.assertEqual(validators.validate_stop_price(50000), 50000.0)
        self.assertIsNone(validators.validate_stop_price(None, is_required=False))
        with self.assertRaises(ValueError):
            validators.validate_stop_price(None, is_required=True)
        with self.assertRaises(ValueError):
            validators.validate_stop_price(-50)


class TestBinanceClientAndOrders(unittest.TestCase):
    def setUp(self):
        self.api_key = "mock_api_key"
        self.api_secret = "mock_api_secret"
        self.client = BinanceFuturesClient(api_key=self.api_key, api_secret=self.api_secret)

    def test_signature_generation(self):
        params = {"symbol": "BTCUSDT", "timestamp": 1600000000000}
        signed_query = self.client._sign_params(params)
        
        # Parse output
        parsed = parse_qs(signed_query)
        self.assertIn("signature", parsed)
        self.assertEqual(parsed["symbol"][0], "BTCUSDT")
        self.assertEqual(parsed["timestamp"][0], "1600000000000")
        
        # Verify hmac
        expected_query = "symbol=BTCUSDT&timestamp=1600000000000"
        expected_sig = hmac.new(
            self.api_secret.encode("utf-8"),
            expected_query.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        self.assertEqual(parsed["signature"][0], expected_sig)

    @patch("requests.request")
    def test_ping(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {}
        mock_request.return_value = mock_response

        self.assertTrue(self.client.ping())
        mock_request.assert_called_once_with("GET", url="https://testnet.binancefuture.com/fapi/v1/ping", headers={})

    @patch("requests.request")
    def test_place_market_order(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "orderId": 12345,
            "status": "FILLED",
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "origQty": "0.001",
            "executedQty": "0.001",
            "avgPrice": "35000.0",
            "price": "0.0"
        }
        mock_request.return_value = mock_response

        res = place_order(
            client=self.client,
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity=0.001
        )
        
        # Verify mock request parameters
        self.assertEqual(res["orderId"], 12345)
        self.assertEqual(res["status"], "FILLED")
        
        # Ensure correct HTTP method and endpoint were used
        args, kwargs = mock_request.call_args
        self.assertEqual(args[0], "POST")
        self.assertEqual(kwargs["url"], "https://testnet.binancefuture.com/fapi/v1/order")
        self.assertEqual(kwargs["headers"]["X-MBX-APIKEY"], self.api_key)
        
        # Parse payload from form-encoded body data
        body_data = parse_qs(kwargs["data"])
        self.assertEqual(body_data["symbol"][0], "BTCUSDT")
        self.assertEqual(body_data["side"][0], "BUY")
        self.assertEqual(body_data["type"][0], "MARKET")
        self.assertEqual(body_data["quantity"][0], "0.001")
        self.assertNotIn("price", body_data)
        self.assertNotIn("stopPrice", body_data)

    @patch("requests.request")
    def test_place_limit_order(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "orderId": 12346,
            "status": "NEW",
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "LIMIT",
            "origQty": "0.001",
            "executedQty": "0.0",
            "avgPrice": "0.0",
            "price": "34000.0"
        }
        mock_request.return_value = mock_response

        res = place_order(
            client=self.client,
            symbol="BTCUSDT",
            side="BUY",
            order_type="LIMIT",
            quantity=0.001,
            price=34000.0
        )
        
        self.assertEqual(res["orderId"], 12346)
        
        args, kwargs = mock_request.call_args
        body_data = parse_qs(kwargs["data"])
        self.assertEqual(body_data["type"][0], "LIMIT")
        self.assertEqual(body_data["price"][0], "34000.0")
        self.assertEqual(body_data["timeInForce"][0], "GTC")

    @patch("requests.request")
    def test_place_stop_market_order(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "orderId": 12347,
            "status": "NEW",
            "symbol": "BTCUSDT",
            "side": "SELL",
            "type": "STOP_MARKET",
            "origQty": "0.001",
            "executedQty": "0.0",
            "avgPrice": "0.0",
            "price": "0.0",
            "stopPrice": "33000.0"
        }
        mock_request.return_value = mock_response

        res = place_order(
            client=self.client,
            symbol="BTCUSDT",
            side="SELL",
            order_type="STOP_MARKET",
            quantity=0.001,
            stop_price=33000.0
        )
        
        self.assertEqual(res["orderId"], 12347)
        
        args, kwargs = mock_request.call_args
        body_data = parse_qs(kwargs["data"])
        self.assertEqual(body_data["type"][0], "STOP_MARKET")
        self.assertEqual(body_data["stopPrice"][0], "33000.0")
        self.assertNotIn("price", body_data)

    def test_format_order_summary(self):
        # API Response format simulation
        response = {
            "orderId": 12345,
            "status": "FILLED",
            "side": "BUY",
            "type": "LIMIT",
            "origQty": "0.5",
            "executedQty": "0.5",
            "price": "100.0",
            "avgPrice": "0.0",
            "cumQuote": "50.0"
        }
        summary = format_order_summary(response)
        self.assertEqual(summary["orderId"], 12345)
        self.assertEqual(summary["status"], "FILLED")
        self.assertEqual(summary["side"], "BUY")
        self.assertEqual(summary["type"], "LIMIT")
        self.assertEqual(summary["origQty"], "0.5")
        self.assertEqual(summary["executedQty"], "0.5")
        self.assertEqual(summary["price"], "100.0")
        self.assertEqual(summary["avgPrice"], "100.0")  # computed: 50.0 / 0.5 = 100.0


if __name__ == "__main__":
    unittest.main()
