import MetaTrader5 as mt5
import pandas as pd
from datetime import datetime
import time

class MT5Bridge:
    def __init__(self):
        self.connected = False
        self._connect()

    def _connect(self):
        """Attempts to initialize the MT5 connection."""
        if not mt5.initialize():
            print("initialize() failed, error code =", mt5.last_error())
            self.connected = False
        else:
            self.connected = True
            print(f"Connected to MT5 Terminal: {mt5.terminal_info()}")

    def get_status(self):
        """Returns connection diagnostics."""
        if not self.connected:
            self._connect()
            
        if not self.connected:
            return {"status": "DISCONNECTED", "error": mt5.last_error()}
            
        terminal = mt5.terminal_info()
        account = mt5.account_info()
        
        return {
            "status": "CONNECTED",
            "algo_trading_allowed": terminal.trade_allowed,
            "account": account.login if account else "UNKNOWN",
            "server": account.server if account else "UNKNOWN",
            "balance": getattr(account, 'balance', 0.0)
        }


    def get_market_data(self, symbol, timeframe=mt5.TIMEFRAME_M15, n=100):
        """
        Fetches the last n candles for a symbol.
        Returns a DataFrame.
        """
        if not self.connected:
            self._connect()
            if not self.connected:
                return None

        rates = mt5.copy_rates_from_pos(symbol, timeframe, 0, n)
        if rates is None:
            print(f"Failed to get data for {symbol}")
            return None

        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df

    def get_positions(self):
        """Returns currently open positions."""
        if not self.connected:
             self._connect()
        
        positions = mt5.positions_get()
        if positions is None:
            return []
        return list(positions)

    def place_order(self, symbol, order_type, lots, sl=0.0, tp=0.0, deviation=20):
        """
        Places a market order.
        order_type: 'BUY' or 'SELL'
        """
        if not self.connected:
            self._connect()

        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            print(f"{symbol} not found")
            return None

        if not symbol_info.visible:
            print(f"{symbol} is not visible, trying to switch on")
            if not mt5.symbol_select(symbol, True):
                print(f"symbol_select({symbol}) failed")
                return None
        
        filling_type = mt5.ORDER_FILLING_FOK
        # Check filling mode
        # SYMBOL_FILLING_FOK = 1, SYMBOL_FILLING_IOC = 2
        mode = symbol_info.filling_mode
        if mode == 1:
            filling_type = mt5.ORDER_FILLING_FOK
        elif mode == 2:
            filling_type = mt5.ORDER_FILLING_IOC
        elif mode == 0: # Some brokers use 0 (ORDER_FILLING_RETURN) or default
             filling_type = mt5.ORDER_FILLING_RETURN
             
        # Log logic
        # print(f"Using filling mode: {filling_type} for {symbol} (Flags: {mode})")


        mt5_type = mt5.ORDER_TYPE_BUY if order_type == 'BUY' else mt5.ORDER_TYPE_SELL
        price = mt5.symbol_info_tick(symbol).ask if order_type == 'BUY' else mt5.symbol_info_tick(symbol).bid

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(lots),
            "type": mt5_type,
            "price": price,
            "sl": float(sl),
            "tp": float(tp),
            "deviation": deviation,
            "magic": 234000,
            "comment": "KimiAgent Order",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": filling_type,
        }

        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            print(f"Order failed: {result.comment} ({result.retcode})")
            return result # Return result to see error code in UI
        
        print(f"Order placed: {result}")
        return result

    def shutdown(self):
        mt5.shutdown()
