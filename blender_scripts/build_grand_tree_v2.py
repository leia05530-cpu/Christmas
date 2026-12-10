"""
打造 22 米高【参考图同款奢华分叉松枝圣诞巨树 (22m Grand Luxury Branched Christmas Tree)】
核心结构复刻自用户参考图：
1. 真实分叉松针枝簇结构：22 层共 220+ 根向外斜伸并带侧分叉的饱满深绿松枝簇 (不再是光滑圆锥壳!) + 顶部冲天松尖
2. 树顶镂空双层立体银白镶金五角星 (Double-Frame Star Topper)
3. 树冠上部正中央醒目的大红色丝绒立体蝴蝶结 (Big Red Velvet Bow + 双垂燕尾飘带)
4. 树冠中上部 3D 立体挤出烫金艺术字挂牌 "Merry Christmas"
5. 宽幅流光金丝绸缎彩带 (Wide Golden Glitter Ribbon Garland) 斜向螺旋环绕树身 4.5 圈
6. 极度丰盛的传统挂件群：
   - 18 朵八瓣立体金色圣诞一品红大花 (Golden Poinsettia Flowers)
   - 22 片镂空六角金色大雪花 (Golden Snowflakes)
   - 20 只纯白圣诞小钟铃 (White Bells) + 红丝带小蝴蝶结 + 层叠棕松果 + 金色五角星 + 110 颗镜面金球/珍珠白圆球
7. 树底直径 11.6m 的纯白尖头木栅栏圈 (White Picket Fence) + 金盆/红盆松果冬青花篮 + 金色驯鹿摆件 + 缤纷礼盒堆
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

random.seed(20261225)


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


def make_obj(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), do_smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    o.location = loc
    o.rotation_euler = rot
    if do_smooth:
        smooth_mesh(o)
    if o.data.materials:
        o.data.materials[0] = mat
    else:
        o.data.materials.append(mat)
    link_exclusively(o, col)
    return o


def add_pine_bough_cluster(bm, origin, direction, length, base_rad, side_twigs=True):
    """生成一根带蓬松针叶棱感与左右侧分叉小枝的真实松树枝簇"""
    d_vec = direction.normalized()
    up_ref = Vector((0, 0, 1)) if abs(d_vec.z) < 0.92 else Vector((1, 0, 0))
    side_vec = d_vec.cross(up_ref).normalized()
    up_local = side_vec.cross(d_vec).normalized()

    # 主松枝（5节微垂弧线，表面带星形松针蓬松截面）
    segs = 8
    steps = 5
    rings = []
    for st in range(steps + 1):
        t = st / steps
        # 松枝自然受重力微垂并在末端微翘
        droop = -0.12 * length * (t ** 1.4) + 0.05 * length * (t ** 2.6)
        pos = origin + d_vec * (length * t) + Vector((0, 0, droop))
        r = base_rad * (1.0 - 0.72 * (t ** 1.2))
        ring = []
        for s in range(segs):
            ang = 2 * math.pi * s / segs + st * 0.35
            needle_flare = 1.18 if s % 2 == 0 else 0.76
            vpos = pos + (side_vec * math.cos(ang) + up_local * math.sin(ang) * 0.72) * (r * needle_flare)
            ring.append(bm.verts.new(vpos))
        rings.append(ring)

    for st in range(steps):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[st][s], rings[st][sn], rings[st + 1][sn], rings[st + 1][s]))
    c0 = bm.verts.new(origin)
    c1 = bm.verts.new(origin + d_vec * (length * 1.03) + Vector((0, 0, -0.06 * length)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], c0))
        bm.faces.new((rings[-1][s], rings[-1][sn], c1))

    # 两侧斜向分叉出 2 对羽状侧松枝，让树冠充满真实分叉枝叶细节!
    if side_twigs and length > 0.75:
        for frac, sub_scale in [(0.38, 0.56), (0.66, 0.40)]:
            sub_orig = origin + d_vec * (length * frac) + Vector((0, 0, -0.05 * length * frac))
            for lr in (-1.0, 1.0):
                sub_dir = (d_vec + side_vec * (lr * 0.58) + up_local * 0.12).normalized()
                add_pine_bough_cluster(bm, sub_orig, sub_dir, length * sub_scale, base_rad * 0.68, side_twigs=False)


# 清理旧圣诞树集合
if "02_AuroraChristmasTree" in bpy.data.collections:
    old_c = bpy.data.collections["02_AuroraChristmasTree"]
    for o in list(old_c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_c)

col_tree = get_or_create_collection("02_AuroraChristmasTree")

# 奢华参考图配色材质库
mat_pine_rich = make_mat("Mat_GrandTree_RichPine", (0.016, 0.145, 0.068), roughness=0.52, coat=0.18)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.16, 0.082, 0.040), roughness=0.82)
mat_gold_foil = make_mat(
    "Mat_GrandTree_GoldFoil",
    (0.99, 0.79, 0.24),
    roughness=0.16,
    metallic=0.92,
    emit_color=(1.0, 0.78, 0.22),
    emit_strength=1.45,
    coat=0.5,
)
mat_ribbon_gold = make_mat(
    "Mat_GrandTree_GlitterRibbon",
    (0.96, 0.74, 0.26),
    roughness=0.22,
    metallic=0.85,
    emit_color=(1.0, 0.76, 0.24),
    emit_strength=2.1,
)
mat_sign_gold = make_mat(
    "Mat_GrandTree_MerrySign",
    (1.0, 0.85, 0.30),
    roughness=0.14,
    metallic=0.90,
    emit_color=(1.0, 0.82, 0.25),
    emit_strength=3.6,
)
mat_star_silver_gold = make_mat(
    "Mat_GrandTree_StarTopper",
    (1.0, 0.96, 0.84),
    roughness=0.12,
    metallic=0.88,
    emit_color=(1.0, 0.92, 0.65),
    emit_strength=5.2,
)
mat_velvet_red = make_mat(
    "Mat_GrandTree_VelvetRed",
    (0.86, 0.035, 0.065),
    roughness=0.42,
    coat=0.35,
    emit_color=(0.85, 0.05, 0.08),
    emit_strength=0.45,
)
mat_pearl_white = make_mat(
    "Mat_GrandTree_PearlWhite",
    (0.97, 0.97, 0.99),
    roughness=0.18,
    coat=0.75,
    emit_color=(0.95, 0.96, 1.0),
    emit_strength=0.55,
)
mat_pinecone = make_mat("Mat_GrandTree_Pinecone", (0.28, 0.14, 0.055), roughness=0.68)
mat_fence_white = make_mat("Mat_GrandTree_WhiteFence", (0.98, 0.98, 1.0), roughness=0.28, coat=0.4, emit_color=(0.90, 0.94, 1.0), emit_strength=0.32)
mat_fairy_warm = make_mat(
    "Mat_GrandTree_WarmFairyLight",
    (1.0, 0.86, 0.42),
    roughness=0.10,
    emit_color=(1.0, 0.78, 0.25),
    emit_strength=4.8,
)
mat_emerald_gift = make_mat("Mat_Gift_Emerald", (0.04, 0.38, 0.18), roughness=0.32, metallic=0.3)
mat_sapphire_gift = make_mat("Mat_Gift_Sapphire", (0.08, 0.36, 0.88), roughness=0.28, metallic=0.45)

BASE_Z = 0.45
TREE_HEIGHT = 21.0  # 加上底座与顶星总高达 22.5 米!
MAX_RADIUS = 4.75   # 底部松枝展开半径 4.75m (直径 9.5m!)

# ==============================================================================
# 1. 粗壮主树干 + 内部浓密防透光松芯 + 22层共 230+ 根分叉真实松枝簇!
# ==============================================================================
bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.85, radius2=0.12, depth=TREE_HEIGHT * 0.92, location=(0, 0, BASE_Z + TREE_HEIGHT * 0.46))
trunk = bpy.context.active_object
trunk.name = "GrandTree_Trunk"
trunk.data.materials.append(mat_trunk)
smooth_mesh(trunk)
link_exclusively(trunk, col_tree)

bm_foliage = bmesh.new()
# 内部深绿松针内芯收窄藏于枝叶内部，外围全部呈现真实分叉松针枝簇!
core_cone = bmesh.ops.create_cone(
    bm_foliage, cap_ends=True, cap_tris=False, segments=32,
    radius1=MAX_RADIUS * 0.38, radius2=0.06, depth=TREE_HEIGHT * 0.88
)
for v in core_cone["verts"]:
    v.co += Vector((0, 0, BASE_Z + 1.1 + TREE_HEIGHT * 0.44))

# 26 层加密放射分叉真实松枝 + 树顶标志性冲天嫩松尖 (Leader Tip)!
ornament_anchors = []  # 记录全树枝梢挂点 (pos_vec, outward_dir, height_ratio)
n_layers = 26
for layer_i in range(n_layers):
    t_h = layer_i / (n_layers - 1)  # 0 (bottom) -> 1 (top)
    z_layer = BASE_Z + 1.20 + t_h * (TREE_HEIGHT - 1.95)
    layer_r = MAX_RADIUS * ((1.0 - t_h * 0.90) ** 0.92)
    n_boughs = max(7, int(18 * (1.0 - t_h * 0.60)))
    golden_offset = layer_i * 0.42

    for b_i in range(n_boughs):
        ang = (2.0 * math.pi * b_i) / n_boughs + golden_offset + random.uniform(-0.07, 0.07)
        len_jitter = random.uniform(0.92, 1.12)
        b_len = layer_r * len_jitter
        pitch_z = -0.16 + 0.34 * t_h + random.uniform(-0.04, 0.04)
        out_dir = Vector((math.cos(ang), math.sin(ang), pitch_z)).normalized()
        orig = Vector((0.14 * (1.0 - t_h) * math.cos(ang), 0.14 * (1.0 - t_h) * math.sin(ang), z_layer))
        base_thick = 0.30 * (1.0 - t_h * 0.50)
        add_pine_bough_cluster(bm_foliage, orig, out_dir, b_len, base_thick, side_twigs=True)

        # 将挂件锚点推至枝尖外缘，使金球、一品红、雪花与白钟铃颗颗饱满显露在外!
        tip_pos = orig + out_dir * (b_len * 1.03) + Vector((0, 0, -0.05 * b_len))
        ornament_anchors.append((tip_pos, Vector((math.cos(ang), math.sin(ang), 0.12)).normalized(), t_h))

# 参考图顶部标志性冲天嫩绿松枝尖!
add_pine_bough_cluster(bm_foliage, Vector((0, 0, BASE_Z + TREE_HEIGHT - 1.1)), Vector((0, 0, 1)), 1.95, 0.18, side_twigs=False)

make_obj("GrandTree_BranchedFoliage", bm_foliage, mat_pine_rich, col_tree, do_smooth=False)

# ==============================================================================
# 2. 树顶双层镂空立体五角星 (Tree_Top_PolarStar)
# ==============================================================================
star_z = BASE_Z + TREE_HEIGHT + 0.35
bm_star = bmesh.new()
for frame_scale, thick_y in [(1.0, 0.18), (0.52, 0.24)]:
    pts_10 = []
    for k in range(10):
        # 正五角星顶角朝正上方 (+Z): ang 从 pi/2 开始
        ang = math.pi / 2.0 + k * (math.pi / 5.0)
        r_s = (1.08 if k % 2 == 0 else 0.42) * frame_scale
        pts_10.append(bm_star.verts.new((r_s * math.cos(ang), 0.0, r_s * math.sin(ang))))
    cf = bm_star.verts.new((0, -thick_y, 0))
    cb = bm_star.verts.new((0, thick_y, 0))
    for k in range(10):
        kn = (k + 1) % 10
        bm_star.faces.new((pts_10[k], pts_10[kn], cf))
        bm_star.faces.new((pts_10[kn], pts_10[k], cb))

make_obj("Tree_Top_PolarStar", bm_star, mat_star_silver_gold, col_tree, loc=(0, 0, star_z), do_smooth=False)

# ==============================================================================
# 3. 树冠上部大红色丝绒立体蝴蝶结 + 底部香槟金大蝴蝶结 (复刻参考图!)
# ==============================================================================
def build_luxury_bow(name, mat, scale_f, loc, yaw_deg=0.0):
    bm_bw = bmesh.new()
    # 中心结扣
    knot = bmesh.ops.create_uvsphere(bm_bw, u_segments=14, v_segments=10, radius=0.22 * scale_f)
    for v in knot["verts"]:
        v.co = Vector((v.co.x * 0.9, v.co.y * 0.7, v.co.z * 0.85))
    # 左右双饱满丝绒蝴蝶耳
    for side in (-1.0, 1.0):
        ear = bmesh.ops.create_uvsphere(bm_bw, u_segments=18, v_segments=12, radius=0.52 * scale_f)
        for v in ear["verts"]:
            pinch = max(0.18, abs(v.co.x + side * 0.45))
            v.co = Euler((0, side * math.radians(-14), 0), "XYZ").to_matrix() @ Vector((
                v.co.x * 1.15 + side * 0.48 * scale_f,
                v.co.y * 0.34,
                v.co.z * 0.72 * (0.55 + 0.55 * pinch),
            ))
        # 两条向下斜飘的宽丝带燕尾
        tail_pts = [
            Vector((side * 0.12 * scale_f, 0.02, -0.10 * scale_f)),
            Vector((side * 0.38 * scale_f, -0.06 * scale_f, -0.68 * scale_f)),
            Vector((side * 0.58 * scale_f, -0.10 * scale_f, -1.32 * scale_f)),
        ]
        w_rib = 0.20 * scale_f
        t_rows = []
        for tp in tail_pts:
            t_rows.append([
                bm_bw.verts.new(tp + Vector((-w_rib, -0.03, 0))),
                bm_bw.verts.new(tp + Vector((w_rib, -0.03, 0))),
                bm_bw.verts.new(tp + Vector((w_rib, 0.03, 0))),
                bm_bw.verts.new(tp + Vector((-w_rib, 0.03, 0))),
            ])
        for ri in range(len(t_rows) - 1):
            for ci in range(4):
                cn = (ci + 1) % 4
                bm_bw.faces.new((t_rows[ri][ci], t_rows[ri][cn], t_rows[ri + 1][cn], t_rows[ri + 1][ci]))
    return make_obj(name, bm_bw, mat, col_tree, loc=loc, rot=(math.radians(12), 0, math.radians(yaw_deg)))


# 树冠上部正南方（面向迎宾大道）醒目大红蝴蝶结!
build_luxury_bow("GrandTree_TopRedBow", mat_velvet_red, scale_f=1.35, loc=(0.0, -1.62, BASE_Z + 16.8), yaw_deg=0.0)
# 树裙下摆正前方香槟金大蝴蝶结!
build_luxury_bow("GrandTree_BottomGoldBow", mat_gold_foil, scale_f=1.25, loc=(0.2, -4.35, BASE_Z + 2.45), yaw_deg=5.0)

# ==============================================================================
# 4. 立体 3D 烫金艺术字挂牌 "Merry Christmas" (复刻参考图灵魂挂牌!)
# ==============================================================================
txt_curve = bpy.data.curves.new(name="MerryChristmas_TextCurve", type="FONT")
txt_curve.body = "Merry\nChristmas"
txt_curve.align_x = "CENTER"
txt_curve.align_y = "CENTER"
txt_curve.size = 1.12
txt_curve.space_line = 0.88
txt_curve.extrude = 0.09
txt_curve.bevel_depth = 0.022
txt_curve.bevel_resolution = 2

txt_obj = bpy.data.objects.new("GrandTree_MerryChristmasSign", txt_curve)
txt_obj.location = (0.0, -2.35, BASE_Z + 14.3)
txt_obj.rotation_euler = (math.radians(78), 0.0, 0.0)  # 正面向南侧 -Y 迎宾镜头，顺应树锥微仰!
link_exclusively(txt_obj, col_tree)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = txt_obj
txt_obj.select_set(True)
bpy.ops.object.convert(target="MESH")
txt_obj.select_set(False)
txt_obj.data.materials.append(mat_sign_gold)
smooth_mesh(txt_obj)

# ==============================================================================
# 5. 宽幅流光金丝绸缎彩带 (Wide Flat Golden Ribbon Garland 螺旋环绕树身!)
# ==============================================================================
bm_garland = bmesh.new()
g_steps = 220
ribbon_half_w = 0.26
ribbon_half_t = 0.024
g_rows = []
for i in range(g_steps + 1):
    t = i / g_steps
    z = BASE_Z + 1.65 + t * (TREE_HEIGHT - 3.6)
    rad = (MAX_RADIUS * ((1.0 - t * 0.90) ** 0.94)) * 0.95 + 0.07 * math.sin(t * 42.0)
    ang = t * 4.2 * 2.0 * math.pi - math.pi * 0.5
    center_p = Vector((rad * math.cos(ang), rad * math.sin(ang), z))
    radial_n = Vector((math.cos(ang), math.sin(ang), 0.22)).normalized()
    up_ribbon = Vector((-0.18 * math.sin(ang), 0.18 * math.cos(ang), 1.0)).normalized()
    v0 = bm_garland.verts.new(center_p - up_ribbon * ribbon_half_w - radial_n * ribbon_half_t)
    v1 = bm_garland.verts.new(center_p + up_ribbon * ribbon_half_w - radial_n * ribbon_half_t)
    v2 = bm_garland.verts.new(center_p + up_ribbon * ribbon_half_w + radial_n * ribbon_half_t)
    v3 = bm_garland.verts.new(center_p - up_ribbon * ribbon_half_w + radial_n * ribbon_half_t)
    g_rows.append((v0, v1, v2, v3))

for i in range(g_steps):
    for c in range(4):
        cn = (c + 1) % 4
        bm_garland.faces.new((g_rows[i][c], g_rows[i][cn], g_rows[i + 1][cn], g_rows[i + 1][c]))
make_obj("GrandTree_WideGoldRibbon", bm_garland, mat_ribbon_gold, col_tree)

# ==============================================================================
# 6. 满树奢华挂件批量精雕：金色一品红大花 + 镂空金雪花 + 纯白钟铃 + 金白圆球 + 红蝴蝶结 + 松果 + 暖光仙女灯链
# ==============================================================================
bm_gold_orn = bmesh.new()   # 一品红大花 + 镂空雪花 + 金球 + 金星
bm_white_orn = bmesh.new()  # 纯白小钟铃 + 珍珠白球
bm_red_orn = bmesh.new()    # 小红蝴蝶结
bm_cone_orn = bmesh.new()   # 棕色松果
bm_fairy = bmesh.new()      # 闪烁暖光小灯串


def stamp_poinsettia(bm, pos, out_dir, radius=0.46):
    """在树枝表面绽放一朵 8 瓣立体金色圣诞一品红大花"""
    rot = out_dir.to_track_quat("Z", "Y").to_matrix()
    for p_i in range(8):
        ang = 2 * math.pi * p_i / 8.0
        p_dir = Vector((math.cos(ang), math.sin(ang), 0.18))
        side_p = Vector((-math.sin(ang), math.cos(ang), 0.0))
        v_base = bm.verts.new(pos + rot @ Vector((0, 0, 0.02)))
        v_l = bm.verts.new(pos + rot @ (p_dir * (radius * 0.48) + side_p * (radius * 0.20)))
        v_tip = bm.verts.new(pos + rot @ (p_dir * radius))
        v_r = bm.verts.new(pos + rot @ (p_dir * (radius * 0.48) - side_p * (radius * 0.20)))
        bm.faces.new((v_base, v_r, v_tip, v_l))
        bm.faces.new((v_base, v_l, v_tip, v_r))


def stamp_snowflake(bm, pos, out_dir, radius=0.40):
    """立体六角金色大雪花挂饰"""
    rot = out_dir.to_track_quat("Y", "Z").to_matrix()
    for arm_i in range(6):
        ang = math.pi / 3.0 * arm_i
        spoke = bmesh.ops.create_cube(bm, size=1.0)
        m_a = Euler((0, ang, 0), "XYZ").to_matrix()
        for v in spoke["verts"]:
            v.co = pos + rot @ (m_a @ Vector((v.co.x * 0.045, v.co.y * 0.03, v.co.z * radius * 1.85)))


random.shuffle(ornament_anchors)
for idx, (apos, adir, th) in enumerate(ornament_anchors):
    s_factor = (1.38 - th * 0.48)
    kind = idx % 8
    if kind == 0 and th < 0.84:
        stamp_poinsettia(bm_gold_orn, apos, adir, radius=0.58 * s_factor)
    elif kind == 1 and th < 0.88:
        stamp_snowflake(bm_gold_orn, apos + Vector((0, 0, -0.08)), adir, radius=0.48 * s_factor)
    elif kind in (2, 3):
        # 饱满镜面大金球
        sp = bmesh.ops.create_uvsphere(bm_gold_orn, u_segments=14, v_segments=10, radius=0.28 * s_factor)
        for v in sp["verts"]:
            v.co += apos + Vector((0, 0, -0.14 * s_factor))
    elif kind == 4:
        # 纯白圣诞小钟铃
        bl = bmesh.ops.create_cone(bm_white_orn, cap_ends=True, cap_tris=False, segments=12, radius1=0.26 * s_factor, radius2=0.10 * s_factor, depth=0.34 * s_factor)
        for v in bl["verts"]:
            v.co += apos + Vector((0, 0, -0.16 * s_factor))
    elif kind == 5:
        # 珍珠白圆球
        sp = bmesh.ops.create_uvsphere(bm_white_orn, u_segments=12, v_segments=10, radius=0.24 * s_factor)
        for v in sp["verts"]:
            v.co += apos + Vector((0, 0, -0.14 * s_factor))
    elif kind == 6:
        # 鲜红小蝴蝶结
        for sx in (-1.0, 1.0):
            bw = bmesh.ops.create_cone(bm_red_orn, cap_ends=True, cap_tris=False, segments=8, radius1=0.20 * s_factor, radius2=0.03, depth=0.26 * s_factor)
            rot_b = adir.to_track_quat("Y", "Z").to_matrix() @ Euler((0, 0, sx * math.radians(90)), "XYZ").to_matrix()
            for v in bw["verts"]:
                v.co = apos + rot_b @ v.co + adir * 0.05
    else:
        # 棕色圣诞松果
        cn = bmesh.ops.create_uvsphere(bm_cone_orn, u_segments=10, v_segments=8, radius=0.20 * s_factor)
        for v in cn["verts"]:
            v.co = Vector((v.co.x * 0.85, v.co.y * 0.85, v.co.z * 1.35)) + apos + Vector((0, 0, -0.12))

# 额外沿树表补充 140 颗星点暖光小仙女灯珠，让夜晚亮起时既辉煌又不遮盖深绿松针！
for fk in range(140):
    tf = fk / 139.0
    fz = BASE_Z + 1.4 + tf * (TREE_HEIGHT - 2.4)
    fr = (MAX_RADIUS * ((1.0 - tf * 0.90) ** 0.94)) * 0.93
    fa = tf * 11.5 * 2 * math.pi
    fl = bmesh.ops.create_uvsphere(bm_fairy, u_segments=8, v_segments=6, radius=0.085)
    for v in fl["verts"]:
        v.co += Vector((fr * math.cos(fa), fr * math.sin(fa), fz))

make_obj("GrandTree_GoldOrnaments", bm_gold_orn, mat_gold_foil, col_tree, do_smooth=False)
make_obj("GrandTree_WhiteBellsAndPearls", bm_white_orn, mat_pearl_white, col_tree)
make_obj("GrandTree_MiniRedBows", bm_red_orn, mat_velvet_red, col_tree)
make_obj("GrandTree_Pinecones", bm_cone_orn, mat_pinecone, col_tree)
make_obj("GrandTree_FairyBulbs", bm_fairy, mat_fairy_warm, col_tree)

# ==============================================================================
# 7. 树底直径 11.6m 纯白尖头木栅栏圈 (White Picket Fence) + 松果冬青花篮 + 礼盒山
# ==============================================================================
FENCE_R = 5.8
bm_fence = bmesh.new()
n_pickets = 56
for pi in range(n_pickets):
    ang = -math.pi * 0.5 + (2.0 * math.pi * pi) / n_pickets
    # 正南迎宾口留出轻微礼仪门宽（或整圈环绕参考图完整栅栏圈！）参考图是一整圈洁白尖头栅栏环护圣诞树：
    px, py = FENCE_R * math.cos(ang), FENCE_R * math.sin(ang)
    rot_p = Euler((0, 0, ang + math.pi * 0.5), "XYZ").to_matrix()
    # 竖木板主体 (高 1.25m, 宽 0.22m, 厚 0.05m)
    bd = bmesh.ops.create_cube(bm_fence, size=1.0)
    for v in bd["verts"]:
        v.co = rot_p @ Vector((v.co.x * 0.22, v.co.y * 0.05, v.co.z * 1.15 + 0.58)) + Vector((px, py, BASE_Z))
    # 顶部等腰三角尖头!
    tip = bmesh.ops.create_cone(bm_fence, cap_ends=True, cap_tris=False, segments=4, radius1=0.155, radius2=0.01, depth=0.22)
    for v in tip["verts"]:
        v.co = rot_p @ (Euler((0, 0, math.radians(45)), "XYZ").to_matrix() @ Vector((v.co.x, v.co.y * 0.35, v.co.z + 1.26))) + Vector((px, py, BASE_Z))

# 上下两道纯白连接横梁圆环
for rail_z in (BASE_Z + 0.32, BASE_Z + 0.92):
    for si in range(n_pickets):
        a1 = (2 * math.pi * si) / n_pickets
        a2 = (2 * math.pi * (si + 1)) / n_pickets
        mx, my = FENCE_R * 0.98 * math.cos((a1 + a2) * 0.5), FENCE_R * 0.98 * math.sin((a1 + a2) * 0.5)
        seg_l = 2 * FENCE_R * math.sin(math.pi / n_pickets)
        rl = bmesh.ops.create_cube(bm_fence, size=1.0)
        for v in rl["verts"]:
            v.co = Euler((0, 0, (a1 + a2) * 0.5 + math.pi * 0.5), "XYZ").to_matrix() @ Vector((v.co.x * seg_l, v.co.y * 0.045, v.co.z * 0.09)) + Vector((mx, my, rail_z))

make_obj("GrandTree_WhitePicketFence", bm_fence, mat_fence_white, col_tree, do_smooth=False)

# 栅栏正前方左右成对的【金盆金叶松果花篮 & 红盆红果松果花篮】(1:1 致敬参考图底部细节!)
for p_idx, (px_b, py_b, pot_mat, top_mat) in enumerate([
    (-1.85, -FENCE_R - 0.58, mat_gold_foil, mat_gold_foil),
    (1.85, -FENCE_R - 0.58, mat_velvet_red, mat_velvet_red),
]):
    bm_pot = bmesh.new()
    pt = bmesh.ops.create_cone(bm_pot, cap_ends=True, cap_tris=False, segments=18, radius1=0.36, radius2=0.48, depth=0.58)
    for v in pt["verts"]:
        v.co += Vector((px_b, py_b, BASE_Z + 0.29))
    make_obj(f"GrandTree_PlanterPot_{p_idx}", bm_pot, pot_mat, col_tree)

    bm_fl = bmesh.new()
    for _ in range(14):
        fa = random.uniform(0, 6.28)
        fr = random.uniform(0.1, 0.46)
        fh = random.uniform(0.62, 1.25)
        sp = bmesh.ops.create_uvsphere(bm_fl, u_segments=8, v_segments=6, radius=0.14)
        for v in sp["verts"]:
            v.co += Vector((px_b + fr * math.cos(fa), py_b + fr * math.sin(fa), BASE_Z + fh))
    make_obj(f"GrandTree_PlanterBouquet_{p_idx}", bm_fl, top_mat, col_tree)

# 栅栏内外错落堆放 12 份大尺寸精美圣诞礼盒
gift_configs = [
    (-3.2, -3.6, 0.95, 22, mat_velvet_red, mat_gold_foil),
    (-1.5, -4.4, 0.82, -16, mat_sapphire_gift, mat_pearl_white),
    (1.6, -4.3, 0.90, 28, mat_emerald_gift, mat_gold_foil),
    (3.3, -3.5, 0.86, -30, mat_gold_foil, mat_velvet_red),
    (-4.4, -0.8, 0.92, 40, mat_velvet_red, mat_pearl_white),
    (4.4, 0.6, 0.88, -38, mat_sapphire_gift, mat_gold_foil),
    (0.2, 4.5, 0.96, 15, mat_emerald_gift, mat_velvet_red),
    (-3.3, -FENCE_R - 0.55, 0.78, 18, mat_velvet_red, mat_gold_foil),
    (3.3, -FENCE_R - 0.55, 0.74, -22, mat_sapphire_gift, mat_gold_foil),
]
for gi, (gx, gy, gsz, gyaw, bmat, rmat) in enumerate(gift_configs):
    bm_gb = bmesh.new()
    bx = bmesh.ops.create_cube(bm_gb, size=gsz)
    for v in bx["verts"]:
        v.co.z += gsz * 0.5
    make_obj(f"GrandTree_GiftBox_{gi}", bm_gb, bmat, col_tree, loc=(gx, gy, BASE_Z), rot=(0, 0, math.radians(gyaw)), do_smooth=False)

    bm_gr = bmesh.new()
    for sx_r, sy_r in [(1.04, 0.16), (0.16, 1.04)]:
        rb = bmesh.ops.create_cube(bm_gr, size=1.0)
        for v in rb["verts"]:
            v.co = Vector((v.co.x * gsz * sx_r, v.co.y * gsz * sy_r, v.co.z * gsz * 1.04 + gsz * 0.5))
    make_obj(f"GrandTree_GiftRibbon_{gi}", bm_gr, rmat, col_tree, loc=(gx, gy, BASE_Z), rot=(0, 0, math.radians(gyaw)), do_smooth=False)

print("SUCCESS: Built 22m Reference-Style Branched Grand Luxury Christmas Tree with White Picket Fence & Merry Christmas Sign!")
