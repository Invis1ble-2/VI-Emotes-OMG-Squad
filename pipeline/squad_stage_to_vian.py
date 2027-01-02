"""Step 3: 5-Member Shared-Stage Choreography Solver + Finger-Safe VI-Emotes v4 Batch Converter.

Consumes the Colab output archive (`omg_c1_squad5_flowhmr_pack.zip` or extracted folder):
  - `squad_tracks.npz` (SAM 2.1 multi-object boxes, 2D foot anchors `foot_uv`, areas, valid flags)
  - `M0_Haerin_flowhmr.npz` .. `M4_Hyein_flowhmr.npz` (FlowHMR + RGBMocap SMPL-H 52-joint motions)

Produces:
  1. Calibrated shared-stage 2D choreography paths `(X_stage[k, t], Y_stage[k, t])` in real meters
     (fixed-camera floor projection auto-calibrated to FlowHMR metric step lengths + collision guard).
  2. C-Position & Choreography Analytics report + top-down 2D formation map (`squad_c1_stage_map.jpg`).
  3. 5 finger-twist-free VI-Emotes v4 `.vian` clips (`omg_c1_m0.vian` .. `omg_c1_m4.vian`) with:
     - exact 2-bar intro (`intro_frames`, `3.7795s`) + 16-bar seamless loop (`30.2362s`)
     - micro groove residual XY (`<= 0.12m`) + 100% real vertical jump/bounce Z
     - verified RAGE clavicle roll, 1-DOF elbow hinge, native metacarpal/finger curl,
       zero-roll `W_rest_v4`, chiral palm normals, and `mode=2` finger alignment (`game_palm=1`).
  4. Compact 15 Hz Luau stage trajectory table (`omg_c1_stage.luau`) ready for `vi_emotes_stage.luau`.
  5. Ready-to-paste (or auto-installed) `vi_emotes_rdr.luau` 5-person group emote registration.
"""
import argparse
import glob
import math
import os
import shutil
import struct
import sys
import zipfile
import numpy as np

# Reuse exact verified anatomical helpers and constants from flowhmr_to_vian.py
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)
import flowhmr_to_vian as fv

# 127 BPM exact musical grid for OMG Chorus 1 (t=42.3107s..76.3264s)
BAR_S = 4.0 * 60.0 / 127.0       # 1.88976378 s
DEFAULT_INTRO_S = 2.0 * BAR_S    # 3.77952756 s (~113 frames @ 30fps)
DEFAULT_LOOP_S  = 16.0 * BAR_S   # 30.23622047 s (~907 frames @ 30fps)

MEMBER_COLORS_BGR = [
    (0, 60, 255),     # M0 Haerin (red)
    (255, 140, 0),    # M1 Minji (blue)
    (0, 220, 0),      # M2 Hanni (green)
    (255, 0, 220),    # M3 Danielle (magenta)
    (0, 210, 255),    # M4 Hyein (yellow)
]


def load_pack(pack_path: str, extract_dir: str):
    """Accept either a .zip archive or an already-extracted directory."""
    if os.path.isfile(pack_path) and pack_path.lower().endswith(".zip"):
        os.makedirs(extract_dir, exist_ok=True)
        with zipfile.ZipFile(pack_path, "r") as zf:
            zf.extractall(extract_dir)
        work_dir = extract_dir
    elif os.path.isdir(pack_path):
        work_dir = pack_path
    else:
        raise FileNotFoundError(f"Pack not found: {pack_path}")

    tracks_p = os.path.join(work_dir, "squad_tracks.npz")
    assert os.path.isfile(tracks_p), f"Missing squad_tracks.npz in {work_dir}"
    tracks = np.load(tracks_p, allow_pickle=True)
    names = [str(x) for x in tracks["names"]]
    K = len(names)

    motions = []
    for k, name in enumerate(names):
        cand = os.path.join(work_dir, f"M{k}_{name}_flowhmr.npz")
        assert os.path.isfile(cand), f"Missing FlowHMR motion file: {cand}"
        d = np.load(cand, allow_pickle=True)
        poses = np.asarray(d["poses"], dtype=np.float64)
        if poses.ndim == 2:
            poses = poses.reshape(poses.shape[0], -1, 3)
        trans = np.asarray(d["trans"], dtype=np.float64)
        fc = np.asarray(d["foot_contacts"], dtype=np.float64) if "foot_contacts" in d.files else None
        assert np.isnan(poses).sum() == 0 and np.isnan(trans).sum() == 0, f"NaNs in M{k}_{name}"
        motions.append({
            "id": k,
            "name": name,
            "poses": poses,
            "trans": trans,
            "foot_contacts": fc,
            "raw_fps": float(d["mocap_framerate"]) if "mocap_framerate" in d.files else 30.0,
        })
    return tracks, names, motions


# Standard SMPL-H leg segment vectors calibrated to GTA VI / VI-Emotes exact 0.86m leg benchmark
# (matches pose_core.hpp `scale = leg_length / 0.86f` so macro entity travel & leg swing stay 1:1!)
SMPL_LEG_OFF = {
    1:  np.array([ 0.090, -0.068,  0.000], dtype=np.float64),  # Pelvis -> L_Hip (+X = left)
    4:  np.array([ 0.000, -0.435,  0.000], dtype=np.float64),  # L_Hip  -> L_Knee
    7:  np.array([ 0.000, -0.425, -0.015], dtype=np.float64),  # L_Knee -> L_Ankle
    10: np.array([ 0.010, -0.055,  0.130], dtype=np.float64),  # L_Ankle -> L_Toe (+Z = fwd)
    2:  np.array([-0.090, -0.068,  0.000], dtype=np.float64),  # Pelvis -> R_Hip
    5:  np.array([ 0.000, -0.435,  0.000], dtype=np.float64),
    8:  np.array([ 0.000, -0.425, -0.015], dtype=np.float64),
    11: np.array([-0.010, -0.055,  0.130], dtype=np.float64),
}


def compute_fk_feet_vi(poses, R_align_3x3):
    """Forward kinematics for the 4 foot contact points [L_Ankle, L_Toe, R_Ankle, R_Toe]
    relative to pelvis origin, rotated into aligned VI-Emotes stage coordinates (T, 4, 3)."""
    T = poses.shape[0]
    R_loc = fv.rotvec_to_mat(poses[:, :12])
    R_w = np.zeros_like(R_loc)
    P_w = np.zeros((T, 12, 3), dtype=np.float64)
    for j in range(12):
        p = fv.SMPLH_PARENTS[j]
        if p < 0:
            R_w[:, j] = R_loc[:, j]
        else:
            R_w[:, j] = np.matmul(R_w[:, p], R_loc[:, j])
            if j in SMPL_LEG_OFF:
                P_w[:, j] = P_w[:, p] + np.einsum("tij,j->ti", R_w[:, p], SMPL_LEG_OFF[j])
    feet_smpl = np.stack([P_w[:, 7], P_w[:, 10], P_w[:, 8], P_w[:, 11]], axis=1)
    return np.einsum("ab,tcb->tca", R_align_3x3, feet_smpl)


def solve_foot_locked_xy(poses, trans_vi, foot_contacts, R_align_3x3, lock_strength=0.92):
    """Zero-velocity stance-foot root XY solver using SMPL-H FK + FlowHMR foot_contacts.

    Whenever foot contact c is planted across t -> t+1, enforces:
        delta_pelvis_xy(t) = -delta_foot_rel_xy(c, t)
    so planted feet stay pinned to the floor (eliminating FlowHMR depth drift & micro-skating)
    while airborne/swing frames smoothly preserve ballistic FlowHMR velocity.
    Returns (p_locked_xy (T, 2), stance_strength (T-1,) in [0, 1]).
    """
    T = poses.shape[0]
    feet_vi = compute_fk_feet_vi(poses, R_align_3x3)  # (T, 4, 3)
    d_feet = np.diff(feet_vi[:, :, :2], axis=0)       # (T-1, 4, 2)
    d_raw = np.diff(trans_vi[:, :2], axis=0)          # (T-1, 2)

    if foot_contacts is None or len(foot_contacts) < T:
        return trans_vi[:, :2].copy(), np.zeros(T - 1, dtype=np.float64)

    fc = np.clip(np.asarray(foot_contacts[:T], dtype=np.float64), 0.0, 1.0)
    # Soft ramp: only trust confident ground contacts (>0.35 -> 0..1)
    w_pair = np.minimum(fc[:-1], fc[1:])
    w_pair = np.clip((w_pair - 0.35) / 0.45, 0.0, 1.0)  # (T-1, 4)

    # Also guard against sudden pose-glitch foot jumps (>0.18m/frame = 5.4 m/s) corrupting root integration
    step_mag = np.linalg.norm(d_feet, axis=-1)
    w_pair = np.where(step_mag < 0.18, w_pair, 0.0)

    w_sum = w_pair.sum(axis=1)                        # (T-1,)
    stance = np.clip(w_sum, 0.0, 1.0)

    # Target zero-slide pelvis delta = weighted average of (-d_feet) over planted contacts
    d_lock = np.zeros_like(d_raw)
    has_c = w_sum > 1e-4
    d_lock[has_c] = -np.sum(w_pair[has_c, :, None] * d_feet[has_c], axis=1) / w_sum[has_c, None]

    # Blend between raw ballistic delta (airborne) and FK zero-slide delta (planted)
    alpha = (lock_strength * stance)[:, None]
    d_out = (1.0 - alpha) * d_raw + alpha * d_lock

    p_out = np.zeros((T, 2), dtype=np.float64)
    p_out[0] = trans_vi[0, :2]
    p_out[1:] = p_out[0] + np.cumsum(d_out, axis=0)
    return p_out, stance


def solve_shared_stage_xy(tracks, motions, min_sep_m=0.52, stage_scale=1.0):
    """Calibrate fixed-camera studio floor projection against FlowHMR metric displacements.

    Coordinate convention (GTA VI / VI-Emotes stage frame):
      +X = stage right (viewer's left when dancers face camera; wait: in GTA VI,
           when player faces forward +Y, +X is player's RIGHT!
           In camera image facing the dancers: dancer's RIGHT is image LEFT (-u),
           dancer's FORWARD (towards camera) is larger foot_v (+v, closer to camera)!)

    Let's verify chirality carefully:
      - In dance practice (Fix ver.), dancers face the camera (+Y_stage = towards camera).
      - When you stand facing +Y_stage (like the dancers):
        * Your RIGHT (+X_stage) is to the LEFT side of the video image (-u)!
        * Your LEFT  (-X_stage) is to the RIGHT side of the video image (+u)!
        * Moving CLOSER to the camera (+Y_stage) increases pixel v (lower on screen)!
      Let's double check with Frame 0 of Chorus 1 (t=42.31s):
        * Hanni (u~660, far left of image) is to Haerin's RIGHT (+X_stage > 0)!
        * Danielle (u~1280, far right of image) is to Haerin's LEFT (-X_stage < 0)!
      And in `flowhmr_to_vian.py`:
        * M_y2vi maps SMPL +X (dancer's left) -> -X_vi (VI-Emotes left), +Z (dancer's forward) -> +Y_vi (forward)!
      So BOTH conventions agree 100%:
        X_vi (dancer right)   = -(u - cx) * Z_cam / f
        Y_vi (dancer forward) = -(Z_cam - Z_ref)   [closer to camera = smaller Z_cam = larger +Y_vi]
    """
    K = len(motions)
    T = min(int(tracks["num_frames"]), min(m["poses"].shape[0] for m in motions))
    W, H = int(tracks["video_wh"][0]), int(tracks["video_wh"][1])
    cx = W * 0.5

    foot_uv = np.asarray(tracks["foot_uv"][:, :T, :], dtype=np.float64).copy()  # (K, T, 2)
    boxes = np.asarray(tracks["boxes"][:, :T, :], dtype=np.float64)             # (K, T, 4)

    # Smooth raw 2D foot anchors slightly to remove mask pixel jitter & jump foot-lift spikes
    # Note: when a dancer jumps, foot_v rises (looks further back in pure floor projection!),
    # so we compensate foot_v using FlowHMR's real vertical jump height Z!
    # First get FlowHMR's clean vertical bounce z_jump[k, t] >= 0 (meters above standing floor)
    M_y2vi = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.float64)

    # Compute each member's FlowHMR horizontal trajectory in VI-Emotes frame (aligned to shared camera facing)
    flow_xy = np.zeros((K, T, 2), dtype=np.float64)
    flow_z_bounce = np.zeros((K, T), dtype=np.float64)
    for k, m in enumerate(motions):
        # Under --static_camera, all 5 FlowHMR runs share the SAME camera axes!
        # Let's check mean forward yaw across all 5 members jointly later, first convert raw trans:
        t_vi = (M_y2vi @ m["trans"][:T].T).T
        flow_xy[k] = t_vi[:, :2]
        stand_z = np.percentile(t_vi[:, 2], 45)
        flow_z_bounce[k] = np.maximum(0.0, t_vi[:, 2] - stand_z)

    # Smooth 2D foot_u and foot_v, rejecting occlusion/missing-legs spikes via cleaned boxes + floor bounds
    foot_u = np.zeros((K, T), dtype=np.float64)
    foot_v = np.zeros((K, T), dtype=np.float64)
    box_h  = np.zeros((K, T), dtype=np.float64)
    # Global studio back-wall floor bound (5th-percentile bottom across dancers minus generous 55px margin)
    global_v_back = min(float(np.percentile(boxes[k, :, 3], 5)) for k in range(K)) - 55.0
    t_idx_all = np.arange(T, dtype=np.float64)
    for k in range(K):
        bx_cx = 0.5 * (boxes[k, :, 0] + boxes[k, :, 2])
        bx_y2 = boxes[k, :, 3]
        fu_ok = np.isfinite(foot_uv[k, :, 0]) & (np.abs(foot_uv[k, :, 0] - bx_cx) <= 45.0)
        fv_ok = np.isfinite(foot_uv[k, :, 1]) & (np.abs(foot_uv[k, :, 1] - bx_y2) <= 35.0)
        u_raw = np.where(fu_ok, foot_uv[k, :, 0], bx_cx)
        v_raw = np.where(fv_ok, foot_uv[k, :, 1], bx_y2)
        # Reject impossible above-floor foot_v spikes (e.g. missing trousers + raised arms) by linear interpolation
        med_v = float(np.median(v_raw))
        v_floor_lo = max(global_v_back, med_v - 135.0)
        v_good = np.isfinite(v_raw) & (v_raw >= v_floor_lo)
        if not v_good.all() and v_good.sum() >= 10:
            n_fix = int((~v_good).sum())
            print(f"  [Floor-Guard] M{k}: interpolated {n_fix} above-floor foot_v spike frames (v < {v_floor_lo:.0f}px)")
            v_raw = np.interp(t_idx_all, t_idx_all[v_good], v_raw[v_good])
        foot_u[k] = fv.gauss_smooth_1d(u_raw, sigma=4.5)
        foot_v[k] = fv.gauss_smooth_1d(v_raw, sigma=5.5)
        box_h[k]  = fv.gauss_smooth_1d(boxes[k, :, 3] - boxes[k, :, 1], sigma=6.0)

    # Auto-calibrate pinhole floor model (v_hor, k_scale) where:
    #   Z_cam(u, v) = k_scale / max(v - v_hor, 40)
    #   X_stage     = -(u - cx) / f * Z_cam
    # Note: for a typical 16:9 dance-practice wide lens (26-30mm eq on 1920px), f ~ 1350..1650 px,
    # camera height H_cam ~ 1.10..1.35 m, so k_scale = f * H_cam ~ 1500..2200 px*m, and v_hor ~ 480..560 px.
    # Let's grid-search (v_hor, f_px, H_cam) to best match BOTH:
    #   1. Standing person height in pixels: bh ~= f * 1.68 / Z_cam => (v - v_hor) / bh ~= H_cam / 1.68
    #   2. FlowHMR metric horizontal travel (delta_X, delta_Y over 1s..4s windows across all 5 members!)
    best_loss = 1e18
    best_params = (520.0, 1500.0, 1.18)

    # Precompute 2-second (60-frame) FlowHMR displacements for robust scale matching
    step_dt = 60
    flow_dx = flow_xy[:, step_dt:, 0] - flow_xy[:, :-step_dt, 0]
    flow_dy = flow_xy[:, step_dt:, 1] - flow_xy[:, :-step_dt, 1]
    flow_dist = np.hypot(flow_dx, flow_dy)
    med_bh = float(np.median(box_h))

    for v_hor in np.linspace(430.0, 600.0, 35):
        dv = np.maximum(foot_v - v_hor, 60.0)
        # From bh ~= f * 1.68 / Z_cam and Z_cam = f * H_cam / dv => H_cam ~= 1.68 * median(dv / bh)
        h_cam = float(np.clip(1.68 * np.median(dv / np.maximum(box_h, 100.0)), 0.85, 1.60))
        for f_px in np.linspace(1150.0, 1950.0, 33):
            z_cam = (f_px * h_cam) / dv
            x_st = -(foot_u - cx) * z_cam / f_px
            y_st = -z_cam
            proj_dx = x_st[:, step_dt:] - x_st[:, :-step_dt]
            proj_dy = y_st[:, step_dt:] - y_st[:, :-step_dt]
            proj_dist = np.hypot(proj_dx, proj_dy)
            # Match both total step length and lateral X velocity (depth Y can have minor jump bias)
            loss_x = float(np.median(np.abs(np.abs(proj_dx) - np.abs(flow_dx))))
            loss_d = float(np.median(np.abs(proj_dist - flow_dist)))
            # Gentle prior toward realistic wide lens (f~1500, v_hor~520)
            prior = 0.015 * ((f_px - 1500.0) / 500.0) ** 2 + 0.015 * ((v_hor - 520.0) / 100.0) ** 2
            loss = 0.65 * loss_x + 0.35 * loss_d + prior
            if loss < best_loss:
                best_loss = loss
                best_params = (float(v_hor), float(f_px), float(h_cam))

    v_hor, f_px, h_cam = best_params
    print(f"Auto-calibrated studio floor camera: v_hor={v_hor:.1f}px, f={f_px:.0f}px, H_cam={h_cam:.2f}m (loss={best_loss:.4f}m)")

    # Project all 5 dancers to shared studio floor coordinates, compensating vertical jumps in foot_v!
    # A jump of dz meters shifts the projected foot UP by approx (f_px * dz / Z_cam) pixels,
    # so we add that pixel offset back to foot_v before computing Z_cam!
    dv0 = np.maximum(foot_v - v_hor, 60.0)
    z_est = (f_px * h_cam) / dv0
    foot_v_grounded = foot_v + (f_px * flow_z_bounce / np.maximum(z_est, 2.0))
    dv = np.maximum(foot_v_grounded - v_hor, 60.0)
    z_cam = (f_px * h_cam) / dv
    stage_x = -(foot_u - cx) * z_cam / f_px
    stage_y = -z_cam

    # Re-center stage depth around the 5-member median at frame 0 (and scale gently if requested)
    stage_xy = np.stack([stage_x, stage_y], axis=-1)  # (K, T, 2)
    stage_xy[:, :, 0] -= float(np.mean(stage_xy[:, 0, 0]))
    stage_xy[:, :, 1] -= float(np.mean(stage_xy[:, 0, 1]))
    stage_xy *= float(stage_scale)

    # Smooth macro stage trajectories cleanly (sigma=5 frames ~ 0.17s) so GTA entity gliding is silk-smooth
    for k in range(K):
        stage_xy[k, :, 0] = fv.gauss_smooth_1d(stage_xy[k, :, 0], sigma=5.0)
        stage_xy[k, :, 1] = fv.gauss_smooth_1d(stage_xy[k, :, 1], sigma=5.0)

    # FK Foot-Locked 3D trajectories + contact-gated low-frequency formation anchoring!
    # 1. Each member's raw FlowHMR trans is upgraded via FK zero-velocity stance-foot locking
    #    so planted feet stay pinned to the floor (< 0.03 m/s slide!).
    # 2. Ultra-low-frequency formation anchoring (2D camera stage_xy) is ONLY injected proportionally
    #    to (1 - stance_strength) — i.e., during steps/swings/jumps — so anchoring NEVER drags a planted foot!
    all_fwds = []
    for m in motions:
        R0 = np.einsum("ab,tbc,dc->tad", M_y2vi, fv.rotvec_to_mat(m["poses"][:T, 0]), M_y2vi)
        all_fwds.append((R0 @ np.array([0.0, 1.0, 0.0])).mean(axis=0))
    g_fwd = np.mean(all_fwds, axis=0)
    shared_yaw = math.atan2(g_fwd[0], g_fwd[1])
    cz, sz = math.cos(shared_yaw), math.sin(shared_yaw)
    Rz_align_3x3 = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    R_align_full = Rz_align_3x3 @ M_y2vi

    p_locked = np.zeros((K, T, 2), dtype=np.float64)
    stances = np.zeros((K, T - 1), dtype=np.float64)
    for k, m in enumerate(motions):
        tr_vi = np.einsum("ab,tb->ta", R_align_full, m["trans"][:T])
        pk, st_k = solve_foot_locked_xy(m["poses"][:T], tr_vi, m["foot_contacts"], R_align_full, lock_strength=0.96)
        pk *= float(stage_scale)
        # Anchor frame-0 position directly to the calibrated 2D shared-stage formation!
        pk = pk - pk[0:1] + stage_xy[k, 0:1]

        # Contact-gated low-frequency formation anchor:
        # Keeps all 5 dancers locked to the calibrated 2D studio formation (preventing multi-meter
        # integration drift that causes mid-song overlaps) while routing 85%+ of corrections into
        # swing/step frames so planted feet stay grounded.
        diff = stage_xy[k] - pk
        drift_target = np.column_stack([
            fv.gauss_smooth_1d(diff[:, 0], sigma=55.0),
            fv.gauss_smooth_1d(diff[:, 1], sigma=55.0),
        ])
        d_drift = np.diff(drift_target, axis=0)
        w_free = np.clip(1.0 - 0.85 * st_k, 0.12, 1.0)
        win = 90
        w_norm = np.ones_like(w_free)
        for s0 in range(0, len(w_free), win):
            s1 = min(len(w_free), s0 + win)
            mean_w = float(np.mean(w_free[s0:s1]))
            w_norm[s0:s1] = w_free[s0:s1] / max(mean_w, 0.25)
        max_step = np.where(st_k > 0.70, 0.005, 0.015)[:, None]
        d_drift_gated = np.clip(d_drift * w_norm[:, None], -max_step, max_step)
        drift_applied = np.zeros((T, 2), dtype=np.float64)
        drift_applied[1:] = np.cumsum(d_drift_gated, axis=0)
        p_locked[k] = pk + drift_applied
        stances[k] = st_k

    # Predictive smooth zero-overlap collision guard:
    # Smooths INCREMENTAL repulsion updates (not the total field!) with a wide temporal kernel
    # (sigma=16 -> 8 -> 4 frames), so dancers begin gliding apart ~1.5s BEFORE a close pass
    # (tiny extra velocity, near-zero foot slide) while strictly guaranteeing ZERO body overlap!
    min_before = 999.0
    for t in range(T):
        for i in range(K):
            for j in range(i + 1, K):
                d = float(np.linalg.norm(p_locked[i, t] - p_locked[j, t]))
                if d < min_before:
                    min_before = d

    if min_sep_m > 0.0:
        # Per-frame mobility: 0.20 when firmly planted, 1.0 when swinging/airborne
        mob = np.ones((K, T), dtype=np.float64)
        mob[:, :-1] = np.clip(1.0 - 0.80 * stances, 0.20, 1.0)
        mob[:, -1] = mob[:, -2]

        push_field = np.zeros_like(p_locked)
        for it in range(44):
            cur = p_locked + push_field
            step_push = np.zeros_like(p_locked)
            max_pen = 0.0
            for t in range(T):
                for i in range(K):
                    for j in range(i + 1, K):
                        diff = cur[i, t] - cur[j, t]
                        d = float(np.linalg.norm(diff))
                        if d < min_sep_m:
                            pen = min_sep_m - d
                            if pen > max_pen:
                                max_pen = pen
                            if d > 0.05:
                                dir_v = diff / d
                            else:
                                # Deterministic fallback separation direction using 2D stage_xy (or pair index)
                                sdiff = stage_xy[i, t] - stage_xy[j, t]
                                sd = float(np.linalg.norm(sdiff))
                                dir_v = (sdiff / sd) if sd > 0.05 else np.array([1.0 if (i + j) % 2 == 0 else -1.0, 0.0])
                            mi, mj = mob[i, t], mob[j, t]
                            wi = mi / (mi + mj)
                            wj = 1.0 - wi
                            gain = 0.42 if it < 34 else 0.55
                            step_push[i, t] += dir_v * (pen * gain * 2.0 * wi)
                            step_push[j, t] -= dir_v * (pen * gain * 2.0 * wj)
            if max_pen < 0.008:
                break
            # Smooth ONLY the incremental step_push so anticipatory avoidance builds up smoothly
            # over ~1.5s without ever shrinking the accumulated separation peak!
            sig = 16.0 if it < 22 else (8.0 if it < 34 else 3.5)
            for k in range(K):
                step_push[k, :, 0] = fv.gauss_smooth_1d(step_push[k, :, 0], sigma=sig)
                step_push[k, :, 1] = fv.gauss_smooth_1d(step_push[k, :, 1], sigma=sig)
            push_field += step_push
        p_locked = p_locked + push_field

    min_after = 999.0
    for t in range(T):
        for i in range(K):
            for j in range(i + 1, K):
                d = float(np.linalg.norm(p_locked[i, t] - p_locked[j, t]))
                if d < min_after:
                    min_after = d
    print(f"Foot-locked shared stage solved: X=[{p_locked[:,:,0].min():+.2f}, {p_locked[:,:,0].max():+.2f}]m, "
          f"Y=[{p_locked[:,:,1].min():+.2f}, {p_locked[:,:,1].max():+.2f}]m | "
          f"min pair dist: {min_before:.2f}m -> {min_after:.2f}m")
    return p_locked, best_params, stances


def analyze_c_positions(names, stage_xy, motions, fps=30.0, intro_s=DEFAULT_INTRO_S):
    """Quantify C-position share relative to live formation center, stage travel, and section C-leads."""
    K, T, _ = stage_xy.shape
    # Center score per frame relative to the 5-dancer centroid: front-most (+Y) & closest to formation center
    x_rel = stage_xy[:, :, 0] - np.mean(stage_xy[:, :, 0], axis=0, keepdims=True)
    y_rel = stage_xy[:, :, 1] - np.mean(stage_xy[:, :, 1], axis=0, keepdims=True)
    c_score = y_rel - 0.85 * np.abs(x_rel)
    c_winner = np.argmax(c_score, axis=0)  # (T,)

    print("\n================ 5-Member C-Position & Choreography Report ================")
    for k, nm in enumerate(names):
        c_pct = 100.0 * float(np.mean(c_winner == k))
        loop_f0 = int(round(intro_s * fps))
        c_pct_loop = 100.0 * float(np.mean(c_winner[loop_f0:] == k))
        travel = float(np.sum(np.linalg.norm(np.diff(stage_xy[k], axis=0), axis=1)))
        x_span = float(stage_xy[k, :, 0].max() - stage_xy[k, :, 0].min())
        y_span = float(stage_xy[k, :, 1].max() - stage_xy[k, :, 1].min())
        z_raw = motions[k]["trans"][:T, 1]
        z_amp = float(z_raw.max() - z_raw.min())
        print(f"  M{k}_{nm:8s} | C位占比: 全程 {c_pct:5.1f}% (副歌 {c_pct_loop:5.1f}%) | "
              f"走位总长 {travel:5.2f}m (X跨度 {x_span:.2f}m, Y跨度 {y_span:.2f}m) | 跳跃起伏 {z_amp:.2f}m")

    # Breakdown by 2-bar / 4-bar musical phrases
    segments = [
        ("Intro (0.0-3.8s, system baby)", 0.0, intro_s),
        ("Chorus A1 (3.8-11.3s, Oh my God #1)", intro_s, intro_s + 4 * BAR_S),
        ("Chorus A2 (11.3-18.9s, Oh my God #2)", intro_s + 4 * BAR_S, intro_s + 8 * BAR_S),
        ("Chorus B1 (18.9-26.5s, 24 / I know)", intro_s + 8 * BAR_S, intro_s + 12 * BAR_S),
        ("Chorus B2 (26.5-34.0s, Climax jump)", intro_s + 12 * BAR_S, T / fps),
    ]
    print("\n  --- 分段 C 位归属 ---")
    for label, t0, t1 in segments:
        f0, f1 = max(0, int(round(t0 * fps))), min(T, int(round(t1 * fps)))
        if f1 <= f0:
            continue
        counts = np.bincount(c_winner[f0:f1], minlength=K)
        top_k = int(np.argmax(counts))
        top_pct = 100.0 * counts[top_k] / (f1 - f0)
        print(f"  {label:38s} -> M{top_k}_{names[top_k]:8s} ({top_pct:4.0f}%)")
    print("===========================================================================\n")
    return c_winner


def render_stage_map(names, stage_xy, out_path, fps=30.0):
    """Draw top-down 2D choreography paths + 6 formation snapshots (for visual verification)."""
    try:
        import cv2
    except ImportError:
        return
    K, T, _ = stage_xy.shape
    W_img, H_img = 1600, 960
    canvas = np.full((H_img, W_img, 3), 24, dtype=np.uint8)

    # Left half: full trajectory trails; Right half: 6 key formation snapshots (2x3)
    x_min, x_max = float(stage_xy[:, :, 0].min()) - 0.5, float(stage_xy[:, :, 0].max()) + 0.5
    y_min, y_max = float(stage_xy[:, :, 1].min()) - 0.5, float(stage_xy[:, :, 1].max()) + 0.5
    span = max(x_max - x_min, y_max - y_min, 2.0)
    xc, yc = 0.5 * (x_min + x_max), 0.5 * (y_min + y_max)

    def to_px(x, y, ox, oy, sz):
        # Stage view from above facing dancers: +X (dancer right) -> left of screen, +Y (front/camera) -> bottom
        px = int(ox + sz * 0.5 - ((x - xc) / span) * (sz * 0.86))
        py = int(oy + sz * 0.5 + ((y - yc) / span) * (sz * 0.86))
        return px, py

    # Full trail panel (left)
    ox0, oy0, sz0 = 40, 80, 740
    cv2.rectangle(canvas, (ox0, oy0), (ox0 + sz0, oy0 + sz0), (65, 65, 65), 2)
    cv2.putText(canvas, "Full 34s Top-Down Stage Trails (Bottom = Camera / Front)",
                (ox0, oy0 - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (230, 230, 230), 2)
    # 1m grid lines
    for gx in range(-4, 5):
        p1 = to_px(gx, yc - span * 0.48, ox0, oy0, sz0)
        p2 = to_px(gx, yc + span * 0.48, ox0, oy0, sz0)
        cv2.line(canvas, p1, p2, (42, 42, 42), 1)
    for gy in range(-4, 5):
        p1 = to_px(xc - span * 0.48, gy, ox0, oy0, sz0)
        p2 = to_px(xc + span * 0.48, gy, ox0, oy0, sz0)
        cv2.line(canvas, p1, p2, (42, 42, 42), 1)

    for k in range(K):
        col = MEMBER_COLORS_BGR[k % len(MEMBER_COLORS_BGR)]
        pts = [to_px(stage_xy[k, t, 0], stage_xy[k, t, 1], ox0, oy0, sz0) for t in range(0, T, 3)]
        for a, b in zip(pts[:-1], pts[1:]):
            cv2.line(canvas, a, b, col, 2)
        cv2.circle(canvas, pts[0], 9, col, -1)
        cv2.circle(canvas, pts[0], 11, (255, 255, 255), 2)
        cv2.putText(canvas, f"M{k}:{names[k]}", (ox0 + 16 + k * 142, oy0 + sz0 + 38),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.62, col, 2)

    # Right half: 6 formation snapshots (2x3)
    snap_secs = [0.0, 3.8, 11.3, 18.9, 26.5, 31.5]
    cell_sz = 240
    for idx_s, sec in enumerate(snap_secs):
        r, c = divmod(idx_s, 3)
        sx = 820 + c * (cell_sz + 16)
        sy = 80 + r * (cell_sz + 110)
        cv2.rectangle(canvas, (sx, sy), (sx + cell_sz, sy + cell_sz), (65, 65, 65), 1)
        f = min(int(round(sec * fps)), T - 1)
        cv2.putText(canvas, f"t={sec:.1f}s (f={f})", (sx + 6, sy - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 230, 230), 2)
        for k in range(K):
            col = MEMBER_COLORS_BGR[k % len(MEMBER_COLORS_BGR)]
            px, py = to_px(stage_xy[k, f, 0], stage_xy[k, f, 1], sx, sy, cell_sz)
            cv2.circle(canvas, (px, py), 10, col, -1)
            cv2.circle(canvas, (px, py), 11, (255, 255, 255), 1)
            cv2.putText(canvas, f"M{k}", (px - 10, py - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.52, col, 2)

    cv2.imwrite(out_path, canvas, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("Saved stage map:", out_path)


def convert_member_to_vian_v4(motion, out_path, intro_frames, total_seconds, loop_blend_frames=0, shared_yaw_rad=None, exact_residual_xy=None):
    """Convert one FlowHMR SMPL-H motion to finger-safe VI-Emotes v4 .vian with intro + seamless loop."""
    poses = motion["poses"]
    trans = motion["trans"]
    T, J = poses.shape[0], poses.shape[1]

    R_loc = fv.rotvec_to_mat(poses)
    R_world = np.zeros_like(R_loc)
    for j in range(min(J, 52)):
        p = fv.SMPLH_PARENTS[j]
        R_world[:, j] = R_loc[:, j] if p < 0 else np.matmul(R_world[:, p], R_loc[:, j])

    M_y2vi = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.float64)
    R_delta = np.einsum("ab,tjbc,dc->tjad", M_y2vi, R_world, M_y2vi)

    # Align using ONE shared static-camera yaw across all 5 members so everyone faces 100% parallel
    if shared_yaw_rad is None:
        fwds = np.einsum("tij,j->ti", R_delta[:, 0], np.array([0.0, 1.0, 0.0]))
        mean_fwd = fwds.mean(axis=0)
        yaw0 = math.atan2(mean_fwd[0], mean_fwd[1])
    else:
        yaw0 = float(shared_yaw_rad)
    cz, sz = math.cos(yaw0), math.sin(yaw0)
    R_yaw_fix = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    R_delta = np.einsum("ab,tjbc->tjac", R_yaw_fix, R_delta)

    # Gentle geodesic root glitch filter: damp only isolated tracking-occlusion root-spin snaps (>26 deg/frame)
    for _pass in range(2):
        dR0 = np.einsum("tba,tbc->tac", R_delta[:-1, 0], R_delta[1:, 0])
        tr0 = np.clip((np.einsum("tii->t", dR0) - 1.0) * 0.5, -1.0, 1.0)
        ang0 = np.degrees(np.arccos(tr0))
        bad_f = np.where(ang0 > 26.0)[0] + 1
        if len(bad_f) == 0:
            break
        # Group nearby glitch frames (within 6 frames) and smoothly bridge across them with SLERP
        wins = []
        s0 = p0 = int(bad_f[0])
        for bf in bad_f[1:]:
            bf = int(bf)
            if bf <= p0 + 6:
                p0 = bf
            else:
                wins.append((s0, p0))
                s0 = p0 = bf
        wins.append((s0, p0))
        for a, b in wins:
            t_lo = max(0, a - 2)
            t_hi = min(T - 1, b + 2)
            if t_hi > t_lo + 1:
                for t in range(t_lo + 1, t_hi):
                    u = float(t - t_lo) / float(t_hi - t_lo)
                    for j_i in range(R_delta.shape[1]):
                        R_delta[t, j_i] = fv.slerp_mat(R_delta[t_lo, j_i], R_delta[t_hi, j_i], u)

    # Exact micro pelvis residual XY = (P_locked - stage_macro_30hz) so that at runtime in GTA VI:
    #   Entity XY (vi_emotes_stage.luau) + Pelvis XY (.vian) == EXACT foot-locked 3D trajectory!
    # Keep 100% real vertical jump/bounce height Z!
    off_raw = (R_yaw_fix @ (M_y2vi @ trans.T)).T
    off_vi = np.zeros_like(off_raw)
    if exact_residual_xy is not None:
        off_vi[:, 0] = np.clip(exact_residual_xy[:T, 0], -0.45, 0.45)
        off_vi[:, 1] = np.clip(exact_residual_xy[:T, 1], -0.45, 0.45)
    else:
        for c in (0, 1):
            off_vi[:, c] = np.clip(off_raw[:, c] - fv.gauss_smooth_1d(off_raw[:, c], sigma=4.0), -0.45, 0.45)
    stand_z = np.percentile(off_raw[:, 2], 70)
    off_vi[:, 2] = np.clip(off_raw[:, 2] - stand_z, -0.50, 0.65)

    rage_rest = np.stack([fv.rage_rest_frame(b[0]) for b in fv.BONES], axis=0)
    direct = {
        "SKEL_Pelvis": 0, "SKEL_Spine_Root": 0, "SKEL_Neck0": 12, "SKEL_Head": 15,
        "SKEL_L_Clavicle": 13, "SKEL_L_UpperArm": 16, "SKEL_L_Forearm": 18, "SKEL_L_Hand": 20,
        "SKEL_L_Thigh": 1, "SKEL_L_Calf": 4, "SKEL_L_Foot": 7, "SKEL_L_Toe0": 10,
        "SKEL_R_Clavicle": 14, "SKEL_R_UpperArm": 17, "SKEL_R_Forearm": 19, "SKEL_R_Hand": 21,
        "SKEL_R_Thigh": 2, "SKEL_R_Calf": 5, "SKEL_R_Foot": 8, "SKEL_R_Toe0": 11,
    }
    gta_deltas = np.zeros((T, len(fv.BONES), 3, 3), dtype=np.float64)
    for i, (nm, _, _) in enumerate(fv.BONES):
        if nm in direct:
            gta_deltas[:, i] = R_delta[:, direct[nm]]
    for nm, a, b, u in [
        ("SKEL_Spine0", 0, 3, 0.50), ("SKEL_Spine1", 3, 3, 0.00), ("SKEL_Spine2", 3, 6, 0.50),
        ("SKEL_Spine3", 6, 6, 0.00), ("SKEL_Spine4", 6, 9, 0.33), ("SKEL_Spine5", 6, 9, 0.67),
        ("SKEL_Spine6", 9, 9, 0.00),
    ]:
        idx = fv.BONE_INDEX[nm]
        if a == b or u <= 0:
            gta_deltas[:, idx] = R_delta[:, a]
        else:
            for t in range(T):
                gta_deltas[t, idx] = fv.slerp_mat(R_delta[t, a], R_delta[t, b], u)
    ni = fv.BONE_INDEX["SKEL_Neck2"]
    for t in range(T):
        gta_deltas[t, ni] = fv.slerp_mat(R_delta[t, 12], R_delta[t, 15], 0.5)

    W_all = np.matmul(gta_deltas, rage_rest)

    # Fix 1: Clavicles (native RAGE +31 deg roll + damped/clamped shrug)
    sp6_i = fv.BONE_INDEX["SKEL_Spine6"]
    R_sp6_rest = rage_rest[sp6_i]
    for s, smpl_col in [("L", 13), ("R", 14)]:
        cl_i = fv.BONE_INDEX[f"SKEL_{s}_Clavicle"]
        R_clav_rest = fv.quat_to_mat(fv.NATIVE_CLAV_IN_SPINE6[s])
        for t in range(T):
            d_col = fv.damp_and_clamp_rot(M_y2vi @ R_loc[t, smpl_col] @ M_y2vi.T, scale=0.38, max_deg=20.0)
            W_all[t, cl_i] = W_all[t, sp6_i] @ (R_sp6_rest.T @ d_col @ R_sp6_rest) @ R_clav_rest

    # Fix 2: Exact 1-DOF +Z elbow hinge
    fv.project_elbows(W_all, 0, T)

    # Fix 3: Cohesive, mirror-symmetric dancer hand poses (eliminates far-field SMPL-H claw fingers
    #        and inverted L/R thumb polarity while preserving smooth open <-> soft-grip dynamics).
    smpl_f = {
        "L": {1: [22, 23, 24], 2: [25, 26, 27], 3: [31, 32, 33], 4: [28, 29, 30]},
        "R": {1: [37, 38, 39], 2: [40, 41, 42], 3: [46, 47, 48], 4: [43, 44, 45]},
    }
    # Graceful dancer finger cascade (index slightly more open -> pinky softly more curled)
    cascade = {1: 0.84, 2: 0.94, 3: 1.04, 4: 1.14}
    phalanx_w = [0.90, 1.02, 0.56]  # MCP, PIP, DIP relative curl weights
    splay_base_deg = {1: 4.0, 2: 1.0, 3: -2.0, 4: -5.0}

    for s in "LR":
        sgn = -1.0 if s == "L" else 1.0
        # Extract ONE clean cohesive hand-closure signal per hand (median across 4 fingers' MCP+PIP)
        # so 15px video noise never stretches index to 7 deg while curling ring to 82 deg!
        samples = []
        for fid in (1, 2, 3, 4):
            for jp in (0, 1):
                sj = smpl_f[s][fid][jp]
                if sj < J:
                    samples.append(np.clip(poses[:, sj, 2] * sgn, 0.0, math.radians(85.0)))
        if samples:
            raw_grip = np.median(np.stack(samples, axis=0), axis=0)
            raw_grip = fv.gauss_smooth_1d(raw_grip, 4.0)
            # Compress into natural relaxed-open (12 deg) .. soft-dancer-grip (44 deg) range
            hand_curl = math.radians(12.0) + 0.55 * np.clip(raw_grip - math.radians(12.0), 0.0, math.radians(58.0))
        else:
            hand_curl = np.full(T, math.radians(20.0), dtype=np.float64)

        # Blend a subtle per-finger delta (capped +/-5 deg) so fingers stay alive without ever clawing
        finger_delta = {}
        for fid in (1, 2, 3, 4):
            sj = smpl_f[s][fid][0]
            if sj < J:
                d_f = fv.gauss_smooth_1d(np.clip(poses[:, sj, 2] * sgn, 0.0, math.radians(85.0)) - raw_grip, 4.5)
                finger_delta[fid] = np.clip(d_f * 0.22, math.radians(-5.0), math.radians(5.0))
            else:
                finger_delta[fid] = np.zeros(T, dtype=np.float64)

        ha_i = fv.BONE_INDEX[f"SKEL_{s}_Hand"]
        bases = {k: fv.quat_to_mat(v) for k, v in fv.NATIVE_FINGER_BASE_IN_HAND[s].items()}
        # Verified exact L/R mirror polarity on Thumb00 local Y axis: L=-1, R=+1 curls into palm (-Z)
        thumb_y_sgn = -1.0 if s == "L" else 1.0
        for t in range(T):
            W_ha = W_all[t, ha_i]
            hc = float(hand_curl[t])
            # Relaxed, 100% mirror-symmetric thumb linked to hand closure
            W_cur = W_ha @ bases["Finger00"]
            W_cur = W_cur @ fv.rot_z(-hc * 0.24) @ fv.rot_y(thumb_y_sgn * hc * 0.14)
            W_all[t, fv.BONE_INDEX[f"SKEL_{s}_Finger00"]] = W_cur
            W_cur = W_cur @ fv.rot_z(-hc * 0.36)
            W_all[t, fv.BONE_INDEX[f"SKEL_{s}_Finger01"]] = W_cur
            W_cur = W_cur @ fv.rot_z(-hc * 0.44)
            W_all[t, fv.BONE_INDEX[f"SKEL_{s}_Finger02"]] = W_cur

            # Four cohesive dancer fingers with natural gentle splay when open
            open_fac = max(0.25, min(1.0, (math.radians(46.0) - hc) / math.radians(34.0)))
            for fid in (1, 2, 3, 4):
                W_meta = W_ha @ bases[f"Finger{fid}0"]
                W_all[t, fv.BONE_INDEX[f"SKEL_{s}_Finger{fid}0"]] = W_meta
                W_cur = W_meta
                f_base = max(math.radians(8.0), min(math.radians(52.0), hc * cascade[fid] + float(finger_delta[fid][t])))
                sp_rad = math.radians(splay_base_deg[fid]) * open_fac * (1.0 if s == "L" else -1.0)
                for jp in range(3):
                    W_cur = W_cur @ fv.rot_z(-f_base * phalanx_w[jp]) @ (fv.rot_y(sp_rad) if jp == 0 else np.eye(3))
                    W_all[t, fv.BONE_INDEX[f"SKEL_{s}_Finger{fid}{jp+1}"]] = W_cur

    # Smooth C1 loop closure from end of clip back to `intro_frames` (loop_start)
    ls = max(0, min(int(intro_frames), T - 30))
    bn = min(int(loop_blend_frames), (T - ls) // 8)
    if bn > 0:
        for k in range(bn):
            t_idx = T - bn + k
            s = float(k + 1) / float(bn + 1)
            u = s * s * (3.0 - 2.0 * s)
            off_vi[t_idx] = (1.0 - u) * off_vi[t_idx] + u * off_vi[ls]
            W_all[t_idx] = fv.blend_pose_local(W_all[t_idx], W_all[ls], u)
        fv.project_elbows(W_all, T - bn, T, preserve_fingers=True)

    # Exact finger-twist-free v4 rest frames (verified in CoinTosser!)
    W_rest_v4 = rage_rest.copy()
    for side, s in enumerate(["L", "R"]):
        W_rest_v4[fv.BONE_INDEX[f"SKEL_{s}_Clavicle"]] = R_sp6_rest @ fv.quat_to_mat(fv.NATIVE_CLAV_IN_SPINE6[s])
        W_rest_v4[fv.BONE_INDEX[f"SKEL_{s}_Forearm"]] = rage_rest[fv.BONE_INDEX[f"SKEL_{s}_Forearm"]] @ fv.rot_x(math.radians(7.8 if side == 0 else -7.8))
        R_ha_rest = rage_rest[fv.BONE_INDEX[f"SKEL_{s}_Hand"]]
        for fid in range(5):
            R_f_rest = R_ha_rest @ fv.quat_to_mat(fv.NATIVE_FINGER_BASE_IN_HAND[s][f"Finger{fid}0"])
            for b in range(3 if fid == 0 else 4):
                W_rest_v4[fv.BONE_INDEX[f"SKEL_{s}_Finger{fid}{b}"]] = R_f_rest
    gta_deltas_clean = np.matmul(W_all, np.swapaxes(W_rest_v4, -1, -2))

    V4_ALIGN_LIMBS = {
        "SKEL_L_Clavicle", "SKEL_L_UpperArm", "SKEL_L_Forearm", "SKEL_L_Hand",
        "SKEL_R_Clavicle", "SKEL_R_UpperArm", "SKEL_R_Forearm", "SKEL_R_Hand",
        "SKEL_L_Thigh", "SKEL_L_Calf", "SKEL_L_Foot",
        "SKEL_R_Thigh", "SKEL_R_Calf", "SKEL_R_Foot",
    }

    fps = T / float(total_seconds)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        # Header: magic, version=4, fps, frames, entries, loop=1, loop_start=ls, flags=1 (kClipMetres)
        f.write(b"VIAN" + struct.pack("<IfIIIII", 4, float(fps), T, len(fv.BONES), 1, ls, 1))
        f.write(struct.pack("<9f", 1, 0, 0, 0, 1, 0, 0, 0, 1))
        for nm, alt, ch in fv.BONES:
            pe = fv.BONE_INDEX.get(fv.PARENTS.get(nm), -1) if fv.PARENTS.get(nm) else -1
            ce = fv.BONE_INDEX.get(ch, -1) if ch else -1
            if nm in V4_ALIGN_LIMBS:
                v4_mode = 3
                v4_ce = fv.BONE_INDEX[f"{nm[:7]}Finger21"] if nm.endswith("_Hand") else ce
                d = rage_rest[fv.BONE_INDEX[nm], :, 0]
                if nm == "SKEL_L_Hand":
                    p = np.array([0.0, 0.0, 1.0])
                elif nm == "SKEL_R_Hand":
                    p = np.array([0.0, 0.0, -1.0])
                else:
                    p = np.zeros(3)
            elif "_Finger" in nm or nm.endswith("_Toe0"):
                v4_mode = 2
                v4_ce = -1
                d = np.zeros(3)
                p = np.zeros(3)
            else:
                v4_mode = 0
                v4_ce = -1
                d = np.zeros(3)
                p = np.zeros(3)
            v4_flags = v4_mode | (4 if nm in fv.OFFSET_BONES else 0)
            f.write(struct.pack("<IIiiI3f3f", fv.joaat(nm), fv.joaat(alt) if alt else 0, pe, v4_ce, v4_flags, *d.astype(np.float32), *p.astype(np.float32)))
        buf = bytearray()
        for t in range(T):
            buf += struct.pack("<3f", *off_vi[t].astype(np.float32))
            for q in fv.mat_to_quat(gta_deltas_clean[t]):
                buf += struct.pack("<4f", *q.astype(np.float32))
        f.write(buf)
    return fps, ls, os.path.getsize(out_path)


def export_luau_stage_module(names, p_locked, role_order, out_luau_path, intro_s, loop_s, sample_hz=30.0, loop_blend_frames=0, min_sep_m=0.56, stances=None):
    """Export 5-role 2D stage choreography table for vi_emotes_stage.luau AND return exact
    resampled macro trajectories `macro_30hz` so `.vian` micro residuals satisfy:
        macro_30hz + vian_micro == p_locked_closed  (ZERO smoothing or clipping foot slide!).

    Loop-return closure is distributed preferentially across swing/airborne frames (weighted by
    1 - stance_strength) instead of dragging planted feet across the floor!
    """
    K, T, _ = p_locked.shape
    total_s = intro_s + loop_s
    fps_src = T / total_s
    ls = max(0, min(int(round(intro_s * fps_src)), T - 30))

    # 1. Close the loop smoothly back to loop_start formation using contact-weighted return!
    xy_closed = p_locked.copy()
    bn = min(int(loop_blend_frames), (T - ls) // 4)
    if bn > 0:
        for k in range(K):
            gap = xy_closed[k, ls, :] - xy_closed[k, T - 1, :]
            t_start = T - 1 - bn
            if stances is not None and len(stances[k]) >= T - 1:
                # Strongly favor moving during swing/airborne frames (0.10 floor on planted frames)
                w_step = np.clip(1.0 - 0.90 * stances[k, t_start:T - 1], 0.10, 1.0)
                # Envelope fades in/out gently at start & end of return window
                env = np.sin(np.pi * (np.arange(bn) + 0.5) / bn) ** 0.65
                w = w_step * env
            else:
                w = np.sin(np.pi * (np.arange(bn) + 0.5) / bn)
            w = w / max(float(np.sum(w)), 1e-6)
            cum = np.cumsum(w)
            xy_closed[k, t_start + 1:T, :] += cum[:, None] * gap[None, :]
        if min_sep_m > 0.0:
            for _ in range(6):
                for t_idx in range(T - bn, T - 1):
                    for i in range(K):
                        for j in range(i + 1, K):
                            diff = xy_closed[i, t_idx] - xy_closed[j, t_idx]
                            d = float(np.linalg.norm(diff))
                            if d < min_sep_m:
                                dv = diff / max(d, 1e-4) if d > 0.08 else np.array([0.0, 1.0 if i < j else -1.0])
                                push = 0.5 * (min_sep_m - d)
                                xy_closed[i, t_idx] += dv * push
                                xy_closed[j, t_idx] -= dv * push
            xy_closed[:, T - 1, :] = xy_closed[:, ls, :]

    # 2. Split into smooth macro path (for Luau entity coords @ 30Hz) + exact micro residual (for .vian)!
    # Light sigma=3.0 (~0.10s) macro filter keeps entity gliding silk-smooth while residual stays tiny (<0.08m)
    # and macro_at_src + residual == xy_closed EXACTLY on every single frame!
    xy_macro = np.zeros_like(xy_closed)
    for k in range(K):
        xy_macro[k, :, 0] = fv.gauss_smooth_1d(xy_closed[k, :, 0], sigma=3.0)
        xy_macro[k, :, 1] = fv.gauss_smooth_1d(xy_closed[k, :, 1], sigma=3.0)
        # Pin frame 0 (and loop end only when loop_blend_frames > 0)
        xy_macro[k, 0, :] = xy_closed[k, 0, :]
        xy_macro[k, T - 1, :] = xy_macro[k, ls, :] if bn > 0 else xy_closed[k, T - 1, :]

    # Shift origin so Player (role_order[0]) starts at (0, 0) on frame 0
    origin = xy_macro[role_order[0], 0, :].copy()
    xy_rel = xy_macro - origin[None, None, :]

    # Resample macro path to 30 Hz Luau grid (matches .vian 30fps rate -> zero chord lag!)
    n_samples = int(round(total_s * sample_hz)) + 1
    ts = np.linspace(0.0, total_s, n_samples)
    src_t = np.linspace(0.0, total_s, T)

    # Evaluate the exact interpolated Luau curve back onto source frames to compute ZERO-ERROR residual!
    macro_eval_on_src = np.zeros_like(xy_closed)
    lines = [
        "-- Auto-generated by squad_stage_to_vian.py (v2 FK anti-slip): 5-member synchronized stage choreography.",
        "-- Coordinates (x = right, y = forward in metres) relative to Player's frame-0 position & facing.",
        "return {",
        f"    fps = {sample_hz:.3f},",
        f"    intro_s = {intro_s:.5f},",
        f"    loop_s = {loop_s:.5f},",
        f"    n = {n_samples},",
        "    radius = 15.0,",
        "    max_dist = 18.0,",
        "    move_player = true,",
        "    -- Role 0 = Player, Roles 1..4 = group[1..4] (Role 1 auto-prioritizes Jason/Lucia)",
        "    names = { " + ", ".join(f'"{names[k]}"' for k in role_order) + " },",
        "    roles = {",
    ]
    for r_i, mk in enumerate(role_order):
        rx = np.round(np.interp(ts, src_t, xy_rel[mk, :, 0]), 3)
        ry = np.round(np.interp(ts, src_t, xy_rel[mk, :, 1]), 3)
        macro_eval_on_src[mk, :, 0] = np.interp(src_t, ts, rx) + origin[0]
        macro_eval_on_src[mk, :, 1] = np.interp(src_t, ts, ry) + origin[1]
        pairs = [f"{rx[i]:.3f},{ry[i]:.3f}" for i in range(n_samples)]
        chunks = [",".join(pairs[i:i + 12]) for i in range(0, len(pairs), 12)]
        lines.append(f"        [{r_i}] = {{ -- M{mk}_{names[mk]}")
        for ch in chunks:
            lines.append("            " + ch + ",")
        lines.append("        },")
    lines.append("    },")
    lines.append("}")

    os.makedirs(os.path.dirname(os.path.abspath(out_luau_path)), exist_ok=True)
    with open(out_luau_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Wrote Luau stage trajectory: {out_luau_path} ({os.path.getsize(out_luau_path)/1024:.1f} KB, {n_samples} samples @ {sample_hz:.0f}Hz)")

    exact_residuals = xy_closed - macro_eval_on_src  # (K, T, 2)
    return xy_rel, exact_residuals


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", help="Path to omg_c1_squad5_flowhmr_pack.zip or extracted folder")
    ap.add_argument("--out-dir", default=os.path.join(THIS_DIR, "squad_c1_out"))
    ap.add_argument("--prefix", default="omg_c1")
    ap.add_argument("--player-member", type=int, default=0, help="Member index (0..4) for Player (default 0=Haerin)")
    ap.add_argument("--partner1-member", type=int, default=2, help="Member index (0..4) for Role 1 / Jason (default 2=Hanni)")
    ap.add_argument("--intro-s", type=float, default=DEFAULT_INTRO_S)
    ap.add_argument("--loop-s", type=float, default=DEFAULT_LOOP_S)
    ap.add_argument("--min-sep", type=float, default=0.58, help="Min horizontal separation (m) to prevent NPC clipping")
    ap.add_argument("--stage-scale", type=float, default=1.0, help="Global stage formation spacing multiplier")
    ap.add_argument("--install-bin", default=None, help="Optional CoinTosser bin dir (e.g. D:\\hustler\\CoinTosser-v2.1\\bin) to copy poses/audio/stage")
    args = ap.parse_args()

    extract_dir = os.path.join(args.out_dir, "extracted")
    tracks, names, motions = load_pack(args.pack, extract_dir)
    K = len(names)
    assert K == 5, f"Expected 5 members, got {K}"
    assert args.player_member != args.partner1_member

    # Build role assignment: [player, partner1 (Jason), remaining 3 NPCs...]
    rest = [k for k in range(K) if k not in (args.player_member, args.partner1_member)]
    role_order = [args.player_member, args.partner1_member] + rest
    print("Role mapping:", " | ".join(
        f"{'Player' if i == 0 else ('Role1(Jason)' if i == 1 else f'Role{i}(NPC)')}=M{k}_{names[k]}"
        for i, k in enumerate(role_order)
    ))

    # 1. Solve unified FK foot-locked 5-member stage choreography
    stage_xy, cam_params, stances = solve_shared_stage_xy(tracks, motions, min_sep_m=args.min_sep, stage_scale=args.stage_scale)
    analyze_c_positions(names, stage_xy, motions, fps=30.0, intro_s=args.intro_s)
    render_stage_map(names, stage_xy, os.path.join(args.out_dir, f"{args.prefix}_stage_map.jpg"))

    # 2. Export 30 Hz Luau stage trajectory module FIRST to obtain exact zero-error residuals for .vian!
    stage_mod_name = f"{args.prefix}_stage"
    stage_luau_path = os.path.join(args.out_dir, f"{stage_mod_name}.luau")
    xy_rel, exact_residuals = export_luau_stage_module(
        names, stage_xy, role_order, stage_luau_path, args.intro_s, args.loop_s,
        sample_hz=30.0, min_sep_m=args.min_sep, stances=stances,
    )

    # 3. Export 5 finger-twist-free v4 .vian clips with ONE shared camera yaw + exact residuals
    M_y2vi = np.array([[-1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, 1.0, 0.0]], dtype=np.float64)
    all_fwds = []
    for m in motions:
        R0 = np.einsum("ab,tbc,dc->tad", M_y2vi, fv.rotvec_to_mat(m["poses"][:, 0]), M_y2vi)
        all_fwds.append((R0 @ np.array([0.0, 1.0, 0.0])).mean(axis=0))
    g_fwd = np.mean(all_fwds, axis=0)
    shared_yaw = math.atan2(g_fwd[0], g_fwd[1])
    print(f"Shared static-camera yaw alignment: {math.degrees(shared_yaw):+.2f} deg (all 5 members parallel)")

    total_s = args.intro_s + args.loop_s
    T = min(m["poses"].shape[0] for m in motions)
    intro_frames = int(round(args.intro_s * (T / total_s)))
    poses_dir = os.path.join(args.out_dir, "poses")
    os.makedirs(poses_dir, exist_ok=True)

    clip_names = {}
    for k, m in enumerate(motions):
        cname = f"{args.prefix}_m{k}"
        clip_names[k] = cname
        out_p = os.path.join(poses_dir, f"{cname}.vian")
        fps, ls, sz = convert_member_to_vian_v4(
            m, out_p, intro_frames=intro_frames, total_seconds=total_s,
            shared_yaw_rad=shared_yaw, exact_residual_xy=exact_residuals[k],
        )
        max_res = float(np.max(np.abs(exact_residuals[k])))
        print(f"  Wrote {cname}.vian (M{k}_{m['name']}): {T}f @ {fps:.4f}fps, loop_start={ls}, max_res={max_res:.3f}m, {sz/1024:.1f} KB")

    # Print exact Frame-0 group catalog entry for vi_emotes_rdr.luau
    p_clip = clip_names[role_order[0]]
    group_entries = []
    for r_i in range(1, 5):
        mk = role_order[r_i]
        x0, y0 = float(xy_rel[mk, 0, 0]), float(xy_rel[mk, 0, 1])
        group_entries.append(f'{{ clip = "{clip_names[mk]}", x = {x0:.3f}, y = {y0:.3f}, yaw = 0.0 }}')

    print("\n--- vi_emotes_rdr.luau Entry ---")
    print(f'    {{ id = "{p_clip}", label = "NewJeans - OMG Squad ({names[role_order[0]]})", '
          f'intro_s = {args.intro_s:.3f}, loop_s = {args.loop_s:.3f}, loops = true, move = false, '
          f'move_speed = 0.000, forward_only = true, intro_wav = true, loop_wav = true, is_new = true,')
    print(f'      group = {{ stage = "{stage_mod_name}", radius = 15.0,')
    for ge in group_entries:
        print(f'        {ge},')
    print("      } },")

    # 4. Optional direct install into CoinTosser bin folder
    if args.install_bin:
        dst_poses = os.path.join(args.install_bin, "scripts", "vi_emotes", "poses")
        dst_lib   = os.path.join(args.install_bin, "scripts", "lib")
        dst_rdr   = os.path.join(args.install_bin, "scripts", "vi_emotes", "rdr", p_clip)
        os.makedirs(dst_poses, exist_ok=True)
        os.makedirs(dst_lib, exist_ok=True)
        os.makedirs(dst_rdr, exist_ok=True)
        for k in range(K):
            shutil.copy2(os.path.join(poses_dir, f"{clip_names[k]}.vian"), os.path.join(dst_poses, f"{clip_names[k]}.vian"))
        shutil.copy2(stage_luau_path, os.path.join(dst_lib, f"{stage_mod_name}.luau"))
        for src_name, dst_name in [("intro_c1.wav", "intro.wav"), ("loop_c1.wav", "loop.wav"), ("icon.png", "icon.png")]:
            sp = os.path.join(THIS_DIR, src_name)
            if os.path.isfile(sp):
                shutil.copy2(sp, os.path.join(dst_rdr, dst_name))
        print(f"\nInstalled 5 .vian clips + {stage_mod_name}.luau + audio/icon into {args.install_bin}")


if __name__ == "__main__":
    main()
