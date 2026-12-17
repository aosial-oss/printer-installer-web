$startIpInput = Read-Host "Podaj poczatkowy adres IP (np. 10.147.5.1)"
$endIpInput   = Read-Host "Podaj koncowy adres IP (np. 10.147.5.254)"
$community    = Read-Host "Podaj SNMP community (Enter = public)"
if ([string]::IsNullOrWhiteSpace($community)) { $community = "public" }

function ConvertTo-UInt32 {
    param([string]$IpString)
    $bytes = ([System.Net.IPAddress]::Parse($IpString.Trim())).GetAddressBytes()
    [Array]::Reverse($bytes)
    return [BitConverter]::ToUInt32($bytes, 0)
}

function ConvertFrom-UInt32 {
    param([uint32]$IpInt)
    $bytes = [BitConverter]::GetBytes($IpInt)
    [Array]::Reverse($bytes)
    return ([System.Net.IPAddress]::new($bytes)).ToString()
}

try {
    $startInt = [uint64](ConvertTo-UInt32 -IpString $startIpInput)
    $endInt   = [uint64](ConvertTo-UInt32 -IpString $endIpInput)
} catch {
    Write-Host "Nieprawidlowy format adresu IP." -ForegroundColor Red
    Pause
    exit
}

if ($startInt -gt $endInt) {
    $tmp = $startInt; $startInt = $endInt; $endInt = $tmp
}

$outputFile = "drukarki_snmp_$($startIpInput -replace '\.','_')_do_$($endIpInput -replace '\.','_').csv"
$results = @()

# Buduje surowy pakiet SNMPv2c GET dla sysDescr.0 (1.3.6.1.2.1.1.1.0)
function New-SnmpGetSysDescrPacket {
    param([string]$Community)
    $commBytes = [System.Text.Encoding]::ASCII.GetBytes($Community)
    $oidTlv = [byte[]](0x06, 0x08, 0x2B, 0x06, 0x01, 0x02, 0x01, 0x01, 0x01, 0x00) # 1.3.6.1.2.1.1.1.0
    $nullTlv = [byte[]](0x05, 0x00)

    $varBind = [byte[]](0x30, ($oidTlv.Length + $nullTlv.Length)) + $oidTlv + $nullTlv
    $varBindList = [byte[]](0x30, $varBind.Length) + $varBind
    $pduHeader = [byte[]](0x02, 0x01, 0x01, 0x02, 0x01, 0x00, 0x02, 0x01, 0x00)
    $pdu = [byte[]](0xA0, ($pduHeader.Length + $varBindList.Length)) + $pduHeader + $varBindList

    $ver = [byte[]](0x02, 0x01, 0x01) # 0x01 = SNMPv2c (dla SNMPv1 zmień na 0x00)
    $commTlv = [byte[]](0x04, $commBytes.Length) + $commBytes
    $body = $ver + $commTlv + $pdu

    return [byte[]](0x30, $body.Length) + $body
}

# Wyciąga wartość tekstową (OctetString) z odpowiedzi SNMP dla sysDescr.0
function Read-SnmpSysDescr {
    param([byte[]]$Data)
    $oidBytes = [byte[]](0x06, 0x08, 0x2B, 0x06, 0x01, 0x02, 0x01, 0x01, 0x01, 0x00)
    for ($i = 0; $i -le ($Data.Length - $oidBytes.Length - 2); $i++) {
        $match = $true
        for ($j = 0; $j -lt $oidBytes.Length; $j++) {
            if ($Data[$i + $j] -ne $oidBytes[$j]) { $match = $false; break }
        }
        if ($match) {
            $pos = $i + $oidBytes.Length
            if ($Data[$pos] -eq 0x04) {
                $pos++
                $lenByte = $Data[$pos]; $pos++
                if ($lenByte -lt 0x80) {
                    $strLen = $lenByte
                } elseif ($lenByte -eq 0x81) {
                    $strLen = $Data[$pos]; $pos++
                } elseif ($lenByte -eq 0x82) {
                    $strLen = ($Data[$pos] -shl 8) + $Data[$pos + 1]; $pos += 2
                } else {
                    return $null
                }
                if ($pos + $strLen -le $Data.Length) {
                    return [System.Text.Encoding]::UTF8.GetString($Data, $pos, $strLen).Trim()
                }
            }
        }
    }
    return $null
}

$packet = New-SnmpGetSysDescrPacket -Community $community
$total = ($endInt - $startInt) + 1
Write-Host "`nSkanowanie SNMP (UDP 161): $startIpInput - $endIpInput ($total adresow)...`n" -ForegroundColor Cyan

for ($curr = $startInt; $curr -le $endInt; $curr++) {
    $ip = ConvertFrom-UInt32 -IpInt ([uint32]$curr)
    $udp = New-Object System.Net.Sockets.UdpClient
    $udp.Client.ReceiveTimeout = 200
    try {
        $udp.Connect($ip, 161)
        [void]$udp.Send($packet, $packet.Length)
        $ep = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, 0)
        $resp = $udp.Receive([ref]$ep)
        $descr = Read-SnmpSysDescr -Data $resp
        if ($descr) {
            Write-Host "[SNMP] $ip | $descr" -ForegroundColor Green
            $results += [PSCustomObject]@{
                IP       = $ip
                SysDescr = ($descr -replace "\r?\n", " ")
            }
        }
    } catch {
        # brak odpowiedzi lub timeout
    } finally {
        $udp.Close()
    }
}

if ($results.Count -gt 0) {
    $results | Export-Csv -Path $outputFile -NoTypeInformation -Delimiter ";" -Encoding UTF8
    Write-Host "`nZnaleziono urzadzen SNMP: $($results.Count). Zapisano do: $outputFile" -ForegroundColor Cyan
} else {
    Write-Host "`nBrak odpowiedzi SNMP w podanym zakresie." -ForegroundColor Yellow
}

Pause