# Install the "Neon Glow" cursor scheme for the current user (no admin needed).
$ErrorActionPreference = 'Stop'

$SchemeName = 'Neon Glow'
$Src  = Join-Path $PSScriptRoot 'cursors'
$Dest = Join-Path $env:LOCALAPPDATA 'Microsoft\Windows\Cursors\NeonGlow'
$Key  = 'HKCU:\Control Panel\Cursors'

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
Write-Output "installed $($Map.Count) cursor files -> $Dest"

# ---- 2. back up the current settings --------------------------------------
$Backup = Join-Path $Dest 'cursors-backup.reg'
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

# ---- 4. apply it ----------------------------------------------------------
foreach ($name in $Map.Keys) {
  Set-ItemProperty -Path $Key -Name $name -Value (Join-Path $Dest $Map[$name])
}
Set-ItemProperty -Path $Key -Name '(default)' -Value $SchemeName
Set-ItemProperty -Path $Key -Name 'Scheme Source' -Value 2 -Type DWord

Add-Type -Namespace Win32 -Name Spi -MemberDefinition @'
[DllImport("user32.dll", SetLastError=true)]
public static extern bool SystemParametersInfo(uint a, uint b, System.IntPtr c, uint d);
'@
$null = [Win32.Spi]::SystemParametersInfo(0x0057, 0, [System.IntPtr]::Zero, 0x03)

Write-Output "scheme '$SchemeName' applied"
