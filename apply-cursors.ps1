# Re-assert the Frosted Glass pointers in the current session.
#
# Run at logon by the scheduled task install.ps1 registers. Windows applies the
# active theme's [Control Panel\Cursors] section during logon and does so even
# with ThemeChangesMousePointers = 0 - that flag only governs interactive theme
# switching - so the session comes up with the stock aero pointers while
# HKCU\Control Panel\Cursors still reads as this scheme. This puts them back.
param([int]$Delay = 0)
$ErrorActionPreference = 'Stop'

# At logon this runs from the Startup folder, which Explorer fires before the
# theme has finished applying its own pointers. Sleeping first lets the theme
# go ahead and lose - re-applying before it would simply be overwritten.
if ($Delay -gt 0) { Start-Sleep -Seconds $Delay }

$Dest = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Cursors\FrostedGlass'
$Key  = 'HKCU:\Control Panel\Cursors'

$Map = [ordered]@{
  'Arrow' = 'arrow.cur'; 'Help' = 'help.cur'; 'AppStarting' = 'working.ani'
  'Wait' = 'busy.ani'; 'Crosshair' = 'cross.cur'; 'IBeam' = 'ibeam.cur'
  'NWPen' = 'pen.cur'; 'No' = 'unavail.cur'; 'SizeNS' = 'ns.cur'
  'SizeWE' = 'ew.cur'; 'SizeNWSE' = 'nwse.cur'; 'SizeNESW' = 'nesw.cur'
  'SizeAll' = 'move.cur'; 'UpArrow' = 'up.cur'; 'Hand' = 'link.cur'
  'Pin' = 'pin.cur'; 'Person' = 'person.cur'
}

# bail out rather than half-apply if the files are gone (uninstalled, profile reset)
foreach ($f in $Map.Values) {
  if (-not (Test-Path (Join-Path $Dest $f))) { exit 1 }
}

foreach ($n in $Map.Keys) {
  Set-ItemProperty -Path $Key -Name $n -Value (Join-Path $Dest $Map[$n])
}
Set-ItemProperty -Path $Key -Name '(default)' -Value 'Frosted Glass'
Set-ItemProperty -Path $Key -Name 'Scheme Source' -Value 2 -Type DWord

Add-Type -Namespace FG -Name Spi -MemberDefinition @'
[DllImport("user32.dll", SetLastError=true)]
public static extern bool SystemParametersInfo(uint a, uint b, System.IntPtr c, uint d);
[DllImport("user32.dll")]
public static extern bool SetProcessDPIAware();
'@
# without this the reload runs at a virtualised 96 DPI and picks the 32px frame
$null = [FG.Spi]::SetProcessDPIAware()
$ok = [FG.Spi]::SystemParametersInfo(0x0057, 0, [System.IntPtr]::Zero, 0x03)

# session 0 means the task was registered non-interactively, and SPI_SETCURSORS
# then lands on a different window station and never reaches the visible desktop
$log = Join-Path $Dest 'apply-log.txt'
# note: the SPI return value is unreliable here - it has been seen returning
# False while the pointers did change, so treat it as a hint, not a verdict
$line = '{0}  spi={1}  session={2}  winsta={3}' -f (Get-Date -Format 's'), $ok,
        (Get-Process -Id $PID).SessionId, $env:SESSIONNAME
Add-Content -Path $log -Value $line
$keep = @(Get-Content $log -ErrorAction SilentlyContinue)
if ($keep.Count -gt 20) { $keep[-20..-1] | Set-Content $log }
