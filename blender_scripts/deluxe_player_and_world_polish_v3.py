"""
手办级高精度玩家角色建模 + 大地图全场景细节修复与统一资产导出 (deluxe_player_and_world_polish_v3.py)：
1. 二级细分 (Subsurf Level 2) 1.75m 精品旅人手办角色 (`05_PlayerCharacter`)：
   - 头雕：圆润脸颊下颌轮廓、纯白巩膜眼白 + 宝石蓝渐变虹膜 + 乌亮瞳孔 + 双层眼神星点高光 + 独立浓密弯睫毛与眉毛 + 微翘小鼻尖与微笑唇线
   - 发型：多层蓬松柔顺栗棕发束（前刘海、侧鬓发、后脑分层发尾）+ 冰蓝针织毛线帽配雪白翻边毛圈与顶绒球
   - 服饰：合身剪裁极光蓝牛角扣翻毛呢大衣（带毛绒大翻领、前门襟三颗木质牛角扣与麻绳扣袢、两侧斜插口袋盖、白绒下摆与袖口）
   - 动态配件：独立可随步伐飘动的红白圣诞长围巾尾摆 (`Player_Scarf_Tail`)、圆角复古棕色皮质登山包（配金属搭扣与卷毯）、右手提黄铜六角星芒玻璃风灯、双色防滑厚底雪地靴（鞋底精准踩在 z=0）
2. 修复大地图与村落全部视觉 Bug (`01_FloatingSnowIsland` & `03_NordicCabinArea`)：
   - 石板路：移除厚硬悬浮圆柱圆盘，改用贴合地形法线、仅微露 0.022m 的圆润倒角青石板（彻底消除悬浮圆饼感）
   - 街灯：升级为优雅弯曲的维多利亚天鹅颈六角铁艺暖金路灯，并将南向大道灯距拓宽至 x = ±5.2m（夹道迎宾，绝不遮挡 22 米巨型圣诞树主视线！）
   - 篝火广场：迁移至开阔空地 (23.5, 1.5)，远离木屋窗户避免穿模重叠，并补齐交叉堆叠的燃烧柴火原木
   - 溜冰湖岸：为西侧 22.4m 大溜冰湖补齐覆雪鹅卵石湖岸护坡，彻底消除冰面边缘突兀感
   - 10个欢庆雪人：全部升级为 Subsurf 二级细分圆润雪球身躯 + 精细礼帽/圣诞帽与欢呼庆典彩旗
3. 一键导出最新 `player_character.glb`、`santa_moose.glb`、`island_scene.glb` 与 `map_colliders.json` 并保存 `.blend` 主工程！
"""
import bpy
import bmesh
import math
import json
import os
import random
from mathutils import Vector, Euler

random.seed(20261226)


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


def apply_subsurf(obj, levels=2):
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


def add_tube(bm, pts, radii, segs=14):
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


# ==============================================================================
# PART A: 重建 1.75m 收藏级高精度玩家角色 (`05_PlayerCharacter`)
# 注意：朝向 -Y 轴（导出到 Three.js 后正面朝 +Z，与移动旋转方向 100% 对齐！）
# ==============================================================================
if "05_PlayerCharacter" in bpy.data.collections:
    old_pc = bpy.data.collections["05_PlayerCharacter"]
    for o in list(old_pc.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_pc)

col_player = get_or_create_collection("05_PlayerCharacter")

mat_p_coat = make_mat("Mat_Player_AuroraCoat", (0.09, 0.44, 0.68), roughness=0.46, coat=0.22)
mat_p_coat_trim = make_mat("Mat_Player_SherpaFleece", (0.96, 0.97, 1.0), roughness=0.68)
mat_p_scarf = make_mat("Mat_Player_FestiveScarf", (0.84, 0.08, 0.14), roughness=0.52, coat=0.15)
mat_p_pants = make_mat("Mat_Player_NavyTrousers", (0.08, 0.12, 0.22), roughness=0.58)
mat_p_boot = make_mat("Mat_Player_ChestnutBoot", (0.28, 0.14, 0.07), roughness=0.36, coat=0.45)
mat_p_sole = make_mat("Mat_Player_RubberSole", (0.06, 0.06, 0.08), roughness=0.55)
mat_p_skin = make_mat("Mat_Player_PorcelainSkin", (1.0, 0.80, 0.70), roughness=0.36, coat=0.14)
mat_p_blush = make_mat("Mat_Player_WarmBlush", (0.98, 0.46, 0.48), roughness=0.40)
mat_p_hair = make_mat("Mat_Player_ChestnutHair", (0.24, 0.13, 0.075), roughness=0.42, coat=0.28)
mat_p_sclera = make_mat("Mat_Player_EyeSclera", (0.99, 0.99, 1.0), roughness=0.08, coat=0.90)
mat_p_iris = make_mat("Mat_Player_SapphireIris", (0.08, 0.52, 0.88), roughness=0.08, coat=0.95, emit_color=(0.06, 0.45, 0.82), emit_strength=0.35)
mat_p_pupil = make_mat("Mat_Player_DarkPupil", (0.02, 0.02, 0.04), roughness=0.04, coat=0.95)
mat_p_spark = make_mat("Mat_Player_EyeSpark", (1.0, 1.0, 1.0), roughness=0.04, emit_color=(1.0, 1.0, 1.0), emit_strength=1.6)
mat_p_mitten = make_mat("Mat_Player_WarmMitten", (0.85, 0.12, 0.18), roughness=0.50)
mat_p_pack = make_mat("Mat_Player_SaddleLeather", (0.38, 0.20, 0.09), roughness=0.42, coat=0.35)
mat_p_brass = make_mat("Mat_Player_PolishedBrass", (0.98, 0.78, 0.26), roughness=0.18, metallic=0.92, emit_color=(1.0, 0.78, 0.24), emit_strength=0.45)
mat_p_lantern = make_mat("Mat_Player_StarLanternGlow", (1.0, 0.88, 0.42), roughness=0.08, emit_color=(1.0, 0.82, 0.30), emit_strength=4.8)

p_root = bpy.data.objects.new("Player_Root", None)
link_exclusively(p_root, col_player)

# 1. 双腿与精致厚底防滑雪地靴（髋关节枢轴在 z = 0.62，靴底精准落在 z = 0.0！）
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    leg_piv = bpy.data.objects.new(f"Player_Leg_{sname}", None)
    leg_piv.parent = p_root
    leg_piv.location = (side * 0.115, 0.0, 0.62)
    link_exclusively(leg_piv, col_player)

    bm_tr = bmesh.new()
    add_tube(bm_tr, [(0, 0, 0.02), (0, -0.01, -0.18), (0, 0.01, -0.38)], [0.088, 0.078, 0.068], segs=16)
    make_obj(f"Player_Trouser_{sname}", bm_tr, mat_p_pants, col_player, parent=leg_piv, subsurf=2)

    # 翻毛靴筒口白绒圈
    bm_bc = bmesh.new()
    for k in range(14):
        ang = 2 * math.pi * k / 14.0
        sp = bmesh.ops.create_uvsphere(bm_bc, u_segments=8, v_segments=6, radius=0.036)
        for v in sp["verts"]:
            v.co += Vector((0.076 * math.cos(ang), 0.076 * math.sin(ang), -0.39))
    make_obj(f"Player_BootFur_{sname}", bm_bc, mat_p_coat_trim, col_player, parent=leg_piv, subsurf=1)

    # 圆润皮质雪地靴面
    bm_bt = bmesh.new()
    add_tube(bm_bt, [(0, 0.0, -0.39), (0, -0.01, -0.52), (0, -0.075, -0.565)], [0.074, 0.078, 0.066], segs=16)
    toe = bmesh.ops.create_uvsphere(bm_bt, u_segments=16, v_segments=12, radius=0.074)
    for v in toe["verts"]:
        v.co = Vector((v.co.x * 0.96, v.co.y * 1.32 - 0.065, max(-0.035, v.co.z * 0.68) - 0.56))
    make_obj(f"Player_SnowBoot_{sname}", bm_bt, mat_p_boot, col_player, parent=leg_piv, subsurf=2)

    # 防滑橡胶厚鞋底 (底面严格在 -0.62 -> 世界 z = 0.00!)
    bm_sl = bmesh.new()
    sl_c = bmesh.ops.create_cube(bm_sl, size=1.0)
    for v in sl_c["verts"]:
        v.co = Vector((v.co.x * 0.145, v.co.y * 0.24 - 0.045, v.co.z * 0.042 - 0.599))
    make_obj(f"Player_BootSole_{sname}", bm_sl, mat_p_sole, col_player, parent=leg_piv, subsurf=1)

# 2. 身体主枢轴 (`Player_Body_Pivot` 在 z = 0.62，与 main.js 呼吸与步伐振幅严格对应)
body_piv = bpy.data.objects.new("Player_Body_Pivot", None)
body_piv.parent = p_root
body_piv.location = (0.0, 0.0, 0.62)
link_exclusively(body_piv, col_player)

# 2.1 二级细分合身剪裁 A 字型牛角扣呢大衣 + 两侧斜插口袋盖
bm_coat = bmesh.new()
coat_secs = [
    (-0.08, 0.235, 0.195),
    (0.06, 0.220, 0.182),
    (0.22, 0.192, 0.158),  # 收腰剪裁线，显精致修长比例！
    (0.38, 0.205, 0.165),
    (0.50, 0.182, 0.145),
    (0.56, 0.125, 0.108),
]
cs = 28
crings = [[bm_coat.verts.new((rx * math.cos(2 * math.pi * s / cs), ry * math.sin(2 * math.pi * s / cs), pz)) for s in range(cs)] for pz, rx, ry in coat_secs]
for i in range(len(crings) - 1):
    for s in range(cs):
        sn = (s + 1) % cs
        bm_coat.faces.new((crings[i][s], crings[i][sn], crings[i + 1][sn], crings[i + 1][s]))
cb0, cb1 = bm_coat.verts.new((0, 0, -0.09)), bm_coat.verts.new((0, 0, 0.57))
for s in range(cs):
    sn = (s + 1) % cs
    bm_coat.faces.new((crings[0][sn], crings[0][s], cb0))
    bm_coat.faces.new((crings[-1][s], crings[-1][sn], cb1))

for side in (-1.0, 1.0):
    pkt = bmesh.ops.create_cube(bm_coat, size=1.0)
    for v in pkt["verts"]:
        v.co = Euler((0, side * math.radians(-14), side * math.radians(22)), "XYZ").to_matrix() @ Vector((v.co.x * 0.09, v.co.y * 0.03, v.co.z * 0.11)) + Vector((side * 0.175, -0.145, 0.11))
make_obj("Player_TailoredDuffleCoat", bm_coat, mat_p_coat, col_player, parent=body_piv, subsurf=2)

# 大衣下摆厚羊羔绒白边 + 前竖门襟毛边 + 3颗精致木质牛角扣与金环
bm_trim = bmesh.new()
for k in range(28):
    ang = 2 * math.pi * k / 28.0
    sp = bmesh.ops.create_uvsphere(bm_trim, u_segments=8, v_segments=6, radius=0.040)
    for v in sp["verts"]:
        v.co += Vector((0.232 * math.cos(ang), 0.192 * math.sin(ang), -0.075))
for kz in (0.04, 0.16, 0.28, 0.40):
    sp = bmesh.ops.create_uvsphere(bm_trim, u_segments=8, v_segments=6, radius=0.032)
    for v in sp["verts"]:
        v.co += Vector((0, -0.178, kz))
make_obj("Player_CoatSherpaTrim", bm_trim, mat_p_coat_trim, col_player, parent=body_piv, subsurf=1)

bm_toggles = bmesh.new()
for kz in (0.14, 0.27, 0.40):
    add_tube(bm_toggles, [(-0.048, -0.188, kz), (0.0, -0.198, kz), (0.048, -0.188, kz)], [0.010, 0.012, 0.010], segs=8)
    tg = bmesh.ops.create_cone(bm_toggles, cap_ends=True, cap_tris=False, segments=10, radius1=0.016, radius2=0.008, depth=0.065)
    for v in tg["verts"]:
        v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ v.co + Vector((0.0, -0.205, kz))
make_obj("Player_DuffleToggles", bm_toggles, mat_p_brass, col_player, parent=body_piv, subsurf=1)

# 2.2 环颈厚实圣诞红围巾 + 独立可动态摆动的背后围巾长尾 (`Player_Scarf_Tail`)
bm_scarf = bmesh.new()
for k in range(22):
    ang = 2 * math.pi * k / 22.0
    sp = bmesh.ops.create_uvsphere(bm_scarf, u_segments=10, v_segments=8, radius=0.058)
    for v in sp["verts"]:
        v.co += Vector((0.155 * math.cos(ang), 0.142 * math.sin(ang), 0.53))
make_obj("Player_NeckScarf", bm_scarf, mat_p_scarf, col_player, parent=body_piv, subsurf=2)

scarf_piv = bpy.data.objects.new("Player_Scarf_Tail", None)
scarf_piv.parent = body_piv
scarf_piv.location = (0.08, 0.14, 0.51)
link_exclusively(scarf_piv, col_player)

bm_stail = bmesh.new()
t_pts = [Vector((0.0, 0.0, 0.0)), Vector((0.04, 0.09, -0.16)), Vector((0.07, 0.16, -0.36))]
rows_st = []
for tp in t_pts:
    rows_st.append([
        bm_stail.verts.new(tp + Vector((-0.055, -0.018, 0))),
        bm_stail.verts.new(tp + Vector((0.055, -0.018, 0))),
        bm_stail.verts.new(tp + Vector((0.055, 0.018, 0))),
        bm_stail.verts.new(tp + Vector((-0.055, 0.018, 0))),
    ])
for ri in range(len(rows_st) - 1):
    for ci in range(4):
        cn = (ci + 1) % 4
        bm_stail.faces.new((rows_st[ri][ci], rows_st[ri][cn], rows_st[ri + 1][cn], rows_st[ri + 1][ci]))
make_obj("Player_ScarfTailMesh", bm_stail, mat_p_scarf, col_player, parent=scarf_piv, subsurf=2)

# 2.3 复古圆角皮革探险双肩包 + 顶部防寒卷毯 + 黄铜双搭扣
bm_pack = bmesh.new()
pk_b = bmesh.ops.create_cube(bm_pack, size=1.0)
for v in pk_b["verts"]:
    v.co = Vector((v.co.x * 0.27, v.co.y * 0.15 + 0.21, v.co.z * 0.31 + 0.28))
roll = bmesh.ops.create_cone(bm_pack, cap_ends=True, cap_tris=False, segments=16, radius1=0.058, radius2=0.058, depth=0.30)
for v in roll["verts"]:
    v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ v.co + Vector((0.0, 0.20, 0.47))
make_obj("Player_ExplorerBackpack", bm_pack, mat_p_pack, col_player, parent=body_piv, subsurf=2)

bm_pb = bmesh.new()
for sx in (-0.075, 0.075):
    bk = bmesh.ops.create_cube(bm_pb, size=1.0)
    for v in bk["verts"]:
        v.co = Vector((v.co.x * 0.032 + sx, v.co.y * 0.02 + 0.29, v.co.z * 0.045 + 0.28))
make_obj("Player_BackpackBuckles", bm_pb, mat_p_brass, col_player, parent=body_piv, subsurf=1)

# 3. 左右双臂 + 白绒袖口 + 连指红手套 + 右手提精致黄铜星芒玻璃风灯
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    arm_piv = bpy.data.objects.new(f"Player_Arm_{sname}", None)
    arm_piv.parent = body_piv
    arm_piv.location = (side * 0.205, 0.0, 0.46)
    link_exclusively(arm_piv, col_player)

    bm_slv = bmesh.new()
    if sname == "L":
        apts = [(0, 0, 0.02), (side * 0.045, -0.02, -0.15), (side * 0.055, -0.05, -0.30)]
    else:
        # 右手微抬前举星光提灯
        apts = [(0, 0, 0.02), (side * 0.045, -0.08, -0.12), (side * 0.050, -0.20, -0.22)]
    add_tube(bm_slv, apts, [0.068, 0.060, 0.054], segs=16)
    make_obj(f"Player_Sleeve_{sname}", bm_slv, mat_p_coat, col_player, parent=arm_piv, subsurf=2)

    hand_p = Vector(apts[-1])
    bm_cf = bmesh.new()
    for k in range(12):
        ang = 2 * math.pi * k / 12.0
        sp = bmesh.ops.create_uvsphere(bm_cf, u_segments=8, v_segments=6, radius=0.026)
        for v in sp["verts"]:
            v.co += hand_p + Vector((0.052 * math.cos(ang), 0.052 * math.sin(ang), 0.015))
    make_obj(f"Player_CuffFur_{sname}", bm_cf, mat_p_coat_trim, col_player, parent=arm_piv, subsurf=1)

    bm_mt = bmesh.new()
    mt_s = bmesh.ops.create_uvsphere(bm_mt, u_segments=14, v_segments=10, radius=0.052)
    for v in mt_s["verts"]:
        v.co = Vector((v.co.x * 0.88, v.co.y * 1.15, v.co.z * 1.05)) + hand_p + Vector((0, -0.02, -0.04))
    make_obj(f"Player_Mitten_{sname}", bm_mt, mat_p_mitten, col_player, parent=arm_piv, subsurf=2)

    if sname == "R":
        # 黄铜六角星芒提灯（挂在右手手套下方）
        lc = hand_p + Vector((0.0, -0.05, -0.20))
        bm_lf = bmesh.new()
        add_tube(bm_lf, [hand_p + Vector((0, -0.03, -0.05)), lc + Vector((0, 0, 0.11))], [0.008, 0.008], segs=8)
        top_cap = bmesh.ops.create_cone(bm_lf, cap_ends=True, cap_tris=False, segments=6, radius1=0.088, radius2=0.022, depth=0.065)
        for v in top_cap["verts"]:
            v.co += lc + Vector((0, 0, 0.085))
        bot_cap = bmesh.ops.create_cone(bm_lf, cap_ends=True, cap_tris=False, segments=6, radius1=0.068, radius2=0.082, depth=0.038)
        for v in bot_cap["verts"]:
            v.co += lc + Vector((0, 0, -0.085))
        make_obj("Player_LanternBrassFrame", bm_lf, mat_p_brass, col_player, parent=arm_piv)

        bm_lg = bmesh.new()
        gl_c = bmesh.ops.create_cone(bm_lg, cap_ends=True, cap_tris=False, segments=6, radius1=0.062, radius2=0.072, depth=0.14)
        for v in gl_c["verts"]:
            v.co += lc
        make_obj("Player_LanternWarmCore", bm_lg, mat_p_lantern, col_player, parent=arm_piv)

# 4. 手办级高精度头雕、灵动宝石蓝大眼（含纯白眼白巩膜！）、柔顺分层发束与毛绒冬帽 (`Player_Head_Pivot`)
head_piv = bpy.data.objects.new("Player_Head_Pivot", None)
head_piv.parent = body_piv
head_piv.location = (0.0, 0.0, 0.58)
link_exclusively(head_piv, col_player)

# 4.1 柔滑二次元手办脸型雕塑（圆润婴儿肥双颊 + 精致小鼻尖 + 双耳）
bm_head = bmesh.new()
hd_s = bmesh.ops.create_uvsphere(bm_head, u_segments=32, v_segments=24, radius=0.185)
for v in hd_s["verts"]:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 下半脸柔和收拢成可爱鹅蛋脸下巴，双颊微鼓
    jaw_taper = 0.88 + 0.12 * max(0.0, (z + 0.18) / 0.36)
    cheek_puff = 1.0 + 0.06 * math.exp(-((z + 0.03) ** 2) / 0.008) * max(0.0, -y / 0.18)
    v.co = Vector((x * 0.98 * jaw_taper * cheek_puff, y * 0.94 * jaw_taper * cheek_puff, z * 1.02 + 0.175))
# 秀气立体小鼻尖
ns_s = bmesh.ops.create_uvsphere(bm_head, u_segments=12, v_segments=10, radius=0.022)
for v in ns_s["verts"]:
    v.co = Vector((v.co.x * 0.82, v.co.y * 1.15 - 0.176, v.co.z * 0.85 + 0.152))
for side in (-1.0, 1.0):
    er_s = bmesh.ops.create_uvsphere(bm_head, u_segments=12, v_segments=10, radius=0.034)
    for v in er_s["verts"]:
        v.co = Vector((v.co.x * 0.55 + side * 0.178, v.co.y * 0.85 + 0.01, v.co.z * 1.15 + 0.168))
make_obj("Player_SculptedHead", bm_head, mat_p_skin, col_player, parent=head_piv, subsurf=2)

# 双颊暖粉腮红 + 微笑唇色
bm_blush = bmesh.new()
for side in (-1.0, 1.0):
    bl_s = bmesh.ops.create_uvsphere(bm_blush, u_segments=12, v_segments=8, radius=0.032)
    for v in bl_s["verts"]:
        v.co = Vector((v.co.x * 1.25 + side * 0.098, v.co.y * 0.25 - 0.158, v.co.z * 0.68 + 0.132))
add_tube(bm_blush, [(-0.026, -0.168, 0.112), (0.0, -0.174, 0.106), (0.026, -0.168, 0.112)], [0.005, 0.006, 0.005], segs=8)
make_obj("Player_CheekBlushAndSmile", bm_blush, mat_p_blush, col_player, parent=head_piv, subsurf=1)

# 4.2 四层高精度手办眼部组件：纯白眼白巩膜 + 宝石蓝虹膜 + 深黑瞳孔 + 双星点高光 + 独立上眼线睫毛与眉毛！
bm_escl = bmesh.new()
bm_eirs = bmesh.new()
bm_epup = bmesh.new()
bm_espk = bmesh.new()
bm_elash = bmesh.new()

for side in (-1.0, 1.0):
    ex = side * 0.068
    # 纯白巩膜
    sc = bmesh.ops.create_uvsphere(bm_escl, u_segments=16, v_segments=12, radius=0.036)
    for v in sc["verts"]:
        v.co = Vector((v.co.x * 0.96 + ex, v.co.y * 0.36 - 0.159, v.co.z * 1.08 + 0.172))
    # 宝石蓝虹膜
    ir = bmesh.ops.create_uvsphere(bm_eirs, u_segments=16, v_segments=12, radius=0.026)
    for v in ir["verts"]:
        v.co = Vector((v.co.x * 0.92 + ex, v.co.y * 0.32 - 0.167, v.co.z * 1.08 + 0.171))
    # 乌黑瞳孔
    pu = bmesh.ops.create_uvsphere(bm_epup, u_segments=12, v_segments=10, radius=0.014)
    for v in pu["verts"]:
        v.co = Vector((v.co.x * 0.90 + ex, v.co.y * 0.28 - 0.173, v.co.z * 1.05 + 0.171))
    # 主副双高光点
    for sp_r, sp_dx, sp_dz in [(0.0085, 0.010, 0.012), (0.0045, -0.008, -0.009)]:
        pk = bmesh.ops.create_uvsphere(bm_espk, u_segments=8, v_segments=6, radius=sp_r)
        for v in pk["verts"]:
            v.co += Vector((ex + side * sp_dx, -0.178, 0.172 + sp_dz))
    # 优雅弧形上眼睑睫毛 + 独立秀眉（与头发网格分离，再也不会被细分拉扯变形！）
    add_tube(bm_elash, [(ex - side * 0.030, -0.162, 0.194), (ex, -0.170, 0.206), (ex + side * 0.034, -0.155, 0.192)], [0.005, 0.008, 0.004], segs=8)
    add_tube(bm_elash, [(ex - side * 0.028, -0.158, 0.226), (ex + side * 0.004, -0.164, 0.236), (ex + side * 0.034, -0.150, 0.228)], [0.006, 0.007, 0.004], segs=8)

make_obj("Player_EyeSclera", bm_escl, mat_p_sclera, col_player, parent=head_piv, subsurf=1)
make_obj("Player_EyeIris", bm_eirs, mat_p_iris, col_player, parent=head_piv, subsurf=1)
make_obj("Player_EyePupils", bm_epup, mat_p_pupil, col_player, parent=head_piv, subsurf=1)
make_obj("Player_EyeHighlights", bm_espk, mat_p_spark, col_player, parent=head_piv)
make_obj("Player_LashesAndBrows", bm_elash, mat_p_hair, col_player, parent=head_piv, subsurf=1)

# 4.3 柔顺立体栗棕分层发型（后发壳 + 斜分空气刘海发束 + 左右柔顺鬓发垂缕）
bm_hair = bmesh.new()
h_cap = bmesh.ops.create_uvsphere(bm_hair, u_segments=28, v_segments=20, radius=0.196)
for v in h_cap["verts"]:
    if v.co.y < -0.05 and v.co.z < 0.08:
        v.co = Vector((v.co.x * 0.96, -0.05, v.co.z + 0.19))
    else:
        v.co = Vector((v.co.x * 1.02, v.co.y * 1.02 + 0.015, v.co.z * 1.02 + 0.19))
# 前额自然斜分 5 缕刘海发束 + 两侧修饰脸型的垂顺鬓角发束 + 后颈发梢
bang_locks = [
    [(-0.09, -0.12, 0.30), (-0.11, -0.172, 0.245), (-0.12, -0.168, 0.198)],
    [(-0.04, -0.13, 0.31), (-0.05, -0.180, 0.250), (-0.035, -0.176, 0.205)],
    [(0.02, -0.13, 0.31), (0.015, -0.182, 0.252), (0.005, -0.178, 0.202)],
    [(0.07, -0.12, 0.30), (0.085, -0.175, 0.248), (0.098, -0.170, 0.200)],
    # 两侧垂顺鬓发
    [(-0.145, -0.06, 0.26), (-0.168, -0.11, 0.17), (-0.155, -0.12, 0.085)],
    [(0.145, -0.06, 0.26), (0.168, -0.11, 0.17), (0.155, -0.12, 0.085)],
    # 后脑蓬松发梢层
    [(-0.11, 0.15, 0.18), (-0.12, 0.185, 0.09), (-0.10, 0.17, 0.03)],
    [(0.0, 0.16, 0.18), (0.0, 0.195, 0.085), (0.0, 0.18, 0.025)],
    [(0.11, 0.15, 0.18), (0.12, 0.185, 0.09), (0.10, 0.17, 0.03)],
]
for lpts in bang_locks:
    add_tube(bm_hair, lpts, [0.042, 0.032, 0.010], segs=10)
make_obj("Player_LayeredSculptedHair", bm_hair, mat_p_hair, col_player, parent=head_piv, subsurf=2)

# 4.4 俏皮微斜戴的极光蓝针织贝雷绒线冬帽 + 雪白厚毛翻边 + 大毛绒顶球（总身高约 1.76m）
bm_hat_rim = bmesh.new()
hat_tilt = Euler((math.radians(-12), math.radians(6), 0), "XYZ").to_matrix()
hat_center = Vector((0.01, 0.03, 0.31))
for k in range(26):
    ang = 2 * math.pi * k / 26.0
    sp = bmesh.ops.create_uvsphere(bm_hat_rim, u_segments=10, v_segments=8, radius=0.050)
    for v in sp["verts"]:
        v.co = hat_center + hat_tilt @ (v.co + Vector((0.188 * math.cos(ang), 0.185 * math.sin(ang), 0.0)))
pom = bmesh.ops.create_uvsphere(bm_hat_rim, u_segments=14, v_segments=10, radius=0.068)
for v in pom["verts"]:
    v.co = hat_center + hat_tilt @ (v.co + Vector((0.02, 0.09, 0.24)))
make_obj("Player_BeanieWhiteFur", bm_hat_rim, mat_p_coat_trim, col_player, parent=head_piv, subsurf=2)

bm_beanie = bmesh.new()
add_tube(
    bm_beanie,
    [
        hat_center + hat_tilt @ Vector((0, 0, 0.01)),
        hat_center + hat_tilt @ Vector((0.01, 0.03, 0.12)),
        hat_center + hat_tilt @ Vector((0.02, 0.08, 0.22)),
    ],
    [0.192, 0.155, 0.045],
    segs=22,
)
make_obj("Player_KnittedBeanie", bm_beanie, mat_p_coat, col_player, parent=head_piv, subsurf=2)


# ==============================================================================
# PART B: 修复大世界与北欧村落全部视觉细节 Bug (`01_FloatingSnowIsland` & `03_NordicCabinArea`)
# ==============================================================================
col_island = get_or_create_collection("01_FloatingSnowIsland")
col_cabin = get_or_create_collection("03_NordicCabinArea")

snow_obj = bpy.data.objects.get("Island_SnowCap")
bpy.context.view_layer.update()


def surface_z_and_normal(x, y):
    if snow_obj:
        hit, loc, norm, _ = snow_obj.ray_cast(Vector((x, y, 50.0)), Vector((0.0, 0.0, -1.0)))
        if hit:
            return loc.z, norm.normalized()
    return 0.45, Vector((0, 0, 1))


mat_stone = make_mat("Mat_Path_Stone", (0.32, 0.36, 0.44), roughness=0.58, metallic=0.06, coat=0.15)
mat_snow = bpy.data.materials.get("Mat_Snow_Pure") or make_mat("Mat_Snow_Pure", (0.92, 0.96, 1.0), roughness=0.46, coat=0.22)
mat_iron = make_mat("Mat_Dark_Iron", (0.07, 0.08, 0.11), roughness=0.30, metallic=0.88, coat=0.35)
mat_window_warm = bpy.data.materials.get("Mat_Cabin_WarmWindow") or make_mat("Mat_Cabin_WarmWindow", (1.0, 0.82, 0.36), roughness=0.10, emit_color=(1.0, 0.70, 0.22), emit_strength=5.2)
mat_trim_wood = bpy.data.materials.get("Mat_Cabin_CedarTrim") or make_mat("Mat_Cabin_CedarTrim", (0.45, 0.25, 0.11), roughness=0.55)
mat_fire = make_mat("Mat_Campfire_Flame", (1.0, 0.48, 0.07), roughness=0.12, emit_color=(1.0, 0.44, 0.06), emit_strength=6.8)
mat_red = bpy.data.materials.get("Mat_Candy_GlossRed") or make_mat("Mat_Candy_GlossRed", (0.86, 0.05, 0.10), roughness=0.20, coat=0.6)
mat_emerald = bpy.data.materials.get("Mat_Festive_Emerald") or make_mat("Mat_Festive_Emerald", (0.05, 0.46, 0.22), roughness=0.35)
mat_coal = bpy.data.materials.get("Mat_Snowman_Coal") or make_mat("Mat_Snowman_Coal", (0.03, 0.03, 0.04), roughness=0.25, coat=0.5)
mat_carrot = bpy.data.materials.get("Mat_Carrot_Orange") or make_mat("Mat_Carrot_Orange", (0.96, 0.38, 0.06), roughness=0.42)
mat_trunk = bpy.data.materials.get("Mat_Tree_Trunk") or make_mat("Mat_Tree_Trunk", (0.16, 0.082, 0.042), roughness=0.82)

# B1. 重建平顺嵌雪圆润倒角青石板路 (`Island_StonePathways`) —— 贴合坡面法线，绝无悬浮圆盘感！
old_path = bpy.data.objects.get("Island_StonePathways")
if old_path:
    bpy.data.objects.remove(old_path, do_unlink=True)

bm_path = bmesh.new()


def add_flush_cobble(px, py, rx, ry, yaw_rad):
    sz, snorm = surface_z_and_normal(px, py)
    align_q = Vector((0, 0, 1)).rotation_difference(snorm)
    rot_m = align_q.to_matrix() @ Euler((0, 0, yaw_rad), "XYZ").to_matrix()
    # 上窄下宽微拱形圆石砖，底面深埋入雪 -0.05m，顶面仅温柔露出雪面 +0.022m！
    cb = bmesh.ops.create_cone(bm_path, cap_ends=True, cap_tris=False, segments=12, radius1=1.0, radius2=0.88, depth=0.072)
    for v in cb["verts"]:
        v.co = rot_m @ Vector((v.co.x * rx, v.co.y * ry, v.co.z - 0.014)) + Vector((px, py, sz))


for k in range(42):
    ang = 2 * math.pi * k / 42.0
    add_flush_cobble(7.6 * math.cos(ang), 7.6 * math.sin(ang), 0.62, 0.48, ang + math.pi * 0.5)

road_lines = [
    [(0.35 * math.sin(t * 3.0), -8.4 - t * 35.0) for t in [i / 30.0 for i in range(31)]],
    [(8.4 + t * 24.5, -1.5 - 3.6 * math.sin(t * 2.5)) for t in [i / 22.0 for i in range(23)]],
    [(-8.4 - t * 9.2, 1.5 + t * 6.5) for t in [i / 11.0 for i in range(12)]],
    [(24.0 + t * 6.5, -1.5 + t * 15.5) for t in [i / 14.0 for i in range(15)]],
]
for r_pts in road_lines:
    for rx_p, ry_p in r_pts:
        for side_off in (-0.82, 0.0, 0.82):
            ox = rx_p + side_off * 0.72 + random.uniform(-0.14, 0.14)
            oy = ry_p + random.uniform(-0.14, 0.14)
            add_flush_cobble(ox, oy, random.uniform(0.46, 0.62), random.uniform(0.38, 0.52), random.uniform(0, 3.14))

make_obj("Island_StonePathways", bm_path, mat_stone, col_island, do_smooth=True)

# B2. 为西侧 22.4m 大溜冰湖补齐覆雪圆石湖岸护坡 (`Frozen_Pond_SnowyBank`)，消除冰面边界突兀感
old_bank = bpy.data.objects.get("Frozen_Pond_SnowyBank")
if old_bank:
    bpy.data.objects.remove(old_bank, do_unlink=True)

bm_bank = bmesh.new()
POND_C = Vector((-30.0, 8.0))
POND_R = 10.65
for bi in range(48):
    ang = 2 * math.pi * bi / 48.0
    # 避开东侧原木栈桥入口处 (ang 接近 0)
    if abs(math.sin(ang)) < 0.22 and math.cos(ang) > 0.85:
        continue
    bx = POND_C.x + POND_R * math.cos(ang) + random.uniform(-0.18, 0.18)
    by = POND_C.y + POND_R * math.sin(ang) + random.uniform(-0.18, 0.18)
    bz, _ = surface_z_and_normal(bx, by)
    sp = bmesh.ops.create_uvsphere(bm_bank, u_segments=12, v_segments=8, radius=random.uniform(0.55, 0.82))
    for v in sp["verts"]:
        v.co = Vector((v.co.x * 1.25, v.co.y * 1.15, v.co.z * 0.42)) + Vector((bx, by, max(0.24, bz)))
make_obj("Frozen_Pond_SnowyBank", bm_bank, mat_snow, col_island, subsurf=1)

# B3. 升级 10 盏优雅弯曲维多利亚天鹅颈六角铁艺暖金路灯（南向大道拓宽至 x = ±5.2m，绝不挡圣诞树！）
for old_ln in ("Grand_StreetLamps_Iron", "Grand_StreetLamps_Glow"):
    ol = bpy.data.objects.get(old_ln)
    if ol:
        bpy.data.objects.remove(ol, do_unlink=True)

lamp_spots = [
    (-5.2, -12.5, 90), (5.2, -12.5, -90),
    (-5.2, -23.0, 90), (5.2, -23.0, -90),
    (-5.2, -33.5, 90), (5.2, -33.5, -90),
    (14.5, -4.8, 15), (23.8, -6.8, 20),
    (27.5, 9.5, -120), (-15.5, 5.5, 130),
]
bm_lamps_iron = bmesh.new()
bm_lamps_glow = bmesh.new()

for lx, ly, lyaw in lamp_spots:
    lz, _ = surface_z_and_normal(lx, ly)
    lz -= 0.05
    rm = Euler((0, 0, math.radians(lyaw)), "XYZ").to_matrix()
    # 雕花铸铁底座 + 渐变修长灯柱 + 天鹅颈优雅弧形挑臂 + 六角宫灯顶盖
    base_c = bmesh.ops.create_cone(bm_lamps_iron, cap_ends=True, cap_tris=False, segments=14, radius1=0.26, radius2=0.15, depth=0.65)
    for v in base_c["verts"]:
        v.co = rm @ (v.co + Vector((0, 0, 0.32))) + Vector((lx, ly, lz))
    pole_c = bmesh.ops.create_cone(bm_lamps_iron, cap_ends=True, cap_tris=False, segments=12, radius1=0.11, radius2=0.065, depth=3.65)
    for v in pole_c["verts"]:
        v.co = rm @ (v.co + Vector((0, 0, 2.15))) + Vector((lx, ly, lz))
    neck_pts = [
        rm @ Vector((0, 0.0, 3.92)) + Vector((lx, ly, lz)),
        rm @ Vector((0, -0.22, 4.28)) + Vector((lx, ly, lz)),
        rm @ Vector((0, -0.58, 4.35)) + Vector((lx, ly, lz)),
        rm @ Vector((0, -0.82, 4.08)) + Vector((lx, ly, lz)),
    ]
    add_tube(bm_lamps_iron, neck_pts, [0.055, 0.046, 0.040, 0.035], segs=10)

    lamp_top = rm @ Vector((0, -0.82, 3.98)) + Vector((lx, ly, lz))
    cap_c = bmesh.ops.create_cone(bm_lamps_iron, cap_ends=True, cap_tris=False, segments=6, radius1=0.28, radius2=0.04, depth=0.22)
    for v in cap_c["verts"]:
        v.co += lamp_top
    gl_c = bmesh.ops.create_cone(bm_lamps_glow, cap_ends=True, cap_tris=False, segments=6, radius1=0.16, radius2=0.22, depth=0.38)
    for v in gl_c["verts"]:
        v.co += lamp_top + Vector((0, 0, -0.26))

make_obj("Grand_StreetLamps_Iron", bm_lamps_iron, mat_iron, col_cabin)
make_obj("Grand_StreetLamps_Glow", bm_lamps_glow, mat_window_warm, col_cabin)

# B4. 修复大篝火位置至开阔广场中心 `(23.5, 1.5)`，远离木屋窗户并增加交叉柴火堆！
for old_cf in ("Campfire_PlazaRingAndBenches", "Campfire_GlowingFlame", "Campfire_StoneRing"):
    ocf = bpy.data.objects.get(old_cf)
    if ocf:
        bpy.data.objects.remove(ocf, do_unlink=True)

cf_x, cf_y = 23.5, 1.5
cf_z, _ = surface_z_and_normal(cf_x, cf_y)

bm_cf_stones = bmesh.new()
for k in range(16):
    ang = 2 * math.pi * k / 16.0
    st = bmesh.ops.create_icosphere(bm_cf_stones, subdivisions=2, radius=0.26)
    for v in st["verts"]:
        v.co = Vector((v.co.x * 1.15, v.co.y * 1.15, v.co.z * 0.78)) + Vector((cf_x + 1.22 * math.cos(ang), cf_y + 1.22 * math.sin(ang), cf_z + 0.12))
make_obj("Campfire_StoneRing", bm_cf_stones, mat_stone, col_cabin)

bm_cf_wood = bmesh.new()
# 篝火内 5 根交叉堆叠的燃烧柴火圆木
for k_w in range(5):
    wa = 2 * math.pi * k_w / 5.0 + 0.2
    fw = bmesh.ops.create_cone(bm_cf_wood, cap_ends=True, cap_tris=False, segments=10, radius1=0.11, radius2=0.09, depth=1.55)
    for v in fw["verts"]:
        v.co = Euler((math.radians(62), 0, wa), "XYZ").to_matrix() @ v.co + Vector((cf_x + 0.18 * math.cos(wa), cf_y + 0.18 * math.sin(wa), cf_z + 0.36))
# 围炉三张带树桩支脚的圆木长凳
for byaw, bx_o, by_o in [(32, -2.9, -1.8), (-48, 2.1, 2.6), (125, -2.5, 2.3)]:
    bz_b, _ = surface_z_and_normal(cf_x + bx_o, cf_y + by_o)
    lg = bmesh.ops.create_cone(bm_cf_wood, cap_ends=True, cap_tris=False, segments=16, radius1=0.26, radius2=0.26, depth=2.7)
    for v in lg["verts"]:
        v.co = Euler((math.radians(90), 0, math.radians(byaw)), "XYZ").to_matrix() @ v.co + Vector((cf_x + bx_o, cf_y + by_o, bz_b + 0.34))
make_obj("Campfire_PlazaRingAndBenches", bm_cf_wood, mat_trim_wood, col_cabin)

bm_flm = bmesh.new()
for ox, oy, fr, fh in [(0, 0, 0.68, 1.85), (-0.26, 0.16, 0.42, 1.32), (0.28, -0.15, 0.45, 1.38)]:
    fc = bmesh.ops.create_cone(bm_flm, cap_ends=True, cap_tris=False, segments=16, radius1=fr, radius2=0.03, depth=fh)
    for v in fc["verts"]:
        v.co += Vector((ox, oy, fh * 0.5))
make_obj("Campfire_GlowingFlame", bm_flm, mat_fire, col_cabin, loc=(cf_x, cf_y, cf_z + 0.22), subsurf=1)

# B5. 升级 10 个围绕巨树欢庆的雪人伙伴 (`PartySnowman_0..9`) 为二级细分圆润精致外观
for o in list(col_cabin.objects):
    if o.name.startswith("PartySnowman_"):
        bpy.data.objects.remove(o, do_unlink=True)

snowman_ring = [
    (-9.2, -6.5, 35, 1.05, True),
    (-11.4, -1.2, 75, 0.96, False),
    (-9.6, 5.6, 120, 1.08, True),
    (-4.2, 10.0, 160, 0.92, False),
    (3.8, 10.2, -160, 1.02, True),
    (9.6, 5.8, -120, 0.95, False),
    (11.5, -0.8, -80, 1.10, True),
    (9.2, -6.6, -38, 0.98, False),
    (-5.8, -10.2, 22, 0.90, True),
    (5.8, -10.2, -22, 0.94, False),
]

for sm_i, (sx, sy, syaw, sscl, red_hat) in enumerate(snowman_ring):
    sz, _ = surface_z_and_normal(sx, sy)
    sm_grp = bpy.data.objects.new(f"PartySnowman_{sm_i}", None)
    sm_grp.location = (sx, sy, sz)
    sm_grp.rotation_euler = (0, 0, math.radians(syaw))
    sm_grp.scale = (sscl, sscl, sscl)
    link_exclusively(sm_grp, col_cabin)

    bm_s = bmesh.new()
    for zoff, srad in [(0.42, 0.50), (1.06, 0.37), (1.56, 0.27)]:
        sp = bmesh.ops.create_uvsphere(bm_s, u_segments=24, v_segments=16, radius=srad)
        for v in sp["verts"]:
            v.co = Vector((v.co.x, v.co.y, v.co.z * 0.92 + zoff))
    if red_hat:
        pom_s = bmesh.ops.create_uvsphere(bm_s, u_segments=10, v_segments=8, radius=0.065)
        for v in pom_s["verts"]:
            v.co += Vector((0.0, 0.06, 2.22))
    make_obj(f"PartySnowman_{sm_i}_Body", bm_s, mat_snow, col_cabin, parent=sm_grp, subsurf=1)

    bm_c = bmesh.new()
    for side in (-1.0, 1.0):
        ey = bmesh.ops.create_uvsphere(bm_c, u_segments=12, v_segments=8, radius=0.034)
        for v in ey["verts"]:
            v.co += Vector((side * 0.09, -0.25, 1.62))
    for bz_k in (0.95, 1.12, 1.26):
        bt = bmesh.ops.create_uvsphere(bm_c, u_segments=10, v_segments=8, radius=0.028)
        for v in bt["verts"]:
            v.co += Vector((0, -0.36, bz_k))
    for mi in range(-2, 3):
        mo = bmesh.ops.create_uvsphere(bm_c, u_segments=8, v_segments=6, radius=0.018)
        for v in mo["verts"]:
            v.co += Vector((mi * 0.042, -0.255, 1.48 + 0.008 * mi * mi))
    if not red_hat:
        hb = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=20, radius1=0.29, radius2=0.29, depth=0.05)
        for v in hb["verts"]:
            v.co += Vector((0, 0, 1.80))
        ht = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=20, radius1=0.19, radius2=0.21, depth=0.34)
        for v in ht["verts"]:
            v.co += Vector((0, 0, 1.98))
    make_obj(f"PartySnowman_{sm_i}_Coal", bm_c, mat_coal, col_cabin, parent=sm_grp)

    bm_fest = bmesh.new()
    sc = bmesh.ops.create_uvsphere(bm_fest, u_segments=20, v_segments=12, radius=0.28)
    for v in sc["verts"]:
        v.co = Vector((v.co.x, v.co.y, v.co.z * 0.28 + 1.34))
    if red_hat:
        hc = bmesh.ops.create_cone(bm_fest, cap_ends=True, cap_tris=False, segments=18, radius1=0.26, radius2=0.03, depth=0.45)
        for v in hc["verts"]:
            v.co += Vector((0, 0.02, 1.98))
    flg = bmesh.ops.create_cone(bm_fest, cap_ends=True, cap_tris=False, segments=3, radius1=0.22, radius2=0.01, depth=0.38)
    for v in flg["verts"]:
        v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ Vector((v.co.x, v.co.y * 0.15, v.co.z)) + Vector((0.88, -0.08, 1.82))
    make_obj(f"PartySnowman_{sm_i}_Festive", bm_fest, mat_red if sm_i % 2 == 0 else mat_emerald, col_cabin, parent=sm_grp)

    bm_arm = bmesh.new()
    for side in (-1.0, 1.0):
        ar = bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=10, radius1=0.028, radius2=0.014, depth=0.65)
        for v in ar["verts"]:
            v.co = Euler((0, side * math.radians(-52), 0), "XYZ").to_matrix() @ (v.co + Vector((0, 0, 0.32))) + Vector((side * 0.32, 0, 1.15))
    pole = bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=8, radius1=0.015, radius2=0.015, depth=0.65)
    for v in pole["verts"]:
        v.co += Vector((0.72, -0.08, 1.72))
    make_obj(f"PartySnowman_{sm_i}_Arms", bm_arm, mat_trunk, col_cabin, parent=sm_grp)

    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.048, radius2=0.005, depth=0.28)
    ns = bpy.context.active_object
    ns.name = f"PartySnowman_{sm_i}_Nose"
    ns.rotation_euler = (math.radians(90), 0, 0)
    ns.data.materials.append(mat_carrot)
    smooth_mesh(ns)
    link_exclusively(ns, col_cabin)
    ns.parent = sm_grp
    ns.location = (0, -0.35, 1.56)


# ==============================================================================
# PART C: 统一导出最新 V3 资产包 + 同步碰撞配置 + 保存主 `.blend` 文件
# ==============================================================================
base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)

# 读取现有近林带树木碰撞体，更新新的篝火坐标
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
        {"name": "GrandChristmasTreeFence", "x": 0.0, "z": 0.0, "r": 6.35},
        {"name": "CabinMain", "x": 38.0, "z": 8.5, "r": 5.6},
        {"name": "CabinNorth", "x": 33.5, "z": -16.5, "r": 5.3},
        {"name": "CabinWestLodge", "x": -24.5, "z": 28.5, "r": 5.2},
        {"name": "CampfirePlaza", "x": 23.5, "z": -1.5, "r": 1.65},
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


# 1) 导出 1.75m 手办级主角（先在原点导出以保留局部骨骼层级，再放回场景迎宾大道展示）
p_root.location = (0, 0, 0)
p_root.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
export_collection_glb(["05_PlayerCharacter"], "player_character.glb", apply_mods=False)
pz_show, _ = surface_z_and_normal(0.0, -18.0)
p_root.location = (0.0, -18.0, pz_show)
p_root.rotation_euler = (0, 0, math.pi)

# 2) 导出 6 头大掌角驼鹿 + 100% 闭合皇家大雪橇与完整五官圣诞老人
t_root = bpy.data.objects.get("SantaOnMoose_Root")
if t_root:
    sv_l, sv_r, sv_s = t_root.location.copy(), t_root.rotation_euler.copy(), t_root.scale.copy()
    t_root.location = (0, 0, 0)
    t_root.rotation_euler = (0, 0, 0)
    t_root.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    export_collection_glb(["04_SantaOnMoose"], "santa_moose.glb", apply_mods=False)
    t_root.location, t_root.rotation_euler, t_root.scale = sv_l, sv_r, sv_s

# 3) 导出大地图 + 1200+挂件奢华巨型圣诞树 + 真实比例北欧木屋 + 10个欢庆雪人
export_collection_glb(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"], "island_scene.glb", apply_mods=True)

# 调整 Blender 主视口与摄像机，清晰聚焦 22m 奢华圣树与主角
cam = bpy.data.objects.get("Aurora_MainCam")
if cam:
    cam.location = (0.0, -44.0, 13.5)
    cam.rotation_euler = (math.radians(77.5), 0.0, 0.0)
    cam.data.clip_end = 500.0

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print("SUCCESS: ALL V3 DELUXE MODELS POLISHED, EXPORTED, AND SAVED!")
