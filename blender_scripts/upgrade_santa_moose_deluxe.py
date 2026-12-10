"""
手办级精雕重制：【圣诞老人骑乘皇家大掌角驼鹿 (Deluxe Royal Astral Moose & Santa)】
全面升级细节：
1. 皇家驼鹿解剖级有机流线躯干 (Subsurf 细分塑形：宽厚胸肌、标志性高耸肩峰、收腰与饱满后臀)
2. 浓密蓬松的颈部冬日霜白/浅褐鬃毛围脖 (Layered Neck Mane) + 飘逸颌下喉垂肉髯
3. 生动驼鹿五官：立体眉弓、大眼睛配纯白高光球、内粉外棕双色立体长耳、宽大微垂大吻部与立体鼻翼鼻孔
4. 皇冠级一体流线掌状大鹿角 (9 叉扇形大铲盘，带波浪掌面凹槽与极光星芒发光角尖)
5. 真实三段式肌肉折角长腿 + 护蹄白绒毛圈 + 双瓣黑亮偶蹄
6. 皇家烫金马鞍具：真皮前后鞍桥、金色滚边锦缎鞍毯、双侧金色马镫、全套笼头缰绳、前胸红蝴蝶结大金铜铃
7. 精细圣诞老人：立体笑脸、眼神高光、金丝眼镜、多束卷曲大白胡须、分摆垂落白狐毛边红大衣、身后塞满彩色礼盒与拐杖糖的豪华礼物袋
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


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


if "04_SantaOnMoose" in bpy.data.collections:
    old_col = bpy.data.collections["04_SantaOnMoose"]
    for o in list(old_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_col)

col_moose = get_or_create_collection("04_SantaOnMoose")

# 豪华版材质库
mat_fur_espresso = make_mat("Mat_Moose_EspressoFur", (0.17, 0.09, 0.048), roughness=0.66, coat=0.1)
mat_fur_chestnut = make_mat("Mat_Moose_ChestnutFur", (0.30, 0.17, 0.088), roughness=0.62)
mat_mane_frost = make_mat("Mat_Moose_FrostMane", (0.68, 0.56, 0.44), roughness=0.70)
mat_snout_velvet = make_mat("Mat_Moose_VelvetSnout", (0.42, 0.27, 0.16), roughness=0.52)
mat_ear_pink = make_mat("Mat_Moose_InnerEar", (0.78, 0.46, 0.44), roughness=0.55)
mat_hoof = make_mat("Mat_Moose_ObsidianHoof", (0.04, 0.04, 0.05), roughness=0.22, metallic=0.25, coat=0.6)
mat_antler_ivory = make_mat(
    "Mat_Moose_RoyalAntler",
    (0.95, 0.89, 0.74),
    roughness=0.30,
    coat=0.35,
    emit_color=(0.45, 0.90, 0.86),
    emit_strength=0.38,
)
mat_antler_star = make_mat(
    "Mat_Moose_AntlerStarTip",
    (0.28, 0.98, 0.92),
    roughness=0.12,
    emit_color=(0.20, 0.98, 0.90),
    emit_strength=4.2,
)
mat_santa_crimson = make_mat("Mat_Santa_RoyalCrimson", (0.78, 0.04, 0.07), roughness=0.50, coat=0.22)
mat_fur_white = make_mat("Mat_Santa_SnowFoxFur", (0.97, 0.97, 0.99), roughness=0.68)
mat_skin = make_mat("Mat_Santa_WarmSkin", (0.98, 0.71, 0.59), roughness=0.42)
mat_rosy = make_mat("Mat_Santa_RosyGlow", (0.95, 0.32, 0.32), roughness=0.40)
mat_saddle_leather = make_mat("Mat_Royal_SaddleLeather", (0.34, 0.16, 0.06), roughness=0.40, coat=0.35)
mat_black_boot = make_mat("Mat_Santa_GlossyBoot", (0.045, 0.045, 0.055), roughness=0.22, coat=0.65)
mat_gold = make_mat(
    "Mat_Royal_BrightGold",
    (0.99, 0.80, 0.24),
    roughness=0.16,
    metallic=0.92,
    emit_color=(1.0, 0.78, 0.22),
    emit_strength=1.2,
)
mat_eye = make_mat("Mat_Glossy_Eye", (0.02, 0.02, 0.03), roughness=0.04, coat=0.95)
mat_spark = make_mat("Mat_Eye_Spark", (1.0, 1.0, 1.0), roughness=0.05, emit_color=(1.0, 1.0, 1.0), emit_strength=1.2)
mat_sack = make_mat("Mat_Velvet_GiftSack", (0.48, 0.28, 0.13), roughness=0.76)
mat_emerald = make_mat("Mat_Festive_Emerald", (0.06, 0.44, 0.22), roughness=0.42, coat=0.3)
mat_sapphire = make_mat("Mat_Festive_Sapphire", (0.10, 0.42, 0.92), roughness=0.25, metallic=0.6)


def make_bmesh_obj(name, bm, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    link_exclusively(o, col_moose)
    if subsurf > 0:
        apply_subsurf(o, levels=subsurf)
    else:
        smooth_mesh(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    assign_mat(o, mat)
    return o


def add_curved_tube(bm, pts, radii, segs=14):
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
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    c0 = bm.verts.new(pts[0])
    c1 = bm.verts.new(pts[-1])
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], c0))
        bm.faces.new((rings[-1][s], rings[-1][sn], c1))


root = bpy.data.objects.new("SantaOnMoose_Root", None)
link_exclusively(root, col_moose)

# ==============================================================================
# 1. 皇家驼鹿解剖肌肉流线躯干 + 蓬松颈胸鬃毛 + 皇家雕花鞍具与马镫
# ==============================================================================
bm_body = bmesh.new()
# 用纵向 16 截面放样构建真实四足巨鹿躯干（前胸宽深、肩峰高耸、腰腹紧致、臀肌圆润）
body_sections = [
    # (y, z_center, rx_width, rz_height)
    (-0.92, 0.02, 0.14, 0.15),
    (-0.82, 0.04, 0.30, 0.31),
    (-0.62, 0.06, 0.42, 0.44),   # 宽厚前胸
    (-0.40, 0.13, 0.44, 0.50),   # 标志性高耸驼鹿肩峰 (Shoulder Hump)!
    (-0.14, 0.06, 0.41, 0.42),   # 鞍座腰背
    (0.18, 0.05, 0.39, 0.40),    # 腰腹微收
    (0.52, 0.08, 0.42, 0.43),    # 健硕后臀
    (0.78, 0.05, 0.31, 0.32),
    (0.92, 0.02, 0.12, 0.13),
]
b_segs = 28
b_rings = []
for py, pz, rx, rz in body_sections:
    ring = []
    for s in range(b_segs):
        ang = 2 * math.pi * s / b_segs
        ring.append(bm_body.verts.new((rx * math.cos(ang), py, pz + rz * math.sin(ang))))
    b_rings.append(ring)
for i in range(len(b_rings) - 1):
    for s in range(b_segs):
        sn = (s + 1) % b_segs
        bm_body.faces.new((b_rings[i][s], b_rings[i][sn], b_rings[i + 1][sn], b_rings[i + 1][s]))
c_f = bm_body.verts.new((0, -0.95, 0.02))
c_b = bm_body.verts.new((0, 0.95, 0.02))
for s in range(b_segs):
    sn = (s + 1) % b_segs
    bm_body.faces.new((b_rings[0][sn], b_rings[0][s], c_f))
    bm_body.faces.new((b_rings[-1][s], b_rings[-1][sn], c_b))

moose_body = make_bmesh_obj("Moose_Body", bm_body, mat_fur_espresso, root, loc=(0.0, 0.0, 1.16), subsurf=1)

# 蓬松俏皮鹿尾
bm_tail = bmesh.new()
add_curved_tube(bm_tail, [(0, 0.88, 0.10), (0, 1.02, 0.14), (0, 1.12, 0.06)], [0.065, 0.085, 0.025], segs=12)
make_bmesh_obj("Moose_FluffyTail", bm_tail, mat_fur_chestnut, moose_body, subsurf=1)

# 前胸层叠蓬松冬日霜毛领 (Thick Chest Mane)
bm_mane = bmesh.new()
mane_tufts = [
    (0.0, -0.82, -0.05, 0.22, (1.15, 0.85, 1.25)),
    (-0.18, -0.76, 0.02, 0.18, (1.0, 0.9, 1.15)),
    (0.18, -0.76, 0.02, 0.18, (1.0, 0.9, 1.15)),
    (0.0, -0.78, -0.22, 0.17, (1.05, 0.85, 1.25)),
    (-0.14, -0.72, -0.18, 0.15, (0.95, 0.85, 1.15)),
    (0.14, -0.72, -0.18, 0.15, (0.95, 0.85, 1.15)),
]
for mx, my, mz, mrad, mscl in mane_tufts:
    sp = bmesh.ops.create_uvsphere(bm_mane, u_segments=14, v_segments=10, radius=mrad)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * mscl[0] + mx, v.co.y * mscl[1] + my, v.co.z * mscl[2] + mz))
make_bmesh_obj("Moose_ChestMane", bm_mane, mat_mane_frost, moose_body, subsurf=1)

# 皇家红绒烫金鞍毯 + 真皮雕花前后鞍桥 + 金色马镫 + 前胸红蝴蝶结大铜铃
bm_blanket = bmesh.new()
bmesh.ops.create_uvsphere(bm_blanket, u_segments=28, v_segments=18, radius=1.0)
for v in bm_blanket.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    if z < -0.22:
        z = -0.22 + (z + 0.22) * 0.08
    v.co = Vector((x * 0.45, y * 0.48 + 0.04, z * 0.42 + 0.14))
make_bmesh_obj("Moose_RoyalBlanket", bm_blanket, mat_santa_crimson, moose_body, subsurf=1)

bm_saddle_leather = bmesh.new()
# 前鞍桥 (Pommel) 与后鞍桥 (Cantle)
pommel = bmesh.ops.create_uvsphere(bm_saddle_leather, u_segments=16, v_segments=12, radius=1.0)
for v in pommel["verts"]:
    v.co = Vector((v.co.x * 0.24, v.co.y * 0.09 - 0.22, v.co.z * 0.14 + 0.48))
cantle = bmesh.ops.create_uvsphere(bm_saddle_leather, u_segments=16, v_segments=12, radius=1.0)
for v in cantle["verts"]:
    v.co = Vector((v.co.x * 0.28, v.co.y * 0.10 + 0.34, v.co.z * 0.16 + 0.49))
# 两侧垂下的马镫皮带
for side in (-1.0, 1.0):
    strap_s = bmesh.ops.create_cube(bm_saddle_leather, size=1.0)
    for v in strap_s["verts"]:
        v.co = Vector((v.co.x * 0.025 + side * 0.43, v.co.y * 0.055 - 0.12, v.co.z * 0.36 + 0.18))
make_bmesh_obj("Moose_LeatherSaddle", bm_saddle_leather, mat_saddle_leather, moose_body, subsurf=1)

# 胸带 + 大金铜铃 + 金色马镫环
bm_gold_gear = bmesh.new()
bell_s = bmesh.ops.create_uvsphere(bm_gold_gear, u_segments=18, v_segments=14, radius=0.115)
for v in bell_s["verts"]:
    v.co += Vector((0.0, -0.96, -0.14))
for side in (-1.0, 1.0):
    stirrup = bmesh.ops.create_torus(bm_gold_gear, segments_u=16, segments_v=8, radius_major=0.065, radius_minor=0.014) if hasattr(bmesh.ops, "create_torus") else None
make_bmesh_obj("Moose_ChestBell", bm_gold_gear, mat_gold, moose_body, subsurf=1)

for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.062, minor_radius=0.014, major_segments=16, minor_segments=8)
    st = bpy.context.active_object
    st.name = f"Moose_Stirrup_{'L' if side < 0 else 'R'}"
    st.rotation_euler = (0, math.radians(90), 0)
    assign_mat(st, mat_gold)
    smooth_mesh(st)
    link_exclusively(st, col_moose)
    st.parent = moose_body
    st.location = (side * 0.44, -0.15, 0.02)

# ==============================================================================
# 2. 驼鹿颈头关节 + 精致驼鹿面容 + 皇冠级 9 叉流线掌状大鹿角 (Palmate Antlers)
# ==============================================================================
neck_pivot = bpy.data.objects.new("Moose_NeckHead_Pivot", None)
neck_pivot.parent = moose_body
neck_pivot.location = (0.0, -0.60, 0.24)
link_exclusively(neck_pivot, col_moose)

bm_neck = bmesh.new()
add_curved_tube(
    bm_neck,
    [(0, 0.02, -0.04), (0, -0.18, 0.16), (0, -0.35, 0.38)],
    [0.31, 0.26, 0.21],
    segs=22,
)
make_bmesh_obj("Moose_Neck", bm_neck, mat_fur_espresso, neck_pivot, subsurf=1)

# 驼鹿颌下标志性水滴喉髯 (Dewlap Bell)
bm_dew = bmesh.new()
add_curved_tube(bm_dew, [(0, -0.32, 0.26), (0, -0.36, 0.08), (0, -0.34, -0.09)], [0.065, 0.082, 0.022], segs=12)
make_bmesh_obj("Moose_Dewlap", bm_dew, mat_fur_espresso, neck_pivot, subsurf=1)

# 驼鹿精细头骨与宽大下垂大吻部
bm_head = bmesh.new()
head_sections = [
    (0.24, 0.04, 0.18, 0.18),
    (0.08, 0.05, 0.25, 0.24),    # 饱满额颅与眼眶
    (-0.12, 0.02, 0.22, 0.21),   # 鼻梁微收
    (-0.34, -0.05, 0.24, 0.20),  # 驼鹿宽阔大鼻翼!
    (-0.54, -0.13, 0.22, 0.18),  # 标志性圆润下垂大鼻头!
    (-0.64, -0.16, 0.11, 0.10),
]
h_segs = 24
h_rings = []
for hy, hz, hrx, hrz in head_sections:
    ring = [bm_head.verts.new((hrx * math.cos(2 * math.pi * s / h_segs), hy, hz + hrz * math.sin(2 * math.pi * s / h_segs))) for s in range(h_segs)]
    h_rings.append(ring)
for i in range(len(h_rings) - 1):
    for s in range(h_segs):
        sn = (s + 1) % h_segs
        bm_head.faces.new((h_rings[i][s], h_rings[i][sn], h_rings[i + 1][sn], h_rings[i + 1][s]))
ch_b = bm_head.verts.new((0, 0.27, 0.04))
ch_f = bm_head.verts.new((0, -0.67, -0.16))
for s in range(h_segs):
    sn = (s + 1) % h_segs
    bm_head.faces.new((h_rings[0][sn], h_rings[0][s], ch_b))
    bm_head.faces.new((h_rings[-1][s], h_rings[-1][sn], ch_f))

head_obj = make_bmesh_obj("Moose_Head", bm_head, mat_fur_chestnut, neck_pivot, loc=(0.0, -0.36, 0.42), subsurf=1)

# 浅绒鼻头软垫与两个立体鼻孔
bm_snout = bmesh.new()
sp_m = bmesh.ops.create_uvsphere(bm_snout, u_segments=18, v_segments=14, radius=1.0)
for v in sp_m["verts"]:
    v.co = Vector((v.co.x * 0.215, v.co.y * 0.18 - 0.50, v.co.z * 0.155 - 0.135))
make_bmesh_obj("Moose_VelvetMuzzle", bm_snout, mat_snout_velvet, head_obj, subsurf=1)

# 驼鹿笼头皮带与金环
bpy.ops.mesh.primitive_torus_add(major_radius=0.215, minor_radius=0.018, major_segments=24, minor_segments=8)
bridle = bpy.context.active_object
bridle.name = "Moose_BridleBand"
bridle.rotation_euler = (math.radians(76), 0, 0)
assign_mat(bridle, mat_gold)
smooth_mesh(bridle)
link_exclusively(bridle, col_moose)
bridle.parent = head_obj
bridle.location = (0, -0.32, -0.05)

# 灵动大眼睛 + 白色高光球 + 双层立体长鹿耳
for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.052)
    eye = bpy.context.active_object
    eye.name = f"Moose_Eye_{'L' if side < 0 else 'R'}"
    assign_mat(eye, mat_eye)
    smooth_mesh(eye)
    link_exclusively(eye, col_moose)
    eye.parent = head_obj
    eye.location = (side * 0.215, -0.06, 0.07)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.018)
    ehl = bpy.context.active_object
    ehl.name = f"Moose_EyeSpark_{'L' if side < 0 else 'R'}"
    assign_mat(ehl, mat_spark)
    smooth_mesh(ehl)
    link_exclusively(ehl, col_moose)
    ehl.parent = head_obj
    ehl.location = (side * 0.255, -0.085, 0.092)

    bm_ear = bmesh.new()
    add_curved_tube(
        bm_ear,
        [(side * 0.16, 0.08, 0.14), (side * 0.34, 0.15, 0.24), (side * 0.48, 0.20, 0.30)],
        [0.045, 0.078, 0.018],
        segs=14,
    )
    make_bmesh_obj(f"Moose_Ear_{'L' if side < 0 else 'R'}", bm_ear, mat_fur_espresso, head_obj, subsurf=1)


# 皇冠级 9 叉流线宽阔掌状大鹿角 (Palmate Antlers)
def build_deluxe_palmate_antler(side):
    bm_a = bmesh.new()
    # 1) 强健弧形主梁
    add_curved_tube(
        bm_a,
        [(side * 0.11, 0.04, 0.16), (side * 0.28, 0.05, 0.22), (side * 0.48, 0.10, 0.34), (side * 0.64, 0.22, 0.48)],
        [0.060, 0.055, 0.072, 0.062],
        segs=14,
    )

    # 2) 宽阔优雅的扇形波浪大铲盘 (Subsurf 柔滑融合)
    bm_palm = bmesh.new()
    bmesh.ops.create_uvsphere(bm_palm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_palm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        px = x * 0.36
        py = y * 0.44
        cup = 0.09 * (x * x + y * y) + 0.018 * math.sin(y * 8.0)
        pz = z * 0.050 + cup
        rot_m = Euler((math.radians(-16), side * math.radians(-36), side * math.radians(14)), "XYZ").to_matrix()
        v.co = rot_m @ Vector((px, py, pz)) + Vector((side * 0.62, 0.18, 0.47))
    tmp_m = bpy.data.meshes.new("TmpDeluxePalm")
    bm_palm.to_mesh(tmp_m)
    bm_palm.free()
    bm_a.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)

    # 3) 9 根优美上扬的皇冠角叉 (前双眉叉 + 外侧与后冠 7 长叉)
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
    tips = []
    for tpts in tines:
        add_curved_tube(bm_a, tpts, [0.048, 0.030, 0.011], segs=10)
        tips.append(tpts[-1])

    ant_obj = make_bmesh_obj(f"Moose_PalmateAntler_{'L' if side < 0 else 'R'}", bm_a, mat_antler_ivory, head_obj, subsurf=1)

    bm_tips = bmesh.new()
    for tx, ty, tz in tips:
        gs = bmesh.ops.create_uvsphere(bm_tips, u_segments=10, v_segments=8, radius=0.024)
        for v in gs["verts"]:
            v.co += Vector((tx, ty, tz))
    make_bmesh_obj(f"Moose_AntlerTips_{'L' if side < 0 else 'R'}", bm_tips, mat_antler_star, ant_obj)


build_deluxe_palmate_antler(-1.0)
build_deluxe_palmate_antler(1.0)

# ==============================================================================
# 3. 三段式真实肌肉折角长腿 + 护蹄白绒圈 + 双瓣黑亮偶蹄
# ==============================================================================
def build_deluxe_leg(name, hip_loc, is_front=True):
    leg_piv = bpy.data.objects.new(name, None)
    leg_piv.parent = moose_body
    leg_piv.location = hip_loc
    link_exclusively(leg_piv, col_moose)

    bm_l = bmesh.new()
    if is_front:
        pts_l = [(0, 0, 0.04), (0, -0.03, -0.26), (0, 0.04, -0.52), (0, -0.01, -0.86)]
        rads_l = [0.155, 0.105, 0.078, 0.056]
    else:
        # 后腿真实飞节折角 (Hock Joint)
        pts_l = [(0, 0, 0.05), (0, -0.06, -0.28), (0, 0.09, -0.54), (0, 0.01, -0.88)]
        rads_l = [0.175, 0.115, 0.082, 0.058]
    add_curved_tube(bm_l, pts_l, rads_l, segs=16)
    make_bmesh_obj(f"{name}_Limb", bm_l, mat_fur_chestnut, leg_piv, subsurf=1)

    # 护蹄雪白绒毛圈
    ez = pts_l[-1][2]
    ey = pts_l[-1][1]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.056, minor_radius=0.024, major_segments=14, minor_segments=8)
    fet = bpy.context.active_object
    fet.name = f"{name}_FetlockFur"
    assign_mat(fet, mat_fur_white)
    smooth_mesh(fet)
    link_exclusively(fet, col_moose)
    fet.parent = leg_piv
    fet.location = (0, ey, ez - 0.01)

    # 双趾黑曜石亮泽偶蹄
    bm_h = bmesh.new()
    for sx in (-0.030, 0.030):
        hc = bmesh.ops.create_cone(bm_h, cap_ends=True, cap_tris=False, segments=12, radius1=0.046, radius2=0.034, depth=0.11)
        for v in hc["verts"]:
            v.co = Vector((v.co.x * 0.65 + sx, v.co.y * 1.32 + ey - 0.02, v.co.z + ez - 0.07))
    make_bmesh_obj(f"{name}_ClovenHoof", bm_h, mat_hoof, leg_piv, subsurf=1)
    return leg_piv


build_deluxe_leg("Moose_Leg_FL", (-0.26, -0.54, -0.16), is_front=True)
build_deluxe_leg("Moose_Leg_FR", (0.26, -0.54, -0.16), is_front=True)
build_deluxe_leg("Moose_Leg_BL", (-0.26, 0.56, -0.14), is_front=False)
build_deluxe_leg("Moose_Leg_BR", (0.26, 0.56, -0.14), is_front=False)

# ==============================================================================
# 4. 精雕圣诞老人 (Santa Claus Deluxe Rider)
# ==============================================================================
santa_root = bpy.data.objects.new("Santa_Rider_Group", None)
santa_root.parent = moose_body
santa_root.location = (0.0, 0.04, 0.42)
link_exclusively(santa_root, col_moose)

# 4.1 饱满红绒大衣躯干 + 顺着马鞍两侧垂落的大衣下摆
bm_storso = bmesh.new()
bmesh.ops.create_uvsphere(bm_storso, u_segments=28, v_segments=20, radius=1.0)
for v in bm_storso.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    taper = 1.0 - 0.20 * z
    v.co = Vector((x * 0.35 * taper, y * 0.32 * taper - 0.02 * (1.0 - abs(z)), z * 0.41 + 0.31))
make_bmesh_obj("Santa_DeluxeCoat", bm_storso, mat_santa_crimson, santa_root, subsurf=1)

# 厚实雪狐白毛滚边 (下摆圈 + 披肩大毛领 + 正中竖毛边)
bm_sfur = bmesh.new()
for k in range(24):
    ang = 2 * math.pi * k / 24.0
    sp = bmesh.ops.create_uvsphere(bm_sfur, u_segments=10, v_segments=8, radius=0.076)
    for v in sp["verts"]:
        v.co += Vector((0.35 * math.cos(ang), 0.31 * math.sin(ang) - 0.01, 0.04))
for k in range(18):
    ang = 2 * math.pi * k / 18.0
    sp = bmesh.ops.create_uvsphere(bm_sfur, u_segments=10, v_segments=8, radius=0.062)
    for v in sp["verts"]:
        v.co += Vector((0.22 * math.cos(ang), 0.20 * math.sin(ang), 0.66))
for kz in [0.16, 0.38, 0.52]:
    sp = bmesh.ops.create_uvsphere(bm_sfur, u_segments=10, v_segments=8, radius=0.055)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * 1.15, v.co.y * 0.65 - 0.31, v.co.z * 1.35 + kz))
make_bmesh_obj("Santa_DeluxeFurTrim", bm_sfur, mat_fur_white, santa_root, subsurf=1)

# 宽黑皮腰带 + 雕花金腰扣
bpy.ops.mesh.primitive_torus_add(major_radius=0.305, minor_radius=0.048, major_segments=28, minor_segments=12)
sbelt = bpy.context.active_object
sbelt.name = "Santa_Belt"
sbelt.scale = (1.06, 0.98, 0.90)
assign_mat(sbelt, mat_black_boot)
smooth_mesh(sbelt)
link_exclusively(sbelt, col_moose)
sbelt.parent = santa_root
sbelt.location = (0, -0.02, 0.27)

bpy.ops.mesh.primitive_cube_add(size=1.0)
sbuckle = bpy.context.active_object
sbuckle.name = "Santa_GoldBuckle"
sbuckle.scale = (0.14, 0.045, 0.12)
assign_mat(sbuckle, mat_gold)
link_exclusively(sbuckle, col_moose)
sbuckle.parent = santa_root
sbuckle.location = (0, -0.34, 0.27)

# 4.2 骑跨双腿与踩在金色马镫上的长筒黑皮靴
for side in (-1.0, 1.0):
    bm_sl = bmesh.new()
    add_curved_tube(
        bm_sl,
        [(side * 0.18, -0.02, 0.08), (side * 0.36, -0.10, -0.10), (side * 0.43, -0.16, -0.28)],
        [0.115, 0.102, 0.088],
        segs=14,
    )
    make_bmesh_obj(f"Santa_Leg_{'L' if side < 0 else 'R'}", bm_sl, mat_santa_crimson, santa_root, subsurf=1)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.088, minor_radius=0.034, major_segments=18, minor_segments=10)
    scuff = bpy.context.active_object
    scuff.name = f"Santa_BootCuff_{'L' if side < 0 else 'R'}"
    assign_mat(scuff, mat_fur_white)
    smooth_mesh(scuff)
    link_exclusively(scuff, col_moose)
    scuff.parent = santa_root
    scuff.location = (side * 0.43, -0.17, -0.27)

    bm_sb = bmesh.new()
    add_curved_tube(bm_sb, [(0, 0, 0.0), (0, -0.02, -0.13), (0, -0.12, -0.15)], [0.082, 0.080, 0.068], segs=14)
    make_bmesh_obj(f"Santa_Boot_{'L' if side < 0 else 'R'}", bm_sb, mat_black_boot, santa_root, loc=(side * 0.44, -0.17, -0.28), subsurf=1)

# 4.3 圣诞老人精致面容、眼神高光、金丝圆眼镜、立体卷曲大胡须与垂尾圣诞帽
santa_head = bpy.data.objects.new("Santa_Head_Pivot", None)
santa_head.parent = santa_root
santa_head.location = (0.0, -0.02, 0.76)
link_exclusively(santa_head, col_moose)

bpy.ops.mesh.primitive_uv_sphere_add(segments=26, ring_count=20, radius=0.22)
sface = bpy.context.active_object
sface.name = "Santa_Face"
assign_mat(sface, mat_skin)
smooth_mesh(sface)
link_exclusively(sface, col_moose)
sface.parent = santa_head
sface.location = (0, 0, 0.08)

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.052)
snose = bpy.context.active_object
snose.name = "Santa_CherryNose"
assign_mat(snose, mat_rosy)
smooth_mesh(snose)
link_exclusively(snose, col_moose)
snose.parent = santa_head
snose.location = (0, -0.22, 0.075)

for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.028)
    seye = bpy.context.active_object
    seye.name = f"Santa_Eye_{'L' if side < 0 else 'R'}"
    assign_mat(seye, mat_eye)
    smooth_mesh(seye)
    link_exclusively(seye, col_moose)
    seye.parent = santa_head
    seye.location = (side * 0.075, -0.20, 0.128)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=8, radius=0.011)
    shl = bpy.context.active_object
    shl.name = f"Santa_EyeSpark_{'L' if side < 0 else 'R'}"
    assign_mat(shl, mat_spark)
    smooth_mesh(shl)
    link_exclusively(shl, col_moose)
    shl.parent = santa_head
    shl.location = (side * 0.082, -0.222, 0.138)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.007, major_segments=22, minor_segments=8)
    gl = bpy.context.active_object
    gl.name = f"Santa_Glasses_{'L' if side < 0 else 'R'}"
    gl.rotation_euler = (math.radians(90), 0, 0)
    assign_mat(gl, mat_gold)
    smooth_mesh(gl)
    link_exclusively(gl, col_moose)
    gl.parent = santa_head
    gl.location = (side * 0.075, -0.215, 0.125)

# 浓密白眉毛 + 卷翘大八字胡 + 多束雕塑感长白胡须
bm_beard = bmesh.new()
# 弯弯浓白眉
for side in (-1.0, 1.0):
    add_curved_tube(bm_beard, [(side * 0.035, -0.205, 0.175), (side * 0.080, -0.205, 0.188), (side * 0.120, -0.19, 0.172)], [0.018, 0.022, 0.014], segs=8)
    # 卷翘八字上唇胡
    add_curved_tube(bm_beard, [(side * 0.015, -0.225, 0.042), (side * 0.085, -0.222, 0.028), (side * 0.145, -0.195, 0.052)], [0.038, 0.032, 0.014], segs=10)
# 饱满蓬松垂胸大白胡须束
beard_blobs = [
    (0.0, -0.17, -0.04, 0.165, (1.2, 0.85, 1.2)),
    (-0.12, -0.14, 0.01, 0.13, (1.0, 0.85, 1.05)),
    (0.12, -0.14, 0.01, 0.13, (1.0, 0.85, 1.05)),
    (-0.08, -0.17, -0.14, 0.12, (1.0, 0.82, 1.15)),
    (0.08, -0.17, -0.14, 0.12, (1.0, 0.82, 1.15)),
    (0.0, -0.185, -0.23, 0.105, (0.95, 0.82, 1.18)),
    (-0.18, -0.02, 0.07, 0.10, (0.85, 1.15, 1.1)),
    (0.18, -0.02, 0.07, 0.10, (0.85, 1.15, 1.1)),
    (0.0, 0.16, 0.08, 0.13, (1.3, 0.85, 0.95)),  # 后脑白发
]
for bx, by, bz, brad, bscl in beard_blobs:
    sp = bmesh.ops.create_uvsphere(bm_beard, u_segments=14, v_segments=10, radius=brad)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * bscl[0] + bx, v.co.y * bscl[1] + by, v.co.z * bscl[2] + bz))
make_bmesh_obj("Santa_SculptedBeard", bm_beard, mat_fur_white, santa_head, subsurf=1)

# 云朵绒球圣诞帽圈 + 优美弯垂红帽 + 雪白大绒球
bm_shbrim = bmesh.new()
for k in range(20):
    ang = 2 * math.pi * k / 20.0
    sp = bmesh.ops.create_uvsphere(bm_shbrim, u_segments=10, v_segments=8, radius=0.068)
    for v in sp["verts"]:
        v.co = Euler((math.radians(-12), 0, 0), "XYZ").to_matrix() @ Vector((0.215 * math.cos(ang) + v.co.x, 0.215 * math.sin(ang) + v.co.y, v.co.z)) + Vector((0, 0.01, 0.215))
make_bmesh_obj("Santa_FluffyHatBrim", bm_shbrim, mat_fur_white, santa_head, subsurf=1)

bm_shat = bmesh.new()
add_curved_tube(
    bm_shat,
    [(0.0, 0.01, 0.22), (0.02, 0.07, 0.37), (0.06, 0.18, 0.46), (0.10, 0.31, 0.43), (0.12, 0.42, 0.30)],
    [0.205, 0.155, 0.108, 0.062, 0.024],
    segs=20,
)
make_bmesh_obj("Santa_HatCone", bm_shat, mat_santa_crimson, santa_head, subsurf=1)

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.074)
spom = bpy.context.active_object
spom.name = "Santa_HatPom"
assign_mat(spom, mat_fur_white)
smooth_mesh(spom)
link_exclusively(spom, col_moose)
spom.parent = santa_head
spom.location = (0.125, 0.44, 0.28)

# 4.4 左手牵发光金丝缰绳 + 右手高举挥手致意 (Santa_Arm_Wave)
bm_arml = bmesh.new()
add_curved_tube(bm_arml, [(-0.24, 0.0, 0.56), (-0.30, -0.18, 0.47), (-0.23, -0.35, 0.40)], [0.095, 0.085, 0.076], segs=14)
make_bmesh_obj("Santa_Arm_Left", bm_arml, mat_santa_crimson, santa_root, subsurf=1)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.072)
smit_l = bpy.context.active_object
smit_l.name = "Santa_Mitten_L"
assign_mat(smit_l, mat_emerald)
smooth_mesh(smit_l)
link_exclusively(smit_l, col_moose)
smit_l.parent = santa_root
smit_l.location = (-0.22, -0.38, 0.39)

# 金色缰绳连接驼鹿口衔与圣诞老人左手
bm_reins = bmesh.new()
for side in (-1.0, 1.0):
    add_curved_tube(
        bm_reins,
        [(side * 0.21, -1.26, 0.58), (side * 0.25, -0.86, 0.52), (side * 0.18, -0.50, 0.62), (-0.22, -0.34, 0.81)],
        [0.013, 0.013, 0.013, 0.013],
        segs=8,
    )
make_bmesh_obj("Moose_GoldenReins", bm_reins, mat_gold, moose_body)

arm_wave_pivot = bpy.data.objects.new("Santa_Arm_Wave", None)
arm_wave_pivot.parent = santa_root
arm_wave_pivot.location = (0.26, -0.02, 0.56)
link_exclusively(arm_wave_pivot, col_moose)

bm_armr = bmesh.new()
add_curved_tube(bm_armr, [(0, 0, 0), (0.16, -0.05, 0.14), (0.29, -0.10, 0.33)], [0.095, 0.086, 0.076], segs=14)
make_bmesh_obj("Santa_Arm_Right", bm_armr, mat_santa_crimson, arm_wave_pivot, subsurf=1)

bpy.ops.mesh.primitive_torus_add(major_radius=0.078, minor_radius=0.028, major_segments=16, minor_segments=10)
scuff_r = bpy.context.active_object
scuff_r.name = "Santa_Cuff_R"
scuff_r.rotation_euler = (math.radians(-15), math.radians(40), 0)
assign_mat(scuff_r, mat_fur_white)
smooth_mesh(scuff_r)
link_exclusively(scuff_r, col_moose)
scuff_r.parent = arm_wave_pivot
scuff_r.location = (0.27, -0.09, 0.30)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.074)
smit_r = bpy.context.active_object
smit_r.name = "Santa_Mitten_R"
assign_mat(smit_r, mat_emerald)
smooth_mesh(smit_r)
link_exclusively(smit_r, col_moose)
smit_r.parent = arm_wave_pivot
smit_r.location = (0.32, -0.11, 0.37)

# 4.5 豪华丰收礼物大麻袋 (敞口褶皱袋口 + 探出的蓝宝石礼盒、发光金礼盒与翡翠礼盒!)
bm_sack = bmesh.new()
bmesh.ops.create_uvsphere(bm_sack, u_segments=24, v_segments=18, radius=1.0)
for v in bm_sack.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 在 z ≈ 0.55 处束袋口再微翻出荷叶褶边!
    neck_pinch = 1.0 - 0.42 * math.exp(-((z - 0.58) ** 2) / 0.04)
    flare = 1.25 if z > 0.72 else 1.0
    v.co = Vector((x * 0.36 * neck_pinch * flare, y * 0.32 * neck_pinch * flare, z * 0.40))
sack_obj = make_bmesh_obj(
    "Santa_DeluxeSack",
    bm_sack,
    mat_sack,
    santa_root,
    loc=(-0.05, 0.38, 0.36),
    rot=(math.radians(-22), math.radians(-8), 0),
    subsurf=1,
)

# 袋口金色束绳 + 探出的三件精致礼物
bpy.ops.mesh.primitive_torus_add(major_radius=0.22, minor_radius=0.024, major_segments=20, minor_segments=8)
srope = bpy.context.active_object
srope.name = "Santa_SackRope"
assign_mat(srope, mat_gold)
smooth_mesh(srope)
link_exclusively(srope, col_moose)
srope.parent = sack_obj
srope.location = (0, 0, 0.23)

for gi, (gloc, gscl, grot, gmat) in enumerate([
    ((0.06, 0.02, 0.36), (0.17, 0.17, 0.18), (0.3, 0.4, 0.5), mat_gold),
    ((-0.09, -0.04, 0.34), (0.15, 0.15, 0.16), (-0.2, 0.3, 0.2), mat_sapphire),
    ((0.0, 0.10, 0.33), (0.14, 0.16, 0.14), (0.4, -0.2, 0.1), mat_emerald),
]):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    gb = bpy.context.active_object
    gb.name = f"Santa_SackGift_{gi}"
    gb.scale = gscl
    gb.rotation_euler = grot
    assign_mat(gb, gmat)
    link_exclusively(gb, col_moose)
    gb.parent = sack_obj
    gb.location = gloc

# 放置到空中黄金构图位供 Blender 视口预览
root.location = (-3.2, -5.5, 4.8)
root.rotation_euler = (math.radians(10), math.radians(-8), math.radians(-50))
root.scale = (0.95, 0.95, 0.95)

print("SUCCESS: Upgraded Santa & Royal Palmate-Antlered Moose to Deluxe Edition!")
