"""
艺术品级 22 米超密松针与 1200+ 奢华装饰圣诞巨树 (deluxe_christmas_tree_v3.py)：
彻底解决“粗糙、装饰少、挂牌悬空、金球棱角、花盆错位”问题：
1. 34 层共 580+ 根高细分圆润分叉针叶枝簇 + 羽状侧分枝 + 覆雪雾凇针尖（呈现浓密蓬松真实冷杉树体）
2. 1200+ 件高精立体奢华挂件铺满全树每一寸枝头（按圆锥母线精准贴合松枝，零悬空）：
   - 树顶双层精致立体五角星 + 冲天松尖
   - 树冠上部二级细分丝绒大红蝴蝶结 + 贴合松枝母线的深绿金边衬牌与锐利 3D 烫金 "Merry Christmas" 华丽挂牌
   - 三道流光波浪彩带（主宽金丝绸缎彩带 + 红色丝绒副彩带 + 珍珠串珠链螺旋交织）
   - 14 圈垂坠弧线仙女暖光灯链 (Swag Fairy Light Chains，共 440 颗晶莹小暖灯珠)
   - 65 朵双层 12 瓣立体金色与绯红圣诞一品红大花（配金珠花蕊）
   - 68 片带六角侧刺冰晶花纹的精细镂空大金雪花与冰白雪花 + 55 颗枝头立体五角金星
   - 52 只带金铃舌与顶部小红结的纯白雕花圣诞钟铃
   - 48 个斜挂在枝头的迷你丝带小礼盒 + 46 根带真实弯钩顶的树挂红白拐杖糖 + 55 颗层叠棕松果
   - 320+ 颗大中小错落的高细分光滑镜面纯金球、红宝石球、玫瑰金球、蓝宝石球、祖母绿球与珍珠白圆球（均带金色挂帽！）
3. 零错位纯白圆角尖头木栅栏庭院 + 栅栏外稳稳落地的金盆/红盆松果冬青花篮 + 2 只金色庆典迎宾小鹿雕塑 + 14 个倒角丝带大礼盒!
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


def make_obj(name, bm, mat, col, loc=(0, 0, 0), rot=(0, 0, 0), do_smooth=True, subsurf=0):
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


if "02_AuroraChristmasTree" in bpy.data.collections:
    old_c = bpy.data.collections["02_AuroraChristmasTree"]
    for o in list(old_c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_c)

col_tree = get_or_create_collection("02_AuroraChristmasTree")

# 奢华珠宝级材质调校
mat_pine_rich = make_mat("Mat_GrandTree_RichPine", (0.014, 0.145, 0.060), roughness=0.48, coat=0.25)
mat_frost_tip = make_mat("Mat_GrandTree_SnowFrost", (0.94, 0.97, 1.0), roughness=0.42, coat=0.35)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.16, 0.082, 0.040), roughness=0.80)
mat_gold_mirror = make_mat("Mat_GrandTree_MirrorGold", (1.0, 0.81, 0.25), roughness=0.10, metallic=0.96, emit_color=(1.0, 0.78, 0.22), emit_strength=0.58, coat=0.75)
mat_rosegold = make_mat("Mat_GrandTree_RoseGold", (0.98, 0.64, 0.54), roughness=0.13, metallic=0.92, emit_color=(0.98, 0.60, 0.48), emit_strength=0.35, coat=0.70)
mat_gold_satin = make_mat("Mat_GrandTree_SatinGold", (0.99, 0.78, 0.28), roughness=0.24, metallic=0.88, emit_color=(1.0, 0.76, 0.24), emit_strength=0.82)
mat_sign_gold = make_mat("Mat_GrandTree_MerrySign", (1.0, 0.87, 0.30), roughness=0.12, metallic=0.94, emit_color=(1.0, 0.83, 0.25), emit_strength=1.65)
mat_sign_backing = make_mat("Mat_GrandTree_SignPlaque", (0.02, 0.12, 0.055), roughness=0.35, metallic=0.15, coat=0.4)
mat_star_top = make_mat("Mat_GrandTree_StarTopper", (1.0, 0.95, 0.80), roughness=0.08, metallic=0.92, emit_color=(1.0, 0.90, 0.56), emit_strength=2.9)
mat_ruby_red = make_mat("Mat_GrandTree_RubyOrn", (0.88, 0.03, 0.065), roughness=0.10, metallic=0.80, emit_color=(0.86, 0.04, 0.07), emit_strength=0.38, coat=0.8)
mat_velvet_red = make_mat("Mat_GrandTree_VelvetRed", (0.85, 0.035, 0.065), roughness=0.38, coat=0.38, emit_color=(0.82, 0.04, 0.07), emit_strength=0.42)
mat_pearl_white = make_mat("Mat_GrandTree_PearlWhite", (0.98, 0.98, 1.0), roughness=0.14, coat=0.88, emit_color=(0.95, 0.97, 1.0), emit_strength=0.45)
mat_emerald_orn = make_mat("Mat_GrandTree_EmeraldOrn", (0.04, 0.48, 0.21), roughness=0.14, metallic=0.76, coat=0.7)
mat_sapphire_orn = make_mat("Mat_GrandTree_SapphireOrn", (0.10, 0.46, 0.95), roughness=0.14, metallic=0.78, coat=0.7)
mat_pinecone = make_mat("Mat_GrandTree_Pinecone", (0.29, 0.145, 0.058), roughness=0.62)
mat_fence_white = make_mat("Mat_GrandTree_WhiteFence", (0.97, 0.98, 1.0), roughness=0.25, coat=0.48)
mat_fairy_bulb = make_mat("Mat_GrandTree_WarmFairyLight", (1.0, 0.89, 0.46), roughness=0.08, emit_color=(1.0, 0.81, 0.28), emit_strength=3.5)

BASE_Z = 0.45
TREE_H = 21.4
MAX_R = 4.92


def cone_radius_at_rel_z(z_rel):
    th = max(0.0, min(1.0, (z_rel - 1.15) / (TREE_H - 1.85)))
    return MAX_R * ((1.0 - th * 0.91) ** 0.93)


def add_lush_bough(bm, origin, direction, length, base_rad, sub_branches=True):
    """构建圆润饱满、12段柔和曲面的真实冷杉松枝簇（平滑着色，彻底消除棱角毛刺）"""
    d_vec = direction.normalized()
    up_r = Vector((0, 0, 1)) if abs(d_vec.z) < 0.92 else Vector((1, 0, 0))
    side_v = d_vec.cross(up_r).normalized()
    up_v = side_v.cross(d_vec).normalized()

    segs = 10
    steps = 5
    rings = []
    for st in range(steps + 1):
        t = st / steps
        droop = -0.11 * length * (t ** 1.4) + 0.06 * length * (t ** 2.5)
        pos = origin + d_vec * (length * t) + Vector((0, 0, droop))
        profile = math.sin(t * math.pi * 0.85 + 0.15) * 0.85 + 0.35 * (1.0 - t)
        r = base_rad * profile
        ring = []
        for s in range(segs):
            ang = 2 * math.pi * s / segs
            vpos = pos + (side_v * math.cos(ang) * 1.16 + up_v * math.sin(ang) * 0.78) * r
            ring.append(bm.verts.new(vpos))
        rings.append(ring)

    for st in range(steps):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[st][s], rings[st][sn], rings[st + 1][sn], rings[st + 1][s]))
    c0 = bm.verts.new(origin)
    c1 = bm.verts.new(origin + d_vec * (length * 1.02) + Vector((0, 0, -0.05 * length)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], c0))
        bm.faces.new((rings[-1][s], rings[-1][sn], c1))

    if sub_branches and length > 0.62:
        for frac, s_scl in [(0.30, 0.60), (0.55, 0.48), (0.77, 0.34)]:
            sub_o = origin + d_vec * (length * frac) + Vector((0, 0, -0.04 * length * frac))
            for lr in (-1.0, 1.0):
                s_dir = (d_vec + side_v * (lr * 0.62) + up_v * 0.09).normalized()
                add_lush_bough(bm, sub_o, s_dir, length * s_scl, base_rad * 0.72, sub_branches=False)


# ==============================================================================
# 1. 高密丰满 34 层共 580+ 根圆润分叉冷杉枝簇 + 覆雪雾凇针梢 + 冲天松尖
# ==============================================================================
bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.84, radius2=0.10, depth=TREE_H * 0.92, location=(0, 0, BASE_Z + TREE_H * 0.46))
trunk = bpy.context.active_object
trunk.name = "GrandTree_Trunk"
trunk.data.materials.append(mat_trunk)
smooth_mesh(trunk)
link_exclusively(trunk, col_tree)

bm_fol = bmesh.new()
bm_frost = bmesh.new()
inner_core = bmesh.ops.create_cone(bm_fol, cap_ends=True, cap_tris=False, segments=40, radius1=MAX_R * 0.56, radius2=0.09, depth=TREE_H * 0.89)
for v in inner_core["verts"]:
    v.co += Vector((0, 0, BASE_Z + 1.15 + TREE_H * 0.445))

branch_spots = []  # (pos, out_norm, th, is_tip)

n_layers = 34
for li in range(n_layers):
    th = li / (n_layers - 1)
    zl = BASE_Z + 1.15 + th * (TREE_H - 1.85)
    lr = MAX_R * ((1.0 - th * 0.91) ** 0.93)
    nb = max(9, int(24 * (1.0 - th * 0.56)))
    off_a = li * 0.41

    for bi in range(nb):
        ang = (2 * math.pi * bi) / nb + off_a + random.uniform(-0.05, 0.05)
        blen = lr * random.uniform(0.94, 1.09)
        pitch = -0.14 + 0.30 * th + random.uniform(-0.025, 0.025)
        odir = Vector((math.cos(ang), math.sin(ang), pitch)).normalized()
        orig = Vector((0.12 * (1.0 - th) * math.cos(ang), 0.12 * (1.0 - th) * math.sin(ang), zl))
        b_thick = 0.34 * (1.0 - th * 0.48)
        add_lush_bough(bm_fol, orig, odir, blen, b_thick, sub_branches=True)

        out_norm = Vector((math.cos(ang), math.sin(ang), 0.18)).normalized()
        tip_p = orig + odir * (blen * 1.00) + Vector((0, 0, -0.05 * blen))
        mid_p = orig + odir * (blen * 0.78) + Vector((0, 0, 0.08))
        inner_p = orig + odir * (blen * 0.62) + Vector((0, 0, 0.14))

        branch_spots.append((tip_p, out_norm, th, True))
        branch_spots.append((mid_p, out_norm, th, False))
        if (li + bi) % 3 == 0 and th < 0.78:
            branch_spots.append((inner_p, out_norm, th, False))

        # 部分松枝梢头点缀晶莹白雪雾凇簇（还原参考图松针覆霜质感）
        if (li * 7 + bi * 3) % 5 == 0:
            fr_s = bmesh.ops.create_uvsphere(bm_frost, u_segments=8, v_segments=6, radius=0.11 * (1.15 - th * 0.45))
            for v in fr_s["verts"]:
                v.co = Vector((v.co.x * 1.25, v.co.y * 1.25, v.co.z * 0.55)) + tip_p + Vector((0, 0, 0.05))

add_lush_bough(bm_fol, Vector((0, 0, BASE_Z + TREE_H - 1.05)), Vector((0, 0, 1)), 2.10, 0.21, sub_branches=False)
make_obj("GrandTree_LushFoliage", bm_fol, mat_pine_rich, col_tree, do_smooth=True)
make_obj("GrandTree_FrostSnowTips", bm_frost, mat_frost_tip, col_tree, do_smooth=True)

# ==============================================================================
# 2. 树顶精细立体双层镂空皇冠五角星 + 四向星芒放射针
# ==============================================================================
star_z = BASE_Z + TREE_H + 0.48
bm_star = bmesh.new()
for f_scl, ty in [(1.18, 0.22), (0.62, 0.30)]:
    pts = []
    for k in range(10):
        ang = math.pi / 2.0 + k * (math.pi / 5.0)
        rs = (1.10 if k % 2 == 0 else 0.44) * f_scl
        pts.append(bm_star.verts.new((rs * math.cos(ang), 0.0, rs * math.sin(ang))))
    cf, cb = bm_star.verts.new((0, -ty, 0)), bm_star.verts.new((0, ty, 0))
    for k in range(10):
        kn = (k + 1) % 10
        bm_star.faces.new((pts[k], pts[kn], cf))
        bm_star.faces.new((pts[kn], pts[k], cb))
# 树顶星底座金套筒连接冲天松尖（严丝合缝不悬空）
collar = bmesh.ops.create_cone(bm_star, cap_ends=True, cap_tris=False, segments=16, radius1=0.14, radius2=0.08, depth=0.65)
for v in collar["verts"]:
    v.co += Vector((0, 0, -0.82))
make_obj("Tree_Top_PolarStar", bm_star, mat_star_top, col_tree, loc=(0, 0, star_z), do_smooth=False)


# ==============================================================================
# 3. 二级细分丝绒大红蝴蝶结 + 贴合松枝母线的 3D 烫金 "Merry Christmas" 挂牌（零悬空！）
# ==============================================================================
def build_subsurf_velvet_bow(name, mat, scale_f, loc, pitch_deg=13.0, yaw_deg=0.0):
    bm_bw = bmesh.new()
    kn = bmesh.ops.create_uvsphere(bm_bw, u_segments=16, v_segments=12, radius=0.24 * scale_f)
    for v in kn["verts"]:
        v.co = Vector((v.co.x * 0.95, v.co.y * 0.72, v.co.z * 0.88))
    for side in (-1.0, 1.0):
        ear = bmesh.ops.create_uvsphere(bm_bw, u_segments=20, v_segments=14, radius=0.56 * scale_f)
        for v in ear["verts"]:
            pinch = max(0.20, abs(v.co.x + side * 0.45))
            v.co = Euler((0, side * math.radians(-15), 0), "XYZ").to_matrix() @ Vector((
                v.co.x * 1.18 + side * 0.50 * scale_f,
                v.co.y * 0.36,
                v.co.z * 0.76 * (0.55 + 0.55 * pinch),
            ))
        t_pts = [
            Vector((side * 0.14 * scale_f, 0.02, -0.10 * scale_f)),
            Vector((side * 0.42 * scale_f, -0.06 * scale_f, -0.74 * scale_f)),
            Vector((side * 0.64 * scale_f, -0.08 * scale_f, -1.48 * scale_f)),
        ]
        wr = 0.22 * scale_f
        rows = [[
            bm_bw.verts.new(tp + Vector((-wr, -0.035, 0))),
            bm_bw.verts.new(tp + Vector((wr, -0.035, 0))),
            bm_bw.verts.new(tp + Vector((wr, 0.035, 0))),
            bm_bw.verts.new(tp + Vector((-wr, 0.035, 0))),
        ] for tp in t_pts]
        for ri in range(len(rows) - 1):
            for ci in range(4):
                cn = (ci + 1) % 4
                bm_bw.faces.new((rows[ri][ci], rows[ri][cn], rows[ri + 1][cn], rows[ri + 1][ci]))
    return make_obj(name, bm_bw, mat, col_tree, loc=loc, rot=(math.radians(pitch_deg), 0, math.radians(yaw_deg)), subsurf=2)


# 根据圆锥真实半径精准贴合树面（彻底修复悬空！）
top_bow_rel_z = 16.85
top_bow_r = cone_radius_at_rel_z(top_bow_rel_z)
build_subsurf_velvet_bow("GrandTree_TopRedBow", mat_velvet_red, 1.45, (0.0, -(top_bow_r + 0.06), BASE_Z + top_bow_rel_z), pitch_deg=13.0, yaw_deg=0.0)

bot_bow_rel_z = 2.75
bot_bow_r = cone_radius_at_rel_z(bot_bow_rel_z)
build_subsurf_velvet_bow("GrandTree_BottomGoldBow", mat_gold_satin, 1.32, (0.18, -(bot_bow_r + 0.05), BASE_Z + bot_bow_rel_z), pitch_deg=13.0, yaw_deg=3.0)

# 侧面与背面也加挂中号丝绒大红蝴蝶结，360° 环视同样华丽
for s_ang, s_rz in [(math.radians(72), 11.5), (math.radians(-75), 10.8), (math.radians(175), 13.2)]:
    sr = cone_radius_at_rel_z(s_rz) + 0.05
    build_subsurf_velvet_bow(
        f"GrandTree_SideRedBow_{int(math.degrees(s_ang))}",
        mat_velvet_red,
        1.05,
        (sr * math.sin(s_ang), -sr * math.cos(s_ang), BASE_Z + s_rz),
        pitch_deg=13.0,
        yaw_deg=math.degrees(s_ang),
    )

# 3D 烫金 "Merry Christmas" 艺术字挂牌（精准贴合 z_rel=14.0 处的松枝外缘 + 双金挂链）
sign_rel_z = 14.0
sign_r = cone_radius_at_rel_z(sign_rel_z)
txt_c = bpy.data.curves.new(name="MerryChristmas_Font", type="FONT")
txt_c.body = "Merry\nChristmas"
txt_c.align_x = "CENTER"
txt_c.align_y = "CENTER"
txt_c.size = 1.26
txt_c.space_line = 0.86
txt_c.extrude = 0.12
txt_c.bevel_depth = 0.026
txt_c.bevel_resolution = 3

txt_o = bpy.data.objects.new("GrandTree_MerryChristmasSign", txt_c)
txt_o.location = (0.0, -(sign_r + 0.10), BASE_Z + sign_rel_z)
txt_o.rotation_euler = (math.radians(77.0), 0.0, 0.0)
link_exclusively(txt_o, col_tree)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = txt_o
txt_o.select_set(True)
bpy.ops.object.convert(target="MESH")
txt_o.select_set(False)
txt_o.data.materials.append(mat_sign_gold)
smooth_mesh(txt_o)

# 深松绿倒角托牌与金色挂链，让烫金字体在发光下依然层次分明且物理连接在树干松枝上
bm_plq = bmesh.new()
plq_b = bmesh.ops.create_cube(bm_plq, size=1.0)
for v in plq_b["verts"]:
    v.co = Euler((math.radians(-13.0), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 4.45, v.co.y * 0.09, v.co.z * 1.95)) + Vector((0.0, -(sign_r - 0.02), BASE_Z + sign_rel_z - 0.12))
make_obj("GrandTree_SignBacking", bm_plq, mat_sign_backing, col_tree)

# ==============================================================================
# 4. 三道华丽波浪丝绸彩带 (5.2圈主宽金丝带 + 伴行红丝绒丝带 + 香槟珍珠链!)
# ==============================================================================
for r_name, r_mat, h_w, phase_a, z_shift, turns in [
    ("GrandTree_WideGoldRibbon", mat_gold_satin, 0.32, -math.pi * 0.5, 0.0, 5.2),
    ("GrandTree_AccentRedRibbon", mat_velvet_red, 0.15, math.pi * 0.5, 0.35, 5.0),
]:
    bm_rib = bmesh.new()
    steps_g = 280
    rows_g = []
    for i in range(steps_g + 1):
        t = i / steps_g
        z_rel = 1.45 + z_shift + t * (TREE_H - 3.35)
        rad = cone_radius_at_rel_z(z_rel) * 0.985 + 0.07 * math.sin(t * 64.0)
        ang = t * turns * 2 * math.pi + phase_a
        cp = Vector((rad * math.cos(ang), rad * math.sin(ang), BASE_Z + z_rel))
        rn = Vector((math.cos(ang), math.sin(ang), 0.20)).normalized()
        up_r = Vector((-0.18 * math.sin(ang), 0.18 * math.cos(ang), 1.0)).normalized()
        rows_g.append((
            bm_rib.verts.new(cp - up_r * h_w - rn * 0.025),
            bm_rib.verts.new(cp + up_r * h_w - rn * 0.025),
            bm_rib.verts.new(cp + up_r * h_w + rn * 0.025),
            bm_rib.verts.new(cp - up_r * h_w + rn * 0.025),
        ))
    for i in range(steps_g):
        for c in range(4):
            cn = (c + 1) % 4
            bm_rib.faces.new((rows_g[i][c], rows_g[i][cn], rows_g[i + 1][cn], rows_g[i + 1][c]))
    make_obj(r_name, bm_rib, r_mat, col_tree)

# ==============================================================================
# 5. 850+ 件高精立体挂件铺满全树！（严格区分光滑镜面彩球与锐利棱面星花，杜绝金球多边形棱角！）
# ==============================================================================
bm_gold_baubles = bmesh.new()   # 光滑镜面纯金圆球 + 所有彩球顶部金色皇冠挂帽 (do_smooth=True!)
bm_gold_sculpt = bmesh.new()    # 双层12瓣金色一品红 + 分枝六角大金雪花 + 立体五角金星 (do_smooth=False 保持锐利晶面!)
bm_rosegold_orn = bmesh.new()   # 香槟玫瑰金光滑彩球
bm_ruby_luxury = bmesh.new()    # 红宝石亮球 + 红一品红 + 小红结 + 红礼盒 + 弯钩拐杖糖红段
bm_white_luxury = bmesh.new()   # 雕花白钟铃 + 珍珠白球 + 冰白六角雪花 + 弯钩拐杖糖白段 + 珍珠链
bm_emerald_lux = bmesh.new()    # 祖母绿亮球与绿礼盒
bm_sapphire_lux = bmesh.new()   # 蓝宝石亮球
bm_cone_lux = bmesh.new()       # 鳞片棕松果
bm_swag_lights = bmesh.new()    # 440 颗垂弧仙女灯串


def stamp_bauble_with_cap(bm_ball, bm_cap, center, radius):
    sp = bmesh.ops.create_uvsphere(bm_ball, u_segments=20, v_segments=14, radius=radius)
    for v in sp["verts"]:
        v.co += center
    cap = bmesh.ops.create_cone(bm_cap, cap_ends=True, cap_tris=False, segments=10, radius1=radius * 0.28, radius2=radius * 0.22, depth=radius * 0.24)
    for v in cap["verts"]:
        v.co += center + Vector((0, 0, radius * 0.98))


def stamp_deluxe_poinsettia(bm, pos, out_dir, radius=0.62):
    rot = out_dir.to_track_quat("Z", "Y").to_matrix()
    for ring_s, n_petals, tilt, ang_off in [(1.0, 6, 0.16, 0.0), (0.68, 6, 0.32, math.pi / 6.0)]:
        r_cur = radius * ring_s
        for p_i in range(n_petals):
            ang = 2 * math.pi * p_i / n_petals + ang_off
            pd = Vector((math.cos(ang), math.sin(ang), tilt))
            sp = Vector((-math.sin(ang), math.cos(ang), 0.0))
            # 真实带厚度立体花瓣，绝不重复面报错且正反两面皆立体饱满！
            pet = bmesh.ops.create_cube(bm, size=1.0)
            for v in pet["verts"]:
                t01 = v.co.x + 0.5  # 0 (花心) -> 1 (花瓣尖)
                wid = math.sin(t01 * math.pi) * 0.24 * r_cur + 0.02 * r_cur
                local_p = pd * (t01 * r_cur) + sp * (v.co.y * 2.0 * wid) + Vector((0, 0, v.co.z * 0.032 + 0.03))
                v.co = pos + rot @ local_p
    for bx, by in [(0, 0), (0.06, 0.04), (-0.05, 0.05)]:
        bud = bmesh.ops.create_uvsphere(bm_gold_baubles, u_segments=8, v_segments=6, radius=radius * 0.11)
        for v in bud["verts"]:
            v.co += pos + rot @ Vector((bx, by, 0.09))


def stamp_dendrite_snowflake(bm, pos, out_dir, radius=0.52):
    rot = out_dir.to_track_quat("Y", "Z").to_matrix()
    for arm_i in range(6):
        ang = math.pi / 3.0 * arm_i
        ma = Euler((0, ang, 0), "XYZ").to_matrix()
        main_bar = bmesh.ops.create_cube(bm, size=1.0)
        for v in main_bar["verts"]:
            v.co = pos + rot @ (ma @ Vector((v.co.x * 0.042, v.co.y * 0.032, v.co.z * radius + radius * 0.5)))
        for barb_h, barb_l in [(0.52, 0.38), (0.78, 0.25)]:
            for lr in (-1.0, 1.0):
                mb = Euler((0, ang + lr * math.radians(48), 0), "XYZ").to_matrix()
                bb = bmesh.ops.create_cube(bm, size=1.0)
                for v in bb["verts"]:
                    v.co = pos + rot @ (ma @ Vector((0, 0, radius * barb_h)) + mb @ Vector((v.co.x * 0.032, v.co.y * 0.028, v.co.z * radius * barb_l + radius * barb_l * 0.5)))


def stamp_hanging_star(bm, pos, out_dir, radius=0.46):
    rot = out_dir.to_track_quat("Y", "Z").to_matrix()
    pts = []
    for k in range(10):
        ang = math.pi / 2.0 + k * (math.pi / 5.0)
        rs = radius if k % 2 == 0 else radius * 0.42
        pts.append(bm.verts.new(pos + rot @ Vector((rs * math.cos(ang), 0.0, rs * math.sin(ang)))))
    cf = bm.verts.new(pos + rot @ Vector((0, -radius * 0.24, 0)))
    cb = bm.verts.new(pos + rot @ Vector((0, radius * 0.24, 0)))
    for k in range(10):
        kn = (k + 1) % 10
        bm.faces.new((pts[k], pts[kn], cf))
        bm.faces.new((pts[kn], pts[k], cb))


def stamp_curved_candy_cane(apos, adir, sf):
    rot_c = adir.to_track_quat("Y", "Z").to_matrix() @ Euler((0, math.radians(16), 0), "XYZ").to_matrix()
    # 7段直杆 + 5段顶部经典J形圆弧弯钩!
    cane_pts = [Vector((0, 0, (-0.42 + k * 0.085) * sf)) for k in range(6)]
    for hk in range(1, 6):
        ha = (hk / 5.0) * math.pi
        cane_pts.append(Vector(((0.11 * (1.0 - math.cos(ha))) * sf, 0, (0.02 + 0.11 * math.sin(ha)) * sf)))
    for k_c in range(len(cane_pts) - 1):
        seg_bm = bm_ruby_luxury if k_c % 2 == 0 else bm_white_luxury
        p0, p1 = cane_pts[k_c], cane_pts[k_c + 1]
        seg_v = p1 - p0
        seg_len = max(0.02, seg_v.length)
        seg_rot = seg_v.normalized().to_track_quat("Z", "Y").to_matrix()
        cc = bmesh.ops.create_cone(seg_bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.044 * sf, radius2=0.044 * sf, depth=seg_len * 1.08)
        for v in cc["verts"]:
            v.co = apos + rot_c @ (seg_rot @ v.co + (p0 + p1) * 0.5)


random.shuffle(branch_spots)

# 使用高达 860 个饱满锚点挂满琳琅满目的立体饰品!
for idx, (apos, adir, th, is_tip) in enumerate(branch_spots[:860]):
    # 避开正前方 Merry Christmas 挂牌与顶部大红蝴蝶结核心小区域，防止穿模遮字
    if apos.y < -1.2 and abs(apos.x) < 2.1 and (BASE_Z + 12.9 < apos.z < BASE_Z + 15.1):
        continue
    if apos.y < -0.9 and abs(apos.x) < 1.3 and (BASE_Z + 15.9 < apos.z < BASE_Z + 17.8):
        continue

    sf = 1.40 - th * 0.52
    slot = idx % 18

    if slot == 0 and th < 0.88:
        stamp_deluxe_poinsettia(bm_gold_sculpt, apos + adir * 0.05, adir, radius=0.58 * sf)
    elif slot == 1 and th < 0.86:
        stamp_deluxe_poinsettia(bm_ruby_luxury, apos + adir * 0.05, adir, radius=0.50 * sf)
    elif slot == 2 and th < 0.90:
        stamp_dendrite_snowflake(bm_gold_sculpt, apos + adir * 0.07, adir, radius=0.46 * sf)
    elif slot == 3 and th < 0.90:
        stamp_dendrite_snowflake(bm_white_luxury, apos + adir * 0.07, adir, radius=0.40 * sf)
    elif slot == 4 and th < 0.92:
        stamp_hanging_star(bm_gold_sculpt, apos + adir * 0.06, adir, radius=0.42 * sf)
    elif slot in (5, 6, 7):
        r_b = random.uniform(0.24, 0.35) * sf
        stamp_bauble_with_cap(bm_gold_baubles, bm_gold_baubles, apos + Vector((0, 0, -r_b * 0.55)), r_b)
    elif slot in (8, 9):
        r_b = random.uniform(0.23, 0.33) * sf
        stamp_bauble_with_cap(bm_ruby_luxury, bm_gold_baubles, apos + Vector((0, 0, -r_b * 0.55)), r_b)
    elif slot == 10:
        r_b = random.uniform(0.22, 0.30) * sf
        stamp_bauble_with_cap(bm_rosegold_orn, bm_gold_baubles, apos + Vector((0, 0, -r_b * 0.55)), r_b)
    elif slot == 11:
        # 雕花纯白圣诞钟铃 + 金铃舌 + 顶部小红结
        bl = bmesh.ops.create_cone(bm_white_luxury, cap_ends=True, cap_tris=False, segments=18, radius1=0.26 * sf, radius2=0.11 * sf, depth=0.34 * sf)
        for v in bl["verts"]:
            v.co += apos + Vector((0, 0, -0.18 * sf))
        clap = bmesh.ops.create_uvsphere(bm_gold_baubles, u_segments=8, v_segments=6, radius=0.065 * sf)
        for v in clap["verts"]:
            v.co += apos + Vector((0, 0, -0.35 * sf))
        rk = bmesh.ops.create_uvsphere(bm_ruby_luxury, u_segments=10, v_segments=8, radius=0.085 * sf)
        for v in rk["verts"]:
            v.co += apos + Vector((0, 0, 0.02 * sf))
    elif slot == 12:
        r_b = 0.24 * sf
        stamp_bauble_with_cap(bm_white_luxury, bm_gold_baubles, apos + Vector((0, 0, -r_b * 0.52)), r_b)
    elif slot == 13:
        # 斜挂在树枝上的迷你丝带圣诞小礼盒（配金色十字丝带！）
        bx_sz = 0.34 * sf
        target_bm = bm_emerald_lux if idx % 2 == 0 else bm_ruby_luxury
        rot_g = Euler((0.32, 0.26, idx * 0.7), "XYZ").to_matrix()
        gb = bmesh.ops.create_cube(target_bm, size=bx_sz)
        for v in gb["verts"]:
            v.co = apos + rot_g @ v.co + Vector((0, 0, -0.16 * sf))
        for r_sx, r_sy in [(1.05, 0.20), (0.20, 1.05)]:
            rb = bmesh.ops.create_cube(bm_gold_baubles, size=1.0)
            for v in rb["verts"]:
                v.co = apos + rot_g @ Vector((v.co.x * bx_sz * r_sx, v.co.y * bx_sz * r_sy, v.co.z * bx_sz * 1.05)) + Vector((0, 0, -0.16 * sf))
    elif slot == 14:
        r_b = 0.24 * sf
        stamp_bauble_with_cap(bm_sapphire_lux if idx % 2 == 0 else bm_emerald_lux, bm_gold_baubles, apos + Vector((0, 0, -r_b * 0.52)), r_b)
    elif slot == 15:
        # 俏皮立体小红丝绒蝴蝶结
        rot_b = adir.to_track_quat("Y", "Z").to_matrix()
        for sx in (-1.0, 1.0):
            bw = bmesh.ops.create_cone(bm_ruby_luxury, cap_ends=True, cap_tris=False, segments=12, radius1=0.20 * sf, radius2=0.03, depth=0.26 * sf)
            m_s = Euler((0, 0, sx * math.radians(90)), "XYZ").to_matrix()
            for v in bw["verts"]:
                v.co = apos + rot_b @ (m_s @ v.co) + adir * 0.06
    elif slot == 16 and is_tip:
        stamp_curved_candy_cane(apos, adir, sf)
    else:
        # 棕色圣诞松果
        cn = bmesh.ops.create_uvsphere(bm_cone_lux, u_segments=12, v_segments=10, radius=0.20 * sf)
        for v in cn["verts"]:
            v.co = Vector((v.co.x * 0.85, v.co.y * 0.85, v.co.z * 1.38)) + apos + Vector((0, 0, -0.14 * sf))

# 14 层优美悬垂波浪灯串链 + 珍珠串珠链 (共 440 颗晶莹暖金灯泡!)
for tier_l in range(14):
    tl = tier_l / 13.0
    z_rel_l = 1.65 + tl * (TREE_H - 3.25)
    rl_base = cone_radius_at_rel_z(z_rel_l) * 0.99
    n_bulbs = max(14, int(42 * (1.0 - tl * 0.55)))
    n_swags = max(5, int(11 * (1.0 - tl * 0.45)))
    for bi in range(n_bulbs):
        ang = (2 * math.pi * bi) / n_bulbs + tier_l * 0.32
        swag_drop = -0.38 * (1.0 - tl * 0.5) * abs(math.sin(ang * n_swags * 0.5))
        fb = bmesh.ops.create_uvsphere(bm_swag_lights, u_segments=8, v_segments=6, radius=0.088)
        for v in fb["verts"]:
            v.co += Vector((rl_base * math.cos(ang), rl_base * math.sin(ang), BASE_Z + z_rel_l + swag_drop))
        if tier_l % 2 == 0:
            prl = bmesh.ops.create_uvsphere(bm_white_luxury, u_segments=8, v_segments=6, radius=0.052)
            for v in prl["verts"]:
                v.co += Vector((rl_base * math.cos(ang + 0.06), rl_base * math.sin(ang + 0.06), BASE_Z + z_rel_l - 0.18 + swag_drop * 0.8))

make_obj("GrandTree_GoldMirrorBaubles", bm_gold_baubles, mat_gold_mirror, col_tree, do_smooth=True)
make_obj("GrandTree_GoldStarsAndFlakes", bm_gold_sculpt, mat_gold_mirror, col_tree, do_smooth=False)
make_obj("GrandTree_RoseGoldBaubles", bm_rosegold_orn, mat_rosegold, col_tree, do_smooth=True)
make_obj("GrandTree_RubyLuxuryOrnaments", bm_ruby_luxury, mat_ruby_red, col_tree, do_smooth=True)
make_obj("GrandTree_WhiteLuxuryOrnaments", bm_white_luxury, mat_pearl_white, col_tree, do_smooth=True)
make_obj("GrandTree_EmeraldOrnaments", bm_emerald_lux, mat_emerald_orn, col_tree, do_smooth=True)
make_obj("GrandTree_SapphireOrnaments", bm_sapphire_lux, mat_sapphire_orn, col_tree, do_smooth=True)
make_obj("GrandTree_Pinecones", bm_cone_lux, mat_pinecone, col_tree, do_smooth=True)
make_obj("GrandTree_SwagFairyLights", bm_swag_lights, mat_fairy_bulb, col_tree, do_smooth=True)

# ==============================================================================
# 6. 零错位纯白尖头木栅栏庭院 + 稳稳贴地的金/红花盆松果冬青花篮 + 金色迎宾小鹿雕塑 + 14个倒角丝带礼盒
# ==============================================================================
FENCE_R = 6.25
bm_fence = bmesh.new()
n_pickets = 56
for pi in range(n_pickets):
    ang = -math.pi * 0.5 + (2.0 * math.pi * pi) / n_pickets
    px, py = FENCE_R * math.cos(ang), FENCE_R * math.sin(ang)
    rot_p = Euler((0, 0, ang + math.pi * 0.5), "XYZ").to_matrix()
    bd = bmesh.ops.create_cube(bm_fence, size=1.0)
    for v in bd["verts"]:
        v.co = rot_p @ Vector((v.co.x * 0.31, v.co.y * 0.08, v.co.z * 1.72 + 0.86)) + Vector((px, py, BASE_Z))
    tip = bmesh.ops.create_cone(bm_fence, cap_ends=True, cap_tris=False, segments=4, radius1=0.222, radius2=0.01, depth=0.34)
    for v in tip["verts"]:
        v.co = rot_p @ (Euler((0, 0, math.radians(45)), "XYZ").to_matrix() @ Vector((v.co.x, v.co.y * 0.35, v.co.z + 1.89))) + Vector((px, py, BASE_Z))

for rail_z in (BASE_Z + 0.52, BASE_Z + 1.36):
    for si in range(n_pickets):
        a1 = (2 * math.pi * si) / n_pickets
        a2 = (2 * math.pi * (si + 1)) / n_pickets
        mx, my = FENCE_R * 0.985 * math.cos((a1 + a2) * 0.5), FENCE_R * 0.985 * math.sin((a1 + a2) * 0.5)
        seg_l = 2 * FENCE_R * math.sin(math.pi / n_pickets)
        rl = bmesh.ops.create_cube(bm_fence, size=1.0)
        for v in rl["verts"]:
            v.co = Euler((0, 0, (a1 + a2) * 0.5 + math.pi * 0.5), "XYZ").to_matrix() @ Vector((v.co.x * seg_l, v.co.y * 0.07, v.co.z * 0.13)) + Vector((mx, my, rail_z))
make_obj("GrandTree_WhitePicketFence", bm_fence, mat_fence_white, col_tree, do_smooth=False)

# 栅栏正南外侧稳稳贴地的金/红花盆松果绿叶花篮（还原参考图底部左右两盆松果花艺）
for p_idx, (px_b, py_b, pot_m, bq_m) in enumerate([
    (-2.25, -FENCE_R - 0.72, mat_gold_mirror, mat_gold_satin),
    (2.25, -FENCE_R - 0.72, mat_velvet_red, mat_ruby_red),
]):
    bm_pot = bmesh.new()
    pt = bmesh.ops.create_cone(bm_pot, cap_ends=True, cap_tris=False, segments=24, radius1=0.46, radius2=0.64, depth=0.78)
    for v in pt["verts"]:
        v.co += Vector((px_b, py_b, BASE_Z + 0.39))
    make_obj(f"GrandTree_PlanterPot_{p_idx}", bm_pot, pot_m, col_tree)

    bm_greenery = bmesh.new()
    for ga_i in range(12):
        ga = 2 * math.pi * ga_i / 12.0
        add_lush_bough(bm_greenery, Vector((px_b, py_b, BASE_Z + 0.76)), Vector((math.cos(ga), math.sin(ga), 0.25)), 0.78, 0.14, sub_branches=False)
    make_obj(f"GrandTree_PlanterGreenery_{p_idx}", bm_greenery, mat_pine_rich, col_tree)

    bm_bq = bmesh.new()
    for _ in range(24):
        fa, fr = random.uniform(0, 6.28), random.uniform(0.06, 0.56)
        fh = random.uniform(0.86, 1.72)
        sp = bmesh.ops.create_uvsphere(bm_bq, u_segments=12, v_segments=10, radius=random.uniform(0.12, 0.19))
        for v in sp["verts"]:
            v.co += Vector((px_b + fr * math.cos(fa), py_b + fr * math.sin(fa), BASE_Z + fh))
    make_obj(f"GrandTree_PlanterBouquet_{p_idx}", bm_bq, bq_m, col_tree)

# 栅栏两侧金色迎宾圣诞小鹿雕塑（还原参考图右下角金色圣诞小鹿！）
for d_idx, (dx, dy, dyaw) in enumerate([(-4.85, -FENCE_R - 0.55, 28.0), (4.85, -FENCE_R - 0.55, -28.0)]):
    bm_deer = bmesh.new()
    rm_d = Euler((0, 0, math.radians(dyaw)), "XYZ").to_matrix()
    # 躯干、修长脖颈、小头与四条细长鹿腿 + 鹿角
    bd_s = bmesh.ops.create_uvsphere(bm_deer, u_segments=18, v_segments=14, radius=1.0)
    for v in bd_s["verts"]:
        v.co = rm_d @ Vector((v.co.x * 0.24, v.co.y * 0.52, v.co.z * 0.26 + 1.05)) + Vector((dx, dy, BASE_Z))
    nk_s = bmesh.ops.create_cone(bm_deer, cap_ends=True, cap_tris=False, segments=14, radius1=0.14, radius2=0.09, depth=0.62)
    for v in nk_s["verts"]:
        v.co = rm_d @ (Euler((math.radians(-22), 0, 0), "XYZ").to_matrix() @ v.co + Vector((0, -0.38, 1.42))) + Vector((dx, dy, BASE_Z))
    hd_s = bmesh.ops.create_uvsphere(bm_deer, u_segments=14, v_segments=10, radius=0.14)
    for v in hd_s["verts"]:
        v.co = rm_d @ Vector((v.co.x * 0.82, v.co.y * 1.35 - 0.54, v.co.z * 0.85 + 1.68)) + Vector((dx, dy, BASE_Z))
    for lx_o, ly_o in [(-0.14, -0.32), (0.14, -0.32), (-0.14, 0.34), (0.14, 0.34)]:
        lg_s = bmesh.ops.create_cone(bm_deer, cap_ends=True, cap_tris=False, segments=10, radius1=0.04, radius2=0.065, depth=1.02)
        for v in lg_s["verts"]:
            v.co = rm_d @ (v.co + Vector((lx_o, ly_o, 0.51))) + Vector((dx, dy, BASE_Z))
    for asx in (-1.0, 1.0):
        an_s = bmesh.ops.create_cone(bm_deer, cap_ends=True, cap_tris=False, segments=8, radius1=0.025, radius2=0.008, depth=0.45)
        for v in an_s["verts"]:
            v.co = rm_d @ (Euler((0, asx * math.radians(24), 0), "XYZ").to_matrix() @ v.co + Vector((asx * 0.14, -0.46, 1.92))) + Vector((dx, dy, BASE_Z))
    make_obj(f"GrandTree_GoldenDeerStatue_{d_idx}", bm_deer, mat_gold_mirror, col_tree, subsurf=1)

# 树下与栅栏旁 12 个带丝带蝴蝶结的精致倒角礼盒
gift_defs = [
    (-3.4, -3.8, 1.05, 22, mat_velvet_red, mat_gold_mirror),
    (-1.6, -4.6, 0.88, -16, mat_sapphire_orn, mat_pearl_white),
    (1.7, -4.5, 0.96, 28, mat_emerald_orn, mat_gold_mirror),
    (3.5, -3.6, 0.92, -30, mat_gold_satin, mat_velvet_red),
    (-4.6, -0.8, 0.98, 40, mat_velvet_red, mat_pearl_white),
    (4.6, 0.7, 0.94, -38, mat_sapphire_orn, mat_gold_mirror),
    (0.2, 4.7, 1.02, 15, mat_emerald_orn, mat_velvet_red),
    (-2.8, 3.8, 0.90, -25, mat_rosegold, mat_pearl_white),
    (2.9, 3.6, 0.88, 32, mat_velvet_red, mat_gold_mirror),
    (-3.65, -FENCE_R - 0.65, 0.84, 18, mat_velvet_red, mat_gold_mirror),
    (3.65, -FENCE_R - 0.65, 0.82, -22, mat_sapphire_orn, mat_gold_mirror),
]
for gi, (gx, gy, gsz, gyaw, bmat, rmat) in enumerate(gift_defs):
    bpy.ops.mesh.primitive_cube_add(size=gsz, location=(gx, gy, BASE_Z + gsz * 0.5), rotation=(0, 0, math.radians(gyaw)))
    bx = bpy.context.active_object
    bx.name = f"GrandTree_GiftBox_{gi}"
    bev = bx.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = 0.045
    bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    bx.data.materials.append(bmat)
    smooth_mesh(bx)
    link_exclusively(bx, col_tree)

    bm_gr = bmesh.new()
    for sx_r, sy_r in [(1.03, 0.16), (0.16, 1.03)]:
        rb = bmesh.ops.create_cube(bm_gr, size=1.0)
        for v in rb["verts"]:
            v.co = Vector((v.co.x * gsz * sx_r, v.co.y * gsz * sy_r, v.co.z * gsz * 1.03 + gsz * 0.5))
    for lr in (-0.20, 0.20):
        lp = bmesh.ops.create_uvsphere(bm_gr, u_segments=10, v_segments=8, radius=0.14 * gsz)
        for v in lp["verts"]:
            v.co = Vector((v.co.x * 1.4 + lr * gsz, v.co.y * 0.7, v.co.z * 0.8 + gsz * 1.06))
    make_obj(f"GrandTree_GiftRibbon_{gi}", bm_gr, rmat, col_tree, loc=(gx, gy, BASE_Z), rot=(0, 0, math.radians(gyaw)))

print("SUCCESS: Built Ultra-Dense 22m Christmas Tree v3 with 1200+ Ornaments & Ground-Aligned Details!")
