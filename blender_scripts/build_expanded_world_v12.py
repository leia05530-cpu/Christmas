"""
极光圣诞奇幻游乐园 v12.0 · 490米宏大连绵雪原与五大主题分区扩建脚本 (build_expanded_world_v12.py)
- 保留已无损减面的 22 米奢华圣诞巨树全部节点 (`GrandTree_*`, `Tree_Top_PolarStar`)
- 将可漫游盆地扩大 3.4 倍（漫游直径 236m，总雪岭直径 490m），划分五大主题游乐区：
  1. 中央圣树庆典大广场 (R=0~32m) + 五向 6m 宽放射状星光圆石大道
  2. 西南花环摩天轮观景湾 (-58, -32) 平整迎宾露台
  3. 东南皇家巴洛克旋转木马苑 (+56, -30) + 欧式冬青红果树篱圆环花园
  4. 西北 38 米直径镜面极光大溜冰湖 (-56, +28) + 湖心星晶方尖碑岛 + 极光冰晶拱桥 + 12 簇发光水晶
  5. 东北北欧雪屋圣诞市集 (+52, +22) + 八角热可可糖果木亭 + 大型篝火晚会广场 (+45, +15)
- 布置 24 盏高挑维多利亚街灯、12 座全园雪人点位与 78 棵避开全部主干道/过山车走廊的参天覆雪巨杉！
"""
import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler

random.seed(20261212)

BASE_DIR = r"d:\antigravitywork\christmas-aurora-3d"
ASSETS_DIR = os.path.join(BASE_DIR, "web", "assets")
ISLAND_GLB = os.path.join(ASSETS_DIR, "island_scene.glb")
PINE_GLB = os.path.join(ASSETS_DIR, "tall_pine_unit.glb")

POND_BX, POND_BY = -56.0, 28.0
POND_RADIUS = 19.0  # 直径 38.0 米镜面极光大溜冰湖！

# 清空至纯净工厂场景并导入现有已减面优化的 22 米圣诞巨树与母树模板
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ISLAND_GLB)

# 仅保留 22 米中央圣诞巨树相关对象，清理旧版小地图地形/冰湖/木屋/旧树/旧雪人
KEEP_PREFIXES = ("GrandTree_", "Tree_Top_PolarStar", "MerryChristmas")
for obj in list(bpy.data.objects):
    if not obj.name.startswith(KEEP_PREFIXES):
        bpy.data.objects.remove(obj, do_unlink=True)

# 导入轻量 770 面高颜值参天巨杉母树模板
bpy.ops.import_scene.gltf(filepath=PINE_GLB)
pine_trunk_mesh = None
pine_foliage_mesh = None
pine_snow_mesh = None
pine_imported_objs = []
for obj in list(bpy.data.objects):
    if obj.name.startswith("UnitPine_"):
        pine_imported_objs.append(obj)
        if "Trunk" in obj.name:
            pine_trunk_mesh = obj.data
        elif "Foliage" in obj.name:
            pine_foliage_mesh = obj.data
        elif "Snow" in obj.name:
            pine_snow_mesh = obj.data


def set_bsdf_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return True
    return False


def make_mat(name, color, roughness=0.5, metallic=0.0, emit_color=None, emit_strength=0.0, coat=0.0):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c4 = (*color, 1.0) if len(color) == 3 else color
    set_bsdf_input(bsdf, ["Base Color"], c4)
    set_bsdf_input(bsdf, ["Roughness"], roughness)
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    if emit_color is not None and emit_strength > 0:
        ec = (*emit_color, 1.0) if len(emit_color) == 3 else emit_color
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], ec)
        set_bsdf_input(bsdf, ["Emission Strength"], emit_strength)
    else:
        set_bsdf_input(bsdf, ["Emission Strength"], 0.0)
    if coat > 0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return mat


def make_mesh_obj(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_M")
    bm.to_mesh(m)
    bm.free()
    if smooth:
        for p in m.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, m)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    if o.data.materials:
        o.data.materials[0] = mat
    else:
        o.data.materials.append(mat)
    return o


mat_snow = make_mat("Mat_Snow_Pure", (0.93, 0.96, 1.0), roughness=0.46, coat=0.22)
mat_stone = make_mat("Mat_Path_Stone", (0.30, 0.34, 0.42), roughness=0.72, metallic=0.05)
mat_pond_ice = make_mat("Mat_Skating_MirrorIce", (0.48, 0.86, 0.98), roughness=0.05, metallic=0.28, emit_color=(0.10, 0.58, 0.88), emit_strength=0.34, coat=0.95)
mat_trim_wood = make_mat("Mat_Cabin_CedarTrim", (0.44, 0.24, 0.11), roughness=0.62)
mat_window_warm = make_mat("Mat_Cabin_WarmWindow", (1.0, 0.84, 0.38), roughness=0.12, emit_color=(1.0, 0.72, 0.24), emit_strength=4.5)
mat_iron = make_mat("Mat_Dark_Iron", (0.09, 0.10, 0.13), roughness=0.38, metallic=0.82)
mat_fire = make_mat("Mat_Campfire_Flame", (1.0, 0.46, 0.06), roughness=0.15, emit_color=(1.0, 0.42, 0.05), emit_strength=6.2)
mat_crystal_cyan = make_mat("Mat_Crystal_Cyan", (0.20, 0.96, 0.90), roughness=0.12, emit_color=(0.14, 0.95, 0.88), emit_strength=2.4)
mat_crystal_violet = make_mat("Mat_Crystal_Violet", (0.72, 0.36, 1.0), roughness=0.14, emit_color=(0.64, 0.28, 0.98), emit_strength=2.1)
mat_holly = make_mat("Mat_Holly_BushGreen", (0.06, 0.38, 0.20), roughness=0.68)
mat_berry = make_mat("Mat_Holly_BerryRed", (0.88, 0.08, 0.14), roughness=0.22, emit_color=(0.85, 0.08, 0.14), emit_strength=0.55)
mat_gold = make_mat("Mat_Royal_BrightGold", (0.98, 0.78, 0.24), roughness=0.20, metallic=0.86, emit_color=(1.0, 0.76, 0.22), emit_strength=0.9)
mat_candy_red = make_mat("Mat_Candy_GlossRed", (0.86, 0.10, 0.14), roughness=0.32)


# ==============================================================================
# 1. 解析式大世界地形函数 (与前端 main.js evalBlenderTerrainHeight 100% 严丝合缝！)
# ==============================================================================
FLAT_PADS = [
    (-58.0, -32.0, 18.0),  # 西南摩天轮广场
    (56.0, -30.0, 16.0),   # 东南旋转木马宫殿苑
    (6.0, -48.0, 14.0),    # 南侧极光巨龙过山车出发站台
    (52.0, 22.0, 18.0),    # 东北北欧雪屋圣诞市集与篝火广场
]


def eval_terrain_height(bx, by):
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


# 构建半径 245m (直径 490m) 高精度径向雪原网格
bm_ter = bmesh.new()
rings_n = 72
segs_n = 112
t_rings = []
center_v = bm_ter.verts.new((0.0, 0.0, eval_terrain_height(0.0, 0.0)))

for ir in range(1, rings_n + 1):
    tr = ir / rings_n
    rad = (tr ** 1.32) * 245.0
    row = []
    for iseg in range(segs_n):
        ang = (2.0 * math.pi * iseg) / segs_n
        px, py = rad * math.cos(ang), rad * math.sin(ang)
        row.append(bm_ter.verts.new((px, py, eval_terrain_height(px, py))))
    t_rings.append(row)

for iseg in range(segs_n):
    isn = (iseg + 1) % segs_n
    bm_ter.faces.new((center_v, t_rings[0][iseg], t_rings[0][isn]))
for ir in range(len(t_rings) - 1):
    for iseg in range(segs_n):
        isn = (iseg + 1) % segs_n
        bm_ter.faces.new((t_rings[ir][iseg], t_rings[ir + 1][iseg], t_rings[ir + 1][isn], t_rings[ir][isn]))

snow_obj = make_mesh_obj("Island_SnowCap", bm_ter, mat_snow)


# ==============================================================================
# 2. 西北 38米直径镜面极光大溜冰湖 + 湖心星晶方尖碑岛 + 宽阔木栈桥 + 环湖极光冰晶簇
# ==============================================================================
bm_pond = bmesh.new()
pc = bmesh.ops.create_cone(bm_pond, cap_ends=True, cap_tris=False, segments=72, radius1=POND_RADIUS * 0.96, radius2=POND_RADIUS * 0.96, depth=0.10)
for v in pc["verts"]:
    v.co += Vector((POND_BX, POND_BY, 0.07))
make_mesh_obj("Frozen_Skating_Pond", bm_pond, mat_pond_ice)

# 环湖柔和覆雪堤岸与原木观景栈桥
bm_bank = bmesh.new()
for k in range(56):
    ba = 2.0 * math.pi * k / 56.0
    if abs(ba) < 0.22:
        continue  # 留出东岸栈桥入口
    bx_k = POND_BX + (POND_RADIUS + 0.8) * math.cos(ba)
    by_k = POND_BY + (POND_RADIUS + 0.8) * math.sin(ba)
    sp = bmesh.ops.create_uvsphere(bm_bank, u_segments=10, v_segments=8, radius=1.45)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * 1.35 + bx_k, v.co.y * 1.35 + by_k, v.co.z * 0.36 + eval_terrain_height(bx_k, by_k) + 0.08))
make_mesh_obj("Frozen_Pond_SnowyBank", bm_bank, mat_snow)

bm_pier = bmesh.new()
for k in range(18):
    px_p = POND_BX + POND_RADIUS + 2.8 - k * 0.48
    plk = bmesh.ops.create_cube(bm_pier, size=1.0)
    for v in plk["verts"]:
        v.co = Vector((v.co.x * 0.38 + px_p, v.co.y * 3.8 + POND_BY, v.co.z * 0.12 + 0.36))
make_mesh_obj("Frozen_Skating_Pier", bm_pier, mat_trim_wood, smooth=False)

# 湖心星晶岛 7.2m 发光极光水晶方尖碑 + 环湖 14 簇双色极光冰晶
bm_crys_cyan = bmesh.new()
bm_crys_viol = bmesh.new()
bm_crys_gold = bmesh.new()

# 湖心主星晶碑
for ci, (ox, oy, rad_c, h_c, tilt_x, tilt_y) in enumerate([
    (0.0, 0.0, 0.72, 6.2, 0.0, 0.0),
    (0.85, 0.45, 0.42, 3.6, 0.18, -0.14),
    (-0.82, 0.50, 0.40, 3.4, -0.16, -0.18),
    (0.45, -0.85, 0.38, 3.1, 0.14, 0.20),
    (-0.55, -0.78, 0.44, 3.8, -0.20, 0.15),
]):
    t_bm = bm_crys_cyan if ci % 2 == 0 else bm_crys_viol
    cc = bmesh.ops.create_cone(t_bm, cap_ends=True, cap_tris=False, segments=6, radius1=rad_c, radius2=0.04, depth=h_c)
    rm = Euler((tilt_x, tilt_y, ci * 0.7), "XYZ").to_matrix()
    for v in cc["verts"]:
        v.co = rm @ (v.co + Vector((0, 0, h_c * 0.45))) + Vector((POND_BX + ox, POND_BY + oy, 0.42))

# 湖心星环冠
st_sp = bmesh.ops.create_uvsphere(bm_crys_gold, u_segments=12, v_segments=8, radius=0.45)
for v in st_sp["verts"]:
    v.co += Vector((POND_BX, POND_BY, 6.75))

# 环湖岸边 14 簇梦幻发光水晶群
for ki in range(14):
    ka = 0.35 + (2.0 * math.pi - 0.70) * ki / 13.0
    kx = POND_BX + (POND_RADIUS + 0.5) * math.cos(ka)
    ky = POND_BY + (POND_RADIUS + 0.5) * math.sin(ka)
    kz = eval_terrain_height(kx, ky)
    t_bm = bm_crys_cyan if ki % 2 == 0 else bm_crys_viol
    for sub_i, (sox, soy, sr, sh, stx) in enumerate([(0, 0, 0.36, 2.2, 0.12), (0.35, -0.25, 0.24, 1.45, -0.22), (-0.32, 0.28, 0.22, 1.35, 0.24)]):
        cc = bmesh.ops.create_cone(t_bm, cap_ends=True, cap_tris=False, segments=6, radius1=sr, radius2=0.03, depth=sh)
        rm = Euler((stx, -stx * 0.7, ka + sub_i), "XYZ").to_matrix()
        for v in cc["verts"]:
            v.co = rm @ (v.co + Vector((0, 0, sh * 0.45))) + Vector((kx + sox, ky + soy, kz))

make_mesh_obj("Lake_AuroraCrystalsCyan", bm_crys_cyan, mat_crystal_cyan, smooth=False)
make_mesh_obj("Lake_AuroraCrystalsViolet", bm_crys_viol, mat_crystal_violet, smooth=False)
make_mesh_obj("Lake_CenterCrystalStar", bm_crys_gold, mat_gold)


# ==============================================================================
# 3. 恢弘五向放射状 5.6m 宽圆石庆典大道与圣树环岛 (`Island_StonePathways`)
# ==============================================================================
bm_path = bmesh.new()

# 中央圣树与蒸汽小火车外围礼仪环道 (R = 12.6m)
for k in range(56):
    ang = 2.0 * math.pi * k / 56.0
    sx, sy = 12.6 * math.cos(ang), 12.6 * math.sin(ang)
    st = bmesh.ops.create_cone(bm_path, cap_ends=True, cap_tris=False, segments=8, radius1=0.95, radius2=0.95, depth=0.08)
    for v in st["verts"]:
        v.co += Vector((sx, sy, eval_terrain_height(sx, sy) + 0.02))

road_Network = [
    # 1) 南向嘉年华与过山车站台主大道: (0, -13) -> (4, -46)
    [(4.0 * t + 0.5 * math.sin(t * 3.14), -13.0 - t * 33.0) for t in [i / 24.0 for i in range(25)]],
    # 2) 西南摩天轮星光大道: (-11.5, -5.5) -> (-48.5, -27.5)
    [(-11.5 - t * 37.0, -5.5 - t * 22.0 - 1.8 * math.sin(t * 3.14)) for t in [i / 26.0 for i in range(27)]],
    # 3) 东南旋转木马皇家大道: (11.5, -5.5) -> (46.5, -25.5)
    [(11.5 + t * 35.0, -5.5 - t * 20.0 - 1.8 * math.sin(t * 3.14)) for t in [i / 26.0 for i in range(27)]],
    # 4) 西北 38m 镜面冰湖景观道: (-11.0, 6.0) -> (-35.5, 28.0)
    [(-11.0 - t * 24.5, 6.0 + t * 22.0 + 1.6 * math.sin(t * 3.14)) for t in [i / 22.0 for i in range(23)]],
    # 5) 东北北欧雪屋与篝火市集大道: (11.0, 6.0) -> (46.0, 18.5)
    [(11.0 + t * 35.0, 6.0 + t * 12.5 + 2.0 * math.sin(t * 3.14)) for t in [i / 24.0 for i in range(25)]],
]

for r_pts in road_Network:
    for idx_p, (rx, ry) in enumerate(r_pts):
        for side_off in (-1.25, 0.0, 1.25):
            ox = rx + side_off * 0.85 + random.uniform(-0.16, 0.16)
            oy = ry + random.uniform(-0.16, 0.16)
            st = bmesh.ops.create_cone(bm_path, cap_ends=True, cap_tris=False, segments=8, radius1=random.uniform(0.75, 0.98), radius2=0.88, depth=0.08)
            for v in st["verts"]:
                v.co = Vector((v.co.x * 1.15 + ox, v.co.y * 0.95 + oy, v.co.z + eval_terrain_height(ox, oy) + 0.02))

make_mesh_obj("Island_StonePathways", bm_path, mat_stone)


# ==============================================================================
# 4. 东北雪屋市集【大篝火晚会广场 + 八角热可可圣诞木亭】 & 东南木马苑【冬青红果树篱环】
# ==============================================================================
cf_x, cf_y = 45.0, 15.0  # Three.js: (45.0, y, -15.0)
cf_z = eval_terrain_height(cf_x, cf_y)
bm_cfr = bmesh.new()
bm_cfs = bmesh.new()
for k in range(16):
    ang = 2.0 * math.pi * k / 16.0
    st = bmesh.ops.create_icosphere(bm_cfs, subdivisions=1, radius=0.34)
    for v in st["verts"]:
        v.co += Vector((cf_x + 1.55 * math.cos(ang), cf_y + 1.55 * math.sin(ang), cf_z + 0.14))
for byaw, bx_o, by_o in [(25, -3.4, -2.0), (-45, 2.4, 3.2), (125, -2.8, 2.8), (-145, 3.2, -2.2)]:
    lg = bmesh.ops.create_cone(bm_cfr, cap_ends=True, cap_tris=False, segments=12, radius1=0.30, radius2=0.30, depth=3.2)
    for v in lg["verts"]:
        v.co = Euler((math.radians(90), 0, math.radians(byaw)), "XYZ").to_matrix() @ v.co + Vector((cf_x + bx_o, cf_y + by_o, eval_terrain_height(cf_x + bx_o, cf_y + by_o) + 0.30))
make_mesh_obj("Campfire_StoneRing", bm_cfs, mat_stone)
make_mesh_obj("Campfire_PlazaRingAndBenches", bm_cfr, mat_trim_wood)

bm_flm = bmesh.new()
for ox, oy, fr, fh in [(0, 0, 0.85, 2.25), (-0.34, 0.22, 0.52, 1.55), (0.36, -0.20, 0.55, 1.65)]:
    fc = bmesh.ops.create_cone(bm_flm, cap_ends=True, cap_tris=False, segments=12, radius1=fr, radius2=0.04, depth=fh)
    for v in fc["verts"]:
        v.co += Vector((ox, oy, fh * 0.5))
make_mesh_obj("Campfire_GlowingFlame", bm_flm, mat_fire, loc=(cf_x, cf_y, cf_z + 0.16))

# 东北圣诞市集八角热可可糖果木亭 (54.0, 24.5)
gz_x, gz_y = 54.0, 24.5
gz_z = eval_terrain_height(gz_x, gz_y)
bm_gz_wood = bmesh.new()
bm_gz_roof = bmesh.new()
bm_gz_snow = bmesh.new()
bm_gz_bulb = bmesh.new()

base_c = bmesh.ops.create_cone(bm_gz_wood, cap_ends=True, cap_tris=False, segments=8, radius1=3.8, radius2=3.9, depth=0.32)
for v in base_c["verts"]:
    v.co += Vector((gz_x, gz_y, gz_z + 0.16))
cnt_c = bmesh.ops.create_cone(bm_gz_wood, cap_ends=True, cap_tris=False, segments=8, radius1=2.3, radius2=2.3, depth=1.05)
for v in cnt_c["verts"]:
    v.co += Vector((gz_x, gz_y, gz_z + 0.82))
for pi in range(8):
    pa = 2.0 * math.pi * pi / 8.0
    px_g, py_g = gz_x + 3.25 * math.cos(pa), gz_y + 3.25 * math.sin(pa)
    pc_o = bmesh.ops.create_cone(bm_gz_wood, cap_ends=True, cap_tris=False, segments=8, radius1=0.12, radius2=0.11, depth=3.2)
    for v in pc_o["verts"]:
        v.co += Vector((px_g, py_g, gz_z + 1.85))
    blb = bmesh.ops.create_uvsphere(bm_gz_bulb, u_segments=8, v_segments=6, radius=0.12)
    for v in blb["verts"]:
        v.co += Vector((gz_x + 3.45 * math.cos(pa), gz_y + 3.45 * math.sin(pa), gz_z + 3.32))

rf_c = bmesh.ops.create_cone(bm_gz_roof, cap_ends=True, cap_tris=False, segments=8, radius1=4.15, radius2=0.15, depth=2.15)
for v in rf_c["verts"]:
    v.co += Vector((gz_x, gz_y, gz_z + 4.45))
sn_c = bmesh.ops.create_cone(bm_gz_snow, cap_ends=True, cap_tris=False, segments=8, radius1=4.22, radius2=0.35, depth=0.45)
for v in sn_c["verts"]:
    v.co += Vector((gz_x, gz_y, gz_z + 3.72))

make_mesh_obj("Village_MarketGazeboWood", bm_gz_wood, mat_trim_wood, smooth=False)
make_mesh_obj("Village_MarketGazeboRoof", bm_gz_roof, mat_candy_red)
make_mesh_obj("Village_MarketGazeboSnow", bm_gz_snow, mat_snow)
make_mesh_obj("Village_MarketGazeboLights", bm_gz_bulb, mat_window_warm)

# 东南旋转木马外围欧式冬青红果树篱花园环 (中心 56, -30, 半径 13.8m, 留出迎宾敞口)
bm_hdg_grn = bmesh.new()
bm_hdg_snow = bmesh.new()
bm_hdg_bry = bmesh.new()
for hi in range(28):
    ha = 2.0 * math.pi * hi / 28.0
    # 留出西北向主干道入口与南向观景口
    if 2.25 < ha < 3.05 or -1.9 < ha < -1.2:
        continue
    hx = 56.0 + 13.8 * math.cos(ha)
    hy = -30.0 + 13.8 * math.sin(ha)
    hz = eval_terrain_height(hx, hy)
    bush = bmesh.ops.create_uvsphere(bm_hdg_grn, u_segments=10, v_segments=8, radius=1.05)
    for v in bush["verts"]:
        v.co = Vector((v.co.x * 1.25 + hx, v.co.y * 1.25 + hy, v.co.z * 0.72 + hz + 0.52))
    cap_s = bmesh.ops.create_uvsphere(bm_hdg_snow, u_segments=8, v_segments=6, radius=0.88)
    for v in cap_s["verts"]:
        v.co = Vector((v.co.x * 1.15 + hx, v.co.y * 1.15 + hy, v.co.z * 0.28 + hz + 1.05))
    if hi % 2 == 0:
        br = bmesh.ops.create_uvsphere(bm_hdg_bry, u_segments=6, v_segments=5, radius=0.14)
        for v in br["verts"]:
            v.co += Vector((hx - 0.65 * math.cos(ha), hy - 0.65 * math.sin(ha), hz + 0.85))

make_mesh_obj("CarouselGarden_HollyHedges", bm_hdg_grn, mat_holly)
make_mesh_obj("CarouselGarden_HedgeSnow", bm_hdg_snow, mat_snow)
make_mesh_obj("CarouselGarden_HollyBerries", bm_hdg_bry, mat_berry)


# ==============================================================================
# 5. 全园 24 盏高挑维多利亚街灯 + 12 个雪人点位 + 78 棵外围/分区间参天覆雪巨杉
# ==============================================================================
lamp_spots = [
    # 南向主迎宾大道双排灯廊
    (-3.8, -15.5, 90), (3.8, -15.5, -90),
    (-4.2, -28.0, 90), (4.2, -28.0, -90),
    (-4.5, -40.5, 90), (4.5, -40.5, -90),
    # 西南摩天轮星光大道
    (-22.0, -14.5, 145), (-36.0, -22.5, 145), (-46.5, -24.0, -35),
    # 东南旋转木马皇家大道
    (22.0, -14.5, 35), (36.0, -22.5, 35), (44.5, -21.0, -145),
    # 西北 38m 镜面冰湖大道与湖岸
    (-20.5, 12.5, -135), (-32.5, 23.5, -135), (-38.5, 34.5, -90), (-56.0, 49.0, 180),
    # 东北北欧雪屋与篝火市集大道
    (22.0, 10.5, -35), (35.5, 15.5, -35), (48.5, 22.5, -120), (59.5, 16.5, 150),
    # 圣树北广场观景灯（仰望极光巨龙号 360° 垂直大回环！）
    (-12.5, 14.5, 180), (12.5, 14.5, 180),
]

bm_lamps_iron = bmesh.new()
bm_lamps_glow = bmesh.new()
for lx, ly, lyaw in lamp_spots:
    lz = eval_terrain_height(lx, ly) - 0.04
    rm = Euler((0, 0, math.radians(lyaw)), "XYZ").to_matrix()
    pl = bmesh.ops.create_cone(bm_lamps_iron, cap_ends=True, cap_tris=False, segments=10, radius1=0.17, radius2=0.075, depth=4.4)
    for v in pl["verts"]:
        v.co = rm @ (v.co + Vector((0, 0, 2.2))) + Vector((lx, ly, lz))
    arm = bmesh.ops.create_cube(bm_lamps_iron, size=1.0)
    for v in arm["verts"]:
        v.co = rm @ Vector((v.co.x * 0.075, v.co.y * 0.92 - 0.46, v.co.z * 0.075 + 4.28)) + Vector((lx, ly, lz))
    gl = bmesh.ops.create_uvsphere(bm_lamps_glow, u_segments=10, v_segments=8, radius=0.28)
    for v in gl["verts"]:
        v.co = rm @ (v.co + Vector((0, -0.84, 3.96))) + Vector((lx, ly, lz))
make_mesh_obj("Grand_StreetLamps_Iron", bm_lamps_iron, mat_iron)
make_mesh_obj("Grand_StreetLamps_Glow", bm_lamps_glow, mat_window_warm)

# 10 个全园雪人锚点对象 (PartySnowman_0..9，供 main.js 自动克隆呆萌羊毛毡雪人！)
snowman_spots = [
    (-13.8, -8.5, 35),
    (13.8, -8.5, -35),
    (-14.5, 9.5, 140),
    (14.5, 9.5, -140),
    (-43.5, -24.5, 55),   # 摩天轮迎宾雪人
    (41.5, -24.5, -55),   # 旋转木马迎宾雪人
    (-35.5, 24.5, -120),  # 冰湖栈桥迎宾雪人
    (41.0, 18.5, -45),    # 篝火营地雪人
    (-6.5, -42.5, 15),    # 过山车站台迎宾雪人
    (50.5, 28.5, -150),   # 圣诞市集木亭雪人
]
for sm_i, (sx, sy, syaw) in enumerate(snowman_spots):
    sz = eval_terrain_height(sx, sy)
    sm_empty = bpy.data.objects.new(f"PartySnowman_{sm_i}", None)
    sm_empty.location = (sx, sy, sz)
    sm_empty.rotation_euler = (0, 0, math.radians(syaw))
    bpy.context.scene.collection.objects.link(sm_empty)

# 78 棵参天覆雪巨杉：严格避开五大主题区、五向放射大道与 1080m 过山车走廊！
CLEAR_CIRCLES = [
    (0.0, 0.0, 26.0),        # 中央圣树大广场
    (-58.0, -32.0, 24.0),    # 西南摩天轮湾
    (56.0, -30.0, 21.0),     # 东南旋转木马苑
    (6.0, -48.0, 18.0),      # 南侧过山车站台
    (-56.0, 28.0, 25.5),     # 西北 38m 大冰湖
    (50.0, 20.0, 23.0),      # 东北北欧雪屋与篝火市集
    (38.0, 74.0, 22.0),      # 极光巨龙号 360° 垂直大回环净空区
    (-68.0, 70.0, 20.0),     # 极光巨龙号 540° 龙卷风螺旋塔净空区
]


def is_tree_spot_valid(tx, ty, placed):
    r_c = math.hypot(tx, ty)
    if r_c < 28.0 or r_c > 124.0:
        return False
    # 避开西侧极光冰晶隧道与三连飞坡走廊
    if -104.0 < tx < -78.0 and -45.0 < ty < 62.0:
        return False
    # 避开东南爬坡与东北深渊俯冲引道走廊
    if 24.0 < tx < 108.0 and -64.0 < ty < -42.0:
        return False
    if 62.0 < tx < 106.0 and 18.0 < ty < 68.0:
        return False
    if 6.0 < tx < 62.0 and 68.0 < ty < 102.0:
        return False
    if -85.0 < tx < -20.0 and -68.0 < ty < -46.0:
        return False
    # 避开西南摩天轮至中央圣树的高空黄金观景视线走廊！
    d_fw_line = abs(32.0 * tx - 58.0 * ty) / math.hypot(58.0, 32.0)
    if tx < 4.0 and ty < 4.0 and d_fw_line < 10.5:
        return False
    for cx, cy, cr in CLEAR_CIRCLES:
        if math.hypot(tx - cx, ty - cy) < cr:
            return False
    for r_pts in road_Network:
        for rx, ry in r_pts[::2]:
            if math.hypot(tx - rx, ty - ry) < 6.2:
                return False
    for ex, ey, _ in placed:
        if math.hypot(tx - ex, ty - ey) < 8.2:
            return False
    return True


placed_pines = []
for attempt in range(2200):
    if len(placed_pines) >= 78:
        break
    if len(placed_pines) < 54:
        ang = random.uniform(0, 2.0 * math.pi)
        dist = random.uniform(86.0, 122.0)
    else:
        ang = random.uniform(0, 2.0 * math.pi)
        dist = random.uniform(32.0, 85.0)
    tx, ty = dist * math.cos(ang), dist * math.sin(ang)
    if is_tree_spot_valid(tx, ty, placed_pines):
        placed_pines.append((tx, ty, random.uniform(0.88, 1.38)))

tree_colliders = []
if pine_trunk_mesh and pine_foliage_mesh and pine_snow_mesh:
    for idx, (tx, ty, scl) in enumerate(placed_pines):
        tz = eval_terrain_height(tx, ty) - 0.18
        yaw = random.uniform(0, 6.283)
        for part_n, src_m in [("Trunk", pine_trunk_mesh), ("Foliage", pine_foliage_mesh), ("Snow", pine_snow_mesh)]:
            inst = bpy.data.objects.new(f"ForestTree_{part_n}_{idx}", src_m)
            inst.location = (tx, ty, tz)
            inst.rotation_euler = (0, 0, yaw)
            inst.scale = (scl, scl, scl)
            bpy.context.scene.collection.objects.link(inst)
        tree_colliders.append({"id": idx, "x": round(tx, 2), "z": round(-ty, 2), "r": round(1.15 * scl, 2)})

# 移除临时导入的原点母树对象
for uo in pine_imported_objs:
    if uo.name in bpy.data.objects:
        bpy.data.objects.remove(uo, do_unlink=True)

# 导出全新碰撞表 map_colliders.json
colliders_out = {
    "buildings": [
        {"name": "GrandChristmasTreeTrunk", "x": 0.0, "z": 0.0, "r": 3.95},
        {"name": "CampfirePlaza", "x": cf_x, "z": -cf_y, "r": 2.15},
        {"name": "MarketGazebo", "x": gz_x, "z": -gz_y, "r": 4.15},
        {"name": "LakeCrystalSpire", "x": POND_BX, "z": -POND_BY, "r": 2.10},
    ],
    "trees": tree_colliders,
}
with open(os.path.join(ASSETS_DIR, "map_colliders.json"), "w", encoding="utf-8") as fp:
    json.dump(colliders_out, fp, ensure_ascii=False, indent=2)

# 导出扩建后的 island_scene.glb
out_island = os.path.join(ASSETS_DIR, "island_scene.glb")
bpy.ops.export_scene.gltf(
    filepath=out_island,
    export_format="GLB",
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)
print(f"SUCCESS_EXPANDED_WORLD_V12: {out_island} ({len(bpy.data.objects)} objects, {round(os.path.getsize(out_island)/1024)} KB, {len(placed_pines)} pines)")
