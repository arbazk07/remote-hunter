param([string[]]$Boards = @())

$ErrorActionPreference = "Stop"

if ($Boards.Count -eq 0) {
    Write-Host "Pass Greenhouse board tokens as arguments. Example: .\scripts\run_greenhouse_all.ps1 companyA companyB"
    exit 1
}

foreach ($board in $Boards) {
    python -m remote_hunter.cli greenhouse $board
}
