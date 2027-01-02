# Agent Installation Instructions (`VI-Emotes-OMG-Squad`)

This document is an execution guide for AI coding / desktop agents asked to install **VI-Emotes: NewJeans 5P Squad Dance Pack** (`OMG`, `Ditto`, `ETA`, `Attention`) for **GTA VI (`1.0.2.1`) + VISE + VI-Emotes `v2.0.1`** on Windows.

Follow the steps below in order. Do not skip verification.

---

## 0. Safety & Pre-Flight Checks

1. **Check running game processes**:
   - Check whether `hustler`, `larp`, `game_scarlett_master`, or `vodka` is currently running.
   - If running, **ask the user to close GTA VI before modifying plugins or scripts**, then continue.
2. **Locate the user's VISE root directory** (`<VISE_ROOT>`):
   - The VISE root is the folder that contains `vise_core.dll` and `plugins/vise-luau.asi` (and `scripts/`).
   - Common layouts:
     - **CoinTosser / larp-more-better / Hustler**: `<runner_dir>\bin\`
     - **VODKA**: `<vodka_root>\`
   - Search common runner folders on local drives first; if multiple or none are found, ask the user for the exact path rather than guessing.
   - If the user provides `<runner_dir>` and `<runner_dir>\bin\vise_core.dll` exists, normalize `<VISE_ROOT>` to `<runner_dir>\bin`.
3. **Ensure this repository is available locally**:
   - Repo URL: `https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad`
   - Clone it to a temporary or user-chosen directory if not already present on disk (`git clone https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad.git`), or download and extract the main branch ZIP.

---

## 1. Check & Install Prerequisites

### 1.1 VISE (`0.9+`, latest recommended)
- **Check**: Verify both `<VISE_ROOT>\vise_core.dll` and `<VISE_ROOT>\plugins\vise-luau.asi` exist.
- **If missing**:
  - Download the latest `VISE-Runner-Bundle-*-windows-x64.zip` from `https://github.com/letilav0/VISE/releases/latest`.
  - Extract to a temporary directory and run `Install-VISE.cmd` (or follow its runner placement rules) into the user's runner folder, then re-verify `vise_core.dll` and `plugins\vise-luau.asi`.

### 1.2 VI-Emotes `v2.0.1`
- **Check**: Verify all of the following exist under `<VISE_ROOT>`:
  - `plugins\vi-emotes-pose.asi`
  - `scripts\vi_emotes.luau`
  - `scripts\lib\vi_emotes_queue.luau`
  - `scripts\lib\vi_emotes_rdr.luau`
  - `vi_emotes\ui\fn\fonts\` (required by VISE 0.9+ for wheel font rendering)
- **If missing**:
  - Download `https://github.com/skicarver522/VI-Emotes/releases/download/v2.0.1/VI-Emotes-v2.0.1.zip` (~566 MB).
    - If GitHub download is slow or blocked on the user's network, ask whether to use their proxy, a mirror, or a locally downloaded `VI-Emotes-v2.0.1.zip`.
  - Extract the ZIP to a temp folder, locate the directory containing `plugins\vi-emotes-pose.asi`, and copy its entire tree (`plugins\`, `scripts\`, `vi_emotes\`) into `<VISE_ROOT>`.
  - Re-verify all required files exist.

---

## 2. Install the NewJeans 5P Squad Mod

### Preferred Path A — Run `install.py` (when Python 3.8+ is available)

```bash
python install.py "<VISE_ROOT>"
```

`install.py` is idempotent and non-destructive:
- Copies all 36 mod files from `mod/scripts/` into `<VISE_ROOT>/scripts/` (20 `.vian` clips, lossless `.wav` audio, icons, 4 `*_stage.luau` tables, and `vi_emotes_stage.luau`).
- Creates `.omg_squad.bak` backups of modified VI-Emotes files (first run only).
- Patches `scripts/lib/vi_emotes_queue.luau`, `scripts/vi_emotes.luau`, and `scripts/lib/vi_emotes_rdr.luau`.
- Automatically normalizes CRLF -> LF on `vi_emotes.luau` if needed to stay under VISE 0.9.x's `262,144 B` (256 KiB) source limit.
- Automatically comments out trailing legacy emotes in `vi_emotes_rdr.luau` if active entries exceed VISE's 157-emote Insert menu cap.

### Fallback Path B — Pure PowerShell / Manual Patch (no Python available)

If Python is not installed, do **either**:
- Launch `Install.bat` / `installer.ps1` if the user wants the interactive Windows GUI, **or**
- Perform the exact same operations programmatically in PowerShell/shell:
  1. Copy every file under `mod/scripts/` recursively into `<VISE_ROOT>/scripts/`.
  2. Back up these 3 files once as `<file>.omg_squad.bak`:
     - `<VISE_ROOT>/scripts/lib/vi_emotes_queue.luau`
     - `<VISE_ROOT>/scripts/vi_emotes.luau`
     - `<VISE_ROOT>/scripts/lib/vi_emotes_rdr.luau`
  3. **Patch `lib/vi_emotes_queue.luau`** (UTF-8 **without BOM**):
     - If `require("vi_emotes_stage")` is absent, insert `    require("vi_emotes_stage")(vx, E)` immediately before the final `end`.
  4. **Patch `vi_emotes.luau`** (UTF-8 **without BOM**):
     - Inside the `require("vi_emotes_queue")({ ... })` table right after `clock = function()\n        return sync_clock\n    end,`, add:
       ```lua
           current_t = function()
               return current_t
           end,
       ```
     - Replace `elseif settings.cancel_on_move and not ui.wheel_open then` with:
       `elseif settings.cancel_on_move and not ui.wheel_open and not vx.stage_cam_on then`
     - **Critical byte-limit check**: If the resulting UTF-8 byte length of `vi_emotes.luau` exceeds `262144` bytes and the file uses `\r\n` (CRLF), convert `\r\n` -> `\n` (LF) and re-check that size is `<= 262144` bytes.
  5. **Patch `lib/vi_emotes_rdr.luau`** (UTF-8 **without BOM**):
     - Immediately after `return {` at the top of the file, insert any missing entries from `RDR_ENTRIES` in `install.py` (`omg_c1_m0`, `ditto_56s_m0`, `eta_b_m3`, `attn_b_m0`).
     - Count uncommented lines containing `{ id = "`. If count `> 157`, comment out (`-- `) the excess trailing legacy entries at the bottom of the table so active count `<= 157`.

---

## 3. Mandatory Post-Install Verification

Before reporting completion to the user, verify **every item**:

1. **Asset completeness**:
   - 20 pose files exist under `<VISE_ROOT>/scripts/vi_emotes/poses/`:
     - `omg_c1_m0.vian` .. `omg_c1_m4.vian`
     - `ditto_56s_m0.vian` .. `ditto_56s_m4.vian`
     - `eta_b_m0.vian` .. `eta_b_m4.vian`
     - `attn_b_m0.vian` .. `attn_b_m4.vian`
   - Media folders exist under `<VISE_ROOT>/scripts/vi_emotes/rdr/`:
     - `omg_c1_m0/` (`icon.png`, `intro.wav`, `loop.wav`)
     - `ditto_56s_m0/` (`icon.png`, `intro.wav`, `loop.wav`)
     - `eta_b_m3/` (`icon.png`, `intro.wav`, `loop.wav`)
     - `attn_b_m0/` (`icon.png`, `loop.wav`)
   - 5 Lua stage modules exist under `<VISE_ROOT>/scripts/lib/`:
     - `vi_emotes_stage.luau`, `omg_c1_stage.luau`, `ditto_56s_stage.luau`, `eta_b_stage.luau`, `attn_b_stage.luau`
2. **Script integrity**:
   - None of `vi_emotes.luau`, `lib/vi_emotes_queue.luau`, `lib/vi_emotes_rdr.luau` start with UTF-8 BOM (`EF BB BF`).
   - `vi_emotes.luau` file size is `<= 262144` bytes.
   - `lib/vi_emotes_queue.luau` contains `require("vi_emotes_stage")(vx, E)`.
   - `vi_emotes.luau` contains both `current_t = function()` and `not vx.stage_cam_on`.
   - `lib/vi_emotes_rdr.luau` contains `omg_c1_m0`, `ditto_56s_m0`, `eta_b_m3`, and `attn_b_m0`, and total uncommented `{ id = "` lines is `<= 157`.

---

## 4. What to Tell the User When Done

Summarize concisely:
- Which `<VISE_ROOT>` was patched and whether prerequisites were installed or already present.
- All 4 dances are now on **Emote Wheel Page 1, Slots 1–4**: `OMG Squad (5P)`, `Ditto Squad (5P)`, `ETA Squad (5P)`, `Attention Squad (5P)`.
- Quick controls:
  - Open wheel: hold **`B`** (KB) or **`D-Pad Left + R3`** (controller) with NPCs / Jason within 15 m.
  - Toggle Stage Fix-Cam / Freecam during dance: **`F7`** (KB) or **`D-Pad Right + R3`** (controller); **`R`** / **`D-Pad Down + R3`** resets to front view.
- Rollback command if ever needed: `python install.py "<VISE_ROOT>" --uninstall` (or click **Uninstall & Restore** in `Install.bat`).
