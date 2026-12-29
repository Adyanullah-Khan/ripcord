# Sets up Ripcord for you only, with no administrator rights: Python and Claude Code if they are missing, then Ripcord itself,
# its Start menu shortcut and its connection to Claude Code. Install-Ripcord.cmd runs this.
& {
    $ErrorActionPreference = 'Continue'
    function Say($t) { Write-Host "  $t" -ForegroundColor DarkYellow }
    function Refresh { $env:Path = (@($env:Path, [Environment]::GetEnvironmentVariable('Path', 'User'), [Environment]::GetEnvironmentVariable('Path', 'Machine'), "$HOME\.local\bin") | ? { $_ }) -join ';' }
    function Find-Python {
        $tries = @('python', 'py') + @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | % { $_.FullName })
        foreach ($c in $tries) {
            if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { continue }
            $p = & $c -c 'import sys, tkinter; print(sys.executable if sys.version_info >= (3, 10) else str())' 2>$null
            if ($LASTEXITCODE -eq 0 -and $p) { return "$p" }  # the Microsoft Store's stand-in for python fails here
        }
    }
    Write-Host "`n  Ripcord`n" -ForegroundColor White

    $py = Find-Python
    if (-not $py) {
        if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Say 'Install Python from https://www.python.org/downloads/ first, then open this again.'; return }
        Say 'Getting Python (about a minute)...'
        winget install --id Python.Python.3.12 -e --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null
        Refresh; $py = Find-Python
        if (-not $py) { Say 'Python did not install. Get it from https://www.python.org/downloads/, then open this again.'; return }
    }

    Say 'Installing Ripcord...'
    $from = 'https://github.com/Adyanullah-Khan/ripcord/archive/refs/heads/main.zip'
    if ($env:RIPCORD_FROM) { $from = $env:RIPCORD_FROM } elseif ($PSScriptRoot -and (Test-Path "$PSScriptRoot\pyproject.toml")) { $from = $PSScriptRoot }  # a copy you downloaded
    # a Ripcord that is already open is closed first, with its helpers, so that its files can be replaced
    $all = @(Get-CimInstance Win32_Process); $old = @($all | ? { $_.Name -eq 'pythonw.exe' -and $_.CommandLine -match '-m ripcord\s*$' } | % { $_.ProcessId })
    $all | ? { $old -contains $_.ProcessId -or $old -contains $_.ParentProcessId } | % { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    if ($old) { Start-Sleep 1 }
    & $py -m pip install --quiet --disable-pip-version-check --upgrade $from
    if ($LASTEXITCODE -ne 0) { Say 'Ripcord did not install. The reason is above.'; return }

    $claude = & $py -c 'from ripcord import engine; print(engine.claude() or str())'
    if (-not $claude) {
        Say 'Getting Claude Code from claude.ai...'
        # in a window of its own process, as that script ends the PowerShell it runs in if something goes wrong
        powershell -NoProfile -ExecutionPolicy Bypass -Command 'irm https://claude.ai/install.ps1 | iex' | Out-Null
        Refresh; $claude = & $py -c 'from ripcord import engine; print(engine.claude() or str())'
        if (-not $claude) { Say 'Claude Code did not install. Get it from https://claude.com/claude-code, then open this again.'; return }
    }
    & $claude auth status 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) { Say 'Sign in to Claude in the browser window that opens.'; & $claude auth login }

    Say 'Getting its hearing (about 560 MB, once). Your voice stays on this PC...'
    & $py -m ripcord ears 2>$null
    if ($LASTEXITCODE -ne 0) { Say 'The speech models did not download. You can still type; it tries again when you talk.' }
    Say 'Connecting it to Claude Code...'
    & $py -m ripcord connect | Out-Null
    & $py -m ripcord shortcut
    & $py -m ripcord check
    if ($LASTEXITCODE -ne 0) { Say 'Something above still needs doing. Fix it, then open this again.'; return }
    Write-Host "`n  Ready. Press Ctrl+Alt+R anywhere and say what you want.`n" -ForegroundColor White
    if (-not $env:RIPCORD_QUIET) { Start-Process (Join-Path (Split-Path $py) 'pythonw.exe') '-m ripcord' }
}
