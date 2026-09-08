# Install the "Frosted Glass" cursor scheme for the current user (no admin needed).
$ErrorActionPreference = 'Stop'

$SchemeName = 'Frosted Glass'
$Src    = Join-Path $PSScriptRoot 'cursors'
$Root   = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Cursors'
$Dest   = Join-Path $Root 'FrostedGlass'
$Legacy = Join-Path $Root 'NeonGlow'      # this set shipped under that name first
$Key    = 'HKCU:\Control Panel\Cursors'

# registry value name -> file, in the order Windows stores scheme strings
$Map = [ordered]@{
  'Arrow'       = 'arrow.cur'
  'Help'        = 'help.cur'
  'AppStarting' = 'working.ani'
  'Wait'        = 'busy.ani'
  'Crosshair'   = 'cross.cur'
  'IBeam'       = 'ibeam.cur'
  'NWPen'       = 'pen.cur'
  'No'          = 'unavail.cur'
  'SizeNS'      = 'ns.cur'
  'SizeWE'      = 'ew.cur'
  'SizeNWSE'    = 'nwse.cur'
  'SizeNESW'    = 'nesw.cur'
  'SizeAll'     = 'move.cur'
  'UpArrow'     = 'up.cur'
  'Hand'        = 'link.cur'
  'Pin'         = 'pin.cur'
  'Person'      = 'person.cur'
}

# ---- 1. copy cursor files -------------------------------------------------
New-Item -ItemType Directory -Force -Path $Dest | Out-Null
foreach ($f in $Map.Values) {
  $s = Join-Path $Src $f
  if (-not (Test-Path $s)) { throw "missing generated cursor: $s" }
  Copy-Item $s (Join-Path $Dest $f) -Force
}
Copy-Item (Join-Path $PSScriptRoot 'apply-cursors.ps1') (Join-Path $Dest 'apply-cursors.ps1') -Force
Write-Output "installed $($Map.Count) cursor files -> $Dest"

# ---- 2. back up the current settings --------------------------------------
# Carry forward a backup made by the older "NeonGlow" install, otherwise the
# first run here would snapshot the neon scheme and revert.ps1 could never get
# back to what the user actually had before any of this was installed.
$Backup = Join-Path $Dest 'cursors-backup.reg'
$LegacyBackup = Join-Path $Legacy 'cursors-backup.reg'
if ((-not (Test-Path $Backup)) -and (Test-Path $LegacyBackup)) {
  Copy-Item $LegacyBackup $Backup -Force
  Write-Output "carried over the original backup from the previous install"
}
if (-not (Test-Path $Backup)) {
  $null = & reg.exe export 'HKCU\Control Panel\Cursors' $Backup /y
  if ($LASTEXITCODE -ne 0) { throw "reg export failed ($LASTEXITCODE)" }
  Write-Output "backed up previous settings -> $Backup"
} else {
  Write-Output "keeping existing backup -> $Backup"
}

# ---- 3. register the scheme so it shows up in Settings ---------------------
$Paths = @($Map.Values | ForEach-Object { Join-Path $Dest $_ })
$SchemeStr = ($Paths -join ',')
$SchemesKey = Join-Path $Key 'Schemes'
if (-not (Test-Path $SchemesKey)) { New-Item -Path $SchemesKey -Force | Out-Null }
New-ItemProperty -Path $SchemesKey -Name $SchemeName -Value $SchemeStr `
                 -PropertyType String -Force | Out-Null
# drop the stale dropdown entry from the old name, if one is there
Remove-ItemProperty -Path $SchemesKey -Name 'Neon Glow' -ErrorAction SilentlyContinue

# ---- 4. stop themes from overwriting the pointers --------------------------
# A .theme file carries its own [Control Panel\Cursors] section. While
# ThemeChangesMousePointers is set, Windows re-applies it at logon and this
# scheme silently reverts: the registry below still reads as ours, but the
# session loads the theme's stock aero pointers instead.
$ThemeKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes'
$ThemeBak = Join-Path $Dest 'theme-pointers.bak'
$prev = (Get-ItemProperty $ThemeKey -ErrorAction SilentlyContinue).ThemeChangesMousePointers
if ((-not (Test-Path $ThemeBak)) -and $null -ne $prev) {
  Set-Content -Path $ThemeBak -Value $prev -Encoding ascii
}
Set-ItemProperty $ThemeKey -Name ThemeChangesMousePointers -Value 0 -Type DWord
Write-Output "themes no longer allowed to change the pointers"

# ---- 5. apply it ----------------------------------------------------------
foreach ($name in $Map.Keys) {
  Set-ItemProperty -Path $Key -Name $name -Value (Join-Path $Dest $Map[$name])
}
Set-ItemProperty -Path $Key -Name '(default)' -Value $SchemeName
Set-ItemProperty -Path $Key -Name 'Scheme Source' -Value 2 -Type DWord

Add-Type -Namespace Win32 -Name Spi -MemberDefinition @'
[DllImport("user32.dll", SetLastError=true)]
public static extern bool SystemParametersInfo(uint a, uint b, System.IntPtr c, uint d);
[DllImport("user32.dll")]
public static extern bool SetProcessDPIAware();
'@
# PowerShell is DPI-unaware. Without this the reload below runs in a virtualised
# 96-DPI context, so Windows picks the 32px frame out of each file - on a 200%
# display the pointer then comes out at half size.
$null = [Win32.Spi]::SetProcessDPIAware()
$null = [Win32.Spi]::SystemParametersInfo(0x0057, 0, [System.IntPtr]::Zero, 0x03)

Write-Output "scheme '$SchemeName' applied"

# ---- 6. re-apply at logon --------------------------------------------------
# Windows applies the active theme's [Control Panel\Cursors] section during
# logon regardless of ThemeChangesMousePointers - that flag only covers
# interactive theme switching - so without this the session comes up with the
# stock pointers even though the registry still names ours.
#
# A Startup-folder shortcut rather than a scheduled task: Explorer launches it
# directly in the interactive session, with none of Task Scheduler's session
# and principal semantics to get wrong. The delay lives inside the script.
$LnkPath = Join-Path ([Environment]::GetFolderPath('Startup')) 'Frosted Glass Cursors.lnk'
try {
  $exe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
  $ws = New-Object -ComObject WScript.Shell
  $sc = $ws.CreateShortcut($LnkPath)
  $sc.TargetPath  = $exe
  $sc.Arguments   = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" -Delay 20' -f (Join-Path $Dest 'apply-cursors.ps1')
  $sc.WorkingDirectory = $Dest
  $sc.WindowStyle = 7
  $sc.Description = 'Re-apply the Frosted Glass mouse pointers after the logon theme overwrites them.'
  $sc.Save()
  Write-Output "startup entry created (re-applies 20s after sign-in)"
} catch {
  Write-Output "WARNING: could not create the startup entry - $($_.Exception.Message)"
  Write-Output "the pointers will revert to the Windows defaults on the next sign-in"
}
# drop the scheduled task an earlier version of this installer used
Unregister-ScheduledTask -TaskName 'FrostedGlassCursors' -Confirm:$false -ErrorAction SilentlyContinue
