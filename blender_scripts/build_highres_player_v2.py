"""
打造高精度 1.75m 专属可操控主角：【极光冬日旅行家 2.0 (High-Res Subsurf Character)】
严格按照 1.75m 人类标准身高与次世代潮玩/动画电影角色精度重制：
1. 二级细分圆润头雕 (Subsurf Level 2)：柔和面颊与下颌线、立体小巧鼻梁、双层晶莹眼眸（深海蓝虹膜 + 黑瞳孔 + 双纯白高光球 + 立体弯翘上睫毛 + 柔和棕色眉毛 + 微笑嘴角）
2. 高精度分束微卷栗色发型 + 罗纹针织翻边护耳雪地帽（带细密毛线帽檐与发光极光绒球）
3. 英伦风羊羔绒翻领牛角扣冬日大衣 (Toggle Duffle Coat)：
   - 饱满立体羊羔绒大披肩领 + 自然收腰微摆剪裁 + 袖口翻毛护腕
   - 胸前 3 对精细棕色木质牛角扣 (Wooden Toggles) 与麻绳扣环 + 两侧斜插立体翻盖大口袋
   - 颈间环绕双层针织红白流苏长围巾（胸前与背后自然垂摆）
4. 多口袋缝线皮革探险双肩包（配双金属日字扣、顶部格纹防潮垫卷、侧面黄铜保温水壶与铃铛）
5. 修长协调的裤腿比例 + 绑带防滑厚底雪地马丁靴 + 右手黄铜提梁玻璃罩立体北极星煤油灯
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


def make_part(name, bm, mat, col, parent, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=2):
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


def add_lofted_tube(bm, pts, radii, segs=16):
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


if "05_PlayerCharacter" in bpy.data.collections:
    old_c = bpy.data.collections["05_PlayerCharacter"]
    for o in list(old_c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_c)

col_player = get_or_create_collection("05_PlayerCharacter")

# 高级服饰与角色材质库
mat_duffle_navy = make_mat("Mat_P2_DuffleCoatBlue", (0.07, 0.30, 0.58), roughness=0.58, coat=0.12)
mat_hat_teal = make_mat("Mat_P2_KnitTeal", (0.10, 0.52, 0.74), roughness=0.64)
mat_shearling = make_mat("Mat_P2_WarmShearling", (0.97, 0.95, 0.90), roughness=0.76)
mat_pants_cream = make_mat("Mat_P2_CorduroyCream", (0.88, 0.85, 0.79), roughness=0.68)
mat_scarf_crimson = make_mat("Mat_P2_CrimsonWool", (0.82, 0.08, 0.13), roughness=0.62)
mat_skin = make_mat("Mat_P2_PorcelainSkin", (0.99, 0.79, 0.68), roughness=0.38, coat=0.12)
mat_blush = make_mat("Mat_P2_SoftBlush", (0.96, 0.44, 0.45), roughness=0.42)
mat_hair_chestnut = make_mat("Mat_P2_ChestnutHair", (0.22, 0.10, 0.05), roughness=0.46, coat=0.28)
mat_iris_blue = make_mat("Mat_P2_SapphireIris", (0.06, 0.28, 0.68), roughness=0.06, coat=0.95)
mat_pupil_black = make_mat("Mat_P2_DeepPupil", (0.015, 0.015, 0.02), roughness=0.04, coat=0.95)
mat_eye_spark = make_mat("Mat_P2_EyeSparkle", (1.0, 1.0, 1.0), roughness=0.04, emit_color=(1.0, 1.0, 1.0), emit_strength=1.5)
mat_leather_saddle = make_mat("Mat_P2_SaddleLeather", (0.44, 0.24, 0.10), roughness=0.44, coat=0.28)
mat_leather_dark = make_mat("Mat_P2_EspressoBoot", (0.16, 0.08, 0.04), roughness=0.38, coat=0.32)
mat_brass = make_mat("Mat_P2_PolishedBrass", (0.98, 0.78, 0.25), roughness=0.18, metallic=0.90, emit_color=(1.0, 0.78, 0.22), emit_strength=0.45)
mat_star_glow = make_mat("Mat_P2_LanternStar", (1.0, 0.88, 0.42), roughness=0.10, emit_color=(1.0, 0.82, 0.26), emit_strength=6.0)
mat_pom_glow = make_mat("Mat_P2_AuroraPom", (0.32, 0.98, 0.90), roughness=0.22, emit_color=(0.20, 0.96, 0.88), emit_strength=2.8)

# ==============================================================================
# 标准 1.75m 角色比例设计 (脚底 z = 0.0, 髋关节 z = 0.62, 肩高 z = 1.15, 头顶含帽 z = 1.76!)
# ==============================================================================
player_root = bpy.data.objects.new("Player_Root", None)
link_exclusively(player_root, col_player)

body_pivot = bpy.data.objects.new("Player_Body_Pivot", None)
body_pivot.parent = player_root
body_pivot.location = (0.0, 0.0, 0.62)  # 髋部/下摆枢轴高度 0.62m
link_exclusively(body_pivot, col_player)

# 1. 英伦风牛角扣冬日大衣 (Duffle Coat: 从 z=-0.04 延伸到领口 z=0.56，实际世界高度 0.58m ~ 1.18m)
bm_coat = bmesh.new()
u_s, v_s = 40, 14
c_grid = []
for iv in range(v_s + 1):
    tv = iv / v_s  # 0 = 肩领 (z=0.55), 1 = 大衣下摆 (z=-0.05)
    z = 0.55 * (1.0 - tv) - 0.05 * tv
    # 肩部挺括，腰部 (tv=0.45) 微收，下摆自然 A 字垂坠带细微风衣褶皱
    shoulder_curve = 1.0 + 0.12 * math.exp(-((tv - 0.12) ** 2) / 0.015)
    waist_curve = 1.0 - 0.11 * math.exp(-((tv - 0.44) ** 2) / 0.03)
    base_rx = (0.165 + 0.155 * (tv ** 0.88)) * shoulder_curve * waist_curve
    base_ry = (0.135 + 0.135 * (tv ** 0.88)) * waist_curve
    row = []
    for iu in range(u_s):
        ang = 2 * math.pi * iu / u_s
        fold = 1.0 + 0.028 * (tv ** 1.6) * math.cos(10 * ang)
        row.append(bm_coat.verts.new((base_rx * fold * math.cos(ang), base_ry * fold * math.sin(ang), z)))
    c_grid.append(row)

tc = bm_coat.verts.new((0, 0, 0.56))
bc = bm_coat.verts.new((0, 0, -0.03))
for iu in range(u_s):
    iun = (iu + 1) % u_s
    bm_coat.faces.new((tc, c_grid[0][iu], c_grid[0][iun]))
    for iv in range(v_s):
        bm_coat.faces.new((c_grid[iv][iu], c_grid[iv + 1][iu], c_grid[iv + 1][iun], c_grid[iv][iun]))
    bm_coat.faces.new((c_grid[-1][iu], bc, c_grid[-1][iun]))

# 两侧立体斜插翻盖大衣口袋 (Side Flap Pockets)
for side in (-1.0, 1.0):
    pk = bmesh.ops.create_cube(bm_coat, size=1.0)
    for v in pk["verts"]:
        v.co = Euler((0, side * math.radians(-10), side * math.radians(22)), "XYZ").to_matrix() @ Vector((
            v.co.x * 0.11, v.co.y * 0.035, v.co.z * 0.13
        )) + Vector((side * 0.215, -0.155, 0.11))

make_part("Player_DuffleCoat", bm_coat, mat_duffle_navy, col_player, body_pivot, subsurf=2)

# 大衣下摆厚羊羔毛滚边 + 连帽羊羔毛大翻领 + 胸前门襟包边
bm_shear = bmesh.new()
for k in range(28):
    ang = 2 * math.pi * k / 28.0
    sp = bmesh.ops.create_uvsphere(bm_shear, u_segments=10, v_segments=8, radius=0.048)
    for v in sp["verts"]:
        v.co += Vector((0.305 * math.cos(ang), 0.258 * math.sin(ang), -0.045))
# 肩后蓬松羊羔绒连帽领圈
for k in range(20):
    ang = -0.25 + (math.pi + 0.5) * (k / 19.0)  # 环绕后领与双肩
    sp = bmesh.ops.create_uvsphere(bm_shear, u_segments=12, v_segments=10, radius=0.072)
    for v in sp["verts"]:
        v.co += Vector((0.205 * math.cos(ang), 0.175 * math.sin(ang) + 0.02, 0.535))
make_part("Player_ShearlingCollarAndHem", bm_shear, mat_shearling, col_player, body_pivot, subsurf=1)

# 胸前 3 对经典英伦木质牛角扣 (Wooden Toggles) + 皮腰带铜扣
bm_toggles = bmesh.new()
for tz_h, ty_d in [(0.42, -0.185), (0.31, -0.205), (0.20, -0.228)]:
    # 麻绳横袢
    cord = bmesh.ops.create_cube(bm_toggles, size=1.0)
    for v in cord["verts"]:
        v.co = Vector((v.co.x * 0.11, v.co.y * 0.018 + ty_d, v.co.z * 0.016 + tz_h))
    # 两侧精致橄榄形牛角木扣
    for side in (-0.048, 0.048):
        tg = bmesh.ops.create_cone(bm_toggles, cap_ends=True, cap_tris=False, segments=10, radius1=0.014, radius2=0.008, depth=0.052)
        for v in tg["verts"]:
            v.co = Euler((0, math.radians(15), 0), "XYZ").to_matrix() @ v.co + Vector((side, ty_d - 0.012, tz_h))
make_part("Player_CoatToggles", bm_toggles, mat_leather_saddle, col_player, body_pivot, subsurf=1)

# 2. 双圈饱满针织红围巾 + 飘逸围巾垂带
bm_scarf = bmesh.new()
add_lofted_tube(
    bm_scarf,
    [
        (-0.17, 0.0, 0.56), (0.0, -0.165, 0.55), (0.17, 0.0, 0.56),
        (0.0, 0.165, 0.57), (-0.17, 0.0, 0.58), (-0.11, -0.19, 0.52),
        (-0.13, -0.23, 0.36), (-0.14, -0.24, 0.20),
    ],
    [0.052, 0.055, 0.052, 0.052, 0.050, 0.048, 0.052, 0.046],
    segs=14,
)
make_part("Player_WoolScarf", bm_scarf, mat_scarf_crimson, col_player, body_pivot, subsurf=2)

# 3. 高精细缝线皮革登山双肩包 (带立体侧袋、双皮带黄铜扣、顶部卷毯)
bm_pack = bmesh.new()
pm = bmesh.ops.create_cube(bm_pack, size=1.0)
for v in pm["verts"]:
    taper = 0.86 if v.co.z > 0 else 1.0
    v.co = Vector((v.co.x * 0.28 * taper, v.co.y * 0.165, v.co.z * 0.34))
# 两侧立体小水壶口袋
for side in (-1.0, 1.0):
    sp_p = bmesh.ops.create_cube(bm_pack, size=1.0)
    for v in sp_p["verts"]:
        v.co = Vector((v.co.x * 0.045 + side * 0.155, v.co.y * 0.10, v.co.z * 0.16 - 0.06))
make_part("Player_HikingBackpack", bm_pack, mat_leather_dark, col_player, body_pivot, loc=(0.0, 0.24, 0.28), subsurf=2)

bm_pflap = bmesh.new()
pf = bmesh.ops.create_cube(bm_pflap, size=1.0)
for v in pf["verts"]:
    v.co = Vector((v.co.x * 0.275, v.co.y * 0.175, v.co.z * 0.10))
for sx in (-0.08, 0.08):
    st = bmesh.ops.create_cube(bm_pflap, size=1.0)
    for v in st["verts"]:
        v.co = Vector((v.co.x * 0.032 + sx, v.co.y * 0.024 + 0.085, v.co.z * 0.24 - 0.08))
make_part("Player_PackFlapAndStraps", bm_pflap, mat_leather_saddle, col_player, body_pivot, loc=(0.0, 0.245, 0.40), subsurf=2)

bm_brass = bmesh.new()
for sx in (-0.08, 0.08):
    bk = bmesh.ops.create_cube(bm_brass, size=1.0)
    for v in bk["verts"]:
        v.co = Vector((v.co.x * 0.044 + sx, v.co.y * 0.02 + 0.342, v.co.z * 0.036 + 0.29))
bell_p = bmesh.ops.create_uvsphere(bm_brass, u_segments=14, v_segments=10, radius=0.038)
for v in bell_p["verts"]:
    v.co += Vector((-0.17, 0.28, 0.28))
make_part("Player_PackBrassHardware", bm_brass, mat_brass, col_player, body_pivot, subsurf=1)

bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.062, depth=0.31, rotation=(0, math.radians(90), 0))
bedroll = bpy.context.active_object
bedroll.name = "Player_TopBedroll"
bedroll.data.materials.append(mat_scarf_crimson)
smooth_mesh(bedroll)
link_exclusively(bedroll, col_player)
bedroll.parent = body_pivot
bedroll.location = (0.0, 0.23, 0.50)

# ==============================================================================
# 4. 高精度圆润头雕 + 灵动双层虹膜高光眼 + 多束立体栗色卷发 + 罗纹针织护耳冬帽
# ==============================================================================
head_pivot = bpy.data.objects.new("Player_Head_Pivot", None)
head_pivot.parent = body_pivot
head_pivot.location = (0.0, 0.0, 0.60)  # 颈部枢轴在世界高度 1.22m
link_exclusively(head_pivot, col_player)

# 颈部与精致婴儿肥下颌面部雕塑
bm_face = bmesh.new()
neck_c = bmesh.ops.create_cone(bm_face, cap_ends=True, cap_tris=False, segments=16, radius1=0.075, radius2=0.068, depth=0.10)
for v in neck_c["verts"]:
    v.co += Vector((0, 0.01, 0.03))
hd_s = bmesh.ops.create_uvsphere(bm_face, u_segments=32, v_segments=24, radius=0.225)
for v in hd_s["verts"]:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 柔和下巴收尖与饱满苹果肌雕塑
    chin_taper = 0.88 + 0.12 * ((z + 0.225) / 0.45)
    cheek_puff = 1.0 + 0.08 * math.exp(-((z + 0.05) ** 2) / 0.015) * (1.0 if y < 0 else 0.3)
    v.co = Vector((x * 1.02 * chin_taper * cheek_puff, y * 0.96 * cheek_puff, z * 1.02 + 0.22))
# 立体小巧鼻梁隆起
nose_s = bmesh.ops.create_uvsphere(bm_face, u_segments=14, v_segments=10, radius=0.026)
for v in nose_s["verts"]:
    v.co = Vector((v.co.x * 0.92, v.co.y * 1.15 - 0.222, v.co.z * 1.05 + 0.195))
make_part("Player_SculptedHead", bm_face, mat_skin, col_player, head_pivot, subsurf=2)

# 双层晶莹眼眸 (蓝宝石虹膜 + 黑瞳孔 + 双白高光星点 + 立体弯翘睫毛 + 眉毛 + 桃粉腮红 + 微笑弧线)
bm_iris = bmesh.new()
bm_pupil = bmesh.new()
bm_spark = bmesh.new()
bm_blush = bmesh.new()
bm_brows = bmesh.new()

for side in (-1.0, 1.0):
    ir = bmesh.ops.create_uvsphere(bm_iris, u_segments=18, v_segments=14, radius=0.042)
    for v in ir["verts"]:
        v.co = Euler((0, 0, side * math.radians(-8)), "XYZ").to_matrix() @ Vector((v.co.x * 0.88, v.co.y * 0.38, v.co.z * 1.14)) + Vector((side * 0.086, -0.205, 0.222))

    pu = bmesh.ops.create_uvsphere(bm_pupil, u_segments=14, v_segments=10, radius=0.025)
    for v in pu["verts"]:
        v.co = Vector((v.co.x * 0.88 + side * 0.086, v.co.y * 0.35 - 0.214, v.co.z * 1.12 + 0.222))

    # 主大高光 + 副小高光
    sp1 = bmesh.ops.create_uvsphere(bm_spark, u_segments=10, v_segments=8, radius=0.012)
    for v in sp1["verts"]:
        v.co += Vector((side * 0.096, -0.222, 0.240))
    sp2 = bmesh.ops.create_uvsphere(bm_spark, u_segments=8, v_segments=6, radius=0.006)
    for v in sp2["verts"]:
        v.co += Vector((side * 0.076, -0.221, 0.206))

    # 弯翘上眼睑睫毛线 + 柔和眉毛
    add_lofted_tube(
        bm_pupil,
        [(side * 0.052, -0.206, 0.248), (side * 0.088, -0.212, 0.264), (side * 0.124, -0.196, 0.248)],
        [0.006, 0.009, 0.007],
        segs=8,
    )
    add_lofted_tube(
        bm_brows,
        [(side * 0.055, -0.202, 0.288), (side * 0.092, -0.204, 0.300), (side * 0.125, -0.188, 0.290)],
        [0.008, 0.010, 0.006],
        segs=8,
    )

    bl = bmesh.ops.create_uvsphere(bm_blush, u_segments=12, v_segments=8, radius=0.036)
    for v in bl["verts"]:
        v.co = Euler((0, 0, side * math.radians(-16)), "XYZ").to_matrix() @ Vector((v.co.x * 1.15, v.co.y * 0.25, v.co.z * 0.62)) + Vector((side * 0.135, -0.192, 0.172))

# 温柔微笑唇弧
add_lofted_tube(bm_blush, [(-0.032, -0.212, 0.148), (0.0, -0.218, 0.138), (0.032, -0.212, 0.148)], [0.005, 0.007, 0.005], segs=8)

make_part("Player_SapphireIris", bm_iris, mat_iris_blue, col_player, head_pivot, subsurf=1)
make_part("Player_PupilsAndLashes", bm_pupil, mat_pupil_black, col_player, head_pivot, subsurf=1)
make_part("Player_EyeHighlights", bm_spark, mat_eye_spark, col_player, head_pivot, subsurf=0)
make_part("Player_CheekBlushAndSmile", bm_blush, mat_blush, col_player, head_pivot, subsurf=1)

# 丰富分束栗色卷刘海、两侧垂肩辫束与后发簇
hair_strands = [
    [(-0.11, -0.16, 0.35), (-0.07, -0.222, 0.31), (-0.03, -0.228, 0.265)],
    [(-0.02, -0.17, 0.36), (0.02, -0.226, 0.315), (0.05, -0.228, 0.270)],
    [(0.07, -0.16, 0.35), (0.12, -0.212, 0.305), (0.15, -0.206, 0.255)],
    # 两侧垂落在脸颊旁的蓬松微卷长鬓发!
    [(-0.18, -0.07, 0.30), (-0.228, -0.09, 0.19), (-0.215, -0.10, 0.07), (-0.19, -0.08, 0.01)],
    [(0.18, -0.07, 0.30), (0.228, -0.09, 0.19), (0.215, -0.10, 0.07), (0.19, -0.08, 0.01)],
    # 脑后整齐饱满的垂肩短发排
    [(-0.15, 0.16, 0.27), (-0.18, 0.22, 0.16), (-0.16, 0.22, 0.06)],
    [(-0.08, 0.18, 0.27), (-0.09, 0.24, 0.15), (-0.08, 0.23, 0.05)],
    [(0.0, 0.19, 0.27), (0.0, 0.245, 0.15), (0.0, 0.235, 0.05)],
    [(0.08, 0.18, 0.27), (0.09, 0.24, 0.15), (0.08, 0.23, 0.05)],
    [(0.15, 0.16, 0.27), (0.18, 0.22, 0.16), (0.16, 0.22, 0.06)],
]
for h_pts in hair_strands:
    rads = [0.055, 0.048, 0.032, 0.012][:len(h_pts)]
    if len(rads) == 3:
        rads = [0.052, 0.042, 0.014]
    add_lofted_tube(bm_brows, h_pts, rads, segs=12)
make_part("Player_ChestnutHair", bm_brows, mat_hair_chestnut, col_player, head_pivot, subsurf=2)

# 罗纹针织厚翻边雪地帽 + 两侧毛绒护耳球 + 发光极光顶球
bm_rib = bmesh.new()
for k in range(32):
    ang = 2 * math.pi * k / 32.0
    rib_c = bmesh.ops.create_uvsphere(bm_rib, u_segments=8, v_segments=8, radius=0.058)
    for v in rib_c["verts"]:
        v.co = Euler((math.radians(-12), 0, 0), "XYZ").to_matrix() @ Vector((
            v.co.x * 0.85 + 0.228 * math.cos(ang),
            v.co.y * 0.85 + 0.218 * math.sin(ang),
            v.co.z * 1.25,
        )) + Vector((0, 0.015, 0.34))
make_part("Player_RibbedHatCuff", bm_rib, mat_shearling, col_player, head_pivot, subsurf=1)

bm_hat = bmesh.new()
add_lofted_tube(
    bm_hat,
    [(0.0, 0.015, 0.34), (0.0, 0.04, 0.48), (0.02, 0.13, 0.56), (0.04, 0.24, 0.54), (0.05, 0.32, 0.45)],
    [0.228, 0.190, 0.135, 0.078, 0.028],
    segs=22,
)
make_part("Player_BeanieCrown", bm_hat, mat_hat_teal, col_player, head_pivot, subsurf=2)

bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.078)
hpom = bpy.context.active_object
hpom.name = "Player_GlowingPom"
hpom.data.materials.append(mat_pom_glow)
smooth_mesh(hpom)
link_exclusively(hpom, col_player)
hpom.parent = head_pivot
hpom.location = (0.055, 0.34, 0.43)

# ==============================================================================
# 5. 修长双腿关节 (髋部 z = 0.62 -> 靴底严格齐平世界 z = 0.0!) 与绑带厚底马丁雪地靴
# ==============================================================================
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    leg_piv = bpy.data.objects.new(f"Player_Leg_{sname}", None)
    leg_piv.parent = body_pivot
    leg_piv.location = (side * 0.118, 0.0, 0.0)
    link_exclusively(leg_piv, col_player)

    # 暖米色灯芯绒保暖长裤 (从 0.02 到 -0.42)
    bm_pants = bmesh.new()
    add_lofted_tube(bm_pants, [(0, 0, 0.03), (0, -0.01, -0.19), (0, 0, -0.41)], [0.086, 0.078, 0.068], segs=16)
    make_part(f"Player_Trousers_{sname}", bm_pants, mat_pants_cream, col_player, leg_piv, subsurf=2)

    # 靴筒翻毛护口
    bm_bcuff = bmesh.new()
    for k in range(14):
        ang = 2 * math.pi * k / 14.0
        sp = bmesh.ops.create_uvsphere(bm_bcuff, u_segments=8, v_segments=6, radius=0.034)
        for v in sp["verts"]:
            v.co += Vector((0.078 * math.cos(ang), 0.078 * math.sin(ang), -0.405))
    make_part(f"Player_BootFurCuff_{sname}", bm_bcuff, mat_shearling, col_player, leg_piv, subsurf=1)

    # 焦糖皮绑带雪地靴面 + 深棕齿轮厚鞋底 (底面严格在 -0.62，加上 body_pivot z=0.62 刚好世界 z=0.0!)
    bm_bup = bmesh.new()
    add_lofted_tube(bm_bup, [(0, 0, -0.41), (0, -0.01, -0.52), (0, -0.09, -0.55)], [0.076, 0.082, 0.072], segs=16)
    make_part(f"Player_SnowBoot_{sname}", bm_bup, mat_leather_saddle, col_player, leg_piv, subsurf=2)

    bm_sole = bmesh.new()
    sl = bmesh.ops.create_cone(bm_sole, cap_ends=True, cap_tris=False, segments=18, radius1=0.088, radius2=0.085, depth=0.044)
    for v in sl["verts"]:
        v.co = Vector((v.co.x * 0.96, v.co.y * 1.48 - 0.042, v.co.z - 0.598))
    # 十字鞋带扣饰
    for lz in (-0.45, -0.49):
        lc = bmesh.ops.create_cube(bm_sole, size=1.0)
        for v in lc["verts"]:
            v.co = Vector((v.co.x * 0.09, v.co.y * 0.02 - 0.082, v.co.z * 0.016 + lz))
    make_part(f"Player_BootSoleAndLaces_{sname}", bm_sole, mat_leather_dark, col_player, leg_piv, subsurf=1)

# ==============================================================================
# 6. 修长双臂关节 + 翻毛护腕 + 右手高精细黄铜提梁北极星煤油灯
# ==============================================================================
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    arm_piv = bpy.data.objects.new(f"Player_Arm_{sname}", None)
    arm_piv.parent = body_pivot
    arm_piv.location = (side * 0.205, 0.0, 0.49)
    link_exclusively(arm_piv, col_player)

    bm_slv = bmesh.new()
    add_lofted_tube(
        bm_slv,
        [(0, 0, 0.0), (side * 0.055, -0.015, -0.18), (side * 0.095, -0.04, -0.36)],
        [0.074, 0.068, 0.060],
        segs=16,
    )
    make_part(f"Player_CoatSleeve_{sname}", bm_slv, mat_duffle_navy, col_player, arm_piv, subsurf=2)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.060, minor_radius=0.024, major_segments=18, minor_segments=10)
    acuff = bpy.context.active_object
    acuff.name = f"Player_SleeveFur_{sname}"
    acuff.rotation_euler = (0, side * math.radians(15), 0)
    acuff.data.materials.append(mat_shearling)
    smooth_mesh(acuff)
    link_exclusively(acuff, col_player)
    acuff.parent = arm_piv
    acuff.location = (side * 0.095, -0.04, -0.36)

    bm_mit = bmesh.new()
    ms = bmesh.ops.create_uvsphere(bm_mit, u_segments=14, v_segments=12, radius=0.056)
    for v in ms["verts"]:
        v.co = Vector((v.co.x * 0.90, v.co.y * 1.05, v.co.z * 1.18))
    th = bmesh.ops.create_uvsphere(bm_mit, u_segments=10, v_segments=8, radius=0.025)
    for v in th["verts"]:
        v.co += Vector((-side * 0.038, -0.034, 0.012))
    make_part(f"Player_RedMitten_{sname}", bm_mit, mat_scarf_crimson, col_player, arm_piv, loc=(side * 0.105, -0.048, -0.425), subsurf=2)

    if sname == "R":
        lc = Vector((0.115, -0.10, -0.585))
        bm_lant = bmesh.new()
        add_lofted_tube(bm_lant, [(0.105, -0.055, -0.43), (0.115, -0.10, -0.46), (0.115, -0.10, -0.49)], [0.010, 0.010, 0.012], segs=8)
        tcap = bmesh.ops.create_cone(bm_lant, cap_ends=True, cap_tris=False, segments=8, radius1=0.105, radius2=0.02, depth=0.075)
        for v in tcap["verts"]:
            v.co += lc + Vector((0, 0, 0.09))
        bcap = bmesh.ops.create_cone(bm_lant, cap_ends=True, cap_tris=False, segments=8, radius1=0.082, radius2=0.098, depth=0.042)
        for v in bcap["verts"]:
            v.co += lc + Vector((0, 0, -0.09))
        for pk in range(6):
            pa = 2 * math.pi * pk / 6.0
            br = bmesh.ops.create_cone(bm_lant, cap_ends=False, cap_tris=False, segments=6, radius1=0.008, radius2=0.008, depth=0.16)
            for v in br["verts"]:
                v.co += lc + Vector((0.082 * math.cos(pa), 0.082 * math.sin(pa), 0.0))
        make_part("Player_BrassLantern", bm_lant, mat_brass, col_player, arm_piv, subsurf=0)

        bm_lstar = bmesh.new()
        sr = []
        for si in range(16):
            sa = 2 * math.pi * si / 16.0
            rr = 0.072 if si % 4 == 0 else (0.048 if si % 2 == 0 else 0.022)
            sr.append(bm_lstar.verts.new((rr * math.cos(sa), 0, rr * math.sin(sa))))
        fc = bm_lstar.verts.new((0, -0.026, 0))
        bc = bm_lstar.verts.new((0, 0.026, 0))
        for si in range(16):
            sn = (si + 1) % 16
            bm_lstar.faces.new((sr[si], sr[sn], fc))
            bm_lstar.faces.new((sr[sn], sr[si], bc))
        make_part("Player_LanternStarCore", bm_lstar, mat_star_glow, col_player, arm_piv, loc=tuple(lc), subsurf=0)

print("SUCCESS: Built 1.75m High-Res Duffle-Coat Player Character 2.0!")
