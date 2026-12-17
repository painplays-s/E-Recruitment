@echo off
title BSNL ILL Static Public IP Configuration (With Auto-Rollback)
color 0A

:: 1. Check for Administrator Privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    color 0C
    echo [ERROR] Administrator privileges are required to change network settings!
    echo Please right-click this .bat file and select "Run as administrator".
    echo.
    pause
    exit /b 1
)

:: 2. Network Configuration Variables
set "ADAPTER=Ethernet"
set "IP_ADDR=210.212.8.21"
set "SUBNET_MASK=255.255.255.240"
set "GATEWAY=210.212.8.19"
set "PRIMARY_DNS=218.248.240.135"
set "SECONDARY_DNS=8.8.8.8"

echo ============================================================================
echo  APPLYING BSNL ILL STATIC PUBLIC IP SETTINGS
echo ============================================================================
echo  Adapter Name   : %ADAPTER%
echo  IP Address     : %IP_ADDR%
echo  Subnet Mask    : %SUBNET_MASK%
echo  Default Gateway: %GATEWAY%
echo  Primary DNS    : %PRIMARY_DNS%
echo  Secondary DNS  : %SECONDARY_DNS%
echo ============================================================================
echo.

:: 3. Set Static IP, Subnet Mask, and Default Gateway
echo [1/4] Setting IP Address, Subnet Mask, and Gateway...
netsh interface ipv4 set address name="%ADAPTER%" static %IP_ADDR% %SUBNET_MASK% %GATEWAY%
if %errorLevel% neq 0 (
    set "FAIL_REASON=Failed to apply Static IP address. Check if adapter '%ADAPTER%' exists."
    goto :ROLLBACK
)

:: 4. Set Primary and Secondary DNS Servers (validate=no prevents false warnings)
echo [2/4] Setting Primary DNS (%PRIMARY_DNS%)...
netsh interface ipv4 set dns name="%ADAPTER%" static %PRIMARY_DNS% primary validate=no
if %errorLevel% neq 0 (
    set "FAIL_REASON=Failed to set Primary DNS."
    goto :ROLLBACK
)

echo [3/4] Adding Secondary DNS (%SECONDARY_DNS%)...
netsh interface ipv4 add dns name="%ADAPTER%" %SECONDARY_DNS% index=2 validate=no
if %errorLevel% neq 0 (
    set "FAIL_REASON=Failed to set Secondary DNS."
    goto :ROLLBACK
)

:: 5. Allow interface 4 seconds to initialize, then verify Gateway Connectivity
echo [4/4] Verifying Gateway Connectivity (%GATEWAY%)...
timeout /t 4 /nobreak >nul
ping -n 3 %GATEWAY% >nul
if %errorLevel% neq 0 (
    set "FAIL_REASON=Gateway %GATEWAY% is unreachable! Configure %GATEWAY% on your router first."
    goto :ROLLBACK
)

:: 6. Success Confirmation & Log Hold
echo.
echo ============================================================================
echo  [SUCCESS] ALL SETTINGS APPLIED AND GATEWAY %GATEWAY% IS REACHABLE!
echo ============================================================================
echo.
echo --- CURRENT ADAPTER CONFIGURATION LOG ---
netsh interface ipv4 show config name="%ADAPTER%"

echo --- GATEWAY PING VERIFICATION ---
ping -n 3 %GATEWAY%

echo ============================================================================
echo  Setup complete. Select text above and press Ctrl+C to copy the log.
echo ============================================================================
pause
exit /b 0

:: ============================================================================
:: AUTOMATIC ROLLBACK SECTION (REVERTS TO DHCP)
:: ============================================================================
:ROLLBACK
color 0C
echo.
echo ============================================================================
echo  [ERROR] %FAIL_REASON%
echo  [ROLLBACK] Reverting "%ADAPTER%" back to Automatic DHCP...
echo ============================================================================
echo.

netsh interface ipv4 set address name="%ADAPTER%" source=dhcp
netsh interface ipv4 set dns name="%ADAPTER%" source=dhcp
ipconfig /renew "%ADAPTER%" >nul 2>&1

echo.
echo ============================================================================
echo  [ROLLBACK COMPLETE] Adapter "%ADAPTER%" restored to Automatic DHCP.
echo ============================================================================
echo.
echo --- RESTORED CONFIGURATION LOG ---
netsh interface ipv4 show config name="%ADAPTER%"

echo ============================================================================
echo  Select text above and press Ctrl+C to copy the error/rollback log.
echo ============================================================================
pause
exit /b 1
