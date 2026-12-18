# Creates (or fixes) the "Lesson Formatter" shortcut on the desktop, with formatter.ico as its icon.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File make_shortcut.ps1
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$lnk  = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Lesson Formatter.lnk'

$s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$s.TargetPath       = Join-Path $here 'formatter.bat'
$s.WorkingDirectory = $here
$s.IconLocation     = (Join-Path $here 'formatter.ico') + ',0'
$s.Description      = 'Paste messy lesson text, get it organised'
$s.Save()

# Ask Explorer to pick up the new icon.
ie4uinit.exe -show
Write-Host "Shortcut ready: $lnk"
