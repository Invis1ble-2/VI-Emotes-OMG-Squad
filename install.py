"""Non-destructive 1-click installer for VI-Emotes-OMG-Squad (VI-Emotes v2.0.1 / VISE 0.9+).

Usage:
    python install.py "D:\\path\\to\\VISE_root_or_bin"

What it does:
  1. Copies the 5 v4 .vian clips, lossless intro/loop WAV audio, icon, stage trajectory table,
     and `vi_emotes_stage.luau` (5P choreography + Stage Fix-Cam / 6-DoF Freecam) into `scripts/`.
  2. Creates `.bak` backups and applies minimal idempotent hooks to:
       - `scripts/lib/vi_emotes_queue.luau`  (+1 line: `require("vi_emotes_stage")(vx, E)`)
       - `scripts/vi_emotes.luau`            (+85 bytes total; verifies <= 256 KiB VISE limit)
       - `scripts/lib/vi_emotes_rdr.luau`    (registers `NewJeans - OMG Squad (5P)` at Page 1 Slot 1)
"""
import argparse
import os
import shutil
import sys

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_SCRIPTS = os.path.join(REPO_DIR, "mod", "scripts")

RDR_ENTRY = """    -- 5-member NewJeans OMG Chorus 1 full squad choreography (Player=Haerin, Role1/Jason=Hanni, +3 NPCs)
    { id = "omg_c1_m0", label = "NewJeans - OMG Squad (5P)", intro_s = 3.780, loop_s = 30.236, loops = true, move = false, move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,
      group = { stage = "omg_c1_stage", radius = 15.0,
        { clip = "omg_c1_m2", x = 0.857, y = -0.009, yaw = 0.0 },
        { clip = "omg_c1_m1", x = 0.481, y = -0.788, yaw = 0.0 },
        { clip = "omg_c1_m3", x = -0.977, y = 0.377, yaw = 0.0 },
        { clip = "omg_c1_m4", x = -0.571, y = -0.440, yaw = 0.0 },
      } },"""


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
    if 'id = "omg_c1_m0"' in raw:
        print("  [skip] lib/vi_emotes_rdr.luau already contains omg_c1_m0")
        return
    nl = detect_newline(raw)
    needle = f"return {{{nl}"
    assert needle in raw, "Could not find `return {` in vi_emotes_rdr.luau"
    entry_norm = RDR_ENTRY.replace("\n", nl)
    patched = raw.replace(needle, f"{needle}{entry_norm}{nl}", 1)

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
    print("  [patch] lib/vi_emotes_rdr.luau (added omg_c1_m0 at Page 1 Slot 1)")


def main():
    ap = argparse.ArgumentParser(description="Install NewJeans OMG 5P Squad emote into a VI-Emotes v2.0.1 VISE directory.")
    ap.add_argument("vise_root", help="Path to your VISE root directory (the folder containing `scripts/` and `plugins/`)")
    ap.add_argument("--dry-run", action="store_true", help="Verify compatibility without modifying files")
    ap.add_argument("--no-trim-menu", action="store_true", help="Do not comment out trailing legacy emotes for the 157-emote Insert menu cap")
    args = ap.parse_args()

    scripts_dir = os.path.join(args.vise_root, "scripts")
    if not os.path.isdir(scripts_dir):
        if os.path.basename(args.vise_root.rstrip("\\/")).lower() == "scripts":
            scripts_dir = args.vise_root
        else:
            sys.exit(f"Error: could not find `scripts/` inside {args.vise_root}")

    print(f"Installing VI-Emotes-OMG-Squad into: {scripts_dir}" + (" (DRY RUN)" if args.dry_run else ""))
    n = copy_tree(MOD_SCRIPTS, scripts_dir, dry_run=args.dry_run)
    patch_queue(scripts_dir, dry_run=args.dry_run)
    patch_main(scripts_dir, dry_run=args.dry_run)
    patch_rdr(scripts_dir, dry_run=args.dry_run, keep_menu_cap=not args.no_trim_menu)
    print(f"\nDone! Installed {n} asset files and patched VI-Emotes hooks.")
    print("In GTA VI: open the Emote Wheel (B / D-Pad Left + R3) -> Page 1 Slot 1: 'NewJeans - OMG Squad (5P)'.")
    print("Press F7 (or D-Pad Right + R3) during the dance to toggle the Stage Fix-Cam / 6-DoF Freecam!")


if __name__ == "__main__":
    main()
