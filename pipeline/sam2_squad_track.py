import glob
import os
import shutil
import sys
import time
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from ultralytics.models.sam import SAM2VideoPredictor

sys.path.insert(0, "/content/FlowHMR")

VIDEO = "/content/omg_chorus1_42s.mp4"
OUT_ROOT = "/content/FlowHMR/output"
TRACKS_NPZ = "/content/squad_tracks.npz"

# Verified Frame-0 anchors on omg_chorus1_42s.mp4 (t=42.31s..76.33s: 2-bar intro + 16-bar Chorus 1, 1020 frames)
MEMBERS = [
    {"id": 0, "name": "Haerin",   "box": [865, 345, 1035, 882],  "color": (0, 60, 255)},    # Center: Red hoodie + pink beanie
    {"id": 1, "name": "Minji",    "box": [725, 380, 900, 820],   "color": (255, 140, 0)},   # Mid-left: Cream hoodie + dark grey pants
    {"id": 2, "name": "Hanni",    "box": [542, 362, 775, 878],   "color": (0, 230, 0)},     # Far-left: White top + blue pants
    {"id": 3, "name": "Danielle", "box": [1175, 315, 1395, 885], "color": (255, 0, 220)},   # Far-right: Camel top + black pants
    {"id": 4, "name": "Hyein",    "box": [1015, 368, 1172, 822], "color": (0, 220, 255)},   # Mid-right: White hoodie + brown pants
]

# Optional: if any specific member fails on a crossing, list member IDs here to re-track individually
# with a tight single-object pass, e.g. SINGLE_PASS_IDS = [1]
SINGLE_PASS_IDS = []

assert os.path.exists(VIDEO), f"Missing {VIDEO}! Please upload omg_chorus1_42s.mp4 to /content/omg_chorus1_42s.mp4"
cap = cv2.VideoCapture(VIDEO)
W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
N = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
FPS = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
cap.release()
print(f"Video: {VIDEO} ({W}x{H}, {FPS:.3f}fps, {N} frames)")
assert N >= 1000, f"Expected 1020 frames for omg_chorus1_42s.mp4, got {N}!"

K = len(MEMBERS)
raw_boxes = np.full((K, N, 4), np.nan, dtype=np.float32)
foot_uv   = np.full((K, N, 2), np.nan, dtype=np.float32)
areas     = np.zeros((K, N), dtype=np.float32)
color_sim = np.full((K, N), np.nan, dtype=np.float32)

def compute_hsv_hist(frame_bgr, mask_bool):
    ys, xs = np.where(mask_bool)
    if len(ys) < 40:
        return None
    y_min, y_max = ys.min(), ys.max()
    # Focus on torso + pants (15%..85% of height) to capture distinct outfit colors cleanly
    y_lo = y_min + 0.15 * (y_max - y_min)
    y_hi = y_min + 0.85 * (y_max - y_min)
    sel = (ys >= y_lo) & (ys <= y_hi)
    if sel.sum() < 30:
        sel = np.ones_like(ys, dtype=bool)
    pix = frame_bgr[ys[sel], xs[sel]].reshape(-1, 1, 3)
    hsv = cv2.cvtColor(pix, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    hist, _ = np.histogramdd(
        hsv[:, :2].astype(np.float32),
        bins=(16, 8),
        range=((0, 180), (0, 256)),
    )
    hist = hist.astype(np.float32).ravel()
    s = float(hist.sum())
    return hist / s if s > 1e-6 else None

def hist_cosine(h1, h2):
    if h1 is None or h2 is None:
        return np.nan
    d = float(np.linalg.norm(h1) * np.linalg.norm(h2))
    return float(np.dot(h1, h2) / d) if d > 1e-8 else np.nan

def mask_to_stats(mask_u8, frame_bgr):
    """Extract (box_xyxy, foot_uv, area, hsv_hist) from a binary mask at full (H, W) resolution."""
    if mask_u8.shape[0] != H or mask_u8.shape[1] != W:
        mask_u8 = cv2.resize(mask_u8.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
    mb = mask_u8 > 0
    area = int(mb.sum())
    if area < 250:
        return None
    ys, xs = np.where(mb)
    x1, x2 = float(xs.min()), float(xs.max())
    y1, y2 = float(ys.min()), float(ys.max())
    if (x2 - x1) < 18 or (y2 - y1) < 40:
        return None
    # Foot contact anchor: bottom 6% of mask pixels -> robust median X + 98th percentile Y
    y_cut = y2 - max(8.0, 0.06 * (y2 - y1))
    bot = ys >= y_cut
    fu = float(np.median(xs[bot])) if bot.any() else 0.5 * (x1 + x2)
    fv = float(np.percentile(ys, 98.5))
    hist = compute_hsv_hist(frame_bgr, mb)
    return np.array([x1, y1, x2, y2], dtype=np.float32), np.array([fu, fv], dtype=np.float32), float(area), hist

def run_multi_sam2():
    print("\n=== Running SAM 2.1 Large Multi-Object Video Tracking (5 members simultaneously) ===")
    t0 = time.time()
    predictor = SAM2VideoPredictor(overrides=dict(
        model="sam2.1_l.pt",
        conf=0.25,
        task="segment",
        mode="predict",
        save=False,
        verbose=False,
        device="cuda:0",
    ))
    init_boxes = [m["box"] for m in MEMBERS]
    ref_hists = [None] * K
    prev_centers = np.array([[(b[0] + b[2]) * 0.5, (b[1] + b[3]) * 0.5] for b in init_boxes], dtype=np.float32)

    cap_r = cv2.VideoCapture(VIDEO)
    stream = predictor(source=VIDEO, bboxes=init_boxes, stream=True)
    for fi, r in enumerate(stream):
        if fi >= N:
            break
        ok, bgr = cap_r.read()
        if not ok:
            break
        if r.masks is None or r.masks.data is None or len(r.masks.data) == 0:
            continue

        mdata = r.masks.data.detach().cpu().numpy()  # (M, mh, mw)
        M = mdata.shape[0]
        box_ids = None
        if r.boxes is not None and getattr(r.boxes, "id", None) is not None:
            box_ids = [int(x) for x in r.boxes.id.detach().cpu().numpy().tolist()]

        assigned = {}
        if box_ids is not None and len(box_ids) == M and all(0 <= tid < K for tid in box_ids):
            for j, tid in enumerate(box_ids):
                st = mask_to_stats(mdata[j] > 0.5, bgr)
                if st is not None:
                    assigned[tid] = st
        elif M == K:
            for k in range(K):
                st = mask_to_stats(mdata[k] > 0.5, bgr)
                if st is not None:
                    assigned[k] = st
        else:
            # Safe Hungarian fallback if Ultralytics dropped an occluded empty mask
            cands = []
            for j in range(M):
                st = mask_to_stats(mdata[j] > 0.5, bgr)
                if st is not None:
                    cands.append(st)
            if len(cands) > 0:
                cost = np.full((K, len(cands)), 1e3, dtype=np.float32)
                for k in range(K):
                    for j, (bx, fuv, ar, hst) in enumerate(cands):
                        c2d = np.array([(bx[0] + bx[2]) * 0.5, (bx[1] + bx[3]) * 0.5], dtype=np.float32)
                        d_pos = float(np.linalg.norm(c2d - prev_centers[k])) / 220.0
                        cs = hist_cosine(ref_hists[k], hst)
                        d_col = (1.0 - cs) if np.isfinite(cs) else 0.5
                        cost[k, j] = d_pos + 1.2 * d_col
                ri, ci = linear_sum_assignment(cost)
                for k, j in zip(ri, ci):
                    if cost[k, j] < 2.2:
                        assigned[k] = cands[j]

        for k, (bx, fuv, ar, hst) in assigned.items():
            raw_boxes[k, fi] = bx
            foot_uv[k, fi] = fuv
            areas[k, fi] = ar
            prev_centers[k] = [(bx[0] + bx[2]) * 0.5, (bx[1] + bx[3]) * 0.5]
            if fi == 0 or ref_hists[k] is None:
                ref_hists[k] = hst
                color_sim[k, fi] = 1.0
            else:
                color_sim[k, fi] = hist_cosine(ref_hists[k], hst)

        if (fi + 1) % 150 == 0 or fi + 1 == N:
            print(f"  [SAM2 multi] {fi + 1:3d}/{N} frames ({time.time() - t0:.1f}s)", flush=True)
    cap_r.release()

def run_single_override(member_id):
    m = MEMBERS[member_id]
    print(f"\n=== Single-object SAM 2.1 re-track for M{member_id}_{m['name']} ===")
    predictor = SAM2VideoPredictor(overrides=dict(
        model="sam2.1_l.pt", conf=0.25, task="segment", mode="predict",
        save=False, verbose=False, device="cuda:0",
    ))
    raw_boxes[member_id] = np.nan
    foot_uv[member_id] = np.nan
    areas[member_id] = 0.0
    color_sim[member_id] = np.nan
    ref_hist = None
    cap_r = cv2.VideoCapture(VIDEO)
    for fi, r in enumerate(predictor(source=VIDEO, bboxes=m["box"], stream=True)):
        if fi >= N:
            break
        ok, bgr = cap_r.read()
        if not ok:
            break
        if r.masks is not None and r.masks.data is not None and len(r.masks.data) > 0:
            st = mask_to_stats(r.masks.data[0].detach().cpu().numpy() > 0.5, bgr)
            if st is not None:
                bx, fuv, ar, hst = st
                raw_boxes[member_id, fi] = bx
                foot_uv[member_id, fi] = fuv
                areas[member_id, fi] = ar
                if ref_hist is None:
                    ref_hist = hst
                    color_sim[member_id, fi] = 1.0
                else:
                    color_sim[member_id, fi] = hist_cosine(ref_hist, hst)
    cap_r.release()

run_multi_sam2()
for mid in SINGLE_PASS_IDS:
    run_single_override(mid)

# Interpolate any brief occluded frames + 4% safe padding for FlowHMR SAM-3D-Body
interp_boxes = np.zeros_like(raw_boxes)
interp_foot  = np.zeros_like(foot_uv)
valid_masks  = np.zeros((K, N), dtype=bool)
idx = np.arange(N)

alert_frames = []
print("\n=== 5-Member Tracking & Outfit Re-ID QA Report ===")
for k, m in enumerate(MEMBERS):
    valid = np.isfinite(raw_boxes[k, :, 0])
    valid_masks[k] = valid
    n_ok = int(valid.sum())
    assert n_ok > N * 0.5, f"M{k}_{m['name']} tracked too few frames ({n_ok}/{N})!"
    for c in range(4):
        interp_boxes[k, :, c] = np.interp(idx, idx[valid], raw_boxes[k, valid, c])
    for c in range(2):
        interp_foot[k, :, c] = np.interp(idx, idx[valid], foot_uv[k, valid, c])

    # Smooth 4% padding for FlowHMR
    bw = interp_boxes[k, :, 2] - interp_boxes[k, :, 0]
    bh = interp_boxes[k, :, 3] - interp_boxes[k, :, 1]
    interp_boxes[k, :, 0] = np.clip(interp_boxes[k, :, 0] - 0.04 * bw, 0, W - 1)
    interp_boxes[k, :, 1] = np.clip(interp_boxes[k, :, 1] - 0.04 * bh, 0, H - 1)
    interp_boxes[k, :, 2] = np.clip(interp_boxes[k, :, 2] + 0.04 * bw, 0, W - 1)
    interp_boxes[k, :, 3] = np.clip(interp_boxes[k, :, 3] + 0.04 * bh, 0, H - 1)

    centers = np.column_stack([
        0.5 * (interp_boxes[k, :, 0] + interp_boxes[k, :, 2]),
        0.5 * (interp_boxes[k, :, 1] + interp_boxes[k, :, 3]),
    ])
    jumps = np.linalg.norm(np.diff(centers, axis=0), axis=1)
    max_jump_f = int(np.argmax(jumps)) + 1
    max_jump = float(jumps[max_jump_f - 1])
    sims = color_sim[k, valid]
    med_sim = float(np.nanmedian(sims))
    p05_sim = float(np.nanpercentile(sims, 5))
    min_sim_f = int(np.where(valid)[0][np.nanargmin(sims)])
    min_sim = float(np.nanmin(sims))

    flag = ""
    if max_jump > 110.0:
        flag += f" [JUMP@{max_jump_f}({max_jump_f/FPS:.1f}s)={max_jump:.0f}px]"
        alert_frames.append((max_jump_f, f"M{k}_{m['name']} jump {max_jump:.0f}px"))
    if min_sim < 0.45:
        flag += f" [LOW_COLOR_SIM@{min_sim_f}({min_sim_f/FPS:.1f}s)={min_sim:.2f}]"
        alert_frames.append((min_sim_f, f"M{k}_{m['name']} sim={min_sim:.2f}"))
    print(f"  M{k}_{m['name']:8s}: {n_ok:3d}/{N} ({100*n_ok/N:5.1f}%) | max_step={max_jump:5.1f}px | color_sim med={med_sim:.2f} p05={p05_sim:.2f} min={min_sim:.2f}{flag}")

# Save unified squad tracks (for local shared-stage choreography solver!)
np.savez_compressed(
    TRACKS_NPZ,
    names=np.array([m["name"] for m in MEMBERS]),
    boxes=interp_boxes.astype(np.float32),
    raw_boxes=raw_boxes.astype(np.float32),
    foot_uv=interp_foot.astype(np.float32),
    areas=areas.astype(np.float32),
    valid=valid_masks,
    color_sim=color_sim.astype(np.float32),
    video_wh=np.array([W, H], dtype=np.int32),
    fps=np.float32(FPS),
    num_frames=np.int32(N),
)
print(f"\nSaved unified 5-member tracks: {TRACKS_NPZ}")

# Write each member's FlowHMR bbox cache directly into its isolated output folder
stem = os.path.splitext(os.path.basename(VIDEO))[0]
for k, m in enumerate(MEMBERS):
    out_name = f"squad_{stem}_m{k}_{m['name']}"
    sub_dir = os.path.join(OUT_ROOT, out_name)
    os.makedirs(sub_dir, exist_ok=True)
    for old in glob.glob(os.path.join(sub_dir, "*_sam*.pt")) + glob.glob(os.path.join(sub_dir, "*_camera*.npz")):
        os.remove(old)
    bbox_path = os.path.join(sub_dir, f"{stem}_bbox.npz")
    np.savez(
        bbox_path,
        bbox=interp_boxes[k].astype(np.float32),
        start_end=np.array([0, N - 1], dtype=np.int64),
        detector_backend="yolo26m",
    )
    print(f"  FlowHMR bbox ready -> {bbox_path}")

# Generate 16-frame (4x4) 5-color visual verification sheet across 0s..30s
check_secs = np.linspace(0.0, (N - 1) / FPS, 16)
tiles = []
cap_v = cv2.VideoCapture(VIDEO)
for sec in check_secs:
    f = min(int(round(sec * FPS)), N - 1)
    cap_v.set(cv2.CAP_PROP_POS_FRAMES, f)
    ok, im = cap_v.read()
    if not ok:
        continue
    for k, m in enumerate(MEMBERS):
        col = m["color"]
        x1, y1, x2, y2 = interp_boxes[k, f].astype(int)
        fu, fv = interp_foot[k, f].astype(int)
        cv2.rectangle(im, (x1, y1), (x2, y2), col, 5)
        cv2.circle(im, (fu, fv), 9, (255, 255, 255), -1)
        cv2.circle(im, (fu, fv), 6, col, -1)
        cv2.putText(im, f"M{k}:{m['name'][:3]}", (x1 + 4, max(35, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 5)
        cv2.putText(im, f"M{k}:{m['name'][:3]}", (x1 + 4, max(35, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2)
    crop = cv2.resize(im[180:1010, 120:1800], (480, 237))
    cv2.putText(crop, f"t={sec:4.1f}s (f={f})", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 4)
    cv2.putText(crop, f"t={sec:4.1f}s (f={f})", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 255), 2)
    tiles.append(crop)
cap_v.release()

grid = np.vstack([np.hstack(tiles[r * 4:(r + 1) * 4]) for r in range(4)])
cv2.imwrite("/content/sam2_squad_check.jpg", grid, [cv2.IMWRITE_JPEG_QUALITY, 90])
print("Saved 16-frame 5-member verification grid: /content/sam2_squad_check.jpg")

if alert_frames:
    # Deduplicate alert frames within 15 frames and save zoomed inspection strip
    dedup = []
    for f, msg in sorted(alert_frames):
        if not dedup or abs(f - dedup[-1][0]) > 15:
            dedup.append((f, msg))
    dedup = dedup[:8]
    atiles = []
    cap_a = cv2.VideoCapture(VIDEO)
    for f, msg in dedup:
        cap_a.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, im = cap_a.read()
        if not ok:
            continue
        for k, m in enumerate(MEMBERS):
            col = m["color"]
            x1, y1, x2, y2 = interp_boxes[k, f].astype(int)
            cv2.rectangle(im, (x1, y1), (x2, y2), col, 5)
            cv2.putText(im, f"M{k}", (x1 + 4, max(35, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 1.0, col, 3)
        crop = cv2.resize(im[180:1010, 120:1800], (480, 237))
        cv2.putText(crop, f"f={f} ({f/FPS:.1f}s) {msg}", (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (0, 0, 255), 2)
        atiles.append(crop)
    cap_a.release()
    if atiles:
        while len(atiles) % 4 != 0:
            atiles.append(np.zeros_like(atiles[0]))
        agrid = np.vstack([np.hstack(atiles[r * 4:(r + 1) * 4]) for r in range(len(atiles) // 4)])
        cv2.imwrite("/content/sam2_squad_alerts.jpg", agrid, [cv2.IMWRITE_JPEG_QUALITY, 90])
        print(f"WARNING: {len(dedup)} frames flagged for inspection -> /content/sam2_squad_alerts.jpg")
else:
    print("ALL CLEAR: 0 jump/color-swap alerts across all 5 members!")
