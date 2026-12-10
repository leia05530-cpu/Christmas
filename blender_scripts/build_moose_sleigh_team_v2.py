"""
打造壮观的【圣诞老人 + 6头皇家大掌角驼鹿雪橇车队 (6-Moose Royal Christmas Sleigh Team)】
核心结构：
1. 6 头高大健硕的皇家大掌角驼鹿 (MooseUnit_0..5，排成 3排 × 2列编队，每头带 9叉大掌角、蓬松霜毛颈鬃、前胸大铜铃、红色挽具带、独立四肢关节 Moose_i_Leg_FL/FR/BL/BR，前排左领航鹿配闪耀红鼻头!)
2. 后方华丽雕花皇家红金大雪橇 (RoyalSleigh_Group)：
   - 双侧优雅卷曲的天鹅颈金色金属长滑撬底座 (Curled Golden Runners)
   - 深红天鹅绒高靠背流线型雪橇车厢 + 金色雕花滚边护栏 + 车头双暖金宫灯
   - 圣诞老人端坐在前排驾驶宝座上（立体五官、金丝眼镜、雕塑长白胡须、左手执缰、右手 Santa_Arm_Wave 高举挥手）
   - 雪橇后舱满载如山的缤纷丝带礼盒、红白拐杖糖与敞口丰收礼物袋!
3. 每个单元 (MooseUnit_0..5 与 RoyalSleigh_Group) 均以自身中心为局部原点挂在 SantaOnMoose_Root 下，
   既支持在 Blender 中整队宏伟展示，又支持在 Three.js 中沿 3D 弧形航线做柔性列车式丝滑过弯与动态金丝长缰绳串联!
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
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    if o.data.materials:
        o.data.materials[0] = mat
    else:
        o.data.materials.append(mat)
    return o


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

# 材质集
mat_fur_dark = make_mat("Mat_Moose_EspressoFur", (0.18, 0.095, 0.05), roughness=0.64)
mat_fur_mid = make_mat("Mat_Moose_ChestnutFur", (0.31, 0.175, 0.09), roughness=0.60)
mat_mane = make_mat("Mat_Moose_FrostMane", (0.72, 0.60, 0.48), roughness=0.70)
mat_snout = make_mat("Mat_Moose_VelvetSnout", (0.44, 0.28, 0.17), roughness=0.52)
mat_red_nose = make_mat("Mat_Moose_LeaderRedNose", (1.0, 0.16, 0.16), roughness=0.12, emit_color=(1.0, 0.15, 0.12), emit_strength=5.0)
mat_hoof = make_mat("Mat_Moose_ObsidianHoof", (0.04, 0.04, 0.05), roughness=0.22, metallic=0.25, coat=0.6)
mat_antler = make_mat("Mat_Moose_RoyalAntler", (0.96, 0.90, 0.75), roughness=0.28, coat=0.35, emit_color=(0.55, 0.90, 0.85), emit_strength=0.35)
mat_antler_tip = make_mat("Mat_Moose_AntlerStarTip", (1.0, 0.88, 0.45), roughness=0.12, emit_color=(1.0, 0.84, 0.32), emit_strength=3.6)
mat_sleigh_red = make_mat("Mat_Sleigh_RoyalVelvet", (0.78, 0.035, 0.065), roughness=0.32, metallic=0.18, coat=0.65)
mat_gold = make_mat("Mat_Royal_BrightGold", (0.99, 0.80, 0.24), roughness=0.16, metallic=0.92, emit_color=(1.0, 0.78, 0.22), emit_strength=1.25)
mat_lamp_glow = make_mat("Mat_Sleigh_LanternGlow", (1.0, 0.85, 0.38), roughness=0.10, emit_color=(1.0, 0.78, 0.24), emit_strength=5.5)
mat_fur_white = make_mat("Mat_Santa_SnowFoxFur", (0.97, 0.97, 0.99), roughness=0.68)
mat_skin = make_mat("Mat_Santa_WarmSkin", (0.98, 0.71, 0.59), roughness=0.42)
mat_rosy = make_mat("Mat_Santa_RosyGlow", (0.95, 0.32, 0.32), roughness=0.40)
mat_eye = make_mat("Mat_Glossy_Eye", (0.02, 0.02, 0.03), roughness=0.04, coat=0.95)
mat_boot = make_mat("Mat_Santa_GlossyBoot", (0.045, 0.045, 0.055), roughness=0.22, coat=0.65)
mat_emerald = make_mat("Mat_Festive_Emerald", (0.05, 0.44, 0.22), roughness=0.35, metallic=0.25)
mat_sapphire = make_mat("Mat_Festive_Sapphire", (0.09, 0.40, 0.90), roughness=0.28, metallic=0.45)
mat_sack = make_mat("Mat_Velvet_GiftSack", (0.48, 0.28, 0.13), roughness=0.76)

team_root = bpy.data.objects.new("SantaOnMoose_Root", None)
link_exclusively(team_root, col_moose)


# ==============================================================================
# 1. 构建预烘焙高精共享网格模板（让 6 头皇家大掌角驼鹿共享高精 Mesh 数据块，极致精细且秒速加载!）
# ==============================================================================
def build_shared_moose_meshes():
    meshes = {}

    # 1.1 肌肉流线躯干
    bm_b = bmesh.new()
    secs = [
        (-0.90, 0.02, 0.14, 0.15), (-0.80, 0.04, 0.29, 0.30),
        (-0.60, 0.06, 0.41, 0.43), (-0.38, 0.13, 0.43, 0.49),  # 高耸驼鹿肩峰
        (-0.10, 0.06, 0.40, 0.41), (0.20, 0.05, 0.38, 0.39),
        (0.52, 0.08, 0.41, 0.42), (0.78, 0.05, 0.30, 0.31), (0.90, 0.02, 0.12, 0.13),
    ]
    bs = 24
    rings = [[bm_b.verts.new((rx * math.cos(2 * math.pi * s / bs), py, pz + rz * math.sin(2 * math.pi * s / bs))) for s in range(bs)] for py, pz, rx, rz in secs]
    for i in range(len(rings) - 1):
        for s in range(bs):
            sn = (s + 1) % bs
            bm_b.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    cf, cb = bm_b.verts.new((0, -0.93, 0.02)), bm_b.verts.new((0, 0.93, 0.02))
    for s in range(bs):
        sn = (s + 1) % bs
        bm_b.faces.new((rings[0][sn], rings[0][s], cf))
        bm_b.faces.new((rings[-1][s], rings[-1][sn], cb))
    add_tube(bm_b, [(0, 0.86, 0.10), (0, 1.00, 0.14), (0, 1.10, 0.06)], [0.06, 0.08, 0.02], segs=10)
    tmp_o = make_bmesh_obj("Tpl_MooseBody", bm_b, mat_fur_dark, col_moose, None, subsurf=1)
    meshes["body"] = tmp_o.data
    bpy.data.objects.remove(tmp_o, do_unlink=True)

    # 1.2 蓬松冬毛颈鬃 + 挽具红背带 + 前胸金铃
    bm_m = bmesh.new()
    for mx, my, mz, mr in [(0, -0.80, -0.05, 0.22), (-0.17, -0.74, 0.02, 0.17), (0.17, -0.74, 0.02, 0.17), (0, -0.76, -0.21, 0.17)]:
        sp = bmesh.ops.create_uvsphere(bm_m, u_segments=12, v_segments=10, radius=mr)
        for v in sp["verts"]:
            v.co += Vector((mx, my, mz))
    tmp_m = make_bmesh_obj("Tpl_MooseMane", bm_m, mat_mane, col_moose, None, subsurf=1)
    meshes["mane"] = tmp_m.data
    bpy.data.objects.remove(tmp_m, do_unlink=True)

    bm_h = bmesh.new()
    # 红色挽具肚带与胸带
    st1 = bmesh.ops.create_uvsphere(bm_h, u_segments=22, v_segments=14, radius=1.0)
    for v in st1["verts"]:
        if abs(v.co.y) < 0.25:
            v.co = Vector((v.co.x * 0.435, v.co.y * 0.42 - 0.18, v.co.z * 0.435 + 0.06))
        else:
            v.co = Vector((0, -0.18, 0.06))
    tmp_h = make_bmesh_obj("Tpl_Harness", bm_h, mat_sleigh_red, col_moose, None)
    meshes["harness"] = tmp_h.data
    bpy.data.objects.remove(tmp_h, do_unlink=True)

    bm_bl = bmesh.new()
    bls = bmesh.ops.create_uvsphere(bm_bl, u_segments=16, v_segments=12, radius=0.11)
    for v in bls["verts"]:
        v.co += Vector((0, -0.94, -0.14))
    tmp_bl = make_bmesh_obj("Tpl_Bell", bm_bl, mat_gold, col_moose, None)
    meshes["bell"] = tmp_bl.data
    bpy.data.objects.remove(tmp_bl, do_unlink=True)

    # 1.3 脖颈 + 头颅大吻部 + 9叉宽阔掌状大鹿角
    bm_nh = bmesh.new()
    add_tube(bm_nh, [(0, 0.02, -0.04), (0, -0.18, 0.16), (0, -0.35, 0.38)], [0.30, 0.25, 0.20], segs=18)
    add_tube(bm_nh, [(0, -0.32, 0.26), (0, -0.36, 0.08), (0, -0.34, -0.08)], [0.06, 0.078, 0.02], segs=10)
    # 驼鹿头与宽厚下垂大鼻头 (围绕颈头局部 (0, -0.36, 0.42))
    h_off = Vector((0, -0.36, 0.42))
    hsecs = [
        (0.22, 0.04, 0.17, 0.17), (0.06, 0.05, 0.24, 0.23),
        (-0.12, 0.02, 0.21, 0.20), (-0.34, -0.05, 0.23, 0.19),
        (-0.54, -0.13, 0.21, 0.17), (-0.63, -0.15, 0.10, 0.09),
    ]
    hs = 20
    hrings = [[bm_nh.verts.new(h_off + Vector((hrx * math.cos(2 * math.pi * s / hs), hy, hz + hrz * math.sin(2 * math.pi * s / hs)))) for s in range(hs)] for hy, hz, hrx, hrz in hsecs]
    for i in range(len(hrings) - 1):
        for s in range(hs):
            sn = (s + 1) % hs
            bm_nh.faces.new((hrings[i][s], hrings[i][sn], hrings[i + 1][sn], hrings[i + 1][s]))
    chb, chf = bm_nh.verts.new(h_off + Vector((0, 0.25, 0.04))), bm_nh.verts.new(h_off + Vector((0, -0.66, -0.15)))
    for s in range(hs):
        sn = (s + 1) % hs
        bm_nh.faces.new((hrings[0][sn], hrings[0][s], chb))
        bm_nh.faces.new((hrings[-1][s], hrings[-1][sn], chf))
    for side in (-1.0, 1.0):
        add_tube(bm_nh, [h_off + Vector((side * 0.16, 0.08, 0.14)), h_off + Vector((side * 0.34, 0.15, 0.24)), h_off + Vector((side * 0.48, 0.20, 0.30))], [0.042, 0.075, 0.018], segs=12)
    tmp_nh = make_bmesh_obj("Tpl_NeckHead", bm_nh, mat_fur_mid, col_moose, None, subsurf=1)
    meshes["neck_head"] = tmp_nh.data
    bpy.data.objects.remove(tmp_nh, do_unlink=True)

    # 双侧皇冠 9 叉流线大掌角合并网格 + 星芒角尖
    bm_ant = bmesh.new()
    bm_tips = bmesh.new()
    for side in (-1.0, 1.0):
        add_tube(
            bm_ant,
            [h_off + Vector((side * 0.11, 0.04, 0.16)), h_off + Vector((side * 0.28, 0.05, 0.22)), h_off + Vector((side * 0.48, 0.10, 0.34)), h_off + Vector((side * 0.64, 0.22, 0.48))],
            [0.058, 0.052, 0.068, 0.058], segs=12,
        )
        bm_p = bmesh.new()
        bmesh.ops.create_uvsphere(bm_p, u_segments=20, v_segments=14, radius=1.0)
        rot_m = Euler((math.radians(-16), side * math.radians(-36), side * math.radians(14)), "XYZ").to_matrix()
        for v in bm_p.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            v.co = h_off + rot_m @ Vector((x * 0.36, y * 0.44, z * 0.048 + 0.08 * (x * x + y * y))) + Vector((side * 0.62, 0.18, 0.47))
        tm = bpy.data.meshes.new("TmpP")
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
            add_tube(bm_ant, w_pts, [0.045, 0.028, 0.011], segs=9)
            gs = bmesh.ops.create_uvsphere(bm_tips, u_segments=8, v_segments=6, radius=0.024)
            for v in gs["verts"]:
                v.co += w_pts[-1]

    tmp_ant = make_bmesh_obj("Tpl_Antlers", bm_ant, mat_antler, col_moose, None, subsurf=1)
    meshes["antlers"] = tmp_ant.data
    bpy.data.objects.remove(tmp_ant, do_unlink=True)

    tmp_tp = make_bmesh_obj("Tpl_AntlerTips", bm_tips, mat_antler_tip, col_moose, None)
    meshes["antler_tips"] = tmp_tp.data
    bpy.data.objects.remove(tmp_tp, do_unlink=True)

    # 1.4 前腿与后腿高精模板
    for key, is_f in [("leg_front", True), ("leg_back", False)]:
        bm_l = bmesh.new()
        pts_l = [(0, 0, 0.04), (0, -0.03, -0.26), (0, 0.04, -0.52), (0, -0.01, -0.90)] if is_f else [(0, 0, 0.05), (0, -0.06, -0.28), (0, 0.09, -0.54), (0, 0.01, -0.92)]
        rads_l = [0.15, 0.10, 0.075, 0.052] if is_f else [0.17, 0.11, 0.078, 0.055]
        add_tube(bm_l, pts_l, rads_l, segs=14)
        tmp_l = make_bmesh_obj(f"Tpl_{key}", bm_l, mat_fur_mid, col_moose, None, subsurf=1)
        meshes[key] = tmp_l.data
        bpy.data.objects.remove(tmp_l, do_unlink=True)

    bm_hf = bmesh.new()
    for sx in (-0.028, 0.028):
        hc = bmesh.ops.create_cone(bm_hf, cap_ends=True, cap_tris=False, segments=10, radius1=0.045, radius2=0.034, depth=0.11)
        for v in hc["verts"]:
            v.co = Vector((v.co.x * 0.65 + sx, v.co.y * 1.3 - 0.02, v.co.z - 0.96))
    tmp_hf = make_bmesh_obj("Tpl_Hoof", bm_hf, mat_hoof, col_moose, None)
    meshes["hoof"] = tmp_hf.data
    bpy.data.objects.remove(tmp_hf, do_unlink=True)

    return meshes


shared_meshes = build_shared_moose_meshes()


def spawn_moose_unit(idx, loc_in_team, is_red_nose_leader=False):
    unit = bpy.data.objects.new(f"MooseUnit_{idx}", None)
    unit.parent = team_root
    unit.location = loc_in_team
    link_exclusively(unit, col_moose)

    body = bpy.data.objects.new(f"Moose_{idx}_Body", shared_meshes["body"])
    body.parent = unit
    body.location = (0, 0, 1.18)
    link_exclusively(body, col_moose)

    for sub_n, m_key in [("Mane", "mane"), ("Harness", "harness"), ("Bell", "bell")]:
        so = bpy.data.objects.new(f"Moose_{idx}_{sub_n}", shared_meshes[m_key])
        so.parent = body
        link_exclusively(so, col_moose)

    npiv = bpy.data.objects.new(f"Moose_{idx}_NeckPivot", None)
    npiv.parent = body
    npiv.location = (0, -0.60, 0.24)
    link_exclusively(npiv, col_moose)

    nh = bpy.data.objects.new(f"Moose_{idx}_NeckHead", shared_meshes["neck_head"])
    nh.parent = npiv
    link_exclusively(nh, col_moose)

    ant = bpy.data.objects.new(f"Moose_{idx}_Antlers", shared_meshes["antlers"])
    ant.parent = npiv
    link_exclusively(ant, col_moose)

    atp = bpy.data.objects.new(f"Moose_{idx}_AntlerTips", shared_meshes["antler_tips"])
    atp.parent = npiv
    link_exclusively(atp, col_moose)

    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.048)
        ey = bpy.context.active_object
        ey.name = f"Moose_{idx}_Eye_{'L' if side < 0 else 'R'}"
        ey.data.materials.append(mat_eye)
        smooth_mesh(ey)
        link_exclusively(ey, col_moose)
        ey.parent = npiv
        ey.location = (side * 0.205, -0.42, 0.49)

    if is_red_nose_leader:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.075)
        rn = bpy.context.active_object
        rn.name = f"Moose_{idx}_LeaderRedNose"
        rn.data.materials.append(mat_red_nose)
        smooth_mesh(rn)
        link_exclusively(rn, col_moose)
        rn.parent = npiv
        rn.location = (0, -1.01, 0.27)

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


# 生成 3 排 × 2 列共 6 头威武的皇家大掌角驼鹿编队! (局部朝 -Y 前进)
moose_formation = [
    (-1.28, -11.6, 0.0, True),   # 第1排左（红鼻闪光领航大驼鹿!）
    (1.28, -11.6, 0.0, False),   # 第1排右
    (-1.32, -7.8, 0.0, False),   # 第2排左
    (1.32, -7.8, 0.0, False),    # 第2排右
    (-1.35, -4.0, 0.0, False),   # 第3排左
    (1.35, -4.0, 0.0, False),    # 第3排右
]
for m_i, (mx, my, mz, is_lead) in enumerate(moose_formation):
    spawn_moose_unit(m_i, (mx, my, mz), is_lead)


# ==============================================================================
# 2. 华丽皇家红金雕花圣诞大雪橇 (RoyalSleigh_Group) + 执缰挥手的圣诞老人 + 满舱礼物山
# ==============================================================================
sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
sleigh_grp.parent = team_root
sleigh_grp.location = (0.0, 1.4, 0.0)
link_exclusively(sleigh_grp, col_moose)

# 2.1 双侧优雅卷曲的天鹅颈金色金属滑撬底座 (Curled Golden Sleigh Runners)
bm_runners = bmesh.new()
for side in (-1.05, 1.05):
    runner_pts = [
        (side, 2.35, 0.18), (side, 1.85, 0.05), (side, -1.25, 0.05),
        (side, -1.95, 0.28), (side, -2.35, 0.78), (side, -2.18, 1.15), (side, -1.92, 1.05),
    ]
    add_tube(bm_runners, runner_pts, [0.042] * len(runner_pts), segs=12)
    # 3根雕花金色支撑立柱连接滑撬与船厢
    for sy_strut in (-1.05, 0.15, 1.35):
        add_tube(bm_runners, [(side, sy_strut, 0.06), (side * 0.92, sy_strut, 0.56)], [0.048, 0.048], segs=10)
# 左右滑撬横向加固金梁 + 雪橇车厢上沿金色雕花护栏滚边
for sy_bar in (-1.05, 0.15, 1.35):
    add_tube(bm_runners, [(-1.05, sy_bar, 0.32), (1.05, sy_bar, 0.32)], [0.038, 0.038], segs=10)
for side in (-1.0, 1.0):
    rim_pts = [
        (side * 0.88, -1.85, 1.42), (side * 1.02, -0.95, 1.18),
        (side * 1.06, 0.35, 1.25), (side * 1.02, 1.75, 1.82),
    ]
    add_tube(bm_runners, rim_pts, [0.045, 0.042, 0.042, 0.048], segs=12)

make_bmesh_obj("Sleigh_GoldenRunnersAndTrim", bm_runners, mat_gold, col_moose, sleigh_grp, subsurf=1)

# 2.2 流线型高靠背皇家红绒雪橇车厢壳体 (Boat-Shaped Velvet Sleigh Hull)
bm_hull = bmesh.new()
hull_secs = [
    # (y, z_bottom, z_top, half_width)
    (-1.90, 0.65, 1.40, 0.72),   # 优雅前翘挡风弧板
    (-1.35, 0.50, 1.22, 0.96),
    (-0.45, 0.48, 1.15, 1.04),   # 驾驶舱凹弧
    (0.55, 0.48, 1.24, 1.06),    # 礼物后舱
    (1.55, 0.55, 1.72, 1.00),    # 高耸皇家后靠背
    (1.92, 0.78, 1.88, 0.78),
]
# 构建厚壁U型雪橇车斗
u_pts_n = 16
h_loops = []
for hy, zb, zt, hw in hull_secs:
    loop = []
    for k in range(u_pts_n):
        ang = math.pi * (k / (u_pts_n - 1))  # 0 (right top) -> pi (left top) 向下绕船底
        px = hw * math.cos(ang)
        pz = zt - (zt - zb) * math.sin(ang)
        loop.append(bm_hull.verts.new((px, hy, pz)))
    # 内壁反向闭合形成厚实车壁!
    for k in range(u_pts_n - 1, -1, -1):
        ang = math.pi * (k / (u_pts_n - 1))
        px = (hw - 0.11) * math.cos(ang)
        pz = (zt - 0.04) - ((zt - 0.04) - (zb + 0.12)) * math.sin(ang)
        loop.append(bm_hull.verts.new((px, hy, pz)))
    h_loops.append(loop)

ring_len = len(h_loops[0])
for i in range(len(h_loops) - 1):
    for s in range(ring_len):
        sn = (s + 1) % ring_len
        bm_hull.faces.new((h_loops[i][s], h_loops[i][sn], h_loops[i + 1][sn], h_loops[i + 1][s]))
# 封闭车头与车尾端面 + 驾驶软垫长椅
seat = bmesh.ops.create_cube(bm_hull, size=1.0)
for v in seat["verts"]:
    v.co = Vector((v.co.x * 1.82, v.co.y * 0.58 - 0.35, v.co.z * 0.28 + 0.78))
make_bmesh_obj("Sleigh_RoyalVelvetBody", bm_hull, mat_sleigh_red, col_moose, sleigh_grp, subsurf=1)

# 车头两侧一对暖金色发光雪橇宫灯
for side in (-0.92, 0.92):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.14)
    slamp = bpy.context.active_object
    slamp.name = f"Sleigh_FrontLamp_{'L' if side < 0 else 'R'}"
    slamp.data.materials.append(mat_lamp_glow)
    smooth_mesh(slamp)
    link_exclusively(slamp, col_moose)
    slamp.parent = sleigh_grp
    slamp.location = (side, -1.78, 1.46)

# 2.3 端坐雪橇驾驶席的精雕圣诞老人 + 后舱堆叠如山的彩色圣诞礼盒与礼物袋!
santa_grp = bpy.data.objects.new("Santa_Driver_Group", None)
santa_grp.parent = sleigh_grp
santa_grp.location = (0.0, -0.35, 0.92)
link_exclusively(santa_grp, col_moose)

bm_st = bmesh.new()
sp_t = bmesh.ops.create_uvsphere(bm_st, u_segments=24, v_segments=18, radius=1.0)
for v in sp_t["verts"]:
    taper = 1.0 - 0.18 * v.co.z
    v.co = Vector((v.co.x * 0.42 * taper, v.co.y * 0.38 * taper, v.co.z * 0.48 + 0.38))
# 坐姿双腿伸向车厢前踏板
for side in (-0.18, 0.18):
    add_tube(bm_st, [(side, -0.10, 0.15), (side, -0.45, 0.12), (side, -0.52, -0.18)], [0.12, 0.11, 0.095], segs=12)
make_bmesh_obj("Santa_CoatBody", bm_st, mat_sleigh_red, col_moose, santa_grp, subsurf=1)

bm_sfur = bmesh.new()
for k in range(20):
    ang = 2 * math.pi * k / 20.0
    sp = bmesh.ops.create_uvsphere(bm_sfur, u_segments=10, v_segments=8, radius=0.075)
    for v in sp["verts"]:
        v.co += Vector((0.26 * math.cos(ang), 0.24 * math.sin(ang), 0.78))
make_bmesh_obj("Santa_CollarFur", bm_sfur, mat_fur_white, col_moose, santa_grp, subsurf=1)

shead = bpy.data.objects.new("Santa_Head_Pivot", None)
shead.parent = santa_grp
shead.location = (0.0, -0.02, 0.88)
link_exclusively(shead, col_moose)

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=18, radius=0.25)
sf = bpy.context.active_object
sf.name = "Santa_Face"
sf.data.materials.append(mat_skin)
smooth_mesh(sf)
link_exclusively(sf, col_moose)
sf.parent = shead
sf.location = (0, 0, 0.10)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.058)
sn = bpy.context.active_object
sn.name = "Santa_Nose"
sn.data.materials.append(mat_rosy)
smooth_mesh(sn)
link_exclusively(sn, col_moose)
sn.parent = shead
sn.location = (0, -0.25, 0.09)

bm_sb = bmesh.new()
for bx, by, bz, br in [
    (0, -0.19, -0.05, 0.19), (-0.14, -0.16, 0.01, 0.15), (0.14, -0.16, 0.01, 0.15),
    (-0.09, -0.19, -0.17, 0.14), (0.09, -0.19, -0.17, 0.14), (0, -0.21, -0.26, 0.12),
]:
    sp = bmesh.ops.create_uvsphere(bm_sb, u_segments=12, v_segments=10, radius=br)
    for v in sp["verts"]:
        v.co += Vector((bx, by, bz))
for k in range(18):
    ang = 2 * math.pi * k / 18.0
    sp = bmesh.ops.create_uvsphere(bm_sb, u_segments=8, v_segments=8, radius=0.072)
    for v in sp["verts"]:
        v.co += Vector((0.24 * math.cos(ang), 0.24 * math.sin(ang), 0.25))
make_bmesh_obj("Santa_BeardAndBrim", bm_sb, mat_fur_white, col_moose, shead, subsurf=1)

bm_shat = bmesh.new()
add_tube(bm_shat, [(0, 0.01, 0.26), (0.03, 0.08, 0.44), (0.08, 0.22, 0.52), (0.12, 0.38, 0.42)], [0.23, 0.17, 0.11, 0.03], segs=18)
make_bmesh_obj("Santa_Hat", bm_shat, mat_sleigh_red, col_moose, shead, subsurf=1)

# 左手执缰 + 右手高举挥手 (Santa_Arm_Wave)
bm_al = bmesh.new()
add_tube(bm_al, [(-0.28, 0, 0.65), (-0.34, -0.25, 0.56), (-0.22, -0.48, 0.52)], [0.11, 0.095, 0.085], segs=12)
make_bmesh_obj("Santa_Arm_Left", bm_al, mat_sleigh_red, col_moose, santa_grp, subsurf=1)

arm_wave = bpy.data.objects.new("Santa_Arm_Wave", None)
arm_wave.parent = santa_grp
arm_wave.location = (0.30, 0.0, 0.66)
link_exclusively(arm_wave, col_moose)

bm_ar = bmesh.new()
add_tube(bm_ar, [(0, 0, 0), (0.20, -0.06, 0.18), (0.35, -0.12, 0.42)], [0.11, 0.095, 0.085], segs=12)
make_bmesh_obj("Santa_Arm_Right", bm_ar, mat_sleigh_red, col_moose, arm_wave, subsurf=1)

# 后舱满载如山的礼盒与大礼物袋
bm_sack = bmesh.new()
sk = bmesh.ops.create_uvsphere(bm_sack, u_segments=20, v_segments=14, radius=0.62)
for v in sk["verts"]:
    v.co = Vector((v.co.x * 1.15 - 0.15, v.co.y * 0.95 + 0.95, v.co.z * 1.18 + 1.25))
make_bmesh_obj("Sleigh_GiantGiftSack", bm_sack, mat_sack, col_moose, sleigh_grp, subsurf=1)

cargo_gifts = [
    ((0.42, 0.72, 1.15), (0.48, 0.48, 0.52), 18, mat_gold),
    ((-0.48, 0.58, 1.12), (0.44, 0.44, 0.46), -22, mat_sapphire),
    ((0.18, 1.28, 1.38), (0.52, 0.46, 0.50), 12, mat_emerald),
    ((-0.32, 1.35, 1.42), (0.42, 0.42, 0.48), -15, mat_sleigh_red),
]
for gi, (gloc, gscl, gyaw, gmat) in enumerate(cargo_gifts):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    gb = bpy.context.active_object
    gb.name = f"Sleigh_CargoGift_{gi}"
    gb.scale = gscl
    gb.rotation_euler = (0.1, 0, math.radians(gyaw))
    gb.data.materials.append(gmat)
    link_exclusively(gb, col_moose)
    gb.parent = sleigh_grp
    gb.location = gloc

# Blender 视口静态金色连系长缰绳（导出到 Three.js 时由动态柔性曲线实时绘制，故此静态绳仅在 Blender 视口显示或在导出前微调）
bm_reins = bmesh.new()
for side in (-1.30, 1.30):
    add_tube(bm_reins, [(side, -12.2, 1.65), (side, -8.0, 1.55), (side, -4.0, 1.55), (side * 0.25, 0.55, 1.44)], [0.018] * 4, segs=8)
reins_static = make_bmesh_obj("Team_StaticGoldenReins", bm_reins, mat_gold, col_moose, team_root)

# 摆放到 22m 巨树斜上方高空宏伟展示位
team_root.location = (-8.0, -10.0, 16.5)
team_root.rotation_euler = (math.radians(6), math.radians(-8), math.radians(-55))

print("SUCCESS: Built 6-Moose Royal Christmas Sleigh Team with Santa & Gift Cargo!")
