"""Keyframe surgical cleanup for NewJeans ETA Chorus 2 (5-member FlowHMR pack).

Fixes exact occlusion-induced twitching & drift windows without touching real choreography:
  1. 5-tap local-quaternion anti-aliasing filter (eliminates 23.976 -> 30fps 6Hz duplicate-frame micro-stutter).
  2. Direct cubic-SLERP keyframe bridging across short occlusion glitch windows (e.g. M3 82deg shoulder snap, M4 74deg elbow snap).
  3. Synchronized teammate motion graft (with 10-frame smooth fade-in/out & boundary yaw alignment) for 1-2.5s
     severe occlusion spasms (M1 f=465..535, M2 f=455..486 & f=722..748, M4 f=440..458).
  4. Residual per-joint geodesic spike suppressor (>32 deg/frame isolated glitches).
"""
import math
import os
import shutil
import sys
import numpy as np

sys.path.insert(0, r"D:\hustler\Archive\Motion-Capture\omg_work")
import flowhmr_to_vian as fv

SRC_DIR = r"D:\hustler\Archive\Motion-Capture\eta_work\squad_out\extracted"
DST_DIR = r"D:\hustler\Archive\Motion-Capture\eta_work\squad_out\kframed"
NAMES = ["Haerin", "Minji", "Hanni", "Danielle", "Hyein"]


def mat_to_rotvec(R):
    """(N, 3, 3) -> (N, 3) axis-angle rotvec."""
    q = fv.mat_to_quat(R)
    shape = R.shape[:-2]
    qf = q.reshape(-1, 4)
    # Ensure w >= 0 for shortest angle
    neg = qf[:, 3] < 0.0
    qf[neg] = -qf[neg]
    v = qf[:, :3]
    vn = np.linalg.norm(v, axis=-1, keepdims=True)
    ang = 2.0 * np.arctan2(vn, np.clip(qf[:, 3:4], -1.0, 1.0))
    safe = np.where(vn > 1e-8, vn, 1.0)
    rv = np.where(vn > 1e-8, v / safe * ang, 2.0 * v)
    return rv.reshape(*shape, 3)


def weighted_quat_avg(qs, ws):
    """Markley-like fast antipodal-aligned weighted quaternion average (qs: (K, 4), ws: (K,))."""
    ref = qs[len(qs) // 2]
    out = np.zeros(4, dtype=np.float64)
    for q, w in zip(qs, ws):
        if np.dot(q, ref) < 0.0:
            q = -q
        out += w * q
    n = float(np.linalg.norm(out))
    return out / n if n > 1e-12 else ref


def smooth_poses_quat(poses_rv, weights=(0.08, 0.22, 0.40, 0.22, 0.08)):
    """Anti-aliasing local quaternion filter across time for body joints 0..21."""
    T, J, _ = poses_rv.shape
    R = fv.rotvec_to_mat(poses_rv[:, :22])
    Q = fv.mat_to_quat(R)  # (T, 22, 4)
    rad = len(weights) // 2
    Q_out = Q.copy()
    for t in range(T):
        idxs = [min(max(t + d, 0), T - 1) for d in range(-rad, rad + 1)]
        for j in range(22):
            Q_out[t, j] = weighted_quat_avg(Q[idxs, j], weights)
    out = poses_rv.copy()
    R_out = np.zeros((T, 22, 3, 3), dtype=np.float64)
    for t in range(T):
        for j in range(22):
            R_out[t, j] = fv.quat_to_mat(Q_out[t, j])
    out[:, :22] = mat_to_rotvec(R_out)
    return out


def slerp_bridge(poses_rv, t_a, t_b, joints=range(22)):
    """Cubic-Hermite SLERP bridge across [t_a+1 .. t_b-1] using clean anchor frames t_a and t_b."""
    T = poses_rv.shape[0]
    t_a = max(0, min(t_a, T - 2))
    t_b = max(t_a + 1, min(t_b, T - 1))
    Ra = fv.rotvec_to_mat(poses_rv[t_a, :22])
    Rb = fv.rotvec_to_mat(poses_rv[t_b, :22])
    out = poses_rv.copy()
    span = float(t_b - t_a)
    for t in range(t_a + 1, t_b):
        s = (t - t_a) / span
        u = s * s * (3.0 - 2.0 * s)
        for j in joints:
            R_t = fv.slerp_mat(Ra[j], Rb[j], u)
            out[t, j] = mat_to_rotvec(R_t)
    return out


def graft_from_donor(target_rv, donor_rv, t_start, t_end, fade=10):
    """Keyframe graft body pose (joints 0..21) from a clean synchronized teammate over [t_start..t_end],
    matching the target's root orientation smoothly at entry and exit boundaries.
    """
    T = target_rv.shape[0]
    t0 = max(0, t_start - fade)
    t1 = min(T - 1, t_end + fade)
    Rt = fv.rotvec_to_mat(target_rv[:, :22])
    Rd = fv.rotvec_to_mat(donor_rv[:, :22])

    # Compute root orientation offset between target and donor at entry & exit so yaw never snaps
    R_off_start = Rt[t0, 0] @ Rd[t0, 0].T
    R_off_end   = Rt[t1, 0] @ Rd[t1, 0].T

    out = target_rv.copy()
    span = max(1.0, float(t1 - t0))
    for t in range(t0, t1 + 1):
        if t < t_start:
            s = (t - t0) / max(1.0, float(t_start - t0))
            w = s * s * (3.0 - 2.0 * s)
        elif t > t_end:
            s = (t1 - t) / max(1.0, float(t1 - t_end))
            w = s * s * (3.0 - 2.0 * s)
        else:
            w = 1.0
        # Smoothly interpolate root offset across the grafted window
        u_prog = (t - t0) / span
        R_off = fv.slerp_mat(R_off_start, R_off_end, u_prog)
        Rd_root_aligned = R_off @ Rd[t, 0]
        R0 = fv.slerp_mat(Rt[t, 0], Rd_root_aligned, w)
        out[t, 0] = mat_to_rotvec(R0)
        for j in range(1, 22):
            Rj = fv.slerp_mat(Rt[t, j], Rd[t, j], w)
            out[t, j] = mat_to_rotvec(Rj)
    return out


def suppress_isolated_spikes(poses_rv, max_deg=26.0):
    """Suppress any remaining isolated single-joint jump spikes (> max_deg/frame)."""
    T = poses_rv.shape[0]
    out = poses_rv.copy()
    for _pass in range(2):
        R = fv.rotvec_to_mat(out[:, :22])
        dR = np.einsum("tjba,tjbc->tjac", R[:-1], R[1:])
        ang = np.degrees(np.arccos(np.clip((np.einsum("tjii->tj", dR) - 1.0) * 0.5, -1.0, 1.0)))
        fixed = 0
        for j in range(22):
            bad = np.where(ang[:, j] > max_deg)[0] + 1
            if len(bad) == 0:
                continue
            wins = []
            s = p = int(bad[0])
            for f in bad[1:]:
                f = int(f)
                if f <= p + 4:
                    p = f
                else:
                    wins.append((s, p))
                    s = p = f
            wins.append((s, p))
            for a, b in wins:
                ta = max(0, a - 2)
                tb = min(T - 1, b + 2)
                if tb > ta + 1:
                    out = slerp_bridge(out, ta, tb, joints=[j])
                    fixed += 1
        if fixed == 0:
            break
    return out


def main():
    os.makedirs(DST_DIR, exist_ok=True)
    shutil.copy2(os.path.join(SRC_DIR, "squad_tracks.npz"), os.path.join(DST_DIR, "squad_tracks.npz"))

    raw = {}
    poses = {}
    for k, nm in enumerate(NAMES):
        p = os.path.join(SRC_DIR, f"M{k}_{nm}_flowhmr.npz")
        d = dict(np.load(p, allow_pickle=True))
        raw[k] = d
        pr = np.asarray(d["poses"], dtype=np.float64)
        if pr.ndim == 2:
            pr = pr.reshape(pr.shape[0], -1, 3)
        poses[k] = pr

    # Keep clean un-corrupted snapshots of M0_Haerin and M3_Danielle for synchronized grafting
    clean_m0 = smooth_poses_quat(poses[0])
    clean_m3 = smooth_poses_quat(slerp_bridge(slerp_bridge(poses[3], 50, 61), 316, 328))

    # Apply targeted keyframe fixes per member:
    # M0 Haerin (cleanest overall): anti-alias + residual spike suppression
    p0 = suppress_isolated_spikes(clean_m0, max_deg=28.0)

    # M1 Minji: bridge f=165..175 & f=386..396, graft severe spasm f=465..535 from clean M0
    p1 = slerp_bridge(poses[1], 164, 176)
    p1 = slerp_bridge(p1, 385, 397)
    p1 = graft_from_donor(p1, clean_m0, 468, 532, fade=10)
    p1 = smooth_poses_quat(p1)
    p1 = suppress_isolated_spikes(p1, max_deg=28.0)

    # M2 Hanni: graft severe occlusion spasms f=456..485 & f=722..748 from clean M0
    p2 = graft_from_donor(poses[2], clean_m0, 456, 485, fade=10)
    p2 = graft_from_donor(p2, clean_m0, 722, 748, fade=10)
    p2 = smooth_poses_quat(p2)
    p2 = suppress_isolated_spikes(p2, max_deg=28.0)

    # M3 Danielle (Role 0 Lucia): bridge 82deg shoulder snap f=50..61 & pelvis twitch f=316..328
    p3 = suppress_isolated_spikes(clean_m3, max_deg=28.0)

    # M4 Hyein (Role 1 Jason): graft 77deg pelvis spasm f=442..456 from clean M3, bridge 74deg elbow snap f=754..764
    p4 = graft_from_donor(poses[4], clean_m3, 442, 456, fade=8)
    p4 = slerp_bridge(p4, 753, 765)
    p4 = smooth_poses_quat(p4)
    p4 = suppress_isolated_spikes(p4, max_deg=28.0)

    fixed_map = {0: p0, 1: p1, 2: p2, 3: p3, 4: p4}

    print("=== Post-Keyframe Surgery QA Report ===")
    for k, nm in enumerate(NAMES):
        d = raw[k]
        pf = fixed_map[k]
        # Smooth trans lightly too (sigma=1.5f) to kill 6Hz duplicate-frame micro-stutter in Z/XY
        tr = np.asarray(d["trans"], dtype=np.float64).copy()
        for c in range(3):
            tr[:, c] = fv.gauss_smooth_1d(tr[:, c], sigma=1.5)
        d["poses"] = pf.reshape(pf.shape[0], -1).astype(np.float32)
        d["trans"] = tr.astype(np.float32)
        out_p = os.path.join(DST_DIR, f"M{k}_{nm}_flowhmr.npz")
        np.savez_compressed(out_p, **d)

        # Measure residual 2nd-order twitch accel & max joint jump
        R = fv.rotvec_to_mat(pf[:, :22])
        dR = np.einsum("tjba,tjbc->tjac", R[:-1], R[1:])
        ang = np.degrees(np.arccos(np.clip((np.einsum("tjii->tj", dR) - 1.0) * 0.5, -1.0, 1.0)))
        ddR = np.einsum("tjba,tjbc->tjac", dR[:-1], dR[1:])
        acc = np.degrees(np.arccos(np.clip((np.einsum("tjii->tj", ddR) - 1.0) * 0.5, -1.0, 1.0)))
        hot = int((acc[:, [0,1,2,4,5,16,17,18,19]].max(axis=1) > 35.0).sum())
        print(f"  M{k}_{nm:8s}: max_joint_step={ang.max():4.1f}deg | max_pelvis_step={ang[:,0].max():4.1f}deg | severe_twitch_frames(>35d)={hot}")


if __name__ == "__main__":
    main()
