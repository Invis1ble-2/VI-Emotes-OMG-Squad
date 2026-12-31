import gc
import os
import shutil
import sys
import time
import zipfile
import numpy as np
import torch

os.environ.setdefault("FLOWHMR_ATTENTION_BACKEND", "query_batched")
REPO_ROOT = "/content/FlowHMR"
VIDEO = "/content/omg_chorus1_42s.mp4"
OUT_ROOT = os.path.join(REPO_ROOT, "output")
PACK_DIR = "/content/omg_squad_out"
PACK_ZIP = "/content/omg_c1_squad5_flowhmr_pack.zip"
TRACKS_NPZ = "/content/squad_tracks.npz"

os.chdir(REPO_ROOT)
sys.path.insert(0, REPO_ROOT)

# Adaptive VRAM settings (A100/G4 -> chunk 32, L4/T4 -> chunk 16)
vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
SAM_CHUNK = 32 if vram_gb >= 32 else 16
print(f"GPU: {torch.cuda.get_device_name(0)} ({vram_gb:.1f} GB) -> sam_chunk_size={SAM_CHUNK}")

tracks = np.load(TRACKS_NPZ, allow_pickle=True)
names = [str(x) for x in tracks["names"]]
stem = os.path.splitext(os.path.basename(VIDEO))[0]
os.makedirs(PACK_DIR, exist_ok=True)

from flowhmr.pipeline.v2m_inference import V2MInferenceEngine

CKPT = os.path.join(REPO_ROOT, "checkpoints", "flowhmr_latest", "flowhmr_latest.ckpt")
CFG  = os.path.join(REPO_ROOT, "checkpoints", "flowhmr_latest", "config.yml")
if not os.path.exists(CFG):
    CFG = os.path.join(REPO_ROOT, "configs", "base", "model_basic05B.yml")

print("\n=== Loading FlowHMR + SAM-3D-Body + RGBMocap Engine ONCE ===")
t_load = time.time()
engine = V2MInferenceEngine.build(
    ckpt=CKPT,
    model_cfg_path=CFG,
    device="cuda:0",
    postprocess=True,
    detector_backend="yolo26m",
)
print(f"Engine ready in {time.time() - t_load:.1f}s")

shared_30fps = None
for k, name in enumerate(names):
    final_dst  = os.path.join(PACK_DIR, f"M{k}_{name}_flowhmr.npz")
    origin_dst = os.path.join(PACK_DIR, f"M{k}_{name}_origin.npz")
    if os.path.exists(final_dst):
        print(f"\n[{k+1}/{len(names)}] M{k}_{name}: already done -> {final_dst} (skipping)")
        continue

    out_name = f"squad_{stem}_m{k}_{name}"
    sub_dir = os.path.join(OUT_ROOT, out_name)
    bbox_p = os.path.join(sub_dir, f"{stem}_bbox.npz")
    assert os.path.exists(bbox_p), f"Missing SAM2 bbox for M{k}_{name}: {bbox_p}"

    # Reuse the first transcoded 30fps mp4 across members to avoid redundant ffmpeg passes
    member_30fps = os.path.join(sub_dir, f"{stem}_30fps.mp4")
    if shared_30fps and os.path.exists(shared_30fps) and not os.path.exists(member_30fps):
        try:
            os.symlink(shared_30fps, member_30fps)
        except OSError:
            shutil.copy2(shared_30fps, member_30fps)

    print(f"\n{'='*65}\n[{k+1}/{len(names)}] Running FlowHMR for M{k}_{name} (--static_camera --postprocess)\n{'='*65}", flush=True)
    t0 = time.time()
    engine.process_video(
        VIDEO,
        OUT_ROOT,
        seed=0,
        cfg_scale=1.0,
        output_name=out_name,
        static_camera=True,
        camera_backend="static",
        sam_chunk_size=SAM_CHUNK,
    )
    if shared_30fps is None and os.path.exists(member_30fps):
        shared_30fps = member_30fps

    gen_post = os.path.join(sub_dir, f"{stem}_seed0.npz")
    gen_orig = os.path.join(sub_dir, f"{stem}_seed0_origin.npz")
    assert os.path.exists(gen_post), f"Missing postprocessed output: {gen_post}"
    shutil.copy2(gen_post, final_dst)
    if os.path.exists(gen_orig):
        shutil.copy2(gen_orig, origin_dst)

    d = np.load(final_dst, allow_pickle=True)
    print(f"  OK M{k}_{name} in {time.time() - t0:.1f}s | poses={d['poses'].shape}, trans={d['trans'].shape}, NaNs={np.isnan(d['poses']).sum()}", flush=True)
    del d
    gc.collect()
    torch.cuda.empty_cache()

# Pack all 5 postprocessed + origin NPZs + unified SAM2 stage tracks + QA contact sheet
with zipfile.ZipFile(PACK_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.write(TRACKS_NPZ, "squad_tracks.npz")
    for extra in ["/content/sam2_squad_check.jpg", "/content/sam2_squad_alerts.jpg"]:
        if os.path.exists(extra):
            zf.write(extra, os.path.basename(extra))
    for k, name in enumerate(names):
        p_post = os.path.join(PACK_DIR, f"M{k}_{name}_flowhmr.npz")
        p_orig = os.path.join(PACK_DIR, f"M{k}_{name}_origin.npz")
        zf.write(p_post, os.path.basename(p_post))
        if os.path.exists(p_orig):
            zf.write(p_orig, os.path.basename(p_orig))

print(f"\nALL 5 MEMBERS DONE! Packed -> {PACK_ZIP} ({os.path.getsize(PACK_ZIP)/1e6:.2f} MB)")
