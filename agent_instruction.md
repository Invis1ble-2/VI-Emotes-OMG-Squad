# Agent Installation Instructions (`VI-Emotes-OMG-Squad`)

This document is a strict step-by-step playbook for AI agents asked to install **VI-Emotes: NewJeans 5P Squad Dance Pack** (`OMG`, `Ditto`, `ETA`, `Attention`, `Supernatural`, `Hype Boy`) for **GTA VI (`1.0.2.1`) + VISE + VI-Emotes `v2.0.1`** on Windows.

Follow every gate **in strict order**. Do not skip questions, do not guess paths, and do not proceed if the user fails Gate 1.

---

## Gate 1 — Confirm Game & Working Runner First (MANDATORY STOP GATE)

**Before cloning repos, downloading files, or scanning disks**, ask the user directly:

> Do you already have the **GTA VI (`1.0.2.1`) game files** AND a **working launcher/runner that can already boot into the game**?

- **If NO** (user does not yet have the game or cannot launch the game yet):
  - **STOP IMMEDIATELY and exit the installation workflow.**
  - Tell the user politely that this mod requires an already-working GTA VI (`1.0.2.1`) installation + a VISE-compatible runner first, and they can come back once their game boots cleanly.
  - Do **NOT** download prerequisites, clone files, or search for/provide game files.
- **If YES**: Proceed to **Gate 2**.

---

## Gate 2 — Identify Runner Base, Mod Compatibility & Exact `<VISE_ROOT>`

Many players do not know which runner base they are using, where its actual runtime folder is, or whether it supports VISE mods. **Ask the user**:

1. Which launcher / runner base are you using (for example: **vodka-continued / VODKA**, **Tequila**, **Darner**, **CoinTosser / Hustler**, **larp-more-better**, or another VISE-compatible runner)?
2. Where is that runner installed? (If you are not sure, tell me and I will help locate it from your launcher config / local drives.)

### Reference Table: Common VISE-Compatible Runners & True `<VISE_ROOT>`

`<VISE_ROOT>` is **always the runtime directory where `xinput1_4.dll` / `vise_core.dll` loads beside the actual runner executable** — **never** the GUI launcher/updater folder (`vodka-launcher.exe`, `tequila-launcher.exe`), and **never** the raw `GTA6.Xbox.v1.0.2.1` game data folder.

| Runner Base | Reference Repo | Auto-Discovery Hint | True `<VISE_ROOT>` Placement | Important Notes |
| :--- | :--- | :--- | :--- | :--- |
| **VODKA / `vodka-continued`** | `https://git.gtahub.st/ClemEsBot1/vodka-continued` | Read `paths.larpExe` (or `paths.larp_exe`) in `%APPDATA%\app.skuza.vodka\launcher-config.json` (fallback `%LOCALAPPDATA%\VODKA\launcher-config.json` or `%LOCALAPPDATA%\app.skuza.vodka\launcher-config.json`) | Directory containing the active `vodka*.exe` (usually VODKA root) | Do NOT confuse with `vodka-launcher.exe` / `vodka-setup.exe`. Warn if standalone `bin\ViceHook.dll` or `bin\ViceMenu.asi` exists (can conflict with VISE). Verify launcher config points to the same folder! |
| **Tequila** | `https://git.gtahub.st/github/recompdev--tequila` | Read `paths.larpExe` (or `paths.larp_exe`) in `%APPDATA%\app.tequila.launcher\launcher-config.json` (fallback `%LOCALAPPDATA%\app.tequila.launcher\launcher-config.json`) | Directory containing active `tequila*.exe` (standard), or `native\` if running Tequila Native (`tequila_native.dll` / `tequila-native.exe`) | Do NOT confuse with `tequila-launcher.exe` / `tequila-setup.exe`. Tequila Native requires VISE `v1.2.1+`. |
| **Darner** | `https://git.gtahub.st/TrustNo1/Darner` | Search for `darner.exe` / `darner_native.dll` | `native\` subfolder if `native\darner_native.dll` or `native\xinput1_4.dll` is active; otherwise the `darner.exe` root directory | Darner Native requires VISE `v1.2.1+`. |
| **CoinTosser / Hustler / `larp-more-better` / LarpSandwich** | — | Search for `hustler.exe`, `larp*.exe`, `cointosser*.exe` | Usually `<runner>\bin\` (or `<runner>\amd\` if `amd\hustler.exe` / `amd\hustler_game.dll` is active) | Do NOT install into the outer launcher wrapper if `bin\` holds the actual runtime exe. |
| **Other VISE-compatible runners** | See `https://github.com/letilav0/VISE` | Check `config.json` (`CustomRunnersDir` for AmericasLauncher) or ask user | Folder containing the actual game-launching runtime `.exe` / `vise_core.dll` | Must support VISE (`0.9+`, latest `v1.3+` recommended). |

### Gate 2 Checks Before Proceeding
1. **Confirm `<VISE_ROOT>` with the user** if auto-discovered (especially if multiple runners exist on disk!).
2. **Compatibility check**: If the user's runner does **not** support VISE (e.g., an unsupported loader that cannot load `xinput1_4.dll` / `vise_core.dll`), explain clearly that **VI-Emotes requires VISE** and stop unless the user switches to a VISE-compatible runner (`vodka-continued`, `Tequila`, `Darner`, etc.).
3. **Check running game processes**: Check whether `hustler`, `larp`, `vodka`, `tequila`, `darner`, or `game_scarlett_master` is currently running. If running, ask the user to close the game before continuing.

Only after `<VISE_ROOT>` is confirmed and the game is closed, proceed to **Step 1**.

---

## Step 1 — Obtain This Repository Locally

- Repo URL: `https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad`
- If not already cloned locally, clone it (`git clone https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad.git`) or download and extract the repository ZIP.

---

## Step 2 — Check & Install Prerequisites into `<VISE_ROOT>`

### 2.1 VISE Runtime (`0.9+`, latest recommended — `v1.2.1+` required for Darner Native / Tequila Native)
- **Check**: Verify both `<VISE_ROOT>\vise_core.dll` and `<VISE_ROOT>\plugins\vise-luau.asi` exist.
- **If missing (or outdated for Darner/Tequila Native)**:
  - Download the latest `VISE-Runner-Bundle-*-windows-x64.zip` from `https://github.com/letilav0/VISE/releases/latest`.
  - Extract to a temporary directory and run official `Install-VISE.cmd` targeting the user's runner (it handles VODKA, Tequila, Darner, CoinTosser, larp-more-better, and optional Kerosene cleanly).
  - Re-verify `<VISE_ROOT>\vise_core.dll` and `<VISE_ROOT>\plugins\vise-luau.asi` exist.

### 2.2 VI-Emotes `v2.0.1`
- **Check**: Verify all of the following exist under `<VISE_ROOT>`:
  - `plugins\vi-emotes-pose.asi`
  - `scripts\vi_emotes.luau`
  - `scripts\lib\vi_emotes_queue.luau`
  - `scripts\lib\vi_emotes_rdr.luau`
  - `vi_emotes\ui\fn\fonts\` (required by VISE `0.9+` for wheel font rendering)
- **If missing**:
  - Download `https://github.com/skicarver522/VI-Emotes/releases/download/v2.0.1/VI-Emotes-v2.0.1.zip` (~566 MB).
    - If GitHub is slow or blocked on the user's network, ask whether to use their proxy, a mirror, or a locally downloaded `VI-Emotes-v2.0.1.zip`.
  - Extract to a temp folder, locate the folder containing `plugins\vi-emotes-pose.asi`, and copy its entire tree (`plugins\`, `scripts\`, `vi_emotes\`) into `<VISE_ROOT>`.
  - Re-verify all 5 required paths exist.

---

## Step 3 — Install NewJeans 5P Squad Mod & Patch Scripts

### Preferred Path A — Run `install.py` (Python 3.8+ available)

```bash
python install.py "<VISE_ROOT>"
```

`install.py` is idempotent and non-destructive:
- Copies all 36 mod files from `mod/scripts/` into `<VISE_ROOT>/scripts/` (20 `.vian` clips, lossless `.wav` audio, icons, 4 `*_stage.luau` tables, and `vi_emotes_stage.luau`).
- Creates `.omg_squad.bak` backups of modified VI-Emotes files (first run only).
- Patches `scripts/lib/vi_emotes_queue.luau`, `scripts/vi_emotes.luau`, and `scripts/lib/vi_emotes_rdr.luau`.
- Automatically normalizes CRLF -> LF on `vi_emotes.luau` if needed to stay under VISE 0.9.x's `262,144 B` (256 KiB) source limit.
- Automatically comments out trailing legacy emotes in `vi_emotes_rdr.luau` if active entries exceed VISE's 157-emote Insert menu cap.

### Fallback Path B — Pure PowerShell / Manual Patch (no Python)

Either run `Install.bat` / `installer.ps1` if the user wants the interactive Windows GUI, **or** apply the exact same steps directly:
1. Copy every file under `mod/scripts/` recursively into `<VISE_ROOT>/scripts/`.
2. Back up these 3 files once as `<file>.omg_squad.bak`:
   - `<VISE_ROOT>/scripts/lib/vi_emotes_queue.luau`
   - `<VISE_ROOT>/scripts/vi_emotes.luau`
   - `<VISE_ROOT>/scripts/lib/vi_emotes_rdr.luau`
3. **Patch `lib/vi_emotes_queue.luau`** (UTF-8 **without BOM**):
   - If `require("vi_emotes_stage")` is absent, insert `    require("vi_emotes_stage")(vx, E)` immediately before the final `end`.
4. **Patch `vi_emotes.luau`** (UTF-8 **without BOM**):
   - Inside `require("vi_emotes_queue")({ ... })` right after `clock = function()\n        return sync_clock\n    end,`, add:
     ```lua
         current_t = function()
             return current_t
         end,
     ```
   - Replace `elseif settings.cancel_on_move and not ui.wheel_open then` with:
     `elseif settings.cancel_on_move and not ui.wheel_open and not vx.stage_cam_on then`
   - **Critical byte-limit check**: If the UTF-8 byte length of `vi_emotes.luau` exceeds `262144` bytes and contains `\r\n`, convert `\r\n` -> `\n` and verify final size is `<= 262144` bytes.
5. **Patch `lib/vi_emotes_rdr.luau`** (UTF-8 **without BOM**):
   - Immediately after `return {` at the top of the file, insert any missing entries from `RDR_ENTRIES` in `install.py` (`omg_c1_m0`, `ditto_56s_m0`, `eta_b_m3`, `attn_b_m0`).
   - Count uncommented lines containing `{ id = "`. If count `> 157`, comment out (`-- `) the excess trailing legacy entries at the bottom of the table so active count `<= 157`.

---

## Step 4 — Mandatory Post-Install Verification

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
   - `vi_emotes.luau` size is `<= 262144` bytes.
   - `lib/vi_emotes_queue.luau` contains `require("vi_emotes_stage")(vx, E)`.
   - `vi_emotes.luau` contains both `current_t = function()` and `not vx.stage_cam_on`.
   - `lib/vi_emotes_rdr.luau` contains `omg_c1_m0`, `ditto_56s_m0`, `eta_b_m3`, and `attn_b_m0`, and total uncommented `{ id = "` lines is `<= 157`.

---

## Step 5 — Report to the User

Summarize concisely:
- Which runner base and `<VISE_ROOT>` were patched, and which prerequisites were installed vs already present.
- All 6 dances are now on **Emote Wheel Page 1, Slots 1–6**: `OMG Squad (5P)`, `Ditto Squad (5P)`, `ETA Squad (5P)`, `Attention Squad (5P)`, `Supernatural Squad (5P)`, `Hype Boy Squad (5P)`.
- Quick controls:
  - Open wheel: hold **`B`** (KB) or **`D-Pad Left + R3`** (controller) with NPCs / Jason within 15 m.
  - Toggle Stage Fix-Cam / Freecam during dance: **`F7`** (KB) or **`D-Pad Right + R3`** (controller); **`R`** / **`D-Pad Down + R3`** resets to front view.
- Rollback if ever needed: `python install.py "<VISE_ROOT>" --uninstall` (or click **Uninstall & Restore** in `Install.bat`).
