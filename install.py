"""Non-destructive 1-click CLI installer for VI-Emotes-OMG-Squad (NewJeans 5P Squad Pack: 6 Songs).

Note: Windows users can simply double-click `Install.bat` for the zero-dependency GUI installer
(includes automatic prerequisite check, 1-click VISE & VI-Emotes v2.0.1 install, and uninstall/restore).

Usage:
    python install.py "D:\\path\\to\\VISE_root_or_bin"
    python install.py "D:\\path\\to\\VISE_root_or_bin" --uninstall
"""
import argparse
import os
import shutil
import sys

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_SCRIPTS = os.path.join(REPO_DIR, "mod", "scripts")

RDR_ENTRIES = [
    ("omg_c1_m0", """    -- 5-member NewJeans OMG Chorus 1 full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "omg_c1_m0", label = "NewJeans - OMG Squad (5P)", intro_s = 3.780, loop_s = 30.236, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "omg_c1_stage", radius = 15.0,
        { clip = "omg_c1_m2", x = 0.878, y = -0.078, yaw = 0.0 },
        { clip = "omg_c1_m1", x = 0.525, y = -0.864, yaw = 0.0 },
        { clip = "omg_c1_m3", x = -0.975, y = 0.371, yaw = 0.0 },
        { clip = "omg_c1_m4", x = -0.555, y = -0.496, yaw = 0.0 },
      } },"""),
    ("ditto_56s_m0", """    -- 5-member NewJeans Ditto 56s Pre-Chorus + Chorus 1 full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "ditto_56s_m0", label = "NewJeans - Ditto Squad (5P)", intro_s = 30.448, loop_s = 28.657, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "ditto_56s_stage", radius = 15.0,
        { clip = "ditto_56s_m2", x = 0.194, y = -0.926, yaw = 0.0 },
        { clip = "ditto_56s_m1", x = 2.261, y = -2.127, yaw = 0.0 },
        { clip = "ditto_56s_m3", x = 0.874, y = -0.694, yaw = 0.0 },
        { clip = "ditto_56s_m4", x = 1.321, y = -1.144, yaw = 0.0 },
      } },"""),
    ("eta_b_m3", """    -- 5-member NewJeans ETA Chorus 2 full squad choreography (Player=Danielle, Role1/Jason=Hyein, +3 NPCs)
    { id = "eta_b_m3", label = "NewJeans - ETA Squad (5P)", intro_s = 3.556, loop_s = 28.444, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "eta_b_stage", radius = 15.0,
        { clip = "eta_b_m4", x = 0.506, y = 1.064, yaw = 0.0 },
        { clip = "eta_b_m0", x = -1.198, y = 0.520, yaw = 0.0 },
        { clip = "eta_b_m1", x = -1.886, y = 1.365, yaw = 0.0 },
        { clip = "eta_b_m2", x = -0.697, y = 1.721, yaw = 0.0 },
      } },"""),
    ("attn_b_m0", """    -- 5-member NewJeans Attention Double Chorus full squad choreography (Player=Haerin, Role1/Jason=Minji, +3 NPCs)
    { id = "attn_b_m0", label = "NewJeans - Attention Squad (5P)", intro_s = 0.000, loop_s = 36.571, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = false, loop_wav = true, is_new = true,
      group = { stage = "attn_b_stage", radius = 15.0,
        { clip = "attn_b_m1", x = -1.269, y = -1.431, yaw = 0.0 },
        { clip = "attn_b_m2", x = -0.593, y = -0.901, yaw = 0.0 },
        { clip = "attn_b_m3", x = 0.767, y = -1.836, yaw = 0.0 },
        { clip = "attn_b_m4", x = 1.245, y = -1.256, yaw = 0.0 },
      } },"""),
    ("supernatural_c1_m0", """    -- 5-member NewJeans Supernatural full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "supernatural_c1_m0", label = "NewJeans - Supernatural Squad (5P)", intro_s = 4.39950, loop_s = 35.22936, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "supernatural_c1_stage", radius = 15.0,
        { clip = "supernatural_c1_m2", x = 2.884, y = 0.989, yaw = 0.0 },
        { clip = "supernatural_c1_m1", x = 3.842, y = 0.971, yaw = 0.0 },
        { clip = "supernatural_c1_m3", x = 4.754, y = 0.547, yaw = 0.0 },
        { clip = "supernatural_c1_m4", x = 1.865, y = 1.048, yaw = 0.0 },
      } },"""),
    ("hypeboy_c1_m0", """    -- 5-member NewJeans Hype Boy full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "hypeboy_c1_m0", label = "NewJeans - Hype Boy Squad (5P)", intro_s = 4.80000, loop_s = 38.40000, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "hypeboy_c1_stage", radius = 15.0,
        { clip = "hypeboy_c1_m2", x = 0.582, y = -0.082, yaw = 0.0 },
        { clip = "hypeboy_c1_m1", x = 0.372, y = 1.143, yaw = 0.0 },
        { clip = "hypeboy_c1_m3", x = -0.183, y = 0.797, yaw = 0.0 },
        { clip = "hypeboy_c1_m4", x = 0.849, y = 0.796, yaw = 0.0 },
      } },"""),
]


def backup_once(path: str):
    bak = path + ".omg_squad.bak"
    if not os.path.exists(bak):
        shutil.copy2(path, bak)


def detect_newline(text: str) -> str:
    return "\r\n" if "\r\n" in text else "\n"


def copy_tree(src_root: str, dst_root: str, dry_run: bool = False):
    copied = 0
    for cur, _, files in os.walk(src_root):
        rel_dir = os.path.relpath(cur, src_root)
        target_dir = os.path.join(dst_root, rel_dir) if rel_dir != "." else dst_root
        if not dry_run:
            os.makedirs(target_dir, exist_ok=True)
        for fn in files:
            sp = os.path.join(cur, fn)
            dp = os.path.join(target_dir, fn)
            if not dry_run:
                shutil.copy2(sp, dp)
            copied += 1
            print(f"  [copy] {os.path.relpath(dp, dst_root)}")
    return copied


def patch_queue(scripts_dir: str, dry_run: bool):
    p = os.path.join(scripts_dir, "lib", "vi_emotes_queue.luau")
    assert os.path.isfile(p), f"Missing {p} (is VI-Emotes v2.0.1 installed?)"
    raw = open(p, "r", encoding="utf-8").read()
    if 'require("vi_emotes_stage")' in raw:
        print("  [skip] lib/vi_emotes_queue.luau already hooked")
        return
    nl = detect_newline(raw)
    idx = raw.rfind("end")
    assert idx != -1, "Unexpected vi_emotes_queue.luau format"
    patched = raw[:idx] + f'    require("vi_emotes_stage")(vx, E){nl}' + raw[idx:]
    if not dry_run:
        backup_once(p)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(patched)
    print("  [patch] lib/vi_emotes_queue.luau (+1 line)")


def patch_main(scripts_dir: str, dry_run: bool):
    p = os.path.join(scripts_dir, "vi_emotes.luau")
    assert os.path.isfile(p), f"Missing {p} (is VI-Emotes v2.0.1 installed?)"
    raw = open(p, "r", encoding="utf-8").read()
    nl = detect_newline(raw)
    changed = False

    if "current_t = function()" not in raw:
        needle = f"    clock = function(){nl}        return sync_clock{nl}    end,{nl}}})"
        repl = (
            f"    clock = function(){nl}        return sync_clock{nl}    end,{nl}"
            f"    current_t = function(){nl}        return current_t{nl}    end,{nl}}})"
        )
        assert needle in raw, "Could not locate require('vi_emotes_queue') clock hook in vi_emotes.luau"
        raw = raw.replace(needle, repl, 1)
        changed = True

    if "not vx.stage_cam_on" not in raw:
        needle2 = "elseif settings.cancel_on_move and not ui.wheel_open then"
        repl2 = "elseif settings.cancel_on_move and not ui.wheel_open and not vx.stage_cam_on then"
        assert needle2 in raw, "Could not locate cancel_on_move guard in vi_emotes.luau"
        raw = raw.replace(needle2, repl2, 1)
        changed = True

    encoded = raw.encode("utf-8")
    if len(encoded) > 262144 and "\r\n" in raw:
        raw = raw.replace("\r\n", "\n")
        encoded = raw.encode("utf-8")
        changed = True
    if len(encoded) > 262144:
        raise RuntimeError(f"vi_emotes.luau would exceed VISE's 256 KiB limit ({len(encoded)} B > 262144 B)!")

    if changed:
        if not dry_run:
            backup_once(p)
            with open(p, "wb") as f:
                f.write(encoded)
        print(f"  [patch] vi_emotes.luau ({len(encoded)} B / 262144 B, headroom {262144 - len(encoded)} B)")
    else:
        print(f"  [skip] vi_emotes.luau already hooked ({len(encoded)} B)")


def patch_rdr(scripts_dir: str, dry_run: bool, keep_menu_cap: bool):
    p = os.path.join(scripts_dir, "lib", "vi_emotes_rdr.luau")
    assert os.path.isfile(p), f"Missing {p}"
    raw = open(p, "r", encoding="utf-8").read()
    nl = detect_newline(raw)
    needle = f"return {{{nl}"
    assert needle in raw, "Could not find `return {` in vi_emotes_rdr.luau"

    to_add = [(eid, block) for eid, block in RDR_ENTRIES if f'id = "{eid}"' not in raw]
    if not to_add:
        print("  [skip] lib/vi_emotes_rdr.luau already contains all 6 NewJeans 5P emotes")
        return

    joined = nl.join(block.replace("\n", nl) for _, block in to_add)
    patched = raw.replace(needle, f"{needle}{joined}{nl}", 1)

    # Optionally keep active emotes <= 157 so VISE's 1024-value Insert menu shows all pages
    if keep_menu_cap:
        lines = patched.split(nl)
        active_idx = [i for i, l in enumerate(lines) if '{ id = "' in l and not l.lstrip().startswith("--")]
        excess = len(active_idx) - 157
        if excess > 0:
            for idx in reversed(active_idx[-excess:]):
                lines[idx] = "    -- " + lines[idx].lstrip()
            patched = nl.join(lines)
            print(f"  [info] commented out {excess} trailing legacy emote(s) to stay within VISE's 157-emote Insert menu cap")

    if not dry_run:
        backup_once(p)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(patched)
    added_ids = ", ".join(eid for eid, _ in to_add)
    print(f"  [patch] lib/vi_emotes_rdr.luau (added: {added_ids})")


def uninstall(scripts_dir: str, dry_run: bool):
    for rel in ("vi_emotes.luau", os.path.join("lib", "vi_emotes_queue.luau"), os.path.join("lib", "vi_emotes_rdr.luau")):
        dst = os.path.join(scripts_dir, rel)
        bak = dst + ".omg_squad.bak"
        if os.path.isfile(bak):
            if not dry_run:
                shutil.copy2(bak, dst)
                os.remove(bak)
            print(f"  [restore] {rel} from .omg_squad.bak")
    for cur, _, files in os.walk(MOD_SCRIPTS):
        rel_dir = os.path.relpath(cur, MOD_SCRIPTS)
        for fn in files:
            dp = os.path.join(scripts_dir, rel_dir, fn) if rel_dir != "." else os.path.join(scripts_dir, fn)
            if os.path.isfile(dp):
                if not dry_run:
                    os.remove(dp)
                print(f"  [remove] {os.path.relpath(dp, scripts_dir)}")


def main():
    ap = argparse.ArgumentParser(description="Install NewJeans 5P Squad emotes (6 songs: OMG, Ditto, ETA, Attention, Supernatural, Hype Boy) into a VI-Emotes v2.0.1 VISE directory.")
    ap.add_argument("vise_root", help="Path to your VISE root directory (the folder containing `scripts/` and `plugins/`)")
    ap.add_argument("--dry-run", action="store_true", help="Verify compatibility without modifying files")
    ap.add_argument("--no-trim-menu", action="store_true", help="Do not comment out trailing legacy emotes for the 157-emote Insert menu cap")
    ap.add_argument("--uninstall", action="store_true", help="Restore .omg_squad.bak backups and remove installed squad files")
    args = ap.parse_args()

    scripts_dir = os.path.join(args.vise_root, "scripts")
    if not os.path.isdir(scripts_dir):
        if os.path.isdir(os.path.join(args.vise_root, "bin", "scripts")):
            scripts_dir = os.path.join(args.vise_root, "bin", "scripts")
        elif os.path.basename(args.vise_root.rstrip("\\/")).lower() == "scripts":
            scripts_dir = args.vise_root
        else:
            sys.exit(f"Error: could not find `scripts/` inside {args.vise_root}")

    if args.uninstall:
        print(f"Uninstalling VI-Emotes NewJeans 5P Squad Pack from: {scripts_dir}" + (" (DRY RUN)" if args.dry_run else ""))
        uninstall(scripts_dir, dry_run=args.dry_run)
        print("\nDone! Restored original VI-Emotes scripts.")
        return

    print(f"Installing VI-Emotes NewJeans 5P Squad Pack into: {scripts_dir}" + (" (DRY RUN)" if args.dry_run else ""))
    n = copy_tree(MOD_SCRIPTS, scripts_dir, dry_run=args.dry_run)
    patch_queue(scripts_dir, dry_run=args.dry_run)
    patch_main(scripts_dir, dry_run=args.dry_run)
    patch_rdr(scripts_dir, dry_run=args.dry_run, keep_menu_cap=not args.no_trim_menu)
    print(f"\nDone! Installed {n} asset files and patched VI-Emotes hooks.")
    print("In GTA VI: open the Emote Wheel (B / D-Pad Left + R3) -> Page 1: OMG / Ditto / ETA / Attention / Supernatural / Hype Boy Squad (5P).")
    print("Press F7 (or D-Pad Right + R3) during any dance to toggle the Stage Fix-Cam / 6-DoF Freecam!")


if __name__ == "__main__":
    main()
