"""
超采样绘制 512x512 -> 多尺寸 (256/128/64/48/32/16) 极光圣诞树专属桌面图标 (.ico)
"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def make_aurora_christmas_icon(out_ico_path: Path, out_png_path: Path):
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. 圆角深邃极光夜空底板
    margin = 20
    radius = 112
    bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg_d = ImageDraw.Draw(bg)
    for y in range(margin, S - margin):
        t = (y - margin) / (S - 2 * margin)
        r = int(5 + 16 * (1 - t))
        g = int(14 + 38 * math.sin(t * math.pi))
        b = int(38 + 64 * t)
        bg_d.line([(margin, y), (S - margin, y)], fill=(r, g, b, 255))

    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([margin, margin, S - margin, S - margin], radius=radius, fill=255)
    img.paste(bg, (0, 0), mask)

    # 2. 柔美翡翠青与星云紫北极光丝带光晕
    aurora = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ad = ImageDraw.Draw(aurora)
    for k in range(3):
        pts = []
        for x in range(40, S - 40, 8):
            nx = x / S
            wy = int(135 + k * 34 + 38 * math.sin(nx * 5.8 + k * 1.3))
            pts.append((x, wy))
        col = (34, 245, 208, 125) if k != 2 else (168, 85, 247, 110)
        ad.line(pts, fill=col, width=34 - k * 6)
    aurora = aurora.filter(ImageFilter.GaussianBlur(18))
    img = Image.alpha_composite(img, aurora)

    # 底部圆润雪坡与玻璃金青描边外框
    snow_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sd = ImageDraw.Draw(snow_layer)
    sd.ellipse([36, 378, S - 36, 520], fill=(232, 246, 255, 245))
    img.paste(Image.alpha_composite(img, snow_layer), (0, 0), mask)

    border_d = ImageDraw.Draw(img)
    border_d.rounded_rectangle(
        [margin + 2, margin + 2, S - margin - 2, S - margin - 2],
        radius=radius,
        outline=(86, 245, 222, 195),
        width=6,
    )

    # 3. 四层丰满翠绿覆雪圣诞树主体
    cx = S // 2
    border_d.rounded_rectangle([cx - 24, 368, cx + 24, 426], radius=8, fill=(115, 62, 32, 255))

    tiers = [
        (380, 172, 245),
        (316, 142, 195),
        (252, 108, 148),
        (192, 74, 104),
    ]
    for bot_y, half_w, top_y in tiers:
        poly = [(cx, top_y - 16), (cx - half_w, bot_y), (cx + half_w, bot_y)]
        border_d.polygon(poly, fill=(16, 128, 76, 255))
        # 高光侧枝层次
        inner = [(cx, top_y - 8), (cx - int(half_w * 0.78), bot_y - 8), (cx + int(half_w * 0.55), bot_y - 8)]
        border_d.polygon(inner, fill=(26, 162, 96, 255))

    # 4. 螺旋流金丝带与璀璨红金宝球
    for rib_y0, rib_y1, x0, x1 in [
        (198, 242, cx - 42, cx + 68),
        (256, 308, cx - 86, cx + 104),
        (322, 374, cx - 128, cx + 142),
    ]:
        border_d.line([(x0, rib_y0), (x1, rib_y1)], fill=(255, 214, 92, 245), width=14)

    ornaments = [
        (cx - 56, 286, 13, (238, 42, 68, 255)),
        (cx + 46, 266, 12, (255, 215, 78, 255)),
        (cx - 92, 352, 15, (255, 215, 78, 255)),
        (cx + 88, 344, 15, (238, 42, 68, 255)),
        (cx - 12, 332, 13, (245, 250, 255, 255)),
        (cx + 22, 218, 11, (238, 42, 68, 255)),
        (cx - 32, 232, 11, (56, 225, 248, 255)),
    ]
    for ox, oy, orad, ocol in ornaments:
        border_d.ellipse([ox - orad, oy - orad, ox + orad, oy + orad], fill=ocol)
        border_d.ellipse([ox - orad // 2, oy - orad // 2, ox, oy], fill=(255, 255, 255, 190))

    # 5. 树顶璀璨发光双五角星 + 两侧清晰六角雪花
    star_glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sgd = ImageDraw.Draw(star_glow)
    sgd.ellipse([cx - 52, 54, cx + 52, 158], fill=(255, 224, 110, 180))
    star_glow = star_glow.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img, star_glow)
    border_d = ImageDraw.Draw(img)

    star_pts = []
    sy_c = 106
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        r_s = 44 if k % 2 == 0 else 18
        star_pts.append((cx + r_s * math.cos(ang), sy_c + r_s * math.sin(ang)))
    border_d.polygon(star_pts, fill=(255, 236, 140, 255), outline=(255, 255, 255, 255))

    # 绘制两朵精致六角冰晶雪花点缀夜空
    for fx, fy, fr in [(106, 132, 22), (408, 146, 20)]:
        for arm in range(6):
            a = arm * math.pi / 3
            ex, ey = fx + fr * math.cos(a), fy + fr * math.sin(a)
            border_d.line([(fx, fy), (ex, ey)], fill=(235, 250, 255, 240), width=4)

    out_png_path.parent.mkdir(parents=True, exist_ok=True)
    img_256 = img.resize((256, 256), Image.Resampling.LANCZOS)
    img_256.save(out_png_path, format="PNG")
    img.save(
        out_ico_path,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    print(f"ICON_CREATED: {out_ico_path}")


if __name__ == "__main__":
    root = Path(r"d:\antigravitywork\christmas-aurora-3d")
    make_aurora_christmas_icon(root / "aurora_christmas.ico", root / "web" / "favicon.png")
    make_aurora_christmas_icon(root / "web" / "favicon.ico", root / "web" / "favicon.png")
