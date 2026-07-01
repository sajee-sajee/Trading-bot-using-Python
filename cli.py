import os
import sys
import argparse
from dotenv import load_dotenv

# Import components from our package
from bot.logging_config import logger
from bot.client import BinanceFuturesClient, BinanceError
from bot.orders import place_order, format_order_summary
from bot import validators

def setup_arg_parser():
    """Defines command line arguments."""
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet (USDT-M) Trading Bot CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Place a Market Buy order
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Place a Limit Sell order
  python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 2000

  # Place a Stop Market Sell order
  python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 45000

If run with no arguments, the bot launches an interactive wizard.
"""
    )
    parser.add_argument("--symbol", help="Trading pair (e.g. BTCUSDT)")
    parser.add_argument("--side", choices=["BUY", "SELL"], help="Order side (BUY or SELL)")
    parser.add_argument("--type", choices=["MARKET", "LIMIT", "STOP_MARKET"], help="Order type")
    parser.add_argument("--quantity", type=float, help="Order quantity")
    parser.add_argument("--price", type=float, help="Price (required for LIMIT)")
    parser.add_argument("--stop-price", type=float, help="Stop price (required for STOP_MARKET)")
    parser.add_argument("--test-connection", action="store_true", help="Ping the Binance server and exit")
    return parser

def prompt_interactive(prompt_text, validator_func, default_val=None):
    """Utility to prompt user for input with interactive loops and validation."""
    while True:
        try:
            user_in = input(prompt_text).strip()
            if not user_in and default_val is not None:
                return default_val
            if user_in.lower() == "exit":
                print("\n[!] Operation cancelled by user.")
                sys.exit(0)
            return validator_func(user_in)
        except ValueError as e:
            print(f"    [Error] {e} Please try again (or type 'exit' to abort).")

def run_interactive_wizard():
    """Runs a step-by-step interactive command-line wizard."""
    print("\n" + "=" * 55)
    print("      BINANCE FUTURES TESTNET ORDER WIZARD")
    print("=" * 55)
    print("Note: Type 'exit' at any prompt to cancel.")

    symbol = prompt_interactive(
        "Enter Symbol (e.g. BTCUSDT, default: BTCUSDT): ",
        validators.validate_symbol,
        default_val="BTCUSDT"
    )

    side = prompt_interactive(
        "Enter Side (BUY or SELL): ",
        validators.validate_side
    )

    order_type = prompt_interactive(
        "Enter Order Type (MARKET, LIMIT, or STOP_MARKET): ",
        validators.validate_order_type
    )

    quantity = prompt_interactive(
        "Enter Quantity (positive float): ",
        validators.validate_quantity
    )

    price = None
    if order_type == "LIMIT":
        price = prompt_interactive(
            "Enter Limit Price (positive float): ",
            lambda val: validators.validate_price(val, is_required=True)
        )

    stop_price = None
    if order_type == "STOP_MARKET":
        stop_price = prompt_interactive(
            "Enter Trigger Stop Price (positive float): ",
            lambda val: validators.validate_stop_price(val, is_required=True)
        )

    return {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
        "price": price,
        "stop_price": stop_price
    }

def print_result_panel(success: bool, order_args: dict, result_details: dict = None, error_msg: str = None):
    """Prints a beautiful summary of the transaction."""
    print("\n" + "=" * 55)
    print("                 TRANSACTION SUMMARY")
    print("=" * 55)
    print(f"Request Symbol:  {order_args.get('symbol')}")
    print(f"Request Side:    {order_args.get('side')}")
    print(f"Request Type:    {order_args.get('type')}")
    print(f"Request Qty:     {order_args.get('quantity')}")
    if order_args.get("price"):
        print(f"Request Price:   {order_args.get('price')}")
    if order_args.get("stop_price"):
        print(f"Request StopPx:  {order_args.get('stop_price')}")
    print("-" * 55)
    
    if success and result_details:
        print(f"\033[92mStatus:          SUCCESS\033[0m")
        print(f"Order ID:        {result_details.get('orderId')}")
        print(f"API Status:      {result_details.get('status')}")
        print(f"Executed Qty:    {result_details.get('executedQty')} / {result_details.get('origQty')}")
        print(f"Avg Price:       {result_details.get('avgPrice')}")
    else:
        print(f"\033[91mStatus:          FAILED\033[0m")
        print(f"Error Message:   {error_msg}")
    print("=" * 55 + "\n")

def main():
    # Load settings from environment/dotenv
    load_dotenv()
    
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")

    # If environment variables are empty, we check if they are in the execution folder
    parser = setup_arg_parser()
    args = parser.parse_args()

    # Create the API client
    client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)

    # Ping connection if requested
    if args.test_connection:
        print("[*] Pinging Binance Futures Testnet server...")
        if client.ping():
            print("\033[92m[+] Connection test successful! Testnet is online.\033[0m")
            sys.exit(0)
        else:
            print("\033[91m[-] Connection test failed. Check internet or API credentials.\033[0m")
            sys.exit(1)

    # Check if CLI parameters are provided. If none, launch the interactive wizard
    has_cli_args = any([args.symbol, args.side, args.type, args.quantity, args.price, args.stop_price])
    
    if not has_cli_args:
        try:
            order_params = run_interactive_wizard()
        except KeyboardInterrupt:
            print("\n\n[!] Interrupted by user. Exiting.")
            sys.exit(0)
    else:
        # Standard CLI execution: Validate manual inputs
        try:
            symbol = validators.validate_symbol(args.symbol)
            side = validators.validate_side(args.side)
            order_type = validators.validate_order_type(args.type)
            quantity = validators.validate_quantity(args.quantity)
            
            price = None
            if order_type == "LIMIT":
                price = validators.validate_price(args.price, is_required=True)
                
            stop_price = None
            if order_type == "STOP_MARKET":
                stop_price = validators.validate_stop_price(args.stop_price, is_required=True)
                
            order_params = {
                "symbol": symbol,
                "side": side,
                "type": order_type,
                "quantity": quantity,
                "price": price,
                "stop_price": stop_price
            }
        except ValueError as e:
            print(f"\033[91m[-] Input Validation Error: {e}\033[0m")
            parser.print_usage()
            sys.exit(1)

    # Double check API Keys before attempting order
    if not api_key or not api_secret:
        print("\n\033[93m[!] Warning: API credentials not found in env variables or .env file.")
        print("Please configure BINANCE_API_KEY and BINANCE_API_SECRET.\033[0m")
        if not has_cli_args:
            # If interactive, give opportunity to enter them directly
            api_key = input("Enter Binance Testnet API Key: ").strip()
            api_secret = input("Enter Binance Testnet API Secret: ").strip()
            if not api_key or not api_secret:
                print("\033[91m[-] Cannot proceed without API credentials.\033[0m")
                sys.exit(1)
            # Recreate client with new credentials
            client = BinanceFuturesClient(api_key=api_key, api_secret=api_secret)
        else:
            sys.exit(1)

    print(f"\n[*] Submitting {order_params['type']} order for {order_params['quantity']} {order_params['symbol']}...")
    
    try:
        raw_response = place_order(
            client=client,
            symbol=order_params["symbol"],
            side=order_params["side"],
            order_type=order_params["type"],
            quantity=order_params["quantity"],
            price=order_params["price"],
            stop_price=order_params["stop_price"]
        )
        
        # Format and display response summary
        summary = format_order_summary(raw_response)
        print_result_panel(success=True, order_args=order_params, result_details=summary)
        
    except BinanceError as e:
        print_result_panel(success=False, order_args=order_params, error_msg=str(e))
        sys.exit(1)
    except Exception as e:
        logger.exception("An unexpected critical error occurred:")
        print_result_panel(success=False, order_args=order_params, error_msg=f"Unexpected Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
