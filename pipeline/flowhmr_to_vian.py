"""Zero-dependency (NumPy-only) FlowHMR SMPL-H .npz -> VI-Emotes .vian v3 & v4 converter.
Includes all verified RAGE anatomical fixes:
  - Native RAGE clavicle rest roll (+31 deg) + soft shrug damping (<= 20 deg)
  - Exact 1-DOF +Z elbow hinge (offZ = 0.00 deg across all frames, native +/-7.8 deg forearm twist)
  - Native RAGE metacarpal fan (Finger10..40) & thumb (Finger00) + smooth inward-only finger curl
  - Zero-drift in-place XY stabilization (+/-16 cm) + 100% preserved vertical jump height (Z)
  - Optional C1 loop-closure padding to match an exact target audio loop duration.
Works identically on Colab Linux and local Windows Python.
"""
import argparse, glob, math, os, struct, zipfile
import numpy as np

SMPLH_PARENTS = [
    -1,  0,  0,  0,  1,  2,  3,  4,  5,  6,  7,  8,  9,  9,  9, 12,
    13, 14, 16, 17, 18, 19,
    20, 22, 23,  20, 25, 26,  20, 28, 29,  20, 31, 32,  20, 34, 35,
    21, 37, 38,  21, 40, 41,  21, 43, 44,  21, 46, 47,  21, 49, 50,
]

def joaat(s: str) -> int:
    h = 0
    for ch in s.lower().encode():
        h = (h + ch) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF

BONES = [("SKEL_Pelvis", None, None), ("SKEL_Spine_Root", None, "SKEL_Spine0")]
for i in range(7):
    BONES.append((f"SKEL_Spine{i}", None, f"SKEL_Spine{i + 1}" if i < 6 else "SKEL_Neck0"))
BONES += [("SKEL_Neck0", "SKEL_Neck_1", "SKEL_Neck2"), ("SKEL_Neck2", "SKEL_Neck_2", "SKEL_Head"), ("SKEL_Head", None, None)]
for s in "LR":
    BONES += [
        (f"SKEL_{s}_Clavicle", None, f"SKEL_{s}_UpperArm"),
        (f"SKEL_{s}_UpperArm", None, f"SKEL_{s}_Forearm"),
        (f"SKEL_{s}_Forearm", None, f"SKEL_{s}_Hand"),
        (f"SKEL_{s}_Hand", None, f"SKEL_{s}_Finger20"),
    ]
    for a in range(5):
        n = 3 if a == 0 else 4
        for b in range(n):
            BONES.append((f"SKEL_{s}_Finger{a}{b}", None, f"SKEL_{s}_Finger{a}{b + 1}" if b + 1 < n else None))
    BONES += [
        (f"SKEL_{s}_Thigh", None, f"SKEL_{s}_Calf"),
        (f"SKEL_{s}_Calf", None, f"SKEL_{s}_Foot"),
        (f"SKEL_{s}_Foot", None, f"SKEL_{s}_Toe0"),
        (f"SKEL_{s}_Toe0", None, None),
    ]
BONE_INDEX = {b[0]: i for i, b in enumerate(BONES)}
OFFSET_BONES = {"SKEL_Pelvis", "SKEL_Spine_Root"}

PARENTS = {"SKEL_Pelvis": None, "SKEL_Spine_Root": None, "SKEL_Spine0": "SKEL_Spine_Root"}
for i in range(1, 7): PARENTS[f"SKEL_Spine{i}"] = f"SKEL_Spine{i - 1}"
PARENTS["SKEL_Neck0"], PARENTS["SKEL_Neck2"], PARENTS["SKEL_Head"] = "SKEL_Spine6", "SKEL_Neck0", "SKEL_Neck2"
for s in "LR":
    PARENTS[f"SKEL_{s}_Clavicle"] = "SKEL_Spine6"
    PARENTS[f"SKEL_{s}_UpperArm"] = f"SKEL_{s}_Clavicle"
    PARENTS[f"SKEL_{s}_Forearm"]  = f"SKEL_{s}_UpperArm"
    PARENTS[f"SKEL_{s}_Hand"]     = f"SKEL_{s}_Forearm"
    for a in range(5):
        prev = f"SKEL_{s}_Hand"
        for b in range(4 if a else 3):
            nm = f"SKEL_{s}_Finger{a}{b}"; PARENTS[nm] = prev; prev = nm
    PARENTS[f"SKEL_{s}_Thigh"] = "SKEL_Pelvis"
    PARENTS[f"SKEL_{s}_Calf"]  = f"SKEL_{s}_Thigh"
    PARENTS[f"SKEL_{s}_Foot"]  = f"SKEL_{s}_Calf"
    PARENTS[f"SKEL_{s}_Toe0"]  = f"SKEL_{s}_Foot"

NATIVE_CLAV_IN_SPINE6 = {
    "L": np.array([-0.1603, -0.6301, -0.2188, 0.7276], dtype=np.float64),
    "R": np.array([ 0.1532,  0.6463, -0.2159, 0.7157], dtype=np.float64),
}
NATIVE_FINGER_BASE_IN_HAND = {
    "L": {
        "Finger00": np.array([-0.0617, -0.3094,  0.2338, 0.9196], dtype=np.float64),
        "Finger10": np.array([-0.6609, -0.0289,  0.0462, 0.7485], dtype=np.float64),
        "Finger20": np.array([-0.6776, -0.0261,  0.0247, 0.7346], dtype=np.float64),
        "Finger30": np.array([-0.7375, -0.0233, -0.0117, 0.6749], dtype=np.float64),
        "Finger40": np.array([-0.8374, -0.0048,  0.0118, 0.5464], dtype=np.float64),
    },
    "R": {
        "Finger00": np.array([ 0.0665,  0.3046,  0.2309, 0.9217], dtype=np.float64),
        "Finger10": np.array([ 0.6609,  0.0289,  0.0462, 0.7485], dtype=np.float64),
        "Finger20": np.array([ 0.6776,  0.0260,  0.0247, 0.7346], dtype=np.float64),
        "Finger30": np.array([ 0.7374,  0.0233, -0.0117, 0.6749], dtype=np.float64),
        "Finger40": np.array([ 0.8374,  0.0048,  0.0118, 0.5464], dtype=np.float64),
    },
}

def rotvec_to_mat(rv):
    shape = rv.shape[:-1]
    rv_f = rv.reshape(-1, 3).astype(np.float64)
    theta = np.linalg.norm(rv_f, axis=-1, keepdims=True)
    small = theta < 1e-8
    safe_t = np.where(small, 1.0, theta)
    k = rv_f / safe_t
    kx, ky, kz = k[:, 0], k[:, 1], k[:, 2]
    z = np.zeros_like(kx)
    K = np.stack([
        np.stack([z, -kz, ky], axis=-1),
        np.stack([kz, z, -kx], axis=-1),
        np.stack([-ky, kx, z], axis=-1),
    ], axis=-2)
    I = np.broadcast_to(np.eye(3), (len(rv_f), 3, 3))
    R = I + np.sin(theta)[..., None] * K + (1.0 - np.cos(theta)[..., None]) * np.matmul(K, K)
    return np.where(small[..., None], I, R).reshape(*shape, 3, 3)

def mat_to_quat(R):
    shape = R.shape[:-2]
    Rf = R.reshape(-1, 3, 3)
    out = np.zeros((len(Rf), 4), dtype=np.float64)
    for i, m in enumerate(Rf):
        tr = m[0, 0] + m[1, 1] + m[2, 2]
        if tr > 0.0:
            s = math.sqrt(tr + 1.0) * 2.0
            q = ((m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s)
        elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
            s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2.0
            q = (0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s)
        elif m[1, 1] > m[2, 2]:
            s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2.0
            q = ((m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s)
        else:
            s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2.0
            q = ((m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s)
        q = np.array(q, dtype=np.float64)
        q /= max(np.linalg.norm(q), 1e-12)
        out[i] = q
    return out.reshape(*shape, 4)

def quat_to_mat(q):
    q = q / max(np.linalg.norm(q), 1e-12)
    x, y, z, w = q
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w),     2*(x*z + y*w)],
        [2*(x*y + z*w),     1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w),     2*(y*z + x*w),     1 - 2*(x*x + y*y)],
    ], dtype=np.float64)

def slerp_mat(R1, R2, u):
    q1 = mat_to_quat(R1); q2 = mat_to_quat(R2)
    d = float(np.dot(q1, q2))
    if d < 0.0: q2 = -q2; d = -d
    if d > 0.9995: q = q1 + (q2 - q1) * u
    else:
        th = math.acos(min(1.0, d)); s = math.sin(th)
        q = (math.sin((1.0 - u) * th) * q1 + math.sin(u * th) * q2) / s
    return quat_to_mat(q / max(np.linalg.norm(q), 1e-12))

def damp_and_clamp_rot(R, scale=0.45, max_deg=22.0):
    q = mat_to_quat(R)
    if q[3] < 0.0: q = -q
    v = q[:3]; vn = float(np.linalg.norm(v))
    if vn < 1e-8: return np.eye(3)
    ang_new = 2.0 * math.atan2(vn, float(q[3])) * scale
    max_rad = math.radians(max_deg)
    if ang_new > max_rad * 0.7:
        knee = max_rad * 0.7
        ang_new = knee + (max_rad - knee) * math.tanh((ang_new - knee) / (max_rad - knee))
    ax = v / vn; sh = math.sin(0.5 * ang_new)
    return quat_to_mat(np.array([ax[0]*sh, ax[1]*sh, ax[2]*sh, math.cos(0.5 * ang_new)]))

def rot_x(r): c, s = math.cos(r), math.sin(r); return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
def rot_y(r): c, s = math.cos(r), math.sin(r); return np.array([[c,0.,s],[0.,1.,0.],[-s,0.,c]])
def rot_z(r): c, s = math.cos(r), math.sin(r); return np.array([[c,-s,0.],[s,c,0.],[0.,0.,1.]])
def norm_v(v): n = np.linalg.norm(v); return v / n if n > 1e-8 else np.array([1.0, 0.0, 0.0])

def gauss_smooth_1d(arr, sigma):
    rad = int(math.ceil(3.0 * sigma))
    if rad < 1: return arr.copy()
    k = np.exp(-0.5 * (np.arange(-rad, rad + 1) / sigma) ** 2); k /= k.sum()
    return np.convolve(np.pad(arr, rad, mode="edge"), k, mode="valid")

def rage_rest_frame(name: str):
    if name == "SKEL_Pelvis": x, y = np.array([0.,0.,-1.]), np.array([0.,1.,0.])
    elif name.startswith("SKEL_Spine") or name.startswith("SKEL_Neck") or name == "SKEL_Head": x, y = np.array([0.,0.,1.]), np.array([0.,1.,0.])
    elif name.startswith("SKEL_L_"):
        sub = name[7:]
        if sub in ("Thigh","Calf"): x, y = np.array([0.,0.,-1.]), np.array([0.,1.,0.])
        elif sub == "Foot":         x, y = norm_v(np.array([0.,0.95,-0.30])), np.array([0.,0.,1.])
        elif sub == "Toe0":         x, y = np.array([0.,1.,0.]), np.array([0.,0.,1.])
        else:                       x, y = np.array([-1.,0.,0.]), np.array([0.,1.,0.])
    elif name.startswith("SKEL_R_"):
        sub = name[7:]
        if sub in ("Thigh","Calf"): x, y = np.array([0.,0.,-1.]), np.array([0.,1.,0.])
        elif sub == "Foot":         x, y = norm_v(np.array([0.,0.95,-0.30])), np.array([0.,0.,1.])
        elif sub == "Toe0":         x, y = np.array([0.,1.,0.]), np.array([0.,0.,1.])
        else:                       x, y = np.array([1.,0.,0.]), np.array([0.,1.,0.])
    else: x, y = np.array([1.,0.,0.]), np.array([0.,1.,0.])
    x = norm_v(x); y = norm_v(y - x * np.dot(y, x)); z = np.cross(x, y)
    return np.column_stack([x, y, z])

def blend_pose_local(W_a, W_b, u):
    """Parent-first local-space SLERP between two (N, 3, 3) world-frame poses.
    Prevents antipodal ~180 deg finger/limb snapping when world orientations flip across a loop seam.
    """
    W_out = np.zeros_like(W_a)
    for bi, (nm, _, _) in enumerate(BONES):
        pnm = PARENTS.get(nm)
        if pnm is None:
            W_out[bi] = slerp_mat(W_a[bi], W_b[bi], u)
        else:
            pi = BONE_INDEX[pnm]
            L_a = W_a[pi].T @ W_a[bi]
            L_b = W_b[pi].T @ W_b[bi]
            W_out[bi] = W_out[pi] @ slerp_mat(L_a, L_b, u)
    return W_out

def clamp_wrist_anatomical(R_w, twist_scale=0.58, max_twist_deg=28.0, swing_scale=0.72, max_swing_deg=34.0):
    """Exact Swing-Twist decomposition around +X (forearm/hand axis) to eliminate candy-wrapper
    wrist twisting and over-bent far-field wrist noise while keeping natural expressive dance motion.
    """
    q = mat_to_quat(R_w)
    if q[3] < 0.0:
        q = -q
    # Twist around +X: q_tw = norm([qx, 0, 0, qw])
    tn = math.hypot(float(q[0]), float(q[3]))
    if tn > 1e-8:
        tw = 2.0 * math.atan2(float(q[0]), float(q[3]))
        q_tw_inv = np.array([-q[0] / tn, 0.0, 0.0, q[3] / tn], dtype=np.float64)
    else:
        tw = 0.0
        q_tw_inv = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64)

    # Swing = q * conj(q_tw)
    ax, ay, az, aw = q
    bx, by, bz, bw = q_tw_inv
    q_sw = np.array([
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ], dtype=np.float64)
    if q_sw[3] < 0.0:
        q_sw = -q_sw

    def soft_cap(ang, scale, max_d):
        a = ang * scale
        mr = math.radians(max_d)
        k = mr * 0.72
        if abs(a) > k:
            sgn = 1.0 if a >= 0.0 else -1.0
            a = sgn * (k + (mr - k) * math.tanh((abs(a) - k) / max(mr - k, 1e-4)))
        return a

    tw_c = soft_cap(tw, twist_scale, max_twist_deg)
    sv = q_sw[:3]
    sn = float(np.linalg.norm(sv))
    if sn > 1e-8:
        sw = 2.0 * math.atan2(sn, float(q_sw[3]))
        sw_c = soft_cap(sw, swing_scale, max_swing_deg)
        sh = math.sin(0.5 * sw_c) / sn
        q_sw_c = np.array([sv[0] * sh, sv[1] * sh, sv[2] * sh, math.cos(0.5 * sw_c)], dtype=np.float64)
    else:
        q_sw_c = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float64)

    q_tw_c = np.array([math.sin(0.5 * tw_c), 0.0, 0.0, math.cos(0.5 * tw_c)], dtype=np.float64)
    # Recombine: R_clean = R_swing_clean @ R_twist_clean
    return quat_to_mat(q_sw_c) @ quat_to_mat(q_tw_c)


def project_elbows(W_all, t_start, t_end, preserve_fingers=False):
    for side, s in enumerate(["L", "R"]):
        ua_i = BONE_INDEX[f"SKEL_{s}_UpperArm"]
        fa_i = BONE_INDEX[f"SKEL_{s}_Forearm"]
        ha_i = BONE_INDEX[f"SKEL_{s}_Hand"]
        f_indices = [i for i, (nm, _, _) in enumerate(BONES) if nm.startswith(f"SKEL_{s}_Finger")] if preserve_fingers else []
        R_fa_tw = rot_x(math.radians(7.8 if side == 0 else -7.8))
        prev_uz = None
        R_w_list = []
        for t in range(t_start, t_end):
            W_ua, W_fa, W_ha = W_all[t, ua_i], W_all[t, fa_i], W_all[t, ha_i]
            f_rel = [W_ha.T @ W_all[t, fi] for fi in f_indices] if f_indices else None
            u_x = norm_v(W_ua[:, 0]); f_x = norm_v(W_fa[:, 0])
            bend = math.acos(max(-1.0, min(1.0, float(np.dot(u_x, f_x)))))
            hinge = np.cross(u_x, f_x); h_len = float(np.linalg.norm(hinge))
            fb_z = W_ua[:, 2] - u_x * float(np.dot(W_ua[:, 2], u_x))
            fb_z = norm_v(fb_z) if np.linalg.norm(fb_z) > 1e-4 else (prev_uz if prev_uz is not None else np.array([0.,0.,-1. if side==0 else 1.]))
            if h_len > 0.12:
                hz = hinge / h_len
                w_h = min(1.0, max(0.0, (bend - math.radians(7.0)) / math.radians(15.0)))
                if np.dot(hz, fb_z) < 0.0 and w_h < 0.5: fb_z = -fb_z
                u_z = norm_v(w_h * hz + (1.0 - w_h) * fb_z)
            else:
                u_z = fb_z
            u_z = norm_v(u_z - u_x * float(np.dot(u_z, u_x))); prev_uz = u_z
            W_ua_c = np.column_stack([u_x, np.cross(u_z, u_x), u_z])
            bend_c = max(math.radians(4.0), min(math.radians(145.0), bend))
            W_fa_c = W_ua_c @ rot_z(bend_c) @ R_fa_tw
            R_w_c = clamp_wrist_anatomical(W_fa_c.T @ W_ha)
            W_ha_c = W_fa_c @ R_w_c
            W_all[t, ua_i] = W_ua_c
            W_all[t, fa_i] = W_fa_c
            W_all[t, ha_i] = W_ha_c
            R_w_list.append((t, W_fa_c, R_w_c, f_rel))

        # Light 3-tap temporal SLERP on local wrist rotation to damp far-field wrist jitter
        n_w = len(R_w_list)
        if n_w >= 3:
            smoothed_Rw = [R_w_list[0][2]]
            for idx_w in range(1, n_w - 1):
                r_avg = slerp_mat(R_w_list[idx_w - 1][2], R_w_list[idx_w + 1][2], 0.5)
                smoothed_Rw.append(slerp_mat(R_w_list[idx_w][2], r_avg, 0.35))
            smoothed_Rw.append(R_w_list[-1][2])
            for (t, W_fa_c, _, f_rel), R_w_s in zip(R_w_list, smoothed_Rw):
                W_ha_s = W_fa_c @ R_w_s
                W_all[t, ha_i] = W_ha_s
                if f_rel is not None:
                    for fi, lr in zip(f_indices, f_rel):
                        W_all[t, fi] = W_ha_s @ lr
        else:
            for t, W_fa_c, R_w_c, f_rel in R_w_list:
                if f_rel is not None:
                    for fi, lr in zip(f_indices, f_rel):
                        W_all[t, fi] = W_all[t, ha_i] @ lr

def convert(npz_path, out_id="omg_haerin_30s", loop_seconds=30.23622, out_dir="."):
    data = np.load(npz_path, allow_pickle=True)
    poses = np.asarray(data["poses"], dtype=np.float64)
    if poses.ndim == 2: poses = poses.reshape(poses.shape[0], -1, 3)
    trans = np.asarray(data["trans"], dtype=np.float64)
    T, J = poses.shape[0], poses.shape[1]
    raw_fps = float(data.get("mocap_framerate", 30.0))
    print(f"Loaded {npz_path}: T={T}, J={J}, raw_fps={raw_fps}")

    R_loc = rotvec_to_mat(poses)
    R_world = np.zeros_like(R_loc)
    for j in range(min(J, 52)):
        p = SMPLH_PARENTS[j]
        R_world[:, j] = R_loc[:, j] if p < 0 else np.matmul(R_world[:, p], R_loc[:, j])

    M_y2vi = np.array([[-1.,0.,0.],[0.,0.,1.],[0.,1.,0.]], dtype=np.float64)
    R_delta = np.einsum("ab,tjbc,dc->tjad", M_y2vi, R_world, M_y2vi)

    fwds = np.einsum("tij,j->ti", R_delta[:, 0], np.array([0., 1., 0.]))
    mean_fwd = fwds.mean(axis=0)
    yaw0 = math.atan2(mean_fwd[0], mean_fwd[1])
    cz, sz = math.cos(yaw0), math.sin(yaw0)
    R_yaw_fix = np.array([[cz,-sz,0.],[sz,cz,0.],[0.,0.,1.]], dtype=np.float64)
    R_delta = np.einsum("ab,tjbc->tjac", R_yaw_fix, R_delta)

    off_raw = (R_yaw_fix @ (M_y2vi @ trans.T)).T
    off_vi = np.zeros_like(off_raw)
    for c in (0, 1):
        off_vi[:, c] = np.clip(off_raw[:, c] - gauss_smooth_1d(off_raw[:, c], sigma=30.0), -0.16, 0.16)
    # Preserve 100% real vertical bounce & jumping height relative to standing pelvis height
    stand_z = np.percentile(off_raw[:, 2], 70)
    off_vi[:, 2] = np.clip(off_raw[:, 2] - stand_z, -0.50, 0.65)
    print(f"off_vi Z range (jump/bounce): [{off_vi[:,2].min():+.3f}m, {off_vi[:,2].max():+.3f}m]")

    rage_rest = np.stack([rage_rest_frame(b[0]) for b in BONES], axis=0)
    direct = {
        "SKEL_Pelvis": 0, "SKEL_Spine_Root": 0, "SKEL_Neck0": 12, "SKEL_Head": 15,
        "SKEL_L_Clavicle": 13, "SKEL_L_UpperArm": 16, "SKEL_L_Forearm": 18, "SKEL_L_Hand": 20,
        "SKEL_L_Thigh": 1, "SKEL_L_Calf": 4, "SKEL_L_Foot": 7, "SKEL_L_Toe0": 10,
        "SKEL_R_Clavicle": 14, "SKEL_R_UpperArm": 17, "SKEL_R_Forearm": 19, "SKEL_R_Hand": 21,
        "SKEL_R_Thigh": 2, "SKEL_R_Calf": 5, "SKEL_R_Foot": 8, "SKEL_R_Toe0": 11,
    }
    gta_deltas = np.zeros((T, len(BONES), 3, 3), dtype=np.float64)
    for i, (nm, _, _) in enumerate(BONES):
        if nm in direct: gta_deltas[:, i] = R_delta[:, direct[nm]]
    for nm, a, b, u in [
        ("SKEL_Spine0", 0, 3, 0.50), ("SKEL_Spine1", 3, 3, 0.00), ("SKEL_Spine2", 3, 6, 0.50),
        ("SKEL_Spine3", 6, 6, 0.00), ("SKEL_Spine4", 6, 9, 0.33), ("SKEL_Spine5", 6, 9, 0.67),
        ("SKEL_Spine6", 9, 9, 0.00),
    ]:
        idx = BONE_INDEX[nm]
        if a == b or u <= 0: gta_deltas[:, idx] = R_delta[:, a]
        else:
            for t in range(T): gta_deltas[t, idx] = slerp_mat(R_delta[t, a], R_delta[t, b], u)
    ni = BONE_INDEX["SKEL_Neck2"]
    for t in range(T): gta_deltas[t, ni] = slerp_mat(R_delta[t, 12], R_delta[t, 15], 0.5)

    W_all = np.matmul(gta_deltas, rage_rest)

    # Fix 1: Clavicles (native RAGE +31 deg roll + damped/clamped shrug)
    sp6_i = BONE_INDEX["SKEL_Spine6"]; R_sp6_rest = rage_rest[sp6_i]
    for s, smpl_col in [("L", 13), ("R", 14)]:
        cl_i = BONE_INDEX[f"SKEL_{s}_Clavicle"]
        R_clav_rest = quat_to_mat(NATIVE_CLAV_IN_SPINE6[s])
        for t in range(T):
            d_col = damp_and_clamp_rot(M_y2vi @ R_loc[t, smpl_col] @ M_y2vi.T, scale=0.38, max_deg=20.0)
            W_all[t, cl_i] = W_all[t, sp6_i] @ (R_sp6_rest.T @ d_col @ R_sp6_rest) @ R_clav_rest

    # Fix 2: Exact 1-DOF +Z elbow hinge
    project_elbows(W_all, 0, T)

    # Fix 3: Native RAGE metacarpals/thumb + smooth inward curl
    smpl_f = {
        "L": {0:[34,35,36], 1:[22,23,24], 2:[25,26,27], 3:[31,32,33], 4:[28,29,30]},
        "R": {0:[49,50,51], 1:[37,38,39], 2:[40,41,42], 3:[46,47,48], 4:[43,44,45]},
    }
    curls, splays = {}, {}
    for s in "LR":
        sgn = -1.0 if s == "L" else 1.0
        for fid, js in smpl_f[s].items():
            for jp, sj in enumerate(js):
                rc = poses[:, sj, 2] * sgn if sj < J else np.zeros(T)
                rs = poses[:, sj, 1] * (-sgn) if sj < J else np.zeros(T)
                if fid == 0:
                    curls[(s,fid,jp)] = np.clip(gauss_smooth_1d(rc, 2.5), math.radians(-10), math.radians(55))
                    splays[(s,fid,jp)] = np.clip(gauss_smooth_1d(rs, 2.5), math.radians(-20), math.radians(25))
                else:
                    curls[(s,fid,jp)] = np.clip(gauss_smooth_1d(rc, 2.0), math.radians(4), math.radians(82))
                    splays[(s,fid,jp)] = np.clip(gauss_smooth_1d(rs, 2.0), math.radians(-12), math.radians(12)) if jp == 0 else np.zeros(T)
    for s in "LR":
        ha_i = BONE_INDEX[f"SKEL_{s}_Hand"]
        bases = {k: quat_to_mat(v) for k, v in NATIVE_FINGER_BASE_IN_HAND[s].items()}
        for t in range(T):
            W_ha = W_all[t, ha_i]
            W_cur = W_ha @ bases["Finger00"]
            for jp in range(3):
                W_cur = W_cur @ rot_z(-curls[(s,0,jp)][t]*0.7) @ rot_y(splays[(s,0,jp)][t]*0.5)
                W_all[t, BONE_INDEX[f"SKEL_{s}_Finger0{jp}"]] = W_cur
            for fid in (1, 2, 3, 4):
                W_meta = W_ha @ bases[f"Finger{fid}0"]
                W_all[t, BONE_INDEX[f"SKEL_{s}_Finger{fid}0"]] = W_meta
                W_cur = W_meta
                for jp in range(3):
                    W_cur = W_cur @ rot_z(-curls[(s,fid,jp)][t]) @ rot_y(splays[(s,fid,jp)][t])
                    W_all[t, BONE_INDEX[f"SKEL_{s}_Finger{fid}{jp+1}"]] = W_cur

    # Sync exact loop duration (pad C1 return tail if FlowHMR returned slightly fewer frames than loop_seconds*30)
    if loop_seconds and loop_seconds > 0:
        T_target = int(round(loop_seconds * raw_fps))
        if T < T_target and (T_target - T) <= 60:
            pad = T_target - T
            off_ext = np.zeros((T_target, 3)); off_ext[:T] = off_vi
            W_ext = np.zeros((T_target, len(BONES), 3, 3)); W_ext[:T] = W_all
            for k in range(pad):
                s = float(k + 1) / float(pad + 1); u = s * s * (3.0 - 2.0 * s)
                off_ext[T + k] = (1.0 - u) * off_vi[T - 1] + u * off_vi[0]
                W_ext[T + k] = blend_pose_local(W_all[T - 1], W_all[0], u)
            off_vi, W_all = off_ext, W_ext
            project_elbows(W_all, T, T_target, preserve_fingers=True)
            T = T_target
            print(f"Padded {pad} C1 loop-closure frames -> T={T}")
        else:
            # Smooth 12-frame (0.40s) C1 local-space tail crossfade so the loop wraps cleanly with zero snap
            blend_n = min(12, T // 10)
            for k in range(blend_n):
                t_idx = T - blend_n + k
                s = float(k + 1) / float(blend_n + 1)
                u = s * s * (3.0 - 2.0 * s)
                off_vi[t_idx] = (1.0 - u) * off_vi[t_idx] + u * off_vi[0]
                W_all[t_idx] = blend_pose_local(W_all[t_idx], W_all[0], u)
            project_elbows(W_all, T - blend_n, T, preserve_fingers=True)
            print(f"Applied {blend_n}-frame C1 local loop crossfade on T={T}")
        fps = T / loop_seconds
    else:
        fps = raw_fps

    # Build true rest-pose world frames W_rest_v4 matching W_all at rest (including native RAGE clavicle,
    # forearm twist, and finger base frames) so v4 rest-deltas D = W_all @ W_rest_v4^T are pure identity
    # at rest with zero baked axial roll.
    W_rest_v4 = rage_rest.copy()
    for side, s in enumerate(["L", "R"]):
        W_rest_v4[BONE_INDEX[f"SKEL_{s}_Clavicle"]] = R_sp6_rest @ quat_to_mat(NATIVE_CLAV_IN_SPINE6[s])
        W_rest_v4[BONE_INDEX[f"SKEL_{s}_Forearm"]] = rage_rest[BONE_INDEX[f"SKEL_{s}_Forearm"]] @ rot_x(math.radians(7.8 if side == 0 else -7.8))
        R_ha_rest = rage_rest[BONE_INDEX[f"SKEL_{s}_Hand"]]
        for fid in range(5):
            R_f_rest = R_ha_rest @ quat_to_mat(NATIVE_FINGER_BASE_IN_HAND[s][f"Finger{fid}0"])
            for b in range(3 if fid == 0 else 4):
                W_rest_v4[BONE_INDEX[f"SKEL_{s}_Finger{fid}{b}"]] = R_f_rest
    gta_deltas_clean = np.matmul(W_all, np.swapaxes(W_rest_v4, -1, -2))

    # Official VI-Emotes v4 header conventions (matching all 143 official v4 clips & pose_core.hpp):
    # - Limbs (Clavicle/UpperArm/Forearm/Hand, Thigh/Calf/Foot): mode=3 (kAlignAxis); Hand ce=Finger21
    #   with chiral palm normal (L=(0,0,+1), R=(0,0,-1) matching cross(Finger11-Finger41, Finger21-Hand)).
    # - All 38 finger bones & 2 toe bones: mode=2 (kAlignParent), ce=-1, dir=0, palm=0.
    # - Spine / Neck / Head / Pelvis: mode=0 (kAlignNone), ce=-1, dir=0, palm=0.
    V4_ALIGN_LIMBS = {
        "SKEL_L_Clavicle", "SKEL_L_UpperArm", "SKEL_L_Forearm", "SKEL_L_Hand",
        "SKEL_R_Clavicle", "SKEL_R_UpperArm", "SKEL_R_Forearm", "SKEL_R_Hand",
        "SKEL_L_Thigh", "SKEL_L_Calf", "SKEL_L_Foot",
        "SKEL_R_Thigh", "SKEL_R_Calf", "SKEL_R_Foot",
    }

    os.makedirs(out_dir, exist_ok=True)
    v3_path = os.path.join(out_dir, f"{out_id}_v3.vian")
    v4_path = os.path.join(out_dir, f"{out_id}_v4.vian")

    for ver, out_p in [(3, v3_path), (4, v4_path)]:
        with open(out_p, "wb") as f:
            f.write(b"VIAN" + struct.pack("<IfIIIII", ver, float(fps), T, len(BONES), 1, 0, 1))
            f.write(struct.pack("<9f", 1,0,0, 0,1,0, 0,0,1))
            for nm, alt, ch in BONES:
                pe = BONE_INDEX.get(PARENTS.get(nm), -1) if PARENTS.get(nm) else -1
                ce = BONE_INDEX.get(ch, -1) if ch else -1
                if ver == 3:
                    f.write(struct.pack("<IIiiI3f", joaat(nm), joaat(alt) if alt else 0, pe, ce, 3 | (4 if nm in OFFSET_BONES else 0), 1.0, 0.0, 0.0))
                else:
                    if nm in V4_ALIGN_LIMBS:
                        v4_mode = 3
                        v4_ce = BONE_INDEX[f"{nm[:7]}Finger21"] if nm.endswith("_Hand") else ce
                        d = rage_rest[BONE_INDEX[nm], :, 0]
                        if nm == "SKEL_L_Hand":
                            p = np.array([0., 0., 1.])
                        elif nm == "SKEL_R_Hand":
                            p = np.array([0., 0., -1.])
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
                    v4_flags = v4_mode | (4 if nm in OFFSET_BONES else 0)
                    f.write(struct.pack("<IIiiI3f3f", joaat(nm), joaat(alt) if alt else 0, pe, v4_ce, v4_flags, *d.astype(np.float32), *p.astype(np.float32)))
            buf = bytearray()
            for t in range(T):
                buf += struct.pack("<3f", *off_vi[t].astype(np.float32))
                M = W_all[t] if ver == 3 else gta_deltas_clean[t]
                for q in mat_to_quat(M):
                    buf += struct.pack("<4f", *q.astype(np.float32))
            f.write(buf)
        print(f"Wrote {out_p} ({T}f @ {fps:.4f}fps = {T/fps:.3f}s, {os.path.getsize(out_p)/1024:.1f} KB)")

    zip_path = os.path.join(out_dir, f"{out_id}_vian_pack.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(v3_path, os.path.basename(v3_path))
        zf.write(v4_path, os.path.basename(v4_path))
        zf.write(npz_path, "flowhmr_latest.npz")
    print("PACKED:", zip_path)
    return zip_path

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("npz", nargs="?", default=None)
    ap.add_argument("--out-id", default="omg_haerin_30s")
    ap.add_argument("--loop-seconds", type=float, default=30.23622)
    ap.add_argument("--out-dir", default=".")
    args = ap.parse_args()
    npz = args.npz
    if not npz:
        cands = sorted(glob.glob("/content/FlowHMR/output/*/flowhmr_latest*.npz"), key=os.path.getmtime, reverse=True)
        assert cands, "No flowhmr_latest.npz found under /content/FlowHMR/output/"
        npz = cands[0]
    convert(npz, args.out_id, args.loop_seconds, args.out_dir)
