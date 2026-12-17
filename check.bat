@echo off
title BSNL ILL Public IP Range Scanner (210.212.8.17 - 210.212.8.30)
color 0B

echo ============================================================================
echo  SCANNING ALL 14 USABLE PUBLIC IPs IN 210.212.8.16/28
echo ============================================================================
echo  Checking which IPs are currently active on your router or network...
echo ============================================================================
echo.

:: Loop through host octets 17 to 30
for /L %%i in (17,1,30) do (
    ping -n 1 -w 400 210.212.8.%%i | find "TTL=" >nul
    if not errorlevel 1 (
        echo  [ONLINE / PING REPLY]   210.212.8.%%i  ^<-- Active on Router or Host!
    ) else (
        echo  [NO PING REPLY]         210.212.8.%%i
    )
)

echo.
echo ============================================================================
echo  CHECKING LOCAL ARP TABLE FOR HARDWARE (MAC) RESPONSES
echo  (Detects devices on your LAN even if their firewall blocks Ping)
echo ============================================================================
arp -a | findstr "210.212.8."
if errorlevel 1 (
    echo  No 210.212.8.x MAC addresses found on the local LAN segment.
)

echo.
echo ============================================================================
echo  Scan complete. Select text above and press Ctrl+C to copy the log.
echo ============================================================================
pause
