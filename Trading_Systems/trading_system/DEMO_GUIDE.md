# 🦅 Kimi Trading Agent - Serious Demo Setup

This guide will help you connect the AI directly to your MetaTrader 5 (MT5) **Demo Account**.

## 1. Prerequisites (The "Better PC")
You need to move the `trading_system` folder to your trading computer.
1.  **Install Python:** [Download Here](https://www.python.org/downloads/)
2.  **Install MetaTrader 5:** Download from your broker (e.g., IC Markets, FTMO, Deriv, or MetaQuotes).
3.  **Install Libraries:**
    Open terminal in the folder and run:
    ```bash
    pip install streamlit pandas MetaTrader5 plotly yfinance
    ```

## 2. Prepare MT5 for AI Control
The bot cannot trade unless you explicitly allow it.
1.  Open **MetaTrader 5**.
2.  Log in to your **Demo Account**.
3.  **Enable Algo Trading:**
    *   Look at the top toolbar. Find the **"Algo Trading"** button.
    *   Click it until it has a Green "Play" icon (▶).
4.  **Allow DLL/External:**
    *   Go to **Tools** -> **Options** -> **Expert Advisors**.
    *   Check **"Allow Algo Trading"**.
    *   Check **"Allow DLL imports"** (Sometimes needed for Python bridge).

## 3. Verify Connection
Before risking virtual money, run this checker script:
```bash
python check_setup.py
```
It will tell you if "Algo Trading" is enabled or if the connection is failing.

## 4. Run the Bot (Live Dashboard)
Run the AI Brain with the dashboard:
```bash
streamlit run app.py
```
*   A browser window will open.
*   **Status** on left should say "Connected".
*   **Balance** should verify your demo funds.
*   Select your Symbol (e.g., `BTCUSD` or `XAUUSD`).
*   **IMPORTANT:** Start with **0.01 Lot Size**.
*   Click **"Start Trading"**.

## 5. Is it working?
*   Look at the "Agent Thoughts" log on the dashboard.
*   It will print analysis every 15 seconds.
*   "Executing BUY/SELL" means it likes the setup.
*   Check the "Trade" tab in MT5 to see the open positions.

## ⚠️ Safety Rules
*   **NEVER** run this on a Real Account first. Always start with Demo.
*   If it goes crazy, click **"Stop Trading"** on the dashboard or **Close MT5**.
