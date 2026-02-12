import MetaTrader5 as mt5
import sys

def check_setup():
    print("🔍 CHECKING MT5 LIVE TRADING READINESS...")
    
    # 1. Initialize
    if not mt5.initialize():
        print("❌ MT5 Initialization Failed!")
        print(f"Error: {mt5.last_error()}")
        print("Tip: Make sure MetaTrader 5 is installed and OPEN.")
        return False
        
    # 2. Terminal Info
    term = mt5.terminal_info()
    if not term:
        print("❌ Failed to get Terminal Info")
        return False
        
    print(f"✅ Toolkit Version: {mt5.version()}")
    print(f"✅ Terminal Connected: {term.name} ({term.path})")
    
    if not term.trade_allowed:
        print("❌ ALGO TRADING DISABLED!")
        print("   -> Open MT5")
        print("   -> Click the 'Algo Trading' button in the toolbar so it turns Green (▶)")
        print("   -> Go to Tools > Options > Expert Advisors > Allow Algo Trading")
        return False
    else:
        print("✅ Algo Trading Enabled")
        
    # 3. Account Info
    acc = mt5.account_info()
    if not acc:
        print("❌ Failed to get Account Info (Are you logged in?)")
        return False
        
    print(f"✅ Account: {acc.login} ({acc.name})")
    print(f"✅ Server: {acc.server}")
    print(f"✅ Balance: ${acc.balance}")
    print(f"✅ Leverage: 1:{acc.leverage}")
    
    if acc.trade_mode == mt5.ACCOUNT_TRADE_MODE_DEMO:
        print("✅ DETECTED DEMO ACCOUNT (Safe for Testing)")
    elif acc.trade_mode == mt5.ACCOUNT_TRADE_MODE_REAL:
        print("⚠️ DETECTED REAL ACCOUNT")
        print("   -> Confirm you really want to run this bot on real money.")
        
    print("\n✅ SYSTEM READY. YOU CAN START THE BOT.")
    return True

if __name__ == "__main__":
    check_setup()
