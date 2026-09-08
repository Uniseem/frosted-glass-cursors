# Restore the mouse pointers that were in use before this scheme was installed.
$ErrorActionPreference = 'Stop'

$Root   = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Cursors'
$Dest   = Join-Path $Root 'FrostedGlass'
$Legacy = Join-Path $Root 'NeonGlow'
$Key    = 'HKCU:\Control Panel\Cursors'

# prefer the current folder's backup, fall back to the one the older install made
$Backup = Join-Path $Dest 'cursors-backup.reg'
if (-not (Test-Path $Backup)) { $Backup = Join-Path $Legacy 'cursors-backup.reg' }

if (Test-Path $Backup) {
  # wipe the current values first so no pointer from this scheme lingers
  $keep = @('ContactVisualization', 'CursorBaseSize', 'GestureVisualization', 'Schemes')
  Get-Item $Key | Select-Object -ExpandProperty Property | ForEach-Object {
    if ($keep -notcontains $_) { Remove-ItemProperty -Path $Key -Name $_ -ErrorAction SilentlyContinue }
  }
  # note: do NOT redirect reg.exe stderr here - PS 5.1 turns its success
  # message into a terminating NativeCommandError under -ErrorAction Stop
  $null = & reg.exe import $Backup
  if ($LASTEXITCODE -ne 0) { throw "reg import failed ($LASTEXITCODE)" }
  Write-Output "restored from $Backup"
} else {
  # no backup: fall back to the stock Windows Aero scheme
  $aero = [ordered]@{
    'Arrow' = 'aero_arrow.cur'; 'Help' = 'aero_helpsel.cur'; 'AppStarting' = 'aero_working.ani'
    'Wait' = 'aero_busy.ani'; 'Crosshair' = ''; 'IBeam' = ''; 'NWPen' = 'aero_pen.cur'
    'No' = 'aero_unavail.cur'; 'SizeNS' = 'aero_ns.cur'; 'SizeWE' = 'aero_ew.cur'
    'SizeNWSE' = 'aero_nwse.cur'; 'SizeNESW' = 'aero_nesw.cur'; 'SizeAll' = 'aero_move.cur'
    'UpArrow' = 'aero_up.cur'; 'Hand' = 'aero_link.cur'; 'Pin' = 'aero_pin.cur'
    'Person' = 'aero_person.cur'
  }
  foreach ($n in $aero.Keys) {
    $v = $aero[$n]
    if ($v -ne '') { $v = "C:\Windows\cursors\$v" }
    Set-ItemProperty -Path $Key -Name $n -Value $v
  }
  Set-ItemProperty -Path $Key -Name '(default)' -Value 'Windows Aero'
  Write-Output 'no backup found - reset to the stock Windows Aero pointers'
}

# drop the scheme entries from the Settings dropdown
$SchemesKey = Join-Path $Key 'Schemes'
foreach ($n in @('Frosted Glass', 'Neon Glow')) {
  Remove-ItemProperty -Path $SchemesKey -Name $n -ErrorAction SilentlyContinue
}

# hand the pointers back to the theme engine
$ThemeKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes'
$ThemeBak = Join-Path $Dest 'theme-pointers.bak'
if (Test-Path $ThemeBak) {
  $v = [int]((Get-Content $ThemeBak -Raw).Trim())
  Set-ItemProperty $ThemeKey -Name ThemeChangesMousePointers -Value $v -Type DWord
  Remove-Item $ThemeBak -Force
  Write-Output "restored ThemeChangesMousePointers = $v"
} else {
  Set-ItemProperty $ThemeKey -Name ThemeChangesMousePointers -Value 1 -Type DWord
  Write-Output "ThemeChangesMousePointers set back to 1 (no saved value found)"
}

Add-Type -Namespace Win32 -Name Spi -MemberDefinition @'
[DllImport("user32.dll", SetLastError=true)]
public static extern bool SystemParametersInfo(uint a, uint b, System.IntPtr c, uint d);
[DllImport("user32.dll")]
public static extern bool SetProcessDPIAware();
'@
$null = [Win32.Spi]::SetProcessDPIAware()
$null = [Win32.Spi]::SystemParametersInfo(0x0057, 0, [System.IntPtr]::Zero, 0x03)

$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Frosted Glass Cursors.lnk'
if (Test-Path $lnk) { Remove-Item $lnk -Force }
Unregister-ScheduledTask -TaskName 'FrostedGlassCursors' -Confirm:$false -ErrorAction SilentlyContinue
Write-Output 'removed the logon entry'

Write-Output 'done - pointers reverted'
Write-Output "(the cursor files are still in $Dest if you want them back)"
