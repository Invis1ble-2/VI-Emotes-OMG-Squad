# VI-Emotes: NewJeans "OMG" 5-Person Full Squad Choreography (GTA VI)

A full **5-dancer synchronized squad emote** (**NewJeans — OMG Chorus 1**) with **real stage formation swaps**, **individual per-member motion capture**, **finger-twist-free v4 RAGE retargeting**, and a **built-in Stage Fix-Cam + 6-DoF Freecam** for **[VI-Emotes v2.0.1](https://github.com/skicarver522/VI-Emotes)** on **GTA VI (build 1.0.2.1 / VISE 0.9+)**.

基于 **SAM 2.1 多目标追踪 + FlowHMR (SMPL-H) + RGBMocap 物理防滑步** 制作的 GTA VI **NewJeans《OMG》5 人完整团舞 Mod**：支持 **Lucia + Jason + 附近 3 个路人 NPC** 各自跳对应成员的独立动作、实时走位穿插换队形，并内置 **练习室固定正面机位 + 自由镜头（Freecam）**。

![5-Member Top-Down Stage Choreography & Formation Snapshots](assets/omg_c1_stage_map.jpg)

---

## Features / 核心特性

- **5 Independent Dancers & Real Formation Swaps (5 人独立动作 + 真实大范围走位)**
  - Bypasses `vi-emotes-pose.asi`'s `±0.75 m` `.vian` horizontal root clamp via a **macro/micro split**:
    - **Macro stage paths (`omg_c1_stage.luau`, 15 Hz)**: Smooth terrain-following entity movement (`SET_ENTITY_COORDS_NO_OFFSET` + `ground_z`, zero fall-pose glitches, peak speed `<= 1.96 m/s`, collision separation `>= 0.58 m`, seamless loop wrap `<= 2.3 cm`).
    - **Micro groove & real jumps (`omg_c1_m0..m4.vian`, v4)**: 100% preserved vertical jump/bounce height `Z`, `±0.12 m` micro pelvis groove, locked to the exact same `sync_clip` clock.
- **Lucia + Jason + 3 Nearby NPCs (主角优先编排 + 15 米自动补位)**
  - Scans a **15 m** radius via `all_world_peds` and automatically prioritizes the other story protagonist (**Jason ↔ Lucia** via `PROTAG_MODELS`) into **Role 1**, filling Roles 2–4 with the 3 closest pedestrians (latecomers automatically join mid-dance in sync).
- **Exact Musical Sync (127 BPM 无损音画同步 + 无缝循环)**
  - **Intro (`3.780 s`, 2 bars)**: `"너는 말야, he's the one that's living in my system, baby"` (`intro.wav`, frames `0..112`)
  - **Loop (`30.236 s`, 16 bars)**: Full Chorus 1 `"Oh my, oh my God! ... I'm going crazy, right?"` (`loop.wav`, frames `113..1019`, seamless C1 pose + trajectory loop closure)
- **Finger-Twist-Free v4 RAGE Retargeting (v4 防手指扭转解剖修正)**
  - Native RAGE clavicle rest roll (`+31°`) + damped shrug (`<= 20°`), exact 1-DOF `+Z` elbow hinge (`offZ = 0.00°`), zero-roll `W_rest_v4`, chiral palm normals (`L=(0,0,+1)`, `R=(0,0,-1)`), and `mode=2 (kAlignParent)` fingers compatible with `game_palm=1`.
- **Built-in Stage Fix-Cam & 6-DoF Freecam (内置舞台正面机位 + 自由运镜)**
  - One keypress frames the entire 5-dancer stage from `5.4 m` straight ahead (just like the `(Fix ver.)` dance practice camera) and lets you fly freely with keyboard or controller **without cancelling the dance**!

---

## Default Role Mapping & C-Position Stats / 角色分配与 C 位数据

| Slot / 槽位 | Game Character / 游戏角色 | Member / 对应成员 | `.vian` Clip | C-Position Share (Full / Chorus) | Stage Travel | Lead Sections / 主导 C 位段落 |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Role 0 (Player)** | **Lucia** (Player) | **Haerin** (`M0`) | `omg_c1_m0.vian` | `26.6%` / `22.3%` | `14.59 m` | Intro (`61%`) & Chorus B1 `24 / I know` (`89%`) |
| **Role 1 (Priority)** | **Jason** (auto-priority) | **Hanni** (`M2`) | `omg_c1_m2.vian` | **`32.0%`** / **`31.1%`** | **`17.85 m`** | **Chorus A1 `Oh my God #1` (`100%`)** |
| **Role 2** | Nearby NPC #1 | **Minji** (`M1`) | `omg_c1_m1.vian` | `11.8%` / `13.2%` | `16.63 m` | Left wing & Chorus B2 climax (`53%`) |
| **Role 3** | Nearby NPC #2 | **Danielle** (`M3`) | `omg_c1_m3.vian` | `8.5%` / `9.6%` | `13.61 m` | Right wing |
| **Role 4** | Nearby NPC #3 | **Hyein** (`M4`) | `omg_c1_m4.vian` | `21.2%` / `23.8%` | `15.70 m` | Chorus A2 `Oh my God #2` (`42%`) |

*(Together, Lucia + Jason hold **~59%** of total C-position screen time across the chorus. You can remap any member to Player/Jason in seconds using `pipeline/squad_stage_to_vian.py --player-member <0..4> --partner1-member <0..4>`.)*

---

## Requirements / 前置依赖

- **GTA VI (build `1.0.2.1`)** running with **VISE `0.9+`**
- **[VI-Emotes `v2.0.1`](https://github.com/skicarver522/VI-Emotes/releases)** (`vi-emotes-pose.asi 1.0.64`) already installed
- Python 3.8+ (only needed for the 1-click installer)

---

## Installation / 安装方法

### Option 1: 1-Click Installer (Recommended / 推荐一键无损安装)

```bash
git clone https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad.git
cd VI-Emotes-OMG-Squad
python install.py "D:\path\to\your\VISE_root"
```

The installer automatically:
1. Copies all files in `mod/scripts/` into `<VISE_root>/scripts/`.
2. Creates `.omg_squad.bak` backups and applies minimal hooks to `vi_emotes_queue.luau` (+1 line), `vi_emotes.luau` (+85 bytes, verified `<= 256 KiB`), and `vi_emotes_rdr.luau` (adds `NewJeans - OMG Squad (5P)` at Page 1 Slot 1 while keeping the 157-emote Insert menu cap).

### Option 2: Manual Install / 手动安装

1. Copy everything inside `mod/scripts/` into `<VISE_root>/scripts/`.
2. In `scripts/lib/vi_emotes_queue.luau`, add `require("vi_emotes_stage")(vx, E)` right before the final `end`.
3. In `scripts/vi_emotes.luau`:
   - Pass `current_t = function() return current_t end,` inside the `require("vi_emotes_queue")(vx, { ... })` table;
   - Update `elseif settings.cancel_on_move and not ui.wheel_open then` to `elseif settings.cancel_on_move and not ui.wheel_open and not vx.stage_cam_on then`.
4. Add the `omg_c1_m0` entry (see `install.py`) to the top of `scripts/lib/vi_emotes_rdr.luau`.

---

## Controls / 游戏内操作说明

1. Open the Emote Wheel (**`B`** on keyboard, or **`D-Pad Left + R3`** on controller) in an open area with NPCs (and Jason) within 15 m.
2. Select Page 1 Slot 1: **`NewJeans - OMG Squad (5P)`**.
3. **Built-in Stage Fix-Cam & 6-DoF Freecam** (works during any active emote without cancelling the dance):

| Action / 功能 | Keyboard / 键盘 | Controller / 手柄 |
| :--- | :--- | :--- |
| **Toggle Stage Fix-Cam / Freecam** | **`F7`** | **`D-Pad Right + R3`** |
| **Reset to Front-Stage Fix-Cam** | **`R`** | **`D-Pad Down + R3`** |
| **Fly (Forward / Back / Strafe)** | `W / S / A / D` | `Left Stick` |
| **Look (Yaw / Pitch)** | `Arrow Keys` | `Right Stick` |
| **Ascend / Descend** | `Space / Ctrl` | `RT / LT` |
| **Boost Speed (3×)** | `Shift` | `RB` |
| **Zoom FOV** | `Z / C` | `LB + D-Pad Up / Down` |
| **Camera Roll** | `Q / E` | — |

---

## Pipeline / 如何制作你自己的 5 人团舞

All reproducible motion-capture and conversion scripts are included under [`pipeline/`](pipeline/):

1. **[`OMG_Squad5_Colab.ipynb`](pipeline/OMG_Squad5_Colab.ipynb)** — Colab (L4 / A100 / G4) notebook running:
   - [`sam2_squad_track.py`](pipeline/sam2_squad_track.py): Simultaneous 5-object **SAM 2.1 Large** tracking with HSV outfit Re-ID swap detection & 16-frame contact sheet QA;
   - [`run_flowhmr_squad.py`](pipeline/run_flowhmr_squad.py): Single-load batch **FlowHMR** (`--static_camera --postprocess` with RGBMocap foot-contact IK).
2. **[`squad_stage_to_vian.py`](pipeline/squad_stage_to_vian.py)** & **[`flowhmr_to_vian.py`](pipeline/flowhmr_to_vian.py)** — Auto-calibrates fixed-camera studio floor projection against FlowHMR metric displacements, solves collision-free 5-person stage trajectories, outputs the C-position report & top-down map, and exports finger-safe v4 `.vian` clips + 15 Hz Luau stage tables.

---

## Credits / 致谢

- **[VI-Emotes](https://github.com/skicarver522/VI-Emotes)** (`vi-emotes-pose.asi 1.0.64`) & **[VISE](https://github.com/letilav0/VISE)**
- **[FlowHMR](https://github.com/flowhmr/flowhmr)** (SMPL-H + RGBMocap) & **Ultralytics SAM 2.1**
- Choreography reference: NewJeans — *"OMG"* Dance Practice (Fix ver.)
