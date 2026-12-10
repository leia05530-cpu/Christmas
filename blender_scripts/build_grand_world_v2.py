"""
构建 280m × 280m 无悬空极北连绵雪原大世界 (build_grand_world_v2.py)：
1. 彻底取消悬空浮岛底座，打造半径 145m (直径 290m) 的广阔雪原盆地 + 四周环抱式起伏雪山山脉 (消除一切悬空感!)
2. 开阔疏朗的大广场与 3.6m 宽圆石迎宾大道（半径 28m 内绝不乱塞树木，空间豁然开朗！）
3. 10 个围绕 22m 巨型圣诞树欢快庆祝的雪人伙伴 (PartySnowman_0..9，高 1.55~1.85m，戴圣诞帽/礼帽、举庆典小彩旗与摇铃!)
4. 3 栋 100% 正常真实人类比例的北欧圆木大雪屋 (宽 8.6m × 深 7.2m × 屋脊高 6.8m，门高 2.4m!) + 大型篝火广场 + 真实比例圣诞市集木亭 + 22m 大溜冰湖
5. 近林带 52 棵 13m ~ 20m 高的参天覆雪巨杉，并额外导出单棵高精参天巨杉母树 tall_pine_unit.glb 供 Three.js GPU InstancedMesh 铺满远景 600+ 棵参天林海!
"""
import bpy
import bmesh
import math
import json
import os
import random
from mathutils import Vector, Euler

random.seed(20261231)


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


def make_col_mesh(name, bm, mat, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0, do_smooth=True):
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
    if isinstance(mat, list):
        o.data.materials.clear()
        for mt in mat:
            o.data.materials.append(mt)
    else:
        if o.data.materials:
            o.data.materials[0] = mat
        else:
            o.data.materials.append(mat)
    return o


col_island = get_or_create_collection("01_FloatingSnowIsland")
col_tree = get_or_create_collection("02_AuroraChristmasTree")
col_cabin = get_or_create_collection("03_NordicCabinArea")

# 清理旧版浮空岛与小建筑物体
for o in list(col_island.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for o in list(col_cabin.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# 材质集
mat_snow = make_mat("Mat_Snow_Pure", (0.92, 0.96, 1.0), roughness=0.46, coat=0.22)
mat_stone = make_mat("Mat_Path_Stone", (0.28, 0.32, 0.40), roughness=0.64, metallic=0.08)
mat_pond_ice = make_mat("Mat_Skating_MirrorIce", (0.50, 0.86, 0.98), roughness=0.04, metallic=0.28, emit_color=(0.10, 0.55, 0.85), emit_strength=0.32, coat=0.95)
mat_log_wall = make_mat("Mat_Cabin_RoundLogs", (0.29, 0.145, 0.068), roughness=0.66)
mat_trim_wood = make_mat("Mat_Cabin_CedarTrim", (0.45, 0.25, 0.11), roughness=0.55)
mat_window_warm = make_mat("Mat_Cabin_WarmWindow", (1.0, 0.82, 0.36), roughness=0.10, emit_color=(1.0, 0.70, 0.22), emit_strength=5.2)
mat_fairy_gold = make_mat("Mat_Eave_FairyBulb", (1.0, 0.86, 0.42), roughness=0.12, emit_color=(1.0, 0.78, 0.28), emit_strength=4.2)
mat_smoke = make_mat("Mat_Chimney_PuffSmoke", (0.93, 0.96, 1.0), roughness=0.85)
mat_iron = make_mat("Mat_Dark_Iron", (0.08, 0.09, 0.12), roughness=0.35, metallic=0.85)
mat_fir_deep = make_mat("Mat_Forest_GiantFir", (0.016, 0.14, 0.095), roughness=0.56, coat=0.15)
mat_spruce_rich = make_mat("Mat_Forest_GiantSpruce", (0.022, 0.16, 0.085), roughness=0.58, coat=0.15)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.16, 0.082, 0.042), roughness=0.82)
mat_red = make_mat("Mat_Candy_GlossRed", (0.86, 0.05, 0.10), roughness=0.20, coat=0.6)
mat_white = make_mat("Mat_Candy_GlossWhite", (0.98, 0.98, 1.0), roughness=0.20, coat=0.6)
mat_emerald = make_mat("Mat_Festive_Emerald", (0.05, 0.46, 0.22), roughness=0.35)
mat_gold = make_mat("Mat_Royal_BrightGold", (0.99, 0.80, 0.24), roughness=0.16, metallic=0.92, emit_color=(1.0, 0.78, 0.22), emit_strength=1.2)
mat_carrot = make_mat("Mat_Carrot_Orange", (0.96, 0.38, 0.06), roughness=0.42)
mat_coal = make_mat("Mat_Snowman_Coal", (0.03, 0.03, 0.04), roughness=0.25, coat=0.5)
mat_fire = make_mat("Mat_Campfire_Flame", (1.0, 0.46, 0.06), roughness=0.15, emit_color=(1.0, 0.42, 0.05), emit_strength=6.5)

POND_CENTER = Vector((-30.0, 8.0))
POND_RADIUS = 11.2  # 直径 22.4 米的大溜冰湖!


# ==============================================================================
# 1. 构建半径 145m (直径 290m) 的无悬空连绵雪原盆地与远景雪山山脊!
# ==============================================================================
def eval_terrain_height(x, y):
    r = math.hypot(x, y)
    # 中心半径 22m 庆典大广场保持平整舒适在 z ≈ 0.45m
    flat_plaza = 0.45
    # 中景柔和雪丘起伏 (r > 20m 后平滑显现)
    mid_blend = min(1.0, max(0.0, (r - 18.0) / 25.0))
    gentle_hills = (0.48 * math.sin(x * 0.065 + 0.3) * math.cos(y * 0.062 - 0.2) + 0.25 * math.sin(x * 0.13 - y * 0.11)) * mid_blend
    # 远景四周连绵环抱雪岭山坡 (r > 68m 后自然抬升至 18~34m 高，彻底阻断任何悬空地平线!)
    ridge_t = max(0.0, (r - 68.0) / 77.0)
    ang = math.atan2(y, x)
    mountain_peaks = 1.0 + 0.32 * math.sin(ang * 5.0 + 0.7) + 0.22 * math.cos(ang * 8.0 - 1.2)
    alpine_rise = (ridge_t ** 1.85) * 24.0 * mountain_peaks
    # 西侧大溜冰湖凹盆
    dp = math.hypot(x - POND_CENTER.x, y - POND_CENTER.y)
    pond_dip = -0.68 * math.exp(-((dp / (POND_RADIUS * 0.96)) ** 3.2))
    return flat_plaza + gentle_hills + alpine_rise + pond_dip


bm_ter = bmesh.new()
rings_n = 58
segs_n = 96
t_rings = []
center_v = bm_ter.verts.new((0.0, 0.0, eval_terrain_height(0.0, 0.0)))

for ir in range(1, rings_n + 1):
    # 内密外疏径向分布，保证广场与村落高精度，远山平滑延伸至 148m
    tr = ir / rings_n
    rad = (tr ** 1.38) * 148.0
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

snow_obj = make_col_mesh("Island_SnowCap", bm_ter, mat_snow, col_island)
bpy.context.view_layer.update()


def surface_z(x, y):
    hit, loc, _, _ = snow_obj.ray_cast(Vector((x, y, 45.0)), Vector((0.0, 0.0, -1.0)))
    if hit:
        return loc.z
    return eval_terrain_height(x, y)


# 1.2 西侧直径 22.4m 镜面极光大溜冰湖 + 宽敞原木栈桥
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=POND_RADIUS * 0.94, depth=0.10, location=(POND_CENTER.x, POND_CENTER.y, 0.22))
pond_obj = bpy.context.active_object
pond_obj.name = "Frozen_Skating_Pond"
pond_obj.data.materials.append(mat_pond_ice)
smooth_mesh(pond_obj)
link_exclusively(pond_obj, col_island)

bm_pier = bmesh.new()
for k in range(12):
    px_p = -17.2 - k * 0.45
    plk = bmesh.ops.create_cube(bm_pier, size=1.0)
    for v in plk["verts"]:
        v.co = Vector((v.co.x * 0.36 + px_p, v.co.y * 2.8 + POND_CENTER.y, v.co.z * 0.10 + 0.34))
make_col_mesh("Frozen_Skating_Pier", bm_pier, mat_trim_wood, col_island, do_smooth=False)

# 1.3 恢弘圆石庆典环道与四向宽阔石板大道 (宽 3.4m)
bm_path = bmesh.new()
# 环绕圣树栅栏外侧的礼仪圆环石砖 (r = 7.4m)
for k in range(36):
    ang = 2 * math.pi * k / 36.0
    sx, sy = 7.4 * math.cos(ang), 7.4 * math.sin(ang)
    st = bmesh.ops.create_cone(bm_path, cap_ends=True, cap_tris=False, segments=10, radius1=0.72, radius2=0.72, depth=0.08)
    for v in st["verts"]:
        v.co += Vector((sx, sy, surface_z(sx, sy) + 0.02))

road_lines = [
    # 南向主迎宾大道: (0, -8.2) -> (0, -45.0)
    [(0.4 * math.sin(t * 3.0), -8.2 - t * 36.0) for t in [i / 28.0 for i in range(29)]],
    # 东向童话大木屋村落大道: (8.2, -1.5) -> (34.0, -5.5)
    [(8.2 + t * 25.5, -1.5 - 3.8 * math.sin(t * 2.6)) for t in [i / 22.0 for i in range(23)]],
    # 西向大溜冰湖大道: (-8.2, 1.5) -> (-17.5, 8.0)
    [(-8.2 - t * 9.5, 1.5 + t * 6.5) for t in [i / 10.0 for i in range(11)]],
    # 村落内部连接北木屋支路: (26.0, -2.0) -> (31.0, 14.0)
    [(26.0 + t * 5.0, -2.0 + t * 16.0) for t in [i / 14.0 for i in range(15)]],
]
for r_pts in road_lines:
    for rx, ry in r_pts:
        for side_off in (-0.75, 0.75):
            ox = rx + side_off * 0.7 + random.uniform(-0.18, 0.18)
            oy = ry + random.uniform(-0.18, 0.18)
            st = bmesh.ops.create_cone(bm_path, cap_ends=True, cap_tris=False, segments=10, radius1=random.uniform(0.62, 0.85), radius2=0.75, depth=0.08)
            for v in st["verts"]:
                v.co = Vector((v.co.x * 1.15 + ox, v.co.y * 0.92 + oy, v.co.z + surface_z(ox, oy) + 0.02))
make_col_mesh("Island_StonePathways", bm_path, mat_stone, col_island)


# ==============================================================================
# 2. 3 栋 100% 正常真实人类比例的北欧圆木大雪屋 (宽 8.6m × 深 7.2m × 屋脊高 6.8m，门高 2.4m!)
# ==============================================================================
def build_realscale_grand_lodge(prefix, cx, cy, yaw_deg, scale_f=1.0):
    cz = surface_z(cx, cy) - 0.08
    c_root = bpy.data.objects.new(f"{prefix}_Group", None)
    c_root.location = (cx, cy, cz)
    c_root.rotation_euler = (0, 0, math.radians(yaw_deg))
    c_root.scale = (scale_f, scale_f, scale_f)
    link_exclusively(c_root, col_cabin)

    W, D = 4.3, 3.6      # 宽 8.6m, 深 7.2m!
    WALL_H = 3.85        # 檐口墙高 3.85m
    ROOF_H = 2.95        # 人字大屋顶高 2.95m (总屋脊高 6.8m!)

    # 2.1 石砌高地基与宽敞三级门廊石阶
    bm_base = bmesh.new()
    fd = bmesh.ops.create_cube(bm_base, size=1.0)
    for v in fd["verts"]:
        v.co = Vector((v.co.x * (W * 2.06), v.co.y * (D * 2.06), v.co.z * 0.42 + 0.21))
    for si, (sy_o, sw, sh) in enumerate([(-D - 0.45, 2.4, 0.36), (-D - 0.95, 2.7, 0.24), (-D - 1.45, 3.0, 0.12)]):
        st = bmesh.ops.create_cube(bm_base, size=1.0)
        for v in st["verts"]:
            v.co = Vector((v.co.x * sw, v.co.y * 0.52 + sy_o, v.co.z * sh + sh * 0.5))
    make_col_mesh(f"{prefix}_Foundation", bm_base, mat_stone, col_cabin, parent=c_root, do_smooth=False)

    # 2.2 12 层粗壮真实圆木交错叠墙 (每根圆木直径 0.36m，外露 0.48m 十字榫头!)
    bm_logs = bmesh.new()
    core = bmesh.ops.create_cube(bm_logs, size=1.0)
    for v in core["verts"]:
        v.co = Vector((v.co.x * (W * 1.94), v.co.y * (D * 1.94), v.co.z * WALL_H + 0.40 + WALL_H * 0.5))

    log_r = 0.185
    for layer in range(11):
        zl = 0.56 + layer * 0.32
        for sy in (-D, D):
            lg = bmesh.ops.create_cone(bm_logs, cap_ends=True, cap_tris=False, segments=12, radius1=log_r, radius2=log_r, depth=(W + 0.48) * 2.0)
            for v in lg["verts"]:
                v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ v.co + Vector((0, sy, zl))
        zl_s = zl + 0.16
        for sx in (-W, W):
            lg2 = bmesh.ops.create_cone(bm_logs, cap_ends=True, cap_tris=False, segments=12, radius1=log_r, radius2=log_r, depth=(D + 0.48) * 2.0)
            for v in lg2["verts"]:
                v.co = Euler((math.radians(90), 0, 0), "XYZ").to_matrix() @ v.co + Vector((sx, 0, zl_s))

    # 二层三角木山墙墙体
    vf1, vf2, vf3 = bm_logs.verts.new((-W, -D, 4.1)), bm_logs.verts.new((W, -D, 4.1)), bm_logs.verts.new((0, -D, 4.1 + ROOF_H * 0.92))
    vb1, vb2, vb3 = bm_logs.verts.new((-W, D, 4.1)), bm_logs.verts.new((W, D, 4.1)), bm_logs.verts.new((0, D, 4.1 + ROOF_H * 0.92))
    bm_logs.faces.new((vf1, vf2, vf3))
    bm_logs.faces.new((vb2, vb1, vb3))
    make_col_mesh(f"{prefix}_GrandLogs", bm_logs, mat_log_wall, col_cabin, parent=c_root)

    # 2.3 真实尺寸高门 (宽 1.35m × 高 2.45m!) + 一层 6 扇大暖窗 + 二层阁楼观景暖窗 + 门廊双粗木柱
    bm_win = bmesh.new()
    bm_trim = bmesh.new()
    bm_snow = bmesh.new()

    # 大门板
    dr = bmesh.ops.create_cube(bm_trim, size=1.0)
    for v in dr["verts"]:
        v.co = Vector((v.co.x * 1.38, v.co.y * 0.14 - D - 0.16, v.co.z * 2.45 + 0.42 + 1.225))
    # 门廊双立柱
    for px_c in (-1.15, 1.15):
        cl = bmesh.ops.create_cone(bm_trim, cap_ends=True, cap_tris=False, segments=12, radius1=0.12, radius2=0.11, depth=2.85)
        for v in cl["verts"]:
            v.co += Vector((px_c, -D - 1.15, 0.42 + 1.425))

    win_defs = [
        # 正面左右大窗 + 阁楼山墙窗
        ((-2.35, -D - 0.18, 2.05), 0.0, 1.35, 1.45),
        ((2.35, -D - 0.18, 2.05), 0.0, 1.35, 1.45),
        ((0.0, -D - 0.08, 5.15), 0.0, 1.15, 1.10),
        # 左右两侧各两扇大暖窗
        ((-W - 0.18, -1.45, 2.05), 90.0, 1.35, 1.45),
        ((-W - 0.18, 1.45, 2.05), 90.0, 1.35, 1.45),
        ((W + 0.18, -1.45, 2.05), 90.0, 1.35, 1.45),
        ((W + 0.18, 1.45, 2.05), 90.0, 1.35, 1.45),
    ]
    for wpos, wyaw, ww, wh in win_defs:
        rw_m = Euler((0, 0, math.radians(wyaw)), "XYZ").to_matrix()
        pw = Vector(wpos)
        gl = bmesh.ops.create_cube(bm_win, size=1.0)
        for v in gl["verts"]:
            v.co = rw_m @ Vector((v.co.x * ww, v.co.y * 0.08, v.co.z * wh)) + pw
        # 四周边框与田字窗格
        for fx, fz, sx, sz in [
            (0, wh * 0.52, ww * 1.14, 0.11), (0, -wh * 0.52, ww * 1.14, 0.11),
            (-ww * 0.52, 0, 0.11, wh * 1.12), (ww * 0.52, 0, 0.11, wh * 1.12),
            (0, 0, ww, 0.07), (0, 0, 0.07, wh),
        ]:
            fb = bmesh.ops.create_cube(bm_trim, size=1.0)
            for v in fb["verts"]:
                v.co = rw_m @ Vector((v.co.x * sx + fx, v.co.y * 0.12 - 0.05, v.co.z * sz + fz)) + pw
        sl = bmesh.ops.create_cube(bm_snow, size=1.0)
        for v in sl["verts"]:
            v.co = rw_m @ Vector((v.co.x * (ww * 1.22), v.co.y * 0.28 - 0.10, v.co.z * 0.14 - wh * 0.58)) + pw

    # 2.4 宏大厚积雪人字大屋顶 + 门廊大遮雪雨棚
    RW, RD = W + 0.95, D + 0.85
    rf1, rf2, rf3 = bm_snow.verts.new((-RW, -RD, 3.98)), bm_snow.verts.new((RW, -RD, 3.98)), bm_snow.verts.new((0, -RD, 3.98 + ROOF_H))
    rb1, rb2, rb3 = bm_snow.verts.new((-RW, RD, 3.98)), bm_snow.verts.new((RW, RD, 3.98)), bm_snow.verts.new((0, RD, 3.98 + ROOF_H))
    bm_snow.faces.new((rf1, rf2, rf3))
    bm_snow.faces.new((rb2, rb1, rb3))
    bm_snow.faces.new((rf2, rb2, rb3, rf3))
    bm_snow.faces.new((rb1, rf1, rf3, rb3))
    bm_snow.faces.new((rf1, rb1, rb2, rf2))

    porch = bmesh.ops.create_cube(bm_snow, size=1.0)
    for v in porch["verts"]:
        v.co = Euler((math.radians(16), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 2.85, v.co.y * 1.45, v.co.z * 0.24)) + Vector((0, -D - 0.72, 3.32))

    make_col_mesh(f"{prefix}_WarmWindows", bm_win, mat_window_warm, col_cabin, parent=c_root, do_smooth=False)
    make_col_mesh(f"{prefix}_WoodTrim", bm_trim, mat_trim_wood, col_cabin, parent=c_root, do_smooth=False)
    roof_o = make_col_mesh(f"{prefix}_GrandSnowRoof", bm_snow, mat_snow, col_cabin, parent=c_root)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = roof_o
    roof_o.select_set(True)
    bev = roof_o.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = 0.16
    bev.segments = 3
    bpy.ops.object.modifier_apply(modifier=bev.name)
    roof_o.select_set(False)
    smooth_mesh(roof_o)

    # 门上大圣诞花环 + 屋檐暖金串灯 + 高耸石烟囱与炊烟云团
    bpy.ops.mesh.primitive_torus_add(major_radius=0.38, minor_radius=0.11, major_segments=22, minor_segments=10)
    wr = bpy.context.active_object
    wr.name = f"{prefix}_DoorWreath"
    wr.rotation_euler = (math.radians(90), 0, 0)
    wr.data.materials.append(mat_emerald)
    smooth_mesh(wr)
    link_exclusively(wr, col_cabin)
    wr.parent = c_root
    wr.location = (0, -D - 0.28, 2.15)

    bm_fl = bmesh.new()
    for bi in range(15):
        tb = bi / 14.0
        bx_p = -RW * 0.94 + tb * RW * 1.88
        bz_p = 3.92 + (1.0 - abs(tb - 0.5) * 2.0) * ROOF_H * 0.96
        for by_p in (-RD - 0.05, RD + 0.05):
            sp = bmesh.ops.create_uvsphere(bm_fl, u_segments=8, v_segments=6, radius=0.075)
            for v in sp["verts"]:
                v.co += Vector((bx_p, by_p, bz_p))
    make_col_mesh(f"{prefix}_EaveBulbs", bm_fl, mat_fairy_gold, col_cabin, parent=c_root)

    bm_ch = bmesh.new()
    cc = bmesh.ops.create_cube(bm_ch, size=1.0)
    for v in cc["verts"]:
        v.co = Vector((v.co.x * 0.95 + 1.85, v.co.y * 0.95 + 1.25, v.co.z * 2.6 + 6.1))
    make_col_mesh(f"{prefix}_Chimney", bm_ch, mat_stone, col_cabin, parent=c_root, do_smooth=False)

    bm_smk = bmesh.new()
    for sx_o, sy_o, sz_o, sr in [(1.85, 1.25, 7.8, 0.34), (2.05, 1.45, 8.5, 0.44), (1.78, 1.68, 9.4, 0.52), (2.10, 1.90, 10.4, 0.38)]:
        sp = bmesh.ops.create_uvsphere(bm_smk, u_segments=12, v_segments=10, radius=sr)
        for v in sp["verts"]:
            v.co += Vector((sx_o, sy_o, sz_o))
    make_col_mesh(f"{prefix}_ChimneySmoke", bm_smk, mat_smoke, col_cabin, parent=c_root)


# 布置 3 栋开阔疏朗、正常真实人类尺寸的宏伟北欧大木屋!
build_realscale_grand_lodge("Cabin_Main", 38.0, -8.5, yaw_deg=-58.0, scale_f=1.0)
build_realscale_grand_lodge("Cabin_North", 33.5, 16.5, yaw_deg=-130.0, scale_f=0.95)
build_realscale_grand_lodge("Cabin_WestLodge", -24.5, -28.5, yaw_deg=38.0, scale_f=0.92)


# ==============================================================================
# 3. 东侧村落大篝火晚会广场 + 真实比例圣诞热红酒市集木亭 + 10 盏高挑铁艺街灯 (高 4.2m!)
# ==============================================================================
cf_x, cf_y = 26.5, 3.5
cf_z = surface_z(cf_x, cf_y)
bm_cfr = bmesh.new()
for k in range(14):
    ang = 2 * math.pi * k / 14.0
    st = bmesh.ops.create_icosphere(bm_cfr, subdivisions=2, radius=0.28)
    for v in st["verts"]:
        v.co += Vector((cf_x + 1.25 * math.cos(ang), cf_y + 1.25 * math.sin(ang), cf_z + 0.12))
for byaw, bx_o, by_o in [(30, -2.8, -1.6), (-45, 1.8, 2.7), (120, -2.4, 2.2)]:
    lg = bmesh.ops.create_cone(bm_cfr, cap_ends=True, cap_tris=False, segments=14, radius1=0.28, radius2=0.28, depth=2.8)
    for v in lg["verts"]:
        v.co = Euler((math.radians(90), 0, math.radians(byaw)), "XYZ").to_matrix() @ v.co + Vector((cf_x + bx_o, cf_y + by_o, surface_z(cf_x + bx_o, cf_y + by_o) + 0.28))
make_col_mesh("Campfire_PlazaRingAndBenches", bm_cfr, mat_trim_wood, col_cabin)

bm_flm = bmesh.new()
for ox, oy, fr, fh in [(0, 0, 0.72, 1.85), (-0.28, 0.18, 0.45, 1.30), (0.30, -0.16, 0.48, 1.38)]:
    fc = bmesh.ops.create_cone(bm_flm, cap_ends=True, cap_tris=False, segments=14, radius1=fr, radius2=0.03, depth=fh)
    for v in fc["verts"]:
        v.co += Vector((ox, oy, fh * 0.5))
make_col_mesh("Campfire_GlowingFlame", bm_flm, mat_fire, col_cabin, loc=(cf_x, cf_y, cf_z + 0.15), subsurf=1)

# 10 盏真实尺寸 4.2m 高挑维多利亚天鹅颈铁艺街灯
lamp_spots = [
    (-2.8, -11.5, 90), (2.8, -11.5, -90),
    (-2.8, -22.5, 90), (2.8, -22.5, -90),
    (-2.8, -33.5, 90), (2.8, -33.5, -90),
    (14.5, -4.5, 15), (24.5, -6.5, 20),
    (28.5, 9.5, -120), (-14.5, 5.5, 130),
]
bm_lamps_iron = bmesh.new()
bm_lamps_glow = bmesh.new()
for lx, ly, lyaw in lamp_spots:
    lz = surface_z(lx, ly) - 0.04
    rm = Euler((0, 0, math.radians(lyaw)), "XYZ").to_matrix()
    pl = bmesh.ops.create_cone(bm_lamps_iron, cap_ends=True, cap_tris=False, segments=12, radius1=0.16, radius2=0.07, depth=4.1)
    for v in pl["verts"]:
        v.co = rm @ (v.co + Vector((0, 0, 2.05))) + Vector((lx, ly, lz))
    arm = bmesh.ops.create_cube(bm_lamps_iron, size=1.0)
    for v in arm["verts"]:
        v.co = rm @ Vector((v.co.x * 0.07, v.co.y * 0.85 - 0.42, v.co.z * 0.07 + 3.98)) + Vector((lx, ly, lz))
    gl = bmesh.ops.create_uvsphere(bm_lamps_glow, u_segments=12, v_segments=10, radius=0.26)
    for v in gl["verts"]:
        v.co = rm @ (v.co + Vector((0, -0.78, 3.68))) + Vector((lx, ly, lz))
make_col_mesh("Grand_StreetLamps_Iron", bm_lamps_iron, mat_iron, col_cabin)
make_col_mesh("Grand_StreetLamps_Glow", bm_lamps_glow, mat_window_warm, col_cabin)


# ==============================================================================
# 4. 10 个围绕巨型圣诞树欢快庆祝的雪人伙伴 (PartySnowman_0..9 —— 独立对象供 Three.js 实时蹦跳挥手!)
# ==============================================================================
snowman_ring = [
    (-8.8, -6.2, 35, 1.05, True),
    (-11.2, -1.2, 75, 0.96, False),
    (-9.5, 5.5, 120, 1.08, True),
    (-4.2, 9.8, 160, 0.92, False),
    (3.8, 10.2, -160, 1.02, True),
    (9.6, 5.8, -120, 0.95, False),
    (11.4, -0.8, -80, 1.10, True),
    (8.8, -6.5, -38, 0.98, False),
    (-5.2, -9.8, 22, 0.88, True),
    (5.2, -9.8, -22, 0.94, False),
]

for sm_i, (sx, sy, syaw, sscl, red_hat) in enumerate(snowman_ring):
    sz = surface_z(sx, sy)
    sm_grp = bpy.data.objects.new(f"PartySnowman_{sm_i}", None)
    sm_grp.location = (sx, sy, sz)
    sm_grp.rotation_euler = (0, 0, math.radians(syaw))
    sm_grp.scale = (sscl, sscl, sscl)
    link_exclusively(sm_grp, col_cabin)

    bm_s = bmesh.new()
    for zoff, srad in [(0.42, 0.50), (1.06, 0.37), (1.56, 0.27)]:
        sp = bmesh.ops.create_uvsphere(bm_s, u_segments=20, v_segments=14, radius=srad)
        for v in sp["verts"]:
            v.co = Vector((v.co.x, v.co.y, v.co.z * 0.92 + zoff))
    make_col_mesh(f"PartySnowman_{sm_i}_Body", bm_s, mat_snow, col_cabin, parent=sm_grp)

    # 五官煤球 + 微笑嘴 + 纽扣
    bm_c = bmesh.new()
    for side in (-1.0, 1.0):
        ey = bmesh.ops.create_uvsphere(bm_c, u_segments=10, v_segments=8, radius=0.034)
        for v in ey["verts"]:
            v.co += Vector((side * 0.09, -0.25, 1.62))
    for mi in range(-2, 3):
        mo = bmesh.ops.create_uvsphere(bm_c, u_segments=8, v_segments=6, radius=0.018)
        for v in mo["verts"]:
            v.co += Vector((mi * 0.042, -0.255, 1.48 + 0.008 * mi * mi))
    if not red_hat:
        hb = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=18, radius1=0.29, radius2=0.29, depth=0.05)
        for v in hb["verts"]:
            v.co += Vector((0, 0, 1.80))
        ht = bmesh.ops.create_cone(bm_c, cap_ends=True, cap_tris=False, segments=18, radius1=0.19, radius2=0.21, depth=0.34)
        for v in ht["verts"]:
            v.co += Vector((0, 0, 1.98))
    make_col_mesh(f"PartySnowman_{sm_i}_Coal", bm_c, mat_coal, col_cabin, parent=sm_grp)

    # 彩色圣诞围巾 + 欢庆红绒帽 + 手里高举的庆典小三角彩旗!
    bm_fest = bmesh.new()
    sc = bmesh.ops.create_uvsphere(bm_fest, u_segments=18, v_segments=10, radius=0.28)
    for v in sc["verts"]:
        v.co = Vector((v.co.x, v.co.y, v.co.z * 0.28 + 1.34))
    if red_hat:
        hc = bmesh.ops.create_cone(bm_fest, cap_ends=True, cap_tris=False, segments=16, radius1=0.26, radius2=0.02, depth=0.45)
        for v in hc["verts"]:
            v.co += Vector((0, 0.02, 1.98))
    # 右手高举欢呼的庆典三角旗面
    flg = bmesh.ops.create_cone(bm_fest, cap_ends=True, cap_tris=False, segments=3, radius1=0.22, radius2=0.01, depth=0.38)
    for v in flg["verts"]:
        v.co = Euler((0, math.radians(90), 0), "XYZ").to_matrix() @ Vector((v.co.x, v.co.y * 0.15, v.co.z)) + Vector((0.88, -0.08, 1.82))
    make_col_mesh(f"PartySnowman_{sm_i}_Festive", bm_fest, mat_red if sm_i % 2 == 0 else mat_emerald, col_cabin, parent=sm_grp)

    # 胡萝卜鼻 + 双侧高举欢呼的树枝手臂 + 旗杆
    bm_arm = bmesh.new()
    for side in (-1.0, 1.0):
        ar = bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=8, radius1=0.028, radius2=0.014, depth=0.65)
        for v in ar["verts"]:
            v.co = Euler((0, side * math.radians(-52), 0), "XYZ").to_matrix() @ (v.co + Vector((0, 0, 0.32))) + Vector((side * 0.32, 0, 1.15))
    pole = bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=8, radius1=0.015, radius2=0.015, depth=0.65)
    for v in pole["verts"]:
        v.co += Vector((0.72, -0.08, 1.72))
    make_col_mesh(f"PartySnowman_{sm_i}_Arms", bm_arm, mat_trunk, col_cabin, parent=sm_grp)

    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.05, radius2=0.005, depth=0.28)
    ns = bpy.context.active_object
    ns.name = f"PartySnowman_{sm_i}_Nose"
    ns.rotation_euler = (math.radians(90), 0, 0)
    ns.data.materials.append(mat_carrot)
    link_exclusively(ns, col_cabin)
    ns.parent = sm_grp
    ns.location = (0, -0.36, 1.56)


# ==============================================================================
# 5. 构建参天高大巨杉母树模板 (基准高度 16.0 米!) -> 导出 tall_pine_unit.glb 并在近林带实例化 52 棵!
# ==============================================================================
def create_giant_pine_template():
    """构建一棵基准高度 16.0 米、带 7 层圆润厚雪冠的参天巨型北欧冷杉母树!"""
    bm_tr = bmesh.new()
    tc = bmesh.ops.create_cone(bm_tr, cap_ends=True, cap_tris=False, segments=14, radius1=0.62, radius2=0.16, depth=4.5)
    for v in tc["verts"]:
        v.co += Vector((0, 0, 2.2))

    bm_fol = bmesh.new()
    bm_snw = bmesh.new()
    tiers = [
        (1.8, 3.4, 3.65, 1.75, 10),
        (3.9, 3.2, 3.15, 1.48, 10),
        (5.9, 3.0, 2.65, 1.22, 9),
        (7.8, 2.8, 2.15, 0.96, 9),
        (9.6, 2.6, 1.68, 0.68, 8),
        (11.3, 2.4, 1.18, 0.38, 7),
        (12.9, 2.5, 0.72, 0.04, 6),
    ]
    u_s, v_s = 32, 5
    for zb, ht, rb, rt, lb in tiers:
        fg = []
        for iv in range(v_s + 1):
            tv = iv / v_s
            r0 = rt + (rb - rt) * (tv ** 0.85)
            row = []
            for iu in range(u_s):
                ang = 2 * math.pi * iu / u_s
                wv = math.cos(lb * ang)
                r = r0 * (1.0 + 0.09 * (tv ** 1.15) * wv)
                z = zb + ht * (1.0 - tv) + 0.12 * (tv ** 1.2) * wv
                row.append(bm_fol.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            fg.append(row)
        t_c = bm_fol.verts.new((0, 0, zb + ht))
        b_c = bm_fol.verts.new((0, 0, zb + 0.25))
        for iu in range(u_s):
            iun = (iu + 1) % u_s
            bm_fol.faces.new((t_c, fg[0][iu], fg[0][iun]))
            for iv in range(v_s):
                bm_fol.faces.new((fg[iv][iu], fg[iv + 1][iu], fg[iv + 1][iun], fg[iv][iun]))
            bm_fol.faces.new((fg[-1][iu], b_c, fg[-1][iun]))

        # 雪冠上半部
        sg = []
        for iv in range(4):
            tv = (iv / 3.0) * 0.58
            r0 = rt + (rb - rt) * (tv ** 0.85)
            row = []
            for iu in range(u_s):
                ang = 2 * math.pi * iu / u_s
                wv = math.cos(lb * ang)
                r = r0 * (1.0 + 0.095 * (tv ** 1.1) * wv) + 0.05
                z = zb + ht * (1.0 - tv) + 0.13 * (tv ** 1.2) * wv + 0.09
                row.append(bm_snw.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            sg.append(row)
        st_c = bm_snw.verts.new((0, 0, zb + ht + 0.12))
        sb_c = bm_snw.verts.new((0, 0, zb + ht * 0.42))
        for iu in range(u_s):
            iun = (iu + 1) % u_s
            bm_snw.faces.new((st_c, sg[0][iu], sg[0][iun]))
            for iv in range(3):
                bm_snw.faces.new((sg[iv][iu], sg[iv + 1][iu], sg[iv + 1][iun], sg[iv][iun]))
            bm_snw.faces.new((sg[-1][iu], sb_c, sg[-1][iun]))

    return bm_tr, bm_fol, bm_snw


base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)

# 创建单棵参天巨杉母树集合并导出 tall_pine_unit.glb 供 Three.js 远景 600+ 棵巨树硬件实例化!
if "06_TallPineUnit" in bpy.data.collections:
    oc = bpy.data.collections["06_TallPineUnit"]
    for o in list(oc.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(oc)

col_unit = get_or_create_collection("06_TallPineUnit")
bm_utr, bm_ufol, bm_usnw = create_giant_pine_template()
u_tr = make_col_mesh("UnitPine_Trunk", bm_utr, mat_trunk, col_unit)
u_fol = make_col_mesh("UnitPine_Foliage", bm_ufol, mat_fir_deep, col_unit)
u_snw = make_col_mesh("UnitPine_Snow", bm_usnw, mat_snow, col_unit)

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
print("Exported tall_pine_unit.glb (16m Giant Pine Unit)!")

# 在近景环林带 (r = 46m ~ 74m，避开建筑与主干道) 放置 52 棵 13m ~ 21m 高的实体参天巨杉!
near_trees = []
VILLAGE_CLEAR = [
    (38.0, -8.5, 9.5),
    (33.5, 16.5, 9.0),
    (-24.5, -28.5, 9.0),
    (26.5, 3.5, 6.5),
    (-30.0, 8.0, 14.5),
    (0.0, -35.0, 6.5),  # 南向迎宾大道视野口
]

for attempt in range(800):
    if len(near_trees) >= 52:
        break
    ang = random.uniform(0, 2 * math.pi)
    dist = random.uniform(45.0, 74.0)
    tx, ty = dist * math.cos(ang), dist * math.sin(ang)
    # 留出正南迎宾主道视野走廊
    if abs(tx) < 5.5 and ty < -8.0 and ty > -48.0:
        continue
    blocked = False
    for vx, vy, vr in VILLAGE_CLEAR:
        if math.hypot(tx - vx, ty - vy) < vr:
            blocked = True
            break
    if blocked:
        continue
    for ex, ey, _ in near_trees:
        if math.hypot(tx - ex, ty - ey) < 6.8:
            blocked = True
            break
    if not blocked:
        scl = random.uniform(0.84, 1.32)  # 高度 13.5m ~ 21.2m!
        near_trees.append((tx, ty, scl))

tree_colliders = []
for idx, (tx, ty, scl) in enumerate(near_trees):
    tz = surface_z(tx, ty) - 0.15
    yaw = random.uniform(0, 6.28)
    for part_n, src_mesh in [("Trunk", u_tr.data), ("Foliage", u_fol.data), ("Snow", u_snw.data)]:
        inst = bpy.data.objects.new(f"ForestTree_{part_n}_{idx}", src_mesh)
        inst.location = (tx, ty, tz)
        inst.rotation_euler = (0, 0, yaw)
        inst.scale = (scl, scl, scl)
        link_exclusively(inst, col_island)
    tree_colliders.append({"id": idx, "x": round(tx, 2), "z": round(-ty, 2), "r": round(1.15 * scl, 2)})

# 隐藏母树集合防止在原点(0,0,0)重复导出
for uo in list(col_unit.objects):
    bpy.data.objects.remove(uo, do_unlink=True)
bpy.data.collections.remove(col_unit)

# ==============================================================================
# 6. 统一导出最新全部高精度 GLB 资产与碰撞表 map_colliders.json!
# ==============================================================================
colliders_out = {
    "buildings": [
        {"name": "GrandChristmasTreeFence", "x": 0.0, "z": 0.0, "r": 6.25},
        {"name": "CabinMain", "x": 38.0, "z": 8.5, "r": 5.6},
        {"name": "CabinNorth", "x": 33.5, "z": -16.5, "r": 5.3},
        {"name": "CabinWestLodge", "x": -24.5, "z": 28.5, "r": 5.2},
        {"name": "CampfirePlaza", "x": 26.5, "z": -3.5, "r": 1.65},
    ],
    "trees": tree_colliders,
}
with open(os.path.join(assets_dir, "map_colliders.json"), "w", encoding="utf-8") as fp:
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


# 导出 1.75m 高精主角
p_root = bpy.data.objects.get("Player_Root")
if p_root:
    p_root.location = (0, 0, 0)
    p_root.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    export_collection_glb(["05_PlayerCharacter"], "player_character.glb", apply_mods=False)
    p_root.location = (0.0, -18.0, surface_z(0.0, -18.0))

# 导出 6头大掌角驼鹿+皇家圣诞雪橇车队（隐藏 Blender 视口静态绳，在 Three.js 用动态柔性曲线渲染！）
col_moose = bpy.data.collections.get("04_SantaOnMoose")
t_root = bpy.data.objects.get("SantaOnMoose_Root")
st_reins = bpy.data.objects.get("Team_StaticGoldenReins")
if t_root:
    sv_l, sv_r, sv_s = t_root.location.copy(), t_root.rotation_euler.copy(), t_root.scale.copy()
    t_root.location = (0, 0, 0)
    t_root.rotation_euler = (0, 0, 0)
    t_root.scale = (1, 1, 1)
    if st_reins:
        col_moose.objects.unlink(st_reins)
    bpy.context.view_layer.update()
    export_collection_glb(["04_SantaOnMoose"], "santa_moose.glb", apply_mods=False)
    if st_reins:
        col_moose.objects.link(st_reins)
    t_root.location, t_root.rotation_euler, t_root.scale = sv_l, sv_r, sv_s

# 导出 280m 无悬空大地图 + 22m 奢华圣诞巨树 + 3栋真实比例大木屋 + 10个欢庆雪人
export_collection_glb(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"], "island_scene.glb", apply_mods=True)

# 调整 Blender 主摄像机观赏宏伟全景
cam = bpy.data.objects.get("Aurora_MainCam")
if cam:
    cam.location = (0.0, -48.0, 14.5)
    cam.rotation_euler = (math.radians(77.0), 0.0, 0.0)
    cam.data.clip_end = 500.0

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print("ALL GRAND WORLD 2.0 ASSETS EXPORTED AND SAVED!")
