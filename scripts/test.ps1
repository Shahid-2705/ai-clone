. "$PSScriptRoot\common.ps1"
& $python -m pip check; Confirm-Exit
& $python -m ruff check app tests migrations scripts; Confirm-Exit
& $python -m pytest -q; Confirm-Exit
npm.cmd --prefix frontend run lint; Confirm-Exit
npm.cmd --prefix frontend run build; Confirm-Exit
