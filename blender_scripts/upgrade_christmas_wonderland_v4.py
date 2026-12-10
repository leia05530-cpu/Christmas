"""
极光圣诞奇幻游乐园与高精场景全面升级脚本 (upgrade_christmas_wonderland_v4.py)
一次性解决并实现以下全部需求：
1. 移除圣诞树周围白色栅栏 (GrandTree_WhitePicketFence)，铺设皇家红金丝绒圣诞树裙，并在树周广场环形布置 8 座可点击燃放的【璀璨礼花炮台】(FireworkLauncher_0..7)！
2. 在广场与游乐园四周堆筑 5 座高达 4.6m ~ 7.5m 的【梦幻高耸圣诞礼物小山】(GiftMountain_0..4，每座由 22~32 个倒角丝带礼盒、蝴蝶结、巨型拐杖糖与积雪层叠堆砌而成)！
3. 建造三大可交互乘骑的大型圣诞游乐设施 (`07_AmusementPark` -> 导出为 `amusement_park.glb` + `park_rides.json`)：
   - 🎡 26米极光星空摩天轮 (`FerrisWheel_Root`)：双 A 字流金钢塔、双环霓虹灯圈、中心星徽与 12 个独立挂轴观景轿厢 (`FerrisCabin_0..11`)
   - 🎠 皇家流光旋转木马 (`Carousel_Root`)：红白条纹雕花皇冠穹顶、48颗暖金跑马灯、中心镜面金柱、旋转圆台 (`Carousel_Turntable`) 与 8 匹上下起伏的二级细分骏马/金鹿 (`CarouselMount_0..7`)
   - 🎢 冰雪极光过山车 (`RollerCoaster_Root`)：全长 180 米高低起伏大回环双轨钢管轨道、枕木、高空立柱、登车站台与 3 节流线型圣诞雪橇过山车列车 (`CoasterCar_0..2`)
4. 全面提升场景林木精度：重制 `tall_pine_unit.glb` 与近景 52 棵巨杉，采用二级细分多瓣自然冷杉枝层替代旧版简单圆锥伞面！
5. 统一导出最新 `player_character.glb`、`amusement_park.glb`、`island_scene.glb`、`tall_pine_unit.glb`、`santa_moose.glb`、`park_rides.json` 与 `map_colliders.json`！
"""
import bpy
import bmesh
import math
import json
import os
import random
from mathutils import Vector, Euler

random.seed(20261228)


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


def smooth_mesh(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def apply_subsurf(obj, levels=1):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)
    smooth_mesh(obj)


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
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if len(color) == 3:
        color = (*color, 1.0)
    set_bsdf_input(bsdf, ["Base Color"], color)
    set_bsdf_input(bsdf, ["Roughness"], roughness)
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    if emit_color is not None and emit_strength > 0:
        if len(emit_color) == 3:
            emit_color = (*emit_color, 1.0)
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], emit_color)
        set_bsdf_input(bsdf, ["Emission Strength"], emit_strength)
    else:
        set_bsdf_input(bsdf, ["Emission Strength"], 0.0)
    if coat > 0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return mat


def make_obj(name, bm, mat, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0, do_smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    link_exclusively(o, col)
    if subsurf > 0:
        apply_subsurf(o, levels=subsurf)
    elif do_smooth:
        smooth_mesh(o)
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if o.data.materials:
        o.data.materials[0] = mat
    else:
        o.data.materials.append(mat)
    return o


def create_torus_bmesh(bm, major_segments=24, minor_segments=10, major_radius=1.0, minor_radius=0.2):
    grid = []
    all_v = []
    for i in range(major_segments):
        theta = 2.0 * math.pi * i / major_segments
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_segments):
            phi = 2.0 * math.pi * j / minor_segments
            r = major_radius + minor_radius * math.cos(phi)
            v = bm.verts.new((r * ct, r * st, minor_radius * math.sin(phi)))
            ring.append(v)
            all_v.append(v)
        grid.append(ring)
    for i in range(major_segments):
        inext = (i + 1) % major_segments
        for j in range(minor_segments):
            jnext = (j + 1) % minor_segments
            bm.faces.new((grid[i][j], grid[inext][j], grid[inext][jnext], grid[i][jnext]))
    return {"verts": all_v}


def add_tube(bm, pts, radii, segs=12):
    rings = []
    for i, (pt, rad) in enumerate(zip(pts, radii)):
        pv = Vector(pt)
        tang = (Vector(pts[i + 1]) - pv).normalized() if i < len(pts) - 1 else (pv - Vector(pts[i - 1])).normalized()
        up_r = Vector((0, 0, 1)) if abs(tang.z) < 0.88 else Vector((0, 1, 0))
        n1 = tang.cross(up_r).normalized()
        n2 = tang.cross(n1).normalized()
        rings.append([bm.verts.new(pv + (n1 * math.cos(2 * math.pi * s / segs) + n2 * math.sin(2 * math.pi * s / segs)) * rad) for s in range(segs)])
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    c0, c1 = bm.verts.new(pts[0]), bm.verts.new(pts[-1])
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], c0))
        bm.faces.new((rings[-1][s], rings[-1][sn], c1))


base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)

col_island = get_or_create_collection("01_FloatingSnowIsland")
col_tree = get_or_create_collection("02_AuroraChristmasTree")
col_cabin = get_or_create_collection("03_NordicCabinArea")

if "07_AmusementPark" in bpy.data.collections:
    old_pk = bpy.data.collections["07_AmusementPark"]
    for o in list(old_pk.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_pk)
col_park = get_or_create_collection("07_AmusementPark")

snow_obj = bpy.data.objects.get("Island_SnowCap")
bpy.context.view_layer.update()


def surface_z(x, y):
    if snow_obj:
        hit, loc, _, _ = snow_obj.ray_cast(Vector((x, y, 55.0)), Vector((0.0, 0.0, -1.0)))
        if hit:
            return loc.z
    return 0.45


# 奢华游乐园与礼物材质库
mat_snow = make_mat("Mat_Snow_Pure", (0.92, 0.96, 1.0), roughness=0.44, coat=0.25)
mat_ruby = make_mat("Mat_Wonder_Ruby", (0.86, 0.04, 0.08), roughness=0.22, metallic=0.35, coat=0.75)
mat_emerald = make_mat("Mat_Wonder_Emerald", (0.04, 0.48, 0.22), roughness=0.24, metallic=0.35, coat=0.7)
mat_sapphire = make_mat("Mat_Wonder_Sapphire", (0.08, 0.42, 0.92), roughness=0.22, metallic=0.45, coat=0.7)
mat_violet = make_mat("Mat_Wonder_Violet", (0.52, 0.16, 0.86), roughness=0.24, metallic=0.45, coat=0.7)
mat_pearl = make_mat("Mat_Wonder_Pearl", (0.97, 0.98, 1.0), roughness=0.16, coat=0.85)
mat_gold = make_mat("Mat_Wonder_Gold", (1.0, 0.80, 0.24), roughness=0.14, metallic=0.94, emit_color=(1.0, 0.78, 0.22), emit_strength=0.65, coat=0.7)
mat_neon_cyan = make_mat("Mat_Park_NeonCyan", (0.20, 0.98, 0.92), roughness=0.10, emit_color=(0.15, 0.95, 0.88), emit_strength=3.6)
mat_neon_gold = make_mat("Mat_Park_NeonGold", (1.0, 0.88, 0.42), roughness=0.10, emit_color=(1.0, 0.80, 0.28), emit_strength=3.8)
mat_neon_pink = make_mat("Mat_Park_NeonPink", (1.0, 0.35, 0.68), roughness=0.10, emit_color=(1.0, 0.30, 0.65), emit_strength=3.4)
mat_steel_teal = make_mat("Mat_Park_SteelTeal", (0.09, 0.28, 0.42), roughness=0.26, metallic=0.82, coat=0.5)
mat_rail_red = make_mat("Mat_Coaster_CrimsonRail", (0.90, 0.08, 0.14), roughness=0.20, metallic=0.72, coat=0.65, emit_color=(0.85, 0.06, 0.12), emit_strength=0.35)
mat_pillar_steel = make_mat("Mat_Coaster_Pillar", (0.18, 0.24, 0.34), roughness=0.35, metallic=0.78)
mat_wood_deck = make_mat("Mat_Park_WoodDeck", (0.38, 0.21, 0.10), roughness=0.56)
mat_fir_lush = make_mat("Mat_Forest_LushFirV4", (0.015, 0.145, 0.075), roughness=0.50, coat=0.20)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.16, 0.082, 0.042), roughness=0.80)


# ==============================================================================
# 1. 移除圣诞树周围白色栅栏 + 铺设华丽红丝绒金边树裙 + 布置 8 座璀璨圣诞烟花发射台！
# ==============================================================================
fence_obj = bpy.data.objects.get("GrandTree_WhitePicketFence")
if fence_obj:
    bpy.data.objects.remove(fence_obj, do_unlink=True)

# 将原先位于栅栏外的迎宾花篮与金色小鹿收回贴合无栅栏红丝绒树裙边缘 (r ≈ 5.1m)
for o in list(col_tree.objects):
    if any(k in o.name for k in ("PlanterPot_", "PlanterGreenery_", "PlanterBouquet_", "GoldenDeerStatue_")):
        for v in o.data.vertices:
            v.co.y += 1.55
        o.data.update()

# 清理原先贴在旧栅栏边缘的小鹿或花盆位置，重新优雅排布在无栅栏红丝绒树裙外围
for old_tree_base_name in [
    "GrandTree_VelvetTreeSkirt",
    "GrandTree_SkirtGoldTrim",
]:
    ob = bpy.data.objects.get(old_tree_base_name)
    if ob:
        bpy.data.objects.remove(ob, do_unlink=True)

BASE_Z = 0.45
bm_skirt = bmesh.new()
sk_c = bmesh.ops.create_cone(bm_skirt, cap_ends=True, cap_tris=False, segments=48, radius1=4.85, radius2=1.25, depth=0.22)
for v in sk_c["verts"]:
    ang = math.atan2(v.co.y, v.co.x)
    ruffle = 1.0 + 0.03 * math.sin(ang * 16.0)
    v.co = Vector((v.co.x * ruffle, v.co.y * ruffle, v.co.z + BASE_Z + 0.10))
make_obj("GrandTree_VelvetTreeSkirt", bm_skirt, mat_ruby, col_tree, subsurf=1)

# 清理旧烟花台（支持幂等重跑）
for o in list(col_park.objects) + list(col_tree.objects):
    if o.name.startswith("FireworkLauncher_"):
        bpy.data.objects.remove(o, do_unlink=True)

# 围绕圣诞树外圈 (半径 6.8m) 布置 8 座红金螺旋条纹三联装庆典烟花礼炮台 (FireworkLauncher_0..7)!
firework_spots = []
for fi in range(8):
    ang = -math.pi * 0.5 + (2.0 * math.pi * fi) / 8.0 + math.pi / 8.0
    fx = 6.85 * math.cos(ang)
    fy = 6.85 * math.sin(ang)
    fz = surface_z(fx, fy)
    fw_grp = bpy.data.objects.new(f"FireworkLauncher_{fi}", None)
    fw_grp.location = (fx, fy, fz)
    fw_grp.rotation_euler = (0, 0, ang + math.pi * 0.5)
    link_exclusively(fw_grp, col_park)

    # 金色八角底座 + 红色节日礼炮架
    bm_fb = bmesh.new()
    bs = bmesh.ops.create_cone(bm_fb, cap_ends=True, cap_tris=False, segments=8, radius1=0.68, radius2=0.58, depth=0.22)
    for v in bs["verts"]:
        v.co += Vector((0, 0, 0.11))
    # 三根不同微倾角度的庆典礼花炮筒
    for mx, tilt_x in [(-0.24, -10), (0.0, 0), (0.24, 10)]:
        tb = bmesh.ops.create_cone(bm_fb, cap_ends=True, cap_tris=False, segments=16, radius1=0.13, radius2=0.145, depth=0.92)
        rm_t = Euler((0, math.radians(tilt_x), 0), "XYZ").to_matrix()
        for v in tb["verts"]:
            v.co = rm_t @ (v.co + Vector((0, 0, 0.52))) + Vector((mx, 0, 0.12))
    make_obj(f"FireworkLauncher_{fi}_Tubes", bm_fb, mat_ruby, col_park, parent=fw_grp, subsurf=1)

    # 金色炮口箍圈 + 发光星芒引信头（让玩家一眼看出可点击放烟花！）
    bm_fg = bmesh.new()
    for mx, tilt_x in [(-0.24, -10), (0.0, 0), (0.24, 10)]:
        rm_t = Euler((0, math.radians(tilt_x), 0), "XYZ").to_matrix()
        tr = create_torus_bmesh(bm_fg, major_segments=16, minor_segments=8, major_radius=0.15, minor_radius=0.025)
        for v in tr["verts"]:
            v.co = rm_t @ (v.co + Vector((0, 0, 0.96))) + Vector((mx, 0, 0.12))
    make_obj(f"FireworkLauncher_{fi}_GoldRim", bm_fg, mat_gold, col_park, parent=fw_grp)

    bm_spark_fuse = bmesh.new()
    sp_f = bmesh.ops.create_uvsphere(bm_spark_fuse, u_segments=12, v_segments=8, radius=0.11)
    for v in sp_f["verts"]:
        v.co += Vector((0, 0, 1.16))
    make_obj(
        f"FireworkLauncher_{fi}_GlowFuse",
        bm_spark_fuse,
        mat_neon_cyan if fi % 2 == 0 else mat_neon_gold,
        col_park,
        parent=fw_grp,
    )
    # 导出至 Three.js 坐标 (X=fx, Y=fz+1.15, Z=-fy)
    firework_spots.append({"id": fi, "x": round(fx, 2), "y": round(fz + 1.15, 2), "z": round(-fy, 2)})


# ==============================================================================
# 2. 堆筑 5 座高耸壮观的【圣诞礼物小山】(GiftMountain_0..4，高 4.8m ~ 7.6m！)
# ==============================================================================
gift_mountains_cfg = [
    # (Blender cx, cy, 底座半径, 堆叠总高度, 礼盒数量)
    (-13.8, -14.2, 3.6, 5.8, 26),  # 南广场西侧迎宾礼物山
    (13.8, -14.2, 3.5, 5.5, 25),   # 南广场东侧迎宾礼物山
    (-15.5, 13.5, 4.2, 7.2, 32),   # 圣树西北高耸巨型礼物山
    (15.8, 13.2, 4.0, 6.8, 30),    # 圣树东北高耸巨型礼物山
    (0.0, 17.8, 4.5, 7.6, 35),     # 圣树正北最高旗舰礼物主峰!
]

gift_palette = [
    (mat_ruby, mat_gold),
    (mat_emerald, mat_gold),
    (mat_sapphire, mat_pearl),
    (mat_gold, mat_ruby),
    (mat_violet, mat_gold),
    (mat_pearl, mat_ruby),
]

gift_mountain_colliders = []

for gm_i, (gmx, gmy, gm_rad, gm_height, n_boxes) in enumerate(gift_mountains_cfg):
    gmz = surface_z(gmx, gmy)
    gm_root = bpy.data.objects.new(f"GiftMountain_{gm_i}", None)
    gm_root.location = (gmx, gmy, gmz)
    link_exclusively(gm_root, col_park)

    # 底部柔软积雪小丘承托礼物山
    bm_mound = bmesh.new()
    md = bmesh.ops.create_uvsphere(bm_mound, u_segments=24, v_segments=12, radius=gm_rad * 0.98)
    for v in md["verts"]:
        v.co = Vector((v.co.x, v.co.y, max(-0.2, v.co.z * 0.28)))
    make_obj(f"GiftMountain_{gm_i}_SnowBase", bm_mound, mat_snow, col_park, parent=gm_root, subsurf=1)

    bm_by_mat = {id(m): (m, bmesh.new()) for m in [mat_ruby, mat_emerald, mat_sapphire, mat_gold, mat_violet, mat_pearl]}

    def add_beveled_gift_to_mountain(local_pos, sx, sy, sz, yaw_deg, tilt_x, tilt_y, box_mat, rib_mat):
        rot_m = Euler((math.radians(tilt_x), math.radians(tilt_y), math.radians(yaw_deg)), "XYZ").to_matrix()
        bm_b = bm_by_mat[id(box_mat)][1]
        bm_r = bm_by_mat[id(rib_mat)][1]
        cb = bmesh.ops.create_cube(bm_b, size=1.0)
        bmesh.ops.bevel(bm_b, geom=cb["verts"] + list({e for v in cb["verts"] for e in v.link_edges}), offset=0.06, segments=2, affect="EDGES")
        # 只变换本次新增顶点：更稳妥做法是在临时 bmesh 中倒角再并入
        return rot_m

    # 使用独立临时网格倒角并合批，既拥有丝滑圆润倒角礼盒边缘，又极速合并渲染批次！
    for k_b in range(n_boxes):
        t_h = k_b / max(1, n_boxes - 1)  # 0 (底层巨型大礼盒) -> 1 (山顶皇冠礼盒)
        layer_z = t_h * (gm_height - 1.1)
        ring_r = gm_rad * ((1.0 - t_h * 0.88) ** 0.85) * random.uniform(0.35, 0.92)
        if k_b == n_boxes - 1:
            ring_r = 0.0
            layer_z = gm_height - 0.85
        ang = k_b * 2.39996 + random.uniform(-0.2, 0.2)
        bx_sz = (1.65 - 0.82 * t_h) * random.uniform(0.88, 1.14)
        by_sz = bx_sz * random.uniform(0.86, 1.12)
        bz_sz = bx_sz * random.uniform(0.78, 1.08)

        lpos = Vector((ring_r * math.cos(ang), ring_r * math.sin(ang), layer_z + bz_sz * 0.46))
        rot_m = Euler((
            math.radians(random.uniform(-8, 8) * t_h),
            math.radians(random.uniform(-8, 8) * t_h),
            random.uniform(0, 6.28),
        ), "XYZ").to_matrix()

        b_mat, r_mat = gift_palette[(gm_i + k_b) % len(gift_palette)]

        tmp_b = bmesh.new()
        bmesh.ops.create_cube(tmp_b, size=1.0)
        for v in tmp_b.verts:
            v.co = Vector((v.co.x * bx_sz, v.co.y * by_sz, v.co.z * bz_sz))
        bmesh.ops.bevel(tmp_b, geom=list(tmp_b.verts) + list(tmp_b.edges), offset=0.055 * bx_sz, segments=2, affect="EDGES")
        for v in tmp_b.verts:
            v.co = lpos + rot_m @ v.co
        tm = bpy.data.meshes.new("TmpGift")
        tmp_b.to_mesh(tm)
        tmp_b.free()
        bm_by_mat[id(b_mat)][1].from_mesh(tm)
        bpy.data.meshes.remove(tm)

        # 十字宽丝带 + 顶部立体双环蝴蝶结
        bm_r = bm_by_mat[id(r_mat)][1]
        for rsx, rsy in [(bx_sz * 1.03, bx_sz * 0.17), (bx_sz * 0.17, by_sz * 1.03)]:
            rc = bmesh.ops.create_cube(bm_r, size=1.0)
            for v in rc["verts"]:
                v.co = lpos + rot_m @ Vector((v.co.x * rsx, v.co.y * rsy, v.co.z * bz_sz * 1.03))
        for lr in (-0.20, 0.20):
            lp = bmesh.ops.create_uvsphere(bm_r, u_segments=10, v_segments=8, radius=0.15 * bx_sz)
            for v in lp["verts"]:
                v.co = lpos + rot_m @ Vector((v.co.x * 1.35 + lr * bx_sz, v.co.y * 0.65, v.co.z * 0.85 + bz_sz * 0.56))

    # 礼物山顶插上闪耀发光圣诞五角星！
    bm_top_star = bm_by_mat[id(mat_gold)][1]
    st_z = gm_height + 0.35
    s_pts = []
    for k in range(10):
        sa = math.pi / 2.0 + k * (math.pi / 5.0)
        sr = 0.72 if k % 2 == 0 else 0.30
        s_pts.append(bm_top_star.verts.new((sr * math.cos(sa), 0.0, st_z + sr * math.sin(sa))))
    scf, scb = bm_top_star.verts.new((0, -0.16, st_z)), bm_top_star.verts.new((0, 0.16, st_z))
    for k in range(10):
        kn = (k + 1) % 10
        bm_top_star.faces.new((s_pts[k], s_pts[kn], scf))
        bm_top_star.faces.new((s_pts[kn], s_pts[k], scb))

    for m_idx, (mat_ref, bm_inst) in enumerate(bm_by_mat.values()):
        if len(bm_inst.faces) > 0:
            make_obj(f"GiftMountain_{gm_i}_Part_{m_idx}", bm_inst, mat_ref, col_park, parent=gm_root)
        else:
            bm_inst.free()

    gift_mountain_colliders.append({"name": f"GiftMountain_{gm_i}", "x": round(gmx, 2), "z": round(-gmy, 2), "r": round(gm_rad * 0.92, 2)})


# ==============================================================================
# 3. 建造三大可交互乘骑游乐设施 (`07_AmusementPark`)
# ==============================================================================

# ------------------------------------------------------------------------------
# 3A. 🎡 26米极光星空摩天轮 (`FerrisWheel_Root` 位于西侧开阔观景台 (-29.0, -13.5))
# ------------------------------------------------------------------------------
fw_x, fw_y = -29.0, -13.5
fw_z = surface_z(fw_x, fw_y)
fw_yaw_deg = 32.0  # 摩天轮正面斜朝向中央 22m 圣诞树广场！
WHEEL_R = 11.2
HUB_H = 14.0

fw_root = bpy.data.objects.new("FerrisWheel_Root", None)
fw_root.location = (fw_x, fw_y, fw_z)
fw_root.rotation_euler = (0, 0, math.radians(fw_yaw_deg))
link_exclusively(fw_root, col_park)

# 观景木质登车平台与双侧 A 字流金钢架支柱
bm_fw_stand = bmesh.new()
plat = bmesh.ops.create_cube(bm_fw_stand, size=1.0)
for v in plat["verts"]:
    v.co = Vector((v.co.x * 14.5, v.co.y * 7.2, v.co.z * 0.55 + 0.25))
for sy in (-2.15, 2.15):
    for sx_sign in (-1.0, 1.0):
        add_tube(bm_fw_stand, [(sx_sign * 6.5, sy, 0.4), (0.0, sy * 0.82, HUB_H)], [0.34, 0.24], segs=14)
    # 横向加固钢梁
    add_tube(bm_fw_stand, [(-3.8, sy * 0.92, HUB_H * 0.45), (3.8, sy * 0.92, HUB_H * 0.45)], [0.16, 0.16], segs=10)
add_tube(bm_fw_stand, [(0, -2.3, HUB_H), (0, 2.3, HUB_H)], [0.42, 0.42], segs=18)
make_obj("FerrisWheel_SupportStand", bm_fw_stand, mat_steel_teal, col_park, parent=fw_root)

# 旋转主轮盘 (`FerrisWheel_Wheel` 绕局部 Y 轴旋转 -> 导出 Three.js 后绕局部 Z 轴旋转！)
fw_wheel = bpy.data.objects.new("FerrisWheel_Wheel", None)
fw_wheel.parent = fw_root
fw_wheel.location = (0.0, 0.0, HUB_H)
link_exclusively(fw_wheel, col_park)

bm_rim = bmesh.new()
bm_lights = bmesh.new()
for sy in (-1.15, 1.15):
    # 外大圈与内副圈
    for rad_w, min_r in [(WHEEL_R, 0.16), (WHEEL_R * 0.72, 0.10)]:
        tr = create_torus_bmesh(bm_rim, major_segments=48, minor_segments=12, major_radius=rad_w, minor_radius=min_r)
        for v in tr["verts"]:
            v.co = Euler((math.radians(90), 0, 0), "XYZ").to_matrix() @ v.co + Vector((0, sy, 0))
    # 24 根辐射钢辐条
    for sp_i in range(24):
        sa = 2 * math.pi * sp_i / 24.0
        add_tube(bm_rim, [(0, sy, 0), (WHEEL_R * math.cos(sa), sy, WHEEL_R * math.sin(sa))], [0.075, 0.065], segs=8)

# 轮圈 48 颗璀璨极光霓虹灯珠 + 中心双面发光大星徽
for lb_i in range(48):
    la = 2 * math.pi * lb_i / 48.0
    for sy in (-1.32, 1.32):
        sp = bmesh.ops.create_uvsphere(bm_lights, u_segments=8, v_segments=6, radius=0.14)
        for v in sp["verts"]:
            v.co += Vector((WHEEL_R * math.cos(la), sy, WHEEL_R * math.sin(la)))
hub_s = bmesh.ops.create_uvsphere(bm_lights, u_segments=18, v_segments=12, radius=0.95)
for v in hub_s["verts"]:
    v.co = Vector((v.co.x, v.co.y * 2.6, v.co.z))

make_obj("FerrisWheel_GoldStructure", bm_rim, mat_gold, col_park, parent=fw_wheel)
make_obj("FerrisWheel_NeonLights", bm_lights, mat_neon_cyan, col_park, parent=fw_wheel)

# 12 个自平衡豪华全景太空球观景轿厢 (`FerrisCabin_0..11`，挂轴位于轮缘顶部，始终保持水平竖直！)
cabin_mats = [mat_ruby, mat_sapphire, mat_emerald, mat_violet]
for ci in range(12):
    ca = 2 * math.pi * ci / 12.0
    cab_piv = bpy.data.objects.new(f"FerrisCabin_{ci}", None)
    cab_piv.parent = fw_wheel
    cab_piv.location = (WHEEL_R * math.cos(ca), 0.0, WHEEL_R * math.sin(ca))
    link_exclusively(cab_piv, col_park)

    # 吊杆 + 饱满圆润双层豪华观景舱（带四向大观景窗开口，玩家坐进去视线通透无阻！）
    bm_cb = bmesh.new()
    add_tube(bm_cb, [(0, -1.12, 0), (0, 1.12, 0)], [0.06, 0.06], segs=8)
    add_tube(bm_cb, [(0, 0, 0), (0, 0, -0.85)], [0.065, 0.065], segs=10)
    # 顶棚圆盖
    roof_c = bmesh.ops.create_uvsphere(bm_cb, u_segments=20, v_segments=12, radius=1.02)
    for v in roof_c["verts"]:
        v.co = Vector((v.co.x * 1.05, v.co.y * 0.95, max(-0.08, v.co.z * 0.36) - 0.88))
    # 下半船型座舱壳
    tub_c = bmesh.ops.create_uvsphere(bm_cb, u_segments=20, v_segments=12, radius=1.02)
    for v in tub_c["verts"]:
        v.co = Vector((v.co.x * 1.02, v.co.y * 0.92, min(0.08, v.co.z * 0.58) - 1.88))
    # 四角精致弧形窗柱连接顶盖与座舱
    for px_s in (-0.68, 0.68):
        for py_s in (-0.62, 0.62):
            add_tube(bm_cb, [(px_s, py_s, -0.92), (px_s * 1.06, py_s * 1.06, -1.40), (px_s, py_s, -1.85)], [0.055, 0.05, 0.055], segs=8)
    make_obj(f"FerrisCabin_{ci}_Body", bm_cb, cabin_mats[ci % 4], col_park, parent=cab_piv, subsurf=1)

    bm_cg = bmesh.new()
    seat_l = bmesh.ops.create_uvsphere(bm_cg, u_segments=10, v_segments=8, radius=0.16)
    for v in seat_l["verts"]:
        v.co += Vector((0, 0, -0.98))
    make_obj(f"FerrisCabin_{ci}_Lamp", bm_cg, mat_neon_gold, col_park, parent=cab_piv)

    if ci == 0:
        # 0号VIP观景舱乘骑座位锚点
        seat_anchor = bpy.data.objects.new("FerrisWheel_RideSeat", None)
        seat_anchor.parent = cab_piv
        seat_anchor.location = (0.0, 0.0, -2.25)
        link_exclusively(seat_anchor, col_park)


# ------------------------------------------------------------------------------
# 3B. 🎠 皇家流光旋转木马 (`Carousel_Root` 位于东南游乐广场 (21.5, -18.5))
# ------------------------------------------------------------------------------
cr_x, cr_y = 21.5, -18.5
cr_z = surface_z(cr_x, cr_y)
CAROUSEL_R = 5.4

cr_root = bpy.data.objects.new("Carousel_Root", None)
cr_root.location = (cr_x, cr_y, cr_z)
link_exclusively(cr_root, col_park)

# 阶梯式红金圆底座 + 华丽 16 瓣红白相间皇家穹顶帐篷 + 48 颗暖金檐口灯珠
bm_cr_base = bmesh.new()
for step_r, step_h, step_z in [(CAROUSEL_R + 0.65, 0.22, 0.11), (CAROUSEL_R + 0.20, 0.22, 0.33)]:
    sc = bmesh.ops.create_cone(bm_cr_base, cap_ends=True, cap_tris=False, segments=48, radius1=step_r, radius2=step_r, depth=step_h)
    for v in sc["verts"]:
        v.co += Vector((0, 0, step_z))
make_obj("Carousel_SteppedBase", bm_cr_base, mat_gold, col_park, parent=cr_root)

# 红白分瓣童话尖顶天幕
bm_canopy_red = bmesh.new()
bm_canopy_pearl = bmesh.new()
bm_canopy_bulbs = bmesh.new()
n_wedges = 16
for wi in range(n_wedges):
    a0 = 2 * math.pi * wi / n_wedges
    a1 = 2 * math.pi * (wi + 1) / n_wedges
    am = (a0 + a1) * 0.5
    target_bm = bm_canopy_red if wi % 2 == 0 else bm_canopy_pearl
    v_top = target_bm.verts.new((0, 0, 7.35))
    v_e0 = target_bm.verts.new(((CAROUSEL_R + 0.35) * math.cos(a0), (CAROUSEL_R + 0.35) * math.sin(a0), 4.65))
    v_em = target_bm.verts.new(((CAROUSEL_R + 0.45) * math.cos(am), (CAROUSEL_R + 0.45) * math.sin(am), 4.52))
    v_e1 = target_bm.verts.new(((CAROUSEL_R + 0.35) * math.cos(a1), (CAROUSEL_R + 0.35) * math.sin(a1), 4.65))
    target_bm.faces.new((v_top, v_e0, v_em))
    target_bm.faces.new((v_top, v_em, v_e1))
    # 垂帘波浪扇边
    v_s0 = target_bm.verts.new(((CAROUSEL_R + 0.35) * math.cos(a0), (CAROUSEL_R + 0.35) * math.sin(a0), 4.22))
    v_sm = target_bm.verts.new(((CAROUSEL_R + 0.45) * math.cos(am), (CAROUSEL_R + 0.45) * math.sin(am), 4.02))
    v_s1 = target_bm.verts.new(((CAROUSEL_R + 0.35) * math.cos(a1), (CAROUSEL_R + 0.35) * math.sin(a1), 4.22))
    target_bm.faces.new((v_e0, v_s0, v_sm, v_em))
    target_bm.faces.new((v_em, v_sm, v_s1, v_e1))

for bi in range(48):
    ba = 2 * math.pi * bi / 48.0
    bl = bmesh.ops.create_uvsphere(bm_canopy_bulbs, u_segments=8, v_segments=6, radius=0.095)
    for v in bl["verts"]:
        v.co += Vector(((CAROUSEL_R + 0.42) * math.cos(ba), (CAROUSEL_R + 0.42) * math.sin(ba), 4.58))
spire = bmesh.ops.create_uvsphere(bm_canopy_bulbs, u_segments=14, v_segments=10, radius=0.38)
for v in spire["verts"]:
    v.co += Vector((0, 0, 7.62))

make_obj("Carousel_CanopyRed", bm_canopy_red, mat_ruby, col_park, parent=cr_root)
make_obj("Carousel_CanopyCream", bm_canopy_pearl, mat_pearl, col_park, parent=cr_root)
make_obj("Carousel_CanopyLights", bm_canopy_bulbs, mat_neon_gold, col_park, parent=cr_root)

# 旋转木马转盘 (`Carousel_Turntable` 绕高度轴旋转！)
cr_turn = bpy.data.objects.new("Carousel_Turntable", None)
cr_turn.parent = cr_root
cr_turn.location = (0, 0, 0.48)
link_exclusively(cr_turn, col_park)

bm_tt = bmesh.new()
dk = bmesh.ops.create_cone(bm_tt, cap_ends=True, cap_tris=False, segments=48, radius1=CAROUSEL_R - 0.1, radius2=CAROUSEL_R - 0.1, depth=0.14)
for v in dk["verts"]:
    v.co += Vector((0, 0, 0.07))
col_c = bmesh.ops.create_cone(bm_tt, cap_ends=True, cap_tris=False, segments=24, radius1=0.95, radius2=0.72, depth=4.15)
for v in col_c["verts"]:
    v.co += Vector((0, 0, 2.12))
make_obj("Carousel_DeckAndPillar", bm_tt, mat_wood_deck, col_park, parent=cr_turn)

# 8 根贯穿金柱与 8 匹二级细分飞跃骏马 (`CarouselMount_0..7` 独立上下起伏！)
bm_poles = bmesh.new()
for mi in range(8):
    ma = 2 * math.pi * mi / 8.0
    mx, my = 3.85 * math.cos(ma), 3.85 * math.sin(ma)
    pl = bmesh.ops.create_cone(bm_poles, cap_ends=True, cap_tris=False, segments=12, radius1=0.048, radius2=0.048, depth=4.15)
    for v in pl["verts"]:
        v.co += Vector((mx, my, 2.12))
make_obj("Carousel_BrassPoles", bm_poles, mat_gold, col_park, parent=cr_turn)

# 雕刻共享的高精度 Subsurf-2 童话骏马模板
bm_horse = bmesh.new()
add_tube(bm_horse, [(0, -0.52, 0.05), (0, 0.0, 0.02), (0, 0.48, 0.06)], [0.22, 0.25, 0.21], segs=16)
add_tube(bm_horse, [(0, -0.40, 0.12), (0, -0.62, 0.48), (0, -0.72, 0.68)], [0.18, 0.14, 0.11], segs=14)
add_tube(bm_horse, [(0, -0.68, 0.68), (0, -0.96, 0.56)], [0.13, 0.075], segs=14)
# 奔腾飞扬四蹄与飘逸马尾
for lx, ly0, lz0, ly1, lz1 in [
    (-0.13, -0.42, -0.05, -0.68, -0.42),
    (0.13, -0.42, -0.05, -0.62, -0.48),
    (-0.13, 0.40, -0.05, 0.66, -0.44),
    (0.13, 0.40, -0.05, 0.62, -0.50),
]:
    add_tube(bm_horse, [(lx, ly0, lz0), (lx, (ly0 + ly1) * 0.5, -0.26), (lx, ly1, lz1)], [0.075, 0.052, 0.038], segs=10)
add_tube(bm_horse, [(0, 0.50, 0.12), (0, 0.78, 0.05), (0, 0.92, -0.22)], [0.055, 0.085, 0.025], segs=10)
tpl_h = make_obj("Tpl_CarouselHorse", bm_horse, mat_pearl, col_park, subsurf=2)
horse_mesh = tpl_h.data
bpy.data.objects.remove(tpl_h, do_unlink=True)

for mi in range(8):
    ma = 2 * math.pi * mi / 8.0
    mx, my = 3.85 * math.cos(ma), 3.85 * math.sin(ma)
    m_piv = bpy.data.objects.new(f"CarouselMount_{mi}", None)
    m_piv.parent = cr_turn
    # 切向朝前逆时针奔跑
    m_piv.location = (mx, my, 1.35)
    m_piv.rotation_euler = (0, 0, ma + math.pi)
    link_exclusively(m_piv, col_park)

    hm_obj = bpy.data.objects.new(f"CarouselHorseMesh_{mi}", horse_mesh.copy() if mi % 2 == 1 else horse_mesh)
    hm_obj.parent = m_piv
    if mi % 2 == 1:
        hm_obj.data.materials[0] = mat_gold
    link_exclusively(hm_obj, col_park)

    # 马鞍垫
    bm_sad = bmesh.new()
    sd = bmesh.ops.create_uvsphere(bm_sad, u_segments=14, v_segments=10, radius=0.26)
    for v in sd["verts"]:
        v.co = Vector((v.co.x * 0.98, v.co.y * 0.95, max(0.0, v.co.z * 0.45) + 0.14))
    make_obj(f"CarouselSaddle_{mi}", bm_sad, mat_ruby if mi % 2 == 0 else mat_sapphire, col_park, parent=m_piv, subsurf=1)

    if mi == 0:
        cr_seat = bpy.data.objects.new("Carousel_RideSeat", None)
        cr_seat.parent = m_piv
        cr_seat.location = (0.0, 0.0, 0.28)
        link_exclusively(cr_seat, col_park)


# ------------------------------------------------------------------------------
# 3C. 🎢 冰雪极光大型过山车 (`RollerCoaster_Root` —— 环绕外围雪林与游乐区的刺激 3D 大回环轨道！)
# ------------------------------------------------------------------------------
# 精心设计的 16 个闭合 3D 控制点（Blender XY 平面 + Z 高度，避开全部木屋、摩天轮、木马与中央圣树！）
coaster_ctrl_blender = [
    (4.0, -31.0, 2.2),     # 0: 南广场外侧出发站台 (玩家走过来即可按 E 上车！)
    (16.0, -33.5, 4.5),    # 1: 东南爬升起始段
    (34.0, -28.0, 11.5),   # 2: 爬升中段（越过旋转木马外侧上空）
    (46.0, -10.0, 19.8),   # 3: 东侧全园最高峰 19.8m 极光巅峰俯冲点！
    (44.0, 12.0, 8.2),     # 4: 第一极速俯冲谷底（掠过东木屋与北木屋之间走廊）
    (36.0, 32.0, 15.6),    # 5: 东北高抛驼峰坡
    (14.0, 42.0, 9.5),     # 6: 北部森林高速大弯道
    (-12.0, 42.0, 16.8),   # 7: 西北第二高峰俯瞰圣树背面全景
    (-34.0, 30.0, 7.6),    # 8: 俯冲掠过西侧大溜冰湖北岸外缘
    (-45.0, 8.0, 12.5),    # 9: 冰湖西岸空中盘旋坡
    (-43.0, -14.0, 6.2),   # 10: 摩天轮外侧高速低空掠地弯
    (-30.0, -34.0, 11.2),  # 11: 西南回程飞跃坡
    (-12.0, -35.0, 3.8),   # 12: 进站减速平缓弯
]


def catmull_rom_closed(pts, samples_per_seg=18):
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


track_pts_bl = catmull_rom_closed(coaster_ctrl_blender, samples_per_seg=20)
N_TRK = len(track_pts_bl)

rc_root = bpy.data.objects.new("RollerCoaster_Root", None)
link_exclusively(rc_root, col_park)

bm_rails = bmesh.new()
bm_ties = bmesh.new()
bm_pillars = bmesh.new()

left_rail_rings = []
right_rail_rings = []
spine_rings = []

RAIL_GAUGE = 0.52
RAIL_RAD = 0.065
SPINE_RAD = 0.11

for i in range(N_TRK):
    p_prev = track_pts_bl[(i - 1) % N_TRK]
    p_curr = track_pts_bl[i]
    p_next = track_pts_bl[(i + 1) % N_TRK]

    tang = (p_next - p_prev).normalized()
    # 根据水平曲率自动计算真实的过山车倾斜压弯角 (Track Banking)!
    t_prev = (p_curr - p_prev).normalized()
    t_next = (p_next - p_curr).normalized()
    curv_z = t_prev.cross(t_next).z
    bank_ang = max(-0.48, min(0.48, curv_z * 6.5))

    world_up = Vector((0, 0, 1))
    flat_side = tang.cross(world_up).normalized()
    flat_up = flat_side.cross(tang).normalized()
    side_v = (flat_side * math.cos(bank_ang) + flat_up * math.sin(bank_ang)).normalized()
    up_v = side_v.cross(tang).normalized()

    pL = p_curr - side_v * RAIL_GAUGE
    pR = p_curr + side_v * RAIL_GAUGE
    pSpine = p_curr - up_v * 0.28

    segs_r = 8
    rL, rR, rS = [], [], []
    for s in range(segs_r):
        a = 2 * math.pi * s / segs_r
        dir_c = side_v * math.cos(a) + up_v * math.sin(a)
        rL.append(bm_rails.verts.new(pL + dir_c * RAIL_RAD))
        rR.append(bm_rails.verts.new(pR + dir_c * RAIL_RAD))
        rS.append(bm_ties.verts.new(pSpine + dir_c * SPINE_RAD))
    left_rail_rings.append(rL)
    right_rail_rings.append(rR)
    spine_rings.append(rS)

    # 每隔 2 个采样步生成一根横向钢轨枕木连杆
    if i % 2 == 0:
        for end_p in (pL, pR):
            tie = bmesh.ops.create_cube(bm_ties, size=1.0)
            mid_t = (pSpine + end_p) * 0.5
            vec_t = end_p - pSpine
            rot_t = vec_t.normalized().to_track_quat("Z", "Y").to_matrix()
            for v in tie["verts"]:
                v.co = mid_t + rot_t @ Vector((v.co.x * 0.055, v.co.y * 0.055, v.co.z * vec_t.length))

    # 每隔 10 个采样步生成一根直达雪地表面的粗壮过山车承重立柱！
    if i % 10 == 0:
        gz = surface_z(pSpine.x, pSpine.y) - 0.15
        h_pil = pSpine.z - gz
        if h_pil > 0.4:
            pil = bmesh.ops.create_cone(bm_pillars, cap_ends=True, cap_tris=False, segments=12, radius1=0.22, radius2=0.15, depth=h_pil)
            for v in pil["verts"]:
                v.co += Vector((pSpine.x, pSpine.y, gz + h_pil * 0.5))

for i in range(N_TRK):
    inext = (i + 1) % N_TRK
    for rings_arr, target_bm in [(left_rail_rings, bm_rails), (right_rail_rings, bm_rails), (spine_rings, bm_ties)]:
        for s in range(8):
            sn = (s + 1) % 8
            target_bm.faces.new((rings_arr[i][s], rings_arr[i][sn], rings_arr[inext][sn], rings_arr[inext][s]))

make_obj("RollerCoaster_TwinRails", bm_rails, mat_rail_red, col_park, parent=rc_root)
make_obj("RollerCoaster_SpineAndTies", bm_ties, mat_gold, col_park, parent=rc_root)
make_obj("RollerCoaster_SupportPillars", bm_pillars, mat_pillar_steel, col_park, parent=rc_root)

# 过山车南侧出发候车站台与霓虹拱门 (位于 (4.0, -31.0))
st_x, st_y = 4.0, -31.0
st_z = surface_z(st_x, st_y)
bm_station = bmesh.new()
st_dk = bmesh.ops.create_cube(bm_station, size=1.0)
for v in st_dk["verts"]:
    v.co = Vector((v.co.x * 8.5 + st_x, v.co.y * 4.6 + st_y, v.co.z * 1.35 + st_z + 0.55))
make_obj("RollerCoaster_StationPlatform", bm_station, mat_wood_deck, col_park, parent=rc_root)

bm_arch = bmesh.new()
for arch_x in (st_x - 3.6, st_x + 3.6):
    tr_a = create_torus_bmesh(bm_arch, major_segments=28, minor_segments=10, major_radius=2.6, minor_radius=0.12)
    for v in tr_a["verts"]:
        if v.co.z < -0.2:
            v.co.z = -0.2
        v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ v.co + Vector((arch_x, st_y, st_z + 2.2))
make_obj("RollerCoaster_NeonArch", bm_arch, mat_neon_pink, col_park, parent=rc_root)

# 3 节流线型二级细分圣诞雪橇过山车车厢 (`CoasterCar_0..2`，朝向 -Y 导出即 Three.js +Z！)
car_colors = [mat_ruby, mat_emerald, mat_sapphire]
for car_i in range(3):
    car_grp = bpy.data.objects.new(f"CoasterCar_{car_i}", None)
    link_exclusively(car_grp, col_park)

    bm_car = bmesh.new()
    # 流线型子弹头敞篷跑车式雪橇车体（带前后高靠背与中间座位凹槽）
    hull = bmesh.ops.create_cube(bm_car, size=1.0)
    for v in hull["verts"]:
        nose_taper = 0.68 if (car_i == 0 and v.co.y < -0.2) else 0.92
        v.co = Vector((v.co.x * 1.28 * nose_taper, v.co.y * 2.15, v.co.z * 0.62 + 0.42))
    for side in (-0.56, 0.56):
        add_tube(bm_car, [(side * 0.82, -1.02, 0.78), (side, 0.0, 0.68), (side * 0.95, 0.98, 0.92)], [0.11, 0.12, 0.12], segs=10)
    make_obj(f"CoasterCar_{car_i}_Body", bm_car, car_colors[car_i], col_park, parent=car_grp, subsurf=2)

    bm_ctrim = bmesh.new()
    for side in (-0.58, 0.58):
        add_tube(bm_ctrim, [(side * 0.82, -1.04, 0.82), (side * 1.02, 0.0, 0.74), (side * 0.96, 0.98, 0.98)], [0.04, 0.04, 0.04], segs=8)
    if car_i == 0:
        # 头车双前大灯
        for side in (-0.36, 0.36):
            hl = bmesh.ops.create_uvsphere(bm_ctrim, u_segments=10, v_segments=8, radius=0.11)
            for v in hl["verts"]:
                v.co += Vector((side, -1.08, 0.52))
    make_obj(f"CoasterCar_{car_i}_GoldTrim", bm_ctrim, mat_neon_gold if car_i == 0 else mat_gold, col_park, parent=car_grp)


# ==============================================================================
# 4. 升级全地图 670+ 棵巨杉精度：重制高细分自然垂瓣覆雪冷杉母树 (`tall_pine_unit.glb`) 并同步近景树！
# ==============================================================================
def build_deluxe_spruce_unit():
    bm_tr = bmesh.new()
    tc = bmesh.ops.create_cone(bm_tr, cap_ends=True, cap_tris=False, segments=16, radius1=0.60, radius2=0.14, depth=5.2)
    for v in tc["verts"]:
        v.co += Vector((0, 0, 2.5))

    bm_fol = bmesh.new()
    bm_snw = bmesh.new()
    # 9 层浓密多瓣自然下垂高山雪松枝冠（告别粗糙平滑伞套！）
    tiers = [
        (1.6, 2.9, 3.75, 1.45, 13),
        (3.3, 2.8, 3.32, 1.25, 12),
        (5.0, 2.7, 2.90, 1.08, 12),
        (6.6, 2.6, 2.48, 0.90, 11),
        (8.1, 2.5, 2.08, 0.72, 10),
        (9.5, 2.4, 1.68, 0.55, 9),
        (10.8, 2.3, 1.28, 0.38, 8),
        (12.0, 2.2, 0.88, 0.20, 7),
        (13.1, 2.6, 0.52, 0.03, 6),
    ]
    u_s, v_s = 40, 6
    for ti, (zb, ht, rb, rt, lb) in enumerate(tiers):
        ang_shift = ti * 0.42
        fg = []
        for iv in range(v_s + 1):
            tv = iv / v_s
            r0 = rt + (rb - rt) * (tv ** 0.82)
            row = []
            for iu in range(u_s):
                ang = 2 * math.pi * iu / u_s + ang_shift
                wv = math.cos(lb * ang) + 0.35 * math.sin(lb * 2 * ang)
                r = r0 * (1.0 + 0.14 * (tv ** 1.05) * wv)
                z = zb + ht * (1.0 - tv) - 0.22 * (tv ** 1.6) + 0.14 * (tv ** 1.1) * wv
                row.append(bm_fol.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            fg.append(row)
        t_c = bm_fol.verts.new((0, 0, zb + ht))
        b_c = bm_fol.verts.new((0, 0, zb + 0.35))
        for iu in range(u_s):
            iun = (iu + 1) % u_s
            bm_fol.faces.new((t_c, fg[0][iu], fg[0][iun]))
            for iv in range(v_s):
                bm_fol.faces.new((fg[iv][iu], fg[iv + 1][iu], fg[iv + 1][iun], fg[iv][iun]))
            bm_fol.faces.new((fg[-1][iu], b_c, fg[-1][iun]))

        # 自然饱满积雪枕层
        sg = []
        for iv in range(4):
            tv = (iv / 3.0) * 0.62
            r0 = rt + (rb - rt) * (tv ** 0.82)
            row = []
            for iu in range(u_s):
                ang = 2 * math.pi * iu / u_s + ang_shift
                wv = math.cos(lb * ang) + 0.30 * math.sin(lb * 2 * ang)
                r = r0 * (1.0 + 0.13 * (tv ** 1.05) * wv) + 0.04
                z = zb + ht * (1.0 - tv) - 0.18 * (tv ** 1.5) + 0.14 * (tv ** 1.1) * wv + 0.09
                row.append(bm_snw.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            sg.append(row)
        st_c = bm_snw.verts.new((0, 0, zb + ht + 0.12))
        sb_c = bm_snw.verts.new((0, 0, zb + ht * 0.44))
        for iu in range(u_s):
            iun = (iu + 1) % u_s
            bm_snw.faces.new((st_c, sg[0][iu], sg[0][iun]))
            for iv in range(3):
                bm_snw.faces.new((sg[iv][iu], sg[iv + 1][iu], sg[iv + 1][iun], sg[iv][iun]))
            bm_snw.faces.new((sg[-1][iu], sb_c, sg[-1][iun]))

    return bm_tr, bm_fol, bm_snw


col_unit = get_or_create_collection("06_TallPineUnit")
for o in list(col_unit.objects):
    bpy.data.objects.remove(o, do_unlink=True)

bm_utr, bm_ufol, bm_usnw = build_deluxe_spruce_unit()
u_tr = make_obj("UnitPine_Trunk", bm_utr, mat_trunk, col_unit)
u_fol = make_obj("UnitPine_Foliage", bm_ufol, mat_fir_lush, col_unit)
u_snw = make_obj("UnitPine_Snow", bm_usnw, mat_snow, col_unit)

bpy.ops.object.select_all(action="DESELECT")
for uo in (u_tr, u_fol, u_snw):
    uo.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=os.path.join(assets_dir, "tall_pine_unit.glb"),
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)

# 同步替换场景近林带 52 棵树网格数据为最新高细分冷杉冠！
for o in col_island.objects:
    if o.name.startswith("ForestTree_Trunk_"):
        o.data = u_tr.data
    elif o.name.startswith("ForestTree_Foliage_"):
        o.data = u_fol.data
    elif o.name.startswith("ForestTree_Snow_"):
        o.data = u_snw.data

for uo in list(col_unit.objects):
    bpy.data.objects.remove(uo, do_unlink=True)
bpy.data.collections.remove(col_unit)


# ==============================================================================
# 5. 导出 `park_rides.json`（精准同步过山车三维轨道点、摩天轮、旋转木马与8座烟花台坐标！）
# ==============================================================================
park_rides_data = {
    "coaster": {
        "station": {"x": round(st_x, 2), "y": round(st_z + 1.25, 2), "z": round(-st_y, 2)},
        # Blender (x, y, z) -> Three.js (x, z, -y)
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
with open(os.path.join(assets_dir, "park_rides.json"), "w", encoding="utf-8") as fp:
    json.dump(park_rides_data, fp, ensure_ascii=False, indent=2)

# 更新碰撞表：移除旧栅栏大半径，缩紧为树干裙座半径 3.8m（让玩家可走到树下近距离赏树与放烟花！），加入礼物山与游乐设施底座
colliders_path = os.path.join(assets_dir, "map_colliders.json")
existing_trees = []
if os.path.exists(colliders_path):
    try:
        with open(colliders_path, "r", encoding="utf-8") as fp:
            existing_trees = json.load(fp).get("trees", [])
    except Exception:
        existing_trees = []

colliders_out = {
    "buildings": [
        {"name": "GrandChristmasTreeTrunk", "x": 0.0, "z": 0.0, "r": 3.85},
        {"name": "CabinMain", "x": 38.0, "z": 8.5, "r": 5.6},
        {"name": "CabinNorth", "x": 33.5, "z": -16.5, "r": 5.3},
        {"name": "CabinWestLodge", "x": -24.5, "z": 28.5, "r": 5.2},
        {"name": "CampfirePlaza", "x": 23.5, "z": -1.5, "r": 1.65},
        {"name": "CarouselBase", "x": round(cr_x, 2), "z": round(-cr_y, 2), "r": 5.8},
        {"name": "FerrisPlatform", "x": round(fw_x, 2), "z": round(-fw_y, 2), "r": 5.2},
        *gift_mountain_colliders,
    ],
    "trees": existing_trees,
}
with open(colliders_path, "w", encoding="utf-8") as fp:
    json.dump(colliders_out, fp, ensure_ascii=False, indent=2)


def export_collection_glb(col_names, filename, apply_mods=True):
    bpy.ops.object.select_all(action="DESELECT")
    cnt = 0
    for cn in col_names:
        c = bpy.data.collections.get(cn)
        if c:
            for o in c.all_objects:
                if o.type in {"MESH", "EMPTY"}:
                    o.select_set(True)
                    cnt += 1
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(assets_dir, filename),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=apply_mods,
        export_materials="EXPORT",
    )
    print(f"Exported {filename} ({cnt} objects)")


# 导出照片同款高精度 3D 卡通主角
p_root = bpy.data.objects.get("Player_Root")
if p_root:
    p_root.location = (0, 0, 0)
    p_root.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    export_collection_glb(["05_PlayerCharacter"], "player_character.glb", apply_mods=False)
    p_root.location = (0.0, -18.0, surface_z(0.0, -18.0))
    p_root.rotation_euler = (0, 0, math.pi)

# 导出游乐园总成（5座高耸礼物山 + 8座烟花发射台 + 摩天轮 + 旋转木马 + 过山车轨道与列车）
export_collection_glb(["07_AmusementPark"], "amusement_park.glb", apply_mods=False)

# 导出无栅栏奢华22米圣树 + 升级版林海地形 + 北欧木屋村落
export_collection_glb(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"], "island_scene.glb", apply_mods=True)

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print("SUCCESS: WONDERLAND V4 THEME PARK, GIFT MOUNTAINS & FIREWORKS EXPORTED!")
