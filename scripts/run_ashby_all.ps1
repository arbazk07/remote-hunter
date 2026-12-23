param([string[]]$Boards = @())

$ErrorActionPreference = "Stop"

if ($Boards.Count -eq 0) {
    Write-Host "Pass Ashby job board names as arguments. Example: .\scripts\run_ashby_all.ps1 Ashby ExampleCo"
    exit 1
}

foreach ($board in $Boards) {
    python -m remote_hunter.cli ashby $board
}
