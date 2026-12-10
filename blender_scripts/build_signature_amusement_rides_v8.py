"""
极光圣诞奇幻游乐园 · 三大标志性游乐设施高精度重制脚本 (build_signature_amusement_rides_v8.py)
严格对齐用户上传的三张实拍/动画参考图外观：

1. 🎢 过山车 (参考图1)：
   - 鲜亮珊瑚正红双圆管钢轨 + 密集横向枕木连杆 + 腹板三角桁架主梁 + 爬坡链槽步道
   - 经典象牙白钢木混合 A 字多层交叉支撑桁架群 (White Lattice Trestle Bents)
   - 蓝红黄马戏嘉年华条纹候车站台遮阳篷 + 白色护栏
   - 明亮金丝雀黄流线型敞篷过山车列车 (`CoasterCar_0..2`) + 哑光炭黑高靠背软垫桶椅 + 镜面不锈钢 U 形安全压杠 (Chrome Lap Bar) + 2号车厢欢呼小兔与小狐狸玩偶乘客

2. 🎡 摩天轮 (参考图2)：
   - 纯净建筑级珍珠白双外环空间管桁架轮盘 (K形斜撑 + 横向联系梁 + 24根张拉白辐条 + 纯白A字斜撑巨柱 + 现代浅灰金属登车平台与不锈钢护栏)
   - 12 座大型球形全透玻璃太空观景舱 (`FerrisCabin_0..11`)：双侧白色弧形U型吊臂 + 顶盖黑色散热百叶窗槽 + 6根白色经线弧形门窗框 + 高透曲面全景玻璃球壳 + 舱内环形深灰软垫长椅、圆桌与不锈钢环绕扶手栏杆

3. 🎠 旋转木马 (参考图3)：
   - 复古欧洲宫廷暖金巴洛克华盖：珊瑚红浮雕奔马剪影外檐板 + 上下双排共192颗暖金跑马灯泡 + 16瓣青灰鎏金云纹藻井平顶天花 + 16条辐射状灯泡灯带梁 (112颗暖光灯珠)
   - 华丽12面体巴洛克宫廷中心灯柱：奶油白浮雕壁柱 + 红青菱格彩绘拱窗 + 鎏金雕花线脚
   - 暖柚木旋转圆台 + 外圈奶油白凹槽古典立柱 + 带顶部喇叭花盘柱头与底部螺旋铜套的黄铜升降立杆 + 精雕红绿金巴洛克马鞍披挂模板与内圈装饰小骏马
"""
import bpy
import bmesh
import math
import json
import os
from mathutils import Vector, Euler, Matrix

BASE_DIR = r"d:\antigravitywork\christmas-aurora-3d"
BLEND_PATH = os.path.join(BASE_DIR, "christmas_aurora_scene.blend")
ASSETS_DIR = os.path.join(BASE_DIR, "web", "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

if os.path.exists(BLEND_PATH):
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)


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
    """在两点之间添加圆柱/圆台杆件"""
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
    rmat = Euler(rot, "XYZ").to_matrix()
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
    rmat = Euler(rot, "XYZ").to_matrix()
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
    rmat = Euler(rot, "XYZ").to_matrix()
    cvec = Vector(center)
    for vert in res["verts"]:
        vert.co = cvec + rmat @ Vector((vert.co.x * rx, vert.co.y * ry, vert.co.z * rz))
    return res["verts"]


def eval_terrain_z(bx, by):
    snow_obj = bpy.data.objects.get("Island_SnowCap")
    if snow_obj:
        hit, loc, _, _ = snow_obj.ray_cast(Vector((bx, by, 60.0)), Vector((0.0, 0.0, -1.0)))
        if hit:
            return loc.z
    r = math.hypot(bx, by)
    mid_blend = min(1.0, max(0.0, (r - 18.0) / 25.0))
    hills = (0.48 * math.sin(bx * 0.065 + 0.3) * math.cos(by * 0.062 - 0.2) + 0.25 * math.sin(bx * 0.13 - by * 0.11)) * mid_blend
    dp = math.hypot(bx - (-30.0), by - 8.0)
    pond = -0.68 * math.exp(-((dp / (11.2 * 0.96)) ** 3.2))
    return 0.45 + hills + pond


# 清理旧版 07_AmusementPark 集合并重建
if "07_AmusementPark" in bpy.data.collections:
    old_col = bpy.data.collections["07_AmusementPark"]
    for o in list(old_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_col)

col_park = get_or_create_collection("07_AmusementPark")

# ==============================================================================
# 专属游乐设施高精度材质库 (前缀 Mat_Ride_ 供前端精准识别保留漆面/金属/高透玻璃质感！)
# ==============================================================================
# 1) 过山车材质 (参考图1：珊瑚红轨道 + 象牙白桁架 + 金丝雀黄跑车 + 炭黑皮座 + 镜面镀铬压杠)
M_RC_RED_RAIL = make_ride_mat("Mat_Ride_CoasterRedRail", (0.88, 0.14, 0.11), roughness=0.28, metallic=0.25, coat=0.6)
M_RC_DARK_TIE = make_ride_mat("Mat_Ride_CoasterTieBrown", (0.26, 0.16, 0.14), roughness=0.55, metallic=0.35)
M_RC_WHITE_TRUSS = make_ride_mat("Mat_Ride_WhiteTruss", (0.94, 0.93, 0.90), roughness=0.42, metallic=0.12)
M_RC_CANARY_YELLOW = make_ride_mat("Mat_Ride_CanaryYellow", (0.98, 0.72, 0.05), roughness=0.22, metallic=0.08, coat=0.85)
M_RC_SEAT_BLACK = make_ride_mat("Mat_Ride_SeatBlack", (0.07, 0.075, 0.09), roughness=0.48, metallic=0.05)
M_RC_CHROME = make_ride_mat("Mat_Ride_Chrome", (0.88, 0.91, 0.95), roughness=0.14, metallic=0.92, coat=0.5)
M_RC_HEADLIGHT = make_ride_mat("Mat_Ride_WarmBulb", (1.0, 0.90, 0.62), roughness=0.15, emit_color=(1.0, 0.82, 0.42), emit_strength=2.6)
M_RC_AWNING_BLUE = make_ride_mat("Mat_Ride_AwningBlue", (0.16, 0.56, 0.86), roughness=0.55)
M_RC_AWNING_CORAL = make_ride_mat("Mat_Ride_AwningCoral", (0.90, 0.24, 0.22), roughness=0.55)

# 玩偶乘客材质 (参考图1后排欢呼小兔与小狐狸彩蛋)
M_PLUSH_GREY = make_ride_mat("Mat_Felt_BunnyGrey", (0.58, 0.60, 0.65), roughness=0.88)
M_PLUSH_PINK = make_ride_mat("Mat_Felt_BunnyPink", (0.92, 0.56, 0.64), roughness=0.85)
M_PLUSH_NAVY = make_ride_mat("Mat_Felt_BunnyBlue", (0.14, 0.28, 0.56), roughness=0.86)
M_PLUSH_FOX = make_ride_mat("Mat_Felt_FoxOrange", (0.86, 0.34, 0.10), roughness=0.88)
M_PLUSH_CREAM = make_ride_mat("Mat_Felt_FoxCream", (0.95, 0.90, 0.80), roughness=0.88)
M_PLUSH_SHIRT = make_ride_mat("Mat_Felt_FoxGreen", (0.62, 0.72, 0.28), roughness=0.86)
M_EYE_GLOSS = make_ride_mat("Mat_Bead_GlossEye", (0.03, 0.03, 0.04), roughness=0.12)

# 2) 摩天轮材质 (纯白现代空间桁架 + 圣诞冬青花环/鎏金北极星 + 三色糖果霓虹跑马灯 + 四款萌宠球舱顶冠)
M_FW_ARCH_WHITE = make_ride_mat("Mat_Ride_FerrisWhite", (0.94, 0.96, 0.98), roughness=0.28, metallic=0.18, coat=0.45)
M_FW_PLAT_GREY = make_ride_mat("Mat_Ride_PlatformGrey", (0.68, 0.72, 0.77), roughness=0.52, metallic=0.22)
M_FW_GLASS = make_ride_mat("Mat_Ride_ClearGlass", (0.78, 0.92, 0.98), roughness=0.06, metallic=0.05, alpha=0.22, coat=1.0)
M_FW_LOUVER_DARK = make_ride_mat("Mat_Ride_LouverDark", (0.10, 0.12, 0.15), roughness=0.45, metallic=0.3)
M_FW_SOFT_LED = make_ride_mat("Mat_Ride_FerrisSoftLED", (0.92, 0.97, 1.0), roughness=0.15, emit_color=(0.82, 0.95, 1.0), emit_strength=1.35)
M_FW_HOLLY_GREEN = make_ride_mat("Mat_Ride_FerrisHollyGreen", (0.08, 0.44, 0.22), roughness=0.48)
M_FW_XMAS_RED = make_ride_mat("Mat_Ride_FerrisFestiveRed", (0.86, 0.11, 0.15), roughness=0.30, coat=0.55)
M_FW_FESTIVE_GOLD = make_ride_mat("Mat_Ride_FerrisGold", (0.95, 0.75, 0.24), roughness=0.22, metallic=0.82, emit_color=(1.0, 0.76, 0.26), emit_strength=0.38)
M_FW_NEON_GOLD = make_ride_mat("Mat_Ride_FerrisNeonGold", (1.0, 0.91, 0.58), roughness=0.12, emit_color=(1.0, 0.80, 0.30), emit_strength=2.45)
M_FW_NEON_ROSE = make_ride_mat("Mat_Ride_FerrisNeonRose", (1.0, 0.44, 0.60), roughness=0.14, emit_color=(1.0, 0.26, 0.48), emit_strength=2.25)
M_FW_NEON_CYAN = make_ride_mat("Mat_Ride_FerrisNeonCyan", (0.45, 0.98, 0.93), roughness=0.14, emit_color=(0.20, 0.95, 0.88), emit_strength=2.25)

# 3) 旋转木马材质 (参考图3：暖金巴洛克华盖 + 珊瑚红奔马浮雕檐板 + 青灰藻井天花 + 密集暖黄钨丝灯泡 + 象牙瓷白骏马)
M_CR_CORAL_FRIEZE = make_ride_mat("Mat_Ride_CarouselCoralRed", (0.78, 0.19, 0.14), roughness=0.38, coat=0.35)
M_CR_CREAM_PALACE = make_ride_mat("Mat_Ride_CarouselCream", (0.95, 0.89, 0.76), roughness=0.36, coat=0.4)
M_CR_ANTIQUE_GOLD = make_ride_mat("Mat_Ride_CarouselGold", (0.88, 0.66, 0.24), roughness=0.26, metallic=0.76, coat=0.5)
M_CR_CEIL_TEAL = make_ride_mat("Mat_Ride_CarouselTealCeil", (0.20, 0.33, 0.32), roughness=0.48)
M_CR_STAINED_CYAN = make_ride_mat("Mat_Ride_CarouselTurquoise", (0.16, 0.68, 0.68), roughness=0.25, emit_color=(0.18, 0.72, 0.72), emit_strength=0.85)
M_CR_WOOD_FLOOR = make_ride_mat("Mat_Ride_CarouselHoneyWood", (0.58, 0.34, 0.17), roughness=0.44, coat=0.25)
M_CR_BULB_WARM = make_ride_mat("Mat_Ride_CarouselBulb", (1.0, 0.92, 0.68), roughness=0.12, emit_color=(1.0, 0.78, 0.36), emit_strength=2.8)
M_CR_BRONZE_DARK = make_ride_mat("Mat_Ride_BronzeBase", (0.20, 0.13, 0.08), roughness=0.38, metallic=0.68)
M_CR_HORSE_IVORY = make_ride_mat("Mat_Ride_HorsePorcelain", (0.96, 0.92, 0.84), roughness=0.26, coat=0.65)
M_CR_SADDLE_EMERALD = make_ride_mat("Mat_Ride_SaddleEmerald", (0.10, 0.42, 0.26), roughness=0.36, coat=0.4)


# ==============================================================================
# 0. 保留烟花发射坐标数据 (供前端漫天烟花系统采样地面发射阵位)
# ==============================================================================
firework_spots = []
for fi in range(8):
    ang = -math.pi * 0.5 + (2.0 * math.pi * fi) / 8.0 + math.pi / 8.0
    fx = 6.85 * math.cos(ang)
    fy = 6.85 * math.sin(ang)
    fz = eval_terrain_z(fx, fy)
    firework_spots.append({"id": fi, "x": round(fx, 2), "y": round(fz + 1.15, 2), "z": round(-fy, 2)})


# ==============================================================================
# 1. 🎡 42米【圣诞花环霓虹摩天轮】(`FerrisWheel_Root` —— 后置双A字塔架 + 前置悬挑球舱 = 360°全程 0 铁架遮挡！)
# ==============================================================================
fw_x, fw_y = -32.5, -14.5
fw_z = eval_terrain_z(fw_x, fw_y)
# 使局部 -Y 轴（摩天轮正面及前置悬挑观景舱正前窗）100% 精准对准 (0, 0) 中央 22m 圣诞巨树！
fw_yaw_deg = math.degrees(math.atan2(-fw_x, fw_y))  # 114.044°
WHEEL_R = 18.2
HUB_H = 23.2
N_CABINS = 16

fw_root = bpy.data.objects.new("FerrisWheel_Root", None)
fw_root.location = (fw_x, fw_y, fw_z)
fw_root.rotation_euler = (0, 0, math.radians(fw_yaw_deg))
link_exclusively(fw_root, col_park)

# 1A) 宽阔迎宾观景登车台 + 红白旋纹拐杖糖迎宾大拱门 + 圣诞礼盒堆 + 后置重型双 A 字悬臂钢塔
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

# 登车台入口【红白拐杖糖圣诞迎宾拱门 + 丝带礼盒堆】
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

# 拱顶冬青花环与双金铃铛 + 两侧迎宾圣诞礼盒堆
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

# 伦敦眼式【后置重型双 A 字悬臂支撑钢塔】：全部位于 y > +1.75m（轮盘后侧），使正面朝向圣诞树一侧 100% 零立柱遮挡！
bm_fw_legs = bmesh.new()
rear_frames = [
    (2.35, 1.78, 9.6, 0.56, 0.42),   # 主承重前排后置A字塔
    (5.65, 3.95, 10.8, 0.50, 0.38),  # 后锚固斜拉稳定A字塔
]
for y_foot, y_hub, x_base, r_bot, r_top in rear_frames:
    for sx_s in (-1.0, 1.0):
        p_foot = (sx_s * x_base, y_foot, 0.68)
        p_top = (0.0, y_hub, HUB_H)
        add_strut(bm_fw_legs, p_foot, p_top, r_bot, r_top, segs=14)
        add_box(bm_fw_legs, (sx_s * x_base, y_foot, 0.82), (1.48, 1.48, 0.32), bevel=0.04)
    for frac in (0.28, 0.54, 0.78):
        z_lvl = 0.68 + (HUB_H - 0.68) * frac
        y_lvl = y_foot + (y_hub - y_foot) * frac
        x_span = x_base * (1.0 - frac)
        add_strut(bm_fw_legs, (-x_span, y_lvl, z_lvl), (x_span, y_lvl, z_lvl), 0.19, 0.19, segs=10)

# 前后两排后置塔架之间的纵向空间连系桁架与巨型悬臂主轴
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

# 1A-2) 轮心正面 7.6 米巨型【圣诞冬青松果花环 + 珊瑚红大蝴蝶结 + 独立自转鎏金八芒北极星徽章】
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

# 花环底部超大号立体珊瑚红丝绒蝴蝶结 + 飘逸双尾带 (始终端正位于轮心花环下方)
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

# 轮心独立自转【双层鎏金八芒北极星徽章】(`FerrisWheel_CenterStar`)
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

# 1B) 直径 36.4 米空间桁架主轮盘 + 三色糖果霓虹跑马灯珠 + 16 朵极光六角雪花徽章 (`FerrisWheel_Wheel`)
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

    # 16 道交替彩色发光主星芒灯带 + 16 朵立体六角冰晶雪花花饰
    if bi % 2 == 0:
        spoke_bm = bm_mq_gold if (bi // 2) % 2 == 0 else bm_mq_cyan
        add_strut(spoke_bm, (3.8 * c0, -RIM_Y - 0.08, 3.8 * s0), (INNER_R * c0, -RIM_Y - 0.08, INNER_R * s0), 0.055, 0.055, segs=6, cap=False)
        sf_x, sf_z = 12.2 * cm, 12.2 * sm
        for k_sf in range(3):
            sfa = am + k_sf * math.pi / 3.0
            dx_s, dz_s = math.cos(sfa) * 0.78, math.sin(sfa) * 0.78
            add_strut(bm_mq_cyan, (sf_x - dx_s, -RIM_Y - 0.10, sf_z - dz_s), (sf_x + dx_s, -RIM_Y - 0.10, sf_z + dz_s), 0.045, 0.045, segs=6)
        add_sphere(bm_mq_gold, (sf_x, -RIM_Y - 0.12, sf_z), 0.16, u=8, v=6)

# 外圈 96 颗 + 内圈 48 颗三色糖果霓虹跑马灯球（前端分相位动态呼吸流光！）
mq_bms = [bm_mq_gold, bm_mq_rose, bm_mq_cyan]
for mi in range(96):
    ma = 2.0 * math.pi * mi / 96.0
    t_bm = mq_bms[mi % 3]
    add_sphere(t_bm, (WHEEL_R * math.cos(ma), -RIM_Y - 0.20, WHEEL_R * math.sin(ma)), 0.19, u=8, v=6)
for mi in range(48):
    ma = 2.0 * math.pi * mi / 48.0
    t_bm = mq_bms[(mi + 1) % 3]
    add_sphere(t_bm, (INNER_R * math.cos(ma), -RIM_Y - 0.16, INNER_R * math.sin(ma)), 0.15, u=8, v=6)

make_obj("FerrisWheel_WhiteStructure", bm_fw_wheel, M_FW_ARCH_WHITE, col_park, parent=fw_wheel)
make_obj("FerrisWheel_AccentLEDs", bm_fw_led, M_FW_SOFT_LED, col_park, parent=fw_wheel)
make_obj("FerrisWheel_MarqueeGold", bm_mq_gold, M_FW_NEON_GOLD, col_park, parent=fw_wheel)
make_obj("FerrisWheel_MarqueeRose", bm_mq_rose, M_FW_NEON_ROSE, col_park, parent=fw_wheel)
make_obj("FerrisWheel_MarqueeCyan", bm_mq_cyan, M_FW_NEON_CYAN, col_park, parent=fw_wheel)

# 1C) 360° 全程零遮挡【天鹅颈前置悬挑球形观景舱 + 四款圣诞萌宠顶冠 + 舱内迷你发光圣诞树】
# 球舱整体前探至 CAB_CY = -3.15m（正前窗位于 y = -4.71m，比前轮圈 y = -1.22m 超前整整 3.49m！），彻底杜绝任何铁架/辐条挡窗！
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

    # 轮盘双环轴承横轴 + 天鹅颈双侧流线前伸悬挑臂（从轮缘 y=±1.22 平滑前拱连接至球舱顶帽肩部，100% 不遮挡任何玻璃窗！）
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

        ring0 = []
        ring1 = []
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
        ring_pts = [
            (rr_x * math.cos(2 * math.pi * k / 28), CAB_CY + rr_y * math.sin(2 * math.pi * k / 28), zz)
            for k in range(29)
        ]
        add_polyline_tube(bm_white, ring_pts, [0.052] * 29, segs=6, cap=False)

    # 球舱底部外沿一圈暖金星光灯带环
    add_torus(bm_bulb, (0, CAB_CY, CAB_CZ - 1.12), 1.06, 0.042, maj_seg=24, min_seg=6)

    # 正前方 (-90° = -Y) 留出 116° 超宽全景无遮挡玻璃大窗！
    meridian_angles_deg = [-148, -32, 0, 32, 64, 116, 148, 180]
    for deg in meridian_angles_deg:
        ph = math.radians(deg)
        cp, sp = math.cos(ph), math.sin(ph)
        rib_pts = []
        for s in range(10):
            th = math.radians(33 + (104 * s / 9.0))
            rib_pts.append((
                CAB_RX * 1.012 * math.sin(th) * cp,
                CAB_CY + CAB_RY * 1.012 * math.sin(th) * sp,
                CAB_CZ + CAB_RZ * 1.012 * math.cos(th),
            ))
        add_polyline_tube(bm_white, rib_pts, [0.050] * 10, segs=6, cap=False)

    for lv_i in range(3):
        zz_l = CAB_CZ + CAB_RZ * (0.87 - lv_i * 0.042)
        for fb in (-1.0, 1.0):
            add_box(bm_dark, (0.0, CAB_CY + fb * 0.76, zz_l), (0.44, 0.07, 0.02), rot=(fb * 0.45, 0, 0))

    # 球舱内部陈设：防滑底板 + 后排面朝正前窗的环抱式软垫观景长沙发 + 右前侧温馨迷你发光圣诞树圆边桌 + 双层不锈钢环形扶手
    add_box(bm_dark, (0, CAB_CY, CAB_CZ - 1.06), (1.76, 1.76, 0.09), bevel=0.02)
    add_box(bm_dark, (0.0, CAB_CY + 0.58, CAB_CZ - 0.74), (1.28, 0.48, 0.14), bevel=0.03)
    add_box(bm_dark, (0.0, CAB_CY + 0.86, CAB_CZ - 0.44), (1.22, 0.12, 0.44), rot=(-0.18, 0, 0), bevel=0.02)
    add_box(bm_dark, (-0.82, CAB_CY - 0.10, CAB_CZ - 0.76), (0.36, 0.82, 0.13), bevel=0.03)

    # 舱内右前角精致白金小观景圆桌 + 迷你发光水晶圣诞树小夜灯（为舱内视角增添超温馨前景氛围！）
    tx_c, ty_c = 0.66, CAB_CY - 0.52
    add_strut(bm_chrome, (tx_c, ty_c, CAB_CZ - 1.02), (tx_c, ty_c, CAB_CZ - 0.56), 0.028, 0.028, segs=8)
    add_sphere(bm_white, (tx_c, ty_c, CAB_CZ - 0.55), 0.26, 0.26, 0.028, u=14, v=6)
    for tier_i, (r_bot_t, h_t, z_t) in enumerate([(0.14, 0.16, -0.46), (0.11, 0.14, -0.35), (0.075, 0.12, -0.26)]):
        tc = bmesh.ops.create_cone(bm_tree_grn, cap_ends=True, cap_tris=False, segments=10, radius1=r_bot_t, radius2=0.012, depth=h_t)
        for v in tc["verts"]:
            v.co += Vector((tx_c, ty_c, CAB_CZ + z_t))
    add_sphere(bm_bulb, (tx_c, ty_c, CAB_CZ - 0.18), 0.042, u=8, v=6)

    # 舱内齐腰双层镜面不锈钢环形观景护栏
    for hz_off in (-0.22, -0.42):
        r_rail = 1.32
        hr_pts = [
            (r_rail * math.cos(2 * math.pi * k / 28), CAB_CY + r_rail * math.sin(2 * math.pi * k / 28), CAB_CZ + hz_off)
            for k in range(29)
        ]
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
    """构建 4 款超萌球舱顶部圣诞立体头冠模板（圣诞帽 / 鲁道夫金鹿角 / 交叉拐杖糖 / 极光冰晶冠）"""
    tz = CAB_CZ + CAB_RZ + 0.04
    templates = []

    # 款式 0：🎅 歪顶大红圣诞老人绒球帽冠
    b0_red, b0_wht = bmesh.new(), bmesh.new()
    add_torus(b0_wht, (0, CAB_CY, tz + 0.04), 0.64, 0.14, maj_seg=20, min_seg=8)
    hat_pts = [
        (0.0, CAB_CY, tz + 0.06),
        (0.08, CAB_CY - 0.04, tz + 0.48),
        (0.32, CAB_CY - 0.08, tz + 0.78),
        (0.56, CAB_CY - 0.10, tz + 0.64),
    ]
    add_polyline_tube(b0_red, hat_pts, [0.58, 0.36, 0.18, 0.06], segs=12)
    add_sphere(b0_wht, (0.60, CAB_CY - 0.10, tz + 0.60), 0.19, u=10, v=8)
    templates.append([("TopHatRed", b0_red, M_FW_XMAS_RED), ("TopHatFur", b0_wht, M_FW_ARCH_WHITE)])

    # 款式 1：🦌 鲁道夫发光鎏金分叉鹿角 + 红鼻子铃铛冠
    b1_gold, b1_red = bmesh.new(), bmesh.new()
    add_torus(b1_red, (0, CAB_CY, tz + 0.03), 0.56, 0.09, maj_seg=18, min_seg=6)
    add_sphere(b1_red, (0, CAB_CY - 0.56, tz + 0.10), 0.16, u=10, v=8)
    for sx_a in (-1.0, 1.0):
        main_a = [
            (sx_a * 0.36, CAB_CY, tz + 0.06),
            (sx_a * 0.62, CAB_CY - 0.04, tz + 0.48),
            (sx_a * 0.84, CAB_CY - 0.06, tz + 0.92),
        ]
        tine_a = [
            (sx_a * 0.58, CAB_CY - 0.04, tz + 0.42),
            (sx_a * 0.42, CAB_CY - 0.08, tz + 0.78),
        ]
        add_polyline_tube(b1_gold, main_a, [0.085, 0.070, 0.048], segs=8)
        add_polyline_tube(b1_gold, tine_a, [0.065, 0.045], segs=8)
        add_sphere(b1_gold, main_a[-1], 0.075, u=8, v=6)
    templates.append([("TopAntlerGold", b1_gold, M_FW_FESTIVE_GOLD), ("TopAntlerRed", b1_red, M_FW_NEON_ROSE)])

    # 款式 2：🍬 双交叉薄荷拐杖糖 + 翠绿冬青礼结冠
    b2_red, b2_wht, b2_grn = bmesh.new(), bmesh.new(), bmesh.new()
    for sx_c in (-1.0, 1.0):
        cane_pts = [
            (-sx_c * 0.28, CAB_CY - 0.06, tz + 0.04),
            (sx_c * 0.16, CAB_CY - 0.06, tz + 0.56),
            (sx_c * 0.44, CAB_CY - 0.06, tz + 0.82),
            (sx_c * 0.64, CAB_CY - 0.06, tz + 0.66),
        ]
        for ci_s in range(len(cane_pts) - 1):
            add_strut(b2_red if ci_s % 2 == 0 else b2_wht, cane_pts[ci_s], cane_pts[ci_s + 1], 0.085, 0.080, segs=8)
    add_sphere(b2_grn, (-0.22, CAB_CY - 0.14, tz + 0.34), 0.20, 0.10, 0.12, u=8, v=6, rot=(0, 0, 0.3))
    add_sphere(b2_grn, (0.22, CAB_CY - 0.14, tz + 0.34), 0.20, 0.10, 0.12, u=8, v=6, rot=(0, 0, -0.3))
    templates.append([
        ("TopCaneRed", b2_red, M_FW_XMAS_RED),
        ("TopCaneWhite", b2_wht, M_FW_ARCH_WHITE),
        ("TopCaneHolly", b2_grn, M_FW_HOLLY_GREEN),
    ])

    # 款式 3：❄️ 极光璀璨六角冰晶皇冠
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
        # 稳坐前置悬挑球舱后排观景沙发，面朝局部 -Y（360° 全程 0 铁架遮挡正视中央 22 米圣诞巨树！）
        seat_anchor.location = (0.0, CAB_CY + 0.48, CAB_CZ - 0.66)
        seat_anchor.rotation_euler = (0, 0, 0)
        link_exclusively(seat_anchor, col_park)


# ==============================================================================
# 2. 🎠 直径18.6米大型巴洛克宫殿旋转木马 (`Carousel_Root` —— 恢弘大尺度 + 10外圈+6内圈共16匹高头大马)
# ==============================================================================
cr_x, cr_y = 23.5, -20.5
cr_z = eval_terrain_z(cr_x, cr_y)
CAROUSEL_R = 8.6

cr_root = bpy.data.objects.new("Carousel_Root", None)
cr_root.location = (cr_x, cr_y, cr_z)
link_exclusively(cr_root, col_park)

# 2A) 双阶暖金镶边红木大型迎宾底座 (外径达 18.8 米！)
bm_cr_step = bmesh.new()
bm_cr_step_gold = bmesh.new()
for sr, sh, sz in [(CAROUSEL_R + 0.80, 0.24, 0.12), (CAROUSEL_R + 0.34, 0.24, 0.36)]:
    sc = bmesh.ops.create_cone(bm_cr_step, cap_ends=True, cap_tris=False, segments=56, radius1=sr, radius2=sr, depth=sh)
    for v in sc["verts"]:
        v.co += Vector((0, 0, sz))
    add_torus(bm_cr_step_gold, (0, 0, sz + sh * 0.45), sr + 0.03, 0.045, maj_seg=56, min_seg=6)
make_obj("Carousel_SteppedBase", bm_cr_step, M_CR_CORAL_FRIEZE, col_park, parent=cr_root)
make_obj("Carousel_SteppedGoldTrim", bm_cr_step_gold, M_CR_ANTIQUE_GOLD, col_park, parent=cr_root)

# 2B) 华丽 16 面大型巴洛克宫廷檐口 (高挑 6.25m~7.50m 檐高，宝顶总高 12.6m！)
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
    v_fb0 = bm_frieze_coral.verts.new(p_b0)
    v_fb1 = bm_frieze_coral.verts.new(p_b1)
    v_ft1 = bm_frieze_coral.verts.new(p_t1)
    v_ft0 = bm_frieze_coral.verts.new(p_t0)
    bm_frieze_coral.faces.new((v_fb0, v_fb1, v_ft1, v_ft0))
    vi_fb0 = bm_frieze_coral.verts.new(p_b0 * Vector((0.985, 0.985, 1.0)))
    vi_fb1 = bm_frieze_coral.verts.new(p_b1 * Vector((0.985, 0.985, 1.0)))
    vi_ft1 = bm_frieze_coral.verts.new(p_t1 * Vector((0.985, 0.985, 1.0)))
    vi_ft0 = bm_frieze_coral.verts.new(p_t0 * Vector((0.985, 0.985, 1.0)))
    bm_frieze_coral.faces.new((vi_fb1, vi_fb0, vi_ft0, vi_ft1))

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

    add_strut(
        bm_palace_cream,
        (r_in_ceil * c0, r_in_ceil * s0, z_ceil + 0.24),
        (r_out_ceil * c0, r_out_ceil * s0, z_ceil - 0.03),
        0.115,
        0.115,
        segs=8,
    )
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

# 2C) 宽阔旋转圆台 (`Carousel_Turntable`)：半径 8.5m 暖柚木地板 + 2.48m 巴洛克中心宫殿殿柱 + 10外圈+6内圈立杆！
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
# 3. 🎢 38.5米高耸云霄白桁架红轨黄车过山车 (`RollerCoaster_Root` + `CoasterCar_0..2` —— 耸立于林海之上！)
# ==============================================================================
coaster_ctrl_blender = [
    (4.0, -33.5, 2.5),      # 0: 南广场外侧嘉年华出发站台
    (21.0, -37.5, 10.8),    # 1: 东南高仰角链条爬升段
    (40.5, -30.5, 25.5),    # 2: 旋转木马外侧高空爬升段 (25.5m 高越林冠！)
    (50.5, -8.0, 38.5),     # 3: 东侧全园第一云霄主峰 38.5m 极速俯冲峰顶！
    (47.5, 15.0, 11.2),     # 4: 27米落差第一极速俯冲深谷
    (37.5, 36.5, 29.8),     # 5: 东北 29.8m 第二云霄驼峰坡
    (14.0, 45.5, 14.0),     # 6: 北部高速大回环
    (-14.0, 44.5, 32.0),    # 7: 西北 32.0m 第三极光巅峰俯瞰圣树
    (-36.5, 31.5, 11.8),    # 8: 溜冰湖北岸外缘俯冲坡
    (-50.5, 8.0, 26.2),     # 9: 西侧 26.2m 空中高盘旋坡
    (-53.0, -16.5, 10.8),   # 10: 巨型摩天轮西外侧宽阔掠地高速弯
    (-33.5, -37.5, 21.0),   # 11: 西南 21.0m 回程飞跃高坡
    (-12.5, -37.0, 4.8),    # 12: 进站平缓减速弯
]


def catmull_rom_closed(pts, samples_per_seg=22):
    n = len(pts)
    vecs = [Vector(p) for p in pts]
    out = []
    for i in range(n):
        p0 = vecs[(i - 1) % n]
        p1 = vecs[i]
        p2 = vecs[(i + 1) % n]
        p3 = vecs[(i + 2) % n]
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2 = t * t
            t3 = t2 * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append(pt)
    return out


track_pts_bl = catmull_rom_closed(coaster_ctrl_blender, samples_per_seg=24)
N_TRK = len(track_pts_bl)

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
SPINE_RAD = 0.125

bent_frames = []

for i in range(N_TRK):
    p_prev = track_pts_bl[(i - 1) % N_TRK]
    p_curr = track_pts_bl[i]
    p_next = track_pts_bl[(i + 1) % N_TRK]

    tang = (p_next - p_prev).normalized()
    t_prev = (p_curr - p_prev).normalized()
    t_next = (p_next - p_curr).normalized()
    curv_z = t_prev.cross(t_next).z
    bank_ang = max(-0.46, min(0.46, curv_z * 6.5))

    world_up = Vector((0, 0, 1))
    flat_side = tang.cross(world_up).normalized()
    flat_up = flat_side.cross(tang).normalized()
    side_v = (flat_side * math.cos(bank_ang) + flat_up * math.sin(bank_ang)).normalized()
    up_v = side_v.cross(tang).normalized()

    pL = p_curr - side_v * RAIL_GAUGE
    pR = p_curr + side_v * RAIL_GAUGE
    pSpine = p_curr - up_v * 0.40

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

    pCrossMid = p_curr - up_v * 0.06
    add_box(
        bm_rc_ties_brown,
        pCrossMid,
        (RAIL_GAUGE * 2.15, 0.13, 0.07),
        rot=tang.to_track_quat("Y", "Z").to_euler(),
    )
    if i % 2 == 0:
        add_strut(bm_rc_red_rails, pSpine, pL, 0.048, 0.048, segs=5, cap=False)
        add_strut(bm_rc_red_rails, pSpine, pR, 0.048, 0.048, segs=5, cap=False)

    if i % 6 == 0 and not (abs(pSpine.x) < 4.5 and pSpine.y < -24.0):
        gz = eval_terrain_z(pSpine.x, pSpine.y) - 0.20
        h_total = pSpine.z - gz
        if h_total > 0.9:
            top_half_w = 0.60
            bot_half_w = top_half_w + h_total * 0.115
            topL = Vector((pSpine.x, pSpine.y, pSpine.z - 0.05)) - flat_side * top_half_w
            topR = Vector((pSpine.x, pSpine.y, pSpine.z - 0.05)) + flat_side * top_half_w
            botL = Vector((pSpine.x, pSpine.y, gz)) - flat_side * bot_half_w
            botR = Vector((pSpine.x, pSpine.y, gz)) + flat_side * bot_half_w

            add_strut(bm_rc_white_truss, topL, topR, 0.11, 0.11, segs=6)
            add_strut(bm_rc_white_truss, topL, botL, 0.125, 0.165, segs=6)
            add_strut(bm_rc_white_truss, topR, botR, 0.125, 0.165, segs=6)

            n_tiers = max(1, int(h_total / 3.6))
            for ti in range(n_tiers):
                f0 = ti / n_tiers
                f1 = (ti + 1) / n_tiers
                qL0 = topL.lerp(botL, f0)
                qR0 = topR.lerp(botR, f0)
                qL1 = topL.lerp(botL, f1)
                qR1 = topR.lerp(botR, f1)
                if ti > 0:
                    add_strut(bm_rc_white_truss, qL0, qR0, 0.078, 0.078, segs=5, cap=False)
                add_strut(bm_rc_white_truss, qL0, qR1, 0.060, 0.060, segs=5, cap=False)
                add_strut(bm_rc_white_truss, qR0, qL1, 0.060, 0.060, segs=5, cap=False)

            bent_frames.append((pSpine.copy(), topL, topR, botL, botR, h_total))

for bi in range(len(bent_frames)):
    b_curr = bent_frames[bi]
    b_next = bent_frames[(bi + 1) % len(bent_frames)]
    if (b_curr[0] - b_next[0]).length < 13.5 and b_curr[5] > 7.5 and b_next[5] > 7.5:
        for frac_b in (0.35, 0.70):
            mL0 = b_curr[1].lerp(b_curr[3], frac_b)
            mR0 = b_curr[2].lerp(b_curr[4], frac_b)
            mL1 = b_next[1].lerp(b_next[3], frac_b)
            mR1 = b_next[2].lerp(b_next[4], frac_b)
            add_strut(bm_rc_white_truss, mL0, mL1, 0.065, 0.065, segs=5, cap=False)
            add_strut(bm_rc_white_truss, mR0, mR1, 0.065, 0.065, segs=5, cap=False)

for i in range(N_TRK):
    inext = (i + 1) % N_TRK
    for rings_arr in (left_rail_rings, right_rail_rings, spine_rings):
        for s in range(6):
            sn = (s + 1) % 6
            bm_rc_red_rails.faces.new((rings_arr[i][s], rings_arr[i][sn], rings_arr[inext][sn], rings_arr[inext][s]))

make_obj("RollerCoaster_TwinRails", bm_rc_red_rails, M_RC_RED_RAIL, col_park, parent=rc_root)
make_obj("RollerCoaster_TrackTies", bm_rc_ties_brown, M_RC_DARK_TIE, col_park, parent=rc_root)
make_obj("RollerCoaster_WhiteLatticeSupports", bm_rc_white_truss, M_RC_WHITE_TRUSS, col_park, parent=rc_root)

# 3B) 嘉年华条纹候车站台遮阳篷与白色护栏 (位于 (4.0, -33.5))
st_x, st_y = 4.0, -33.5
st_z = eval_terrain_z(st_x, st_y)
bm_st_wood = bmesh.new()
bm_st_white = bmesh.new()
bm_st_blue = bmesh.new()
bm_st_coral = bmesh.new()
bm_st_bulbs = bmesh.new()

add_box(bm_st_wood, (st_x, st_y, st_z + 0.68), (10.2, 5.6, 1.50), bevel=0.04)
for sx_p in (st_x - 4.5, st_x + 4.5):
    for sy_p in (st_y - 2.4, st_y + 2.4):
        add_strut(bm_st_white, (sx_p, sy_p, st_z + 1.40), (sx_p, sy_p, st_z + 4.95), 0.095, 0.085, segs=8)
n_stripes = 12
for si in range(n_stripes):
    x0 = (st_x - 5.0) + 10.0 * (si / n_stripes)
    x1 = (st_x - 5.0) + 10.0 * ((si + 1) / n_stripes)
    xm = 0.5 * (x0 + x1)
    t_bm = bm_st_blue if si % 2 == 0 else bm_st_coral
    for y_side in (-1.0, 1.0):
        va = t_bm.verts.new((x0, st_y, st_z + 5.85))
        vb = t_bm.verts.new((x1, st_y, st_z + 5.85))
        vc = t_bm.verts.new((x1, st_y + y_side * 2.85, st_z + 4.85))
        vd = t_bm.verts.new((x0, st_y + y_side * 2.85, st_z + 4.85))
        if y_side > 0:
            t_bm.faces.new((va, vb, vc, vd))
        else:
            t_bm.faces.new((vb, va, vd, vc))
    add_sphere(bm_st_bulbs, (xm, st_y - 2.85, st_z + 4.78), 0.072, u=6, v=5)
    add_sphere(bm_st_bulbs, (xm, st_y + 2.85, st_z + 4.78), 0.072, u=6, v=5)

make_obj("RollerCoaster_StationPlatform", bm_st_wood, M_CR_WOOD_FLOOR, col_park, parent=rc_root)
make_obj("RollerCoaster_StationPosts", bm_st_white, M_RC_WHITE_TRUSS, col_park, parent=rc_root)
make_obj("RollerCoaster_AwningBlue", bm_st_blue, M_RC_AWNING_BLUE, col_park, parent=rc_root)
make_obj("RollerCoaster_AwningCoral", bm_st_coral, M_RC_AWNING_CORAL, col_park, parent=rc_root)
make_obj("RollerCoaster_StationLights", bm_st_bulbs, M_CR_BULB_WARM, col_park, parent=rc_root)

# 3C) 3 节金丝雀黄流线型过山车车厢 (`CoasterCar_0..2` —— 复刻参考图1：明黄车壳 + 炭黑软垫高背桶椅 + 镀铬U形安全压杠！)
# 注意局部坐标系：Blender -Y 导出为 Three.js +Z (即 car.lookAt 前进方向！)，Blender +Z 导出为 Three.js +Y (向上)！
for car_i in range(3):
    car_grp = bpy.data.objects.new(f"CoasterCar_{car_i}", None)
    link_exclusively(car_grp, col_park)

    bm_yellow = bmesh.new()
    bm_black = bmesh.new()
    bm_chrome = bmesh.new()
    bm_lamp = bmesh.new()

    # 底盘与车轮转向架
    add_box(bm_black, (0, 0, 0.16), (1.16, 2.10, 0.16), bevel=0.03)
    for wy in (-0.72, 0.72):
        for wx in (-0.58, 0.58):
            add_strut(bm_chrome, (wx - 0.06, wy, 0.06), (wx + 0.06, wy, 0.06), 0.13, 0.13, segs=14)

    # 明亮金丝雀黄一体式圆润流线型车壳 (左右高围边 + 前鼻流线整流罩 + 后部微翘尾翼)
    # 地板下凹使乘客坐进去稳稳包裹在黄色车壳与黑色皮椅内！
    nose_len = 0.62 if car_i == 0 else 0.36
    # 前引擎盖 (-Y 方向)
    add_box(bm_yellow, (0, -0.82 - nose_len * 0.35, 0.44), (1.28, nose_len + 0.25, 0.52), rot=(-0.18 if car_i == 0 else -0.08, 0, 0), bevel=0.14)
    # 后尾罩 (+Y 方向)
    add_box(bm_yellow, (0, 0.96, 0.56), (1.34, 0.38, 0.68), bevel=0.12)
    # 左右两侧明黄色高质感流线侧围板与宽圆包边扶手 (完全对应参考图1两侧明黄色斜向侧框！)
    for sx_s in (-1.0, 1.0):
        add_box(bm_yellow, (sx_s * 0.61, 0.06, 0.52), (0.18, 1.88, 0.62), rot=(0, sx_s * 0.08, 0), bevel=0.065)
        add_polyline_tube(
            bm_yellow,
            [
                (sx_s * 0.56, -0.88, 0.68),
                (sx_s * 0.64, -0.15, 0.76),
                (sx_s * 0.64, 0.78, 0.88),
            ],
            [0.085, 0.095, 0.095],
            segs=12,
        )

    # 炭黑色饱满高靠背软垫皮革双人座椅 (带圆润头枕边翼，复刻参考图1黑色座椅靠背！)
    # 座垫顶面位于 z = 0.38，靠背位于 y = +0.56 (后侧)
    add_box(bm_black, (0, 0.08, 0.30), (1.04, 0.78, 0.18), bevel=0.05)
    add_box(bm_black, (0, 0.56, 0.74), (1.06, 0.20, 0.82), rot=(-0.14, 0, 0), bevel=0.07)
    # 座椅两侧黑色内衬软包护翼 (复刻参考图1黄色侧壁内侧的黑色软包条！)
    for sx_s in (-1.0, 1.0):
        add_box(bm_black, (sx_s * 0.50, 0.05, 0.56), (0.08, 1.38, 0.36), bevel=0.03)

    # 标志性【镜面抛光不锈钢 U 形安全压杠】(Chrome Safety Lap Bar —— 前伸至 y=-0.68 醒目横跨乘客身前，绝不被毛衣遮挡！)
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
    # 前排仪表台金属装饰边条
    add_polyline_tube(
        bm_chrome,
        [(-0.52, -0.82, 0.70), (0.0, -0.90, 0.72), (0.52, -0.82, 0.70)],
        [0.026, 0.026, 0.026],
        segs=10,
    )

    if car_i == 0:
        # 头车圆润复古双前大灯
        for sx_l in (-0.36, 0.36):
            add_sphere(bm_lamp, (sx_l, -1.26, 0.46), 0.11, 0.06, 0.11, u=12, v=8)
            add_torus(bm_chrome, (sx_l, -1.25, 0.46), 0.115, 0.02, maj_seg=16, min_seg=6, rot=(math.radians(90), 0, 0))

    if car_i < 2:
        # 车钩连杆
        add_strut(bm_chrome, (0, 1.12, 0.22), (0, 1.42, 0.22), 0.045, 0.045, segs=8)

    make_obj(f"CoasterCar_{car_i}_YellowBody", bm_yellow, M_RC_CANARY_YELLOW, col_park, parent=car_grp, subsurf=1)
    make_obj(f"CoasterCar_{car_i}_BlackSeat", bm_black, M_RC_SEAT_BLACK, col_park, parent=car_grp)
    make_obj(f"CoasterCar_{car_i}_ChromeLapBar", bm_chrome, M_RC_CHROME, col_park, parent=car_grp)
    if len(bm_lamp.faces) > 0:
        make_obj(f"CoasterCar_{car_i}_Headlights", bm_lamp, M_RC_HEADLIGHT, col_park, parent=car_grp)
    else:
        bm_lamp.free()

    # 在第 2 节车厢 (`CoasterCar_1`) 放置一对举手欢呼的呆萌羊毛毡小灰兔与橙色小狐狸乘客（致敬参考图1欢乐氛围！）
    if car_i == 1:
        bm_b_grey = bmesh.new()
        bm_b_pink = bmesh.new()
        bm_b_navy = bmesh.new()
        bm_f_org = bmesh.new()
        bm_f_crm = bmesh.new()
        bm_f_grn = bmesh.new()
        bm_eyes = bmesh.new()

        # 左侧欢呼小兔 (略微加高坐姿使头耳与挥手清晰跃出前车靠背上方，复刻参考图1双人同框构图！)
        bx_r, by_r = -0.30, 0.12
        add_sphere(bm_b_navy, (bx_r, by_r, 0.76), 0.18, 0.16, 0.26, u=14, v=10)
        add_sphere(bm_b_grey, (bx_r, by_r - 0.02, 1.14), 0.21, 0.20, 0.19, u=16, v=12)
        # 长兔耳
        for ex_s, tilt in [(-0.09, 0.18), (0.09, -0.12)]:
            add_sphere(bm_b_grey, (bx_r + ex_s, by_r, 1.48), 0.062, 0.036, 0.22, u=12, v=8, rot=(0, tilt, 0))
            add_sphere(bm_b_pink, (bx_r + ex_s, by_r - 0.024, 1.47), 0.036, 0.016, 0.16, u=10, v=6, rot=(0, tilt, 0))
        # 高举欢呼右手 + 扶压杠左手
        add_polyline_tube(bm_b_navy, [(bx_r - 0.16, by_r, 0.88), (bx_r - 0.34, by_r - 0.10, 1.22)], [0.050, 0.042], segs=8)
        add_sphere(bm_b_grey, (bx_r - 0.36, by_r - 0.12, 1.26), 0.055, u=8, v=6)
        add_polyline_tube(bm_b_navy, [(bx_r + 0.14, by_r, 0.84), (bx_r + 0.08, -0.66, 0.86)], [0.045, 0.038], segs=8)
        for ex_e in (-0.072, 0.072):
            add_sphere(bm_eyes, (bx_r + ex_e, by_r - 0.19, 1.16), 0.032, u=8, v=6)
        add_sphere(bm_b_pink, (bx_r, by_r - 0.21, 1.11), 0.028, u=8, v=6)

        # 右侧欢呼小狐狸 (x = +0.30, y = 0.12)
        fx_r, fy_r = 0.30, 0.12
        add_sphere(bm_f_grn, (fx_r, fy_r, 0.78), 0.19, 0.17, 0.28, u=14, v=10)
        add_box(bm_b_navy, (fx_r, fy_r - 0.16, 0.80), (0.05, 0.03, 0.25))  # 小领带
        add_sphere(bm_f_org, (fx_r, fy_r - 0.02, 1.18), 0.22, 0.21, 0.19, u=16, v=12)
        add_sphere(bm_f_crm, (fx_r, fy_r - 0.18, 1.11), 0.12, 0.14, 0.09, u=12, v=8)  # 狐狸奶白吻部
        # 尖狐耳
        for ex_s, tilt in [(-0.12, 0.24), (0.12, -0.24)]:
            ec = bmesh.ops.create_cone(bm_f_org, cap_ends=True, cap_tris=False, segments=10, radius1=0.085, radius2=0.01, depth=0.25)
            rm_e = Euler((0, tilt, 0), "XYZ").to_matrix()
            for v in ec["verts"]:
                v.co = Vector((fx_r + ex_s, fy_r + 0.01, 1.40)) + rm_e @ v.co
        # 高举欢呼左臂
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


# ==============================================================================
# 4. 同步导出 `park_rides.json` 与全新 `amusement_park.glb`
# ==============================================================================
park_rides_data = {
    "coaster": {
        "station": {"x": round(st_x, 2), "y": round(st_z + 1.25, 2), "z": round(-st_y, 2)},
        "controlPoints": [[round(px, 3), round(pz, 3), round(-py, 3)] for px, py, pz in coaster_ctrl_blender],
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
    json.dump(park_rides_data, fp, ensure_ascii=False, indent=2)

bpy.ops.object.select_all(action="DESELECT")
export_count = 0
for o in col_park.all_objects:
    if o.type in {"MESH", "EMPTY"}:
        o.select_set(True)
        export_count += 1

out_glb = os.path.join(ASSETS_DIR, "amusement_park.glb")
bpy.ops.export_scene.gltf(
    filepath=out_glb,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=False,
    export_materials="EXPORT",
)
print(f"SUCCESS_AMUSEMENT_PARK_V8: {out_glb} ({export_count} objects, {os.path.getsize(out_glb)} bytes)")
