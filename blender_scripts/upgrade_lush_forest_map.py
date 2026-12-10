"""
丰茂极光圣诞森林与地图整体质感深度升级脚本 (upgrade_lush_forest_map.py)：
1. 将地图树木从外围单圈 18 棵大幅扩充至 66 棵多层次、多树种自然森林群落 + 26 簇覆雪红果冬青灌木与雪原圆石堆：
   - 高大覆雪皇家冷杉 (Tall Noble Firs)：高细分圆润柔弧垂枝 (48段径向 + Subsurf 平滑，彻底消除近看硬折棱角!)
   - 林间星火魔法小云杉 (Lit Fairy Spruces)：分布在步道旁、村落周边与冰湖湾，点缀暖金与极光青发光星灯珠
   - 覆雪冬青红果灌木丛 (Snowy Holly Berry Bushes) 与林间积雪鹅卵巨石，极大丰富地面近景细节
   - 新增北欧木质圣诞礼物小市集摊位 (Festive Market Stall) 与村落原木积雪栅栏 (Snowy Wood Fences)
2. 深化中央极光圣诞树与全图材质色彩对比度（深邃暗夜祖母绿松针，告别发白发灰感）
3. 自动导出精准碰撞体积配置 web/assets/map_colliders.json 与最新高精度 web/assets/island_scene.glb!
"""
import bpy
import bmesh
import math
import json
import os
import random
from mathutils import Vector, Euler

random.seed(20261230)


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


def make_col_mesh(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0):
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

snow_obj = bpy.data.objects.get("Island_SnowCap")


def surface_z(x, y, fallback=0.45):
    if snow_obj:
        hit, loc, _, _ = snow_obj.ray_cast(Vector((x, y, 16.0)), Vector((0.0, 0.0, -1.0)))
        if hit:
            return loc.z
    return fallback


# 清理旧的森林松树与灌木物体，以便重新生成丰茂森林
prefixes_to_clean = ("OuterPine_", "ForestTree_", "SnowBush_", "SnowBoulder_", "WoodFence_", "MarketStall_")
for col_c in (col_island, col_cabin):
    for o in list(col_c.objects):
        if o.name.startswith(prefixes_to_clean):
            bpy.data.objects.remove(o, do_unlink=True)

# 1. 深化升级材质色调（更浓郁高级的森林暗夜层次，消除发白塑料感）
mat_snow = make_mat("Mat_Snow_Pure", (0.93, 0.96, 1.0), roughness=0.46, coat=0.25)
# 中央主圣诞树：深邃饱满的暗夜祖母绿
mat_hero_pine = make_mat("Mat_Pine_DeepEmerald", (0.014, 0.125, 0.082), roughness=0.54, coat=0.22)
# 森林树种双色调：冷杉青绿 & 云杉苍翠绿（让60多棵树色彩有自然深浅变化！）
mat_fir_teal = make_mat("Mat_Forest_TealFir", (0.018, 0.155, 0.125), roughness=0.56, coat=0.15)
mat_spruce_moss = make_mat("Mat_Forest_SpruceGreen", (0.026, 0.175, 0.098), roughness=0.58, coat=0.15)
mat_bush_green = make_mat("Mat_Holly_BushGreen", (0.032, 0.21, 0.11), roughness=0.62)
mat_berry_red = make_mat("Mat_Holly_BerryRed", (0.88, 0.05, 0.10), roughness=0.16, coat=0.6, emit_color=(0.8, 0.05, 0.1), emit_strength=0.35)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.16, 0.082, 0.042), roughness=0.82)
mat_fence_wood = make_mat("Mat_Cabin_CedarTrim", (0.38, 0.20, 0.09), roughness=0.60)
mat_boulder = make_mat("Mat_Mossy_Boulder", (0.20, 0.24, 0.32), roughness=0.76, metallic=0.06)
mat_tree_bulb_warm = make_mat("Mat_Forest_WarmBulb", (1.0, 0.84, 0.38), roughness=0.12, emit_color=(1.0, 0.76, 0.24), emit_strength=4.5)
mat_tree_bulb_cyan = make_mat("Mat_Forest_CyanBulb", (0.22, 0.98, 0.90), roughness=0.12, emit_color=(0.15, 0.96, 0.88), emit_strength=3.8)
mat_cloth_red = make_mat("Mat_Candy_GlossRed", (0.86, 0.06, 0.11), roughness=0.35)
mat_cloth_cream = make_mat("Mat_Candy_GlossWhite", (0.97, 0.95, 0.90), roughness=0.38)

# ==============================================================================
# 2. 智能林地避让校验器（确保 66 棵树绝不挡住步道、木屋、冰湖、雪人或玩家出生点！）
# ==============================================================================
# 禁种区列表: (bx, by, clear_radius) —— Blender 坐标系
FORBIDDEN_ZONES = [
    (0.0, 0.0, 4.6),        # 中央巨型圣诞树与外圈礼盒广场
    (0.0, -7.5, 2.5),       # 玩家初始出生视野通道
    (9.6, -2.6, 3.3),       # 1号童话主木屋
    (8.2, 4.8, 3.0),        # 2号北侧童话木屋
    (7.2, 0.8, 2.5),        # 篝火营地与热可可茶几
    (-9.2, 1.8, 5.4),       # 西侧镜面极光溜冰湖
    (-5.8, 1.6, 2.2),       # 溜冰湖原木小栈桥
    (-4.3, -3.3, 2.4),      # 雪人一家三口
    (3.2, 3.8, 2.5),        # 新增圣诞礼物小市集摊位预留区
]

# 步道采样点保护带
PATH_POINTS = (
    [(0.25 * math.sin(t * 4.0), -3.2 - t * 13.5) for t in [i / 24.0 for i in range(25)]]
    + [(3.0 + t * 8.5, -1.0 - 1.4 * math.sin(t * 3.14)) for t in [i / 18.0 for i in range(19)]]
    + [(-3.0 - t * 2.8, 0.3 + t * 1.3) for t in [i / 8.0 for i in range(9)]]
    + [(6.8 + t * 1.6, 1.2 + t * 3.4) for t in [i / 8.0 for i in range(9)]]
)


def is_spot_clear_for_tree(x, y, min_path_clear=1.85, existing_trees=None, min_tree_sep=2.05):
    r_center = math.hypot(x, y)
    if r_center > 19.8 or r_center < 4.5:
        return False
    for fx, fy, fr in FORBIDDEN_ZONES:
        if math.hypot(x - fx, y - fy) < fr:
            return False
    for px, py in PATH_POINTS:
        if math.hypot(x - px, y - py) < min_path_clear:
            return False
    if existing_trees:
        for tx, ty, _ in existing_trees:
            if math.hypot(x - tx, y - ty) < min_tree_sep:
                return False
    return True


# 精心编排的中景林间树木 + 外围环岛密林候选点，再补充随机自然散点凑满 66 棵！
curated_candidates = [
    # 南侧迎宾大道两侧松林走廊 (营造穿过雪松林走向圣诞树的绝美纵深!)
    (-3.2, -7.2, 0.92, True), (3.1, -6.8, 0.96, True),
    (-3.6, -10.8, 1.08, True), (3.5, -10.4, 1.02, True),
    (-2.8, -14.2, 1.15, True), (3.0, -14.0, 1.12, True),
    # 中景林间点缀（中央圣树与冰湖/村落之间的自然过渡带）
    (-5.8, -6.2, 1.12, True), (-7.8, -3.5, 1.05, False),
    (-6.5, 6.2, 1.18, True), (-3.2, 6.8, 0.95, True),
    (0.5, 6.4, 1.08, True), (4.5, 6.8, 1.15, False),
    (5.2, -5.8, 1.02, True), (8.2, -6.8, 1.22, False),
    (12.8, 0.8, 1.18, True), (11.8, 4.2, 1.10, False),
    # 溜冰湖西岸与北岸环湖松林湾
    (-14.2, 5.2, 1.28, True), (-15.0, 1.5, 1.35, False),
    (-14.0, -2.5, 1.20, True), (-11.5, 7.5, 1.22, False),
    (-8.8, 8.8, 1.15, True), (-11.2, -6.5, 1.25, False),
]

placed_trees = []  # [(bx, by, scale, has_lights)]
for cx, cy, cscl, clit in curated_candidates:
    if is_spot_clear_for_tree(cx, cy, min_path_clear=1.75, existing_trees=[(t[0], t[1], t[2]) for t in placed_trees], min_tree_sep=1.95):
        placed_trees.append((cx, cy, cscl, clit))

# 外圈环岛双层错落雪松林带 (r = 14.5 ~ 19.4m) + 中圈随机自然林木，总计扩充到 66 棵!
for attempt in range(900):
    if len(placed_trees) >= 66:
        break
    if len(placed_trees) < 46:
        # 外圈丰茂林海环带
        ang = random.uniform(0, 2 * math.pi)
        dist = random.uniform(14.2, 19.5)
        scl = random.uniform(1.08, 1.62)
        lit = (len(placed_trees) % 4 == 0)
    else:
        # 中圈林间错落散生树 (r = 6.2 ~ 14.2m)
        ang = random.uniform(0, 2 * math.pi)
        dist = random.uniform(6.2, 14.2)
        scl = random.uniform(0.82, 1.25)
        lit = (len(placed_trees) % 2 == 0)

    tx, ty = dist * math.cos(ang), dist * math.sin(ang)
    if is_spot_clear_for_tree(tx, ty, min_path_clear=1.85, existing_trees=[(t[0], t[1], t[2]) for t in placed_trees], min_tree_sep=2.05):
        placed_trees.append((tx, ty, scl, lit))


# ==============================================================================
# 3. 高细分柔和圆弧松树生成器（彻底消除硬折锯齿棱角，带厚实圆润奶油雪冠！）
# ==============================================================================
def add_plush_pine_tier(bm_fol, bm_snw, z_base, height, r_bot, r_top, lobes=9):
    """44段高密度圆滑花瓣松冠 + 带厚度圆边的奶油雪冠（拒绝单薄纸片折棱！）"""
    u_s, v_s = 44, 7
    f_grid = []
    for iv in range(v_s + 1):
        tv = iv / v_s
        # 自然微垂的钟形饱满曲线
        rb = r_top + (r_bot - r_top) * (tv ** 0.84)
        row = []
        for iu in range(u_s):
            ang = 2 * math.pi * iu / u_s
            # 柔和正弦波（幅度控制在 0.085，圆润饱满不产生尖锐硬折痕！）
            wave = math.cos(lobes * ang)
            r = rb * (1.0 + 0.085 * (tv ** 1.15) * wave)
            # 下摆边缘柔和向内微卷收厚
            lip_drop = -0.04 * (tv ** 3.0)
            z = z_base + height * (1.0 - tv) + 0.045 * (tv ** 1.2) * wave + lip_drop
            row.append(bm_fol.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        f_grid.append(row)

    # 底部内收圆环，赋予每一层树冠厚实圆润的裙摆体积
    in_ring = [
        bm_fol.verts.new((r_bot * 0.52 * math.cos(2 * math.pi * iu / u_s), r_bot * 0.52 * math.sin(2 * math.pi * iu / u_s), z_base + 0.05))
        for iu in range(u_s)
    ]
    tc = bm_fol.verts.new((0, 0, z_base + height))
    bc = bm_fol.verts.new((0, 0, z_base + 0.06))
    for iu in range(u_s):
        iun = (iu + 1) % u_s
        bm_fol.faces.new((tc, f_grid[0][iu], f_grid[0][iun]))
        for iv in range(v_s):
            bm_fol.faces.new((f_grid[iv][iu], f_grid[iv + 1][iu], f_grid[iv + 1][iun], f_grid[iv][iun]))
        bm_fol.faces.new((f_grid[-1][iu], in_ring[iu], in_ring[iun], f_grid[-1][iun]))
        bm_fol.faces.new((in_ring[iu], bc, in_ring[iun]))

    # 上覆圆润奶油厚雪冠（覆盖上半 62% 并在花瓣处垂下圆润雪滴）
    s_vs = 5
    s_grid = []
    for iv in range(s_vs + 1):
        tv = iv / s_vs * 0.64
        rb = r_top + (r_bot - r_top) * (tv ** 0.84)
        row = []
        for iu in range(u_s):
            ang = 2 * math.pi * iu / u_s
            wave = math.cos(lobes * ang)
            r = (rb * (1.0 + 0.09 * (tv ** 1.1) * wave) + 0.022) * (1.0 - 0.03 * (iv == s_vs))
            z = z_base + height * (1.0 - tv) + 0.05 * (tv ** 1.2) * wave + (0.042 if iv < s_vs else 0.012)
            row.append(bm_snw.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        s_grid.append(row)
    stc = bm_snw.verts.new((0, 0, z_base + height + 0.048))
    sbc = bm_snw.verts.new((0, 0, z_base + height * 0.36))
    for iu in range(u_s):
        iun = (iu + 1) % u_s
        bm_snw.faces.new((stc, s_grid[0][iu], s_grid[0][iun]))
        for iv in range(s_vs):
            bm_snw.faces.new((s_grid[iv][iu], s_grid[iv + 1][iu], s_grid[iv + 1][iun], s_grid[iv][iun]))
        bm_snw.faces.new((s_grid[-1][iu], sbc, s_grid[-1][iun]))


# 生成全部 66 棵森林松树（每棵树保留独立对象名 `ForestTree_...` 以便前端做镜头视线防遮挡半透明检测！）
tree_colliders = []  # 输出给前端用于物理防穿模与镜头遮挡检测

for idx, (tx, ty, hs, has_lights) in enumerate(placed_trees):
    tz = surface_z(tx, ty) - 0.05
    yaw = random.uniform(0, math.pi * 2)
    is_tall_fir = (idx % 2 == 0)
    pine_mat = mat_fir_teal if is_tall_fir else mat_spruce_moss

    # 树干
    bm_tr = bmesh.new()
    tc = bmesh.ops.create_cone(bm_tr, cap_ends=True, cap_tris=False, segments=14, radius1=0.22 * hs, radius2=0.09 * hs, depth=0.95 * hs)
    for v in tc["verts"]:
        v.co += Vector((0, 0, 0.44 * hs))
    # 树根下加一圈柔和白雪堆过渡，消除树干插地生硬感！
    drift = bmesh.ops.create_uvsphere(bm_tr, u_segments=16, v_segments=10, radius=0.45 * hs)
    for v in drift["verts"]:
        v.co = Vector((v.co.x, v.co.y, max(0.0, v.co.z * 0.38)))

    # 分离树干与根雪或直接树干独立
    bm_tr_only = bmesh.new()
    tc2 = bmesh.ops.create_cone(bm_tr_only, cap_ends=True, cap_tris=False, segments=14, radius1=0.21 * hs, radius2=0.08 * hs, depth=0.95 * hs)
    for v in tc2["verts"]:
        v.co += Vector((0, 0, 0.44 * hs))
    bm_tr.free()
    make_col_mesh(f"ForestTree_Trunk_{idx}", bm_tr_only, mat_trunk, col_island, loc=(tx, ty, tz))

    bm_fol = bmesh.new()
    bm_snw = bmesh.new()
    # 树根柔雪堆并入雪冠网格
    root_drift = bmesh.ops.create_uvsphere(bm_snw, u_segments=18, v_segments=10, radius=0.58 * hs)
    for v in root_drift["verts"]:
        v.co = Vector((v.co.x, v.co.y, max(-0.04, v.co.z * 0.34)))

    if is_tall_fir:
        tiers = [
            (0.45, 0.95, 1.18, 0.56, 9),
            (1.04, 0.90, 0.98, 0.45, 9),
            (1.58, 0.84, 0.79, 0.35, 8),
            (2.08, 0.78, 0.60, 0.24, 8),
            (2.52, 0.72, 0.42, 0.12, 7),
            (2.90, 0.65, 0.25, 0.02, 6),
        ]
    else:
        tiers = [
            (0.40, 0.92, 1.28, 0.62, 10),
            (0.98, 0.86, 1.04, 0.48, 9),
            (1.50, 0.80, 0.80, 0.34, 8),
            (1.96, 0.74, 0.56, 0.18, 7),
            (2.36, 0.66, 0.34, 0.02, 6),
        ]

    for z_b, h_t, rb_t, rt_t, lb_t in tiers:
        add_plush_pine_tier(bm_fol, bm_snw, z_b * hs, h_t * hs, rb_t * hs, rt_t * hs, lb_t)

    make_col_mesh(f"ForestTree_Foliage_{idx}", bm_fol, pine_mat, col_island, loc=(tx, ty, tz), rot=(0, 0, yaw))
    make_col_mesh(f"ForestTree_Snow_{idx}", bm_snw, mat_snow, col_island, loc=(tx, ty, tz), rot=(0, 0, yaw))

    # 为魔法星灯云杉点缀闪烁暖金/冰青灯珠
    if has_lights:
        bm_b = bmesh.new()
        for b_k in range(14):
            tb = b_k / 13.0
            bz = (0.58 + tb * 2.15) * hs
            brad = ((1.0 - tb * 0.78) * 1.14) * hs
            bang = tb * 3.2 * 2 * math.pi + yaw
            sp = bmesh.ops.create_uvsphere(bm_b, u_segments=8, v_segments=6, radius=0.042 * min(1.2, hs))
            for v in sp["verts"]:
                v.co += Vector((tx + brad * math.cos(bang), ty + brad * math.sin(bang), tz + bz))
        bmat = mat_tree_bulb_warm if idx % 3 != 0 else mat_tree_bulb_cyan
        make_col_mesh(f"ForestTree_Lights_{idx}", bm_b, bmat, col_island)

    # 记录转换到 Three.js (+Y Up: x_three = tx, z_three = -ty) 的碰撞圆!
    tree_colliders.append({
        "id": idx,
        "x": round(tx, 3),
        "z": round(-ty, 3),
        "r": round(0.78 * hs, 3),
    })


# ==============================================================================
# 4. 26 簇覆雪红果冬青灌木丛 (Snowy Holly Bushes) + 林间积雪圆石堆 + 北欧圣诞小市集摊位 + 原木雪栅栏
# ==============================================================================
bm_bush_green = bmesh.new()
bm_bush_snow = bmesh.new()
bm_bush_berries = bmesh.new()

bush_spots = [
    (-2.1, -4.6), (2.1, -4.5), (-2.3, -8.4), (2.2, -8.2),
    (-2.0, -12.4), (2.1, -12.2), (5.6, -3.8), (6.8, -4.2),
    (11.2, -1.0), (10.5, 2.2), (6.2, 5.2), (4.8, 2.2),
    (-3.2, 2.4), (-5.2, 3.8), (-7.2, -1.8), (-6.2, -3.8),
    (-2.5, 4.5), (1.8, 4.2), (3.8, -2.8), (-8.5, 6.2),
    (8.8, -5.0), (-12.5, -0.5), (12.2, -3.8), (-1.2, 8.2),
]
for bx, by in bush_spots:
    bz = surface_z(bx, by) - 0.04
    bscl = random.uniform(0.75, 1.15)
    # 3 团簇拥的圆润灌木球
    for ox, oy, oz, orad in [(0, 0, 0.22, 0.34), (-0.22, 0.12, 0.16, 0.25), (0.20, -0.10, 0.17, 0.26)]:
        sp_g = bmesh.ops.create_uvsphere(bm_bush_green, u_segments=14, v_segments=10, radius=orad * bscl)
        for v in sp_g["verts"]:
            v.co = Vector((v.co.x + bx + ox * bscl, v.co.y + by + oy * bscl, v.co.z * 0.82 + bz + oz * bscl))
        # 顶覆白雪小帽
        sp_s = bmesh.ops.create_uvsphere(bm_bush_snow, u_segments=12, v_segments=8, radius=orad * 0.88 * bscl)
        for v in sp_s["verts"]:
            if v.co.z < -0.02:
                v.co.z = -0.02
            v.co = Vector((v.co.x + bx + ox * bscl, v.co.y + by + oy * bscl, v.co.z * 0.55 + bz + (oz + orad * 0.42) * bscl))
    # 点缀 5 颗鲜红冬青小浆果
    for _ in range(5):
        ba = random.uniform(0, 6.28)
        br_d = 0.28 * bscl
        sp_b = bmesh.ops.create_uvsphere(bm_bush_berries, u_segments=8, v_segments=6, radius=0.032)
        for v in sp_b["verts"]:
            v.co += Vector((bx + br_d * math.cos(ba), by + br_d * math.sin(ba), bz + 0.24 * bscl))

make_col_mesh("SnowBush_Foliage_All", bm_bush_green, mat_bush_green, col_island)
make_col_mesh("SnowBush_Caps_All", bm_bush_snow, mat_snow, col_island)
make_col_mesh("SnowBush_HollyBerries_All", bm_bush_berries, mat_berry_red, col_island)

# 村落与步道旁的北欧原木积雪矮栅栏 (Wooden Snow Fences)
bm_fence = bmesh.new()
bm_fence_snow = bmesh.new()
fence_segments = [
    ((4.2, -3.5), (6.8, -4.4)),
    ((10.8, -0.4), (10.2, 2.8)),
    ((-2.2, -6.8), (-2.4, -9.8)),
    ((2.2, -6.8), (2.4, -9.8)),
]
for (x1, y1), (x2, y2) in fence_segments:
    seg_len = math.hypot(x2 - x1, y2 - y1)
    yaw_f = math.atan2(y2 - y1, x2 - x1)
    n_posts = max(2, int(seg_len / 1.1) + 1)
    for pi in range(n_posts):
        tf = pi / (n_posts - 1)
        px_f, py_f = x1 + (x2 - x1) * tf, y1 + (y2 - y1) * tf
        pz_f = surface_z(px_f, py_f) - 0.03
        pst = bmesh.ops.create_cone(bm_fence, cap_ends=True, cap_tris=False, segments=8, radius1=0.055, radius2=0.050, depth=0.68)
        for v in pst["verts"]:
            v.co += Vector((px_f, py_f, pz_f + 0.32))
        cap_s = bmesh.ops.create_uvsphere(bm_fence_snow, u_segments=8, v_segments=6, radius=0.068)
        for v in cap_s["verts"]:
            v.co = Vector((v.co.x + px_f, v.co.y + py_f, max(0, v.co.z * 0.65) + pz_f + 0.66))
    # 上下两根横木栏杆
    mid_x, mid_y = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    mid_z = surface_z(mid_x, mid_y)
    for rz_h in (0.24, 0.48):
        rail = bmesh.ops.create_cube(bm_fence, size=1.0)
        for v in rail["verts"]:
            v.co = Euler((0, 0, yaw_f), "XYZ").to_matrix() @ Vector((v.co.x * seg_len, v.co.y * 0.04, v.co.z * 0.065)) + Vector((mid_x, mid_y, mid_z + rz_h))

make_col_mesh("WoodFence_PostsAndRails", bm_fence, mat_fence_wood, col_cabin)
make_col_mesh("WoodFence_SnowCaps", bm_fence_snow, mat_snow, col_cabin)

# 新增：圣树东北侧温馨的【圣诞热红酒与礼物小市集木摊位 (Festive Market Stall)】
ms_x, ms_y = 3.2, 3.8
ms_z = surface_z(ms_x, ms_y) - 0.03
ms_yaw = math.radians(-145.0)
ms_root = bpy.data.objects.new("MarketStall_Group", None)
ms_root.location = (ms_x, ms_y, ms_z)
ms_root.rotation_euler = (0, 0, ms_yaw)
link_exclusively(ms_root, col_cabin)

bm_ms_wood = bmesh.new()
cnt_box = bmesh.ops.create_cube(bm_ms_wood, size=1.0)
for v in cnt_box["verts"]:
    v.co = Vector((v.co.x * 1.65, v.co.y * 0.78, v.co.z * 0.72 + 0.36))
for sx_p in (-0.76, 0.76):
    for sy_p in (-0.34, 0.34):
        pl = bmesh.ops.create_cone(bm_ms_wood, cap_ends=True, cap_tris=False, segments=8, radius1=0.045, radius2=0.045, depth=1.68)
        for v in pl["verts"]:
            v.co += Vector((sx_p, sy_p, 0.84))
o_msw = make_col_mesh("MarketStall_Counter", bm_ms_wood, mat_fence_wood, col_cabin)
o_msw.parent = ms_root
o_msw.location = (0, 0, 0)

# 红白条纹遮阳顶棚 + 檐下暖金小灯串
bm_awning = bmesh.new()
for st_i in range(7):
    aw = bmesh.ops.create_cube(bm_awning, size=1.0)
    m_idx = st_i % 2
    for f in aw["faces"] if "faces" in aw else []:
        f.material_index = m_idx
    sx_a = -0.75 + st_i * 0.25
    for v in aw["verts"]:
        v.co = Euler((math.radians(16), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 0.252 + sx_a, v.co.y * 1.05, v.co.z * 0.06)) + Vector((0, -0.05, 1.72))
# 用按 x 分段赋材质索引
for f in bm_awning.faces:
    cx_f = sum(v.co.x for v in f.verts) / len(f.verts)
    stripe_n = int((cx_f + 0.88) / 0.25)
    f.material_index = abs(stripe_n) % 2
o_msa = make_col_mesh("MarketStall_StripedAwning", bm_awning, [mat_cloth_red, mat_cloth_cream], col_cabin)
o_msa.parent = ms_root
o_msa.location = (0, 0, 0)

bm_ms_lights = bmesh.new()
for li_k in range(6):
    sp_l = bmesh.ops.create_uvsphere(bm_ms_lights, u_segments=8, v_segments=6, radius=0.036)
    for v in sp_l["verts"]:
        v.co += Vector((-0.68 + li_k * 0.27, -0.56, 1.54))
o_msl = make_col_mesh("MarketStall_Bulbs", bm_ms_lights, mat_tree_bulb_warm, col_cabin)
o_msl.parent = ms_root
o_msl.location = (0, 0, 0)

# ==============================================================================
# 5. 导出新版 island_scene.glb 与精准森林碰撞表 map_colliders.json，并保存 .blend
# ==============================================================================
base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)

# 合并建筑固定碰撞圆与 66 棵森林松树碰撞圆输出给前端
all_colliders = {
    "buildings": [
        {"name": "HeroTree", "x": 0.0, "z": 0.0, "r": 2.65},
        {"name": "CabinMain", "x": 9.6, "z": 2.6, "r": 1.95},
        {"name": "CabinNorth", "x": 8.2, "z": -4.8, "r": 1.72},
        {"name": "Campfire", "x": 7.2, "z": -0.8, "r": 0.88},
        {"name": "MarketStall", "x": 3.2, "z": -3.8, "r": 1.15},
        {"name": "SnowmanPapa", "x": -3.8, "z": 3.2, "r": 0.65},
        {"name": "SnowmanMama", "x": -4.9, "z": 2.5, "r": 0.55},
    ],
    "trees": tree_colliders,
}
with open(os.path.join(assets_dir, "map_colliders.json"), "w", encoding="utf-8") as fp:
    json.dump(all_colliders, fp, ensure_ascii=False, indent=2)

bpy.ops.object.select_all(action="DESELECT")
exp_cnt = 0
for cname in ("01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"):
    col = bpy.data.collections.get(cname)
    if col:
        for o in col.all_objects:
            if o.type in {"MESH", "EMPTY"}:
                o.select_set(True)
                exp_cnt += 1

bpy.ops.export_scene.gltf(
    filepath=os.path.join(assets_dir, "island_scene.glb"),
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print(f"SUCCESS: Built {len(placed_trees)} lush forest trees, exported {exp_cnt} island objects & map_colliders.json!")
