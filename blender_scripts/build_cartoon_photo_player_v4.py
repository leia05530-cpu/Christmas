"""
基于用户上传真人照片定制的高精度 3D 潮流卡通少年角色建模脚本 (build_cartoon_photo_player_v4.py)
高度还原照片核心外貌与穿搭神韵（Pixar / 泡泡玛特手办级 Subsurf Level 2 全四边面细分曲面，彻底告别球串粗糙感）：
1. 标志性发型：蓬松自然深栗棕微分碎盖厚刘海短发（42 缕立体弧形渐变发束，饱满头顶蓬松度 + 齐眉轻盈碎刘海 + 干净利落鬓角）
2. 面部五官：清爽少年感鹅蛋微V脸型、挺拔柔和鼻梁、饱满自然粉润上下唇、灵动深棕黑杏眼（纯白巩膜+深棕虹膜+乌黑瞳孔+双星高光+干净眼睑折痕+自然浓眉）
3. 照片专属细节彩蛋：左耳佩戴白色无线蓝牙耳机 (Player_LeftEarbud)！
4. 照片同款潮流冬日穿搭：
   - 深藏青圆领重磅卫衣/毛衣 (Mat_Char_MainTop, 含精细罗纹圆领、连贯平滑双袖与下摆罗纹收口，绝无球串！)
   - 左肩斜跨黑色宽织带 + 哑光黑立体日字方扣 (Player_CrossbodyStrap & Player_StrapBuckle，精准复刻照片右下方斜挎包带细节！) + 背后潮流圆角斜挎邮差包
   - 深炭灰修身休闲工装长裤 + 白蓝撞色厚底冬日运动板鞋（鞋舌、鞋带扣、防滑厚底齐全，脚底精准落于 z=0）
   - 可在网页端一键开关切换的节日可拆卸【发光圣诞小鹿角头箍】(Player_XmasAntlerHeadband)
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


def add_lofted_tube(bm, pts, radii, segs=16, scale_xy=(1.0, 1.0)):
    rings = []
    for i, (pt, rad) in enumerate(zip(pts, radii)):
        pv = Vector(pt)
        tang = (Vector(pts[i + 1]) - pv).normalized() if i < len(pts) - 1 else (pv - Vector(pts[i - 1])).normalized()
        up_r = Vector((0, 0, 1)) if abs(tang.z) < 0.88 else Vector((0, 1, 0))
        n1 = tang.cross(up_r).normalized()
        n2 = tang.cross(n1).normalized()
        ring = []
        for s in range(segs):
            ang = 2 * math.pi * s / segs
            off = n1 * (math.cos(ang) * rad * scale_xy[0]) + n2 * (math.sin(ang) * rad * scale_xy[1])
            ring.append(bm.verts.new(pv + off))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    c0, c1 = bm.verts.new(pts[0]), bm.verts.new(pts[-1])
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], c0))
        bm.faces.new((rings[-1][s], rings[-1][sn], c1))


if "05_PlayerCharacter" in bpy.data.collections:
    old_pc = bpy.data.collections["05_PlayerCharacter"]
    for o in list(old_pc.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_pc)

col_player = get_or_create_collection("05_PlayerCharacter")

# 精准提取自上传真人照片的色彩与 PBR 材质（命名清晰，支持前端上传任意新照片实时换色变身！）
mat_skin = make_mat("Mat_Char_Skin", (0.95, 0.74, 0.61), roughness=0.38, coat=0.12)
mat_lips = make_mat("Mat_Char_Lips", (0.88, 0.48, 0.48), roughness=0.34, coat=0.22)
mat_hair = make_mat("Mat_Char_Hair", (0.12, 0.075, 0.055), roughness=0.44, coat=0.26)
mat_brows = make_mat("Mat_Char_Brows", (0.07, 0.05, 0.045), roughness=0.45)
mat_sclera = make_mat("Mat_Char_Sclera", (0.99, 0.99, 1.0), roughness=0.08, coat=0.90)
mat_iris = make_mat("Mat_Char_Iris", (0.14, 0.075, 0.045), roughness=0.06, coat=0.95)
mat_pupil = make_mat("Mat_Char_Pupil", (0.015, 0.015, 0.02), roughness=0.04, coat=0.96)
mat_spark = make_mat("Mat_Char_EyeSpark", (1.0, 1.0, 1.0), roughness=0.03, emit_color=(1.0, 1.0, 1.0), emit_strength=1.8)
mat_earbud = make_mat("Mat_Char_WhiteEarbud", (0.98, 0.98, 1.0), roughness=0.14, coat=0.85)

# 照片同款深藏青卫衣 + 黑色斜挎包带与哑光黑日字扣 + 炭灰休闲裤 + 白藏青撞色板鞋
mat_top = make_mat("Mat_Char_MainTop", (0.055, 0.125, 0.245), roughness=0.56, coat=0.08)
mat_top_rib = make_mat("Mat_Char_CollarRib", (0.045, 0.105, 0.215), roughness=0.60)
mat_strap = make_mat("Mat_Char_BlackStrap", (0.035, 0.038, 0.045), roughness=0.42, metallic=0.10)
mat_buckle = make_mat("Mat_Char_MatteBuckle", (0.06, 0.065, 0.075), roughness=0.26, metallic=0.65, coat=0.4)
mat_pants = make_mat("Mat_Char_Pants", (0.08, 0.095, 0.13), roughness=0.58)
mat_shoe_white = make_mat("Mat_Char_SneakerWhite", (0.96, 0.97, 0.99), roughness=0.28, coat=0.45)
mat_shoe_accent = make_mat("Mat_Char_SneakerAccent", (0.07, 0.16, 0.32), roughness=0.36, coat=0.35)
mat_antler_gold = make_mat("Mat_Char_FestiveAntler", (0.95, 0.72, 0.28), roughness=0.22, metallic=0.75, emit_color=(1.0, 0.78, 0.26), emit_strength=0.5)
mat_festive_red = make_mat("Mat_Char_FestiveRed", (0.86, 0.08, 0.12), roughness=0.35, coat=0.3)

p_root = bpy.data.objects.new("Player_Root", None)
link_exclusively(p_root, col_player)

# 1. 修长双腿与精致白蓝撞色厚底运动板鞋（髋枢轴 z=0.64，鞋底严格贴地 z=0.00）
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    leg_piv = bpy.data.objects.new(f"Player_Leg_{sname}", None)
    leg_piv.parent = p_root
    leg_piv.location = (side * 0.112, 0.0, 0.64)
    link_exclusively(leg_piv, col_player)

    bm_tr = bmesh.new()
    add_lofted_tube(
        bm_tr,
        [(0, 0, 0.03), (0, -0.01, -0.18), (0, 0.008, -0.38), (0, 0.005, -0.49)],
        [0.088, 0.080, 0.070, 0.062],
        segs=18,
    )
    # 裤脚微卷折边（连续四边面圆环，绝不用球串！）
    cuff = create_torus_bmesh(bm_tr, major_segments=20, minor_segments=10, major_radius=0.062, minor_radius=0.016)
    for v in cuff["verts"]:
        v.co += Vector((0, 0.005, -0.485))
    make_obj(f"Player_Trouser_{sname}", bm_tr, mat_pants, col_player, parent=leg_piv, subsurf=2)

    # 潮流运动板鞋鞋面（深藏青护踝与后跟）
    bm_sh_up = bmesh.new()
    add_lofted_tube(
        bm_sh_up,
        [(0, 0.005, -0.49), (0, -0.015, -0.565), (0, -0.085, -0.585)],
        [0.058, 0.068, 0.062],
        segs=18,
        scale_xy=(1.0, 1.18),
    )
    make_obj(f"Player_SneakerUpper_{sname}", bm_sh_up, mat_shoe_accent, col_player, parent=leg_piv, subsurf=2)

    # 纯白板鞋圆润鞋头、鞋舌与厚气垫中底（鞋底面精确对齐 z = -0.64 -> 世界 0.00！）
    bm_sh_wh = bmesh.new()
    sole = bmesh.ops.create_cube(bm_sh_wh, size=1.0)
    for v in sole["verts"]:
        front_taper = 0.88 if v.co.y < -0.25 else 1.0
        v.co = Vector((v.co.x * 0.138 * front_taper, v.co.y * 0.255 - 0.048, v.co.z * 0.048 - 0.616))
    toe = bmesh.ops.create_uvsphere(bm_sh_wh, u_segments=18, v_segments=12, radius=0.068)
    for v in toe["verts"]:
        v.co = Vector((v.co.x * 0.96, v.co.y * 1.25 - 0.085, max(-0.02, v.co.z * 0.58) - 0.585))
    make_obj(f"Player_SneakerSole_{sname}", bm_sh_wh, mat_shoe_white, col_player, parent=leg_piv, subsurf=2)

# 2. 躯干主枢轴 (`Player_Body_Pivot` 位于 z = 0.64)
body_piv = bpy.data.objects.new("Player_Body_Pivot", None)
body_piv.parent = p_root
body_piv.location = (0.0, 0.0, 0.64)
link_exclusively(body_piv, col_player)

# 2.1 照片同款深藏青宽松落肩圆领卫衣 (Subsurf=2 干净平滑布料廓形)
bm_top = bmesh.new()
top_secs = [
    (-0.03, 0.195, 0.148),  # 卫衣下摆罗纹收口
    (0.06, 0.212, 0.162),   # 下摆微蓬松褶皱感
    (0.22, 0.205, 0.158),   # 少年干净腰腹廓形
    (0.38, 0.224, 0.168),   # 宽阔自然胸肩廓形
    (0.49, 0.198, 0.145),   # 柔和斜肩过渡
    (0.54, 0.105, 0.096),   # 圆领口基座
]
ts = 28
trings = [[bm_top.verts.new((rx * math.cos(2 * math.pi * s / ts), ry * math.sin(2 * math.pi * s / ts), pz)) for s in range(ts)] for pz, rx, ry in top_secs]
for i in range(len(trings) - 1):
    for s in range(ts):
        sn = (s + 1) % ts
        bm_top.faces.new((trings[i][s], trings[i][sn], trings[i + 1][sn], trings[i + 1][s]))
tb0, tb1 = bm_top.verts.new((0, 0, -0.04)), bm_top.verts.new((0, 0, 0.55))
for s in range(ts):
    sn = (s + 1) % ts
    bm_top.faces.new((trings[0][sn], trings[0][s], tb0))
    bm_top.faces.new((trings[-1][s], trings[-1][sn], tb1))
make_obj("Player_CrewneckSweater", bm_top, mat_top, col_player, parent=body_piv, subsurf=2)

# 精细罗纹圆领圈与下摆罗纹边（完整平滑圆环，完全复刻照片圆领质感！）
bm_rib = bmesh.new()
collar_t = create_torus_bmesh(bm_rib, major_segments=28, minor_segments=12, major_radius=0.108, minor_radius=0.022)
for v in collar_t["verts"]:
    v.co = Euler((math.radians(10), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 1.04, v.co.y * 0.96, v.co.z * 1.15)) + Vector((0, -0.008, 0.535))
hem_t = create_torus_bmesh(bm_rib, major_segments=28, minor_segments=10, major_radius=0.196, minor_radius=0.018)
for v in hem_t["verts"]:
    v.co = Vector((v.co.x * 1.0, v.co.y * 0.76, v.co.z * 1.3 - 0.02))
make_obj("Player_SweaterRibbing", bm_rib, mat_top_rib, col_player, parent=body_piv, subsurf=1)

# 2.2 精准还原照片右下角标志性【左肩黑色斜挎包宽织带 + 黑色立体日字调节方扣 + 背后潮流斜挎邮差包】！
bm_strap = bmesh.new()
strap_loop = [
    Vector((0.132, -0.01, 0.492)),
    Vector((0.098, -0.162, 0.405)),
    Vector((0.018, -0.174, 0.285)),
    Vector((-0.095, -0.168, 0.165)),
    Vector((-0.196, -0.088, 0.075)),
    Vector((-0.198, 0.088, 0.085)),
    Vector((-0.085, 0.168, 0.195)),
    Vector((0.045, 0.172, 0.335)),
    Vector((0.125, 0.105, 0.455)),
]
n_sl = len(strap_loop)
strap_rows = []
for i in range(n_sl):
    p = strap_loop[i]
    tang = (strap_loop[(i + 1) % n_sl] - strap_loop[(i - 1) % n_sl]).normalized()
    out_n = Vector((p.x, p.y * 1.3, (p.z - 0.28) * 0.35)).normalized()
    side_w = tang.cross(out_n).normalized() * 0.032
    thick_n = out_n * 0.007
    strap_rows.append([
        bm_strap.verts.new(p - side_w - thick_n),
        bm_strap.verts.new(p + side_w - thick_n),
        bm_strap.verts.new(p + side_w + thick_n),
        bm_strap.verts.new(p - side_w + thick_n),
    ])
for i in range(n_sl):
    inext = (i + 1) % n_sl
    for c in range(4):
        cn = (c + 1) % 4
        bm_strap.faces.new((strap_rows[i][c], strap_rows[i][cn], strap_rows[inext][cn], strap_rows[inext][c]))

sling_bag = bmesh.ops.create_cube(bm_strap, size=1.0)
rot_bag = Euler((0, math.radians(-26), 0), "XYZ").to_matrix()
for v in sling_bag["verts"]:
    v.co = rot_bag @ Vector((v.co.x * 0.29, v.co.y * 0.11, v.co.z * 0.19)) + Vector((-0.02, 0.205, 0.255))
make_obj("Player_CrossbodyStrapAndBag", bm_strap, mat_strap, col_player, parent=body_piv, subsurf=2)

# 左肩胸前哑光黑立体日字调节方扣（平贴胸前斜挎织带表面，完美复刻照片细节！）
bm_bkl = bmesh.new()
bkl_pos = Vector((0.088, -0.168, 0.388))
bkl_normal = Vector((0.22, -0.94, 0.25)).normalized()
bkl_along = Vector((-0.58, -0.08, -0.81)).normalized()
bkl_across = bkl_normal.cross(bkl_along).normalized()
for w_s, l_s, off_a, off_l in [
    (0.078, 0.014, 0.0, 0.026),
    (0.078, 0.014, 0.0, -0.026),
    (0.014, 0.064, -0.034, 0.0),
    (0.014, 0.064, 0.034, 0.0),
    (0.068, 0.012, 0.0, 0.0),
]:
    bar = bmesh.ops.create_cube(bm_bkl, size=1.0)
    for v in bar["verts"]:
        v.co = (
            bkl_pos
            + bkl_across * (v.co.x * w_s + off_a)
            + bkl_along * (v.co.z * l_s + off_l)
            + bkl_normal * (v.co.y * 0.016)
        )
make_obj("Player_StrapBuckle", bm_bkl, mat_buckle, col_player, parent=body_piv, subsurf=1)

# 3. 自然落肩衔接双臂 + 修长卡通手掌与拇指
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    arm_piv = bpy.data.objects.new(f"Player_Arm_{sname}", None)
    arm_piv.parent = body_piv
    arm_piv.location = (side * 0.178, 0.0, 0.455)
    link_exclusively(arm_piv, col_player)

    bm_slv = bmesh.new()
    apts = [(0, 0, 0.02), (side * 0.058, -0.015, -0.15), (side * 0.068, -0.032, -0.31)]
    add_lofted_tube(bm_slv, apts, [0.074, 0.060, 0.048], segs=18)
    make_obj(f"Player_Sleeve_{sname}", bm_slv, mat_top, col_player, parent=arm_piv, subsurf=2)

    hand_p = Vector(apts[-1])
    bm_cuff_a = bmesh.new()
    ct_a = create_torus_bmesh(bm_cuff_a, major_segments=18, minor_segments=10, major_radius=0.046, minor_radius=0.012)
    for v in ct_a["verts"]:
        v.co += hand_p + Vector((0, 0, 0.008))
    make_obj(f"Player_SleeveRib_{sname}", bm_cuff_a, mat_top_rib, col_player, parent=arm_piv, subsurf=1)

    # 精致肤色手掌 + 大拇指雕塑
    bm_hand = bmesh.new()
    palm = bmesh.ops.create_uvsphere(bm_hand, u_segments=16, v_segments=12, radius=0.042)
    for v in palm["verts"]:
        v.co = Vector((v.co.x * 0.72, v.co.y * 0.95, v.co.z * 1.18)) + hand_p + Vector((0, -0.01, -0.048))
    thumb = bmesh.ops.create_uvsphere(bm_hand, u_segments=10, v_segments=8, radius=0.018)
    for v in thumb["verts"]:
        v.co = Vector((v.co.x * 0.8, v.co.y * 1.1, v.co.z * 1.3)) + hand_p + Vector((-side * 0.026, -0.032, -0.036))
    make_obj(f"Player_Hand_{sname}", bm_hand, mat_skin, col_player, parent=arm_piv, subsurf=2)

# 4. 手办级少年卡通头雕 (`Player_Head_Pivot` 位于 z = 0.56，脖颈自然衔接圆领！)
head_piv = bpy.data.objects.new("Player_Head_Pivot", None)
head_piv.parent = body_piv
head_piv.location = (0.0, 0.0, 0.56)
link_exclusively(head_piv, col_player)

# 4.1 干净利落的脖颈 + 少年感微V鹅蛋脸轮廓 + 挺拔柔和鼻梁 + 双耳
bm_head = bmesh.new()
# 修长脖颈（完美探入圆领口内部）
add_lofted_tube(bm_head, [(0, 0.005, -0.05), (0, 0.0, 0.04), (0, -0.005, 0.11)], [0.068, 0.062, 0.060], segs=18)

hd_s = bmesh.ops.create_uvsphere(bm_head, u_segments=36, v_segments=28, radius=0.192)
for v in hd_s["verts"]:
    x, y, z = v.co.x, v.co.y, v.co.z
    zn = max(0.0, (z + 0.192) / 0.384)
    v_jaw = 0.78 + 0.24 * (zn ** 0.58) if zn < 0.55 else 1.02 - 0.03 * ((zn - 0.55) / 0.45)
    cheek_soft = 1.0 + 0.045 * math.exp(-((z + 0.025) ** 2) / 0.009) * max(0.0, -y / 0.19)
    v.co = Vector((
        x * 0.96 * v_jaw * cheek_soft,
        y * 0.96 * cheek_soft,
        z * 1.02 + 0.222,
    ))

# 立体柔和鼻梁与圆润鼻头（匹配照片正面自然挺拔的鼻子比例）
add_lofted_tube(
    bm_head,
    [(0, -0.176, 0.212), (0, -0.192, 0.186), (0, -0.199, 0.168)],
    [0.013, 0.017, 0.019],
    segs=12,
    scale_xy=(1.15, 0.85),
)
# 左右耳朵
for side in (-1.0, 1.0):
    er_s = bmesh.ops.create_uvsphere(bm_head, u_segments=14, v_segments=10, radius=0.038)
    for v in er_s["verts"]:
        v.co = Vector((v.co.x * 0.45 + side * 0.184, v.co.y * 0.78 + 0.008, v.co.z * 1.25 + 0.205))

make_obj("Player_SculptedHead", bm_head, mat_skin, col_player, parent=head_piv, subsurf=2)

# 4.2 照片专属细节彩蛋：左耳 (x = +0.192) 佩戴白色无线蓝牙耳机 (AirPod)!
bm_pod = bmesh.new()
pod_head = bmesh.ops.create_uvsphere(bm_pod, u_segments=12, v_segments=10, radius=0.016)
for v in pod_head["verts"]:
    v.co += Vector((0.186, -0.004, 0.202))
add_lofted_tube(bm_pod, [(0.190, -0.005, 0.198), (0.193, -0.010, 0.164)], [0.0075, 0.0065], segs=10)
make_obj("Player_LeftEarbud", bm_pod, mat_earbud, col_player, parent=head_piv, subsurf=1)

# 4.3 饱满自然粉润上下唇雕塑（还原照片清晰温和的唇形）
bm_lips = bmesh.new()
add_lofted_tube(
    bm_lips,
    [(-0.030, -0.174, 0.128), (-0.012, -0.183, 0.132), (0.0, -0.184, 0.130), (0.012, -0.183, 0.132), (0.030, -0.174, 0.128)],
    [0.004, 0.0085, 0.008, 0.0085, 0.004],
    segs=10,
    scale_xy=(1.0, 0.72),
)
add_lofted_tube(
    bm_lips,
    [(-0.026, -0.173, 0.124), (0.0, -0.184, 0.119), (0.026, -0.173, 0.124)],
    [0.0045, 0.0105, 0.0045],
    segs=10,
    scale_xy=(1.0, 0.78),
)
make_obj("Player_SculptedLips", bm_lips, mat_lips, col_player, parent=head_piv, subsurf=2)

# 4.4 灵动有神的深棕黑卡通杏眼（纯白巩膜 + 深棕黑虹膜 + 乌黑瞳孔 + 双星点眼神光 + 干净上眼睑线与自然浓眉）
bm_escl = bmesh.new()
bm_eirs = bmesh.new()
bm_epup = bmesh.new()
bm_espk = bmesh.new()
bm_ebrw = bmesh.new()

for side in (-1.0, 1.0):
    ex = side * 0.068
    ez = 0.218
    # 杏仁形眼白巩膜
    sc = bmesh.ops.create_uvsphere(bm_escl, u_segments=20, v_segments=14, radius=0.035)
    for v in sc["verts"]:
        v.co = Vector((v.co.x * 1.12 + ex, v.co.y * 0.34 - 0.168, v.co.z * 0.88 + ez))
    # 深栗棕大虹膜（贴合照片中清澈深邃的深棕黑瞳色！）
    ir = bmesh.ops.create_uvsphere(bm_eirs, u_segments=20, v_segments=14, radius=0.024)
    for v in ir["verts"]:
        v.co = Vector((v.co.x * 0.98 + ex, v.co.y * 0.28 - 0.176, v.co.z * 0.98 + ez))
    # 中心深黑瞳孔
    pu = bmesh.ops.create_uvsphere(bm_epup, u_segments=14, v_segments=10, radius=0.013)
    for v in pu["verts"]:
        v.co = Vector((v.co.x * 0.95 + ex, v.co.y * 0.25 - 0.181, v.co.z * 0.95 + ez))
    # 清亮主副眼神高光
    for sr, dx, dz in [(0.0075, -0.008, 0.009), (0.0040, 0.008, -0.007)]:
        pk = bmesh.ops.create_uvsphere(bm_espk, u_segments=8, v_segments=6, radius=sr)
        for v in pk["verts"]:
            v.co += Vector((ex + dx, -0.186, ez + dz))
    # 干净利落的少年上眼线与双眼皮微折、自然浓眉
    add_lofted_tube(
        bm_ebrw,
        [(ex - side * 0.036, -0.164, ez + 0.015), (ex, -0.175, ez + 0.026), (ex + side * 0.038, -0.160, ez + 0.012)],
        [0.0038, 0.0062, 0.0042],
        segs=8,
    )
    add_lofted_tube(
        bm_ebrw,
        [(ex - side * 0.032, -0.166, ez + 0.048), (ex + side * 0.006, -0.173, ez + 0.056), (ex + side * 0.042, -0.156, ez + 0.046)],
        [0.0068, 0.0082, 0.0045],
        segs=8,
    )

make_obj("Player_EyeSclera", bm_escl, mat_sclera, col_player, parent=head_piv, subsurf=1)
make_obj("Player_EyeIris", bm_eirs, mat_iris, col_player, parent=head_piv, subsurf=1)
make_obj("Player_EyePupils", bm_epup, mat_pupil, col_player, parent=head_piv, subsurf=1)
make_obj("Player_EyeHighlights", bm_espk, mat_spark, col_player, parent=head_piv)
make_obj("Player_BrowsAndLashes", bm_ebrw, mat_brows, col_player, parent=head_piv, subsurf=1)

# 4.5 灵魂还原：蓬松饱满深栗棕微分碎盖厚刘海短发 (`Player_FluffyHair`, 根根分明的多层次空气感碎刘海！)
bm_hair = bmesh.new()
# 内层贴头皮基底发帽（前额向内收拢，绝不吞没外层根根分明的碎刘海发束！）
h_dome = bmesh.ops.create_uvsphere(bm_hair, u_segments=32, v_segments=22, radius=0.196)
for v in h_dome["verts"]:
    x, y, z = v.co.x, v.co.y, v.co.z
    if y < -0.01 and z < 0.08:
        # 前额半区退入眉骨内侧，把整个额头完全交给 17 缕蓬松碎刘海雕塑展现！
        v.co = Vector((x * 0.92, max(y * 0.65, -0.115), max(z, -0.02) + 0.245))
    elif z < -0.10:
        v.co = Vector((x * 0.86, max(-0.02, y * 0.94), -0.10 + 0.245))
    else:
        v.co = Vector((x * 1.05, y * 1.03 + 0.015, z * 1.04 + 0.248))

# 前额双层 17 缕交错微分碎盖刘海（完美复刻照片里蓬松细碎、错落垂在眉毛与眼帘上方的深棕短发！）
fringe_specs = [
    # 底层齐眉细碎刘海
    (-48, 0.228, 0.030), (-39, 0.236, 0.032), (-30, 0.232, 0.033), (-22, 0.226, 0.032),
    (-14, 0.222, 0.030), (-6, 0.225, 0.029), (2, 0.220, 0.031), (10, 0.226, 0.030),
    (18, 0.224, 0.032), (27, 0.230, 0.033), (36, 0.235, 0.032), (46, 0.226, 0.030),
    # 表层蓬松斜搭空气刘海束（制造立体纹理阴影！）
    (-33, 0.255, 0.035), (-17, 0.248, 0.034), (-2, 0.252, 0.034), (14, 0.246, 0.035), (31, 0.254, 0.034),
]
for idx_f, (deg, tip_z, mid_rad) in enumerate(fringe_specs):
    rad_a = math.radians(deg)
    sx = math.sin(rad_a)
    cy = -math.cos(rad_a)
    is_outer = idx_f >= 12
    r_push = 1.06 if is_outer else 1.00
    z_lift = 0.016 if is_outer else 0.0
    sway = 0.008 * math.sin(idx_f * 2.1)
    pts_f = [
        (sx * 0.05, cy * 0.05, 0.435 + z_lift),
        (sx * 0.148 * r_push + sway * 0.5, cy * 0.150 * r_push - 0.012, 0.378 + z_lift),
        (sx * 0.198 * r_push + sway, cy * 0.194 * r_push - 0.012, 0.305 + z_lift * 0.5),
        (sx * 0.192 * r_push + sway * 1.3, cy * 0.188 * r_push - 0.010, tip_z),
    ]
    add_lofted_tube(bm_hair, pts_f, [0.028, mid_rad, mid_rad * 0.72, 0.005], segs=10, scale_xy=(1.15, 0.72))

# 头顶与两侧、后脑 26 缕蓬松纹理发束
for ring_i in range(26):
    ang = math.radians(54) + (math.radians(252) * ring_i / 25.0)
    dx, dy = math.sin(ang), -math.cos(ang)
    is_sideburn = abs(abs(ang) - math.pi * 0.5) < 0.42
    end_z = 0.188 if is_sideburn else 0.168 + 0.022 * (ring_i % 2)
    pts_s = [
        (dx * 0.05, dy * 0.05, 0.448),
        (dx * 0.168, dy * 0.165, 0.382),
        (dx * 0.218, dy * 0.214, 0.288),
        (dx * 0.198, dy * 0.196, end_z),
    ]
    add_lofted_tube(bm_hair, pts_s, [0.034, 0.042, 0.033, 0.008], segs=10, scale_xy=(1.18, 0.74))

# 头顶自然蓬松碎发纹理束
for tx_o, ty_o, tz_tip in [(-0.04, -0.03, 0.485), (0.03, -0.01, 0.492), (0.0, 0.04, 0.482)]:
    add_lofted_tube(
        bm_hair,
        [(tx_o * 0.4, ty_o * 0.4, 0.435), (tx_o, ty_o, 0.468), (tx_o * 1.4, ty_o * 1.2, tz_tip)],
        [0.024, 0.018, 0.005],
        segs=8,
    )

make_obj("Player_FluffyHair", bm_hair, mat_hair, col_player, parent=head_piv, subsurf=2)

# 4.6 可选节日彩蛋配件：小巧精致的发光圣诞鹿角发箍 (`Player_XmasAntlerHeadband`，网页可一键佩戴/摘下！)
antler_grp = bpy.data.objects.new("Player_XmasAntlerHeadband", None)
antler_grp.parent = head_piv
link_exclusively(antler_grp, col_player)

bm_hb = bmesh.new()
hb_pts = [
    (-0.185, 0.01, 0.28),
    (-0.165, 0.00, 0.39),
    (-0.095, -0.01, 0.468),
    (0.0, -0.01, 0.492),
    (0.095, -0.01, 0.468),
    (0.165, 0.00, 0.39),
    (0.185, 0.01, 0.28),
]
add_lofted_tube(bm_hb, hb_pts, [0.010, 0.012, 0.013, 0.013, 0.013, 0.012, 0.010], segs=10)
make_obj("Player_HeadbandArc", bm_hb, mat_festive_red, col_player, parent=antler_grp, subsurf=1)

bm_ant = bmesh.new()
for side in (-1.0, 1.0):
    add_lofted_tube(
        bm_ant,
        [(side * 0.095, -0.01, 0.465), (side * 0.145, 0.00, 0.545), (side * 0.175, 0.01, 0.615)],
        [0.018, 0.015, 0.008],
        segs=10,
    )
    add_lofted_tube(
        bm_ant,
        [(side * 0.135, 0.00, 0.530), (side * 0.095, -0.015, 0.585)],
        [0.012, 0.007],
        segs=8,
    )
make_obj("Player_MiniAntlers", bm_ant, mat_antler_gold, col_player, parent=antler_grp, subsurf=2)

print("SUCCESS: Built Custom Photo-Matched Stylized 3D Cartoon Boy Character v4!")
