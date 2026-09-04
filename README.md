# Neon Glow — Windows cursor scheme

A complete 17-pointer Windows mouse cursor scheme: dark body, cyan→violet gradient
outline, soft glow, animated spinners. Rendered from vector source at 5 resolutions
(32/48/64/96/128 px) so it stays sharp on high-DPI displays.

![the set](preview/set.png)

---

## AGENT INSTRUCTIONS

This README is written for an AI agent installing the scheme on a user's machine.
Follow it literally. Do not improvise registry edits beyond what is described here.

### Preconditions

| Requirement | Check |
|---|---|
| OS is Windows 10 or 11 | `[Environment]::OSVersion.Version.Major -ge 10` |
| PowerShell available | Windows PowerShell 5.1 is enough; PS 7 also works |
| Admin rights | **Not required.** Everything is per-user (`HKCU` + `%LOCALAPPDATA%`) |

Do not run this on non-Windows hosts. There is no macOS/Linux equivalent —
those platforms do not consume `.cur`/`.ani` files.

### Install

```powershell
git clone https://github.com/FengYuchen1314/neon-glow-cursors.git
powershell -ExecutionPolicy Bypass -File .\neon-glow-cursors\install.ps1
```

`install.ps1` is idempotent — running it twice is safe and will not clobber the
backup taken on first run. It performs exactly these steps:

1. Copies `cursors/*.cur` and `cursors/*.ani` to
   `%LOCALAPPDATA%\Microsoft\Windows\Cursors\NeonGlow\`.
2. Exports the current `HKCU\Control Panel\Cursors` to
   `%LOCALAPPDATA%\Microsoft\Windows\Cursors\NeonGlow\cursors-backup.reg`
   (**only if that file does not already exist**, so the first-run backup is
   never overwritten by a later reinstall).
3. Writes a `Neon Glow` entry under `HKCU\Control Panel\Cursors\Schemes` so the
   scheme appears in Settings → Bluetooth & devices → Mouse → Additional mouse
   settings → Pointers.
4. Sets the 17 pointer values, `(default) = "Neon Glow"`, `Scheme Source = 2`.
5. Calls `SystemParametersInfo(SPI_SETCURSORS, 0, NULL, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE)`.

**No reboot and no sign-out are needed.** The pointer changes immediately. Some
already-running apps keep their old cursor until they next receive focus.

### Verify

Consider the install successful only if all three checks pass:

```powershell
# 1. the scheme is active
(Get-ItemProperty 'HKCU:\Control Panel\Cursors').'(default)'   # -> Neon Glow

# 2. all 17 files exist
(Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Cursors\NeonGlow" -Include *.cur,*.ani -Recurse).Count  # -> 17

# 3. Windows can actually parse every file
Add-Type -Namespace W -Name U -MemberDefinition @'
[DllImport("user32.dll", CharSet=CharSet.Unicode)]
public static extern System.IntPtr LoadCursorFromFile(string path);
'@
Get-ChildItem "$env:LOCALAPPDATA\Microsoft\Windows\Cursors\NeonGlow" -Include *.cur,*.ani -Recurse |
  ForEach-Object { "{0} {1}" -f $_.Name, ([W.U]::LoadCursorFromFile($_.FullName) -ne [IntPtr]::Zero) }
# every line must end in True
```

### Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File .\neon-glow-cursors\revert.ps1
```

Restores `cursors-backup.reg` if present, otherwise falls back to the stock
Windows Aero pointers, removes the `Neon Glow` entry from the Schemes list, and
re-applies via `SPI_SETCURSORS`. The cursor files are left on disk so the user
can re-select the scheme later; delete
`%LOCALAPPDATA%\Microsoft\Windows\Cursors\NeonGlow` to remove them completely.

### Failure modes to expect

| Symptom | Cause | Fix |
|---|---|---|
| Script blocked from running | Execution policy | Invoke with `-ExecutionPolicy Bypass` as shown above |
| `NativeCommandError` from `reg.exe` despite success | PowerShell 5.1 wraps a native exe's stderr in an ErrorRecord under `-ErrorAction Stop` | Already handled — never add `2>$null` to the `reg.exe` calls in these scripts |
| Pointer unchanged in one app | That process has not refreshed its cursor | Focus another window and back, or restart the app |
| Pointer looks the wrong size | User's `CursorBaseSize` is not 32 | Leave it — the files carry 32/48/64/96/128 px and Windows picks to match |

---

## What gets set

`install.ps1` writes these values under `HKCU\Control Panel\Cursors`.
The order below is also the order Windows uses for the comma-separated
`Schemes` string — **preserve it** if you construct that string yourself.

| # | Registry value | File | Role | Hotspot (32px) |
|---|---|---|---|---|
| 0 | `Arrow` | `arrow.cur` | Normal select | 0, 0 |
| 1 | `Help` | `help.cur` | Help select | 0, 0 |
| 2 | `AppStarting` | `working.ani` | Working in background | 0, 0 |
| 3 | `Wait` | `busy.ani` | Busy | 16, 16 |
| 4 | `Crosshair` | `cross.cur` | Precision select | 16, 16 |
| 5 | `IBeam` | `ibeam.cur` | Text select | 16, 16 |
| 6 | `NWPen` | `pen.cur` | Handwriting | 0, 0 |
| 7 | `No` | `unavail.cur` | Unavailable | 16, 16 |
| 8 | `SizeNS` | `ns.cur` | Vertical resize | 16, 16 |
| 9 | `SizeWE` | `ew.cur` | Horizontal resize | 16, 16 |
| 10 | `SizeNWSE` | `nwse.cur` | Diagonal resize 1 | 16, 16 |
| 11 | `SizeNESW` | `nesw.cur` | Diagonal resize 2 | 16, 16 |
| 12 | `SizeAll` | `move.cur` | Move | 16, 16 |
| 13 | `UpArrow` | `up.cur` | Alternate select | 16, 0 |
| 14 | `Hand` | `link.cur` | Link select | 7, 0 |
| 15 | `Pin` | `pin.cur` | Location select | 7, 0 |
| 16 | `Person` | `person.cur` | Person select | 7, 0 |

Plus `(default) = "Neon Glow"` (REG_SZ) and `Scheme Source = 2` (REG_DWORD,
meaning "user-defined scheme").

Both `.ani` files are 24 frames at 2 jiffies each — one revolution in 0.8 s.

![actual size](preview/actual-32px.png)

---

## Regenerating / restyling

The cursors are not hand-drawn bitmaps. `source/` renders them from vector
definitions at 14× supersampling, then downsamples with premultiplied-alpha
Lanczos.

```bash
pip install -r source/requirements.txt
python source/shapes.py     # writes source/out/*.cur, *.ani
python source/preview.py    # writes preview PNGs
```

Then copy `source/out/*` over `cursors/` and re-run `install.ps1`.

### Where to edit

| File | Contents |
|---|---|
| `source/neonlib.py` | Mask canvas (`C`), polygon miter-offset, gradient/glow/shadow compositing, and the `.cur` / `.ani` binary writers |
| `source/shapes.py` | Every pointer's geometry, the palette constants, and the build list in `gen()` |

Key knobs in `source/shapes.py`:

- `NEON` (in `neonlib.py`) — the outline gradient stops. `DANGER` is the
  red/pink variant used only by `unavail.cur`.
- `BODY` — the dark fill gradient.
- `OW = 1.45` — outline width in design units (the design space is 32 units
  square, matching a 32 px cursor).
- `GLOW = 0.5` — glow strength.

Every shape function has the signature `fn(canvas, grow)` and must draw itself
expanded by `grow` in design units. The outline is then computed as
`shape(grow=OW) − shape(grow=0)`, which is why each primitive takes `g`.

Two geometry constraints worth knowing before you edit shapes:

- **Keep concave notches wider than `2 × OW`.** The outline grows into them from
  both sides; a notch narrower than that fills in solid. This is why `move.cur`
  uses a thinner `ow=1.2` and a head base pushed out to `s=7.6`.
- **Budget for the miter spike at sharp tips.** A tip with interior angle θ
  extends `OW / sin(θ/2)` past the vertex. Keep that inside the 32-unit box or
  the glow will clip at the canvas edge.

## License

MIT — see [LICENSE](LICENSE).
