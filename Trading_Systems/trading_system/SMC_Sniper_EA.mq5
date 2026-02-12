//+------------------------------------------------------------------+
//|                                            SMC_Sniper_EA.mq5     |
//|                                       Kimi 2.5 Learning Agent    |
//|                        SMC Strategy: Liquidity + Displacement    |
//+------------------------------------------------------------------+
#property copyright "Kimi Trading System"
#property version   "2.5"
#property strict

//--- Input Parameters
input double   LotSize           = 0.01;     // Lot Size
input int      StopLossPips      = 300;      // Stop Loss (Points)
input int      TakeProfitPips    = 600;      // Take Profit (Points)
input int      LookbackPeriod    = 15;       // Lookback for Highs/Lows
input double   DisplacementMult  = 1.5;      // Displacement Multiplier
input int      MagicNumber       = 234000;   // Magic Number
input bool     EnableScalping    = true;     // Enable Scalping Mode
input int      RSI_Period        = 14;       // RSI Period
input int      RSI_Oversold      = 20;       // RSI Oversold Level
input int      RSI_Overbought    = 80;       // RSI Overbought Level

//--- Global Variables
int rsiHandle;
double rsiBuffer[];

//+------------------------------------------------------------------+
//| Expert initialization function                                     |
//+------------------------------------------------------------------+
int OnInit()
{
    // Initialize RSI indicator
    rsiHandle = iRSI(_Symbol, PERIOD_CURRENT, RSI_Period, PRICE_CLOSE);
    if(rsiHandle == INVALID_HANDLE)
    {
        Print("Failed to create RSI indicator");
        return(INIT_FAILED);
    }
    
    ArraySetAsSeries(rsiBuffer, true);
    
    Print("=== SMC SNIPER EA INITIALIZED ===");
    Print("Symbol: ", _Symbol);
    Print("Lot Size: ", LotSize);
    Print("SL: ", StopLossPips, " | TP: ", TakeProfitPips);
    
    return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                   |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
    if(rsiHandle != INVALID_HANDLE)
        IndicatorRelease(rsiHandle);
    Print("=== SMC SNIPER EA STOPPED ===");
}

//+------------------------------------------------------------------+
//| Expert tick function                                               |
//+------------------------------------------------------------------+
void OnTick()
{
    // Only trade on new bar
    static datetime lastBarTime = 0;
    datetime currentBarTime = iTime(_Symbol, PERIOD_CURRENT, 0);
    
    if(lastBarTime == currentBarTime)
        return;
    lastBarTime = currentBarTime;
    
    // Check if we already have a position
    if(HasOpenPosition())
        return;
    
    // Analyze for signal
    int signal = AnalyzeSMC();
    
    // Execute if signal found
    if(signal == 1) // BUY
    {
        ExecuteBuy();
    }
    else if(signal == -1) // SELL
    {
        ExecuteSell();
    }
}

//+------------------------------------------------------------------+
//| SMC Analysis - Liquidity Sweep + Displacement                      |
//+------------------------------------------------------------------+
int AnalyzeSMC()
{
    // Get recent candles
    MqlRates rates[];
    ArraySetAsSeries(rates, true);
    
    if(CopyRates(_Symbol, PERIOD_CURRENT, 0, LookbackPeriod + 5, rates) < LookbackPeriod + 5)
        return 0;
    
    // Current and Previous Candles
    double c1_open  = rates[1].open;
    double c1_close = rates[1].close;
    double c1_high  = rates[1].high;
    double c1_low   = rates[1].low;
    
    double c2_open  = rates[2].open;
    double c2_close = rates[2].close;
    double c2_high  = rates[2].high;
    double c2_low   = rates[2].low;
    
    // Calculate Average Body Size
    double totalBody = 0;
    for(int i = 2; i < LookbackPeriod + 2; i++)
    {
        totalBody += MathAbs(rates[i].close - rates[i].open);
    }
    double avgBody = totalBody / LookbackPeriod;
    
    // Check for Displacement Candle
    double c1_body = MathAbs(c1_close - c1_open);
    bool isDisplacement = (c1_body > avgBody * DisplacementMult);
    
    if(isDisplacement)
    {
        Print("📊 Displacement Detected! Body: ", c1_body, " > Avg: ", avgBody);
        
        // Find Recent Highs and Lows (Liquidity Levels)
        double recentHigh = rates[3].high;
        double recentLow  = rates[3].low;
        
        for(int i = 3; i < LookbackPeriod; i++)
        {
            if(rates[i].high > recentHigh) recentHigh = rates[i].high;
            if(rates[i].low < recentLow)   recentLow  = rates[i].low;
        }
        
        // BULLISH: Swept Low + Displacement Up
        if(c1_close > c1_open)  // Bullish candle
        {
            // Check if low was swept
            if(c1_low < recentLow || c2_low < recentLow)
            {
                Print("🔥 BULLISH SWEEP: Liquidity grabbed below ", recentLow);
                return 1; // BUY
            }
        }
        
        // BEARISH: Swept High + Displacement Down
        if(c1_close < c1_open)  // Bearish candle
        {
            // Check if high was swept
            if(c1_high > recentHigh || c2_high > recentHigh)
            {
                Print("🔥 BEARISH SWEEP: Liquidity grabbed above ", recentHigh);
                return -1; // SELL
            }
        }
    }
    
    // Scalping Fallback: RSI Extreme
    if(EnableScalping)
    {
        if(CopyBuffer(rsiHandle, 0, 0, 3, rsiBuffer) > 0)
        {
            double rsi = rsiBuffer[1];
            
            if(rsi < RSI_Oversold)
            {
                Print("📈 RSI Oversold: ", rsi, " - Scalp BUY");
                return 1;
            }
            else if(rsi > RSI_Overbought)
            {
                Print("📉 RSI Overbought: ", rsi, " - Scalp SELL");
                return -1;
            }
        }
    }
    
    return 0; // No signal
}

//+------------------------------------------------------------------+
//| Execute Buy Order                                                  |
//+------------------------------------------------------------------+
void ExecuteBuy()
{
    double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
    double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
    
    double sl = ask - StopLossPips * point;
    double tp = ask + TakeProfitPips * point;
    
    MqlTradeRequest request = {};
    MqlTradeResult  result  = {};
    
    request.action    = TRADE_ACTION_DEAL;
    request.symbol    = _Symbol;
    request.volume    = LotSize;
    request.type      = ORDER_TYPE_BUY;
    request.price     = ask;
    request.sl        = sl;
    request.tp        = tp;
    request.deviation = 10;
    request.magic     = MagicNumber;
    request.comment   = "SMC Sniper BUY";
    
    // Get filling mode
    ENUM_ORDER_TYPE_FILLING filling = GetFillingMode();
    request.type_filling = filling;
    
    if(OrderSend(request, result))
    {
        if(result.retcode == TRADE_RETCODE_DONE)
        {
            Print("✅ BUY Order Executed @ ", ask, " | SL: ", sl, " | TP: ", tp);
        }
        else
        {
            Print("❌ BUY Failed: ", result.retcode, " - ", result.comment);
        }
    }
}

//+------------------------------------------------------------------+
//| Execute Sell Order                                                 |
//+------------------------------------------------------------------+
void ExecuteSell()
{
    double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
    double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
    
    double sl = bid + StopLossPips * point;
    double tp = bid - TakeProfitPips * point;
    
    MqlTradeRequest request = {};
    MqlTradeResult  result  = {};
    
    request.action    = TRADE_ACTION_DEAL;
    request.symbol    = _Symbol;
    request.volume    = LotSize;
    request.type      = ORDER_TYPE_SELL;
    request.price     = bid;
    request.sl        = sl;
    request.tp        = tp;
    request.deviation = 10;
    request.magic     = MagicNumber;
    request.comment   = "SMC Sniper SELL";
    
    ENUM_ORDER_TYPE_FILLING filling = GetFillingMode();
    request.type_filling = filling;
    
    if(OrderSend(request, result))
    {
        if(result.retcode == TRADE_RETCODE_DONE)
        {
            Print("✅ SELL Order Executed @ ", bid, " | SL: ", sl, " | TP: ", tp);
        }
        else
        {
            Print("❌ SELL Failed: ", result.retcode, " - ", result.comment);
        }
    }
}

//+------------------------------------------------------------------+
//| Check for open positions                                           |
//+------------------------------------------------------------------+
bool HasOpenPosition()
{
    for(int i = PositionsTotal() - 1; i >= 0; i--)
    {
        ulong ticket = PositionGetTicket(i);
        if(PositionSelectByTicket(ticket))
        {
            if(PositionGetString(POSITION_SYMBOL) == _Symbol && 
               PositionGetInteger(POSITION_MAGIC) == MagicNumber)
            {
                return true;
            }
        }
    }
    return false;
}

//+------------------------------------------------------------------+
//| Get correct filling mode for broker                                |
//+------------------------------------------------------------------+
ENUM_ORDER_TYPE_FILLING GetFillingMode()
{
    long filling_mode = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
    
    if((filling_mode & SYMBOL_FILLING_FOK) != 0)
        return ORDER_FILLING_FOK;
    if((filling_mode & SYMBOL_FILLING_IOC) != 0)
        return ORDER_FILLING_IOC;
    
    return ORDER_FILLING_RETURN;
}
//+------------------------------------------------------------------+
