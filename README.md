# VI-Emotes: NewJeans "OMG" 5P Squad Emote (GTA VI)

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

A 5-person synchronized **NewJeans — "OMG"** group dance mod for **[VI-Emotes v2.0.1](https://github.com/skicarver522/VI-Emotes)** on **GTA VI (1.0.2.1 / VISE 0.9+)**.

- **Full 5-member choreography** with real stage formation swaps (Player + Jason + 3 nearby NPCs).
- **Lossless intro & seamless chorus loop** (`3.78s` intro + `30.24s` chorus).
- **Built-in Stage Fix-Cam & Freecam** so you can watch or film freely without cancelling the dance.

![Stage Choreography Preview](assets/omg_c1_stage_map.jpg)

---

## Requirements

- **GTA VI (`1.0.2.1`)** + **VISE `0.9+`**
- **[VI-Emotes `v2.0.1`](https://github.com/skicarver522/VI-Emotes/releases)** installed
- Python 3.8+ (for the 1-click installer)

---

## Install

```bash
git clone https://github.com/Invis1ble-2/VI-Emotes-OMG-Squad.git
cd VI-Emotes-OMG-Squad
python install.py "D:\path\to\your\VISE_root"
```

*(The installer automatically backs up modified files as `.omg_squad.bak`.)*

---

## In-Game Controls

1. Open the Emote Wheel (**`B`** on keyboard / **`D-Pad Left + R3`** on controller) with NPCs (and Jason) within 15 m.
2. Pick **`NewJeans - OMG Squad (5P)`** (Page 1, Slot 1).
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
