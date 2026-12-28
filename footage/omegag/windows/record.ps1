# Record omegaG on a disposable GitHub Windows runner.
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot; $out = "$here\out"; New-Item -ItemType Directory -Force $out | Out-Null
function Shot($name) {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
  [Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size); $bmp.Save("$out\$name.png")
}
Set-DisplayResolution -Width 1920 -Height 1080 -Force | Out-Null

# Dark mode, and no first-run pages.
$p = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize'
Set-ItemProperty $p AppsUseLightTheme 0; Set-ItemProperty $p SystemUsesLightTheme 0
New-Item -Force 'HKLM:\SOFTWARE\Policies\Microsoft\Edge' | Out-Null
Set-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\Edge' HideFirstRunExperience 1 -Type DWord
Stop-Process -Name explorer -Force; Start-Sleep 4

# Linux side: tmux inside WSL.
wsl --install -d Ubuntu-24.04 --no-launch
Push-Location $here
wsl -d Ubuntu-24.04 -u root -- bash ./wsl.sh
wsl --terminate Ubuntu-24.04
wsl --set-default Ubuntu-24.04
wsl -d Ubuntu-24.04 -- bash ./session.sh
Pop-Location

# Windows Terminal on tmux, with the browser behind it.
$wt = "$env:LOCALAPPDATA\Packages\Microsoft.WindowsTerminal_8wekyb3d8bbwe\LocalState"
New-Item -ItemType Directory -Force $wt | Out-Null
'{ "launchMode": "maximized", "theme": "dark", "warning.confirmCloseAllTabs": false, "profiles": { "defaults": { "font": { "face": "Cascadia Mono", "size": 16 } } } }' | Set-Content "$wt\settings.json"
(New-Object -ComObject Shell.Application).MinimizeAll(); Start-Sleep 1
$guide = "file:///$($env:OMEGAG -replace '\\','/')/website/mapping.html"
Start-Process msedge -ArgumentList '--no-first-run', '--start-maximized', '--force-dark-mode', $guide
Start-Sleep 8
Start-Process wt.exe -ArgumentList '--maximized', 'new-tab', '--title', 'tmux', '--suppressApplicationTitle', 'wsl.exe', '-d', 'Ubuntu-24.04', '--', 'tmux', 'attach', '-t', 'work'
Start-Sleep 6

New-Item -ItemType Directory -Force "$env:APPDATA\ds4cc" | Out-Null
Copy-Item "$here\config.toml" "$env:APPDATA\ds4cc\config.toml"
# The installer omegaG's site gives Windows users.
Invoke-WebRequest https://github.com/VeigaPunk/DS4CC/releases/download/v3.1.0/DS4CC-Setup.exe -OutFile "$env:TEMP\DS4CC-Setup.exe"
Start-Process "$env:TEMP\DS4CC-Setup.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/TASKS=desktopicon' -Wait
Get-Process ds4cc -ErrorAction SilentlyContinue | Stop-Process -Force
$env:RUST_LOG = 'debug'
Start-Process "$env:LOCALAPPDATA\DS4CC\ds4cc.exe" -RedirectStandardError "$out\ds4cc.log" -RedirectStandardOutput "$out\ds4cc.out"
Start-Sleep 8
Get-Content "$out\ds4cc.log"
Shot start
$psi = New-Object Diagnostics.ProcessStartInfo 'ffmpeg', "-y -hide_banner -f gdigrab -framerate 30 -draw_mouse 1 -i desktop -c:v libx264 -preset ultrafast -crf 14 -pix_fmt yuv420p `"$out\windows.mkv`""
$psi.UseShellExecute = $false; $psi.RedirectStandardInput = $true; $psi.CreateNoWindow = $true
$rec = [Diagnostics.Process]::Start($psi)
Start-Sleep 2
python "$here\..\pad.py" "$here\show.txt" vigem "$out\events.jsonl"
Start-Sleep 1
$rec.StandardInput.Write('q'); $rec.WaitForExit(20000)
Shot end
Get-Content "$out\ds4cc.log" -Tail 8
