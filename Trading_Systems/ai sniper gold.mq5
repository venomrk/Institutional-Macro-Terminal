//+------------------------------------------------------------------+
//|                                             ai sniper gold.mq5   |
//|                        Lakshmi - Low Volatility Range Breakout   |
//|                              Converted from TradingView Pine v6  |
//+------------------------------------------------------------------+
#property copyright "Lakshmi LVRB"
#property link      ""
#property version   "2.00"

#include <Trade\Trade.mqh>

//====================================================
// Enumerations (must be before inputs that use them)
//====================================================
enum ENUM_BREAKOUT_MODE
{
   BREAKOUT_WICK  = 0,  // Wick + Close
   BREAKOUT_CLOSE = 1   // Close Only
};

//====================================================
// Input Parameters
//====================================================
input group "=== Low Volatility Range ==="
input int    InpVolatilityWindow   = 20;      // Volatility Window (SMA)
input double InpTRMultiplier       = 1.00;    // TR <= avgTR ×
input double InpBodyMultiplier     = 1.10;    // Body <= avgBody ×
input bool   InpUseBodyFilter      = true;    // Use body filter
input int    InpMinBarsInBox       = 6;       // Min bars in 1 box
input double InpMinLowVolFraction  = 0.65;    // Min low-vol fraction in box
input int    InpGapMaxBars         = 5;       // Allowed consecutive non-low-vol bars
input double InpHeightMultiplier   = 1.5;     // Max box height = baseATR ×

input group "=== Breakout Settings ==="
input ENUM_BREAKOUT_MODE InpBreakoutMode = BREAKOUT_WICK; // Breakout Mode
input double InpBreakoutBodyMult   = 1.0;     // Breakout body multiplier (1.0 = OFF)
input bool   InpRequireCandleColor = false;   // Require candle direction

input group "=== Risk Management ==="
input double InpRiskPercent        = 1.0;     // Risk % of balance per trade
input double InpSLMultiplier       = 1.0;     // SL = range height ×
input double InpTPMultiplier       = 2.0;     // TP = range height ×
input int    InpMaxSpreadPoints    = 100;     // Max spread allowed (points)
input double InpFixedLots          = 0.01;    // Fixed lot size (if risk calc fails)

input group "=== Trade Settings ==="
input ulong  InpMagicNumber        = 202602;  // Magic Number
input string InpTradeComment       = "LVRB";  // Trade Comment
input bool   InpAllowMultipleTrades = false;  // Allow multiple trades
input bool   InpDebugMode          = true;    // Enable debug prints

//====================================================
// Global Variables
//====================================================
CTrade         g_trade;

// Persistent state for range tracking
bool           g_inSeq         = false;
bool           g_qualified     = false;
int            g_startIdx      = 0;
int            g_totalBars     = 0;
int            g_goodBars      = 0;
int            g_failStreak    = 0;
double         g_rngHi         = 0;
double         g_rngLo         = 0;
double         g_baseATR       = 0;
double         g_baseBody      = 0;

// Bar tracking
datetime       g_lastBarTime   = 0;
int            g_barCount      = 0;

//+------------------------------------------------------------------+
//| Expert initialization function                                     |
//+------------------------------------------------------------------+
int OnInit()
{
   // Validate inputs
   if(InpVolatilityWindow < 5)
   {
      Print("Error: Volatility Window must be >= 5");
      return INIT_PARAMETERS_INCORRECT;
   }
   
   if(InpMinBarsInBox < 2)
   {
      Print("Error: Min bars in box must be >= 2");
      return INIT_PARAMETERS_INCORRECT;
   }
   
   if(InpRiskPercent <= 0 || InpRiskPercent > 100)
   {
      Print("Error: Risk percent must be between 0 and 100");
      return INIT_PARAMETERS_INCORRECT;
   }
   
   // Initialize trade object
   g_trade.SetExpertMagicNumber(InpMagicNumber);
   g_trade.SetDeviationInPoints(50);
   
   // Try different filling modes
   ENUM_ORDER_TYPE_FILLING filling = ORDER_FILLING_FOK;
   if(!IsFillingTypeAllowed(_Symbol, filling))
   {
      filling = ORDER_FILLING_IOC;
      if(!IsFillingTypeAllowed(_Symbol, filling))
      {
         filling = ORDER_FILLING_RETURN;
      }
   }
   g_trade.SetTypeFilling(filling);
   
   // Reset state
   ResetState();
   
   Print("===========================================");
   Print("Lakshmi LVRB EA v2.0 initialized");
   Print("Symbol: ", _Symbol, " | Timeframe: ", EnumToString(Period()));
   Print("Filling mode: ", EnumToString(filling));
   Print("===========================================");
   
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Check if filling type is allowed                                   |
//+------------------------------------------------------------------+
bool IsFillingTypeAllowed(string symbol, ENUM_ORDER_TYPE_FILLING fill_type)
{
   int filling = (int)SymbolInfoInteger(symbol, SYMBOL_FILLING_MODE);
   return ((filling & fill_type) == fill_type);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                   |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   Print("Lakshmi LVRB EA deinitialized. Reason: ", reason);
}

//+------------------------------------------------------------------+
//| Expert tick function                                               |
//+------------------------------------------------------------------+
void OnTick()
{
   // Check for new bar
   datetime currentBarTime = iTime(_Symbol, PERIOD_CURRENT, 0);
   bool isNewBar = (currentBarTime != g_lastBarTime);
   
   if(isNewBar)
   {
      g_lastBarTime = currentBarTime;
      g_barCount++;
      
      // Need enough bars for calculations
      int totalBars = Bars(_Symbol, PERIOD_CURRENT);
      if(totalBars < InpVolatilityWindow + 10)
      {
         if(InpDebugMode) Print("Not enough bars: ", totalBars);
         return;
      }
      
      // Check spread
      long spread = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
      if(spread > InpMaxSpreadPoints)
      {
         if(InpDebugMode) Print("Spread too high: ", spread);
         return;
      }
      
      // Check if we already have a position (if not allowing multiple)
      if(!InpAllowMultipleTrades && HasOpenPosition())
      {
         if(InpDebugMode) Print("Position already open");
         return;
      }
      
      // Process on confirmed bar close
      ProcessBar();
   }
}

//+------------------------------------------------------------------+
//| Main bar processing logic                                          |
//+------------------------------------------------------------------+
void ProcessBar()
{
   // Get last closed bar data (bar index 1)
   double high1   = iHigh(_Symbol, PERIOD_CURRENT, 1);
   double low1    = iLow(_Symbol, PERIOD_CURRENT, 1);
   double open1   = iOpen(_Symbol, PERIOD_CURRENT, 1);
   double close1  = iClose(_Symbol, PERIOD_CURRENT, 1);
   
   // Get bar before that for TR calculation
   double close2  = iClose(_Symbol, PERIOD_CURRENT, 2);
   
   // Calculate volatility metrics
   double tr1 = CalculateTR(high1, low1, close2);
   double avgTR = CalculateSMA_TR(1, InpVolatilityWindow);
   
   double body1 = MathAbs(close1 - open1);
   double avgBody = CalculateSMA_Body(1, InpVolatilityWindow);
   
   // Determine if bar is low volatility
   bool lvTR = (avgTR > 0) && (tr1 <= avgTR * InpTRMultiplier);
   bool lvBody = (!InpUseBodyFilter) || ((avgBody > 0) && (body1 <= avgBody * InpBodyMultiplier));
   bool isLowVol = lvTR && lvBody;
   
   int minGoodBars = (int)MathCeil(InpMinBarsInBox * InpMinLowVolFraction);
   
   if(InpDebugMode)
   {
      Print("Bar ", g_barCount, " | TR=", DoubleToString(tr1, 5), 
            " avgTR=", DoubleToString(avgTR, 5),
            " | Body=", DoubleToString(body1, 5), 
            " avgBody=", DoubleToString(avgBody, 5),
            " | LowVol=", isLowVol,
            " | InSeq=", g_inSeq, " Qual=", g_qualified);
   }
   
   //====================================================
   // PRIORITY 1: Check for breakout FIRST (before range update)
   //====================================================
   if(g_qualified && g_rngHi > 0 && g_rngLo > 0)
   {
      bool upWickPierce = (high1 > g_rngHi);
      bool dnWickPierce = (low1 < g_rngLo);
      bool upCloseOut   = (close1 > g_rngHi);
      bool dnCloseOut   = (close1 < g_rngLo);
      
      bool upCond = (InpBreakoutMode == BREAKOUT_WICK) ? (upWickPierce && upCloseOut) : upCloseOut;
      bool dnCond = (InpBreakoutMode == BREAKOUT_WICK) ? (dnWickPierce && dnCloseOut) : dnCloseOut;
      
      bool bigOk = (InpBreakoutBodyMult <= 1.0) || ((g_baseBody > 0) && (body1 >= g_baseBody * InpBreakoutBodyMult));
      bool dirOkUp = InpRequireCandleColor ? (close1 > open1) : true;
      bool dirOkDn = InpRequireCandleColor ? (close1 < open1) : true;
      
      bool bullBreak = upCond && bigOk && dirOkUp;
      bool bearBreak = dnCond && bigOk && dirOkDn;
      
      if(InpDebugMode)
      {
         Print("  Breakout check: High=", high1, " Low=", low1, " Close=", close1,
               " | RngHi=", g_rngHi, " RngLo=", g_rngLo,
               " | upCond=", upCond, " dnCond=", dnCond,
               " | bigOk=", bigOk, " dirOkUp=", dirOkUp, " dirOkDn=", dirOkDn);
      }
      
      if(bullBreak)
      {
         Print(">>> BULLISH BREAKOUT! Range: ", g_rngLo, " - ", g_rngHi, " | Close: ", close1);
         ExecuteTrade(ORDER_TYPE_BUY, g_rngHi, g_rngLo);
         ResetState();
         return;
      }
      
      if(bearBreak)
      {
         Print(">>> BEARISH BREAKOUT! Range: ", g_rngLo, " - ", g_rngHi, " | Close: ", close1);
         ExecuteTrade(ORDER_TYPE_SELL, g_rngHi, g_rngLo);
         ResetState();
         return;
      }
   }
   
   //====================================================
   // PRIORITY 2: State machine - start/extend/update range
   //====================================================
   if(!g_inSeq)
   {
      // Start new sequence on low-vol bar
      if(isLowVol && avgTR > 0)
      {
         g_inSeq      = true;
         g_qualified  = false;
         g_startIdx   = g_barCount;
         g_totalBars  = 1;
         g_goodBars   = 1;
         g_failStreak = 0;
         g_rngHi      = high1;
         g_rngLo      = low1;
         g_baseATR    = avgTR;
         g_baseBody   = avgBody;
         
         if(InpDebugMode) Print("  >> New sequence started | Range: ", g_rngLo, " - ", g_rngHi);
      }
   }
   else
   {
      // Validate ATR
      if(g_baseATR <= 0 || avgTR <= 0)
      {
         if(InpDebugMode) Print("  >> Invalid ATR, resetting");
         ResetState();
         return;
      }
      
      // Check if wick went out but close came back in (for qualified ranges only)
      bool wickOutButReentered = g_qualified && 
                                  ((high1 > g_rngHi) || (low1 < g_rngLo)) && 
                                  (close1 <= g_rngHi) && (close1 >= g_rngLo);
      
      // Propose next range values
      double nextHi = wickOutButReentered ? g_rngHi : MathMax(g_rngHi, high1);
      double nextLo = wickOutButReentered ? g_rngLo : MathMin(g_rngLo, low1);
      
      int nextTotal = g_totalBars + 1;
      int nextGood  = g_goodBars + (isLowVol ? 1 : 0);
      int nextFail  = isLowVol ? 0 : (g_failStreak + 1);
      
      double nextFrac = (double)nextGood / (double)nextTotal;
      bool nextQual = (nextTotal >= InpMinBarsInBox) && 
                      (nextGood >= minGoodBars) && 
                      (nextFrac >= InpMinLowVolFraction);
      
      double rangeHeight = nextHi - nextLo;
      double maxHeight = g_baseATR * InpHeightMultiplier;
      bool violates = (rangeHeight > maxHeight) || (nextFail > InpGapMaxBars);
      
      if(violates)
      {
         if(InpDebugMode)
         {
            Print("  >> Range violated | Height: ", rangeHeight, " > MaxHeight: ", maxHeight,
                  " OR FailStreak: ", nextFail, " > ", InpGapMaxBars);
         }
         
         // Reset and try to start new sequence
         ResetState();
         
         if(isLowVol && avgTR > 0)
         {
            g_inSeq      = true;
            g_qualified  = false;
            g_startIdx   = g_barCount;
            g_totalBars  = 1;
            g_goodBars   = 1;
            g_failStreak = 0;
            g_rngHi      = high1;
            g_rngLo      = low1;
            g_baseATR    = avgTR;
            g_baseBody   = avgBody;
            if(InpDebugMode) Print("  >> New sequence started after violation");
         }
      }
      else
      {
         // Accept update
         g_rngHi      = nextHi;
         g_rngLo      = nextLo;
         g_totalBars  = nextTotal;
         g_goodBars   = nextGood;
         g_failStreak = nextFail;
         
         // Check if now qualified
         if(nextQual && !g_qualified)
         {
            g_qualified = true;
            Print(">>> RANGE QUALIFIED! Bars: ", g_totalBars, " | Good: ", g_goodBars, 
                  " (", DoubleToString(nextFrac * 100, 1), "%) | Range: ", g_rngLo, " - ", g_rngHi);
         }
         else if(InpDebugMode)
         {
            Print("  >> Range updated | Bars: ", g_totalBars, " Good: ", g_goodBars,
                  " (", DoubleToString(nextFrac * 100, 1), "%) | Range: ", g_rngLo, " - ", g_rngHi);
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Execute trade with SL/TP                                           |
//+------------------------------------------------------------------+
void ExecuteTrade(ENUM_ORDER_TYPE orderType, double rngHi, double rngLo)
{
   double rangeHeight = rngHi - rngLo;
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   
   double entryPrice, sl, tp;
   
   if(orderType == ORDER_TYPE_BUY)
   {
      entryPrice = ask;
      sl = NormalizeDouble(rngLo - (rangeHeight * InpSLMultiplier), digits);
      tp = NormalizeDouble(entryPrice + (rangeHeight * InpTPMultiplier), digits);
   }
   else // SELL
   {
      entryPrice = bid;
      sl = NormalizeDouble(rngHi + (rangeHeight * InpSLMultiplier), digits);
      tp = NormalizeDouble(entryPrice - (rangeHeight * InpTPMultiplier), digits);
   }
   
   // Calculate SL distance in price
   double slDistance = MathAbs(entryPrice - sl);
   
   // Calculate lot size based on risk
   double lots = CalculateLotSize(InpRiskPercent, slDistance);
   
   // If lot calculation failed, use fixed lot
   if(lots <= 0)
   {
      Print("Warning: Lot calculation returned 0, using fixed lot: ", InpFixedLots);
      lots = InpFixedLots;
   }
   
   Print("===========================================");
   Print("EXECUTING TRADE: ", EnumToString(orderType));
   Print("Entry: ", entryPrice, " | SL: ", sl, " | TP: ", tp);
   Print("Range: ", rngLo, " - ", rngHi, " (Height: ", rangeHeight, ")");
   Print("Lots: ", lots);
   Print("===========================================");
   
   bool result = false;
   
   if(orderType == ORDER_TYPE_BUY)
   {
      result = g_trade.Buy(lots, _Symbol, 0, sl, tp, InpTradeComment);
   }
   else
   {
      result = g_trade.Sell(lots, _Symbol, 0, sl, tp, InpTradeComment);
   }
   
   if(result)
   {
      Print("Trade executed successfully. Ticket: ", g_trade.ResultOrder());
   }
   else
   {
      Print("Trade FAILED! Error: ", g_trade.ResultRetcode(), " - ", g_trade.ResultRetcodeDescription());
      
      // Try without SL/TP
      Print("Retrying without SL/TP...");
      if(orderType == ORDER_TYPE_BUY)
         result = g_trade.Buy(lots, _Symbol, 0, 0, 0, InpTradeComment);
      else
         result = g_trade.Sell(lots, _Symbol, 0, 0, 0, InpTradeComment);
         
      if(result)
      {
         Print("Trade executed without SL/TP. Ticket: ", g_trade.ResultOrder());
         // Now modify to add SL/TP
         ulong ticket = g_trade.ResultOrder();
         if(ticket > 0)
         {
            Sleep(500);
            if(g_trade.PositionModify(ticket, sl, tp))
               Print("SL/TP added successfully");
            else
               Print("Failed to add SL/TP: ", g_trade.ResultRetcode());
         }
      }
      else
      {
         Print("Trade FAILED again! Error: ", g_trade.ResultRetcode(), " - ", g_trade.ResultRetcodeDescription());
      }
   }
}

//+------------------------------------------------------------------+
//| Calculate lot size based on risk percentage                        |
//+------------------------------------------------------------------+
double CalculateLotSize(double riskPercent, double slDistance)
{
   if(slDistance <= 0)
   {
      Print("Error: SL distance is 0");
      return 0;
   }
   
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(balance <= 0)
   {
      Print("Error: Account balance is 0");
      return 0;
   }
   
   double riskAmount = balance * (riskPercent / 100.0);
   
   // Get symbol info
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   
   if(tickSize <= 0 || tickValue <= 0 || point <= 0)
   {
      Print("Error: Invalid symbol info - tickValue=", tickValue, " tickSize=", tickSize, " point=", point);
      return 0;
   }
   
   // Calculate lots: riskAmount / (pips * pip value per lot)
   double slPips = slDistance / tickSize;
   double riskPerLot = slPips * tickValue;
   
   double lots = 0;
   if(riskPerLot > 0)
      lots = riskAmount / riskPerLot;
   
   // Normalize to broker limits
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lotStep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   
   if(lotStep <= 0) lotStep = 0.01;
   if(minLot <= 0) minLot = 0.01;
   if(maxLot <= 0) maxLot = 100;
   
   lots = MathMax(minLot, MathMin(maxLot, lots));
   lots = MathFloor(lots / lotStep) * lotStep;
   lots = NormalizeDouble(lots, 2);
   
   if(InpDebugMode)
   {
      Print("Lot calc: Balance=", balance, " Risk%=", riskPercent, " RiskAmt=", riskAmount,
            " | SLDist=", slDistance, " SLPips=", slPips, " RiskPerLot=", riskPerLot,
            " | Lots=", lots, " (min=", minLot, " max=", maxLot, ")");
   }
   
   return lots;
}

//+------------------------------------------------------------------+
//| Calculate True Range                                               |
//+------------------------------------------------------------------+
double CalculateTR(double high, double low, double prevClose)
{
   double tr1 = high - low;
   double tr2 = MathAbs(high - prevClose);
   double tr3 = MathAbs(low - prevClose);
   
   return MathMax(tr1, MathMax(tr2, tr3));
}

//+------------------------------------------------------------------+
//| Calculate SMA of True Range                                        |
//+------------------------------------------------------------------+
double CalculateSMA_TR(int startBar, int period)
{
   double sum = 0;
   
   for(int i = 0; i < period; i++)
   {
      int bar = startBar + i;
      double high = iHigh(_Symbol, PERIOD_CURRENT, bar);
      double low = iLow(_Symbol, PERIOD_CURRENT, bar);
      double prevClose = iClose(_Symbol, PERIOD_CURRENT, bar + 1);
      
      sum += CalculateTR(high, low, prevClose);
   }
   
   return sum / period;
}

//+------------------------------------------------------------------+
//| Calculate SMA of Body size                                         |
//+------------------------------------------------------------------+
double CalculateSMA_Body(int startBar, int period)
{
   double sum = 0;
   
   for(int i = 0; i < period; i++)
   {
      int bar = startBar + i;
      double open = iOpen(_Symbol, PERIOD_CURRENT, bar);
      double close = iClose(_Symbol, PERIOD_CURRENT, bar);
      
      sum += MathAbs(close - open);
   }
   
   return sum / period;
}

//+------------------------------------------------------------------+
//| Check if we have open position with our magic number               |
//+------------------------------------------------------------------+
bool HasOpenPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket > 0)
      {
         if(PositionGetInteger(POSITION_MAGIC) == (long)InpMagicNumber &&
            PositionGetString(POSITION_SYMBOL) == _Symbol)
         {
            return true;
         }
      }
   }
   return false;
}

//+------------------------------------------------------------------+
//| Reset state variables                                              |
//+------------------------------------------------------------------+
void ResetState()
{
   g_inSeq      = false;
   g_qualified  = false;
   g_startIdx   = 0;
   g_totalBars  = 0;
   g_goodBars   = 0;
   g_failStreak = 0;
   g_rngHi      = 0;
   g_rngLo      = 0;
   g_baseATR    = 0;
   g_baseBody   = 0;
}
//+------------------------------------------------------------------+
