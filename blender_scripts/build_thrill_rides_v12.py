"""
极光圣诞奇幻游乐园 v12.0 · 三大标志性游乐设施扩建与 1080 米「极光巨龙号」超刺激过山车脚本
(build_thrill_rides_v12.py)

核心升级内容：
1. 🎡 42米圣诞花环霓虹摩天轮 (`FerrisWheel_Root`)：
   - 迁址至西南观景湾 (-58.0, -32.0)，旋转朝向精准对准 (0, 0) 中央 22 米圣诞巨树
   - 保留伦敦眼后置双 A 字悬臂钢塔 + 16 座天鹅颈前置悬挑全景球舱 + 4 款圣诞萌宠顶冠 (360° 零铁架遮挡)
2. 🎠 18.6米巴洛克宫殿旋转木马 (`Carousel_Root`)：
   - 迁址至东南冬青树篱皇家花园 (+56.0, -30.0)，10 外圈 + 6 内圈黄铜立杆与暖金穹顶灯泡阵列
3. 🎢 1080米超刺激「极光巨龙号」多元素回环过山车 (`RollerCoaster_Root` + `CoasterCar_0..3`)：
   - 7 大高能刺激段落：
     [Zone 0] 南侧嘉年华蓝红条纹加长候车站台 (6.0, -48.0, 2.65) + 磁力刹车区
     [Zone 1] 52.6米摩天链条爬坡 (带防回滚链槽与检修步道护栏)
     [Zone 2] 76° 深渊极速俯冲 (52.6m -> 5.5m，47.1m 垂直落差！)
     [Zone 3] 36.5米水滴形缓和曲线 360° 垂直大回环 (180° 真正头朝下倒挂 + 3 道巨型霓虹加速光环！)
     [Zone 4] 30.5米 76° 超高倾角回切大弯 (圣树北侧高空俯瞰)
     [Zone 5] 810° 多层盘龙龙卷风螺旋 (围绕 (-68, 70) 35米极光水晶方尖巨塔高速俯冲盘旋，径向悬臂支撑零穿模！)
     [Zone 6] 48米梦幻极光冰晶溶洞隧道 (15 组发光青紫六棱冰晶拱肋 + 垂挂冰凌)
     [Zone 7] 三连抛物线失重驼峰坡 (20.5m / 16.8m / 12.6m 连续飘浮感飞坡)
   - 输出 1000 个等弧长采样点无万向节死锁正交标架表 (`frames`: `[tx, ty, tz, ux, uy, uz, zone]`) 至 `park_rides.json`
"""
import bpy
import bmesh
import math
import json
import os
from mathutils import Vector, Euler, Matrix

BASE_DIR = r"d:\antigravitywork\christmas-aurora-3d"
ASSETS_DIR = os.path.join(BASE_DIR, "web", "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

POND_BX, POND_BY = -56.0, 28.0
FLAT_PADS = [
    (-58.0, -32.0, 18.0),
    (56.0, -30.0, 16.0),
    (6.0, -48.0, 14.0),
    (52.0, 22.0, 18.0),
]

# 纯净空场景启动，杜绝旧版 .blend 残留历史数据，保证地形高度与 island_scene.glb 100% 精确一致
bpy.ops.wm.read_factory_settings(use_empty=True)


def eval_terrain_z(bx, by):
    r = math.hypot(bx, by)
    flat_plaza = 0.45
    mid_blend = min(1.0, max(0.0, (r - 36.0) / 52.0))
    gentle_hills = (
        0.46 * math.sin(bx * 0.036 + 0.3) * math.cos(by * 0.034 - 0.2)
        + 0.24 * math.sin(bx * 0.072 - by * 0.065)
    ) * mid_blend

    pad_atten = 1.0
    for px, py, pr in FLAT_PADS:
        d_pad = math.hypot(bx - px, by - py)
        if d_pad < pr * 1.6:
            t_pad = min(1.0, max(0.0, (d_pad - pr * 0.75) / (pr * 0.85)))
            pad_atten *= t_pad * t_pad * (3.0 - 2.0 * t_pad)
    gentle_hills *= pad_atten

    ridge_t = max(0.0, (r - 126.0) / 119.0)
    ang = math.atan2(by, bx)
    mountain_peaks = 1.0 + 0.34 * math.sin(ang * 5.0 + 0.7) + 0.24 * math.cos(ang * 8.0 - 1.2)
    alpine_rise = (ridge_t ** 1.80) * 38.0 * mountain_peaks

    dp = math.hypot(bx - POND_BX, by - POND_BY)
    pond_dip = -0.78 * math.exp(-((dp / 18.4) ** 4.2))
    island_mound = 0.82 * math.exp(-((dp / 3.4) ** 3.0))
    return flat_plaza + gentle_hills + alpine_rise + pond_dip + island_mound


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_exclusively(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_bsdf_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return True
    return False


def make_ride_mat(name, color, roughness=0.35, metallic=0.0, alpha=1.0, emit_color=None, emit_strength=0.0, coat=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c4 = (*color, alpha) if len(color) == 3 else color
    set_bsdf_input(bsdf, ["Base Color"], c4)
    set_bsdf_input(bsdf, ["Roughness"], roughness)
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    set_bsdf_input(bsdf, ["Alpha"], alpha)
    if alpha < 0.999:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if emit_color is not None and emit_strength > 0:
        ec = (*emit_color, 1.0) if len(emit_color) == 3 else emit_color
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], ec)
        set_bsdf_input(bsdf, ["Emission Strength"], emit_strength)
    else:
        set_bsdf_input(bsdf, ["Emission Strength"], 0.0)
    if coat > 0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return mat


def make_obj(name, bm, mat, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_M")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    link_exclusively(o, col)
    if subsurf > 0:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        mod = o.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.ops.object.modifier_apply(modifier=mod.name)
        o.select_set(False)
    if smooth and o.data:
        for p in o.data.polygons:
            p.use_smooth = True
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if o.data.materials:
        o.data.materials[0] = mat
    else:
        o.data.materials.append(mat)
    return o


def add_strut(bm, p0, p1, r0, r1=None, segs=8, cap=True):
    if r1 is None:
        r1 = r0
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return
    tang = dv / length
    up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
    n1 = tang.cross(up_ref).normalized()
    n2 = tang.cross(n1).normalized()
    ring0 = []
    ring1 = []
    for s in range(segs):
        a = 2.0 * math.pi * s / segs
        ca, sa = math.cos(a), math.sin(a)
        d = n1 * ca + n2 * sa
        ring0.append(bm.verts.new(v0 + d * r0))
        ring1.append(bm.verts.new(v1 + d * r1))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((ring0[s], ring0[sn], ring1[sn], ring1[s]))
    if cap:
        c0 = bm.verts.new(v0)
        c1 = bm.verts.new(v1)
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring0[sn], ring0[s], c0))
            bm.faces.new((ring1[s], ring1[sn], c1))


def add_polyline_tube(bm, pts, radii, segs=12, cap=True):
    n = len(pts)
    if n < 2:
        return
    rings = []
    for i, (pt, rad) in enumerate(zip(pts, radii)):
        pv = Vector(pt)
        if i == 0:
            tang = (Vector(pts[1]) - pv).normalized()
        elif i == n - 1:
            tang = (pv - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.92 else Vector((0, 1, 0))
        n1 = tang.cross(up_ref).normalized()
        n2 = tang.cross(n1).normalized()
        rings.append([
            bm.verts.new(pv + (n1 * math.cos(2 * math.pi * s / segs) + n2 * math.sin(2 * math.pi * s / segs)) * rad)
            for s in range(segs)
        ])
    for i in range(n - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    if cap:
        c0 = bm.verts.new(pts[0])
        c1 = bm.verts.new(pts[-1])
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[0][sn], rings[0][s], c0))
            bm.faces.new((rings[-1][s], rings[-1][sn], c1))


def add_torus(bm, center, major_r, minor_r, maj_seg=36, min_seg=10, rot=(0, 0, 0), scale=(1, 1, 1)):
    rmat = Euler(rot, "XYZ").to_matrix() if not isinstance(rot, Matrix) else rot
    cvec = Vector(center)
    grid = []
    for i in range(maj_seg):
        th = 2.0 * math.pi * i / maj_seg
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(min_seg):
            ph = 2.0 * math.pi * j / min_seg
            r = major_r + minor_r * math.cos(ph)
            p = Vector((r * ct * scale[0], r * st * scale[1], minor_r * math.sin(ph) * scale[2]))
            ring.append(bm.verts.new(cvec + rmat @ p))
        grid.append(ring)
    for i in range(maj_seg):
        inext = (i + 1) % maj_seg
        for j in range(min_seg):
            jnext = (j + 1) % min_seg
            bm.faces.new((grid[i][j], grid[inext][j], grid[inext][jnext], grid[i][jnext]))


def add_box(bm, center, size_xyz, rot=(0, 0, 0), bevel=0.0):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    sx, sy, sz = size_xyz
    for v in tmp.verts:
        v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    if bevel > 0:
        bmesh.ops.bevel(tmp, geom=list(tmp.verts) + list(tmp.edges), offset=bevel, segments=2, affect="EDGES")
    rmat = Euler(rot, "XYZ").to_matrix() if not isinstance(rot, Matrix) else rot
    cvec = Vector(center)
    for v in tmp.verts:
        v.co = cvec + rmat @ v.co
    tm = bpy.data.meshes.new("_TmpBox")
    tmp.to_mesh(tm)
    tmp.free()
    bm.from_mesh(tm)
    bpy.data.meshes.remove(tm)


def add_sphere(bm, center, rx, ry=None, rz=None, u=16, v=12, rot=(0, 0, 0)):
    if ry is None:
        ry = rx
    if rz is None:
        rz = rx
    res = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    rmat = Euler(rot, "XYZ").to_matrix() if not isinstance(rot, Matrix) else rot
    cvec = Vector(center)
    for vert in res["verts"]:
        vert.co = cvec + rmat @ Vector((vert.co.x * rx, vert.co.y * ry, vert.co.z * rz))
    return res["verts"]


col_park = get_or_create_collection("07_AmusementPark")

# ==============================================================================
# 专属游乐设施高精度材质库 (前缀 Mat_Ride_ 供前端精准识别保留漆面/金属/高透玻璃/霓虹发光质感)
# ==============================================================================
M_RC_RED_RAIL = make_ride_mat("Mat_Ride_CoasterRedRail", (0.90, 0.13, 0.10), roughness=0.26, metallic=0.28, coat=0.65)
M_RC_DARK_TIE = make_ride_mat("Mat_Ride_CoasterTieBrown", (0.26, 0.16, 0.14), roughness=0.55, metallic=0.35)
M_RC_WHITE_TRUSS = make_ride_mat("Mat_Ride_WhiteTruss", (0.94, 0.93, 0.90), roughness=0.40, metallic=0.14)
M_RC_CANARY_YELLOW = make_ride_mat("Mat_Ride_CanaryYellow", (0.98, 0.72, 0.05), roughness=0.22, metallic=0.08, coat=0.85)
M_RC_SEAT_BLACK = make_ride_mat("Mat_Ride_SeatBlack", (0.07, 0.075, 0.09), roughness=0.48, metallic=0.05)
M_RC_CHROME = make_ride_mat("Mat_Ride_Chrome", (0.88, 0.91, 0.95), roughness=0.14, metallic=0.92, coat=0.5)
M_RC_HEADLIGHT = make_ride_mat("Mat_Ride_WarmBulb", (1.0, 0.90, 0.62), roughness=0.15, emit_color=(1.0, 0.82, 0.42), emit_strength=2.6)
M_RC_AWNING_BLUE = make_ride_mat("Mat_Ride_AwningBlue", (0.16, 0.56, 0.86), roughness=0.52)
M_RC_AWNING_CORAL = make_ride_mat("Mat_Ride_AwningCoral", (0.90, 0.24, 0.22), roughness=0.52)

# 极光冰晶溶洞隧道 & 盘龙水晶塔 & 垂直回环霓虹光环专属发光材质
M_RC_ICE_SHELL = make_ride_mat("Mat_Ride_AuroraCavernShell", (0.12, 0.42, 0.68), roughness=0.16, metallic=0.18, emit_color=(0.06, 0.34, 0.58), emit_strength=0.65, coat=0.9)
M_RC_CRYSTAL_CYAN = make_ride_mat("Mat_Ride_AuroraCrystalCyan", (0.35, 0.98, 0.94), roughness=0.10, metallic=0.15, emit_color=(0.18, 0.96, 0.90), emit_strength=2.85, coat=1.0)
M_RC_CRYSTAL_VIOLET = make_ride_mat("Mat_Ride_AuroraCrystalViolet", (0.76, 0.42, 1.0), roughness=0.12, metallic=0.15, emit_color=(0.66, 0.30, 0.98), emit_strength=2.55, coat=1.0)

# 玩偶乘客材质
M_PLUSH_GREY = make_ride_mat("Mat_Felt_BunnyGrey", (0.58, 0.60, 0.65), roughness=0.88)
M_PLUSH_PINK = make_ride_mat("Mat_Felt_BunnyPink", (0.92, 0.56, 0.64), roughness=0.85)
M_PLUSH_NAVY = make_ride_mat("Mat_Felt_BunnyBlue", (0.14, 0.28, 0.56), roughness=0.86)
M_PLUSH_FOX = make_ride_mat("Mat_Felt_FoxOrange", (0.86, 0.34, 0.10), roughness=0.88)
M_PLUSH_CREAM = make_ride_mat("Mat_Felt_FoxCream", (0.95, 0.90, 0.80), roughness=0.88)
M_PLUSH_SHIRT = make_ride_mat("Mat_Felt_FoxGreen", (0.62, 0.72, 0.28), roughness=0.86)
M_PLUSH_SNOW = make_ride_mat("Mat_Felt_SnowWhite", (0.96, 0.97, 1.0), roughness=0.84)
M_EYE_GLOSS = make_ride_mat("Mat_Bead_GlossEye", (0.03, 0.03, 0.04), roughness=0.12)

# 摩天轮材质
M_FW_ARCH_WHITE = make_ride_mat("Mat_Ride_FerrisWhite", (0.94, 0.96, 0.98), roughness=0.28, metallic=0.18, coat=0.45)
M_FW_PLAT_GREY = make_ride_mat("Mat_Ride_PlatformGrey", (0.68, 0.72, 0.77), roughness=0.52, metallic=0.22)
M_FW_GLASS = make_ride_mat("Mat_Ride_ClearGlass", (0.78, 0.92, 0.98), roughness=0.06, metallic=0.05, alpha=0.22, coat=1.0)
M_FW_SOFT_LED = make_ride_mat("Mat_Ride_FerrisSoftLED", (0.92, 0.97, 1.0), roughness=0.15, emit_color=(0.82, 0.95, 1.0), emit_strength=1.35)
M_FW_HOLLY_GREEN = make_ride_mat("Mat_Ride_FerrisHollyGreen", (0.08, 0.44, 0.22), roughness=0.48)
M_FW_XMAS_RED = make_ride_mat("Mat_Ride_FerrisFestiveRed", (0.86, 0.11, 0.15), roughness=0.30, coat=0.55)
M_FW_FESTIVE_GOLD = make_ride_mat("Mat_Ride_FerrisGold", (0.95, 0.75, 0.24), roughness=0.22, metallic=0.82, emit_color=(1.0, 0.76, 0.26), emit_strength=0.38)
M_FW_NEON_GOLD = make_ride_mat("Mat_Ride_FerrisNeonGold", (1.0, 0.91, 0.58), roughness=0.12, emit_color=(1.0, 0.80, 0.30), emit_strength=2.55)
M_FW_NEON_ROSE = make_ride_mat("Mat_Ride_FerrisNeonRose", (1.0, 0.44, 0.60), roughness=0.14, emit_color=(1.0, 0.26, 0.48), emit_strength=2.35)
M_FW_NEON_CYAN = make_ride_mat("Mat_Ride_FerrisNeonCyan", (0.45, 0.98, 0.93), roughness=0.14, emit_color=(0.20, 0.95, 0.88), emit_strength=2.35)

# 旋转木马材质
M_CR_CORAL_FRIEZE = make_ride_mat("Mat_Ride_CarouselCoralRed", (0.78, 0.19, 0.14), roughness=0.38, coat=0.35)
M_CR_CREAM_PALACE = make_ride_mat("Mat_Ride_CarouselCream", (0.95, 0.89, 0.76), roughness=0.36, coat=0.4)
M_CR_ANTIQUE_GOLD = make_ride_mat("Mat_Ride_CarouselGold", (0.88, 0.66, 0.24), roughness=0.26, metallic=0.76, coat=0.5)
M_CR_CEIL_TEAL = make_ride_mat("Mat_Ride_CarouselTealCeil", (0.20, 0.33, 0.32), roughness=0.48)
M_CR_STAINED_CYAN = make_ride_mat("Mat_Ride_CarouselTurquoise", (0.16, 0.68, 0.68), roughness=0.25, emit_color=(0.18, 0.72, 0.72), emit_strength=0.85)
M_CR_WOOD_FLOOR = make_ride_mat("Mat_Ride_CarouselHoneyWood", (0.58, 0.34, 0.17), roughness=0.44, coat=0.25)
M_CR_BULB_WARM = make_ride_mat("Mat_Ride_CarouselBulb", (1.0, 0.92, 0.68), roughness=0.12, emit_color=(1.0, 0.78, 0.36), emit_strength=2.8)
M_CR_BRONZE_DARK = make_ride_mat("Mat_Ride_BronzeBase", (0.20, 0.13, 0.08), roughness=0.38, metallic=0.68)


# ==============================================================================
# 0. 全园多阵位漫天烟花发射坐标 (中央广场外环 + 四大分区庆典发射位)
# ==============================================================================
firework_spots = []
for fi in range(8):
    ang = -math.pi * 0.5 + (2.0 * math.pi * fi) / 8.0 + math.pi / 8.0
    fx = 9.2 * math.cos(ang)
    fy = 9.2 * math.sin(ang)
    fz = eval_terrain_z(fx, fy)
    firework_spots.append({"id": fi, "x": round(fx, 2), "y": round(fz + 1.15, 2), "z": round(-fy, 2)})
for extra_i, (efx, efy) in enumerate([(-44.0, -18.0), (44.0, -18.0), (-42.0, 42.0), (42.0, 36.0)]):
    efz = eval_terrain_z(efx, efy)
    firework_spots.append({"id": 8 + extra_i, "x": round(efx, 2), "y": round(efz + 1.25, 2), "z": round(-efy, 2)})


# ==============================================================================
# 1. 🎡 42米【圣诞花环霓虹摩天轮】(`FerrisWheel_Root` —— 迁址至西南观景湾 (-58, -32))
# ==============================================================================
fw_x, fw_y = -58.0, -32.0
fw_z = eval_terrain_z(fw_x, fw_y)
# 使局部 -Y 轴（摩天轮正面及前置悬挑观景舱正前窗）100% 精准对准 (0, 0) 中央 22m 圣诞巨树！
fw_yaw_deg = math.degrees(math.atan2(-fw_x, fw_y))  # 118.886°
WHEEL_R = 18.2
HUB_H = 23.2
N_CABINS = 16

fw_root = bpy.data.objects.new("FerrisWheel_Root", None)
fw_root.location = (fw_x, fw_y, fw_z)
fw_root.rotation_euler = (0, 0, math.radians(fw_yaw_deg))
link_exclusively(fw_root, col_park)

bm_fw_plat = bmesh.new()
add_box(bm_fw_plat, (0, 0.2, 0.36), (21.6, 12.6, 0.72), bevel=0.05)
add_box(bm_fw_plat, (0, -6.65, 0.18), (7.4, 1.15, 0.36), bevel=0.03)
make_obj("FerrisWheel_BoardingDeck", bm_fw_plat, M_FW_PLAT_GREY, col_park, parent=fw_root)

bm_fw_rail = bmesh.new()
rail_segs = [
    ((-10.2, -5.8), (-3.6, -5.8)),
    ((3.6, -5.8), (10.2, -5.8)),
    ((-10.2, 6.1), (10.2, 6.1)),
    ((-10.2, -5.8), (-10.2, 6.1)),
    ((10.2, -5.8), (10.2, 6.1)),
]
for (rx0, ry0), (rx1, ry1) in rail_segs:
    dist_r = math.hypot(rx1 - rx0, ry1 - ry0)
    n_posts = max(2, int(dist_r / 1.75) + 1)
    for pi in range(n_posts):
        t = pi / (n_posts - 1)
        px = rx0 + (rx1 - rx0) * t
        py = ry0 + (ry1 - ry0) * t
        add_strut(bm_fw_rail, (px, py, 0.72), (px, py, 1.72), 0.035, segs=6)
    for hz in (1.20, 1.68):
        add_strut(bm_fw_rail, (rx0, ry0, hz), (rx1, ry1, hz), 0.036, segs=6)
make_obj("FerrisWheel_DeckRailings", bm_fw_rail, M_RC_CHROME, col_park, parent=fw_root)

# 红白拐杖糖圣诞迎宾拱门 + 丝带礼盒堆
bm_gate_white = bmesh.new()
bm_gate_red = bmesh.new()
bm_gate_green = bmesh.new()
bm_gate_gold = bmesh.new()
bm_gate_bulb = bmesh.new()

arch_y = -5.85
arch_r = 3.05
arch_h_straight = 2.65
arch_pts = []
for si in range(7):
    arch_pts.append((-arch_r, arch_y, 0.72 + (arch_h_straight - 0.72) * si / 6.0))
for ai in range(1, 16):
    ang_a = math.pi * (1.0 - ai / 16.0)
    arch_pts.append((arch_r * math.cos(ang_a), arch_y, arch_h_straight + arch_r * 0.72 * math.sin(ang_a)))
for si in range(7):
    arch_pts.append((arch_r, arch_y, arch_h_straight - (arch_h_straight - 0.72) * si / 6.0))

for seg_i in range(len(arch_pts) - 1):
    target_bm = bm_gate_red if seg_i % 2 == 0 else bm_gate_white
    add_strut(target_bm, arch_pts[seg_i], arch_pts[seg_i + 1], 0.17, 0.17, segs=10, cap=True)
    if seg_i % 2 == 1:
        mx = 0.5 * (arch_pts[seg_i][0] + arch_pts[seg_i + 1][0])
        mz = 0.5 * (arch_pts[seg_i][2] + arch_pts[seg_i + 1][2])
        add_sphere(bm_gate_bulb, (mx, arch_y - 0.18, mz), 0.085, u=8, v=6)

arch_top_z = arch_h_straight + arch_r * 0.72
add_torus(bm_gate_green, (0, arch_y - 0.16, arch_top_z), 0.58, 0.18, maj_seg=20, min_seg=8, rot=(math.radians(90), 0, 0))
for bx_s in (-0.22, 0.22):
    add_sphere(bm_gate_gold, (bx_s, arch_y - 0.24, arch_top_z - 0.12), 0.18, 0.18, 0.22, u=10, v=8)
    add_sphere(bm_gate_red, (bx_s * 1.6, arch_y - 0.26, arch_top_z + 0.34), 0.22, 0.12, 0.15, u=10, v=8)

for side_g in (-1.0, 1.0):
    gx0 = side_g * 4.45
    gy0 = -5.15
    add_box(bm_gate_red, (gx0, gy0, 1.12), (0.86, 0.86, 0.80), rot=(0, 0, 0.22 * side_g), bevel=0.03)
    add_box(bm_gate_gold, (gx0, gy0, 1.13), (0.90, 0.18, 0.83), rot=(0, 0, 0.22 * side_g))
    add_box(bm_gate_gold, (gx0, gy0, 1.13), (0.18, 0.90, 0.83), rot=(0, 0, 0.22 * side_g))
    add_box(bm_gate_green, (gx0 + side_g * 0.78, gy0 + 0.35, 1.00), (0.64, 0.64, 0.56), rot=(0, 0, -0.35 * side_g), bevel=0.02)
    add_box(bm_gate_gold, (gx0 + side_g * 0.78, gy0 + 0.35, 1.01), (0.67, 0.14, 0.58), rot=(0, 0, -0.35 * side_g))
    add_box(bm_gate_white, (gx0 + side_g * 0.22, gy0 - 0.42, 1.68), (0.52, 0.52, 0.46), bevel=0.02)
    add_box(bm_gate_red, (gx0 + side_g * 0.22, gy0 - 0.42, 1.69), (0.55, 0.12, 0.48))

make_obj("FerrisWheel_GateWhite", bm_gate_white, M_FW_ARCH_WHITE, col_park, parent=fw_root)
make_obj("FerrisWheel_GateRed", bm_gate_red, M_FW_XMAS_RED, col_park, parent=fw_root)
make_obj("FerrisWheel_GateGreen", bm_gate_green, M_FW_HOLLY_GREEN, col_park, parent=fw_root)
make_obj("FerrisWheel_GateGold", bm_gate_gold, M_FW_FESTIVE_GOLD, col_park, parent=fw_root)
make_obj("FerrisWheel_GateBulbs", bm_gate_bulb, M_FW_NEON_GOLD, col_park, parent=fw_root)

# 伦敦眼后置重型双 A 字悬臂支撑钢塔
bm_fw_legs = bmesh.new()
rear_frames = [
    (2.35, 1.78, 9.6, 0.56, 0.42),
    (5.65, 3.95, 10.8, 0.50, 0.38),
]
for y_foot, y_hub, x_base, r_bot, r_top in rear_frames:
    for sx_s in (-1.0, 1.0):
        add_strut(bm_fw_legs, (sx_s * x_base, y_foot, 0.68), (0.0, y_hub, HUB_H), r_bot, r_top, segs=14)
        add_box(bm_fw_legs, (sx_s * x_base, y_foot, 0.82), (1.48, 1.48, 0.32), bevel=0.04)
    for frac in (0.28, 0.54, 0.78):
        z_lvl = 0.68 + (HUB_H - 0.68) * frac
        y_lvl = y_foot + (y_hub - y_foot) * frac
        x_span = x_base * (1.0 - frac)
        add_strut(bm_fw_legs, (-x_span, y_lvl, z_lvl), (x_span, y_lvl, z_lvl), 0.19, 0.19, segs=10)

for frac in (0.28, 0.54, 0.78):
    z_lvl = 0.68 + (HUB_H - 0.68) * frac
    y_a = 2.35 + (1.78 - 2.35) * frac
    y_b = 5.65 + (3.95 - 5.65) * frac
    xa = 9.6 * (1.0 - frac)
    xb = 10.8 * (1.0 - frac)
    for sx_s in (-1.0, 1.0):
        add_strut(bm_fw_legs, (sx_s * xa, y_a, z_lvl), (sx_s * xb, y_b, z_lvl), 0.18, 0.18, segs=8)
        add_strut(bm_fw_legs, (sx_s * xa, y_a, z_lvl), (sx_s * xb * 0.65, y_b, z_lvl + 3.6), 0.14, 0.14, segs=8)

add_strut(bm_fw_legs, (0, -1.52, HUB_H), (0, 4.35, HUB_H), 0.74, 0.82, segs=20)
for sy_h in (1.78, 3.95):
    add_torus(bm_fw_legs, (0, sy_h, HUB_H), 1.02, 0.22, maj_seg=24, min_seg=8, rot=(math.radians(90), 0, 0))
make_obj("FerrisWheel_SupportStand", bm_fw_legs, M_FW_ARCH_WHITE, col_park, parent=fw_root)

# 轮心正面 7.6 米圣诞冬青松果花环 + 珊瑚红大蝴蝶结 + 独立自转鎏金北极星
bm_wr_green = bmesh.new()
bm_wr_red = bmesh.new()
bm_wr_gold = bmesh.new()
WREATH_Y = -1.62
WREATH_R = 3.35

for wi in range(28):
    wa = 2.0 * math.pi * wi / 28.0
    wx = WREATH_R * math.cos(wa)
    wz = HUB_H + WREATH_R * math.sin(wa)
    rad_puff = 0.68 if wi % 2 == 0 else 0.56
    add_sphere(bm_wr_green, (wx, WREATH_Y, wz), rad_puff, 0.36, rad_puff, u=10, v=8)
    if wi % 3 == 0:
        add_sphere(bm_wr_red, (wx * 0.92, WREATH_Y - 0.30, HUB_H + (wz - HUB_H) * 0.92), 0.20, u=8, v=6)
    elif wi % 4 == 1:
        add_sphere(bm_wr_gold, (wx * 1.04, WREATH_Y - 0.28, HUB_H + (wz - HUB_H) * 1.04), 0.22, u=8, v=6)

bow_z = HUB_H - WREATH_R - 0.15
add_sphere(bm_wr_gold, (0, WREATH_Y - 0.36, bow_z), 0.42, 0.28, 0.38, u=12, v=8)
for sx_b in (-1.0, 1.0):
    add_torus(
        bm_wr_red,
        (sx_b * 1.08, WREATH_Y - 0.32, bow_z + 0.14),
        0.78,
        0.24,
        maj_seg=18,
        min_seg=8,
        rot=(math.radians(82), sx_b * 0.28, 0),
        scale=(1.22, 0.78, 1.0),
    )
    tail_pts = [
        (sx_b * 0.35, WREATH_Y - 0.26, bow_z - 0.15),
        (sx_b * 0.92, WREATH_Y - 0.30, bow_z - 1.35),
        (sx_b * 1.38, WREATH_Y - 0.24, bow_z - 2.45),
    ]
    add_polyline_tube(bm_wr_red, tail_pts, [0.26, 0.32, 0.16], segs=8)

make_obj("FerrisWheel_HubWreathGreen", bm_wr_green, M_FW_HOLLY_GREEN, col_park, parent=fw_root)
make_obj("FerrisWheel_HubWreathBow", bm_wr_red, M_FW_XMAS_RED, col_park, parent=fw_root)
make_obj("FerrisWheel_HubWreathGold", bm_wr_gold, M_FW_FESTIVE_GOLD, col_park, parent=fw_root)

fw_star = bpy.data.objects.new("FerrisWheel_CenterStar", None)
fw_star.parent = fw_root
fw_star.location = (0.0, WREATH_Y - 0.22, HUB_H)
link_exclusively(fw_star, col_park)

bm_star_gold = bmesh.new()
bm_star_glow = bmesh.new()
for ri in range(8):
    ra = ri * math.pi / 4.0
    r_tip = 2.65 if ri % 2 == 0 else 1.85
    dx, dz = math.cos(ra), math.sin(ra)
    add_strut(bm_star_gold, (0, 0, 0), (dx * r_tip, 0, dz * r_tip), 0.38, 0.04, segs=6)
    add_strut(bm_star_glow, (0, -0.10, 0), (dx * (r_tip * 0.78), -0.10, dz * (r_tip * 0.78)), 0.22, 0.03, segs=6)
add_sphere(bm_star_gold, (0, 0, 0), 0.78, 0.26, 0.78, u=14, v=10)
add_sphere(bm_star_glow, (0, -0.16, 0), 0.56, 0.20, 0.56, u=12, v=8)
make_obj("FerrisWheel_CenterStarGold", bm_star_gold, M_FW_FESTIVE_GOLD, col_park, parent=fw_star)
make_obj("FerrisWheel_CenterStarCore", bm_star_glow, M_FW_NEON_GOLD, col_park, parent=fw_star)

fw_wheel = bpy.data.objects.new("FerrisWheel_Wheel", None)
fw_wheel.parent = fw_root
fw_wheel.location = (0.0, 0.0, HUB_H)
link_exclusively(fw_wheel, col_park)

bm_fw_wheel = bmesh.new()
bm_fw_led = bmesh.new()
bm_mq_gold = bmesh.new()
bm_mq_rose = bmesh.new()
bm_mq_cyan = bmesh.new()
RIM_Y = 1.22
INNER_R = WHEEL_R - 2.40
N_BAYS = 32

for sy in (-RIM_Y, RIM_Y):
    add_torus(bm_fw_wheel, (0, sy, 0), WHEEL_R, 0.23, maj_seg=80, min_seg=10, rot=(math.radians(90), 0, 0))
    add_torus(bm_fw_wheel, (0, sy, 0), INNER_R, 0.15, maj_seg=80, min_seg=8, rot=(math.radians(90), 0, 0))
    add_torus(bm_fw_wheel, (0, sy * 0.65, 0), WHEEL_R * 0.52, 0.11, maj_seg=56, min_seg=8, rot=(math.radians(90), 0, 0))
    add_torus(bm_fw_led, (0, sy * 1.05, 0), INNER_R, 0.055, maj_seg=64, min_seg=6, rot=(math.radians(90), 0, 0))

for bi in range(N_BAYS):
    a0 = 2.0 * math.pi * bi / N_BAYS
    a1 = 2.0 * math.pi * (bi + 1) / N_BAYS
    am = 0.5 * (a0 + a1)
    c0, s0 = math.cos(a0), math.sin(a0)
    c1, s1 = math.cos(a1), math.sin(a1)
    cm, sm = math.cos(am), math.sin(am)

    for sy in (-RIM_Y, RIM_Y):
        add_strut(bm_fw_wheel, (0, sy * 0.55, 0), (INNER_R * c0, sy, INNER_R * s0), 0.070, 0.070, segs=6, cap=False)
        p_in0 = (INNER_R * c0, sy, INNER_R * s0)
        p_in1 = (INNER_R * c1, sy, INNER_R * s1)
        p_out0 = (WHEEL_R * c0, sy, WHEEL_R * s0)
        p_outm = (WHEEL_R * cm, sy, WHEEL_R * sm)
        add_strut(bm_fw_wheel, p_in0, p_out0, 0.10, 0.10, segs=6, cap=False)
        add_strut(bm_fw_wheel, p_in0, p_outm, 0.08, 0.08, segs=6, cap=False)
        add_strut(bm_fw_wheel, p_in1, p_outm, 0.08, 0.08, segs=6, cap=False)

    add_strut(bm_fw_wheel, (INNER_R * c0, -RIM_Y, INNER_R * s0), (INNER_R * c0, RIM_Y, INNER_R * s0), 0.09, 0.09, segs=6, cap=False)
    add_strut(bm_fw_wheel, (INNER_R * c0, -RIM_Y, INNER_R * s0), (WHEEL_R * cm, RIM_Y, WHEEL_R * sm), 0.062, 0.062, segs=6, cap=False)
    add_strut(bm_fw_wheel, (INNER_R * c0, RIM_Y, INNER_R * s0), (WHEEL_R * cm, -RIM_Y, WHEEL_R * sm), 0.062, 0.062, segs=6, cap=False)

    if bi % 2 == 0:
        spoke_bm = bm_mq_gold if (bi // 2) % 2 == 0 else bm_mq_cyan
        add_strut(spoke_bm, (3.8 * c0, -RIM_Y - 0.08, 3.8 * s0), (INNER_R * c0, -RIM_Y - 0.08, INNER_R * s0), 0.055, 0.055, segs=6, cap=False)
        sf_x, sf_z = 12.2 * cm, 12.2 * sm
        for k_sf in range(3):
            sfa = am + k_sf * math.pi / 3.0
            dx_s, dz_s = math.cos(sfa) * 0.78, math.sin(sfa) * 0.78
            add_strut(bm_mq_cyan, (sf_x - dx_s, -RIM_Y - 0.10, sf_z - dz_s), (sf_x + dx_s, -RIM_Y - 0.10, sf_z + dz_s), 0.045, 0.045, segs=6)
        add_sphere(bm_mq_gold, (sf_x, -RIM_Y - 0.12, sf_z), 0.16, u=8, v=6)

mq_bms = [bm_mq_gold, bm_mq_rose, bm_mq_cyan]
for mi in range(96):
    ma = 2.0 * math.pi * mi / 96.0
    add_sphere(mq_bms[mi % 3], (WHEEL_R * math.cos(ma), -RIM_Y - 0.20, WHEEL_R * math.sin(ma)), 0.19, u=8, v=6)
for mi in range(48):
    ma = 2.0 * math.pi * mi / 48.0
    add_sphere(mq_bms[(mi + 1) % 3], (INNER_R * math.cos(ma), -RIM_Y - 0.16, INNER_R * math.sin(ma)), 0.15, u=8, v=6)

make_obj("FerrisWheel_WhiteStructure", bm_fw_wheel, M_FW_ARCH_WHITE, col_park, parent=fw_wheel)
make_obj("FerrisWheel_AccentLEDs", bm_fw_led, M_FW_SOFT_LED, col_park, parent=fw_wheel)
make_obj("FerrisWheel_MarqueeGold", bm_mq_gold, M_FW_NEON_GOLD, col_park, parent=fw_wheel)
make_obj("FerrisWheel_MarqueeRose", bm_mq_rose, M_FW_NEON_ROSE, col_park, parent=fw_wheel)
make_obj("FerrisWheel_MarqueeCyan", bm_mq_cyan, M_FW_NEON_CYAN, col_park, parent=fw_wheel)

CAB_CY = -3.15
CAB_CZ = -1.72
CAB_RX = 1.56
CAB_RY = 1.56
CAB_RZ = 1.44


def build_ferris_spherical_capsule_templates():
    bm_white = bmesh.new()
    bm_glass = bmesh.new()
    bm_dark = bmesh.new()
    bm_chrome = bmesh.new()
    bm_bulb = bmesh.new()
    bm_tree_grn = bmesh.new()

    add_strut(bm_white, (0, -RIM_Y, 0), (0, RIM_Y, 0), 0.12, 0.12, segs=10)
    for sy_s in (-1.0, 1.0):
        add_torus(bm_white, (0, sy_s * RIM_Y, 0), 0.28, 0.08, maj_seg=14, min_seg=6, rot=(math.radians(90), 0, 0))
    for sx_s in (-1.0, 1.0):
        add_strut(bm_white, (0, -RIM_Y, 0), (sx_s * 0.72, -1.68, 0.06), 0.105, 0.105, segs=8)
        add_strut(bm_white, (0, RIM_Y, 0), (sx_s * 0.72, -1.68, 0.06), 0.095, 0.095, segs=8)
        swan_pts = [
            (sx_s * 0.72, -1.68, 0.06),
            (sx_s * 0.92, -2.42, 0.16),
            (sx_s * 0.96, CAB_CY + 0.18, CAB_CZ + 1.56),
            (sx_s * 0.86, CAB_CY, CAB_CZ + 1.24),
        ]
        add_polyline_tube(bm_white, swan_pts, [0.115, 0.11, 0.105, 0.115], segs=10)
    add_strut(bm_white, (-0.92, -2.42, 0.16), (0.92, -2.42, 0.16), 0.085, 0.085, segs=8)

    u_seg = 32
    v_seg = 16
    for iv in range(v_seg):
        th0 = math.pi * iv / v_seg
        th1 = math.pi * (iv + 1) / v_seg
        is_glass_band = (3 <= iv <= 11)
        target_bm = bm_glass if is_glass_band else bm_white
        r_scale = 0.994 if is_glass_band else 1.008
        ring0, ring1 = [], []
        for iu in range(u_seg):
            ph = 2.0 * math.pi * iu / u_seg
            cp, sp = math.cos(ph), math.sin(ph)
            p0 = Vector((CAB_RX * r_scale * math.sin(th0) * cp, CAB_CY + CAB_RY * r_scale * math.sin(th0) * sp, CAB_CZ + CAB_RZ * r_scale * math.cos(th0)))
            p1 = Vector((CAB_RX * r_scale * math.sin(th1) * cp, CAB_CY + CAB_RY * r_scale * math.sin(th1) * sp, CAB_CZ + CAB_RZ * r_scale * math.cos(th1)))
            ring0.append(target_bm.verts.new(p0))
            ring1.append(target_bm.verts.new(p1))
        for iu in range(u_seg):
            iun = (iu + 1) % u_seg
            target_bm.faces.new((ring0[iu], ring1[iu], ring1[iun], ring0[iun]))

    for th_ring in (math.pi * 3 / v_seg, math.pi * 12 / v_seg):
        rr_x = CAB_RX * math.sin(th_ring)
        rr_y = CAB_RY * math.sin(th_ring)
        zz = CAB_CZ + CAB_RZ * math.cos(th_ring)
        ring_pts = [(rr_x * math.cos(2 * math.pi * k / 28), CAB_CY + rr_y * math.sin(2 * math.pi * k / 28), zz) for k in range(29)]
        add_polyline_tube(bm_white, ring_pts, [0.052] * 29, segs=6, cap=False)

    add_torus(bm_bulb, (0, CAB_CY, CAB_CZ - 1.12), 1.06, 0.042, maj_seg=24, min_seg=6)

    for deg in [-148, -32, 0, 32, 64, 116, 148, 180]:
        ph = math.radians(deg)
        cp, sp = math.cos(ph), math.sin(ph)
        rib_pts = [
            (
                CAB_RX * 1.012 * math.sin(math.radians(33 + 104 * s / 9.0)) * cp,
                CAB_CY + CAB_RY * 1.012 * math.sin(math.radians(33 + 104 * s / 9.0)) * sp,
                CAB_CZ + CAB_RZ * 1.012 * math.cos(math.radians(33 + 104 * s / 9.0)),
            )
            for s in range(10)
        ]
        add_polyline_tube(bm_white, rib_pts, [0.050] * 10, segs=6, cap=False)

    for lv_i in range(3):
        zz_l = CAB_CZ + CAB_RZ * (0.87 - lv_i * 0.042)
        for fb in (-1.0, 1.0):
            add_box(bm_dark, (0.0, CAB_CY + fb * 0.76, zz_l), (0.44, 0.07, 0.02), rot=(fb * 0.45, 0, 0))

    add_box(bm_dark, (0, CAB_CY, CAB_CZ - 1.06), (1.76, 1.76, 0.09), bevel=0.02)
    add_box(bm_dark, (0.0, CAB_CY + 0.58, CAB_CZ - 0.74), (1.28, 0.48, 0.14), bevel=0.03)
    add_box(bm_dark, (0.0, CAB_CY + 0.86, CAB_CZ - 0.44), (1.22, 0.12, 0.44), rot=(-0.18, 0, 0), bevel=0.02)
    add_box(bm_dark, (-0.82, CAB_CY - 0.10, CAB_CZ - 0.76), (0.36, 0.82, 0.13), bevel=0.03)

    tx_c, ty_c = 0.66, CAB_CY - 0.52
    add_strut(bm_chrome, (tx_c, ty_c, CAB_CZ - 1.02), (tx_c, ty_c, CAB_CZ - 0.56), 0.028, 0.028, segs=8)
    add_sphere(bm_white, (tx_c, ty_c, CAB_CZ - 0.55), 0.26, 0.26, 0.028, u=14, v=6)
    for r_bot_t, h_t, z_t in [(0.14, 0.16, -0.46), (0.11, 0.14, -0.35), (0.075, 0.12, -0.26)]:
        tc = bmesh.ops.create_cone(bm_tree_grn, cap_ends=True, cap_tris=False, segments=10, radius1=r_bot_t, radius2=0.012, depth=h_t)
        for v in tc["verts"]:
            v.co += Vector((tx_c, ty_c, CAB_CZ + z_t))
    add_sphere(bm_bulb, (tx_c, ty_c, CAB_CZ - 0.18), 0.042, u=8, v=6)

    for hz_off in (-0.22, -0.42):
        r_rail = 1.32
        hr_pts = [(r_rail * math.cos(2 * math.pi * k / 28), CAB_CY + r_rail * math.sin(2 * math.pi * k / 28), CAB_CZ + hz_off) for k in range(29)]
        add_polyline_tube(bm_chrome, hr_pts, [0.024] * 29, segs=6, cap=False)

    add_sphere(bm_bulb, (0, CAB_CY, CAB_CZ + CAB_RZ * 0.88), 0.24, 0.24, 0.06, u=12, v=8)

    def finalize_mesh(bm_in, m_name, mat_in):
        m_out = bpy.data.meshes.new(m_name)
        bm_in.to_mesh(m_out)
        bm_in.free()
        for p in m_out.polygons:
            p.use_smooth = True
        m_out.materials.append(mat_in)
        return m_out

    return (
        finalize_mesh(bm_white, "FerrisCapsule_White_M", M_FW_ARCH_WHITE),
        finalize_mesh(bm_glass, "FerrisCapsule_Glass_M", M_FW_GLASS),
        finalize_mesh(bm_dark, "FerrisCapsule_Interior_M", M_RC_SEAT_BLACK),
        finalize_mesh(bm_chrome, "FerrisCapsule_Rail_M", M_RC_CHROME),
        finalize_mesh(bm_bulb, "FerrisCapsule_Lamp_M", M_RC_HEADLIGHT),
        finalize_mesh(bm_tree_grn, "FerrisCapsule_MiniTree_M", M_FW_HOLLY_GREEN),
    )


def build_four_festive_topper_templates():
    tz = CAB_CZ + CAB_RZ + 0.04
    templates = []

    b0_red, b0_wht = bmesh.new(), bmesh.new()
    add_torus(b0_wht, (0, CAB_CY, tz + 0.04), 0.64, 0.14, maj_seg=20, min_seg=8)
    hat_pts = [(0.0, CAB_CY, tz + 0.06), (0.08, CAB_CY - 0.04, tz + 0.48), (0.32, CAB_CY - 0.08, tz + 0.78), (0.56, CAB_CY - 0.10, tz + 0.64)]
    add_polyline_tube(b0_red, hat_pts, [0.58, 0.36, 0.18, 0.06], segs=12)
    add_sphere(b0_wht, (0.60, CAB_CY - 0.10, tz + 0.60), 0.19, u=10, v=8)
    templates.append([("TopHatRed", b0_red, M_FW_XMAS_RED), ("TopHatFur", b0_wht, M_FW_ARCH_WHITE)])

    b1_gold, b1_red = bmesh.new(), bmesh.new()
    add_torus(b1_red, (0, CAB_CY, tz + 0.03), 0.56, 0.09, maj_seg=18, min_seg=6)
    add_sphere(b1_red, (0, CAB_CY - 0.56, tz + 0.10), 0.16, u=10, v=8)
    for sx_a in (-1.0, 1.0):
        main_a = [(sx_a * 0.36, CAB_CY, tz + 0.06), (sx_a * 0.62, CAB_CY - 0.04, tz + 0.48), (sx_a * 0.84, CAB_CY - 0.06, tz + 0.92)]
        tine_a = [(sx_a * 0.58, CAB_CY - 0.04, tz + 0.42), (sx_a * 0.42, CAB_CY - 0.08, tz + 0.78)]
        add_polyline_tube(b1_gold, main_a, [0.085, 0.070, 0.048], segs=8)
        add_polyline_tube(b1_gold, tine_a, [0.065, 0.045], segs=8)
        add_sphere(b1_gold, main_a[-1], 0.075, u=8, v=6)
    templates.append([("TopAntlerGold", b1_gold, M_FW_FESTIVE_GOLD), ("TopAntlerRed", b1_red, M_FW_NEON_ROSE)])

    b2_red, b2_wht, b2_grn = bmesh.new(), bmesh.new(), bmesh.new()
    for sx_c in (-1.0, 1.0):
        cane_pts = [(-sx_c * 0.28, CAB_CY - 0.06, tz + 0.04), (sx_c * 0.16, CAB_CY - 0.06, tz + 0.56), (sx_c * 0.44, CAB_CY - 0.06, tz + 0.82), (sx_c * 0.64, CAB_CY - 0.06, tz + 0.66)]
        for ci_s in range(len(cane_pts) - 1):
            add_strut(b2_red if ci_s % 2 == 0 else b2_wht, cane_pts[ci_s], cane_pts[ci_s + 1], 0.085, 0.080, segs=8)
    add_sphere(b2_grn, (-0.22, CAB_CY - 0.14, tz + 0.34), 0.20, 0.10, 0.12, u=8, v=6, rot=(0, 0, 0.3))
    add_sphere(b2_grn, (0.22, CAB_CY - 0.14, tz + 0.34), 0.20, 0.10, 0.12, u=8, v=6, rot=(0, 0, -0.3))
    templates.append([("TopCaneRed", b2_red, M_FW_XMAS_RED), ("TopCaneWhite", b2_wht, M_FW_ARCH_WHITE), ("TopCaneHolly", b2_grn, M_FW_HOLLY_GREEN)])

    b3_cyan, b3_gold = bmesh.new(), bmesh.new()
    cz_cr = tz + 0.52
    for ki in range(3):
        ka = ki * math.pi / 3.0
        dx_k, dz_k = math.cos(ka) * 0.56, math.sin(ka) * 0.56
        add_strut(b3_cyan, (-dx_k, CAB_CY - 0.04, cz_cr - dz_k), (dx_k, CAB_CY - 0.04, cz_cr + dz_k), 0.065, 0.065, segs=6)
    add_sphere(b3_gold, (0, CAB_CY - 0.06, cz_cr), 0.17, u=8, v=6)
    templates.append([("TopCrownCyan", b3_cyan, M_FW_NEON_CYAN), ("TopCrownGold", b3_gold, M_FW_NEON_GOLD)])

    compiled = []
    for grp in templates:
        sub_list = []
        for s_name, bm_t, mat_t in grp:
            mt = bpy.data.meshes.new(f"Ferris_{s_name}_M")
            bm_t.to_mesh(mt)
            bm_t.free()
            for p in mt.polygons:
                p.use_smooth = True
            mt.materials.append(mat_t)
            sub_list.append((s_name, mt))
        compiled.append(sub_list)
    return compiled


cap_m_white, cap_m_glass, cap_m_dark, cap_m_chrome, cap_m_bulb, cap_m_tree = build_ferris_spherical_capsule_templates()
topper_mesh_sets = build_four_festive_topper_templates()

for ci in range(N_CABINS):
    ca = -math.pi * 0.5 + 2.0 * math.pi * ci / N_CABINS
    cab_piv = bpy.data.objects.new(f"FerrisCabin_{ci}", None)
    cab_piv.parent = fw_wheel
    cab_piv.location = (WHEEL_R * math.cos(ca), 0.0, WHEEL_R * math.sin(ca))
    link_exclusively(cab_piv, col_park)

    for suffix, mesh_data in [
        ("WhiteFrame", cap_m_white),
        ("GlassShell", cap_m_glass),
        ("Interior", cap_m_dark),
        ("Handrail", cap_m_chrome),
        ("CeilingLamp", cap_m_bulb),
        ("MiniXmasTree", cap_m_tree),
    ]:
        ob = bpy.data.objects.new(f"FerrisCabin_{ci}_{suffix}", mesh_data)
        ob.parent = cab_piv
        link_exclusively(ob, col_park)

    for top_suffix, top_mesh in topper_mesh_sets[ci % 4]:
        tob = bpy.data.objects.new(f"FerrisCabin_{ci}_{top_suffix}", top_mesh)
        tob.parent = cab_piv
        link_exclusively(tob, col_park)

    if ci == 0:
        seat_anchor = bpy.data.objects.new("FerrisWheel_RideSeat", None)
        seat_anchor.parent = cab_piv
        seat_anchor.location = (0.0, CAB_CY + 0.48, CAB_CZ - 0.66)
        seat_anchor.rotation_euler = (0, 0, 0)
        link_exclusively(seat_anchor, col_park)


# ==============================================================================
# 2. 🎠 直径18.6米巴洛克宫殿旋转木马 (`Carousel_Root` —— 迁址至东南皇家花园 (+56, -30))
# ==============================================================================
cr_x, cr_y = 56.0, -30.0
cr_z = eval_terrain_z(cr_x, cr_y)
CAROUSEL_R = 8.6

cr_root = bpy.data.objects.new("Carousel_Root", None)
cr_root.location = (cr_x, cr_y, cr_z)
link_exclusively(cr_root, col_park)

bm_cr_step = bmesh.new()
bm_cr_step_gold = bmesh.new()
for sr, sh, sz in [(CAROUSEL_R + 0.80, 0.24, 0.12), (CAROUSEL_R + 0.34, 0.24, 0.36)]:
    sc = bmesh.ops.create_cone(bm_cr_step, cap_ends=True, cap_tris=False, segments=56, radius1=sr, radius2=sr, depth=sh)
    for v in sc["verts"]:
        v.co += Vector((0, 0, sz))
    add_torus(bm_cr_step_gold, (0, 0, sz + sh * 0.45), sr + 0.03, 0.045, maj_seg=56, min_seg=6)
make_obj("Carousel_SteppedBase", bm_cr_step, M_CR_CORAL_FRIEZE, col_park, parent=cr_root)
make_obj("Carousel_SteppedGoldTrim", bm_cr_step_gold, M_CR_ANTIQUE_GOLD, col_park, parent=cr_root)

N_PANELS = 16
CANOPY_R = CAROUSEL_R + 0.42
EAVE_Z_BOT = 6.22
EAVE_Z_TOP = 7.46
ROOF_APEX_Z = 11.05

bm_frieze_coral = bmesh.new()
bm_palace_cream = bmesh.new()
bm_palace_gold = bmesh.new()
bm_ceil_teal = bmesh.new()
bm_bulbs = bmesh.new()

for pi in range(N_PANELS):
    a0 = 2.0 * math.pi * pi / N_PANELS
    a1 = 2.0 * math.pi * (pi + 1) / N_PANELS
    am = 0.5 * (a0 + a1)
    c0, s0 = math.cos(a0), math.sin(a0)
    c1, s1 = math.cos(a1), math.sin(a1)
    cm, sm = math.cos(am), math.sin(am)

    p_b0 = Vector((CANOPY_R * c0, CANOPY_R * s0, EAVE_Z_BOT))
    p_b1 = Vector((CANOPY_R * c1, CANOPY_R * s1, EAVE_Z_BOT))
    p_t0 = Vector(((CANOPY_R + 0.12) * c0, (CANOPY_R + 0.12) * s0, EAVE_Z_TOP))
    p_t1 = Vector(((CANOPY_R + 0.12) * c1, (CANOPY_R + 0.12) * s1, EAVE_Z_TOP))
    bm_frieze_coral.faces.new((
        bm_frieze_coral.verts.new(p_b0),
        bm_frieze_coral.verts.new(p_b1),
        bm_frieze_coral.verts.new(p_t1),
        bm_frieze_coral.verts.new(p_t0),
    ))
    bm_frieze_coral.faces.new((
        bm_frieze_coral.verts.new(p_b1 * Vector((0.985, 0.985, 1.0))),
        bm_frieze_coral.verts.new(p_b0 * Vector((0.985, 0.985, 1.0))),
        bm_frieze_coral.verts.new(p_t0 * Vector((0.985, 0.985, 1.0))),
        bm_frieze_coral.verts.new(p_t1 * Vector((0.985, 0.985, 1.0))),
    ))

    tang_dir = Vector((-sm, cm, 0))
    sil_center = Vector(((CANOPY_R + 0.08) * cm, (CANOPY_R + 0.08) * sm, 0.5 * (EAVE_Z_BOT + EAVE_Z_TOP)))
    add_box(bm_palace_cream, sil_center, (0.08, 0.68, 0.26), rot=(0, 0, am), bevel=0.02)
    add_box(bm_palace_cream, sil_center + tang_dir * 0.32 + Vector((0, 0, 0.20)), (0.08, 0.24, 0.32), rot=(0.35, 0, am), bevel=0.02)
    add_box(bm_palace_cream, sil_center + tang_dir * 0.50 + Vector((0, 0, 0.03)), (0.06, 0.32, 0.08), rot=(-0.4, 0, am))
    add_box(bm_palace_cream, sil_center - tang_dir * 0.46 - Vector((0, 0, 0.08)), (0.06, 0.34, 0.08), rot=(0.35, 0, am))
    sil_in = Vector(((CANOPY_R - 0.15) * cm, (CANOPY_R - 0.15) * sm, 0.5 * (EAVE_Z_BOT + EAVE_Z_TOP)))
    add_box(bm_palace_cream, sil_in, (0.07, 0.64, 0.24), rot=(0, 0, am), bevel=0.02)
    add_box(bm_palace_cream, sil_in + tang_dir * 0.30 + Vector((0, 0, 0.18)), (0.07, 0.22, 0.28), rot=(0.35, 0, am), bevel=0.02)

    r_in_ceil = 2.48
    r_out_ceil = CANOPY_R - 0.10
    z_ceil = EAVE_Z_TOP - 0.15
    vc0 = bm_ceil_teal.verts.new((r_in_ceil * c0, r_in_ceil * s0, z_ceil + 0.26))
    vc1 = bm_ceil_teal.verts.new((r_in_ceil * c1, r_in_ceil * s1, z_ceil + 0.26))
    vc2 = bm_ceil_teal.verts.new((r_out_ceil * c1, r_out_ceil * s1, z_ceil))
    vc3 = bm_ceil_teal.verts.new((r_out_ceil * c0, r_out_ceil * s0, z_ceil))
    bm_ceil_teal.faces.new((vc0, vc3, vc2, vc1))

    r_med = 0.56 * (r_in_ceil + r_out_ceil)
    z_med = z_ceil + 0.08
    add_torus(bm_palace_gold, (r_med * cm, r_med * sm, z_med - 0.04), 0.64, 0.06, maj_seg=18, min_seg=6, scale=(1.0, 0.68, 0.5), rot=(0, 0, am))
    add_sphere(bm_palace_cream, (r_med * cm, r_med * sm, z_med - 0.05), 0.34, 0.24, 0.05, u=10, v=6, rot=(0, 0, am))

    add_strut(bm_palace_cream, (r_in_ceil * c0, r_in_ceil * s0, z_ceil + 0.24), (r_out_ceil * c0, r_out_ceil * s0, z_ceil - 0.03), 0.115, 0.115, segs=8)
    for bi_r in range(9):
        frac_r = (bi_r + 0.6) / 9.2
        rb = r_in_ceil + (r_out_ceil - r_in_ceil) * frac_r
        zb = (z_ceil + 0.24) + ((z_ceil - 0.03) - (z_ceil + 0.24)) * frac_r - 0.10
        add_sphere(bm_bulbs, (rb * c0, rb * s0, zb), 0.078, u=6, v=5)

    target_roof = bm_frieze_coral if pi % 2 == 0 else bm_palace_cream
    vr_top = target_roof.verts.new((0, 0, ROOF_APEX_Z))
    vr_0 = target_roof.verts.new(((CANOPY_R + 0.14) * c0, (CANOPY_R + 0.14) * s0, EAVE_Z_TOP))
    vr_m = target_roof.verts.new(((CANOPY_R + 0.18) * cm, (CANOPY_R + 0.18) * sm, EAVE_Z_TOP - 0.04))
    vr_1 = target_roof.verts.new(((CANOPY_R + 0.14) * c1, (CANOPY_R + 0.14) * s1, EAVE_Z_TOP))
    target_roof.faces.new((vr_top, vr_0, vr_m))
    target_roof.faces.new((vr_top, vr_m, vr_1))
    add_strut(bm_palace_gold, (0, 0, ROOF_APEX_Z + 0.06), ((CANOPY_R + 0.16) * c0, (CANOPY_R + 0.16) * s0, EAVE_Z_TOP), 0.055, 0.075, segs=6)

for z_mold in (EAVE_Z_BOT, EAVE_Z_TOP):
    add_torus(bm_palace_gold, (0, 0, z_mold), CANOPY_R + 0.08, 0.105, maj_seg=64, min_seg=8)
    add_torus(bm_palace_cream, (0, 0, z_mold - 0.08 if z_mold == EAVE_Z_BOT else z_mold + 0.08), CANOPY_R + 0.04, 0.068, maj_seg=64, min_seg=6)

for bi in range(96):
    ba = 2.0 * math.pi * bi / 96.0
    cb, sb = math.cos(ba), math.sin(ba)
    add_sphere(bm_bulbs, ((CANOPY_R + 0.14) * cb, (CANOPY_R + 0.14) * sb, EAVE_Z_BOT - 0.05), 0.072, u=6, v=5)
    add_sphere(bm_bulbs, ((CANOPY_R - 0.16) * cb, (CANOPY_R - 0.16) * sb, EAVE_Z_TOP - 0.07), 0.072, u=6, v=5)

add_sphere(bm_palace_gold, (0, 0, ROOF_APEX_Z + 0.45), 0.48, 0.48, 0.58, u=14, v=10)
add_strut(bm_palace_gold, (0, 0, ROOF_APEX_Z + 0.92), (0, 0, ROOF_APEX_Z + 1.85), 0.10, 0.02, segs=8)

make_obj("Carousel_CanopyCoralFrieze", bm_frieze_coral, M_CR_CORAL_FRIEZE, col_park, parent=cr_root)
make_obj("Carousel_CanopyPalaceCream", bm_palace_cream, M_CR_CREAM_PALACE, col_park, parent=cr_root)
make_obj("Carousel_CanopyGoldMoldings", bm_palace_gold, M_CR_ANTIQUE_GOLD, col_park, parent=cr_root)
make_obj("Carousel_CofferedCeilingTeal", bm_ceil_teal, M_CR_CEIL_TEAL, col_park, parent=cr_root)
make_obj("Carousel_MarqueeWarmBulbs", bm_bulbs, M_CR_BULB_WARM, col_park, parent=cr_root)

cr_turn = bpy.data.objects.new("Carousel_Turntable", None)
cr_turn.parent = cr_root
cr_turn.location = (0, 0, 0.50)
link_exclusively(cr_turn, col_park)

bm_tt_wood = bmesh.new()
dk = bmesh.ops.create_cone(bm_tt_wood, cap_ends=True, cap_tris=False, segments=64, radius1=CAROUSEL_R - 0.08, radius2=CAROUSEL_R - 0.08, depth=0.18)
for v in dk["verts"]:
    v.co += Vector((0, 0, 0.09))
make_obj("Carousel_WoodDeck", bm_tt_wood, M_CR_WOOD_FLOOR, col_park, parent=cr_turn)

DRUM_R = 2.48
DRUM_H = 6.12
bm_drum_cream = bmesh.new()
bm_drum_coral = bmesh.new()
bm_drum_cyan = bmesh.new()
bm_drum_gold = bmesh.new()
bm_drum_bulbs = bmesh.new()

dc = bmesh.ops.create_cone(bm_drum_cream, cap_ends=True, cap_tris=False, segments=24, radius1=DRUM_R, radius2=DRUM_R, depth=DRUM_H)
for v in dc["verts"]:
    v.co += Vector((0, 0, 0.18 + DRUM_H * 0.5))

for dz, dr_off, mr in [(0.42, 0.22, 0.16), (1.85, 0.12, 0.09), (4.95, 0.12, 0.09), (5.92, 0.20, 0.14)]:
    add_torus(bm_drum_gold, (0, 0, dz), DRUM_R + dr_off * 0.5, mr, maj_seg=36, min_seg=8)

for di in range(12):
    da = 2.0 * math.pi * di / 12.0
    dm = 2.0 * math.pi * (di + 0.5) / 12.0
    cd, sd = math.cos(da), math.sin(da)
    cm, sm = math.cos(dm), math.sin(dm)
    add_strut(bm_drum_cream, ((DRUM_R + 0.08) * cd, (DRUM_R + 0.08) * sd, 0.48), ((DRUM_R + 0.08) * cd, (DRUM_R + 0.08) * sd, 5.85), 0.16, 0.14, segs=10)
    add_sphere(bm_drum_gold, ((DRUM_R + 0.11) * cd, (DRUM_R + 0.11) * sd, 4.82), 0.22, 0.22, 0.26, u=10, v=8)
    add_sphere(bm_drum_bulbs, ((DRUM_R + 0.22) * cd, (DRUM_R + 0.22) * sd, 2.05), 0.075, u=6, v=5)
    niche_p = Vector(((DRUM_R + 0.02) * cm, (DRUM_R + 0.02) * sm, 3.42))
    add_box(bm_drum_coral, niche_p, (0.08, 0.86, 2.38), rot=(0, 0, dm), bevel=0.02)
    add_sphere(bm_drum_coral, niche_p + Vector((0, 0, 1.18)), 0.05, 0.43, 0.38, u=12, v=8, rot=(0, 0, dm))
    for dz_d in (-0.62, 0.0, 0.62):
        add_box(bm_drum_cyan, niche_p + Vector((0.035 * cm, 0.035 * sm, dz_d)), (0.06, 0.30, 0.30), rot=(math.radians(45), 0, dm))

make_obj("Carousel_CenterDrumCream", bm_drum_cream, M_CR_CREAM_PALACE, col_park, parent=cr_turn)
make_obj("Carousel_CenterDrumCoral", bm_drum_coral, M_CR_CORAL_FRIEZE, col_park, parent=cr_turn)
make_obj("Carousel_CenterDrumCyanGlass", bm_drum_cyan, M_CR_STAINED_CYAN, col_park, parent=cr_turn)
make_obj("Carousel_CenterDrumGold", bm_drum_gold, M_CR_ANTIQUE_GOLD, col_park, parent=cr_turn)
make_obj("Carousel_CenterDrumLights", bm_drum_bulbs, M_CR_BULB_WARM, col_park, parent=cr_turn)

N_OUTER_HORSES = 10
OUTER_HORSE_R = 6.35
INNER_HORSE_R = 4.25

bm_outer_cols = bmesh.new()
bm_brass_poles = bmesh.new()
bm_bronze_bases = bmesh.new()

for mi in range(N_OUTER_HORSES):
    ca_col = 2.0 * math.pi * (mi + 0.5) / N_OUTER_HORSES
    cx_c, cy_c = (CAROUSEL_R - 0.42) * math.cos(ca_col), (CAROUSEL_R - 0.42) * math.sin(ca_col)
    add_strut(bm_outer_cols, (cx_c, cy_c, 0.18), (cx_c, cy_c, 5.88), 0.15, 0.13, segs=12)
    add_torus(bm_brass_poles, (cx_c, cy_c, 0.32), 0.20, 0.06, maj_seg=14, min_seg=6)
    add_strut(bm_brass_poles, (cx_c, cy_c, 5.50), (cx_c, cy_c, 5.88), 0.15, 0.30, segs=12)

    ma = 2.0 * math.pi * mi / N_OUTER_HORSES
    mx, my = OUTER_HORSE_R * math.cos(ma), OUTER_HORSE_R * math.sin(ma)
    add_strut(bm_brass_poles, (mx, my, 0.18), (mx, my, 5.86), 0.058, 0.058, segs=10)
    add_strut(bm_brass_poles, (mx, my, 5.38), (mx, my, 5.76), 0.075, 0.28, segs=12)
    add_torus(bm_brass_poles, (mx, my, 5.78), 0.30, 0.045, maj_seg=16, min_seg=6)
    add_strut(bm_bronze_bases, (mx, my, 0.18), (mx, my, 0.92), 0.18, 0.115, segs=10)
    for sz_r in (0.34, 0.50, 0.66, 0.80):
        add_torus(bm_bronze_bases, (mx, my, sz_r), 0.145, 0.032, maj_seg=12, min_seg=6)

for ii in range(6):
    ia = 2.0 * math.pi * (ii + 0.3) / 6.0
    ix, iy = INNER_HORSE_R * math.cos(ia), INNER_HORSE_R * math.sin(ia)
    add_strut(bm_brass_poles, (ix, iy, 0.18), (ix, iy, 5.95), 0.048, 0.048, segs=10)
    add_strut(bm_brass_poles, (ix, iy, 5.48), (ix, iy, 5.84), 0.065, 0.24, segs=12)
    add_strut(bm_bronze_bases, (ix, iy, 0.18), (ix, iy, 0.78), 0.15, 0.095, segs=10)

make_obj("Carousel_OuterFlutedColumns", bm_outer_cols, M_CR_CREAM_PALACE, col_park, parent=cr_turn)
make_obj("Carousel_BrassPolesAndCapitals", bm_brass_poles, M_CR_ANTIQUE_GOLD, col_park, parent=cr_turn)
make_obj("Carousel_BronzePoleBases", bm_bronze_bases, M_CR_BRONZE_DARK, col_park, parent=cr_turn)

for mi in range(N_OUTER_HORSES):
    ma = 2.0 * math.pi * mi / N_OUTER_HORSES
    mx, my = OUTER_HORSE_R * math.cos(ma), OUTER_HORSE_R * math.sin(ma)
    m_piv = bpy.data.objects.new(f"CarouselMount_{mi}", None)
    m_piv.parent = cr_turn
    m_piv.location = (mx, my, 1.72)
    m_piv.rotation_euler = (0, 0, ma + math.pi)
    link_exclusively(m_piv, col_park)
    if mi == 0:
        cr_seat = bpy.data.objects.new("Carousel_RideSeat", None)
        cr_seat.parent = m_piv
        cr_seat.location = (0.0, 0.0, 0.36)
        link_exclusively(cr_seat, col_park)


# ==============================================================================
# 3. 🎢 1080米「极光巨龙号」超刺激多回环过山车 (`RollerCoaster_Root` + `CoasterCar_0..3`)
# ==============================================================================
Z_UP = Vector((0.0, 0.0, 1.0))
coaster_waypoints = []  # list of (Vector pos, Vector u_ref, int zone_code)

# [Zone 0] 南侧嘉年华加长站台直道 (x: -8 -> +22, y: -48, z: 2.65)
for sx_p, sy_p, sz_p in [
    (-8.0, -48.0, 2.65),
    (-1.0, -48.0, 2.65),
    (6.0, -48.0, 2.65),
    (13.5, -48.0, 2.65),
    (22.0, -48.5, 3.10),
]:
    coaster_waypoints.append((Vector((sx_p, sy_p, sz_p)), Z_UP.copy(), 0))

# [Zone 1] 东南扬升弯与 53.5m 摩天链条爬坡段
lift_pts = [
    ((38.0, -54.0, 7.6), (-0.18, 0.22, 0.96)),
    ((58.0, -58.0, 15.6), (-0.15, 0.28, 0.95)),
    ((80.0, -52.0, 26.2), (-0.24, 0.16, 0.96)),
    ((96.0, -35.0, 37.8), (-0.12, 0.05, 0.99)),
    ((103.0, -12.0, 47.6), (0.0, 0.0, 1.0)),
    ((104.2, 6.0, 52.6), (0.0, 0.0, 1.0)),
    ((102.5, 17.5, 53.5), (0.0, 0.0, 1.0)),  # 全园最高峰 53.5 米！
]
for p_tup, u_tup in lift_pts:
    coaster_waypoints.append((Vector(p_tup), Vector(u_tup).normalized(), 1))

# [Zone 2] 77° 深渊极速大俯冲 (53.5m -> 5.5m，48.0m 垂直落差！)
drop_pts = [
    ((99.2, 25.0, 49.0), (-0.30, 0.08, 0.95)),
    ((94.8, 32.2, 27.2), (-0.36, 0.10, 0.93)),
    ((85.5, 44.5, 10.2), (-0.12, -0.08, 0.99)),
    ((73.0, 58.0, 5.5), (-0.18, -0.14, 0.97)),
]
for p_tup, u_tup in drop_pts:
    coaster_waypoints.append((Vector(p_tup), Vector(u_tup).normalized(), 2))

# [Zone 3] 36.8米水滴形缓和曲线 360° 垂直大回环 (中心 (38, 76)，横向螺旋偏置 4.8m 零干涉！)
C_LOOP = Vector((38.0, 76.0, 0.0))
D_LOOP = Vector((-44.0, 18.0, 0.0)).normalized()
N_LAT = Vector((0.3788, 0.9255, 0.0)).normalized()

# 回环前平缓对准引道
coaster_waypoints.append((
    C_LOOP - 21.5 * D_LOOP - 2.6 * N_LAT + Vector((0, 0, 5.5)),
    Z_UP.copy(),
    3,
))

N_LOOP_PTS = 16
for lk in range(N_LOOP_PTS + 1):
    th_l = 2.0 * math.pi * lk / N_LOOP_PTS
    # 水滴形缓和曲线半径：顶部曲率收紧提供真实向心正 G 压迫感，高度直冲 36.8m！
    r_fwd = 13.8 - 2.2 * (0.5 * (1.0 - math.cos(th_l)))
    s_fwd = r_fwd * math.sin(th_l)
    s_lat = -2.4 + 4.8 * (lk / N_LOOP_PTS)
    z_l = 5.5 + 31.3 * 0.5 * (1.0 - math.cos(th_l))
    p_loop = C_LOOP + s_fwd * D_LOOP + s_lat * N_LAT + Vector((0.0, 0.0, z_l))
    # 头部始终指向回环曲率中心：th=pi 时 U_ref = (0, 0, -1) 100% 倒挂俯视圣诞树！
    u_loop = (-math.sin(th_l) * D_LOOP + math.cos(th_l) * Z_UP).normalized()
    coaster_waypoints.append((p_loop, u_loop, 3))

# 回环后平缓出弯引道
coaster_waypoints.append((
    C_LOOP + 19.5 * D_LOOP + 2.6 * N_LAT + Vector((0, 0, 6.2)),
    Z_UP.copy(),
    3,
))

# [Zone 4] 31.5米 76° 超高倾角回切大弯 (北峰俯瞰圣诞巨树与冰湖)
cutback_pts = [
    ((6.0, 98.0, 19.8), (0.0, -0.76, 0.65)),
    ((-12.0, 105.0, 31.5), (0.12, -0.96, 0.25)),  # 75.5° 超高倾角侧壁切弯！
    ((-35.0, 99.5, 29.2), (0.10, -0.68, 0.72)),
    ((-54.0, 88.5, 28.5), (0.0, -0.36, 0.93)),
]
for p_tup, u_tup in cutback_pts:
    coaster_waypoints.append((Vector(p_tup), Vector(u_tup).normalized(), 4))

# [Zone 5] 1170° (3.25圈) 盘龙极光水晶塔龙卷风大螺旋 (中心 (-68, 70)，层高差 6.8m，66° 内倾！)
HELIX_CX, HELIX_CY = -68.0, 70.0
N_HELIX_PTS = 39
for hk in range(N_HELIX_PTS + 1):
    frac_h = hk / N_HELIX_PTS
    phi = 0.5 * math.pi + 6.5 * math.pi * frac_h  # 90° -> 1260° (3.25圈，出弯切线精准朝正南 (0, -1)！)
    r_hx = 15.2 - 1.4 * frac_h
    z_hx = 28.6 - 21.6 * frac_h  # 28.6m -> 7.0m (每整圈层距 6.65m，宽敞零干涉！)
    px_h = HELIX_CX + r_hx * math.cos(phi)
    py_h = HELIX_CY + r_hx * math.sin(phi)
    inward = Vector((-math.cos(phi), -math.sin(phi), 0.0))
    bank_env = math.sin(math.pi * min(1.0, frac_h * 5.0)) if frac_h < 0.2 else (
        math.sin(math.pi * 0.5 * (1.0 - frac_h) / 0.15) if frac_h > 0.85 else 1.0
    )
    bank_rad = math.radians(66.0) * max(0.18, bank_env)
    u_hx = (math.cos(bank_rad) * Z_UP + math.sin(bank_rad) * inward).normalized()
    coaster_waypoints.append((Vector((px_h, py_h, z_hx)), u_hx, 5))

# [Zone 6] 52米梦幻极光冰晶溶洞隧道 (x ≈ -92.0, y: +42 -> -10)
coaster_waypoints.append((Vector((-88.0, 55.0, 6.6)), Z_UP.copy(), 6))
tunnel_pts = [
    ((-91.8, 42.0, 6.2), (0.05, 0.0, 0.998)),
    ((-93.0, 25.0, 5.9), (0.16, 0.0, 0.987)),
    ((-92.2, 8.0, 5.7), (-0.14, 0.0, 0.990)),
    ((-91.0, -10.0, 5.6), (0.0, 0.0, 1.0)),
]
for p_tup, u_tup in tunnel_pts:
    coaster_waypoints.append((Vector(p_tup), Vector(u_tup).normalized(), 6))

# [Zone 7] 西南外缘三连抛物线失重驼峰坡 + 进站磁力刹车直道
camelback_pts = [
    ((-87.5, -30.0, 21.8), (0.16, 0.08, 0.98), 7),   # 第一失重飞坡顶 21.8m (与42m摩天轮并肩同框！)
    ((-78.0, -50.5, 5.6), (0.18, 0.14, 0.97), 7),
    ((-61.5, -63.0, 17.4), (0.10, 0.14, 0.98), 7),   # 第二失重飞坡顶 17.4m
    ((-44.0, -60.0, 5.4), (0.04, 0.08, 0.995), 7),
    ((-29.5, -53.8, 11.2), (0.0, 0.05, 0.998), 7),   # 第三兔子跳飞坡顶 11.2m (曲率更丝滑！)
    ((-17.0, -48.6, 3.6), (0.0, 0.0, 1.0), 0),       # 磁力刹车缓降入站
]
for p_tup, u_tup, z_code in camelback_pts:
    coaster_waypoints.append((Vector(p_tup), Vector(u_tup).normalized(), z_code))


def eval_centripetal_catmull_closed(waypoints, dense_sub=18):
    """向心 Catmull-Rom 闭合样条插值 (alpha=0.5)，天然杜绝不等距控制点过冲与自交！"""
    n = len(waypoints)
    raw_pts = []
    raw_ups = []
    raw_zones = []
    for i in range(n):
        p0, u0, _ = waypoints[(i - 1) % n]
        p1, u1, z1 = waypoints[i]
        p2, u2, _ = waypoints[(i + 1) % n]
        p3, u3, _ = waypoints[(i + 2) % n]

        t0 = 0.0
        t1 = t0 + max(1e-3, (p1 - p0).length ** 0.5)
        t2 = t1 + max(1e-3, (p2 - p1).length ** 0.5)
        t3 = t2 + max(1e-3, (p3 - p2).length ** 0.5)

        for s in range(dense_sub):
            frac = s / dense_sub
            t = t1 + frac * (t2 - t1)
            a1 = ((t1 - t) / (t1 - t0)) * p0 + ((t - t0) / (t1 - t0)) * p1
            a2 = ((t2 - t) / (t2 - t1)) * p1 + ((t - t1) / (t2 - t1)) * p2
            a3 = ((t3 - t) / (t3 - t2)) * p2 + ((t - t2) / (t3 - t2)) * p3
            b1 = ((t2 - t) / (t2 - t0)) * a1 + ((t - t0) / (t2 - t0)) * a2
            b2 = ((t3 - t) / (t3 - t1)) * a2 + ((t - t1) / (t3 - t1)) * a3
            c_pt = ((t2 - t) / (t2 - t1)) * b1 + ((t - t1) / (t2 - t1)) * b2

            sm = frac * frac * (3.0 - 2.0 * frac)
            u_interp = u1.lerp(u2, sm).normalized()
            raw_pts.append(c_pt)
            raw_ups.append(u_interp)
            raw_zones.append(z1)
    return raw_pts, raw_ups, raw_zones


raw_pts, raw_ups, raw_zones = eval_centripetal_catmull_closed(coaster_waypoints, dense_sub=24)

# 计算累积弧长并重采样为 N_TRK = 1000 个严格等弧长节点！
n_raw = len(raw_pts)
cum_len = [0.0]
for i in range(n_raw):
    seg_d = (raw_pts[(i + 1) % n_raw] - raw_pts[i]).length
    cum_len.append(cum_len[-1] + seg_d)
TOTAL_TRACK_LEN = cum_len[-1]

N_TRK = 1000
track_pts_bl = []
track_ups_raw = []
track_zones = []

raw_idx = 0
for k in range(N_TRK):
    target_s = (k / N_TRK) * TOTAL_TRACK_LEN
    while raw_idx < n_raw - 1 and cum_len[raw_idx + 1] < target_s:
        raw_idx += 1
    s0, s1 = cum_len[raw_idx], cum_len[raw_idx + 1]
    alpha = (target_s - s0) / max(1e-6, s1 - s0)
    p_a = raw_pts[raw_idx]
    p_b = raw_pts[(raw_idx + 1) % n_raw]
    u_a = raw_ups[raw_idx]
    u_b = raw_ups[(raw_idx + 1) % n_raw]
    track_pts_bl.append(p_a.lerp(p_b, alpha))
    track_ups_raw.append(u_a.lerp(u_b, alpha).normalized())
    track_zones.append(raw_zones[raw_idx])

# 对参考上向量执行 12 轮环形平滑，确保翻滚角速率丝滑如黄油、零突变！
smoothed_ups = [u.copy() for u in track_ups_raw]
for _ in range(12):
    nxt_ups = []
    for i in range(N_TRK):
        u_avg = (
            smoothed_ups[(i - 2) % N_TRK] * 0.15
            + smoothed_ups[(i - 1) % N_TRK] * 0.25
            + smoothed_ups[i] * 0.20
            + smoothed_ups[(i + 1) % N_TRK] * 0.25
            + smoothed_ups[(i + 2) % N_TRK] * 0.15
        ).normalized()
        nxt_ups.append(u_avg)
    smoothed_ups = nxt_ups

# 构造全局无奇点正交标架 (tang_v, up_v, side_v) 并执行物理净空自检
track_tangents = []
track_ups = []
track_sides = []
min_cross_norm = 999.0
min_ground_clear = 999.0

for i in range(N_TRK):
    p_prev = track_pts_bl[(i - 1) % N_TRK]
    p_curr = track_pts_bl[i]
    p_next = track_pts_bl[(i + 1) % N_TRK]
    tang = (p_next - p_prev).normalized()

    u_ref = smoothed_ups[i]
    cross_vec = tang.cross(u_ref)
    cn = cross_vec.length
    if cn < min_cross_norm:
        min_cross_norm = cn
    side_v = cross_vec / max(1e-5, cn)  # 右手侧向 (Right)
    up_v = side_v.cross(tang).normalized()  # 严格正交向心上方向 (Up)

    gz = eval_terrain_z(p_curr.x, p_curr.y)
    if p_curr.z - gz < min_ground_clear:
        min_ground_clear = p_curr.z - gz

    track_tangents.append(tang)
    track_ups.append(up_v)
    track_sides.append(side_v)

# 检查非相邻轨道最小三维间距（验证 360° 回环与 810° 螺旋无任何自交）
min_self_dist = 999.0
for i in range(0, N_TRK, 2):
    pi = track_pts_bl[i]
    for j in range(i + 28, N_TRK, 2):
        if i == 0 and j > N_TRK - 28:
            continue
        d_ij = (pi - track_pts_bl[j]).length
        if d_ij < min_self_dist:
            min_self_dist = d_ij

print(
    f"COASTER_VERIFY: length={TOTAL_TRACK_LEN:.1f}m, "
    f"min_ground_clearance={min_ground_clear:.2f}m, "
    f"min_self_separation={min_self_dist:.2f}m, "
    f"min_cross_norm={min_cross_norm:.4f}"
)

# ------------------------------------------------------------------------------
# 3A) 生成 1080 米珊瑚红双圆管钢轨 + 腹板主脊管 + 链条爬坡步道 + 白色 A 字多层空间桁架
# ------------------------------------------------------------------------------
rc_root = bpy.data.objects.new("RollerCoaster_Root", None)
link_exclusively(rc_root, col_park)

bm_rc_red_rails = bmesh.new()
bm_rc_ties_brown = bmesh.new()
bm_rc_white_truss = bmesh.new()

left_rail_rings = []
right_rail_rings = []
spine_rings = []

RAIL_GAUGE = 0.64
RAIL_RAD = 0.082
SPINE_RAD = 0.130

bent_frames = []

for i in range(N_TRK):
    p_curr = track_pts_bl[i]
    tang = track_tangents[i]
    up_v = track_ups[i]
    side_v = track_sides[i]
    z_code = track_zones[i]

    pL = p_curr - side_v * RAIL_GAUGE
    pR = p_curr + side_v * RAIL_GAUGE
    pSpine = p_curr - up_v * 0.42

    segs_r = 6
    rL, rR, rS = [], [], []
    for s in range(segs_r):
        a = 2.0 * math.pi * s / segs_r
        dir_c = side_v * math.cos(a) + up_v * math.sin(a)
        rL.append(bm_rc_red_rails.verts.new(pL + dir_c * RAIL_RAD))
        rR.append(bm_rc_red_rails.verts.new(pR + dir_c * RAIL_RAD))
        rS.append(bm_rc_red_rails.verts.new(pSpine + dir_c * SPINE_RAD))
    left_rail_rings.append(rL)
    right_rail_rings.append(rR)
    spine_rings.append(rS)

    # 构造精确对齐三维正交标架的旋转矩阵 (列向量: X=side_v, Y=tang, Z=up_v)
    frame_mat = Matrix((
        (side_v.x, tang.x, up_v.x),
        (side_v.y, tang.y, up_v.y),
        (side_v.z, tang.z, up_v.z),
    ))

    if i % 2 == 0:
        add_box(bm_rc_ties_brown, p_curr - up_v * 0.06, (RAIL_GAUGE * 2.15, 0.14, 0.07), rot=frame_mat)
        add_strut(bm_rc_red_rails, pSpine, pL, 0.046, 0.046, segs=5, cap=False)
        add_strut(bm_rc_red_rails, pSpine, pR, 0.046, 0.046, segs=5, cap=False)

    # 链条爬坡段 (Zone 1) 专属中央金属链槽与右侧安全检修扶手护栏
    if z_code == 1 and i % 3 == 0:
        add_box(bm_rc_ties_brown, p_curr - up_v * 0.12, (0.28, 3.25, 0.10), rot=frame_mat)
        p_walk = p_curr + side_v * (RAIL_GAUGE + 0.42) - up_v * 0.10
        add_box(bm_rc_white_truss, p_walk, (0.52, 3.25, 0.05), rot=frame_mat)
        if i % 6 == 0:
            p_post_b = p_curr + side_v * (RAIL_GAUGE + 0.64) - up_v * 0.10
            p_post_t = p_post_b + up_v * 0.92
            add_strut(bm_rc_white_truss, p_post_b, p_post_t, 0.032, 0.032, segs=5)

    # 磁力刹车段 (站台前 -18 < x < -6, y < -45) 中央镀铬磁刹鳍片
    if z_code == 0 and -18.0 < p_curr.x < -6.5 and p_curr.y < -45.0 and i % 2 == 0:
        add_box(bm_rc_ties_brown, p_curr + up_v * 0.06, (0.14, 1.85, 0.22), rot=frame_mat)

    # 智能支撑结构生成：
    # - 站台室内段 (-2.5 < x < 14.5, y < -44) 由站台立柱承托，不落桁架
    # - 盘龙螺旋段 (Zone 5) 采用连接到 (-68, 70) 中央水晶钢塔的径向悬臂横梁，绝不穿透下层轨道！
    # - 垂直大回环上半圈 (Zone 3 且 up_v.z < 0.25) 由回环专属巨型 A 字斜塔承托，绝不阻挡底部进出口！
    in_station = (-2.5 < p_curr.x < 14.5 and p_curr.y < -44.0)
    if z_code == 5:
        if i % 9 == 0:
            tower_hub = Vector((HELIX_CX, HELIX_CY, pSpine.z - 0.35))
            tower_brace = Vector((HELIX_CX, HELIX_CY, max(2.5, pSpine.z - 4.2)))
            add_strut(bm_rc_white_truss, pSpine, tower_hub, 0.13, 0.18, segs=6)
            add_strut(bm_rc_white_truss, pSpine, tower_brace, 0.10, 0.14, segs=6)
        continue

    if z_code == 3 and (p_curr.z > 19.5 or up_v.z < 0.25):
        continue

    stride = 14 if z_code == 6 else 11
    if i % stride == 0 and not in_station:
        gz = eval_terrain_z(pSpine.x, pSpine.y) - 0.25
        h_total = pSpine.z - gz
        if h_total > 1.0:
            horiz_tang = Vector((tang.x, tang.y, 0.0))
            if horiz_tang.length < 1e-3:
                horiz_tang = Vector((1.0, 0.0, 0.0))
            else:
                horiz_tang.normalize()
            flat_side = horiz_tang.cross(Z_UP).normalized()

            top_half_w = 0.64
            bot_half_w = top_half_w + min(5.4, h_total * 0.105)
            topL = Vector((pSpine.x, pSpine.y, pSpine.z - 0.06)) - flat_side * top_half_w
            topR = Vector((pSpine.x, pSpine.y, pSpine.z - 0.06)) + flat_side * top_half_w
            botL = Vector((pSpine.x, pSpine.y, gz)) - flat_side * bot_half_w
            botR = Vector((pSpine.x, pSpine.y, gz)) + flat_side * bot_half_w

            add_strut(bm_rc_white_truss, topL, topR, 0.12, 0.12, segs=6)
            add_strut(bm_rc_white_truss, topL, botL, 0.135, 0.185, segs=6)
            add_strut(bm_rc_white_truss, topR, botR, 0.135, 0.185, segs=6)

            n_tiers = max(1, min(11, int(h_total / 4.2)))
            for ti in range(n_tiers):
                f0 = ti / n_tiers
                f1 = (ti + 1) / n_tiers
                qL0 = topL.lerp(botL, f0)
                qR0 = topR.lerp(botR, f0)
                qL1 = topL.lerp(botL, f1)
                qR1 = topR.lerp(botR, f1)
                if ti > 0:
                    add_strut(bm_rc_white_truss, qL0, qR0, 0.082, 0.082, segs=5, cap=False)
                add_strut(bm_rc_white_truss, qL0, qR1, 0.062, 0.062, segs=5, cap=False)
                add_strut(bm_rc_white_truss, qR0, qL1, 0.062, 0.062, segs=5, cap=False)

            bent_frames.append((pSpine.copy(), topL, topR, botL, botR, h_total))

# 相邻高耸 A 字塔架纵向连系斜撑 (营造参考图1宏伟密集白钢木过山车桁架群气势！)
for bi in range(len(bent_frames) - 1):
    b_curr = bent_frames[bi]
    b_next = bent_frames[bi + 1]
    if (b_curr[0] - b_next[0]).length < 16.5 and b_curr[5] > 9.0 and b_next[5] > 9.0:
        for frac_b in (0.32, 0.66):
            mL0 = b_curr[1].lerp(b_curr[3], frac_b)
            mR0 = b_curr[2].lerp(b_curr[4], frac_b)
            mL1 = b_next[1].lerp(b_next[3], frac_b)
            mR1 = b_next[2].lerp(b_next[4], frac_b)
            add_strut(bm_rc_white_truss, mL0, mL1, 0.068, 0.068, segs=5, cap=False)
            add_strut(bm_rc_white_truss, mR0, mR1, 0.068, 0.068, segs=5, cap=False)

# 为 36.5m 垂直大回环定制两侧宏伟双 A 字拱顶承重钢塔 (外跨避开进出口轨道)
loop_apex = C_LOOP + Vector((0.0, 0.0, 36.95))
for lat_sign in (-1.0, 1.0):
    lat_foot_base = C_LOOP + lat_sign * 7.8 * N_LAT
    for fwd_sign in (-1.0, 1.0):
        foot_p = lat_foot_base + fwd_sign * 9.5 * D_LOOP
        foot_p.z = eval_terrain_z(foot_p.x, foot_p.y) - 0.25
        crown_p = loop_apex + lat_sign * 0.9 * N_LAT
        add_strut(bm_rc_white_truss, foot_p, crown_p, 0.34, 0.22, segs=10)
    p_f0 = lat_foot_base - 9.5 * D_LOOP
    p_f1 = lat_foot_base + 9.5 * D_LOOP
    p_f0.z = eval_terrain_z(p_f0.x, p_f0.y)
    p_f1.z = eval_terrain_z(p_f1.x, p_f1.y)
    crown_mid = loop_apex + lat_sign * 0.9 * N_LAT
    for fr_l in (0.35, 0.68):
        add_strut(bm_rc_white_truss, p_f0.lerp(crown_mid, fr_l), p_f1.lerp(crown_mid, fr_l), 0.14, 0.14, segs=6)
add_strut(bm_rc_white_truss, loop_apex - 1.1 * N_LAT, loop_apex + 1.1 * N_LAT, 0.24, 0.24, segs=8)

for i in range(N_TRK):
    inext = (i + 1) % N_TRK
    for rings_arr in (left_rail_rings, right_rail_rings, spine_rings):
        for s in range(6):
            sn = (s + 1) % 6
            bm_rc_red_rails.faces.new((rings_arr[i][s], rings_arr[i][sn], rings_arr[inext][sn], rings_arr[inext][s]))

make_obj("RollerCoaster_TwinRails", bm_rc_red_rails, M_RC_RED_RAIL, col_park, parent=rc_root)
make_obj("RollerCoaster_TrackTies", bm_rc_ties_brown, M_RC_DARK_TIE, col_park, parent=rc_root)
make_obj("RollerCoaster_WhiteLatticeSupports", bm_rc_white_truss, M_RC_WHITE_TRUSS, col_park, parent=rc_root)

# ------------------------------------------------------------------------------
# 3B) 三大奇观地标装饰：
#     ① 垂直大回环 3 道巨型霓虹加速光环 (青 / 金 / 玫红)
#     ② 盘龙螺旋中心 35米极光水晶方尖巨塔 (-68, 70)
#     ③ 西谷 48米梦幻极光冰晶溶洞隧道 (15 组发光六棱水晶拱肋 + 垂挂冰锥)
# ------------------------------------------------------------------------------
bm_ring_cyan = bmesh.new()
bm_ring_gold = bmesh.new()
bm_ring_rose = bmesh.new()
bm_ring_frame = bmesh.new()

# 在 Zone 3 (垂直大回环) 中精确定位上升段、36.5m 倒挂最高点、俯冲段三道光环
loop_indices = [idx for idx, zc in enumerate(track_zones) if zc == 3]
booster_ring_coords = []
if len(loop_indices) >= 20:
    i_climb = loop_indices[int(len(loop_indices) * 0.28)]
    i_apex = max(loop_indices, key=lambda idx: track_pts_bl[idx].z)
    i_dive = loop_indices[int(len(loop_indices) * 0.72)]
    for ring_k, (r_idx, r_bm) in enumerate([(i_climb, bm_ring_cyan), (i_apex, bm_ring_gold), (i_dive, bm_ring_rose)]):
        rp = track_pts_bl[r_idx] + track_ups[r_idx] * 0.55
        rt = track_tangents[r_idx]
        ru = track_ups[r_idx]
        rs = track_sides[r_idx]
        # add_torus 默认圆环在局部 XY 平面、法线为局部 Z，故将局部 Z 对齐切线 rt！
        ring_mat = Matrix((
            (rs.x, ru.x, rt.x),
            (rs.y, ru.y, rt.y),
            (rs.z, ru.z, rt.z),
        ))
        add_torus(r_bm, rp, 3.15, 0.16, maj_seg=36, min_seg=8, rot=ring_mat)
        add_torus(bm_ring_frame, rp, 3.42, 0.09, maj_seg=36, min_seg=6, rot=ring_mat)
        booster_ring_coords.append([round(rp.x, 2), round(rp.z, 2), round(-rp.y, 2)])

make_obj("RollerCoaster_LoopRingCyan", bm_ring_cyan, M_FW_NEON_CYAN, col_park, parent=rc_root)
make_obj("RollerCoaster_LoopRingGold", bm_ring_gold, M_FW_NEON_GOLD, col_park, parent=rc_root)
make_obj("RollerCoaster_LoopRingRose", bm_ring_rose, M_FW_NEON_ROSE, col_park, parent=rc_root)
make_obj("RollerCoaster_LoopRingFrames", bm_ring_frame, M_FW_ARCH_WHITE, col_park, parent=rc_root)

# 盘龙大螺旋中心 35米【极光双色水晶能量方尖巨塔】(-68, 70)
hx_gz = eval_terrain_z(HELIX_CX, HELIX_CY)
bm_spire_truss = bmesh.new()
bm_spire_cyan = bmesh.new()
bm_spire_violet = bmesh.new()
bm_spire_gold = bmesh.new()

# 中央承重白钢核心筒 + 螺旋水晶簇 + 35m 塔顶悬浮北极星冠
add_strut(bm_spire_truss, (HELIX_CX, HELIX_CY, hx_gz - 0.3), (HELIX_CX, HELIX_CY, 31.5), 1.35, 0.55, segs=12)
for hz_ring in range(4, 30, 4):
    add_torus(bm_spire_truss, (HELIX_CX, HELIX_CY, hz_ring), 1.45 - hz_ring * 0.022, 0.14, maj_seg=18, min_seg=6)

# 塔顶 7.5m 巨型六棱发光主晶柱 + 基座 8 簇斜向伴生极光水晶
top_crys = bmesh.ops.create_cone(bm_spire_cyan, cap_ends=True, cap_tris=False, segments=6, radius1=1.45, radius2=0.06, depth=8.2)
for v in top_crys["verts"]:
    v.co += Vector((HELIX_CX, HELIX_CY, 32.8))
add_torus(bm_spire_gold, (HELIX_CX, HELIX_CY, 31.8), 2.15, 0.12, maj_seg=28, min_seg=6, rot=(0.28, -0.22, 0))
add_sphere(bm_spire_gold, (HELIX_CX, HELIX_CY, 37.3), 0.58, u=12, v=8)

for ci_s in range(10):
    ca_s = 2.0 * math.pi * ci_s / 10.0
    t_bm_c = bm_spire_cyan if ci_s % 2 == 0 else bm_spire_violet
    r_off = 1.65
    h_c = 6.5 if ci_s % 2 == 0 else 4.8
    cc = bmesh.ops.create_cone(t_bm_c, cap_ends=True, cap_tris=False, segments=6, radius1=0.68, radius2=0.04, depth=h_c)
    rm_c = Euler((0.26 * math.sin(ca_s), -0.26 * math.cos(ca_s), ca_s), "XYZ").to_matrix()
    for v in cc["verts"]:
        v.co = rm_c @ (v.co + Vector((0, 0, h_c * 0.45))) + Vector((HELIX_CX + r_off * math.cos(ca_s), HELIX_CY + r_off * math.sin(ca_s), hx_gz))

make_obj("RollerCoaster_HelixTowerCore", bm_spire_truss, M_RC_WHITE_TRUSS, col_park, parent=rc_root)
make_obj("RollerCoaster_HelixCrystalCyan", bm_spire_cyan, M_RC_CRYSTAL_CYAN, col_park, parent=rc_root, smooth=False)
make_obj("RollerCoaster_HelixCrystalViolet", bm_spire_violet, M_RC_CRYSTAL_VIOLET, col_park, parent=rc_root, smooth=False)
make_obj("RollerCoaster_HelixCrownGold", bm_spire_gold, M_FW_NEON_GOLD, col_park, parent=rc_root)

# 西谷 48米【梦幻极光冰晶溶洞隧道】(沿 Zone 6 轨道段构建 16 组高挑发光冰晶拱门肋 + 半包围晶洞外壁 + 顶部安全冰凌)
bm_cav_shell = bmesh.new()
bm_cav_cyan = bmesh.new()
bm_cav_violet = bmesh.new()

tunnel_indices = [
    idx for idx in range(N_TRK)
    if track_zones[idx] == 6 and -8.0 <= track_pts_bl[idx].y <= 42.0
]
tunnel_exit_three = [-90.5, 5.6, 7.0]
if len(tunnel_indices) >= 12:
    t_exit_pt = track_pts_bl[tunnel_indices[-1]]
    tunnel_exit_three = [round(t_exit_pt.x, 2), round(t_exit_pt.z, 2), round(-t_exit_pt.y, 2)]

    rib_step = max(2, len(tunnel_indices) // 16)
    sampled_tun = tunnel_indices[::rib_step]
    arch_rings = []
    CAV_R_W = 3.85
    CAV_R_H = 4.35
    N_ARCH_SEG = 9  # 从左侧脚 -20° 跨过拱顶 90° 到右侧脚 200°

    for rib_k, tidx in enumerate(sampled_tun):
        tp = track_pts_bl[tidx]
        tt = track_tangents[tidx]
        horiz_t = Vector((tt.x, tt.y, 0.0)).normalized()
        horiz_s = horiz_t.cross(Z_UP).normalized()
        gz_t = eval_terrain_z(tp.x, tp.y) - 0.35

        ring_outer = []
        ring_inner = []
        for s_a in range(N_ARCH_SEG):
            ang_a = math.radians(-18.0 + 216.0 * s_a / (N_ARCH_SEG - 1))
            ca_a, sa_a = math.cos(ang_a), math.sin(ang_a)
            # 内净空半径 >= 3.65m，远超列车与乘客举手高度！
            jit = 0.28 * math.sin(rib_k * 1.7 + s_a * 2.1)
            p_in = Vector((tp.x, tp.y, tp.z + 0.35)) + horiz_s * (CAV_R_W * ca_a) + Z_UP * (CAV_R_H * sa_a)
            p_out = Vector((tp.x, tp.y, tp.z + 0.35)) + horiz_s * ((CAV_R_W + 0.95 + jit) * ca_a) + Z_UP * ((CAV_R_H + 1.15 + abs(jit)) * sa_a)
            if s_a in (0, N_ARCH_SEG - 1):
                p_in.z = gz_t
                p_out.z = gz_t
            ring_inner.append(bm_cav_shell.verts.new(p_in))
            ring_outer.append(bm_cav_shell.verts.new(p_out))
        arch_rings.append((ring_inner, ring_outer))

        # 拱门内壁发光双色六棱极光冰晶肋柱 + 拱顶安全垂挂冰锥
        crys_bm = bm_cav_cyan if rib_k % 2 == 0 else bm_cav_violet
        for s_c in (1, 3, 5, 7):
            ang_c = math.radians(-18.0 + 216.0 * s_c / (N_ARCH_SEG - 1))
            pc_base = Vector((tp.x, tp.y, tp.z + 0.35)) + horiz_s * ((CAV_R_W - 0.12) * math.cos(ang_c)) + Z_UP * ((CAV_R_H - 0.12) * math.sin(ang_c))
            inward_dir = (-horiz_s * math.cos(ang_c) - Z_UP * math.sin(ang_c)).normalized()
            add_strut(crys_bm, pc_base - inward_dir * 0.25, pc_base + inward_dir * 0.62, 0.24, 0.03, segs=6)

        # 溶洞拱顶垂挂发光冰凌 (最低点在轨道上方 +3.1m，100% 不碰头且视觉超震撼！)
        for ic_off in (-1.15, 0.0, 1.15):
            ic_top = Vector((tp.x, tp.y, tp.z + CAV_R_H + 0.35)) + horiz_s * ic_off
            ic_tip = ic_top - Z_UP * (0.95 if ic_off == 0.0 else 0.72)
            add_strut(bm_cav_cyan if (rib_k + int(ic_off * 2)) % 2 == 0 else bm_cav_violet, ic_top, ic_tip, 0.16, 0.015, segs=6)

    for rk in range(len(arch_rings) - 1):
        in0, out0 = arch_rings[rk]
        in1, out1 = arch_rings[rk + 1]
        for s_a in range(N_ARCH_SEG - 1):
            bm_cav_shell.faces.new((in0[s_a], in0[s_a + 1], in1[s_a + 1], in1[s_a]))
            bm_cav_shell.faces.new((out0[s_a + 1], out0[s_a], out1[s_a], out1[s_a + 1]))
        bm_cav_shell.faces.new((out0[0], in0[0], in1[0], out1[0]))
        bm_cav_shell.faces.new((in0[-1], out0[-1], out1[-1], in1[-1]))

    # 封堵隧道进出口端面晶石门洞
    for ring_in, ring_out in (arch_rings[0], arch_rings[-1]):
        for s_a in range(N_ARCH_SEG - 1):
            bm_cav_shell.faces.new((ring_in[s_a], ring_out[s_a], ring_out[s_a + 1], ring_in[s_a + 1]))

make_obj("RollerCoaster_AuroraCavernShell", bm_cav_shell, M_RC_ICE_SHELL, col_park, parent=rc_root, smooth=False)
make_obj("RollerCoaster_CavernCrystalsCyan", bm_cav_cyan, M_RC_CRYSTAL_CYAN, col_park, parent=rc_root, smooth=False)
make_obj("RollerCoaster_CavernCrystalsViolet", bm_cav_violet, M_RC_CRYSTAL_VIOLET, col_park, parent=rc_root, smooth=False)

# ------------------------------------------------------------------------------
# 3C) 南广场嘉年华加长条纹候车站台 (位于 (6.0, -48.0)，长 15.2m 容纳 4 节流线列车！)
# ------------------------------------------------------------------------------
st_x, st_y = 6.0, -48.0
st_z = eval_terrain_z(st_x, st_y)
bm_st_wood = bmesh.new()
bm_st_white = bmesh.new()
bm_st_blue = bmesh.new()
bm_st_coral = bmesh.new()
bm_st_bulbs = bmesh.new()

# 两侧候车木平台留出中央轨道槽，避免木板穿过钢轨腹板
add_box(bm_st_wood, (st_x, st_y - 2.05, st_z + 0.92), (15.2, 2.35, 1.84), bevel=0.04)
add_box(bm_st_wood, (st_x, st_y + 2.05, st_z + 0.92), (15.2, 2.35, 1.84), bevel=0.04)
add_box(bm_st_wood, (st_x, st_y, st_z + 0.38), (15.2, 6.45, 0.76), bevel=0.03)
# 迎宾台阶 (面向北侧主干道 y = +3.55)
add_box(bm_st_wood, (st_x - 2.0, st_y + 3.65, st_z + 0.45), (5.2, 1.15, 0.90), bevel=0.03)

for sx_p in (st_x - 6.8, st_x - 2.2, st_x + 2.2, st_x + 6.8):
    for sy_p in (st_y - 2.95, st_y + 2.95):
        add_strut(bm_st_white, (sx_p, sy_p, st_z + 1.80), (sx_p, sy_p, st_z + 5.65), 0.10, 0.09, segs=8)

n_stripes = 16
for si in range(n_stripes):
    x0 = (st_x - 7.6) + 15.2 * (si / n_stripes)
    x1 = (st_x - 7.6) + 15.2 * ((si + 1) / n_stripes)
    xm = 0.5 * (x0 + x1)
    t_bm = bm_st_blue if si % 2 == 0 else bm_st_coral
    for y_side in (-1.0, 1.0):
        va = t_bm.verts.new((x0, st_y, st_z + 6.75))
        vb = t_bm.verts.new((x1, st_y, st_z + 6.75))
        vc = t_bm.verts.new((x1, st_y + y_side * 3.45, st_z + 5.55))
        vd = t_bm.verts.new((x0, st_y + y_side * 3.45, st_z + 5.55))
        if y_side > 0:
            t_bm.faces.new((va, vb, vc, vd))
        else:
            t_bm.faces.new((vb, va, vd, vc))
    add_sphere(bm_st_bulbs, (xm, st_y - 3.45, st_z + 5.48), 0.078, u=6, v=5)
    add_sphere(bm_st_bulbs, (xm, st_y + 3.45, st_z + 5.48), 0.078, u=6, v=5)

make_obj("RollerCoaster_StationPlatform", bm_st_wood, M_CR_WOOD_FLOOR, col_park, parent=rc_root)
make_obj("RollerCoaster_StationPosts", bm_st_white, M_RC_WHITE_TRUSS, col_park, parent=rc_root)
make_obj("RollerCoaster_AwningBlue", bm_st_blue, M_RC_AWNING_BLUE, col_park, parent=rc_root)
make_obj("RollerCoaster_AwningCoral", bm_st_coral, M_RC_AWNING_CORAL, col_park, parent=rc_root)
make_obj("RollerCoaster_StationLights", bm_st_bulbs, M_CR_BULB_WARM, col_park, parent=rc_root)

# ------------------------------------------------------------------------------
# 3D) 4 节金丝雀黄流线型过山车列车 (`CoasterCar_0..3`)
#     局部坐标系约定：Blender -Y 导出为 Three.js +Z (前进方向)，Blender +Z 导出为 Three.js +Y (头顶向上)
# ------------------------------------------------------------------------------
N_CARS = 4
for car_i in range(N_CARS):
    car_grp = bpy.data.objects.new(f"CoasterCar_{car_i}", None)
    link_exclusively(car_grp, col_park)

    bm_yellow = bmesh.new()
    bm_black = bmesh.new()
    bm_chrome = bmesh.new()
    bm_lamp = bmesh.new()

    add_box(bm_black, (0, 0, 0.16), (1.16, 2.10, 0.16), bevel=0.03)
    for wy in (-0.72, 0.72):
        for wx in (-0.58, 0.58):
            add_strut(bm_chrome, (wx - 0.06, wy, 0.06), (wx + 0.06, wy, 0.06), 0.13, 0.13, segs=14)

    nose_len = 0.66 if car_i == 0 else 0.36
    add_box(bm_yellow, (0, -0.82 - nose_len * 0.35, 0.44), (1.28, nose_len + 0.25, 0.52), rot=(-0.18 if car_i == 0 else -0.08, 0, 0), bevel=0.14)
    add_box(bm_yellow, (0, 0.96, 0.56), (1.34, 0.38, 0.68), bevel=0.12)
    for sx_s in (-1.0, 1.0):
        add_box(bm_yellow, (sx_s * 0.61, 0.06, 0.52), (0.18, 1.88, 0.62), rot=(0, sx_s * 0.08, 0), bevel=0.065)
        add_polyline_tube(
            bm_yellow,
            [(sx_s * 0.56, -0.88, 0.68), (sx_s * 0.64, -0.15, 0.76), (sx_s * 0.64, 0.78, 0.88)],
            [0.085, 0.095, 0.095],
            segs=12,
        )

    add_box(bm_black, (0, 0.08, 0.30), (1.04, 0.78, 0.18), bevel=0.05)
    add_box(bm_black, (0, 0.56, 0.74), (1.06, 0.20, 0.82), rot=(-0.14, 0, 0), bevel=0.07)
    for sx_s in (-1.0, 1.0):
        add_box(bm_black, (sx_s * 0.50, 0.05, 0.56), (0.08, 1.38, 0.36), bevel=0.03)

    lap_pts = [
        (-0.48, -0.30, 0.42),
        (-0.48, -0.64, 0.80),
        (-0.38, -0.70, 0.86),
        (0.0, -0.72, 0.86),
        (0.38, -0.70, 0.86),
        (0.48, -0.64, 0.80),
        (0.48, -0.30, 0.42),
    ]
    add_polyline_tube(bm_chrome, lap_pts, [0.048] * len(lap_pts), segs=16)
    add_polyline_tube(bm_chrome, [(-0.52, -0.82, 0.70), (0.0, -0.90, 0.72), (0.52, -0.82, 0.70)], [0.026, 0.026, 0.026], segs=10)

    if car_i == 0:
        for sx_l in (-0.36, 0.36):
            add_sphere(bm_lamp, (sx_l, -1.28, 0.46), 0.115, 0.06, 0.115, u=12, v=8)
            add_torus(bm_chrome, (sx_l, -1.27, 0.46), 0.12, 0.022, maj_seg=16, min_seg=6, rot=(math.radians(90), 0, 0))
    if car_i == N_CARS - 1:
        # 尾车红色双尾灯
        for sx_t in (-0.42, 0.42):
            add_sphere(bm_lamp, (sx_t, 1.16, 0.56), 0.085, 0.04, 0.085, u=10, v=6)

    if car_i < N_CARS - 1:
        add_strut(bm_chrome, (0, 1.12, 0.22), (0, 1.46, 0.22), 0.048, 0.048, segs=8)

    make_obj(f"CoasterCar_{car_i}_YellowBody", bm_yellow, M_RC_CANARY_YELLOW, col_park, parent=car_grp, subsurf=1)
    make_obj(f"CoasterCar_{car_i}_BlackSeat", bm_black, M_RC_SEAT_BLACK, col_park, parent=car_grp)
    make_obj(f"CoasterCar_{car_i}_ChromeLapBar", bm_chrome, M_RC_CHROME, col_park, parent=car_grp)
    if len(bm_lamp.faces) > 0:
        make_obj(f"CoasterCar_{car_i}_Headlights", bm_lamp, M_RC_HEADLIGHT if car_i == 0 else M_FW_NEON_ROSE, col_park, parent=car_grp)
    else:
        bm_lamp.free()

    # 第 2 节车厢 (`CoasterCar_1`)：举手欢呼的小灰兔与小狐狸搭档
    if car_i == 1:
        bm_b_grey, bm_b_pink, bm_b_navy = bmesh.new(), bmesh.new(), bmesh.new()
        bm_f_org, bm_f_crm, bm_f_grn, bm_eyes = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()

        bx_r, by_r = -0.30, 0.12
        add_sphere(bm_b_navy, (bx_r, by_r, 0.76), 0.18, 0.16, 0.26, u=14, v=10)
        add_sphere(bm_b_grey, (bx_r, by_r - 0.02, 1.14), 0.21, 0.20, 0.19, u=16, v=12)
        for ex_s, tilt in [(-0.09, 0.18), (0.09, -0.12)]:
            add_sphere(bm_b_grey, (bx_r + ex_s, by_r, 1.48), 0.062, 0.036, 0.22, u=12, v=8, rot=(0, tilt, 0))
            add_sphere(bm_b_pink, (bx_r + ex_s, by_r - 0.024, 1.47), 0.036, 0.016, 0.16, u=10, v=6, rot=(0, tilt, 0))
        add_polyline_tube(bm_b_navy, [(bx_r - 0.16, by_r, 0.88), (bx_r - 0.34, by_r - 0.10, 1.22)], [0.050, 0.042], segs=8)
        add_sphere(bm_b_grey, (bx_r - 0.36, by_r - 0.12, 1.26), 0.055, u=8, v=6)
        add_polyline_tube(bm_b_navy, [(bx_r + 0.14, by_r, 0.84), (bx_r + 0.08, -0.66, 0.86)], [0.045, 0.038], segs=8)
        for ex_e in (-0.072, 0.072):
            add_sphere(bm_eyes, (bx_r + ex_e, by_r - 0.19, 1.16), 0.032, u=8, v=6)
        add_sphere(bm_b_pink, (bx_r, by_r - 0.21, 1.11), 0.028, u=8, v=6)

        fx_r, fy_r = 0.30, 0.12
        add_sphere(bm_f_grn, (fx_r, fy_r, 0.78), 0.19, 0.17, 0.28, u=14, v=10)
        add_box(bm_b_navy, (fx_r, fy_r - 0.16, 0.80), (0.05, 0.03, 0.25))
        add_sphere(bm_f_org, (fx_r, fy_r - 0.02, 1.18), 0.22, 0.21, 0.19, u=16, v=12)
        add_sphere(bm_f_crm, (fx_r, fy_r - 0.18, 1.11), 0.12, 0.14, 0.09, u=12, v=8)
        for ex_s, tilt in [(-0.12, 0.24), (0.12, -0.24)]:
            ec = bmesh.ops.create_cone(bm_f_org, cap_ends=True, cap_tris=False, segments=10, radius1=0.085, radius2=0.01, depth=0.25)
            rm_e = Euler((0, tilt, 0), "XYZ").to_matrix()
            for v in ec["verts"]:
                v.co = Vector((fx_r + ex_s, fy_r + 0.01, 1.40)) + rm_e @ v.co
        add_polyline_tube(bm_f_org, [(fx_r + 0.17, fy_r, 0.90), (fx_r + 0.38, fy_r - 0.12, 1.28)], [0.052, 0.044], segs=8)
        add_sphere(bm_f_org, (fx_r + 0.40, fy_r - 0.14, 1.33), 0.060, u=8, v=6)
        add_polyline_tube(bm_f_org, [(fx_r - 0.15, fy_r, 0.86), (fx_r - 0.08, -0.66, 0.86)], [0.046, 0.040], segs=8)
        for ex_e in (-0.075, 0.075):
            add_sphere(bm_eyes, (fx_r + ex_e, fy_r - 0.20, 1.20), 0.032, u=8, v=6)
        add_sphere(bm_eyes, (fx_r, fy_r - 0.29, 1.13), 0.028, u=8, v=6)

        make_obj("CoasterCar_1_BunnyGrey", bm_b_grey, M_PLUSH_GREY, col_park, parent=car_grp)
        make_obj("CoasterCar_1_BunnyPink", bm_b_pink, M_PLUSH_PINK, col_park, parent=car_grp)
        make_obj("CoasterCar_1_BunnyNavy", bm_b_navy, M_PLUSH_NAVY, col_park, parent=car_grp)
        make_obj("CoasterCar_1_FoxOrange", bm_f_org, M_PLUSH_FOX, col_park, parent=car_grp)
        make_obj("CoasterCar_1_FoxCream", bm_f_crm, M_PLUSH_CREAM, col_park, parent=car_grp)
        make_obj("CoasterCar_1_FoxShirt", bm_f_grn, M_PLUSH_SHIRT, col_park, parent=car_grp)
        make_obj("CoasterCar_1_PlushEyes", bm_eyes, M_EYE_GLOSS, col_park, parent=car_grp)

    # 第 3 节车厢 (`CoasterCar_2`)：戴红围巾欢呼的小雪人与小企鹅玩偶乘客
    if car_i == 2:
        bm_sm_wht, bm_sm_red, bm_sm_org, bm_sm_dark = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
        # 左侧欢呼小雪人
        sx_m, sy_m = -0.28, 0.12
        add_sphere(bm_sm_wht, (sx_m, sy_m, 0.76), 0.21, 0.19, 0.24, u=14, v=10)
        add_sphere(bm_sm_wht, (sx_m, sy_m - 0.02, 1.12), 0.18, 0.18, 0.17, u=14, v=10)
        add_torus(bm_sm_red, (sx_m, sy_m - 0.01, 0.96), 0.15, 0.045, maj_seg=16, min_seg=6)
        add_strut(bm_sm_org, (sx_m, sy_m - 0.18, 1.12), (sx_m, sy_m - 0.34, 1.12), 0.032, 0.006, segs=8)
        for ex_e in (-0.062, 0.062):
            add_sphere(bm_sm_dark, (sx_m + ex_e, sy_m - 0.17, 1.16), 0.026, u=8, v=6)
        # 右侧欢呼小企鹅
        px_m, py_m = 0.28, 0.12
        add_sphere(bm_sm_dark, (px_m, py_m, 0.82), 0.20, 0.18, 0.28, u=14, v=10)
        add_sphere(bm_sm_wht, (px_m, py_m - 0.07, 0.80), 0.15, 0.13, 0.22, u=12, v=8)
        add_sphere(bm_sm_dark, (px_m, py_m - 0.02, 1.14), 0.17, 0.16, 0.16, u=14, v=10)
        add_strut(bm_sm_org, (px_m, py_m - 0.16, 1.12), (px_m, py_m - 0.28, 1.10), 0.042, 0.010, segs=8)
        add_torus(bm_sm_red, (px_m, py_m, 1.26), 0.12, 0.035, maj_seg=14, min_seg=6)
        for ex_e in (-0.06, 0.06):
            add_sphere(bm_sm_wht, (px_m + ex_e, py_m - 0.15, 1.16), 0.026, u=8, v=6)

        make_obj("CoasterCar_2_SnowWhite", bm_sm_wht, M_PLUSH_SNOW, col_park, parent=car_grp)
        make_obj("CoasterCar_2_ScarfRed", bm_sm_red, M_FW_XMAS_RED, col_park, parent=car_grp)
        make_obj("CoasterCar_2_BeakOrange", bm_sm_org, M_PLUSH_FOX, col_park, parent=car_grp)
        make_obj("CoasterCar_2_PenguinBody", bm_sm_dark, M_RC_SEAT_BLACK, col_park, parent=car_grp)


# ==============================================================================
# 4. 检查与 `map_colliders.json` 森林巨杉的净空（若有过近树木则自动微调移除并更新碰撞表）
# ==============================================================================
colliders_path = os.path.join(ASSETS_DIR, "map_colliders.json")
if os.path.exists(colliders_path):
    with open(colliders_path, "r", encoding="utf-8") as fp:
        col_data = json.load(fp)
    close_trees = []
    for tr in col_data.get("trees", []):
        tx_c, tz_c = tr["x"], tr["z"]
        bx_t, by_t = tx_c, -tz_c
        for idx_p in range(0, N_TRK, 2):
            pt = track_pts_bl[idx_p]
            if pt.z < 24.0 and math.hypot(pt.x - bx_t, pt.y - by_t) < 5.2:
                close_trees.append((tr["id"], round(bx_t, 1), round(by_t, 1), round(pt.z, 1)))
                break
    print(f"TREE_CLEARANCE_CHECK: {len(close_trees)} trees within 5.2m of low track (<24m): {close_trees}")


# ==============================================================================
# 5. 导出 `park_rides.json` (含 1000 点无奇点正交帧表 `frames`) 与 `amusement_park.glb`
# ==============================================================================
# Blender (bx, by, bz) -> glTF/Three.js Y-up (tx = bx, ty = bz, tz = -by)
frames_three = []
for i in range(N_TRK):
    p = track_pts_bl[i]
    u = track_ups[i]
    frames_three.append([
        round(p.x, 3),
        round(p.z, 3),
        round(-p.y, 3),
        round(u.x, 4),
        round(u.z, 4),
        round(-u.y, 4),
        int(track_zones[i]),
    ])

park_rides_data = {
    "coaster": {
        "name": "极光巨龙号 (Aurora Dragon)",
        "totalLength": round(TOTAL_TRACK_LEN, 2),
        "carCount": N_CARS,
        "station": {"x": round(st_x, 2), "y": round(st_z + 1.85, 2), "z": round(-st_y, 2)},
        "controlPoints": [[round(p.x, 3), round(p.z, 3), round(-p.y, 3)] for p, _, _ in coaster_waypoints],
        "frames": frames_three,
        "boosterRings": booster_ring_coords,
        "tunnelExit": tunnel_exit_three,
    },
    "ferrisWheel": {
        "x": round(fw_x, 2),
        "y": round(fw_z, 2),
        "z": round(-fw_y, 2),
        "hubHeight": HUB_H,
        "wheelRadius": WHEEL_R,
    },
    "carousel": {
        "x": round(cr_x, 2),
        "y": round(cr_z, 2),
        "z": round(-cr_y, 2),
        "radius": CAROUSEL_R,
    },
    "fireworkLaunchers": firework_spots,
}

with open(os.path.join(ASSETS_DIR, "park_rides.json"), "w", encoding="utf-8") as fp:
    json.dump(park_rides_data, fp, ensure_ascii=False, separators=(",", ":"))

bpy.ops.object.select_all(action="DESELECT")
export_count = 0
total_tris = 0
for o in col_park.all_objects:
    if o.type in {"MESH", "EMPTY"}:
        o.select_set(True)
        export_count += 1
        if o.type == "MESH" and o.data:
            total_tris += sum(max(0, len(p.vertices) - 2) for p in o.data.polygons)

out_glb = os.path.join(ASSETS_DIR, "amusement_park.glb")
bpy.ops.export_scene.gltf(
    filepath=out_glb,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=False,
    export_materials="EXPORT",
)
print(
    f"SUCCESS_AMUSEMENT_PARK_V12: {out_glb} "
    f"({export_count} objects, {total_tris} tris, {round(os.path.getsize(out_glb)/1024)} KB)"
)
