import MetaTrader5 as mt5
import time

def diagnose():
    print("--- STARTING DIAGNOSIS ---")
    
    # 1. Connect
    if not mt5.initialize():
        print(f"❌ Connect Failed: {mt5.last_error()}")
        return
    
    print(f"✅ Connected to: {mt5.terminal_info().name}")
    print(f"✅ Server: {mt5.account_info().server}")
    print(f"✅ Login: {mt5.account_info().login}")
    
    # 2. Check Permissions
    terminal = mt5.terminal_info()
    if not terminal.trade_allowed:
        print("❌ ALGO TRADING DISABLED! Please click the 'Algo Trading' button in MT5.")
    else:
        print("✅ Algo Trading is ENABLED.")
        
    if not mt5.account_info().trade_allowed:
        print("❌ Account Trade Disabled! (Investory Password?)")
    else:
        print("✅ Account Buying/Selling is ENABLED.")

    # 3. Symbol Limits
    print("\n--- SYMBOL CHECK ---")
    symbols = mt5.symbols_get(group="*BTC*")
    btc_symbol = None
    if symbols:
        for s in symbols:
            print(f"Found: {s.name} (Visible: {s.visible})")
            if "BTC" in s.name and "USD" in s.name:
                btc_symbol = s.name
    else:
        print("❌ No BTC symbols found in Market Watch!")
        
    if not btc_symbol:
        # Try generic
        btc_symbol = "BTCUSD"
    
    print(f"\n👉 Target Symbol for Test: {btc_symbol}")
    
    # 4. Attempt Trade
    print("\n--- ATTEMPTING TEST TRADE (0.01 Lot) ---")
    
    # Ensure symbol is selected
    mt5.symbol_select(btc_symbol, True)
    
    tick = mt5.symbol_info_tick(btc_symbol)
    if tick is None:
        print(f"❌ No price data (Tick) for {btc_symbol}. Market closed?")
        return

    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": btc_symbol,
        "volume": 0.01,
        "type": mt5.ORDER_TYPE_BUY,
        "price": tick.ask,
        "sl": 0.0,
        "tp": 0.0,
        "deviation": 20,
        "magic": 123456,
        "comment": "Diagnosis Test",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_FOK, # Try FOK first
    }
    
    # Check if FOK is valid
    info = mt5.symbol_info(btc_symbol)
    if info.filling_mode == 2:
        request["type_filling"] = mt5.ORDER_FILLING_IOC
        print("Changed to IOC filling based on symbol info.")
    
    print("Sending Order...")
    result = mt5.order_send(request)
    
    if result.retcode == mt5.TRADE_RETCODE_DONE:
        print(f"✅ SUCCESS! Order Placed. Ticket: {result.order}")
        print(">> NOW CLOSING IT IMMEDIATELY <<")
        time.sleep(1)
        
        # Close
        close_request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": btc_symbol,
            "volume": 0.01,
            "type": mt5.ORDER_TYPE_SELL,
            "position": result.order,
            "price": mt5.symbol_info_tick(btc_symbol).bid,
            "deviation": 20,
            "magic": 123456,
            "comment": "Diagnosis Close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": request["type_filling"],
        }
        mt5.order_send(close_request)
        print("✅ Closed Test Trade.")
        
    else:
        print(f"❌ FAILED. Retcode: {result.retcode}")
        print(f"Comment: {result.comment}")
        print(f"Description: {mt5.last_error()}")

    mt5.shutdown()

if __name__ == "__main__":
    diagnose()
