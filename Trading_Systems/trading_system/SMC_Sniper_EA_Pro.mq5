//+------------------------------------------------------------------+
//|                                       SMC_Sniper_EA_Pro.mq5      |
//|                                       Kimi 2.5 Learning Agent    |
//|                   SMC + Trailing Stop + Break Even               |
//+------------------------------------------------------------------+
#property copyright "Kimi Trading System"
#property version   "3.0"
#property strict

//--- Input Parameters
input group "=== Trade Settings ==="
input double   LotSize           = 0.01;     // Lot Size
input int      StopLossPips      = 300;      // Stop Loss (Points)
input int      TakeProfitPips    = 600;      // Take Profit (Points)
input int      MagicNumber       = 234000;   // Magic Number

input group "=== Trailing Stop ==="
input bool     UseTrailingStop   = true;     // Enable Trailing Stop
input int      TrailingStart     = 200;      // Start Trail After (Points)
input int      TrailingStep      = 100;      // Trailing Step (Points)

input group "=== Break Even ==="
input bool     UseBreakEven      = true;     // Enable Break Even
input int      BreakEvenStart    = 150;      // Move SL to BE After (Points)
input int      BreakEvenProfit   = 10;       // Lock In Profit (Points)

input group "=== SMC Strategy ==="
input int      LookbackPeriod    = 15;       // Lookback for Highs/Lows
input double   DisplacementMult  = 1.5;      // Displacement Multiplier
input bool     EnableScalping    = true;     // Enable RSI Scalping
input int      RSI_Period        = 14;       // RSI Period
input int      RSI_Oversold      = 20;       // RSI Oversold
input int      RSI_Overbought    = 80;       // RSI Overbought

//--- Global Variables
int rsiHandle;
double rsiBuffer[];

//+------------------------------------------------------------------+
//| Expert initialization                                              |
//+------------------------------------------------------------------+
int OnInit()
{
    rsiHandle = iRSI(_Symbol, PERIOD_CURRENT, RSI_Period, PRICE_CLOSE);
    if(rsiHandle == INVALID_HANDLE)
    {
        Print("Failed to create RSI indicator");
        return(INIT_FAILED);
    }
    
    ArraySetAsSeries(rsiBuffer, true);
    
    Print("=== SMC SNIPER EA PRO v3.0 ===");
    Print("Trailing Stop: ", UseTrailingStop ? "ON" : "OFF");
    Print("Break Even: ", UseBreakEven ? "ON" : "OFF");
    
    return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization                                            |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
    if(rsiHandle != INVALID_HANDLE)
        IndicatorRelease(rsiHandle);
}

//+------------------------------------------------------------------+
//| Expert tick function                                               |
//+------------------------------------------------------------------+
void OnTick()
{
    // Manage existing positions (Trailing + BE)
    ManagePositions();
    
    // Only check for new trades on new bar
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
    
    if(signal == 1)
        ExecuteBuy();
    else if(signal == -1)
        ExecuteSell();
}

//+------------------------------------------------------------------+
//| Manage Positions - Trailing Stop & Break Even                      |
//+------------------------------------------------------------------+
void ManagePositions()
{
    double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
    
    for(int i = PositionsTotal() - 1; i >= 0; i--)
    {
        ulong ticket = PositionGetTicket(i);
        if(!PositionSelectByTicket(ticket))
            continue;
            
        if(PositionGetString(POSITION_SYMBOL) != _Symbol)
            continue;
        if(PositionGetInteger(POSITION_MAGIC) != MagicNumber)
            continue;
        
        double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
        double currentSL = PositionGetDouble(POSITION_SL);
        double currentTP = PositionGetDouble(POSITION_TP);
        long posType = PositionGetInteger(POSITION_TYPE);
        
        double currentPrice = (posType == POSITION_TYPE_BUY) ? 
                              SymbolInfoDouble(_Symbol, SYMBOL_BID) : 
                              SymbolInfoDouble(_Symbol, SYMBOL_ASK);
        
        double newSL = currentSL;
        
        // === BUY Position ===
        if(posType == POSITION_TYPE_BUY)
        {
            double profit = currentPrice - openPrice;
            
            // Break Even
            if(UseBreakEven && profit >= BreakEvenStart * point)
            {
                double beSL = openPrice + BreakEvenProfit * point;
                if(currentSL < beSL)
                    newSL = beSL;
            }
            
            // Trailing Stop
            if(UseTrailingStop && profit >= TrailingStart * point)
            {
                double trailSL = currentPrice - TrailingStep * point;
                if(trailSL > newSL)
                    newSL = trailSL;
            }
        }
        
        // === SELL Position ===
        else if(posType == POSITION_TYPE_SELL)
        {
            double profit = openPrice - currentPrice;
            
            // Break Even
            if(UseBreakEven && profit >= BreakEvenStart * point)
            {
                double beSL = openPrice - BreakEvenProfit * point;
                if(currentSL > beSL || currentSL == 0)
                    newSL = beSL;
            }
            
            // Trailing Stop
            if(UseTrailingStop && profit >= TrailingStart * point)
            {
                double trailSL = currentPrice + TrailingStep * point;
                if(trailSL < newSL || currentSL == 0)
                    newSL = trailSL;
            }
        }
        
        // Modify if SL changed
        if(newSL != currentSL && newSL != 0)
        {
            MqlTradeRequest request = {};
            MqlTradeResult result = {};
            
            request.action = TRADE_ACTION_SLTP;
            request.position = ticket;
            request.symbol = _Symbol;
            request.sl = NormalizeDouble(newSL, _Digits);
            request.tp = currentTP;
            
            if(OrderSend(request, result))
            {
                if(result.retcode == TRADE_RETCODE_DONE)
                    Print("🔄 SL Updated to: ", newSL);
            }
        }
    }
}

//+------------------------------------------------------------------+
//| SMC Analysis                                                       |
//+------------------------------------------------------------------+
int AnalyzeSMC()
{
    MqlRates rates[];
    ArraySetAsSeries(rates, true);
    
    if(CopyRates(_Symbol, PERIOD_CURRENT, 0, LookbackPeriod + 5, rates) < LookbackPeriod + 5)
        return 0;
    
    double c1_open  = rates[1].open;
    double c1_close = rates[1].close;
    double c1_high  = rates[1].high;
    double c1_low   = rates[1].low;
    
    double c2_high  = rates[2].high;
    double c2_low   = rates[2].low;
    
    // Average Body
    double totalBody = 0;
    for(int i = 2; i < LookbackPeriod + 2; i++)
        totalBody += MathAbs(rates[i].close - rates[i].open);
    double avgBody = totalBody / LookbackPeriod;
    
    // Displacement Check
    double c1_body = MathAbs(c1_close - c1_open);
    bool isDisplacement = (c1_body > avgBody * DisplacementMult);
    
    if(isDisplacement)
    {
        // Find Liquidity Levels
        double recentHigh = rates[3].high;
        double recentLow  = rates[3].low;
        
        for(int i = 3; i < LookbackPeriod; i++)
        {
            if(rates[i].high > recentHigh) recentHigh = rates[i].high;
            if(rates[i].low < recentLow)   recentLow  = rates[i].low;
        }
        
        // BULLISH
        if(c1_close > c1_open && (c1_low < recentLow || c2_low < recentLow))
        {
            Print("🔥 BULLISH SWEEP + DISPLACEMENT");
            return 1;
        }
        
        // BEARISH
        if(c1_close < c1_open && (c1_high > recentHigh || c2_high > recentHigh))
        {
            Print("🔥 BEARISH SWEEP + DISPLACEMENT");
            return -1;
        }
    }
    
    // RSI Scalping Fallback
    if(EnableScalping)
    {
        if(CopyBuffer(rsiHandle, 0, 0, 3, rsiBuffer) > 0)
        {
            if(rsiBuffer[1] < RSI_Oversold) return 1;
            if(rsiBuffer[1] > RSI_Overbought) return -1;
        }
    }
    
    return 0;
}

//+------------------------------------------------------------------+
//| Execute Buy                                                        |
//+------------------------------------------------------------------+
void ExecuteBuy()
{
    double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
    double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
    
    MqlTradeRequest request = {};
    MqlTradeResult result = {};
    
    request.action = TRADE_ACTION_DEAL;
    request.symbol = _Symbol;
    request.volume = LotSize;
    request.type = ORDER_TYPE_BUY;
    request.price = ask;
    request.sl = ask - StopLossPips * point;
    request.tp = ask + TakeProfitPips * point;
    request.deviation = 10;
    request.magic = MagicNumber;
    request.comment = "SMC Pro BUY";
    request.type_filling = GetFillingMode();
    
    if(OrderSend(request, result) && result.retcode == TRADE_RETCODE_DONE)
        Print("✅ BUY @ ", ask);
    else
        Print("❌ BUY Failed: ", result.retcode);
}

//+------------------------------------------------------------------+
//| Execute Sell                                                       |
//+------------------------------------------------------------------+
void ExecuteSell()
{
    double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
    double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
    
    MqlTradeRequest request = {};
    MqlTradeResult result = {};
    
    request.action = TRADE_ACTION_DEAL;
    request.symbol = _Symbol;
    request.volume = LotSize;
    request.type = ORDER_TYPE_SELL;
    request.price = bid;
    request.sl = bid + StopLossPips * point;
    request.tp = bid - TakeProfitPips * point;
    request.deviation = 10;
    request.magic = MagicNumber;
    request.comment = "SMC Pro SELL";
    request.type_filling = GetFillingMode();
    
    if(OrderSend(request, result) && result.retcode == TRADE_RETCODE_DONE)
        Print("✅ SELL @ ", bid);
    else
        Print("❌ SELL Failed: ", result.retcode);
}

//+------------------------------------------------------------------+
//| Check for open position                                            |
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
                return true;
        }
    }
    return false;
}

//+------------------------------------------------------------------+
//| Get filling mode                                                   |
//+------------------------------------------------------------------+
ENUM_ORDER_TYPE_FILLING GetFillingMode()
{
    long mode = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
    if((mode & SYMBOL_FILLING_FOK) != 0) return ORDER_FILLING_FOK;
    if((mode & SYMBOL_FILLING_IOC) != 0) return ORDER_FILLING_IOC;
    return ORDER_FILLING_RETURN;
}
//+------------------------------------------------------------------+
