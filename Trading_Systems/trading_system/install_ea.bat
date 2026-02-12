@echo off
echo === Installing SMC Sniper EA to MT5 ===

REM Find MT5 Terminal folder
set MT5_PATH=%APPDATA%\MetaQuotes\Terminal

echo Looking for MT5 at: %MT5_PATH%

REM Copy the EA file
for /d %%i in ("%MT5_PATH%\*") do (
    if exist "%%i\MQL5\Experts" (
        echo Found MT5 folder: %%i
        copy /Y "SMC_Sniper_EA.mq5" "%%i\MQL5\Experts\"
        echo ✅ EA copied to: %%i\MQL5\Experts\
    )
)

echo.
echo === INSTALLATION COMPLETE ===
echo.
echo Next Steps:
echo 1. Open MT5
echo 2. Press F4 to open MetaEditor
echo 3. Press F7 to compile the EA
echo 4. Attach to BTCUSD or XAUUSD chart
echo 5. Enable AutoTrading button
echo.
pause
