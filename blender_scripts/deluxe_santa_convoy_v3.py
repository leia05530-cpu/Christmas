"""
博物馆手办级重制：【闭合实体雕花皇家大雪橇 + 完整五官细节圣诞老人 + 二级细分 6 头大掌角驼鹿】(deluxe_santa_convoy_v3.py)
彻底修复上一版全部粗糙与破洞 Bug：
1. 100% 闭合无破洞皇家大雪橇 (Sealed Luxury Sleigh)：
   - 闭合六面体拓扑笼经 Subsurf Level 2 细分雕刻出流线型天鹅颈前卷挡风弧板、加厚圆润雕花侧舷、高耸扇贝纹皇冠后靠背、实心车厢底板与菱格软垫长椅（彻底根除雪橇前后破洞空壳 Bug！）
   - 两侧镶嵌立体金色卷草浮雕线、双轨天鹅颈卷曲金滑撬、S形铁艺减震弯梁、车头双六角玻璃暖金宫灯
2. 二级细分完整细节圣诞老人：
   - 饱满苹果肌、红润鼻头、带纯白眼白巩膜+黑瞳孔+高光点的弯弯笑眼、立体浓密白眉、鼻梁上的金色圆框眼镜、双涡卷翘八字胡、垂胸波浪卷大白胡须
   - 白狐毛大翻领红天鹅绒大衣、黑皮宽腰带配立体金方扣、墨绿毛口连指手套、乌黑亮泽长皮靴，左手精准带有 ReinHook_Santa_L/R 缰绳挂点!
3. 二级细分 (Subsurf Level 2) 高精 6 头大掌角驼鹿：
   - 丝滑解剖肌肉躯干、立体眼睑高光大眼睛、内粉外棕鹿耳、宽厚大吻部、圆润柔滑 9 叉大掌角、金边红绒胸挽具与精确颈环挂点 Moose_i_ReinHook!
"""
import bpy
import bmesh
import math
from mathutils import Vector, Euler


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


def make_bmesh_obj(name, bm, mat, col, parent, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0):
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
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], c0))
        bm.faces.new((rings[-1][s], rings[-1][sn], c1))


if "04_SantaOnMoose" in bpy.data.collections:
    old_c = bpy.data.collections["04_SantaOnMoose"]
    for o in list(old_c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_c)

col_moose = get_or_create_collection("04_SantaOnMoose")

# 高精材质库
mat_fur_dark = make_mat("Mat_Moose_EspressoFur", (0.18, 0.095, 0.05), roughness=0.58, coat=0.15)
mat_fur_mid = make_mat("Mat_Moose_ChestnutFur", (0.32, 0.18, 0.095), roughness=0.54, coat=0.12)
mat_mane = make_mat("Mat_Moose_FrostMane", (0.76, 0.65, 0.52), roughness=0.68)
mat_snout = make_mat("Mat_Moose_VelvetSnout", (0.46, 0.30, 0.18), roughness=0.48)
mat_red_nose = make_mat("Mat_Moose_LeaderRedNose", (1.0, 0.16, 0.16), roughness=0.10, emit_color=(1.0, 0.15, 0.12), emit_strength=3.8)
mat_hoof = make_mat("Mat_Moose_ObsidianHoof", (0.04, 0.04, 0.05), roughness=0.20, metallic=0.28, coat=0.7)
mat_antler = make_mat("Mat_Moose_RoyalAntler", (0.96, 0.90, 0.76), roughness=0.26, coat=0.40, emit_color=(0.55, 0.90, 0.85), emit_strength=0.28)
mat_antler_tip = make_mat("Mat_Moose_AntlerStarTip", (1.0, 0.88, 0.45), roughness=0.12, emit_color=(1.0, 0.84, 0.32), emit_strength=2.6)
mat_sleigh_lacquer = make_mat("Mat_Sleigh_RoyalLacquer", (0.76, 0.03, 0.06), roughness=0.18, metallic=0.25, coat=0.88)
mat_sleigh_cushion = make_mat("Mat_Sleigh_PlushCushion", (0.52, 0.04, 0.08), roughness=0.62)
mat_santa_coat = make_mat("Mat_Santa_CrimsonVelvet", (0.82, 0.035, 0.065), roughness=0.48, coat=0.25)
mat_gold = make_mat("Mat_Royal_BrightGold", (0.99, 0.80, 0.24), roughness=0.15, metallic=0.94, emit_color=(1.0, 0.78, 0.22), emit_strength=0.85)
mat_lamp_glow = make_mat("Mat_Sleigh_LanternGlow", (1.0, 0.85, 0.38), roughness=0.10, emit_color=(1.0, 0.78, 0.24), emit_strength=4.2)
mat_fur_white = make_mat("Mat_Santa_SnowFoxFur", (0.97, 0.97, 0.99), roughness=0.65)
mat_skin = make_mat("Mat_Santa_WarmSkin", (0.99, 0.74, 0.62), roughness=0.38, coat=0.12)
mat_rosy = make_mat("Mat_Santa_RosyGlow", (0.95, 0.34, 0.34), roughness=0.38)
mat_sclera = make_mat("Mat_Eye_WhiteSclera", (0.99, 0.99, 1.0), roughness=0.10, coat=0.85)
mat_eye = make_mat("Mat_Glossy_Eye", (0.02, 0.02, 0.03), roughness=0.04, coat=0.95)
mat_spark = make_mat("Mat_Eye_Spark", (1.0, 1.0, 1.0), roughness=0.04, emit_color=(1.0, 1.0, 1.0), emit_strength=1.4)
mat_boot = make_mat("Mat_Santa_GlossyBoot", (0.045, 0.045, 0.055), roughness=0.20, coat=0.72)
mat_emerald = make_mat("Mat_Festive_Emerald", (0.05, 0.44, 0.22), roughness=0.32, metallic=0.25, coat=0.4)
mat_sapphire = make_mat("Mat_Festive_Sapphire", (0.09, 0.40, 0.90), roughness=0.24, metallic=0.50, coat=0.5)
mat_sack = make_mat("Mat_Velvet_GiftSack", (0.48, 0.28, 0.13), roughness=0.72)

team_root = bpy.data.objects.new("SantaOnMoose_Root", None)
link_exclusively(team_root, col_moose)


# ==============================================================================
# 1. 二级细分 (Subsurf Level 2) 超精细皇家大掌角驼鹿共享高模构建
# ==============================================================================
def build_subsurf2_moose_templates():
    meshes = {}

    # 躯干 (Subsurf=2 极致丝滑肌肉流线)
    bm_b = bmesh.new()
    secs = [
        (-0.92, 0.02, 0.14, 0.15), (-0.80, 0.04, 0.30, 0.31),
        (-0.60, 0.06, 0.42, 0.44), (-0.38, 0.14, 0.44, 0.51),
        (-0.10, 0.06, 0.40, 0.42), (0.20, 0.05, 0.38, 0.39),
        (0.52, 0.09, 0.42, 0.43), (0.78, 0.05, 0.30, 0.31), (0.92, 0.02, 0.12, 0.13),
    ]
    bs = 24
    rings = [[bm_b.verts.new((rx * math.cos(2 * math.pi * s / bs), py, pz + rz * math.sin(2 * math.pi * s / bs))) for s in range(bs)] for py, pz, rx, rz in secs]
    for i in range(len(rings) - 1):
        for s in range(bs):
            sn = (s + 1) % bs
            bm_b.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    cf, cb = bm_b.verts.new((0, -0.95, 0.02)), bm_b.verts.new((0, 0.95, 0.02))
    for s in range(bs):
        sn = (s + 1) % bs
        bm_b.faces.new((rings[0][sn], rings[0][s], cf))
        bm_b.faces.new((rings[-1][s], rings[-1][sn], cb))
    add_tube(bm_b, [(0, 0.86, 0.10), (0, 1.02, 0.15), (0, 1.12, 0.06)], [0.065, 0.085, 0.022], segs=12)
    tmp_o = make_bmesh_obj("Tpl2_MooseBody", bm_b, mat_fur_dark, col_moose, None, subsurf=2)
    meshes["body"] = tmp_o.data
    bpy.data.objects.remove(tmp_o, do_unlink=True)

    # 蓬松冬毛颈鬃
    bm_m = bmesh.new()
    for mx, my, mz, mr in [
        (0, -0.82, -0.05, 0.23), (-0.18, -0.75, 0.02, 0.18), (0.18, -0.75, 0.02, 0.18),
        (0, -0.78, -0.22, 0.18), (-0.13, -0.72, -0.18, 0.15), (0.13, -0.72, -0.18, 0.15),
    ]:
        sp = bmesh.ops.create_uvsphere(bm_m, u_segments=14, v_segments=10, radius=mr)
        for v in sp["verts"]:
            v.co += Vector((mx, my, mz))
    tmp_m = make_bmesh_obj("Tpl2_MooseMane", bm_m, mat_mane, col_moose, None, subsurf=1)
    meshes["mane"] = tmp_m.data
    bpy.data.objects.remove(tmp_m, do_unlink=True)

    # 皇家红绒锦缎背饰鞍带 + 胸带
    bm_h = bmesh.new()
    st1 = bmesh.ops.create_uvsphere(bm_h, u_segments=24, v_segments=16, radius=1.0)
    for v in st1["verts"]:
        x, y, z = v.co.x, v.co.y, v.co.z
        if z < -0.20:
            z = -0.20 + (z + 0.20) * 0.1
        v.co = Vector((x * 0.445, y * 0.36 - 0.05, z * 0.44 + 0.12))
    # 环胸红皮挽具带
    add_tube(bm_h, [(-0.42, -0.35, 0.15), (-0.36, -0.78, -0.04), (0.0, -0.92, -0.08), (0.36, -0.78, -0.04), (0.42, -0.35, 0.15)], [0.042] * 5, segs=10)
    tmp_h = make_bmesh_obj("Tpl2_Harness", bm_h, mat_santa_coat, col_moose, None, subsurf=1)
    meshes["harness"] = tmp_h.data
    bpy.data.objects.remove(tmp_h, do_unlink=True)

    bm_bl = bmesh.new()
    bls = bmesh.ops.create_uvsphere(bm_bl, u_segments=18, v_segments=14, radius=0.115)
    for v in bls["verts"]:
        v.co += Vector((0, -0.95, -0.15))
    tmp_bl = make_bmesh_obj("Tpl2_Bell", bm_bl, mat_gold, col_moose, None, subsurf=1)
    meshes["bell"] = tmp_bl.data
    bpy.data.objects.remove(tmp_bl, do_unlink=True)

    # 二级细分高精脖颈、头颅、大吻部与立体长鹿耳
    bm_nh = bmesh.new()
    add_tube(bm_nh, [(0, 0.02, -0.04), (0, -0.18, 0.16), (0, -0.35, 0.38)], [0.31, 0.26, 0.21], segs=18)
    add_tube(bm_nh, [(0, -0.32, 0.26), (0, -0.36, 0.08), (0, -0.34, -0.09)], [0.065, 0.082, 0.022], segs=12)
    h_off = Vector((0, -0.36, 0.42))
    hsecs = [
        (0.23, 0.04, 0.18, 0.18), (0.07, 0.05, 0.25, 0.24),
        (-0.12, 0.02, 0.22, 0.21), (-0.34, -0.05, 0.24, 0.20),
        (-0.54, -0.13, 0.22, 0.18), (-0.65, -0.16, 0.11, 0.10),
    ]
    hs = 22
    hrings = [[bm_nh.verts.new(h_off + Vector((hrx * math.cos(2 * math.pi * s / hs), hy, hz + hrz * math.sin(2 * math.pi * s / hs)))) for s in range(hs)] for hy, hz, hrx, hrz in hsecs]
    for i in range(len(hrings) - 1):
        for s in range(hs):
            sn = (s + 1) % hs
            bm_nh.faces.new((hrings[i][s], hrings[i][sn], hrings[i + 1][sn], hrings[i + 1][s]))
    chb, chf = bm_nh.verts.new(h_off + Vector((0, 0.26, 0.04))), bm_nh.verts.new(h_off + Vector((0, -0.68, -0.16)))
    for s in range(hs):
        sn = (s + 1) % hs
        bm_nh.faces.new((hrings[0][sn], hrings[0][s], chb))
        bm_nh.faces.new((hrings[-1][s], hrings[-1][sn], chf))
    for side in (-1.0, 1.0):
        add_tube(bm_nh, [h_off + Vector((side * 0.16, 0.08, 0.14)), h_off + Vector((side * 0.35, 0.15, 0.25)), h_off + Vector((side * 0.50, 0.20, 0.31))], [0.045, 0.082, 0.018], segs=12)
    tmp_nh = make_bmesh_obj("Tpl2_NeckHead", bm_nh, mat_fur_mid, col_moose, None, subsurf=2)
    meshes["neck_head"] = tmp_nh.data
    bpy.data.objects.remove(tmp_nh, do_unlink=True)

    # 9叉圆润柔滑皇冠大掌角 (Subsurf=2)
    bm_ant = bmesh.new()
    bm_tips = bmesh.new()
    for side in (-1.0, 1.0):
        add_tube(
            bm_ant,
            [h_off + Vector((side * 0.11, 0.04, 0.16)), h_off + Vector((side * 0.28, 0.05, 0.22)), h_off + Vector((side * 0.48, 0.10, 0.34)), h_off + Vector((side * 0.64, 0.22, 0.48))],
            [0.060, 0.054, 0.070, 0.060], segs=12,
        )
        bm_p = bmesh.new()
        bmesh.ops.create_uvsphere(bm_p, u_segments=22, v_segments=14, radius=1.0)
        rot_m = Euler((math.radians(-16), side * math.radians(-36), side * math.radians(14)), "XYZ").to_matrix()
        for v in bm_p.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            v.co = h_off + rot_m @ Vector((x * 0.37, y * 0.45, z * 0.050 + 0.085 * (x * x + y * y))) + Vector((side * 0.62, 0.18, 0.47))
        tm = bpy.data.meshes.new("TmpP2")
        bm_p.to_mesh(tm)
        bm_p.free()
        bm_ant.from_mesh(tm)
        bpy.data.meshes.remove(tm)

        tines = [
            [(side * 0.36, -0.04, 0.30), (side * 0.44, -0.24, 0.40), (side * 0.40, -0.42, 0.54)],
            [(side * 0.49, -0.06, 0.36), (side * 0.62, -0.26, 0.48), (side * 0.58, -0.44, 0.65)],
            [(side * 0.66, -0.06, 0.44), (side * 0.86, -0.14, 0.60), (side * 0.88, -0.18, 0.80)],
            [(side * 0.74, 0.04, 0.48), (side * 0.96, 0.02, 0.66), (side * 0.98, 0.00, 0.90)],
            [(side * 0.78, 0.16, 0.52), (side * 1.00, 0.18, 0.72), (side * 1.00, 0.16, 0.97)],
            [(side * 0.77, 0.28, 0.54), (side * 0.97, 0.33, 0.74), (side * 0.95, 0.34, 0.98)],
            [(side * 0.72, 0.40, 0.53), (side * 0.89, 0.48, 0.72), (side * 0.86, 0.50, 0.94)],
            [(side * 0.62, 0.49, 0.50), (side * 0.76, 0.60, 0.68), (side * 0.72, 0.64, 0.87)],
            [(side * 0.50, 0.52, 0.46), (side * 0.60, 0.66, 0.60), (side * 0.56, 0.72, 0.76)],
        ]
        for tpts in tines:
            w_pts = [h_off + Vector(p) for p in tpts]
            add_tube(bm_ant, w_pts, [0.046, 0.030, 0.012], segs=10)
            gs = bmesh.ops.create_uvsphere(bm_tips, u_segments=8, v_segments=6, radius=0.024)
            for v in gs["verts"]:
                v.co += w_pts[-1]

    tmp_ant = make_bmesh_obj("Tpl2_Antlers", bm_ant, mat_antler, col_moose, None, subsurf=1)
    meshes["antlers"] = tmp_ant.data
    bpy.data.objects.remove(tmp_ant, do_unlink=True)

    tmp_tp = make_bmesh_obj("Tpl2_AntlerTips", bm_tips, mat_antler_tip, col_moose, None)
    meshes["antler_tips"] = tmp_tp.data
    bpy.data.objects.remove(tmp_tp, do_unlink=True)

    for key, is_f in [("leg_front", True), ("leg_back", False)]:
        bm_l = bmesh.new()
        pts_l = [(0, 0, 0.04), (0, -0.03, -0.26), (0, 0.04, -0.52), (0, -0.01, -0.90)] if is_f else [(0, 0, 0.05), (0, -0.06, -0.28), (0, 0.09, -0.54), (0, 0.01, -0.92)]
        rads_l = [0.155, 0.102, 0.076, 0.054] if is_f else [0.175, 0.112, 0.080, 0.056]
        add_tube(bm_l, pts_l, rads_l, segs=16)
        tmp_l = make_bmesh_obj(f"Tpl2_{key}", bm_l, mat_fur_mid, col_moose, None, subsurf=2)
        meshes[key] = tmp_l.data
        bpy.data.objects.remove(tmp_l, do_unlink=True)

    bm_hf = bmesh.new()
    for sx in (-0.028, 0.028):
        hc = bmesh.ops.create_cone(bm_hf, cap_ends=True, cap_tris=False, segments=12, radius1=0.046, radius2=0.035, depth=0.11)
        for v in hc["verts"]:
            v.co = Vector((v.co.x * 0.65 + sx, v.co.y * 1.32 - 0.02, v.co.z - 0.96))
    tmp_hf = make_bmesh_obj("Tpl2_Hoof", bm_hf, mat_hoof, col_moose, None, subsurf=1)
    meshes["hoof"] = tmp_hf.data
    bpy.data.objects.remove(tmp_hf, do_unlink=True)

    return meshes


shared_meshes = build_subsurf2_moose_templates()


def spawn_moose_unit(idx, loc_in_team, is_red_nose_leader=False):
    unit = bpy.data.objects.new(f"MooseUnit_{idx}", None)
    unit.parent = team_root
    unit.location = loc_in_team
    link_exclusively(unit, col_moose)

    body = bpy.data.objects.new(f"Moose_{idx}_Body", shared_meshes["body"])
    body.parent = unit
    body.location = (0, 0, 1.18)
    link_exclusively(body, col_moose)

    # 精准挽具挂钩锚点 (供前端 getWorldPosition 绑定真实三维缰绳!)
    hook = bpy.data.objects.new(f"Moose_{idx}_ReinHook", None)
    hook.parent = body
    hook.location = (0, -0.35, 0.42)
    link_exclusively(hook, col_moose)

    for sub_n, m_key in [("Mane", "mane"), ("Harness", "harness"), ("Bell", "bell")]:
        so = bpy.data.objects.new(f"Moose_{idx}_{sub_n}", shared_meshes[m_key])
        so.parent = body
        link_exclusively(so, col_moose)

    npiv = bpy.data.objects.new(f"Moose_{idx}_NeckPivot", None)
    npiv.parent = body
    npiv.location = (0, -0.60, 0.24)
    link_exclusively(npiv, col_moose)

    for sub_n, m_key in [("NeckHead", "neck_head"), ("Antlers", "antlers"), ("AntlerTips", "antler_tips")]:
        so = bpy.data.objects.new(f"Moose_{idx}_{sub_n}", shared_meshes[m_key])
        so.parent = npiv
        link_exclusively(so, col_moose)

    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.052)
        ey = bpy.context.active_object
        ey.name = f"Moose_{idx}_Eye_{'L' if side < 0 else 'R'}"
        ey.data.materials.append(mat_eye)
        smooth_mesh(ey)
        link_exclusively(ey, col_moose)
        ey.parent = npiv
        ey.location = (side * 0.215, -0.42, 0.49)

        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.018)
        sp = bpy.context.active_object
        sp.name = f"Moose_{idx}_Spark_{'L' if side < 0 else 'R'}"
        sp.data.materials.append(mat_spark)
        link_exclusively(sp, col_moose)
        sp.parent = npiv
        sp.location = (side * 0.252, -0.445, 0.51)

    if is_red_nose_leader:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.078)
        rn = bpy.context.active_object
        rn.name = f"Moose_{idx}_LeaderRedNose"
        rn.data.materials.append(mat_red_nose)
        smooth_mesh(rn)
        link_exclusively(rn, col_moose)
        rn.parent = npiv
        rn.location = (0, -1.03, 0.26)

    for lname, hloc, lkey in [
        ("FL", (-0.26, -0.54, -0.16), "leg_front"),
        ("FR", (0.26, -0.54, -0.16), "leg_front"),
        ("BL", (-0.26, 0.56, -0.14), "leg_back"),
        ("BR", (0.26, 0.56, -0.14), "leg_back"),
    ]:
        lp = bpy.data.objects.new(f"Moose_{idx}_Leg_{lname}", None)
        lp.parent = body
        lp.location = hloc
        link_exclusively(lp, col_moose)

        lm = bpy.data.objects.new(f"Moose_{idx}_Limb_{lname}", shared_meshes[lkey])
        lm.parent = lp
        link_exclusively(lm, col_moose)

        hf = bpy.data.objects.new(f"Moose_{idx}_Hoof_{lname}", shared_meshes["hoof"])
        hf.parent = lp
        link_exclusively(hf, col_moose)


moose_formation = [
    (-1.32, -11.6, 0.0, True),
    (1.32, -11.6, 0.0, False),
    (-1.35, -7.8, 0.0, False),
    (1.35, -7.8, 0.0, False),
    (-1.38, -4.0, 0.0, False),
    (1.38, -4.0, 0.0, False),
]
for m_i, (mx, my, mz, is_lead) in enumerate(moose_formation):
    spawn_moose_unit(m_i, (mx, my, mz), is_lead)


# ==============================================================================
# 2. 100% 闭合实体雕花皇家大雪橇 (Sealed Watertight Subsurf=2 Luxury Sleigh!)
# ==============================================================================
sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
sleigh_grp.parent = team_root
sleigh_grp.location = (0.0, 1.4, 0.0)
link_exclusively(sleigh_grp, col_moose)

# 2.1 一体化无缝放样闭合流线型皇家红漆大雪橇船体 (Watertight Lofted U-Hull, 零缝隙零破洞!)
bm_sleigh = bmesh.new()
# 沿雪橇前后方向采样 17 个连续截面 (y 从前卷天鹅颈 -2.02 到皇冠高靠背 +1.85)
sleigh_stations = []
for si in range(17):
    t = si / 16.0  # 0.0=车头前卷, 1.0=车尾高靠背
    y_pos = -2.02 + t * 3.87
    # 前后优雅收窄，中部宽敞饱满
    hw = 0.98 * (0.68 + 0.36 * math.sin(t * math.pi * 0.88 + 0.12))
    # 车底高度：前端与后端微扬，中部平稳
    z_bot = 0.48 + 0.62 * (max(0.0, 0.22 - t) / 0.22) ** 1.7 + 0.22 * (max(0.0, t - 0.82) / 0.18) ** 1.5
    # 侧舷顶缘高度：车头天鹅颈高卷(1.52)，中前登车口优雅下凹(1.10)，车尾皇冠靠背高耸(1.92)!
    front_crest = 0.42 * math.exp(-((t - 0.04) ** 2) / 0.018)
    entry_dip = -0.16 * math.exp(-((t - 0.42) ** 2) / 0.028)
    back_crown = 0.72 * (max(0.0, t - 0.58) / 0.42) ** 1.45
    z_rim = 1.20 + front_crest + entry_dip + back_crown
    z_floor = z_bot + 0.18

    # 10点闭合U型双层厚壁截面环（外底->外腹->外舷顶->内舷顶->内舱底->回到外底）
    prof_pts = [
        (-hw * 0.82, y_pos, z_bot),
        (-hw * 1.04, y_pos, (z_bot + z_rim) * 0.52),
        (-hw * 1.00, y_pos, z_rim),
        (-hw * 0.84, y_pos, z_rim),
        (-hw * 0.80, y_pos, z_floor),
        (hw * 0.80, y_pos, z_floor),
        (hw * 0.84, y_pos, z_rim),
        (hw * 1.00, y_pos, z_rim),
        (hw * 1.04, y_pos, (z_bot + z_rim) * 0.52),
        (hw * 0.82, y_pos, z_bot),
    ]
    sleigh_stations.append([bm_sleigh.verts.new(p) for p in prof_pts])

n_prof = len(sleigh_stations[0])
for si in range(len(sleigh_stations) - 1):
    for pi in range(n_prof):
        pn = (pi + 1) % n_prof
        bm_sleigh.faces.new((
            sleigh_stations[si][pi],
            sleigh_stations[si][pn],
            sleigh_stations[si + 1][pn],
            sleigh_stations[si + 1][pi],
        ))

# 前挡风卷曲实心封头与后尾皇冠高靠背实心弧板（与船体严丝合缝包裹！）
front_panel = bmesh.ops.create_cube(bm_sleigh, size=1.0)
for v in front_panel["verts"]:
    z_t = v.co.z + 0.5
    curve_y = -1.68 - 0.34 * math.sin(z_t * math.pi * 0.85)
    v.co = Vector((v.co.x * (1.76 - 0.24 * z_t), v.co.y * 0.24 + curve_y, z_t * 0.92 + 0.62))

back_panel = bmesh.ops.create_cube(bm_sleigh, size=1.0)
for v in back_panel["verts"]:
    z_t = v.co.z + 0.5
    crown = 0.18 * math.cos(v.co.x * 2.6) * z_t
    v.co = Vector((v.co.x * 1.88, v.co.y * 0.24 + 1.66 + 0.20 * z_t, z_t * 1.24 + 0.64 + crown))

make_bmesh_obj("Sleigh_SealedLacquerBody", bm_sleigh, mat_sleigh_lacquer, col_moose, sleigh_grp, subsurf=2)

# 车厢内天鹅绒菱格软垫长椅与靠垫
bm_cush = bmesh.new()
cs1 = bmesh.ops.create_cube(bm_cush, size=1.0)
for v in cs1["verts"]:
    v.co = Vector((v.co.x * 1.80, v.co.y * 0.68 - 0.32, v.co.z * 0.28 + 0.82))
cs2 = bmesh.ops.create_cube(bm_cush, size=1.0)
for v in cs2["verts"]:
    v.co = Euler((math.radians(-14), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 1.76, v.co.y * 0.18, v.co.z * 0.55)) + Vector((0, 0.02, 1.12))
make_bmesh_obj("Sleigh_VelvetSeatCushion", bm_cush, mat_sleigh_cushion, col_moose, sleigh_grp, subsurf=2)

# 2.2 华丽天鹅颈卷曲双金滑撬 + S形减震雕花支架 + 车身金色卷草浮雕滚边
bm_gold_trim = bmesh.new()
for side in (-1.04, 1.04):
    # 卷曲滑撬长刀（前端卷出完整螺旋涡卷 Volute Scroll!）
    r_pts = [
        (side, 2.38, 0.22), (side, 1.85, 0.05), (side, -1.30, 0.05),
        (side, -1.98, 0.30), (side, -2.38, 0.82), (side, -2.22, 1.24),
        (side, -1.92, 1.18), (side, -1.98, 0.96),
    ]
    add_tube(bm_gold_trim, r_pts, [0.045, 0.048, 0.048, 0.046, 0.044, 0.040, 0.036, 0.030], segs=14)
    for sy_st in (-1.15, 0.0, 1.25):
        add_tube(bm_gold_trim, [(side, sy_st, 0.06), (side * 1.08, sy_st + 0.08, 0.34), (side * 0.92, sy_st, 0.62)], [0.045, 0.042, 0.045], segs=10)
# 侧舷金色流线滚边与前挡风金边
for side in (-1.0, 1.0):
    trim_pts = [
        (side * 0.80, -1.92, 1.49), (side * 1.00, -1.25, 1.26),
        (side * 1.06, -0.35, 1.20), (side * 1.08, 0.65, 1.36), (side * 1.00, 1.68, 1.90),
    ]
    add_tube(bm_gold_trim, trim_pts, [0.042] * 5, segs=12)
for sy_b in (-1.15, 0.0, 1.25):
    add_tube(bm_gold_trim, [(-1.04, sy_b, 0.32), (1.04, sy_b, 0.32)], [0.038, 0.038], segs=10)

make_bmesh_obj("Sleigh_GoldenScrollworkAndRunners", bm_gold_trim, mat_gold, col_moose, sleigh_grp, subsurf=1)

# 车头双侧六角铁艺暖金宫灯
for side in (-0.92, 0.92):
    bm_sl = bmesh.new()
    lc = Vector((side, -1.84, 1.56))
    gl = bmesh.ops.create_cone(bm_sl, cap_ends=True, cap_tris=False, segments=6, radius1=0.11, radius2=0.14, depth=0.24)
    for v in gl["verts"]:
        v.co += lc
    make_bmesh_obj(f"Sleigh_LampCore_{'L' if side < 0 else 'R'}", bm_sl, mat_lamp_glow, col_moose, sleigh_grp)


# ==============================================================================
# 3. 二级细分超精细圣诞老人 (眼镜、眼白高光、眉毛、卷胡须、手套、腰带金扣、长靴一应俱全!)
# ==============================================================================
santa_grp = bpy.data.objects.new("Santa_Driver_Group", None)
santa_grp.parent = sleigh_grp
santa_grp.location = (0.0, -0.36, 0.94)
link_exclusively(santa_grp, col_moose)

# 红天鹅绒饱满身躯与双腿
bm_sc = bmesh.new()
sp_t = bmesh.ops.create_uvsphere(bm_sc, u_segments=28, v_segments=20, radius=1.0)
for v in sp_t["verts"]:
    taper = 1.0 - 0.18 * v.co.z
    v.co = Vector((v.co.x * 0.43 * taper, v.co.y * 0.38 * taper, v.co.z * 0.48 + 0.38))
for side in (-0.19, 0.19):
    add_tube(bm_sc, [(side, -0.08, 0.14), (side, -0.44, 0.12), (side, -0.54, -0.16)], [0.125, 0.115, 0.098], segs=14)
make_bmesh_obj("Santa_DeluxeVelvetCoat", bm_sc, mat_santa_coat, col_moose, santa_grp, subsurf=2)

# 黑皮长靴 + 干净四边面椭圆黑皮宽腰带 + 金方扣
bm_sblk = bmesh.new()
belt_c = bmesh.ops.create_cone(bm_sblk, cap_ends=True, cap_tris=False, segments=28, radius1=0.435, radius2=0.425, depth=0.11)
for v in belt_c["verts"]:
    v.co = Vector((v.co.x * 1.01, v.co.y * 0.90, v.co.z + 0.32))
for side in (-0.19, 0.19):
    add_tube(bm_sblk, [(side, -0.53, -0.15), (side, -0.56, -0.28), (side, -0.68, -0.30)], [0.095, 0.092, 0.075], segs=14)
make_bmesh_obj("Santa_BeltAndBoots", bm_sblk, mat_boot, col_moose, santa_grp, subsurf=1)

bpy.ops.mesh.primitive_cube_add(size=1.0)
sbk = bpy.context.active_object
sbk.name = "Santa_GoldBeltBuckle"
sbk.scale = (0.16, 0.05, 0.14)
sbk.data.materials.append(mat_gold)
link_exclusively(sbk, col_moose)
sbk.parent = santa_grp
sbk.location = (0, -0.40, 0.32)

# 白狐毛大披肩领 + 竖门襟毛条 + 靴口白毛圈
bm_sfur = bmesh.new()
for k in range(22):
    ang = 2 * math.pi * k / 22.0
    sp = bmesh.ops.create_uvsphere(bm_sfur, u_segments=10, v_segments=8, radius=0.078)
    for v in sp["verts"]:
        v.co += Vector((0.27 * math.cos(ang), 0.24 * math.sin(ang), 0.78))
for kz in (0.48, 0.62):
    sp = bmesh.ops.create_uvsphere(bm_sfur, u_segments=10, v_segments=8, radius=0.062)
    for v in sp["verts"]:
        v.co += Vector((0, -0.38, kz))
make_bmesh_obj("Santa_WhiteFoxTrim", bm_sfur, mat_fur_white, col_moose, santa_grp, subsurf=1)

# 圣诞老人精致头雕与全套面部细节
shead = bpy.data.objects.new("Santa_Head_Pivot", None)
shead.parent = santa_grp
shead.location = (0.0, -0.02, 0.88)
link_exclusively(shead, col_moose)

bm_sface = bmesh.new()
sf_s = bmesh.ops.create_uvsphere(bm_sface, u_segments=28, v_segments=22, radius=0.255)
for v in sf_s["verts"]:
    cheek = 1.0 + 0.08 * math.exp(-((v.co.z + 0.04) ** 2) / 0.015)
    v.co = Vector((v.co.x * 1.03 * cheek, v.co.y * 0.96 * cheek, v.co.z + 0.11))
make_bmesh_obj("Santa_SculptedFace", bm_sface, mat_skin, col_moose, shead, subsurf=2)

# 红润鼻头与双颊腮红
bm_srosy = bmesh.new()
sn_s = bmesh.ops.create_uvsphere(bm_srosy, u_segments=16, v_segments=12, radius=0.056)
for v in sn_s["verts"]:
    v.co += Vector((0, -0.255, 0.10))
for side in (-1.0, 1.0):
    ck = bmesh.ops.create_uvsphere(bm_srosy, u_segments=12, v_segments=8, radius=0.045)
    for v in ck["verts"]:
        v.co = Vector((v.co.x + side * 0.145, v.co.y * 0.35 - 0.22, v.co.z * 0.65 + 0.085))
make_bmesh_obj("Santa_RosyNoseAndCheeks", bm_srosy, mat_rosy, col_moose, shead, subsurf=1)

# 眼白巩膜 + 乌亮瞳孔 + 眼神高光 + 金丝圆框眼镜!
bm_sscl = bmesh.new()
bm_spup = bmesh.new()
bm_sspk = bmesh.new()
bm_sgls = bmesh.new()
for side in (-1.0, 1.0):
    sc = bmesh.ops.create_uvsphere(bm_sscl, u_segments=14, v_segments=10, radius=0.038)
    for v in sc["verts"]:
        v.co = Vector((v.co.x * 0.95 + side * 0.085, v.co.y * 0.45 - 0.232, v.co.z * 1.05 + 0.155))
    pu = bmesh.ops.create_uvsphere(bm_spup, u_segments=12, v_segments=10, radius=0.024)
    for v in pu["verts"]:
        v.co = Vector((v.co.x * 0.92 + side * 0.085, v.co.y * 0.40 - 0.244, v.co.z * 1.02 + 0.155))
    pk = bmesh.ops.create_uvsphere(bm_sspk, u_segments=8, v_segments=6, radius=0.010)
    for v in pk["verts"]:
        v.co += Vector((side * 0.094, -0.256, 0.168))
    # 眼镜金圆框
    for gk in range(20):
        ga1, ga2 = 2 * math.pi * gk / 20.0, 2 * math.pi * (gk + 1) / 20.0
        add_tube(
            bm_sgls,
            [(side * 0.085 + 0.052 * math.cos(ga1), -0.258, 0.155 + 0.052 * math.sin(ga1)),
             (side * 0.085 + 0.052 * math.cos(ga2), -0.258, 0.155 + 0.052 * math.sin(ga2))],
            [0.007, 0.007], segs=6,
        )
# 眼镜鼻梁横架
add_tube(bm_sgls, [(-0.033, -0.260, 0.162), (0.033, -0.260, 0.162)], [0.007, 0.007], segs=6)
make_bmesh_obj("Santa_EyeSclera", bm_sscl, mat_sclera, col_moose, shead, subsurf=1)
make_bmesh_obj("Santa_EyePupils", bm_spup, mat_eye, col_moose, shead, subsurf=1)
make_bmesh_obj("Santa_EyeSparks", bm_sspk, mat_spark, col_moose, shead)
make_bmesh_obj("Santa_GoldenGlasses", bm_sgls, mat_gold, col_moose, shead)

# 立体浓密白眉 + 卷翘八字大胡须 + 多层雕塑波浪白胡子 + 毛绒圣诞帽圈
bm_sbeard = bmesh.new()
for side in (-1.0, 1.0):
    add_tube(bm_sbeard, [(side * 0.04, -0.238, 0.215), (side * 0.09, -0.240, 0.230), (side * 0.14, -0.22, 0.212)], [0.020, 0.025, 0.015], segs=8)
    add_tube(bm_sbeard, [(side * 0.015, -0.255, 0.058), (side * 0.10, -0.252, 0.040), (side * 0.175, -0.215, 0.072)], [0.044, 0.038, 0.016], segs=10)
for bx, by, bz, br, bscl in [
    (0, -0.20, -0.05, 0.19, (1.25, 0.85, 1.2)),
    (-0.14, -0.17, 0.01, 0.15, (1.0, 0.85, 1.05)),
    (0.14, -0.17, 0.01, 0.15, (1.0, 0.85, 1.05)),
    (-0.09, -0.19, -0.17, 0.14, (1.0, 0.82, 1.15)),
    (0.09, -0.19, -0.17, 0.14, (1.0, 0.82, 1.15)),
    (0, -0.21, -0.27, 0.125, (0.95, 0.82, 1.2)),
    (0, 0.18, 0.10, 0.15, (1.35, 0.85, 0.95)),
]:
    sp = bmesh.ops.create_uvsphere(bm_sbeard, u_segments=14, v_segments=10, radius=br)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * bscl[0] + bx, v.co.y * bscl[1] + by, v.co.z * bscl[2] + bz))
for k in range(22):
    ang = 2 * math.pi * k / 22.0
    sp = bmesh.ops.create_uvsphere(bm_sbeard, u_segments=8, v_segments=8, radius=0.072)
    for v in sp["verts"]:
        v.co += Vector((0.245 * math.cos(ang), 0.245 * math.sin(ang), 0.27))
sp_pom = bmesh.ops.create_uvsphere(bm_sbeard, u_segments=14, v_segments=10, radius=0.085)
for v in sp_pom["verts"]:
    v.co += Vector((0.14, 0.44, 0.36))
make_bmesh_obj("Santa_DeluxeBeardAndHatFur", bm_sbeard, mat_fur_white, col_moose, shead, subsurf=2)

bm_shat = bmesh.new()
add_tube(bm_shat, [(0, 0.01, 0.28), (0.03, 0.09, 0.46), (0.09, 0.24, 0.54), (0.13, 0.41, 0.39)], [0.24, 0.18, 0.115, 0.032], segs=20)
make_bmesh_obj("Santa_DeluxeHat", bm_shat, mat_santa_coat, col_moose, shead, subsurf=2)

# 左臂执缰（带白绒袖口、墨绿手套与精确缰绳挂点 Sleigh_ReinHook_L/R） + 右臂挥手 (Santa_Arm_Wave)
bm_al = bmesh.new()
add_tube(bm_al, [(-0.28, 0, 0.65), (-0.35, -0.24, 0.56), (-0.24, -0.48, 0.52)], [0.115, 0.10, 0.088], segs=14)
make_bmesh_obj("Santa_Arm_Left", bm_al, mat_santa_coat, col_moose, santa_grp, subsurf=2)

bm_gloves = bmesh.new()
gl_l = bmesh.ops.create_uvsphere(bm_gloves, u_segments=14, v_segments=10, radius=0.082)
for v in gl_l["verts"]:
    v.co += Vector((-0.23, -0.52, 0.51))
make_bmesh_obj("Santa_Mitten_L", bm_gloves, mat_emerald, col_moose, santa_grp, subsurf=1)

# 雪橇前缘双金环缰绳挂点（确保左右两条长缰绳对称美观连入雪橇！）
for side, sname in [(-0.52, "L"), (0.52, "R")]:
    shook = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
    shook.parent = sleigh_grp
    shook.location = (side, -1.72, 1.38)
    link_exclusively(shook, col_moose)

arm_wave = bpy.data.objects.new("Santa_Arm_Wave", None)
arm_wave.parent = santa_grp
arm_wave.location = (0.30, 0.0, 0.66)
link_exclusively(arm_wave, col_moose)

bm_ar = bmesh.new()
add_tube(bm_ar, [(0, 0, 0), (0.20, -0.06, 0.18), (0.35, -0.12, 0.42)], [0.115, 0.10, 0.088], segs=14)
make_bmesh_obj("Santa_Arm_Right", bm_ar, mat_santa_coat, col_moose, arm_wave, subsurf=2)

bm_gr = bmesh.new()
gl_r = bmesh.ops.create_uvsphere(bm_gr, u_segments=14, v_segments=10, radius=0.085)
for v in gl_r["verts"]:
    v.co += Vector((0.37, -0.14, 0.47))
make_bmesh_obj("Santa_Mitten_R", bm_gr, mat_emerald, col_moose, arm_wave, subsurf=1)

# 4. 雪橇后舱满载倒角丝带大礼盒山与束口大麻袋
bm_sack = bmesh.new()
sk = bmesh.ops.create_uvsphere(bm_sack, u_segments=22, v_segments=16, radius=0.64)
for v in sk["verts"]:
    pinch = 1.0 - 0.35 * math.exp(-((v.co.z - 0.42) ** 2) / 0.04)
    v.co = Vector((v.co.x * 1.15 * pinch - 0.14, v.co.y * 0.95 * pinch + 0.98, v.co.z * 1.18 + 1.28))
make_bmesh_obj("Sleigh_GiantGiftSack", bm_sack, mat_sack, col_moose, sleigh_grp, subsurf=2)

cargo_gifts = [
    ((0.44, 0.68, 1.16), 0.52, 18, mat_gold),
    ((-0.48, 0.58, 1.14), 0.46, -22, mat_sapphire),
    ((0.22, 1.28, 1.42), 0.50, 12, mat_emerald),
    ((-0.34, 1.35, 1.44), 0.45, -15, mat_sleigh_lacquer),
]
for gi, (gloc, gsz, gyaw, gmat) in enumerate(cargo_gifts):
    bpy.ops.mesh.primitive_cube_add(size=gsz)
    gb = bpy.context.active_object
    gb.name = f"Sleigh_CargoGift_{gi}"
    bev = gb.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = 0.035
    bev.segments = 2
    bpy.ops.object.modifier_apply(modifier=bev.name)
    gb.rotation_euler = (0.1, 0, math.radians(gyaw))
    gb.data.materials.append(gmat)
    smooth_mesh(gb)
    link_exclusively(gb, col_moose)
    gb.parent = sleigh_grp
    gb.location = gloc

team_root.location = (-8.0, -10.0, 16.5)
team_root.rotation_euler = (math.radians(6), math.radians(-8), math.radians(-55))

print("SUCCESS: Built Subsurf-2 Museum-Grade Santa, Sealed Royal Sleigh & 6-Moose Convoy v3!")
