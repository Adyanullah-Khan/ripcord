# Installs Ripcord for you only: a Python package, a Start menu shortcut, and the connection to Claude Code.
& {
    $py = $null
    foreach ($c in 'python', 'py') { if (Get-Command $c -ErrorAction SilentlyContinue) { & $c -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>$null; if ($LASTEXITCODE -eq 0) { $py = $c; break } } }
    if (-not $py) { Write-Host 'Ripcord needs Python 3.10 or newer: https://www.python.org/downloads/ (tick "Add to PATH"), then run this again.'; return }
    $from = 'https://github.com/Adyanullah-Khan/ripcord/archive/refs/heads/main.zip'
    if ($PSScriptRoot -and (Test-Path "$PSScriptRoot\pyproject.toml")) { $from = $PSScriptRoot }  # run from a copy you downloaded
    Write-Host 'Installing Ripcord...'
    & $py -m pip install --quiet --disable-pip-version-check --upgrade $from
    if ($LASTEXITCODE -ne 0) { Write-Host 'The install did not finish. The reason is above.'; return }
    & $py -m ripcord shortcut
    & $py -m ripcord connect
    & $py -m ripcord check
    Write-Host "`nOpen Ripcord from the Start menu, then press Ctrl+Alt+Space anywhere."
}
