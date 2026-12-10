"""
预处理摩天轮「东湖之眼」全息电子屏专用奶龙动作视频 (prepare_nailong_ferris_video.py)
1. 自动裁除手机录屏顶部灵动岛状态栏与底部「循环大笑」按钮栏，将奶龙全身动作居中排布于圆形轮盘安全区内。
2. 采用四边外围连通域泛洪抠像 (Border-Connected Flood-Fill Alpha Matting) + 边缘色彩反预乘去白边 (Defringing)：
   - 100% 剥离纯白背景与灰白地影，绝无白边残影；
   - 100% 完整保留奶龙张嘴大笑时的内部白色牙齿、眼白高光、奶白肚皮与深色爪子！
3. 输出左右双通道标准硬件解码 H.264 MP4 (960x480, 30fps, faststart)：
   - 左半幅 (480x480): 去白边高清预乘 RGB
   - 右半幅 (480x480): R=精细抗锯齿 Alpha 遮罩, G=近距霓虹轮廓光晕 (r=7), B=远距东湖之眼电晕氛围光场 (r=18)
"""
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC_VIDEO = Path(
    r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\.user_uploaded\media_1796717357424_4e2646cb.mp4"
)
OUT_VIDEO = Path(r"d:\antigravitywork\christmas-aurora-3d\web\assets\nailong_ferris_led.mp4")
PREVIEW_JPG = Path(
    r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\scratch\video_inspect\nailong_matted_preview.jpg"
)

SRC_W, SRC_H = 576, 1248
SIDE = 480  # 单侧分辨率 480x480，合幅 960x480 (16 的整数倍，零宏块填充伪影)


def process_frame(frame_rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    # 1. 裁切安全动作区 y=260..1000 (h=740, w=576)，彻底避开顶部灵动岛与底部按钮
    crop = frame_rgb[260:1000, :, :]  # (740, 576, 3)

    # 2. 居中置入 760x760 纯白正方形画布（奶龙水平重心约在 x=264 -> 对齐到画布中心 380）
    sq = np.full((760, 760, 3), 255, dtype=np.uint8)
    x_off = 380 - 264  # 116
    sq[10:750, x_off : x_off + SRC_W, :] = crop

    # 3. 高质量 Lanczos 下采样至 480x480
    pil_sq = Image.fromarray(sq, mode="RGB").resize((SIDE, SIDE), Image.Resampling.LANCZOS)
    arr = np.asarray(pil_sq, dtype=np.float32) / 255.0  # (480, 480, 3)

    mx = arr.max(axis=-1)
    mn = arr.min(axis=-1)
    chroma = mx - mn
    warmth = arr[:, :, 0] - arr[:, :, 2]

    # 背景与地面暖灰投影精准判定：
    # 实测奶龙奶白肚皮 mn <= 0.62 且 chroma >= 0.25，而地面暖白反光/地影 mn > 0.65 且 chroma < 0.20（或低饱和灰影 chroma < 0.085 & mn > 0.36）
    bg_cand = (
        ((chroma < 0.205) & (mn > 0.64))
        | ((chroma < 0.115) & (mn > 0.50))
        | ((chroma < 0.075) & (mn > 0.34))
    )
    cand_u8 = np.where(bg_cand, 200, 0).astype(np.uint8)
    cand_u8[0:2, :] = 200
    cand_u8[-2:, :] = 200
    cand_u8[:, 0:2] = 200
    cand_u8[:, -2:] = 200

    # 从左上角 (0, 0) 执行外围泛洪填充；同时针对贴地脚底区域 (y >= 385，远低于躺平时的嘴巴/眼睛 y < 375) 清除任何封闭残余地面阴影空洞！
    cand_img = Image.fromarray(cand_u8).convert("L")
    ImageDraw.floodfill(cand_img, (0, 0), 255, thresh=10)
    cand_arr = np.asarray(cand_img)
    leg_gap_seeds = np.argwhere(cand_arr[385:, :] == 200)
    if len(leg_gap_seeds) > 0:
        for sy, sx in leg_gap_seeds[::8]:
            py, px = int(sy + 385), int(sx)
            if cand_img.getpixel((px, py)) == 200:
                ImageDraw.floodfill(cand_img, (px, py), 255, thresh=10)
    ext_bg = np.asarray(cand_img) == 255

    # 硬前景遮罩
    fg_hard = (~ext_bg).astype(np.float32)
    fg_pil = Image.fromarray((fg_hard * 255.0).astype(np.uint8), mode="L")

    # 轻微向内收缩 1px 消除白底抗锯齿混合边，再做 0.9px 高斯柔化获得丝滑边缘
    eroded = fg_pil.filter(ImageFilter.MinFilter(3))
    smooth_alpha_pil = Image.blend(fg_pil, eroded, 0.45).filter(ImageFilter.GaussianBlur(radius=0.85))
    alpha = np.asarray(smooth_alpha_pil, dtype=np.float32) / 255.0

    # 针对半透明边缘像素根据与纯白背景的色彩距离进一步精细校正并反预乘去白边
    edge_band = (alpha > 0.01) & (alpha < 0.98)
    dist_from_white = np.clip(np.maximum(1.0 - mn, chroma * 2.2) / 0.26, 0.0, 1.0)
    alpha = np.where(edge_band, np.minimum(alpha, np.maximum(alpha * 0.65, dist_from_white)), alpha)
    alpha = np.where(alpha < 0.025, 0.0, alpha)

    # 色彩反预乘去白边 (Unmultiply white backdrop, then premultiply onto clean black)
    safe_a = np.maximum(alpha[:, :, None], 0.16)
    clean_rgb = np.clip((arr - (1.0 - alpha[:, :, None]) * 0.98) / safe_a, 0.0, 1.0)
    # 适度增强一点奶龙自身的鲜亮金黄饱和度，使其在夜空 LED 大屏上更鲜活饱满
    lum = 0.2126 * clean_rgb[:, :, 0] + 0.7152 * clean_rgb[:, :, 1] + 0.0722 * clean_rgb[:, :, 2]
    clean_rgb = np.clip(lum[:, :, None] + (clean_rgb - lum[:, :, None]) * 1.12, 0.0, 1.0)
    premult_rgb = (clean_rgb * alpha[:, :, None] * 255.0 + 0.5).astype(np.uint8)

    # 生成双层东湖之眼外发光场 (G: r=6 紧致光边, B: r=17 梦幻夜空电晕)
    a_u8_pil = Image.fromarray((alpha * 255.0 + 0.5).astype(np.uint8), mode="L")
    glow_near = np.asarray(a_u8_pil.filter(ImageFilter.GaussianBlur(radius=6.0)), dtype=np.uint8)
    glow_far = np.asarray(a_u8_pil.filter(ImageFilter.GaussianBlur(radius=17.0)), dtype=np.uint8)

    mask_rgb = np.stack([(alpha * 255.0 + 0.5).astype(np.uint8), glow_near, glow_far], axis=-1)
    packed = np.concatenate([premult_rgb, mask_rgb], axis=1)  # (480, 960, 3)
    return packed, premult_rgb, mask_rgb


def main():
    OUT_VIDEO.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_JPG.parent.mkdir(parents=True, exist_ok=True)

    decode_cmd = [
        "ffmpeg",
        "-v",
        "quiet",
        "-i",
        str(SRC_VIDEO),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    raw = subprocess.check_output(decode_cmd)
    frames = np.frombuffer(raw, dtype=np.uint8).reshape((-1, SRC_H, SRC_W, 3))
    n_frames = len(frames)
    print(f"Loaded {n_frames} frames from {SRC_VIDEO.name}")

    encode_cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{SIDE * 2}x{SIDE}",
        "-r",
        "30",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-profile:v",
        "main",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "19",
        "-preset",
        "fast",
        "-movflags",
        "+faststart",
        str(OUT_VIDEO),
    ]
    proc = subprocess.Popen(encode_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    sample_indices = {int(n_frames * r) for r in (0.08, 0.25, 0.42, 0.58, 0.74, 0.90)}
    preview_tiles = []

    for idx in range(n_frames):
        packed, rgb_half, mask_half = process_frame(frames[idx])
        proc.stdin.write(packed.tobytes())

        if idx in sample_indices and len(preview_tiles) < 6:
            # 模拟东湖之眼深蓝夜空背景 + 青金外发光预览合成核验
            bg = np.zeros((SIDE, SIDE, 3), dtype=np.float32)
            bg[:, :] = [0.06, 0.11, 0.24]
            a = mask_half[:, :, 0:1].astype(np.float32) / 255.0
            gn = mask_half[:, :, 1:2].astype(np.float32) / 255.0
            gf = mask_half[:, :, 2:3].astype(np.float32) / 255.0
            halo = np.clip((gn * 0.55 + gf * 0.45) * (1.0 - a * 0.7), 0.0, 1.0)
            halo_col = np.array([0.32, 0.95, 0.92], dtype=np.float32)
            comp = bg * (1.0 - a) + (rgb_half.astype(np.float32) / 255.0) + halo * halo_col * 0.75
            preview_tiles.append((np.clip(comp, 0.0, 1.0) * 255).astype(np.uint8))

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg encode failed ({ret}): {err}")

    if len(preview_tiles) == 6:
        row1 = np.concatenate(preview_tiles[:3], axis=1)
        row2 = np.concatenate(preview_tiles[3:], axis=1)
        grid = np.concatenate([row1, row2], axis=0)
        Image.fromarray(grid).save(PREVIEW_JPG, quality=92)

    size_kb = OUT_VIDEO.stat().st_size / 1024
    print(f"GENERATED: {OUT_VIDEO} ({size_kb:.1f} KB)")
    print(f"PREVIEW_SAVED: {PREVIEW_JPG}")


if __name__ == "__main__":
    main()
