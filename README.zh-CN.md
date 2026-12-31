# VI-Emotes：NewJeans《OMG》5 人完整团舞 Mod（GTA VI）

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

基于 **SAM 2.1 多目标追踪 + FlowHMR (SMPL-H) + RGBMocap 物理防滑步** 制作的 **GTA VI**（`1.0.2.1` / `VISE 0.9+` / **[VI-Emotes v2.0.1](https://github.com/skicarver522/VI-Emotes)**）**NewJeans《OMG》第一段副歌 5 人完整团舞 Mod**。

支持 **Lucia + Jason + 附近 3 个路人 NPC** 各自跳对应成员的独立骨骼动作、实时大范围穿插走位换队形，并内置 **练习室固定正面机位（Fix-Cam）+ 6 自由度自由镜头（Freecam）**。

![5 人俯视舞台走位轨迹与 6 个关键队形快照](assets/omg_c1_stage_map.jpg)

---

## 核心特性

- **5 人独立动作 + 真实大范围走位换队形**
  - 通过 **宏微观分离架构** 突破 `vi-emotes-pose.asi` 原生 `.vian` 水平位移 `±0.75 m` 的截断限制：
    - **宏观舞台走位表（`omg_c1_stage.luau`，15 Hz）**：每帧按同步时钟贴地平移（`SET_ENTITY_COORDS_NO_OFFSET` + `ground_z`，冻结物理态防跌落抽搐，全段峰值速度 `<= 1.96 m/s`，防穿模最小间距 `>= 0.58 m`，循环接缝跳变 `<= 2.3 cm`）。
    - **微观律动 + 真实跳跃（`omg_c1_m0..m4.vian`，v4）**：100% 保留跳跃/蹦跳高度 `Z` 与 `±0.12 m` 原地律动，5 人全部锁死同一条 `sync_clip` 时间轴。
- **Lucia + Jason 主角优先位 + 15 米自动招募路人**
  - 通过插件内置空间扫描自动在 **15 米** 半径内寻人，基于 `PROTAG_MODELS` 优先将另一位主角（**Jason ↔ Lucia**）拉进 **1 号伴舞位**，其余 3 个位置由最近的路人 NPC 补齐（开跳后新路过的路人会自动按当前节拍无缝补位）。
- **127 BPM 无损音画同步 + 无缝循环**
  - **前奏 Intro（`3.780 s`，2 小节）**：`"너는 말야, he's the one that's living in my system, baby"`（`intro.wav`，帧 `0..112`）
  - **副歌 Loop（`30.236 s`，16 小节）**：完整第一段副歌 `"Oh my, oh my God! ... I'm going crazy, right?"`（`loop.wav`，帧 `113..1019`，带 C1 骨骼 + 走位平滑回环）
- **v4 防手指扭转解剖修正**
  - 内置原生 RAGE 锁骨滚转（`+31°`）+ 耸肩阻尼（`<= 20°`）、严格单自由度 `+Z` 肘关节（`offZ = 0.00°`）、去轴向滚转 `W_rest_v4`、左右手手性掌法线（`L=(0,0,+1)`、`R=(0,0,-1)`）及 `mode=2 (kAlignParent)` 手指编码，完美兼容 `game_palm=1`。
- **内置练习室正面机位 + 6 自由度 Freecam**
  - 跳舞期间一键切到舞台正前方 `5.4 m` 练习室 Fix ver. 机位，并支持键鼠/手柄自由飞行运镜，**飞镜头时绝不打断跳舞**。

---

## 默认角色分配与 C 位数据

| 槽位 | 游戏内角色 | 对应成员 | `.vian` 动作文件 | C 位占比（全程 / 副歌） | 走位总长 | 主导 C 位段落 |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Role 0（主控）** | **Lucia**（玩家） | **Haerin**（`M0`） | `omg_c1_m0.vian` | `26.6%` / `22.3%` | `14.59 m` | 开场前奏（`61%`）+ 副歌后段 `24 / I know`（`89%`） |
| **Role 1（优先位）** | **Jason**（自动优先） | **Hanni**（`M2`） | `omg_c1_m2.vian` | **`32.0%`** / **`31.1%`** | **`17.85 m`** | **副歌第一段 `Oh my God #1`（`100%` 霸榜正中）** |
| **Role 2** | 附近路人 #1 | **Minji**（`M1`） | `omg_c1_m1.vian` | `11.8%` / `13.2%` | `16.63 m` | 左翼大穿梭 + 结尾高潮齐跳（`53%`） |
| **Role 3** | 附近路人 #2 | **Danielle**（`M3`） | `omg_c1_m3.vian` | `8.5%` / `9.6%` | `13.61 m` | 右翼穿插 |
| **Role 4** | 附近路人 #3 | **Hyein**（`M4`） | `omg_c1_m4.vian` | `21.2%` / `23.8%` | `15.70 m` | 副歌第二段 `Oh my God #2`（`42%`） |

*（Lucia 与 Jason 合计独占约 **59%** 正 C 位时长；如需互换主角对应成员，用 `pipeline/squad_stage_to_vian.py --player-member <0..4> --partner1-member <0..4>` 即可几秒重新映射。）*

---

## 前置要求

- **GTA VI（`1.0.2.1`）** + **VISE `0.9+`**
- 已安装 **[VI-Emotes `v2.0.1`](https://github.com/skicarver522/VI-Emotes/releases)**（`vi-emotes-pose.asi 1.0.64`）
- Python 3.8+（仅运行一键安装脚本时需要）

---

## 安装方法

### 方式一：一键无损安装（推荐）

```bash
git clone https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad.git
cd VI-Emotes-OMG-Squad
python install.py "D:\你的VISE根目录"
```

安装脚本会自动完成：
1. 将 `mod/scripts/` 下的全部动作、无损音频、走位表和引擎文件复制到 `<VISE根目录>/scripts/`；
2. 自动创建 `.omg_squad.bak` 备份，并以幂等方式挂载最小补丁到 `vi_emotes_queue.luau`（+1 行）、`vi_emotes.luau`（仅 +85 字节，自动校验 `<= 256 KiB` 上限）及 `vi_emotes_rdr.luau`（注册到轮盘第 1 页第 1 位，并自动保持 `Insert` 菜单 `<= 157` 动作上限）。

### 方式二：手动安装

1. 将 `mod/scripts/` 目录中的所有文件合并复制到 `<VISE根目录>/scripts/`。
2. 在 `scripts/lib/vi_emotes_queue.luau` 最后一个 `end` 之前加上一行：`require("vi_emotes_stage")(vx, E)`。
3. 在 `scripts/vi_emotes.luau` 中做两处极小改动：
   - 在 `require("vi_emotes_queue")(vx, { ... })` 的参数表里补充：`current_t = function() return current_t end,`；
   - 将 `elseif settings.cancel_on_move and not ui.wheel_open then` 改为 `elseif settings.cancel_on_move and not ui.wheel_open and not vx.stage_cam_on then`。
4. 将 `install.py` 中的 `omg_c1_m0` 条目添加到 `scripts/lib/vi_emotes_rdr.luau` 最前面。

---

## 游戏内操作说明

1. 找一片较开阔、周围 15 米内有路人（想让 Jason 一起跳则先带在 15 米内）的平地。
2. 打开动作轮盘（键盘 **`B`**，或手柄 **`左方向键 + R3`**），选择第 1 页第 1 个 **`NewJeans - OMG Squad (5P)`**。
3. **内置舞台正面机位 / 6 自由度 Freecam**（任意舞蹈动作期间均可开关，不打断跳舞）：

| 功能 | 键盘 | 手柄 |
| :--- | :--- | :--- |
| **开启 / 关闭舞台自由镜头** | **`F7`** | **`右方向键 + R3`** |
| **一键回正到正前方练习室机位** | **`R`** | **`下方向键 + R3`** |
| **前后左右飞行** | `W / S / A / D` | `左摇杆` |
| **视角转向（偏航 / 俯仰）** | `方向键 ↑ ↓ ← →` | `右摇杆` |
| **上升 / 下降** | `Space / Ctrl` | `RT / LT` |
| **飞行加速（3×）** | `Shift` | `RB` |
| **焦距缩放（FOV）** | `Z / C` | `LB + 上 / 下方向键` |
| **画面倾斜（Roll）** | `Q / E` | — |

---

## 自制其他 5 人团舞（完整开源工具链）

本仓库 [`pipeline/`](pipeline/) 目录包含从练习室固定机位视频到 GTA VI 5 人团舞的全套脚本：

1. **[`OMG_Squad5_Colab.ipynb`](pipeline/OMG_Squad5_Colab.ipynb)** — Colab（支持 L4 / A100 / G4）一键批处理 Notebook：
   - [`sam2_squad_track.py`](pipeline/sam2_squad_track.py)：**SAM 2.1 Large** 一次性 5 人多目标联合追踪 + 服装 HSV Re-ID 防串人检测 + 16 帧五色抽检图；
   - [`run_flowhmr_squad.py`](pipeline/run_flowhmr_squad.py)：单次加载 **FlowHMR** 引擎循环跑完 5 位成员（`--static_camera --postprocess` 启用 RGBMocap 防滑步）。
2. **[`squad_stage_to_vian.py`](pipeline/squad_stage_to_vian.py)** 与 **[`flowhmr_to_vian.py`](pipeline/flowhmr_to_vian.py)** — 自动联合标定固定机位地板坐标系、解算防穿模 5 人舞台走位、输出 C 位占比报告与俯视队形图，并批量导出防手指扭转的 v4 `.vian` 与 15 Hz Luau 走位表。

---

## 致谢

- **[VI-Emotes](https://github.com/skicarver522/VI-Emotes)**（`vi-emotes-pose.asi 1.0.64`）与 **[VISE](https://github.com/letilav0/VISE)**
- **[FlowHMR](https://github.com/flowhmr/flowhmr)**（SMPL-H + RGBMocap）与 **Ultralytics SAM 2.1**
- 编舞参考：NewJeans — *"OMG"* Dance Practice (Fix ver.)
