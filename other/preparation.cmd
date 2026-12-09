@echo off
chcp 65001 >nul
setlocal

set "TARGET_DIR=C:\temp"
set "PS1_PATH=%TARGET_DIR%\DodajDrukarke.ps1"

echo [1/3] Tworzenie katalogu %TARGET_DIR%...
if not exist "%TARGET_DIR%" (
    mkdir "%TARGET_DIR%"
    if errorlevel 1 (
        echo BLAD: Nie udalo sie utworzyc katalogu %TARGET_DIR%.
        pause
        exit /b 1
    )
)

echo [2/3] Zapisywanie skryptu %PS1_PATH%...
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$lines = Get-Content -LiteralPath '%~f0' | Select-Object -Skip ([int]::Parse((Select-String -LiteralPath '%~f0' -Pattern '^::PS1_START::$' | Select-Object -First 1).LineNumber)); Set-Content -LiteralPath '%PS1_PATH%' -Value $lines -Encoding UTF8"
if errorlevel 1 (
    echo BLAD: Nie udalo sie zapisac pliku %PS1_PATH%.
    pause
    exit /b 1
)

echo [3/3] Rejestrowanie protokolu drukarka:// w rejestrze (HKCU)...
reg add "HKCU\Software\Classes\drukarka" /ve /d "URL:Drukarka Protocol" /f >nul
if errorlevel 1 (
    echo BLAD: Nie udalo sie utworzyc klucza HKCU\Software\Classes\drukarka.
    pause
    exit /b 1
)

reg add "HKCU\Software\Classes\drukarka" /v "URL Protocol" /t REG_SZ /d "" /f >nul
if errorlevel 1 (
    echo BLAD: Nie udalo sie ustawic wartosci URL Protocol.
    pause
    exit /b 1
)

reg add "HKCU\Software\Classes\drukarka\shell\open\command" /ve /t REG_SZ /d "powershell.exe -NoProfile -NoExit -ExecutionPolicy Bypass -File \"%PS1_PATH%\" -Uri \"%%1\"" /f >nul
if errorlevel 1 (
    echo BLAD: Nie udalo sie zapisac komendy otwierania protokolu.
    pause
    exit /b 1
)

echo.
echo ========================================
echo GOTOWE
echo Skrypt zapisano w: %PS1_PATH%
echo Zarejestrowano protokul: drukarka://
echo ========================================
pause
endlocal
goto :eof

::PS1_START::
param([string]$Uri)

$Host.UI.RawUI.WindowTitle = "Dodawanie drukarki - podglad na zywo"

try {
    Write-Host "[1/5] Odbieranie parametrow z linku..." -ForegroundColor Cyan
    if ([string]::IsNullOrWhiteSpace($Uri)) {
        throw "Nie przekazano parametru URI."
    }

    $raw = ($Uri -replace '^drukarka://', '').Trim('/')
    $raw = [System.Uri]::UnescapeDataString($raw)
    $parts = $raw -split '\|'

    if ($parts.Count -lt 4) {
        throw "Niekompletne dane w linku: '$raw'"
    }

    $printerName = $parts[0].Trim()
    $ip          = $parts[1].Trim()
    $driverName  = $parts[2].Trim()
    $needPublic  = ($parts[3].Trim() -eq "1")

    if ([string]::IsNullOrWhiteSpace($printerName) -or [string]::IsNullOrWhiteSpace($driverName)) {
        throw "Brak nazwy drukarki lub nazwy sterownika."
    }
    if ($ip -notmatch '^(\d{1,3}\.){3}\d{1,3}$') {
        throw "Niepoprawny adres IP: '$ip'"
    }
    Write-Host "      Drukarka: $printerName | IP: $ip | Sterownik: $driverName | PublicUser: $needPublic" -ForegroundColor Gray

    Write-Host "[2/5] Sprawdzanie portu TCP/IP dla adresu $ip..." -ForegroundColor Cyan
    $existingPort = Get-PrinterPort -ErrorAction SilentlyContinue |
        Where-Object { $_.PrinterHostAddress -eq $ip } |
        Select-Object -First 1

    if ($existingPort) {
        $portName = $existingPort.Name
        Write-Host "      Znaleziono istniejacy port: $portName" -ForegroundColor Green
    } else {
        $portName = "IP_$ip"
        if (-not (Get-PrinterPort -Name $portName -ErrorAction SilentlyContinue)) {
            Add-PrinterPort -Name $portName -PrinterHostAddress $ip -ErrorAction Stop
            Write-Host "      Utworzono nowy port: $portName" -ForegroundColor Green
        } else {
            Write-Host "      Port $portName juz istnial." -ForegroundColor Yellow
        }
    }

    Write-Host "[3/5] Sprawdzanie drukarki na porcie $portName..." -ForegroundColor Cyan
    $existingPrinter = Get-Printer -ErrorAction SilentlyContinue |
        Where-Object { $_.PortName -eq $portName } |
        Select-Object -First 1

    if ($existingPrinter) {
        $actualPrinterName = $existingPrinter.Name
        Write-Host "      Na tym porcie jest juz drukarka: $actualPrinterName" -ForegroundColor Yellow
    } else {
        Add-Printer -Name $printerName -DriverName $driverName -PortName $portName -ErrorAction Stop
        $actualPrinterName = $printerName
        Write-Host "      Dodano drukarke: $actualPrinterName" -ForegroundColor Green
    }

    Write-Host "[4/5] Obsluga Public User..." -ForegroundColor Cyan
    $publicStatus = "NIE"
    if ($needPublic) {
        $authPath = "HKCU:\Software\KONICA MINOLTA\$driverName\$actualPrinterName\Authentication"
        if (-not (Test-Path $authPath)) {
            New-Item -Path $authPath -Force | Out-Null
        }
        Set-ItemProperty -Path $authPath -Name "UserType" -Value 0 -Type DWord -ErrorAction Stop
        $publicStatus = "TAK (UserType = 0)"
        Write-Host "      Zaktualizowano klucz: $authPath" -ForegroundColor Green
    } else {
        Write-Host "      Pominieto (Public User nie jest wymagany)." -ForegroundColor Gray
    }

    Write-Host "[5/5] Zakonczono pomyslnie." -ForegroundColor Green
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host " SUKCES" -ForegroundColor Green
    Write-Host " Drukarka   : $actualPrinterName"
    Write-Host " Port       : $portName"
    Write-Host " Sterownik  : $driverName"
    Write-Host " PublicUser : $publicStatus"
    Write-Host "========================================" -ForegroundColor Green
}
catch {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host " BLAD" -ForegroundColor Red
    Write-Host " Powod: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
}

Write-Host ""
Read-Host "Nacisnij Enter, aby zamknac okno"