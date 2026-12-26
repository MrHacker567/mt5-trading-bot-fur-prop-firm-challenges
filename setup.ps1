# Laedt PropGuardBot in alle installierten MT5-Terminals und kompiliert ihn.
# Fragt keine Passwoerter ab, aendert keine Einstellungen und schaltet keinen Handel ein.
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$url  = 'https://raw.githubusercontent.com/MrHacker567/mt5-trading-bot-fur-prop-firm-challenges/main/PropGuardBot.mq5'
$root = Join-Path $env:APPDATA 'MetaQuotes/Terminal'

$terminals = @()
if (Test-Path $root) {
    $terminals = @(Get-ChildItem $root -Directory | Where-Object {
        (Test-Path (Join-Path $_.FullName 'MQL5/Experts')) -and (Test-Path (Join-Path $_.FullName 'origin.txt')) })
}
if ($terminals.Count -eq 0) {
    Write-Host 'MT5 nicht gefunden. Bitte MT5 installieren, einmal starten und das Skript noch einmal ausfuehren.' -ForegroundColor Yellow
    return
}

$code = (Invoke-WebRequest $url -UseBasicParsing).Content
if ($code -notmatch 'PropGuardBot') { throw 'Download fehlgeschlagen.' }

foreach ($t in $terminals) {
    $install = (Get-Content (Join-Path $t.FullName 'origin.txt') -Raw).Trim()
    Write-Host "`nMT5: $install"
    $file = [IO.Path]::GetFullPath((Join-Path $t.FullName 'MQL5/Experts/PropGuardBot.mq5'))
    $log  = [IO.Path]::GetFullPath((Join-Path $t.FullName 'MQL5/Experts/PropGuardBot.log'))
    [IO.File]::WriteAllText($file, $code, (New-Object Text.UTF8Encoding $true))
    $editor = [IO.Path]::GetFullPath((Join-Path $install 'metaeditor64.exe'))
    if (-not (Test-Path $editor)) { Write-Host 'MetaEditor fehlt, bitte in MT5 F4 und dann F7 druecken.' -ForegroundColor Yellow; continue }
    if (Test-Path $log) { Remove-Item $log }
    Start-Process $editor -ArgumentList "/compile:`"$file`"", "/log:`"$log`"" -Wait
    if (-not (Test-Path $log)) { Write-Host 'Kein Ergebnis vom MetaEditor. Bitte dort F7 druecken.' -ForegroundColor Yellow; continue }
    $text = Get-Content $log
    if ($text -match '\b0 errors') { Write-Host 'Fertig: Bot ist kompiliert.' -ForegroundColor Green }
    else { Write-Host 'Fehler beim Kompilieren. Bitte diese Zeilen an Claude schicken:' -ForegroundColor Red; $text | Select-String 'error' | Select-Object -First 20 | ForEach-Object { Write-Host $_ } }
}
Write-Host "`nWeiter in MT5: im Navigator Rechtsklick auf Expert Advisors, Aktualisieren, dann PropGuardBot auf den XAUUSD-Chart (M5) ziehen."
