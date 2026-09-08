# Frosted Glass — Windows cursor scheme

A complete 17-pointer Windows mouse cursor scheme: translucent dark slate blue glass with
a flat white edge, speckled frost texture and a soft drop shadow. No glow, no
bloom. Rendered from vector source at 5 resolutions (32/48/64/96/128 px) so it
stays sharp on high-DPI displays.

![the set](preview/set.png)

The glass is genuinely semi-transparent — content behind the pointer shows
through:

![translucency](preview/translucency.png)

> **On "frosted":** Windows cursors cannot sample or blur what is behind them —
> there is no backdrop-blur for the pointer. The frosted look is simulated with
> a translucent tinted body plus a per-pixel speckle texture. Nothing behind the
> pointer is actually blurred.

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
git clone https://github.com/FengYuchen1314/frosted-glass-cursors.git
powershell -ExecutionPolicy Bypass -File .\frosted-glass-cursors\install.ps1
```

`install.ps1` is idempotent — running it twice is safe and will not clobber the
backup taken on first run. It performs exactly these steps:

1. Copies `cursors/*.cur` and `cursors/*.ani` to
   `%LOCALAPPDATA%\Microsoft\Windows\Cursors\FrostedGlass\`.
2. Exports the current `HKCU\Control Panel\Cursors` to
   `…\FrostedGlass\cursors-backup.reg` — **only if that file does not already
   exist**, so the first-run backup is never overwritten by a later reinstall.
   If an older `…\NeonGlow\cursors-backup.reg` is present (this set shipped
   under that name first), it is carried over instead of taking a fresh
   snapshot. Without that migration the "backup" would capture the previously
   installed scheme rather than the user's real original pointers.
3. Writes a `Frosted Glass` entry under `HKCU\Control Panel\Cursors\Schemes` so
   the scheme appears in Settings → Bluetooth & devices → Mouse → Additional
   mouse settings → Pointers, and removes the stale `Neon Glow` entry.
4. Sets `ThemeChangesMousePointers = 0` under
   `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes`, saving the previous
   value to `…\FrostedGlass\theme-pointers.bak` on first run. This stops
   *interactive* theme switches from taking the pointers back. It does **not**
   cover logon — see [Three traps](#three-traps) below.
5. Sets the 17 pointer values, `(default) = "Frosted Glass"`, `Scheme Source = 2`.
6. Calls `SetProcessDPIAware()` and then
   `SystemParametersInfo(SPI_SETCURSORS, 0, NULL, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE)`.
   **The DPI call is not optional** — see [Three traps](#three-traps).
7. Drops a shortcut in the user's Startup folder that re-runs
   `apply-cursors.ps1 -Delay 20` at every sign-in. **Step 4 on its own does not
   make the install survive a reboot** — see [Three traps](#three-traps).

**No reboot and no sign-out are needed.** The pointer changes immediately. Some
already-running apps keep their old cursor until they next receive focus.

### Verify

Consider the install successful only if all four checks pass:

```powershell
$d = "$env:LOCALAPPDATA\Microsoft\Windows\Cursors\FrostedGlass"

# 1. the scheme is active
(Get-ItemProperty 'HKCU:\Control Panel\Cursors').'(default)'        # -> Frosted Glass

# 2. all 17 files exist
(Get-ChildItem $d -Include *.cur,*.ani -Recurse).Count              # -> 17

# 3. themes can no longer reset the pointers
(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes').ThemeChangesMousePointers  # -> 0

# 4. Windows can actually parse every file
Add-Type -Namespace W -Name U -MemberDefinition @'
[DllImport("user32.dll", CharSet=CharSet.Unicode)]
public static extern System.IntPtr LoadCursorFromFile(string path);
'@
Get-ChildItem $d -Include *.cur,*.ani -Recurse |
  ForEach-Object { "{0} {1}" -f $_.Name, ([W.U]::LoadCursorFromFile($_.FullName) -ne [IntPtr]::Zero) }
# every line must end in True
```

### Uninstall

```powershell
powershell -ExecutionPolicy Bypass -File .\frosted-glass-cursors\revert.ps1
```

Restores `cursors-backup.reg` if present (checking the `FrostedGlass` folder
first, then the legacy `NeonGlow` one), otherwise falls back to the stock
Windows Aero pointers, removes both scheme entries from the dropdown, restores
`ThemeChangesMousePointers` from `theme-pointers.bak`, and re-applies via
`SPI_SETCURSORS`. The cursor files are left on disk; delete
`%LOCALAPPDATA%\Microsoft\Windows\Cursors\FrostedGlass` to remove them.

### Failure modes to expect

| Symptom | Cause | Fix |
|---|---|---|
| Script blocked from running | Execution policy | Invoke with `-ExecutionPolicy Bypass` as shown above |
| `NativeCommandError` from `reg.exe` despite success | PowerShell 5.1 wraps a native exe's stderr in an ErrorRecord under `-ErrorAction Stop` | Already handled — never add `2>$null` to the `reg.exe` calls in these scripts |
| Pointer unchanged in one app | That process has not refreshed its cursor | Focus another window and back, or restart the app |
| **Pointer is back to the Windows default after a reboot** | The active theme re-applied its own `[Control Panel\Cursors]` section at logon. `HKCU\Control Panel\Cursors` still reads as this scheme — only the session reverted | The Startup shortcut re-applies it 20s after sign-in. Check it is still in `shell:startup`, and that `…\FrostedGlass\apply-log.txt` gained a line at the last sign-in. `ThemeChangesMousePointers = 0` alone is **not** enough |
| **Pointer is half size on a high-DPI display** | `SPI_SETCURSORS` was called from a DPI-unaware process, so Windows reloaded the cursors in a virtualised 96-DPI context and chose the 32px frame | `install.ps1` calls `SetProcessDPIAware()` first. Never call `SPI_SETCURSORS` from PowerShell without it |
| Pointer hard to see on a white page | Expected trade-off — see [Legibility](#legibility) | Raise `ALPHA`, or darken the mid stop of `GLASS` |
| Pointer looks the wrong size | User's `CursorBaseSize` is not 32 | Leave it — the files carry 32/48/64/96/128 px and Windows picks to match |

---

## <a id="three-traps"></a>Three traps this installer works around

All three were found by measuring the live cursor with `GetCursorInfo` +
`GetIconInfo` + `GetDIBits` and comparing its ink extents against the frames in
the file, rather than by reading the registry — in every case the registry read
as correct while the screen did not. Do not diagnose this scheme from the
registry alone.

**1. Themes take the pointers back at logon, and the flag does not stop them.**
Every `.theme` file, the stock `spotlight.theme` included, carries a
`[Control Panel\Cursors]` section naming the `aero_*` defaults, and Windows
applies the active theme during sign-in. `ThemeChangesMousePointers = 0` governs
*interactive* theme switching only — measured on Windows 11, the logon path
ignores it and loads the theme's pointers anyway. The symptom is confusing
because `HKCU\Control Panel\Cursors` still points at this scheme afterwards:
only the running session reverted. This is why step 7 exists.

**2. A DPI-unaware caller loads the wrong frame.** `SPI_SETCURSORS` reloads
every cursor in the DPI context of the calling process. PowerShell is
DPI-unaware, so the reload ran at a virtualised 96 DPI and Windows picked the
32px frame out of each file. On a 200% display `SM_CXCURSOR` says 64 while the
live cursor bitmap is 32×32 — a pointer at half its proper size, which reads as
"the cursor shrank" rather than as an installer bug. `SetProcessDPIAware()`
before the call fixes it.

**3. Task Scheduler is the wrong tool for step 7.** The obvious way to re-apply
at logon is a scheduled task, and it is a trap. Registered `-AtLogOn` it sat in
`Queued` and never launched its process — `Get-ScheduledTaskInfo` reported
`LastTaskResult` `0x0` while nothing had run, so even the failure is silent.
A Startup-folder shortcut is launched by Explorer directly in the interactive
session, with none of Task Scheduler's session and principal semantics to get
wrong, and it worked first try. `apply-cursors.ps1` logs its session id to
`apply-log.txt` on every run; a `session=0` line there would mean whatever
launched it was not interactive and `SPI_SETCURSORS` never reached the desktop.

One more thing not to trust: `SystemParametersInfo(SPI_SETCURSORS, …)` has been
observed **returning `False` while the pointers did change**. Verify by
measuring the cursor, not by checking that return value.

To check all of this at once, compare the live cursor against the file it should
have come from:

```powershell
# ink extents of the live pointer should match the frame in arrow.cur:
#   64x64 bitmap, ink 43x60, 1449 opaque px   (32px frame would be ink 22x30)
# the stock aero arrow measures 25x38 / 484 px and is greyscale, so a
# blue mean equal to the red mean means the theme took the pointers back
```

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

Plus `(default) = "Frosted Glass"` (REG_SZ) and `Scheme Source = 2` (REG_DWORD,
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

`source/preview.py` decodes its pixels back out of the generated `.cur`/`.ani`
files rather than reusing the in-memory render, so the sheets double as a
round-trip check on the binary writers.

### Where to edit

| File | Contents |
|---|---|
| `source/neonlib.py` | Mask canvas (`C`), polygon miter-offset, glass/shadow/speckle compositing, and the `.cur` / `.ani` binary writers |
| `source/shapes.py` | Every pointer's geometry and the build list in `gen()` |

Knobs, all in `source/neonlib.py` except `GROW`:

| Constant | Default | Effect |
|---|---|---|
| `GLASS` | 3 dark slate blue stops | Glass tint gradient |
| `GLASS_RED` | 3 dark rose stops | Tint for `unavail.cur` only — deliberately off-palette, it is the set's only semantic colour |
| `ALPHA` | `0.86` | Glass opacity. Lower = more see-through, harder to see |
| `GRAIN` | `0.115` | Frost speckle strength. `0` gives smooth glass. Note it modulates alpha multiplicatively, so raising `ALPHA` much above `0.86` starts clipping the speckle at 255 and flattens the frost |
| `RIM` | `1.45` | White edge width in design units |
| `RIM_COLOR` / `RIM_ALPHA` | white / `0.95` | Edge colour and opacity |
| `GROW` (in `shapes.py`) | `0.0` | Extra bulk under the rim |

Every shape function has the signature `fn(canvas, grow)` and must draw itself
expanded by `grow` in design units — it is called twice, at `grow` and at
`grow + rim`, and the rim is the difference between the two. The design space is 32 units square,
matching a 32 px cursor.

### Constraints worth knowing before you edit

- <a id="legibility"></a>**The white edge is what makes it readable on any
  background, not the glass.** The rim is a hard band between the grown and
  ungrown silhouette — no blur and no bloom anywhere in the pipeline, so it
  reads as an outline and never as a glow. On a white page the rim disappears
  and the dark glass carries the shape; on a dark one the glass recedes and the
  rim carries it. Without it, a translucent pointer cannot be legible on both.
- **Speckle must be applied at the final pixel size.** `speckle()` runs inside
  `write_cur`/`write_ani` after each `resize()`. Applied to the hi-res render
  instead, downsampling averages it into a flat wash and the frost texture
  vanishes.
- **The rim closes gaps narrower than `2 × RIM`, and that is load-bearing.**
  The hand's 1.5-unit finger gaps are narrower than the rim, so the outer
  silhouette seals over them while the glass core keeps them open — and the rim,
  being exactly that difference, comes out filling each gap with white. Widening
  those gaps past `2 × RIM` would replace the white separators with holes. Where
  two parts genuinely overlap and no gap exists (thumb against palm, pen nib
  against body), `lines_layer()` draws the crease instead. See `HAND_CREASE` and
  `PEN_CREASE`.
- **Budget for the miter spike at sharp tips.** A tip with interior angle θ
  extends `(grow + RIM) / sin(θ/2)` past the vertex. Keep that inside the 32-unit box
  or the shape will clip at the canvas edge.
- **Concave notches need to stay wider than `2 × RIM`.** Same mechanism, but
  here the closing is unwanted: `move.cur` builds at `rim=1.2` because at the
  full `1.45` its four inner notches seal and it reads as a diamond instead of a
  four-way arrow. `ibeam` and `cross` are trimmed for the same reason.

## License

MIT — see [LICENSE](LICENSE).
