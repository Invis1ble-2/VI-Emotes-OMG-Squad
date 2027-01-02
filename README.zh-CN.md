# VI-Emotes：NewJeans 5 人团舞合集 Mod（GTA VI）

<p align="center">
  <a href="README.md">English</a> · <strong>简体中文</strong>
</p>

适用于 **GTA VI（`1.0.2.1` / `VISE 0.9+` / [VI-Emotes v2.0.1](https://github.com/skicarver522/VI-Emotes)）** 的 **NewJeans 5 人完整团舞合集 Mod**。

### 已收录曲目（轮盘第 1 页前 6 格）

| 曲目 | 段落 | 时长 |
| :--- | :--- | :--- |
| **NewJeans - OMG Squad (5P)** | 前奏 + 第一段副歌 | `3.78s` 前奏 + `30.24s` 循环 |
| **NewJeans - Ditto Squad (5P)** | 56 秒摇手「拉塔塔塔」+ 第一段副歌 | `30.45s` 前奏 + `28.66s` 循环 |
| **NewJeans - ETA Squad (5P)** | 第二段副歌高潮 | `3.56s` 前奏 + `28.44s` 循环 |
| **NewJeans - Attention Squad (5P)** | 双副歌高潮 | `36.57s` 无缝循环 |
| **NewJeans - Supernatural Squad (5P)** | 8 拍入场 + 64 拍副歌 | `4.40s` 前奏 + `35.23s` 循环 |
| **NewJeans - Hype Boy Squad (5P)** | 8 拍入场 + 64 拍副歌 | `4.80s` 前奏 + `38.40s` 循环 |

- **5 人完整编舞与真实走位**：主控（Lucia）+ 优先拉 Jason + 自动招募附近 15 米内 3 个路人 NPC，各自独立动作与换位。
- **无损音源 + 卡拍无缝循环**。
- **内置舞台正面机位 & 自由镜头（Freecam）**：跳舞期间随时切视角、自由运镜，不打断动作。

---

## AI Agent 一键安装

直接把下面这句话发给你的 AI Agent（如 Antigravity / Claude Code / Codex / Cursor 等）：

```text
请根据 https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad 安装此mod，并根据 agent_instruction.md 的指示进行安装
```

---

## 一键图形安装（Windows 零依赖，无需 Python！）

1. 下载本仓库（点击右上角 **Code → Download ZIP** 解压，或 `git clone`）。
2. **直接双击 `Install.bat`** 打开图形安装器（内置中英切换）：
   - 自动识别你的 VISE / 启动器目录（如 `VODKA` 根目录或 `CoinTosser\bin`），也可手动浏览选择。
   - **前置环境一键体检**：自动检查游戏进程、**VISE 底座**、**VI-Emotes v2.0.1** 与脚本钩子状态。
   - **缺前置一键补齐**：支持在安装器里直接下载并运行 VISE 安装器、在线下载（带国内加速镜像开关）或导入本地 `VI-Emotes-v2.0.1.zip`。
   - 勾选想要的舞曲后点 **「一键安装 / 更新选中曲目」**，自动备份原脚本为 `.omg_squad.bak`，随时支持 **「卸载并还原备份」**。

### 命令行安装（可选，需 Python 3.8+）

```bash
python install.py "D:\你的VISE根目录"
# 卸载并还原备份：
python install.py "D:\你的VISE根目录" --uninstall
```

---

## 游戏内操作

1. 在较开阔、15 米内有路人（想让 Jason 一起跳可带在附近）的地方打开动作轮盘（键盘 **`B`** / 手柄 **`左方向键 + R3`**）。
2. 在第 1 页选择 **`OMG`**、**`Ditto`**、**`ETA`**、**`Attention`**、**`Supernatural`** 或 **`Hype Boy Squad (5P)`**。
3. **内置舞台正面机位 / 自由镜头（Freecam）**：

| 功能 | 键盘 | 手柄 |
| :--- | :--- | :--- |
| **开启 / 关闭自由镜头** | **`F7`** | **`右方向键 + R3`** |
| **一键回正到正面机位** | **`R`** | **`下方向键 + R3`** |
| **镜头移动** | `W / A / S / D` | `左摇杆` |
| **视角转向** | `方向键 ↑ ↓ ← →` | `右摇杆` |
| **上升 / 下降** | `Space / Ctrl` | `RT / LT` |
| **飞行加速** | `Shift` | `RB` |
| **变焦（FOV）** | `Z / C` | `LB + 上 / 下方向键` |

---

## 致谢

- 基于 **[VI-Emotes](https://github.com/skicarver522/VI-Emotes)** 与 **[VISE](https://github.com/letilav0/VISE)**
- `pipeline/` 目录附带基于 **[FlowHMR](https://github.com/flowhmr/flowhmr)** 与 **SAM 2.1** 的自制转换脚本
