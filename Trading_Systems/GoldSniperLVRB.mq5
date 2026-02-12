//+------------------------------------------------------------------+
//|                                            GoldSniperLVRB.mq5    |
//|                        Lakshmi - Low Volatility Range Breakout   |
//|                              Automatic Trading Bot for MT5       |
//+------------------------------------------------------------------+
#property copyright "Lakshmi LVRB Bot"
#property version   "3.00"
#property description "Low Volatility Range Breakout Strategy for Gold"

//--- Include trade library
#include <Trade\Trade.mqh>

//+------------------------------------------------------------------+
//| Input Parameters                                                   |
//+------------------------------------------------------------------+
input group "═══ Low Volatility Range Settings ═══"
input int      Inp_VolWindow       = 20;      // ATR/Body SMA Period
input double   Inp_TRMult          = 1.00;    // TR Threshold (TR <= avgTR * this)
input double   Inp_BodyMult        = 1.10;    // Body Threshold (Body <= avgBody * this)
input bool     Inp_UseBodyFilter   = true;    // Use Body Filter
input int      Inp_MinBars         = 6;       // Min Bars to Qualify Range
input double   Inp_MinLVFraction   = 0.65;    // Min Low-Vol Fraction (0.0-1.0)
input int      Inp_MaxGapBars      = 5;       // Max Consecutive Non-LV Bars
input double   Inp_MaxHeightMult   = 1.5;     // Max Range Height (ATR * this)

input group "═══ Breakout Settings ═══"
input bool     Inp_WickMode        = true;    // Require Wick Pierce (true) or Close Only (false)
input double   Inp_BreakoutBodyMult= 1.0;     // Breakout Body Size (1.0 = disabled)
input bool     Inp_RequireColor    = false;   // Require Candle Color Match

input group "═══ Risk Management ═══"
input double   Inp_RiskPercent     = 1.0;     // Risk % Per Trade
input double   Inp_SLMult          = 1.0;     // SL = Range Height * this
input double   Inp_TPMult          = 2.0;     // TP = Range Height * this
input double   Inp_FixedLots       = 0.01;    // Fallback Lot Size
input int      Inp_MaxSpread       = 100;     // Max Allowed Spread (points)

input group "═══ Trade Settings ═══"
input ulong    Inp_Magic           = 123456;  // Magic Number
input string   Inp_Comment         = "LVRB";  // Trade Comment
input bool     Inp_MultiTrades     = false;   // Allow Multiple Trades
input bool     Inp_Debug           = false;   // Enable Debug Logs

//+------------------------------------------------------------------+
//| Global Variables                                                   |
//+------------------------------------------------------------------+
CTrade         Trade;                // Trade execution object

bool           InSequence;           // Currently tracking a range
bool           Qualified;            // Range is qualified for breakout
int            TotalBars;            // Total bars in current range
int            GoodBars;             // Low-vol bars in current range
int            FailStreak;           // Consecutive non-low-vol bars
double         RangeHigh;            // Range high price
double         RangeLow;             // Range low price
double         BaseATR;              // ATR when range started
double         BaseBody;             // Avg body when range started
datetime       LastBarTime;          // Track new bars

//+------------------------------------------------------------------+
//| Expert initialization                                              |
//+------------------------------------------------------------------+
int OnInit()
{
   //--- Validate inputs
   if(Inp_VolWindow < 5)
   {
      Print("ERROR: Volatility Window must be >= 5");
      return(INIT_PARAMETERS_INCORRECT);
   }
   if(Inp_RiskPercent <= 0 || Inp_RiskPercent > 50)
   {
      Print("ERROR: Risk Percent must be 0-50");
      return(INIT_PARAMETERS_INCORRECT);
   }
   
   //--- Setup trade object
   Trade.SetExpertMagicNumber(Inp_Magic);
   Trade.SetDeviationInPoints(50);
   Trade.SetTypeFilling(GetFillingMode());
   Trade.SetMarginMode();
   
   //--- Reset state
   ResetRangeState();
   LastBarTime = 0;
   
   //--- Log initialization
   Print("══════════════════════════════════════");
   Print("Gold Sniper LVRB Bot v3.0 Started");
   Print("Symbol: ", _Symbol);
   Print("Timeframe: ", EnumToString(Period()));
   Print("Risk: ", Inp_RiskPercent, "% | SL: ", Inp_SLMult, "x | TP: ", Inp_TPMult, "x");
   Print("══════════════════════════════════════");
   
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Get appropriate filling mode                                       |
//+------------------------------------------------------------------+
ENUM_ORDER_TYPE_FILLING GetFillingMode()
{
   uint filling = (uint)SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   
   if((filling & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      return(ORDER_FILLING_FOK);
   if((filling & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      return(ORDER_FILLING_IOC);
      
   return(ORDER_FILLING_RETURN);
}

//+------------------------------------------------------------------+
//| Expert deinitialization                                            |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   Print("Gold Sniper LVRB Bot Stopped. Reason: ", reason);
}

//+------------------------------------------------------------------+
//| Expert tick function                                               |
//+------------------------------------------------------------------+
void OnTick()
{
   //--- Only process on new bar
   datetime currentTime = iTime(_Symbol, PERIOD_CURRENT, 0);
   if(currentTime == LastBarTime)
      return;
   LastBarTime = currentTime;
   
   //--- Check if enough history
   if(Bars(_Symbol, PERIOD_CURRENT) < Inp_VolWindow + 20)
      return;
   
   //--- Check spread
   long spread = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   if(spread > Inp_MaxSpread)
   {
      if(Inp_Debug) Print("Spread too high: ", spread);
      return;
   }
   
   //--- Check existing position
   if(!Inp_MultiTrades && HasPosition())
      return;
   
   //--- Process the last closed bar
   ProcessNewBar();
}

//+------------------------------------------------------------------+
//| Process new bar                                                    |
//+------------------------------------------------------------------+
void ProcessNewBar()
{
   //--- Get bar 1 (last closed) data
   double high1  = iHigh(_Symbol, PERIOD_CURRENT, 1);
   double low1   = iLow(_Symbol, PERIOD_CURRENT, 1);
   double open1  = iOpen(_Symbol, PERIOD_CURRENT, 1);
   double close1 = iClose(_Symbol, PERIOD_CURRENT, 1);
   double close2 = iClose(_Symbol, PERIOD_CURRENT, 2);
   
   //--- Calculate True Range
   double trNow = CalcTR(high1, low1, close2);
   double avgTR = CalcAvgTR(1, Inp_VolWindow);
   
   //--- Calculate Body
   double bodyNow = MathAbs(close1 - open1);
   double avgBody = CalcAvgBody(1, Inp_VolWindow);
   
   //--- Is this bar low volatility?
   bool lvTR   = (avgTR > 0) && (trNow <= avgTR * Inp_TRMult);
   bool lvBody = (!Inp_UseBodyFilter) || ((avgBody > 0) && (bodyNow <= avgBody * Inp_BodyMult));
   bool isLowVol = lvTR && lvBody;
   
   int minGood = (int)MathCeil(Inp_MinBars * Inp_MinLVFraction);
   
   if(Inp_Debug)
      Print("Bar: H=", high1, " L=", low1, " C=", close1, 
            " | TR=", DoubleToString(trNow,2), "/", DoubleToString(avgTR,2),
            " | LV=", isLowVol, " | InSeq=", InSequence, " Qual=", Qualified);
   
   //═══════════════════════════════════════════════════════════════
   // STEP 1: Check for breakout if range is qualified
   //═══════════════════════════════════════════════════════════════
   if(Qualified && RangeHigh > 0 && RangeLow > 0)
   {
      bool wickUp   = (high1 > RangeHigh);
      bool wickDn   = (low1 < RangeLow);
      bool closeUp  = (close1 > RangeHigh);
      bool closeDn  = (close1 < RangeLow);
      
      bool bullCond = Inp_WickMode ? (wickUp && closeUp) : closeUp;
      bool bearCond = Inp_WickMode ? (wickDn && closeDn) : closeDn;
      
      bool bodyOK = (Inp_BreakoutBodyMult <= 1.0) || 
                    ((BaseBody > 0) && (bodyNow >= BaseBody * Inp_BreakoutBodyMult));
      bool colorUp = Inp_RequireColor ? (close1 > open1) : true;
      bool colorDn = Inp_RequireColor ? (close1 < open1) : true;
      
      //--- BULLISH BREAKOUT
      if(bullCond && bodyOK && colorUp)
      {
         Print("▲▲▲ BULLISH BREAKOUT ▲▲▲ Range: ", RangeLow, " - ", RangeHigh);
         OpenTrade(ORDER_TYPE_BUY);
         ResetRangeState();
         return;
      }
      
      //--- BEARISH BREAKOUT
      if(bearCond && bodyOK && colorDn)
      {
         Print("▼▼▼ BEARISH BREAKOUT ▼▼▼ Range: ", RangeLow, " - ", RangeHigh);
         OpenTrade(ORDER_TYPE_SELL);
         ResetRangeState();
         return;
      }
   }
   
   //═══════════════════════════════════════════════════════════════
   // STEP 2: Range building logic
   //═══════════════════════════════════════════════════════════════
   if(!InSequence)
   {
      //--- Start new range on low-vol bar
      if(isLowVol && avgTR > 0)
      {
         InSequence  = true;
         Qualified   = false;
         TotalBars   = 1;
         GoodBars    = 1;
         FailStreak  = 0;
         RangeHigh   = high1;
         RangeLow    = low1;
         BaseATR     = avgTR;
         BaseBody    = avgBody;
         
         if(Inp_Debug) Print(">> New range started: ", RangeLow, " - ", RangeHigh);
      }
   }
   else
   {
      //--- Validate ATR
      if(BaseATR <= 0 || avgTR <= 0)
      {
         ResetRangeState();
         return;
      }
      
      //--- Check for wick pierce but close inside (don't expand range)
      bool wickOutClose = Qualified && 
                          ((high1 > RangeHigh) || (low1 < RangeLow)) && 
                          (close1 <= RangeHigh) && (close1 >= RangeLow);
      
      //--- Calculate proposed new values
      double newHi = wickOutClose ? RangeHigh : MathMax(RangeHigh, high1);
      double newLo = wickOutClose ? RangeLow  : MathMin(RangeLow, low1);
      
      int newTotal = TotalBars + 1;
      int newGood  = GoodBars + (isLowVol ? 1 : 0);
      int newFail  = isLowVol ? 0 : (FailStreak + 1);
      
      double fraction = (double)newGood / (double)newTotal;
      bool willQualify = (newTotal >= Inp_MinBars) && 
                         (newGood >= minGood) && 
                         (fraction >= Inp_MinLVFraction);
      
      double height = newHi - newLo;
      double maxH   = BaseATR * Inp_MaxHeightMult;
      bool violated = (height > maxH) || (newFail > Inp_MaxGapBars);
      
      if(violated)
      {
         if(Inp_Debug) Print(">> Range violated (H=", height, " max=", maxH, " fail=", newFail, ")");
         
         //--- Try starting fresh on same bar
         ResetRangeState();
         if(isLowVol && avgTR > 0)
         {
            InSequence  = true;
            TotalBars   = 1;
            GoodBars    = 1;
            FailStreak  = 0;
            RangeHigh   = high1;
            RangeLow    = low1;
            BaseATR     = avgTR;
            BaseBody    = avgBody;
         }
      }
      else
      {
         //--- Accept updates
         RangeHigh   = newHi;
         RangeLow    = newLo;
         TotalBars   = newTotal;
         GoodBars    = newGood;
         FailStreak  = newFail;
         
         if(willQualify && !Qualified)
         {
            Qualified = true;
            Print("★★★ RANGE QUALIFIED ★★★ Bars:", TotalBars, " Good:", GoodBars,
                  " (", DoubleToString(fraction*100,1), "%) Range:", RangeLow, "-", RangeHigh);
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Open trade with SL/TP                                              |
//+------------------------------------------------------------------+
void OpenTrade(ENUM_ORDER_TYPE type)
{
   double height = RangeHigh - RangeLow;
   if(height <= 0)
   {
      Print("ERROR: Invalid range height");
      return;
   }
   
   int digits = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   
   double entry, sl, tp;
   
   if(type == ORDER_TYPE_BUY)
   {
      entry = ask;
      sl = NormalizeDouble(RangeLow - (height * Inp_SLMult), digits);
      tp = NormalizeDouble(entry + (height * Inp_TPMult), digits);
   }
   else
   {
      entry = bid;
      sl = NormalizeDouble(RangeHigh + (height * Inp_SLMult), digits);
      tp = NormalizeDouble(entry - (height * Inp_TPMult), digits);
   }
   
   double slDist = MathAbs(entry - sl);
   double lots = CalcLotSize(slDist);
   
   if(lots <= 0)
      lots = Inp_FixedLots;
   
   Print("═══════════════════════════════════════");
   Print("OPENING ", (type == ORDER_TYPE_BUY ? "BUY" : "SELL"));
   Print("Entry: ", entry, " | SL: ", sl, " | TP: ", tp);
   Print("Lots: ", lots, " | Range: ", RangeLow, "-", RangeHigh);
   Print("═══════════════════════════════════════");
   
   bool ok;
   if(type == ORDER_TYPE_BUY)
      ok = Trade.Buy(lots, _Symbol, 0, sl, tp, Inp_Comment);
   else
      ok = Trade.Sell(lots, _Symbol, 0, sl, tp, Inp_Comment);
   
   if(ok)
   {
      Print("✓ Trade opened successfully! Ticket: ", Trade.ResultOrder());
   }
   else
   {
      Print("✗ Trade failed! Error: ", Trade.ResultRetcode(), " - ", Trade.ResultRetcodeDescription());
      
      //--- Retry without SL/TP
      if(type == ORDER_TYPE_BUY)
         ok = Trade.Buy(lots, _Symbol, 0, 0, 0, Inp_Comment);
      else
         ok = Trade.Sell(lots, _Symbol, 0, 0, 0, Inp_Comment);
      
      if(ok)
      {
         Print("✓ Trade opened without SL/TP. Adding via modify...");
         ulong ticket = Trade.ResultOrder();
         Sleep(300);
         Trade.PositionModify(ticket, sl, tp);
      }
   }
}

//+------------------------------------------------------------------+
//| Calculate lot size based on risk                                   |
//+------------------------------------------------------------------+
double CalcLotSize(double slDistance)
{
   if(slDistance <= 0)
      return Inp_FixedLots;
   
   double balance = AccountInfoDouble(ACCOUNT_BALANCE);
   if(balance <= 0)
      return Inp_FixedLots;
   
   double riskMoney = balance * (Inp_RiskPercent / 100.0);
   
   double tickVal  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   
   if(tickVal <= 0 || tickSize <= 0)
      return Inp_FixedLots;
   
   double ticks = slDistance / tickSize;
   double riskPerLot = ticks * tickVal;
   
   if(riskPerLot <= 0)
      return Inp_FixedLots;
   
   double lots = riskMoney / riskPerLot;
   
   double minLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lotStep = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   
   if(minLot <= 0) minLot = 0.01;
   if(maxLot <= 0) maxLot = 100;
   if(lotStep <= 0) lotStep = 0.01;
   
   lots = MathMax(minLot, MathMin(maxLot, lots));
   lots = MathFloor(lots / lotStep) * lotStep;
   
   return NormalizeDouble(lots, 2);
}

//+------------------------------------------------------------------+
//| Calculate True Range                                               |
//+------------------------------------------------------------------+
double CalcTR(double h, double l, double pc)
{
   double r1 = h - l;
   double r2 = MathAbs(h - pc);
   double r3 = MathAbs(l - pc);
   return MathMax(r1, MathMax(r2, r3));
}

//+------------------------------------------------------------------+
//| Calculate Average True Range                                       |
//+------------------------------------------------------------------+
double CalcAvgTR(int start, int period)
{
   double sum = 0;
   for(int i = 0; i < period; i++)
   {
      int b = start + i;
      double h = iHigh(_Symbol, PERIOD_CURRENT, b);
      double l = iLow(_Symbol, PERIOD_CURRENT, b);
      double pc = iClose(_Symbol, PERIOD_CURRENT, b + 1);
      sum += CalcTR(h, l, pc);
   }
   return sum / period;
}

//+------------------------------------------------------------------+
//| Calculate Average Body Size                                        |
//+------------------------------------------------------------------+
double CalcAvgBody(int start, int period)
{
   double sum = 0;
   for(int i = 0; i < period; i++)
   {
      int b = start + i;
      double o = iOpen(_Symbol, PERIOD_CURRENT, b);
      double c = iClose(_Symbol, PERIOD_CURRENT, b);
      sum += MathAbs(c - o);
   }
   return sum / period;
}

//+------------------------------------------------------------------+
//| Check if position exists                                           |
//+------------------------------------------------------------------+
bool HasPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket > 0)
      {
         if(PositionGetInteger(POSITION_MAGIC) == (long)Inp_Magic &&
            PositionGetString(POSITION_SYMBOL) == _Symbol)
            return true;
      }
   }
   return false;
}

//+------------------------------------------------------------------+
//| Reset range tracking state                                         |
//+------------------------------------------------------------------+
void ResetRangeState()
{
   InSequence  = false;
   Qualified   = false;
   TotalBars   = 0;
   GoodBars    = 0;
   FailStreak  = 0;
   RangeHigh   = 0;
   RangeLow    = 0;
   BaseATR     = 0;
   BaseBody    = 0;
}
//+------------------------------------------------------------------+
