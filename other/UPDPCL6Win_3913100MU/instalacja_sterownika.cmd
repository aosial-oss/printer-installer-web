@echo off
chcp 65001 >nul
setlocal

:: Automatyczne wywolanie monitu UAC, jesli uruchomiono bez praw administratora
net session >nul 2>&1 || (
    powershell.exe -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

set "DRIVER_NAME=KONICA MINOLTA Universal PCL"

dir /b /s "%~dp0*.inf" >nul 2>&1
if errorlevel 1 (
    echo BLAD: Nie znaleziono pliku .inf w tym folderze ani w podfolderach.
    echo Umiesc skrypt wewnatrz rozpakowanego folderu ze sterownikiem.
    pause
    exit /b 1
)

echo [1/2] Dodawanie paczki sterownika do DriverStore...
pnputil.exe /add-driver "%~dp0*.inf" /subdirs

echo.
echo [2/2] Rejestrowanie sterownika "%DRIVER_NAME%" w buforze wydruku...
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Add-PrinterDriver -Name '%DRIVER_NAME%' -ErrorAction Stop"
if errorlevel 1 (
    echo.
    echo BLAD: Nie udalo sie zarejestrowac sterownika "%DRIVER_NAME%".
    echo Upewnij sie, ze paczka zawiera wersje Universal PCL v3 (x64), a nie v4 lub PS.
    pause
    exit /b 1
)

echo.
echo GOTOWE: Sterownik "%DRIVER_NAME%" jest zainstalowany.
pause
endlocal