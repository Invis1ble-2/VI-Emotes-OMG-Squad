# VI-Emotes: NewJeans 5P Squad Dance Pack (GTA VI)

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

5-person synchronized **NewJeans** group dance pack for **[VI-Emotes v2.0.1](https://github.com/skicarver522/VI-Emotes)** on **GTA VI (1.0.2.1 / VISE 0.9+)**.

### Included Dances (Page 1, Slots 1–6)

| Emote | Section | Duration |
| :--- | :--- | :--- |
| **NewJeans - OMG Squad (5P)** | Intro + Chorus 1 | `3.78s` intro + `30.24s` loop |
| **NewJeans - Ditto Squad (5P)** | Pre-Chorus ("Ra-ta-ta-ta") + Chorus 1 | `30.45s` intro + `28.66s` loop |
| **NewJeans - ETA Squad (5P)** | Pre-Chorus + Chorus 2 | `3.56s` intro + `28.44s` loop |
| **NewJeans - Attention Squad (5P)** | Double Chorus | `36.57s` seamless loop |
| **NewJeans - Supernatural Squad (5P)** | 8-Beat Intro + 64-Beat Chorus | `4.40s` intro + `35.23s` loop |
| **NewJeans - Hype Boy Squad (5P)** | 8-Beat Intro + 64-Beat Chorus | `4.80s` intro + `38.40s` loop |

- **Full 5-member choreography** with real stage formation swaps (Player + Jason + 3 nearby NPCs within 15 m).
- **Lossless audio** with seamless beat-matched chorus loops.
- **Built-in Stage Fix-Cam & Freecam** so you can watch or film freely without cancelling the dance.

---

## AI Agent 1-Prompt Install

Send this prompt to your AI Agent (Antigravity, Claude Code, Codex, Cursor, etc.):

```text
Please install this mod from https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad by following the instructions in agent_instruction.md.
```

---

## Easiest Install (Windows — No Python Required!)

1. Download this repository (click **Code → Download ZIP** and extract, or `git clone`).
2. **Double-click `Install.bat`** to open the built-in graphical installer (`中文 / EN` toggle included):
   - Auto-detects your VISE / runner folder (e.g. `VODKA` root or `CoinTosser\bin`).
   - Checks **GTA VI process**, **VISE runtime**, and **VI-Emotes v2.0.1** automatically.
   - Missing prerequisites? Click **Download & Run VISE** or **Download VI-Emotes** (or pick a local ZIP) right inside the installer.
   - Check the dances you want and click **Install / Update Selected** — backs up modified scripts as `.omg_squad.bak` and supports **1-click Uninstall & Restore**.

### CLI Install (Optional, Python 3.8+)

```bash
python install.py "D:\path\to\your\VISE_root"
# Uninstall & restore backups:
python install.py "D:\path\to\your\VISE_root" --uninstall
```

---

## In-Game Controls

1. Open the Emote Wheel (**`B`** on keyboard / **`D-Pad Left + R3`** on controller) with NPCs (and Jason) within 15 m.
2. Pick **`OMG`**, **`Ditto`**, **`ETA`**, **`Attention`**, **`Supernatural`**, or **`Hype Boy Squad (5P)`** on Page 1.
3. **Stage Fix-Cam / Freecam** (toggle anytime while dancing):

| Action | Keyboard | Controller |
| :--- | :--- | :--- |
| **Toggle Stage Cam / Freecam** | **`F7`** | **`D-Pad Right + R3`** |
| **Reset to Front View** | **`R`** | **`D-Pad Down + R3`** |
| **Move** | `W / A / S / D` | `Left Stick` |
| **Look** | `Arrow Keys` | `Right Stick` |
| **Up / Down** | `Space / Ctrl` | `RT / LT` |
| **Speed Boost** | `Shift` | `RB` |
| **Zoom (FOV)** | `Z / C` | `LB + D-Pad Up / Down` |

---

## Credits

- Built for **[VI-Emotes](https://github.com/skicarver522/VI-Emotes)** & **[VISE](https://github.com/letilav0/VISE)**
- Motion capture scripts in `pipeline/` use **[FlowHMR](https://github.com/flowhmr/flowhmr)** & **SAM 2.1**
