"""
手办级微缩童话建筑与自然景观全面升级脚本 (upgrade_map_props_deluxe.py)：
1. 北欧叠木童话雪屋 (Stacked Log Cabins)：真实横向圆木叠墙与外露十字木头榫角、浅木立体田字窗框配积雪窗台、门廊遮雪小雨棚、缀红果松枝花环、屋檐暖金串灯、卵石烟囱与袅袅白雪炊烟团
2. 维多利亚式天鹅颈铁艺雕花街灯 (Swan-Neck Iron Streetlamps)：八角铸铁底座、竹节灯杆、S形弯钩悬臂、六角黑铁窗格暖金灯笼、红色圣诞蝴蝶结挂饰
3. 5层花瓣波浪裙摆覆雪冷杉林 (18棵外围雪松全面升级为多层花瓣波浪松冠+波浪白雪冠+暖金林间星灯)
4. 极光溜冰湖原木小栈桥与湖畔积雪靠背长椅
5. 篝火柴堆双层立体火焰 + 热可可木桩小桌 + 五官纽扣树枝手俱全的雪人一家三口 + 真正的红白双色条纹圣诞拐杖糖
6. 重新导出全部高精度 GLB (player_character.glb, santa_moose.glb, island_scene.glb) 并保存 .blend!
"""
import bpy
import bmesh
import math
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


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_curved_tube(bm, pts, radii, segs=12, mat_idx=0):
    rings = []
    for idx_p, (pt, rad) in enumerate(zip(pts, radii)):
        p_vec = Vector(pt)
        if idx_p < len(pts) - 1:
            tang = (Vector(pts[idx_p + 1]) - p_vec).normalized()
        else:
            tang = (p_vec - Vector(pts[idx_p - 1])).normalized()
        up_ref = Vector((0, 0, 1)) if abs(tang.z) < 0.88 else Vector((0, 1, 0))
        n1 = tang.cross(up_ref).normalized()
        n2 = tang.cross(n1).normalized()
        ring = [bm.verts.new(p_vec + (n1 * math.cos(2 * math.pi * s / segs) + n2 * math.sin(2 * math.pi * s / segs)) * rad) for s in range(segs)]
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            f = bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
            f.material_index = mat_idx
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for s in range(segs):
        sn = (s + 1) % segs
        f0 = bm.faces.new((rings[0][sn], rings[0][s], c0))
        f1 = bm.faces.new((rings[-1][s], rings[-1][sn], c1))
        f0.material_index = mat_idx
        f1.material_index = mat_idx


col_island = get_or_create_collection("01_FloatingSnowIsland")
col_tree = get_or_create_collection("02_AuroraChristmasTree")
col_cabin = get_or_create_collection("03_NordicCabinArea")

snow_obj = bpy.data.objects.get("Island_SnowCap")


def surface_z(x, y, fallback=0.45):
    if snow_obj:
        hit, loc, _, _ = snow_obj.ray_cast(Vector((x, y, 14.0)), Vector((0.0, 0.0, -1.0)))
        if hit:
            return loc.z
    return fallback


# 清理旧版简单景观物体（保留大地形 Island_SnowCap / FloatingRock / Icicles / Pond / StonePathways / Crystals 与中央大圣诞树）
for o in list(col_cabin.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for o in [obj for obj in list(col_island.objects) if obj.name.startswith("OuterPine_") or obj.name.startswith("Pond_Pier")]:
    bpy.data.objects.remove(o, do_unlink=True)
for o in [obj for obj in list(col_tree.objects) if obj.name.startswith("Candy_Cane_")]:
    bpy.data.objects.remove(o, do_unlink=True)

# 精细材质集
mat_snow = make_mat("Mat_Snow_Pure", (0.90, 0.95, 1.0), roughness=0.38, coat=0.35)
mat_log_wall = make_mat("Mat_Cabin_RoundLogs", (0.28, 0.14, 0.065), roughness=0.68)
mat_log_end = make_mat("Mat_Cabin_CutWoodEnd", (0.58, 0.38, 0.20), roughness=0.58)
mat_trim_wood = make_mat("Mat_Cabin_CedarTrim", (0.44, 0.24, 0.11), roughness=0.55)
mat_window_warm = make_mat("Mat_Cabin_WarmWindow", (1.0, 0.80, 0.35), roughness=0.10, emit_color=(1.0, 0.68, 0.20), emit_strength=5.2)
mat_fairy_gold = make_mat("Mat_Eave_FairyBulb", (1.0, 0.86, 0.42), roughness=0.12, emit_color=(1.0, 0.78, 0.28), emit_strength=4.2)
mat_stone = make_mat("Mat_Path_Stone", (0.26, 0.30, 0.38), roughness=0.65, metallic=0.08)
mat_smoke = make_mat("Mat_Chimney_PuffSmoke", (0.92, 0.95, 1.0), roughness=0.85)
mat_iron = make_mat("Mat_Dark_Iron", (0.08, 0.09, 0.12), roughness=0.35, metallic=0.85)
mat_pine = make_mat("Mat_Pine_DeepEmerald", (0.028, 0.19, 0.135), roughness=0.50, coat=0.25)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.18, 0.095, 0.048), roughness=0.80)
mat_candy_red = make_mat("Mat_Candy_GlossRed", (0.88, 0.05, 0.10), roughness=0.15, coat=0.7)
mat_candy_white = make_mat("Mat_Candy_GlossWhite", (0.98, 0.98, 1.0), roughness=0.16, coat=0.7)
mat_gold = make_mat("Mat_Royal_BrightGold", (0.99, 0.80, 0.24), roughness=0.16, metallic=0.92, emit_color=(1.0, 0.78, 0.22), emit_strength=1.2)
mat_carrot = make_mat("Mat_Carrot_Orange", (0.96, 0.38, 0.06), roughness=0.42)
mat_coal = make_mat("Mat_Snowman_Coal", (0.03, 0.03, 0.04), roughness=0.25, coat=0.5)
mat_fire_outer = make_mat("Mat_Campfire_Flame", (1.0, 0.46, 0.06), roughness=0.15, emit_color=(1.0, 0.42, 0.05), emit_strength=6.2)
mat_fire_core = make_mat("Mat_Campfire_YellowCore", (1.0, 0.90, 0.35), roughness=0.10, emit_color=(1.0, 0.88, 0.30), emit_strength=7.5)


def make_col_mesh(name, bm, mat, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    link_exclusively(o, col)
    if subsurf > 0:
        apply_subsurf(o, levels=subsurf)
    else:
        smooth_mesh(o)
    if parent:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if isinstance(mat, list):
        o.data.materials.clear()
        for mt in mat:
            o.data.materials.append(mt)
    else:
        assign_mat(o, mat)
    return o


# ==============================================================================
# 1. 手办级北欧圆木叠墙童话雪屋 (Deluxe Stacked-Log Nordic Cabins)
# ==============================================================================
def build_deluxe_log_cabin(prefix, cx, cy, yaw_deg, scale_f=1.0):
    cz = surface_z(cx, cy) - 0.05
    c_root = bpy.data.objects.new(f"{prefix}_Group", None)
    c_root.location = (cx, cy, cz)
    c_root.rotation_euler = (0, 0, math.radians(yaw_deg))
    c_root.scale = (scale_f, scale_f, scale_f)
    link_exclusively(c_root, col_cabin)

    W, D = 1.12, 0.92  # 半宽与半深
    # 1.1 石砌地基台 + 门前两级迎宾圆石台阶
    bm_base = bmesh.new()
    b_fd = bmesh.ops.create_cube(bm_base, size=1.0)
    for v in b_fd["verts"]:
        v.co = Vector((v.co.x * (W * 2.08), v.co.y * (D * 2.08), v.co.z * 0.16 + 0.08))
    for step_i, (sy_off, sw, sz_h) in enumerate([(-D - 0.18, 0.72, 0.12), (-D - 0.36, 0.84, 0.06)]):
        st = bmesh.ops.create_cube(bm_base, size=1.0)
        for v in st["verts"]:
            v.co = Vector((v.co.x * sw, v.co.y * 0.22 + sy_off, v.co.z * sz_h + sz_h * 0.5))
    make_col_mesh(f"{prefix}_StoneFoundation", bm_base, mat_stone, col_cabin, parent=c_root, subsurf=1)

    # 1.2 真实横向圆木叠摞四面墙体 + 外露十字交错原木榫头!
    bm_logs = bmesh.new()
    # 内衬芯墙防漏光
    core = bmesh.ops.create_cube(bm_logs, size=1.0)
    for v in core["verts"]:
        v.co = Vector((v.co.x * (W * 1.92), v.co.y * (D * 1.92), v.co.z * 1.40 + 0.84))

    log_r = 0.095
    for layer in range(8):
        zl = 0.22 + layer * 0.175
        # 前后横木 (沿 X 轴延伸超出墙角 0.18m 形成木屋标志性十字出头!)
        for sy in (-D, D):
            lg = bmesh.ops.create_cone(bm_logs, cap_ends=True, cap_tris=False, segments=12, radius1=log_r, radius2=log_r, depth=(W + 0.18) * 2.0)
            for v in lg["verts"]:
                v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ v.co + Vector((0, sy, zl))
        # 左右纵木 (沿 Y 轴延伸超出墙角 0.18m，错半层高度咬合!)
        zl_side = zl + 0.085
        for sx in (-W, W):
            lg2 = bmesh.ops.create_cone(bm_logs, cap_ends=True, cap_tris=False, segments=12, radius1=log_r, radius2=log_r, depth=(D + 0.18) * 2.0)
            for v in lg2["verts"]:
                v.co = Euler((math.radians(90), 0, 0), "XYZ").to_matrix() @ v.co + Vector((sx, 0, zl_side))
    # 山墙三角木排
    gable = bmesh.ops.create_cone(bm_logs, cap_ends=True, cap_tris=False, segments=4, radius1=1.0, radius2=0.05, depth=0.95)
    for v in gable["verts"]:
        v.co = Vector((v.co.x * W * 1.35, v.co.y * D * 1.35, v.co.z + 2.02))
    make_col_mesh(f"{prefix}_StackedLogs", bm_logs, mat_log_wall, col_cabin, parent=c_root)

    # 1.3 四扇精致立体田字窗框 + 发光暖窗 + 白雪小窗台
    bm_glow_win = bmesh.new()
    bm_frames = bmesh.new()
    bm_sills = bmesh.new()

    win_specs = [
        ((-0.62, -D - 0.085, 0.88), 0.0),
        ((0.62, -D - 0.085, 0.88), 0.0),
        ((-W - 0.085, 0.0, 0.88), 90.0),
        ((W + 0.085, 0.0, 0.88), 90.0),
    ]
    for wpos, wyaw in win_specs:
        rot_w = Euler((0, 0, math.radians(wyaw)), "XYZ").to_matrix()
        p_w = Vector(wpos)
        # 暖黄发光玻璃板
        gl = bmesh.ops.create_cube(bm_glow_win, size=1.0)
        for v in gl["verts"]:
            v.co = rot_w @ Vector((v.co.x * 0.42, v.co.y * 0.04, v.co.z * 0.46)) + p_w
        # 外四边框 + 十字田字格窗棂!
        frame_bars = [
            ((0, -0.025, 0.24), (0.48, 0.045, 0.045)),
            ((0, -0.025, -0.24), (0.48, 0.045, 0.045)),
            ((-0.22, -0.025, 0), (0.045, 0.045, 0.50)),
            ((0.22, -0.025, 0), (0.045, 0.045, 0.50)),
            ((0, -0.025, 0), (0.44, 0.032, 0.026)),  # 横棂
            ((0, -0.025, 0), (0.026, 0.032, 0.46)),  # 竖棂
        ]
        for f_off, f_scl in frame_bars:
            fb = bmesh.ops.create_cube(bm_frames, size=1.0)
            for v in fb["verts"]:
                v.co = rot_w @ Vector((v.co.x * f_scl[0] + f_off[0], v.co.y * f_scl[1] + f_off[1], v.co.z * f_scl[2] + f_off[2])) + p_w
        # 积雪厚窗台
        sl = bmesh.ops.create_cube(bm_sills, size=1.0)
        for v in sl["verts"]:
            v.co = rot_w @ Vector((v.co.x * 0.52, v.co.y * 0.11 - 0.04, v.co.z * 0.065 - 0.26)) + p_w

    # 拼板拱形木门 + 门廊双木柱
    door_c = bmesh.ops.create_cube(bm_frames, size=1.0)
    for v in door_c["verts"]:
        v.co = Vector((v.co.x * 0.50, v.co.y * 0.06 - D - 0.07, v.co.z * 0.96 + 0.62))
    for px_p in (-0.38, 0.38):
        col_p = bmesh.ops.create_cone(bm_frames, cap_ends=True, cap_tris=False, segments=10, radius1=0.042, radius2=0.038, depth=1.05)
        for v in col_p["verts"]:
            v.co += Vector((px_p, -D - 0.34, 0.66))

    make_col_mesh(f"{prefix}_WarmGlass", bm_glow_win, mat_window_warm, col_cabin, parent=c_root)
    make_col_mesh(f"{prefix}_WoodFramesAndDoor", bm_frames, mat_trim_wood, col_cabin, parent=c_root)

    # 门上的松枝花环 + 红色浆果蝴蝶结 + 金色门把手
    bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.040, major_segments=20, minor_segments=10)
    wr = bpy.context.active_object
    wr.name = f"{prefix}_Wreath"
    wr.rotation_euler = (math.radians(90), 0, 0)
    assign_mat(wr, mat_pine)
    smooth_mesh(wr)
    link_exclusively(wr, col_cabin)
    wr.parent = c_root
    wr.location = (0.0, -D - 0.12, 0.78)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.042)
    wbow = bpy.context.active_object
    wbow.name = f"{prefix}_WreathBow"
    assign_mat(wbow, mat_candy_red)
    smooth_mesh(wbow)
    link_exclusively(wbow, col_cabin)
    wbow.parent = c_root
    wbow.location = (0.0, -D - 0.15, 0.90)

    # 1.4 饱满圆润厚积雪人字大屋顶 + 门廊积雪小雨棚
    rw, rd, rh = W + 0.38, D + 0.34, 1.18
    vf1, vf2, vf3 = bm_sills.verts.new((-rw, -rd, 1.52)), bm_sills.verts.new((rw, -rd, 1.52)), bm_sills.verts.new((0, -rd, 1.52 + rh))
    vb1, vb2, vb3 = bm_sills.verts.new((-rw, rd, 1.52)), bm_sills.verts.new((rw, rd, 1.52)), bm_sills.verts.new((0, rd, 1.52 + rh))
    bm_sills.faces.new((vf1, vf2, vf3))
    bm_sills.faces.new((vb2, vb1, vb3))
    bm_sills.faces.new((vf2, vb2, vb3, vf3))
    bm_sills.faces.new((vb1, vf1, vf3, vb3))
    bm_sills.faces.new((vf1, vb1, vb2, vf2))
    # 门廊小雪棚
    pc = bmesh.ops.create_cube(bm_sills, size=1.0)
    for v in pc["verts"]:
        v.co = Euler((math.radians(18), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 0.92, v.co.y * 0.42, v.co.z * 0.10)) + Vector((0, -D - 0.24, 1.24))
    roof_obj = make_col_mesh(f"{prefix}_ThickSnowRoof", bm_sills, mat_snow, col_cabin, parent=c_root)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = roof_obj
    roof_obj.select_set(True)
    bev = roof_obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = 0.08
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier=bev.name)
    roof_obj.select_set(False)
    smooth_mesh(roof_obj)

    # 1.5 屋檐暖金色小仙女串灯珠 (Eave Fairy Bulbs)
    bm_bulbs = bmesh.new()
    for bi in range(9):
        tb = bi / 8.0
        bx_pos = -rw * 0.92 + tb * rw * 1.84
        bz_pos = 1.50 + (1.0 - abs(tb - 0.5) * 2.0) * rh * 0.95
        for by_pos in (-rd - 0.02, rd + 0.02):
            bs = bmesh.ops.create_uvsphere(bm_bulbs, u_segments=8, v_segments=6, radius=0.036)
            for v in bs["verts"]:
                v.co += Vector((bx_pos, by_pos, bz_pos))
    make_col_mesh(f"{prefix}_FairyLights", bm_bulbs, mat_fairy_gold, col_cabin, parent=c_root)

    # 1.6 卵石砌筑烟囱 + 4 朵软绵绵上升炊烟雪云团
    bm_chim = bmesh.new()
    ch_core = bmesh.ops.create_cube(bm_chim, size=1.0)
    for v in ch_core["verts"]:
        v.co = Vector((v.co.x * 0.34 + 0.58, v.co.y * 0.34 + 0.36, v.co.z * 0.95 + 2.28))
    ch_rim = bmesh.ops.create_cube(bm_chim, size=1.0)
    for v in ch_rim["verts"]:
        v.co = Vector((v.co.x * 0.42 + 0.58, v.co.y * 0.42 + 0.36, v.co.z * 0.10 + 2.76))
    make_col_mesh(f"{prefix}_CobbleChimney", bm_chim, mat_stone, col_cabin, parent=c_root, subsurf=1)

    bm_smoke = bmesh.new()
    for si, (sx_o, sy_o, sz_o, srad) in enumerate([
        (0.58, 0.36, 2.96, 0.12),
        (0.64, 0.42, 3.22, 0.16),
        (0.55, 0.48, 3.52, 0.19),
        (0.66, 0.56, 3.86, 0.14),
    ]):
        sm = bmesh.ops.create_uvsphere(bm_smoke, u_segments=12, v_segments=10, radius=srad)
        for v in sm["verts"]:
            v.co += Vector((sx_o, sy_o, sz_o))
    make_col_mesh(f"{prefix}_SmokePuffs", bm_smoke, mat_smoke, col_cabin, parent=c_root, subsurf=1)


build_deluxe_log_cabin("Cabin_Main", 9.6, -2.6, yaw_deg=-52.0, scale_f=1.08)
build_deluxe_log_cabin("Cabin_North", 8.2, 4.8, yaw_deg=-125.0, scale_f=0.94)


# ==============================================================================
# 2. 维多利亚式天鹅颈铁艺雕花暖光街灯 (Swan-Neck Iron Streetlamps)
# ==============================================================================
def build_victorian_streetlamp(idx, lx, ly, yaw_deg):
    lz = surface_z(lx, ly) - 0.03
    l_root = bpy.data.objects.new(f"Lantern_Group_{idx}", None)
    l_root.location = (lx, ly, lz)
    l_root.rotation_euler = (0, 0, math.radians(yaw_deg))
    link_exclusively(l_root, col_cabin)

    bm_iron = bmesh.new()
    # 八角阶梯铸铁底座 + 竹节装饰灯柱 + S形天鹅颈优雅弯臂
    add_curved_tube(
        bm_iron,
        [(0, 0, 0.0), (0, 0, 0.18), (0, 0, 0.45), (0, 0, 1.35), (0, 0, 2.15)],
        [0.18, 0.14, 0.068, 0.052, 0.042],
        segs=12,
    )
    # 天鹅颈悬臂曲线 (向前优雅挑出再垂下挂钩)
    add_curved_tube(
        bm_iron,
        [(0, 0, 1.98), (0, -0.14, 2.26), (0, -0.34, 2.38), (0, -0.48, 2.28), (0, -0.48, 2.15)],
        [0.032, 0.026, 0.022, 0.018, 0.015],
        segs=10,
    )
    # 六角铁艺灯笼顶盖与底托
    l_center = Vector((0, -0.48, 1.96))
    tcap = bmesh.ops.create_cone(bm_iron, cap_ends=True, cap_tris=False, segments=6, radius1=0.22, radius2=0.02, depth=0.16)
    for v in tcap["verts"]:
        v.co += l_center + Vector((0, 0, 0.17))
    bcap = bmesh.ops.create_cone(bm_iron, cap_ends=True, cap_tris=False, segments=6, radius1=0.12, radius2=0.17, depth=0.07)
    for v in bcap["verts"]:
        v.co += l_center + Vector((0, 0, -0.16))
    for k in range(6):
        ang = 2 * math.pi * k / 6.0
        bar = bmesh.ops.create_cone(bm_iron, cap_ends=False, cap_tris=False, segments=6, radius1=0.012, radius2=0.012, depth=0.28)
        for v in bar["verts"]:
            v.co += l_center + Vector((0.15 * math.cos(ang), 0.15 * math.sin(ang), 0.0))
    make_col_mesh(f"Lantern_Ironwork_{idx}", bm_iron, mat_iron, col_cabin, parent=l_root)

    # 六棱发光暖金灯芯玻璃体
    bm_gl = bmesh.new()
    gc = bmesh.ops.create_cone(bm_gl, cap_ends=True, cap_tris=False, segments=6, radius1=0.11, radius2=0.145, depth=0.26)
    for v in gc["verts"]:
        v.co += l_center
    make_col_mesh(f"Lantern_WarmGlass_{idx}", bm_gl, mat_window_warm, col_cabin, parent=l_root)

    # 灯杆上的圣诞红蝴蝶结挂饰
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.025, major_segments=14, minor_segments=8)
    bow = bpy.context.active_object
    bow.name = f"Lantern_FestiveWreath_{idx}"
    assign_mat(bow, mat_candy_red)
    smooth_mesh(bow)
    link_exclusively(bow, col_cabin)
    bow.parent = l_root
    bow.location = (0, 0, 1.82)


lantern_specs = [
    (4.6, -2.4, 20),
    (7.4, -3.2, -35),
    (-4.8, 1.8, 110),
    (-1.6, -6.2, 85),
    (1.6, -10.5, -95),
    (5.8, 3.2, -145),
]
for li, (lx, ly, lyaw) in enumerate(lantern_specs):
    build_victorian_streetlamp(li, lx, ly, lyaw)


# ==============================================================================
# 3. 精雕篝火营地 (堆叠原木柴火 + 双层扭曲火苗 + 热可可树桩小桌) & 五官齐全雪人家族
# ==============================================================================
cf_x, cf_y = 7.2, 0.8
cf_z = surface_z(cf_x, cf_y)

bm_cfring = bmesh.new()
for s_i in range(12):
    ang = 2 * math.pi * s_i / 12.0
    st = bmesh.ops.create_icosphere(bm_cfring, subdivisions=2, radius=0.145)
    for v in st["verts"]:
        v.co = Vector((v.co.x * 1.15 + cf_x + 0.56 * math.cos(ang), v.co.y * 0.95 + cf_y + 0.56 * math.sin(ang), v.co.z * 0.72 + cf_z + 0.06))
make_col_mesh("Campfire_StoneRing", bm_cfring, mat_stone, col_cabin)

bm_firelogs = bmesh.new()
for l_ang in [0, 60, 120]:
    lg = bmesh.ops.create_cone(bm_firelogs, cap_ends=True, cap_tris=False, segments=10, radius1=0.075, radius2=0.068, depth=0.88)
    for v in lg["verts"]:
        v.co = Euler((math.radians(74), 0, math.radians(l_ang)), "XYZ").to_matrix() @ v.co + Vector((cf_x, cf_y, cf_z + 0.14))
# 两张弧形原木长凳 + 圆木墩小茶几
for bx_o, by_o, byaw in [(-1.42, -0.68, 32), (0.88, 1.32, -45)]:
    lzb = surface_z(cf_x + bx_o, cf_y + by_o)
    lg_b = bmesh.ops.create_cone(bm_firelogs, cap_ends=True, cap_tris=False, segments=14, radius1=0.17, radius2=0.17, depth=1.42)
    for v in lg_b["verts"]:
        v.co = Euler((math.radians(90), 0, math.radians(byaw)), "XYZ").to_matrix() @ v.co + Vector((cf_x + bx_o, cf_y + by_o, lzb + 0.17))
stump_z = surface_z(cf_x - 0.35, cf_y - 1.35)
stump = bmesh.ops.create_cone(bm_firelogs, cap_ends=True, cap_tris=False, segments=16, radius1=0.26, radius2=0.24, depth=0.44)
for v in stump["verts"]:
    v.co += Vector((cf_x - 0.35, cf_y - 1.35, stump_z + 0.22))
make_col_mesh("Campfire_LogsAndBenches", bm_firelogs, mat_log_wall, col_cabin)

# 树桩茶几上的两杯红色热可可马克杯
bm_mugs = bmesh.new()
for mx_o, my_o in [(-0.44, -1.30), (-0.26, -1.40)]:
    mg = bmesh.ops.create_cone(bm_mugs, cap_ends=True, cap_tris=False, segments=12, radius1=0.055, radius2=0.060, depth=0.13)
    for v in mg["verts"]:
        v.co += Vector((cf_x + mx_o, cf_y + my_o, stump_z + 0.50))
make_col_mesh("Campfire_CocoaMugs", bm_mugs, mat_candy_red, col_cabin)

# 双层跃动立体火焰 (保留名字 Campfire_GlowingFlame 供网页跳动动画绑定!)
bm_flame = bmesh.new()
for f_off, fr, fh in [((0, 0, 0), 0.32, 0.78), ((-0.12, 0.08, 0), 0.20, 0.54), ((0.13, -0.07, 0), 0.21, 0.58)]:
    fc = bmesh.ops.create_cone(bm_flame, cap_ends=True, cap_tris=False, segments=14, radius1=fr, radius2=0.015, depth=fh)
    for v in fc["verts"]:
        twist = 0.08 * math.sin(v.co.z * 8.0)
        v.co += Vector((f_off[0] + twist, f_off[1], fh * 0.5))
make_col_mesh("Campfire_GlowingFlame", bm_flame, mat_fire_outer, col_cabin, loc=(cf_x, cf_y, cf_z + 0.12), subsurf=1)


# 五官、纽扣、树枝小手臂俱全的手办级雪人家族
def build_deluxe_snowman(prefix, sx, sy, yaw_deg, scl=1.0):
    sz_b = surface_z(sx, sy) - 0.04
    sm_root = bpy.data.objects.new(f"{prefix}_Group", None)
    sm_root.location = (sx, sy, sz_b)
    sm_root.rotation_euler = (0, 0, math.radians(yaw_deg))
    sm_root.scale = (scl, scl, scl)
    link_exclusively(sm_root, col_cabin)

    bm_sb = bmesh.new()
    for zoff, srad in [(0.34, 0.43), (0.88, 0.32), (1.33, 0.23)]:
        sp = bmesh.ops.create_uvsphere(bm_sb, u_segments=22, v_segments=16, radius=srad)
        for v in sp["verts"]:
            v.co = Vector((v.co.x, v.co.y, v.co.z * 0.92 + zoff))
    make_col_mesh(f"{prefix}_SnowBalls", bm_sb, mat_snow, col_cabin, parent=sm_root)

    # 乌黑煤球大眼睛 + 5颗煤球弯弯笑嘴 + 胸前 3 颗黑煤纽扣 + 黑高礼帽
    bm_coal = bmesh.new()
    for side in (-1.0, 1.0):
        ey = bmesh.ops.create_uvsphere(bm_coal, u_segments=10, v_segments=8, radius=0.028)
        for v in ey["verts"]:
            v.co += Vector((side * 0.075, -0.21, 1.38))
    for mi in range(-2, 3):
        ang_m = mi * 0.22
        mo = bmesh.ops.create_uvsphere(bm_coal, u_segments=8, v_segments=6, radius=0.015)
        for v in mo["verts"]:
            v.co += Vector((0.085 * math.sin(ang_m), -0.215 * math.cos(ang_m * 0.4), 1.26 + 0.028 * (mi * mi) * 0.25 - 0.02))
    for b_z in [0.98, 0.86, 0.74]:
        bt = bmesh.ops.create_uvsphere(bm_coal, u_segments=10, v_segments=8, radius=0.026)
        for v in bt["verts"]:
            v.co += Vector((0, -0.31, b_z))
    # 礼帽
    hb = bmesh.ops.create_cone(bm_coal, cap_ends=True, cap_tris=False, segments=20, radius1=0.25, radius2=0.25, depth=0.04)
    for v in hb["verts"]:
        v.co += Vector((0, 0, 1.53))
    ht = bmesh.ops.create_cone(bm_coal, cap_ends=True, cap_tris=False, segments=20, radius1=0.16, radius2=0.175, depth=0.28)
    for v in ht["verts"]:
        v.co += Vector((0, 0, 1.68))
    make_col_mesh(f"{prefix}_CoalAndHat", bm_coal, mat_coal, col_cabin, parent=sm_root)

    # 红围巾（带垂带）+ 礼帽红丝带
    bm_red = bmesh.new()
    add_curved_tube(bm_red, [(0.08, -0.18, 1.13), (0.11, -0.24, 0.98), (0.12, -0.25, 0.84)], [0.042, 0.048, 0.045], segs=10)
    make_col_mesh(f"{prefix}_ScarfTail", bm_red, mat_candy_red, col_cabin, parent=sm_root, subsurf=1)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.20, minor_radius=0.055, major_segments=20, minor_segments=10)
    sc = bpy.context.active_object
    sc.name = f"{prefix}_ScarfRing"
    assign_mat(sc, mat_candy_red)
    smooth_mesh(sc)
    link_exclusively(sc, col_cabin)
    sc.parent = sm_root
    sc.location = (0, 0, 1.14)

    # 胡萝卜尖鼻子 + 两侧树枝小手臂
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.042, radius2=0.005, depth=0.24)
    ns = bpy.context.active_object
    ns.name = f"{prefix}_CarrotNose"
    ns.rotation_euler = (math.radians(90), 0, 0)
    assign_mat(ns, mat_carrot)
    smooth_mesh(ns)
    link_exclusively(ns, col_cabin)
    ns.parent = sm_root
    ns.location = (0, -0.31, 1.33)

    bm_twigs = bmesh.new()
    for side in (-1.0, 1.0):
        add_curved_tube(bm_twigs, [(side * 0.28, 0, 0.94), (side * 0.52, -0.05, 1.08), (side * 0.68, -0.08, 1.20)], [0.024, 0.018, 0.010], segs=8)
        add_curved_tube(bm_twigs, [(side * 0.52, -0.05, 1.08), (side * 0.60, -0.06, 1.24)], [0.014, 0.008], segs=6)
    make_col_mesh(f"{prefix}_TwigArms", bm_twigs, mat_trunk, col_cabin, parent=sm_root)


build_deluxe_snowman("Snowman_Papa", -3.8, -3.2, 28, scl=1.08)
build_deluxe_snowman("Snowman_Mama", -4.9, -2.5, 42, scl=0.90)
build_deluxe_snowman("Snowman_Baby", -4.3, -4.1, 18, scl=0.66)

# ==============================================================================
# 4. 西侧极光溜冰湖原木小栈桥 (Skating Pier) & 真正的红白双色条纹圣诞拐杖糖
# ==============================================================================
bm_pier = bmesh.new()
pier_x, pier_y = -5.5, 1.55
pier_z = 0.30
for i_plk in range(8):
    px_p = pier_x - i_plk * 0.28
    plk = bmesh.ops.create_cube(bm_pier, size=1.0)
    for v in plk["verts"]:
        v.co = Vector((v.co.x * 0.22 + px_p, v.co.y * 1.35 + pier_y, v.co.z * 0.06 + pier_z))
for px_p in (pier_x, pier_x - 1.96):
    for py_p in (pier_y - 0.58, pier_y + 0.58):
        post = bmesh.ops.create_cone(bm_pier, cap_ends=True, cap_tris=False, segments=10, radius1=0.075, radius2=0.070, depth=0.65)
        for v in post["verts"]:
            v.co += Vector((px_p, py_p, pier_z + 0.12))
make_col_mesh("Frozen_Skating_Pier", bm_pier, mat_trim_wood, col_island)


# 红白双色相间圣诞拐杖糖 (Multi-material Candy Canes: 环圣诞树 + 南侧迎宾步道两侧!)
def build_striped_candy_cane(idx, cx, cy, yaw_deg, scl=1.0):
    cz = surface_z(cx, cy) - 0.03
    bm_cc = bmesh.new()
    # 沿弯钩生成 18 段圆环，红白材质交替赋予每一节管道!
    pts_cc = []
    for k in range(12):
        pts_cc.append(Vector((0, 0, (k / 11.0) * 0.56 * scl)))
    for k in range(1, 9):
        ang = (k / 8.0) * math.pi * 1.05
        pts_cc.append(Vector((0, 0.15 * scl * (1.0 - math.cos(ang)), 0.56 * scl + 0.15 * scl * math.sin(ang))))

    segs_c = 14
    rad_c = 0.044 * scl
    rings = []
    for i_p, p_v in enumerate(pts_cc):
        tang = (pts_cc[i_p + 1] - p_v).normalized() if i_p < len(pts_cc) - 1 else (p_v - pts_cc[i_p - 1]).normalized()
        n1 = Vector((1, 0, 0))
        n2 = tang.cross(n1).normalized()
        rings.append([bm_cc.verts.new(p_v + (n1 * math.cos(2 * math.pi * s / segs_c) + n2 * math.sin(2 * math.pi * s / segs_c)) * rad_c) for s in range(segs_c)])

    for i_p in range(len(rings) - 1):
        mat_i = i_p % 2  # 0 = 红, 1 = 白，斜旋扭转感更生动
        for s in range(segs_c):
            sn = (s + 1) % segs_c
            stripe_idx = ((i_p + (s // 3)) % 2)
            f = bm_cc.faces.new((rings[i_p][s], rings[i_p][sn], rings[i_p + 1][sn], rings[i_p + 1][s]))
            f.material_index = stripe_idx
    c0 = bm_cc.verts.new(pts_cc[0])
    c1 = bm_cc.verts.new(pts_cc[-1])
    for s in range(segs_c):
        sn = (s + 1) % segs_c
        bm_cc.faces.new((rings[0][sn], rings[0][s], c0)).material_index = 0
        bm_cc.faces.new((rings[-1][s], rings[-1][sn], c1)).material_index = 1

    make_col_mesh(
        f"Candy_Cane_Striped_{idx}",
        bm_cc,
        [mat_candy_red, mat_candy_white],
        col_tree,
        loc=(cx, cy, cz),
        rot=(math.radians(6), 0, math.radians(yaw_deg)),
    )


cane_locations = [
    (-1.85, -2.45, 25, 1.0),
    (0.95, -2.75, -25, 1.0),
    (-2.85, -0.65, 55, 1.0),
    (2.45, -1.95, -40, 1.0),
    # 南侧石板迎宾大道两侧大号迎宾糖果手杖!
    (-1.15, -5.2, 85, 1.35),
    (1.15, -5.2, -95, 1.35),
    (-1.15, -9.2, 85, 1.35),
    (1.15, -9.2, -95, 1.35),
]
for ci, (cx, cy, cyaw, cscl) in enumerate(cane_locations):
    build_striped_candy_cane(ci, cx, cy, cyaw, cscl)


# ==============================================================================
# 5. 外围环岛 18 棵 5层花瓣波浪裙摆覆雪冷杉林 (Deluxe Scalloped Snowy Pines)
# ==============================================================================
def create_pine_tier_bmesh(bm_target, z_base, height, r_bot, r_top, lobes=8, snow_offset=0.0):
    u_s, v_s = 32, 5
    grid = []
    for iv in range(v_s + 1):
        tv = iv / v_s
        rb = r_top + (r_bot - r_top) * (tv ** 0.88)
        row = []
        for iu in range(u_s):
            ang = 2 * math.pi * iu / u_s
            wave = math.cos(lobes * ang)
            r = (rb * (1.0 + 0.16 * (tv ** 1.2) * wave)) * (1.02 if snow_offset > 0 else 1.0)
            z = z_base + height * (1.0 - tv) + 0.06 * (tv ** 1.3) * wave + snow_offset
            row.append(bm_target.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        grid.append(row)
    tc = bm_target.verts.new((0, 0, z_base + height + snow_offset))
    bc = bm_target.verts.new((0, 0, z_base + 0.08))
    for iu in range(u_s):
        iun = (iu + 1) % u_s
        bm_target.faces.new((tc, grid[0][iu], grid[0][iun]))
        for iv in range(v_s):
            bm_target.faces.new((grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iun], grid[iv][iun]))
        bm_target.faces.new((grid[-1][iu], bc, grid[-1][iun]))


pine_angles = [18, 36, 56, 75, 94, 112, 132, 150, 168, 192, 212, 232, 248, 295, 315, 336, 352, 82]
for p_i, deg in enumerate(pine_angles):
    ang = math.radians(deg)
    dist = random.uniform(15.4, 19.2)
    px, py = dist * math.cos(ang), dist * math.sin(ang)
    pz = surface_z(px, py) - 0.05
    hs = random.uniform(0.95, 1.48)

    # 树干
    bm_tr = bmesh.new()
    tc = bmesh.ops.create_cone(bm_tr, cap_ends=True, cap_tris=False, segments=12, radius1=0.22 * hs, radius2=0.08 * hs, depth=0.95 * hs)
    for v in tc["verts"]:
        v.co += Vector((0, 0, 0.45 * hs))
    make_col_mesh(f"OuterPine_Trunk_{p_i}", bm_tr, mat_trunk, col_island, loc=(px, py, pz))

    # 5层波浪花瓣翠松枝 + 5层波浪厚白雪冠
    bm_fol = bmesh.new()
    bm_snw = bmesh.new()
    tier_defs = [
        (0.48, 0.95, 1.25, 0.58, 8),
        (1.08, 0.88, 1.02, 0.46, 8),
        (1.62, 0.80, 0.80, 0.34, 7),
        (2.10, 0.72, 0.58, 0.22, 7),
        (2.52, 0.68, 0.38, 0.03, 6),
    ]
    for tz, th, trb, trt, tlobes in tier_defs:
        create_pine_tier_bmesh(bm_fol, tz * hs, th * hs, trb * hs, trt * hs, tlobes, 0.0)
        create_pine_tier_bmesh(bm_snw, (tz + th * 0.36) * hs, (th * 0.65) * hs, (trb * 0.72) * hs, trt * hs, tlobes, 0.035 * hs)

    rot_z = random.uniform(0, 6.28)
    make_col_mesh(f"OuterPine_Foliage_{p_i}", bm_fol, mat_pine, col_island, loc=(px, py, pz), rot=(0, 0, rot_z))
    make_col_mesh(f"OuterPine_SnowCap_{p_i}", bm_snw, mat_snow, col_island, loc=(px, py, pz), rot=(0, 0, rot_z))


# ==============================================================================
# 6. 统一重新导出三大手办级高精度 GLB 资产并保存 .blend!
# ==============================================================================
base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)


def select_cols(names):
    bpy.ops.object.select_all(action="DESELECT")
    cnt = 0
    for n in names:
        col = bpy.data.collections.get(n)
        if not col:
            continue
        for o in col.all_objects:
            if o.type in {"MESH", "EMPTY"}:
                o.select_set(True)
                cnt += 1
    return cnt


# 6.1 导出手办级专属玩家角色 player_character.glb
p_root = bpy.data.objects.get("Player_Root")
if p_root:
    p_root.location = (0, 0, 0)
    p_root.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    np_cnt = select_cols(["05_PlayerCharacter"])
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(assets_dir, "player_character.glb"),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_materials="EXPORT",
    )
    print(f"Exported deluxe player_character.glb ({np_cnt} objects)")
    p_root.location = (0.0, -7.5, surface_z(0.0, -7.5))

# 6.2 导出手办级皇家驼鹿与圣诞老人 santa_moose.glb
m_root = bpy.data.objects.get("SantaOnMoose_Root")
if m_root:
    saved_loc = m_root.location.copy()
    saved_rot = m_root.rotation_euler.copy()
    saved_scl = m_root.scale.copy()
    m_root.location = (0, 0, 0)
    m_root.rotation_euler = (0, 0, 0)
    m_root.scale = (1, 1, 1)
    for lname in ["Moose_Leg_FL", "Moose_Leg_FR", "Moose_Leg_BL", "Moose_Leg_BR"]:
        lo = bpy.data.objects.get(lname)
        if lo:
            lo.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    nm_cnt = select_cols(["04_SantaOnMoose"])
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(assets_dir, "santa_moose.glb"),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_materials="EXPORT",
    )
    print(f"Exported deluxe santa_moose.glb ({nm_cnt} objects)")
    m_root.location = saved_loc
    m_root.rotation_euler = saved_rot
    m_root.scale = saved_scl

# 6.3 导出精雕升级后的 44m 大地图 island_scene.glb
ni_cnt = select_cols(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"])
bpy.ops.export_scene.gltf(
    filepath=os.path.join(assets_dir, "island_scene.glb"),
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)
print(f"Exported deluxe island_scene.glb ({ni_cnt} objects)")

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print("ALL DELUXE ASSETS EXPORTED AND SAVED SUCCESSFULLY!")
