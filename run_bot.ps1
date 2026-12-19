# Keeps the bot running: if it exits for any reason (crash, network loss), start it again after 30s.
#   powershell -ExecutionPolicy Bypass -File run_bot.ps1            # dry run (sends nothing)
#   powershell -ExecutionPolicy Bypass -File run_bot.ps1 -Live      # real DMs
param([switch]$Live)
Set-Location $PSScriptRoot
$env:PYTHONIOENCODING = 'utf-8'
$mode = if ($Live) { '' } else { '--dry-run' }
while ($true) {
    "=== start $(Get-Date -Format s) ===" | Out-File -Append -Encoding ascii data\dryrun.log
    # cmd's redirection writes the bytes as-is (PowerShell 5's would turn the log into UTF-16).
    cmd /c ".venv\Scripts\python.exe -u main.py $mode >> data\dryrun.log 2>&1"
    "=== exited (code $LASTEXITCODE) $(Get-Date -Format s); restarting in 30s ===" | Out-File -Append -Encoding ascii data\dryrun.log
    Start-Sleep 30
}
