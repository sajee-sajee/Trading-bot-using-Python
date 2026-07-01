import hmac
import hashlib
import time
import requests
from urllib.parse import urlencode
from bot.logging_config import logger

class BinanceError(Exception):
    """Base exception for all Binance client errors."""
    pass

class BinanceConfigError(BinanceError):
    """Exception raised for missing or invalid API keys/configurations."""
    pass

class BinanceNetworkError(BinanceError):
    """Exception raised for network connectivity, timeout, or socket errors."""
    pass

class BinanceAPIError(BinanceError):
    """Exception raised for response errors returned by the Binance API."""
    def __init__(self, code, message, status_code):
        super().__init__(f"Binance API Error: Code {code} - {message} (HTTP {status_code})")
        self.code = code
        self.message = message
        self.status_code = status_code


class BinanceFuturesClient:
    def __init__(self, api_key: str = None, api_secret: str = None, base_url: str = "https://testnet.binancefuture.com"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        
        # Verify credentials if private operations are expected
        # Public requests might not require them, but order placing does.
        
    def _get_headers(self, require_api_key: bool = True) -> dict:
        headers = {}
        if require_api_key:
            if not self.api_key:
                raise BinanceConfigError("API Key is required but not configured.")
            headers["X-MBX-APIKEY"] = self.api_key
        return headers

    def _sign_params(self, params: dict) -> str:
        """
        Formats parameters into a query string, signs it using the secret,
        and returns the full urlencoded string including the signature.
        """
        if not self.api_secret:
            raise BinanceConfigError("API Secret is required for signing requests.")
            
        # Ensure timestamp is included
        if "timestamp" not in params:
            params["timestamp"] = int(time.time() * 1000)
            
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        # Return query string appended with signature
        return f"{query_string}&signature={signature}"

    def request(self, method: str, endpoint: str, params: dict = None, signed: bool = False) -> dict:
        """
        Sends an HTTP request to the Binance Futures Testnet API.
        """
        if params is None:
            params = {}
            
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers(require_api_key=signed)
        
        # Format parameters and signature
        if signed:
            # Generate signed query/body payload string
            payload_str = self._sign_params(params)
            # For GET/DELETE, we append signed string to URL query params
            # For POST/PUT, we send it in the body as form-encoded
            if method.upper() in ["GET", "DELETE"]:
                request_url = f"{url}?{payload_str}"
                req_kwargs = {"url": request_url, "headers": headers}
                logger.info(f"API Request: {method} {url} with signed query parameters.")
            else:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
                req_kwargs = {"url": url, "headers": headers, "data": payload_str}
                logger.info(f"API Request: {method} {url} with signed form-encoded body.")
        else:
            query_str = urlencode(params)
            request_url = f"{url}?{query_str}" if query_str else url
            req_kwargs = {"url": request_url, "headers": headers}
            logger.info(f"API Request: {method} {url} (Unsigned)")

        # Send request
        try:
            response = requests.request(method.upper(), **req_kwargs)
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error encountered during {method} {url}: {e}")
            raise BinanceNetworkError(f"Network error: {e}") from e

        # Handle logging of response details
        logger.info(f"API Response: HTTP {response.status_code}")
        
        try:
            response_json = response.json()
        except ValueError:
            logger.error(f"Failed to parse JSON response: {response.text}")
            raise BinanceAPIError(-1, f"Failed to parse JSON response: {response.text}", response.status_code)

        # Check for error status
        if response.status_code >= 400 or "code" in response_json and int(response_json.get("code", 0)) < 0:
            error_code = response_json.get("code", -9999)
            error_msg = response_json.get("msg", "Unknown error")
            logger.error(f"Binance API returned error {error_code}: {error_msg} (HTTP {response.status_code})")
            raise BinanceAPIError(error_code, error_msg, response.status_code)

        return response_json

    def ping(self) -> bool:
        """
        Test connection to the Binance Futures API.
        Returns True if successful.
        """
        try:
            self.request("GET", "/fapi/v1/ping", signed=False)
            return True
        except BinanceError as e:
            logger.error(f"Ping failed: {e}")
            return False
