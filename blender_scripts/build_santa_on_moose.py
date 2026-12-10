"""
在正在运行的 Blender 5.3 实时窗口中精细建模：
【圣诞老人骑乘大角驼鹿 (Santa Claus Riding the Astral Moose)】
特征要点：
- 局部面朝 -Y 方向（导出 glTF/Three.js 后局部 +Z 为正前方，完美适配 lookAt 立体曲线飞行）
- 正宗驼鹿 (Moose) 解剖特征：高耸肩峰、宽大下垂大吻部、颌下喉垂肉髯 (Dewlap/Bell)、霸气宽阔掌状鹿角 (Palmate Antlers) 配星光发光角尖
- 四条独立关节腿 (Moose_Leg_FL, Moose_Leg_FR, Moose_Leg_BL, Moose_Leg_BR) + 可动颈头组 (Moose_NeckHead_Pivot)
- 华丽烫金红绒鞍毯、前胸发光大铜铃、金色能量缰绳
- 圣诞老人骑跨鞍上：红天鹅绒白毛边大衣、金扣黑腰带、蓬松层叠白胡须、金丝眼镜、长尾垂帽、背后的丰收礼物袋、高举挥手的右臂 (Santa_Arm_Wave)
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


def set_bsdf_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return True
    return False


def make_mat(name, color, roughness=0.5, metallic=0.0, emit_color=None, emit_strength=0.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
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
    if coat > 0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return mat


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


# 若重复运行先清理旧的 SantaOnMoose 集合及对象
if "04_SantaOnMoose" in bpy.data.collections:
    old_col = bpy.data.collections["04_SantaOnMoose"]
    for o in list(old_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_col)

col_moose = get_or_create_collection("04_SantaOnMoose")

# 材质定义
mat_fur_dark = make_mat("Mat_Moose_FurDark", (0.19, 0.10, 0.055), roughness=0.72)
mat_fur_mid = make_mat("Mat_Moose_FurMid", (0.31, 0.18, 0.095), roughness=0.68)
mat_snout = make_mat("Mat_Moose_Snout", (0.38, 0.24, 0.14), roughness=0.58)
mat_hoof = make_mat("Mat_Moose_Hoof", (0.045, 0.045, 0.055), roughness=0.32, metallic=0.2, coat=0.4)
mat_antler = make_mat(
    "Mat_Moose_PalmateAntler",
    (0.94, 0.87, 0.70),
    roughness=0.34,
    emit_color=(0.45, 0.92, 0.88),
    emit_strength=0.45,
)
mat_antler_glow = make_mat(
    "Mat_Moose_AntlerRuneGlow",
    (0.30, 0.98, 0.90),
    roughness=0.15,
    emit_color=(0.20, 0.98, 0.88),
    emit_strength=3.6,
)
mat_santa_red = make_mat("Mat_Santa_VelvetRed", (0.78, 0.045, 0.075), roughness=0.55, coat=0.2)
mat_white_trim = make_mat("Mat_Santa_FluffyWhite", (0.95, 0.96, 0.99), roughness=0.68)
mat_skin = make_mat("Mat_Santa_WarmSkin", (0.96, 0.68, 0.56), roughness=0.48)
mat_rosy = make_mat("Mat_Santa_RosyCheek", (0.94, 0.32, 0.30), roughness=0.42)
mat_black_boot = make_mat("Mat_Santa_BlackLeather", (0.05, 0.05, 0.06), roughness=0.28, coat=0.5)
mat_gold = make_mat(
    "Mat_Royal_Gold",
    (0.98, 0.78, 0.22),
    roughness=0.18,
    metallic=0.92,
    emit_color=(1.0, 0.76, 0.20),
    emit_strength=1.4,
)
mat_eye = make_mat("Mat_Glossy_Eye", (0.02, 0.02, 0.025), roughness=0.06, coat=0.9)
mat_sack = make_mat("Mat_Gift_BurlapSack", (0.42, 0.27, 0.14), roughness=0.86)
mat_mitten_green = make_mat("Mat_Santa_MittenGreen", (0.06, 0.38, 0.20), roughness=0.52)

# 创建总根节点 (局部原点位于驼鹿脚底中心正下方略偏中，方便飞行姿态旋转)
root = bpy.data.objects.new("SantaOnMoose_Root", None)
root.empty_display_type = "PLAIN_AXES"
root.empty_display_size = 0.5
link_exclusively(root, col_moose)


def create_mesh_obj(name, bm, mat, parent=root, loc=(0, 0, 0), rot=(0, 0, 0), do_smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    assign_mat(obj, mat)
    if do_smooth:
        smooth_mesh(obj)
    link_exclusively(obj, col_moose)
    return obj


# ==============================================================================
# 1. 驼鹿躯干 (带标志性高耸肩峰 Shoulder Hump 与饱满前胸)
# ==============================================================================
bm_body = bmesh.new()
bmesh.ops.create_uvsphere(bm_body, u_segments=32, v_segments=24, radius=1.0)
for v in bm_body.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    # y 从 -1 (前胸) 到 +1 (臀部)
    width = 0.44 * (1.0 - 0.12 * y)
    height = 0.45 * (1.0 - 0.08 * y)
    nx = x * width
    ny = y * 0.88
    nz = z * height
    # 标志性驼鹿高耸肩峰 (在 y ≈ -0.45 顶部隆起)
    if z > 0.0:
        hump = 0.22 * math.exp(-((ny + 0.42) ** 2) / 0.11) * (z ** 1.3)
        nz += hump
    # 前胸饱满下垂
    if z < 0.0 and ny < -0.2:
        nz -= 0.08 * math.exp(-((ny + 0.52) ** 2) / 0.14)
    v.co = Vector((nx, ny, nz))

moose_body = create_mesh_obj("Moose_Body", bm_body, mat_fur_dark, parent=root, loc=(0.0, 0.0, 1.15))

# 驼鹿小短尾
bm_tail = bmesh.new()
bmesh.ops.create_uvsphere(bm_tail, u_segments=14, v_segments=10, radius=1.0)
for v in bm_tail.verts:
    v.co = Vector((v.co.x * 0.08, v.co.y * 0.16 + 0.10, v.co.z * 0.10 - 0.04))
create_mesh_obj("Moose_Tail", bm_tail, mat_fur_dark, parent=moose_body, loc=(0.0, 0.84, 0.12))

# 华丽烫金红绒马鞍毯与胸前铜铃皮带
bm_saddle = bmesh.new()
bmesh.ops.create_uvsphere(bm_saddle, u_segments=28, v_segments=18, radius=1.0)
for v in bm_saddle.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 覆盖背部上半圈的鞍毯
    if z < -0.15:
        z = -0.15 + (z + 0.15) * 0.1
    nx = x * 0.465
    ny = y * 0.46 + 0.06
    nz = z * 0.36 + 0.16
    v.co = Vector((nx, ny, nz))
create_mesh_obj("Moose_SaddleBlanket", bm_saddle, mat_santa_red, parent=moose_body, loc=(0, 0, 0))

# 马鞍金边胸带 + 前胸发光大金铃铛
bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.032, major_segments=32, minor_segments=12)
strap = bpy.context.active_object
strap.name = "Moose_ChestStrap"
strap.parent = moose_body
strap.location = (0.0, -0.58, 0.05)
strap.rotation_euler = (math.radians(68), 0, 0)
strap.scale = (0.95, 1.08, 1.0)
assign_mat(strap, mat_black_boot)
smooth_mesh(strap)
link_exclusively(strap, col_moose)

bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.11)
bell = bpy.context.active_object
bell.name = "Moose_ChestBell"
bell.parent = moose_body
bell.location = (0.0, -0.92, -0.16)
assign_mat(bell, mat_gold)
smooth_mesh(bell)
link_exclusively(bell, col_moose)


# ==============================================================================
# 2. 驼鹿颈头可动关节组 + 大吻部 + 喉垂肉髯 + 霸气掌状大鹿角 (Palmate Antlers)
# ==============================================================================
neck_pivot = bpy.data.objects.new("Moose_NeckHead_Pivot", None)
neck_pivot.parent = moose_body
neck_pivot.location = (0.0, -0.62, 0.22)  # 肩颈关节中心 (世界 z ≈ 1.37)
link_exclusively(neck_pivot, col_moose)

# 粗壮脖颈
bm_neck = bmesh.new()
bmesh.ops.create_cone(bm_neck, cap_ends=True, cap_tris=False, segments=24, radius1=0.30, radius2=0.22, depth=0.62)
for v in bm_neck.verts:
    v.co.x *= 0.82
    v.co = Euler((math.radians(48), 0, 0), "XYZ").to_matrix() @ v.co + Vector((0, -0.18, 0.18))
create_mesh_obj("Moose_Neck", bm_neck, mat_fur_dark, parent=neck_pivot)

# 驼鹿标志性颌下喉垂肉髯 (Moose Dewlap / Bell)
bm_dewlap = bmesh.new()
bmesh.ops.create_uvsphere(bm_dewlap, u_segments=16, v_segments=12, radius=1.0)
for v in bm_dewlap.verts:
    z = v.co.z
    taper = 0.65 + 0.35 * (1.0 - z) * 0.5
    v.co = Vector((v.co.x * 0.065 * taper, v.co.y * 0.11 * taper, z * 0.22))
create_mesh_obj("Moose_DewlapBell", bm_dewlap, mat_fur_dark, parent=neck_pivot, loc=(0.0, -0.34, 0.05))

# 驼鹿头颅与标志性宽大下垂大吻部 (Broad Overhanging Snout)
bm_head = bmesh.new()
bmesh.ops.create_uvsphere(bm_head, u_segments=28, v_segments=20, radius=1.0)
for v in bm_head.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    if y < 0.0:
        # 向前伸长并变成宽阔圆润微垂的驼鹿大鼻子
        t = -y  # 0 -> 1 (鼻端)
        nx = x * (0.23 + 0.06 * math.sin(t * math.pi))
        ny = y * 0.58
        nz = z * (0.22 - 0.04 * t) - 0.14 * (t ** 1.35)
    else:
        # 后脑颅骨饱满
        nx = x * 0.24
        ny = y * 0.28
        nz = z * 0.24
    v.co = Vector((nx, ny, nz))
head_obj = create_mesh_obj("Moose_Head", bm_head, mat_fur_mid, parent=neck_pivot, loc=(0.0, -0.38, 0.42))

# 驼鹿浅棕大鼻头软垫
bm_muzzle = bmesh.new()
bmesh.ops.create_uvsphere(bm_muzzle, u_segments=20, v_segments=14, radius=1.0)
for v in bm_muzzle.verts:
    v.co = Vector((v.co.x * 0.21, v.co.y * 0.20, v.co.z * 0.16))
create_mesh_obj("Moose_SnoutPad", bm_muzzle, mat_snout, parent=head_obj, loc=(0.0, -0.45, -0.11))

# 驼鹿黑亮大眼睛 + 斜竖长耳朵
for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.048)
    eye = bpy.context.active_object
    eye.name = f"Moose_Eye_{'L' if side < 0 else 'R'}"
    eye.parent = head_obj
    eye.location = (side * 0.195, -0.10, 0.06)
    assign_mat(eye, mat_eye)
    smooth_mesh(eye)
    link_exclusively(eye, col_moose)

    bm_ear = bmesh.new()
    bmesh.ops.create_uvsphere(bm_ear, u_segments=16, v_segments=12, radius=1.0)
    for v in bm_ear.verts:
        # 叶状大鹿耳
        t = (v.co.x * side + 1.0) * 0.5
        v.co = Vector((v.co.x * 0.20 + side * 0.16, v.co.y * 0.07 + 0.04, v.co.z * 0.09 * (0.5 + 0.7 * math.sin(t * math.pi))))
        v.co = Euler((math.radians(-18), side * math.radians(-28), side * math.radians(-15)), "XYZ").to_matrix() @ v.co
    create_mesh_obj(f"Moose_Ear_{'L' if side < 0 else 'R'}", bm_ear, mat_fur_dark, parent=head_obj, loc=(side * 0.15, 0.08, 0.14))


# 霸气宽阔掌状驼鹿大角 (Palmate Antlers: 粗角柄 + 宽阔弧形铲状掌盘 + 7根分叉角尖!)
def build_palmate_antler(side):
    bm_a = bmesh.new()

    def add_curved_branch(pts, radii, segs=12):
        rings = []
        for idx_p, (pt, rad) in enumerate(zip(pts, radii)):
            p_vec = Vector(pt)
            if idx_p < len(pts) - 1:
                tangent = (Vector(pts[idx_p + 1]) - p_vec).normalized()
            else:
                tangent = (p_vec - Vector(pts[idx_p - 1])).normalized()
            up_ref = Vector((0, 0, 1)) if abs(tangent.z) < 0.9 else Vector((0, 1, 0))
            n1 = tangent.cross(up_ref).normalized()
            n2 = tangent.cross(n1).normalized()
            ring = []
            for s in range(segs):
                ang = (2.0 * math.pi * s) / segs
                vpos = p_vec + (n1 * math.cos(ang) + n2 * math.sin(ang)) * rad
                ring.append(bm_a.verts.new(vpos))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for s in range(segs):
                sn = (s + 1) % segs
                bm_a.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
        # 封两端圆帽
        c_start = bm_a.verts.new(pts[0])
        c_end = bm_a.verts.new(pts[-1])
        for s in range(segs):
            sn = (s + 1) % segs
            bm_a.faces.new((rings[0][sn], rings[0][s], c_start))
            bm_a.faces.new((rings[-1][s], rings[-1][sn], c_end))

    # 1) 横向伸出的粗角柄 (Pedicle / Beam)
    add_curved_branch(
        [(side * 0.10, 0.02, 0.16), (side * 0.26, 0.03, 0.22), (side * 0.42, 0.06, 0.30)],
        [0.055, 0.050, 0.065],
    )

    # 2) 宽大掌状铲盘 (Palmate Plate: 扁平宽阔、向上向后微凹展开的扇形大角盘!)
    bm_palm = bmesh.new()
    bmesh.ops.create_uvsphere(bm_palm, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_palm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # 压扁成厚实曲盘，沿横向与纵向舒展，并带有自然杯状弧度
        px = x * 0.32
        py = y * 0.38
        cup = 0.08 * (x * x + y * y)
        pz = z * 0.052 + cup
        rot_m = Euler((math.radians(-18), side * math.radians(-38), side * math.radians(12)), "XYZ").to_matrix()
        v.co = rot_m @ Vector((px, py, pz)) + Vector((side * 0.58, 0.14, 0.44))
    # 合并掌盘到 bm_a
    tmp_m = bpy.data.meshes.new("TmpPalm")
    bm_palm.to_mesh(tmp_m)
    bm_palm.free()
    bm_a.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)

    # 3) 掌盘前缘双眉叉 (Brow Tines，朝前上方威武挑出) + 外上缘 5 根皇冠长角叉!
    tine_specs = [
        # 前眉叉 1 & 2
        [(side * 0.38, -0.06, 0.31), (side * 0.46, -0.24, 0.40), (side * 0.44, -0.38, 0.52)],
        [(side * 0.50, -0.08, 0.36), (side * 0.62, -0.26, 0.48), (side * 0.60, -0.38, 0.63)],
        # 主掌盘外缘 5 根长叉 (从前外侧一直排到后上方，扇形排开!)
        [(side * 0.68, -0.04, 0.45), (side * 0.86, -0.10, 0.60), (side * 0.88, -0.12, 0.78)],
        [(side * 0.74, 0.08, 0.49), (side * 0.94, 0.08, 0.66), (side * 0.96, 0.06, 0.88)],
        [(side * 0.75, 0.22, 0.52), (side * 0.94, 0.25, 0.70), (side * 0.94, 0.24, 0.93)],
        [(side * 0.70, 0.35, 0.52), (side * 0.86, 0.42, 0.70), (side * 0.84, 0.44, 0.91)],
        [(side * 0.58, 0.44, 0.49), (side * 0.70, 0.56, 0.66), (side * 0.68, 0.60, 0.84)],
    ]
    glow_tips = []
    for tpts in tine_specs:
        add_curved_branch(tpts, [0.045, 0.030, 0.012], segs=10)
        glow_tips.append(tpts[-1])

    antler_obj = create_mesh_obj(f"Moose_PalmateAntler_{'L' if side < 0 else 'R'}", bm_a, mat_antler, parent=head_obj)

    # 在每根鹿角尖点缀一颗极光星尘微光珠，暗夜飞行时璀璨夺目
    bm_glow = bmesh.new()
    for gx, gy, gz in glow_tips:
        g_s = bmesh.ops.create_uvsphere(bm_glow, u_segments=10, v_segments=8, radius=0.022)
        for v in g_s["verts"]:
            v.co += Vector((gx, gy, gz))
    create_mesh_obj(f"Moose_AntlerTipsGlow_{'L' if side < 0 else 'R'}", bm_glow, mat_antler_glow, parent=antler_obj)


build_palmate_antler(-1.0)
build_palmate_antler(1.0)


# ==============================================================================
# 3. 驼鹿四条修长有力的独立关节长腿 (原点在肩/髋关节，支持飞奔动画!)
# ==============================================================================
def build_moose_leg(name, hip_loc, is_front=True, default_pitch_deg=0.0):
    bm_leg = bmesh.new()
    # 上腿肌肉 (从 0 到 z = -0.48)
    u_cone = bmesh.ops.create_cone(bm_leg, cap_ends=True, cap_tris=False, segments=16, radius1=0.085, radius2=0.145, depth=0.52)
    for v in u_cone["verts"]:
        v.co += Vector((0, 0.02 if not is_front else -0.01, -0.24))

    # 膝关节球
    k_sph = bmesh.ops.create_uvsphere(bm_leg, u_segments=14, v_segments=10, radius=0.082)
    for v in k_sph["verts"]:
        v.co += Vector((0, 0, -0.49))

    # 修长小腿 (z = -0.49 到 -0.92，微带奔跑自然折角)
    l_cone = bmesh.ops.create_cone(bm_leg, cap_ends=True, cap_tris=False, segments=16, radius1=0.055, radius2=0.078, depth=0.46)
    bend_ang = math.radians(-14 if is_front else 16)
    for v in l_cone["verts"]:
        v.co = Euler((bend_ang, 0, 0), "XYZ").to_matrix() @ v.co + Vector((0, 0.05 if is_front else -0.05, -0.71))

    leg_obj = create_mesh_obj(
        name,
        bm_leg,
        mat_fur_mid,
        parent=moose_body,
        loc=hip_loc,
        rot=(math.radians(default_pitch_deg), 0, 0),
    )

    # 分趾黑亮偶蹄 (Cloven Hoof)
    bm_hoof = bmesh.new()
    for side_h in (-0.028, 0.028):
        h_box = bmesh.ops.create_cone(bm_hoof, cap_ends=True, cap_tris=False, segments=12, radius1=0.048, radius2=0.036, depth=0.11)
        for v in h_box["verts"]:
            v.co.x *= 0.65
            v.co.y *= 1.25
            v.co += Vector((side_h, 0.08 if is_front else -0.08, -0.95))
    create_mesh_obj(f"{name}_Hoof", bm_hoof, mat_hoof, parent=leg_obj)
    return leg_obj


# 默认赋予空中腾跃飞奔的动感初始姿态
leg_fl = build_moose_leg("Moose_Leg_FL", (-0.25, -0.52, -0.18), is_front=True, default_pitch_deg=28.0)
leg_fr = build_moose_leg("Moose_Leg_FR", (0.25, -0.52, -0.18), is_front=True, default_pitch_deg=-18.0)
leg_bl = build_moose_leg("Moose_Leg_BL", (-0.25, 0.54, -0.16), is_front=False, default_pitch_deg=-26.0)
leg_br = build_moose_leg("Moose_Leg_BR", (0.25, 0.54, -0.16), is_front=False, default_pitch_deg=20.0)


# ==============================================================================
# 4. 骑坐在驼鹿背上的圣诞老人 (Santa Claus Rider)
# ==============================================================================
santa_root = bpy.data.objects.new("Santa_Rider_Group", None)
santa_root.parent = moose_body
santa_root.location = (0.0, 0.05, 0.38)  # 稳稳坐在鞍毯正上方 (世界高度 z ≈ 1.53)
link_exclusively(santa_root, col_moose)

# 4.1 圣诞老人圆润红袍躯干 + 白毛滚边 + 黑皮腰带金方扣
bm_torso = bmesh.new()
bmesh.ops.create_uvsphere(bm_torso, u_segments=28, v_segments=20, radius=1.0)
for v in bm_torso.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 圆肚子上窄下宽，可爱饱满
    taper = 1.0 - 0.22 * z
    v.co = Vector((x * 0.34 * taper, y * 0.31 * taper - 0.02 * (1.0 - abs(z)), z * 0.40 + 0.32))
create_mesh_obj("Santa_CoatTorso", bm_torso, mat_santa_red, parent=santa_root)

# 大衣下摆蓬松白毛圈 + 领口白毛圈 + 正面竖白毛条
bpy.ops.mesh.primitive_torus_add(major_radius=0.34, minor_radius=0.075, major_segments=28, minor_segments=14)
coat_hem = bpy.context.active_object
coat_hem.name = "Santa_CoatFurHem"
coat_hem.parent = santa_root
coat_hem.location = (0.0, -0.01, 0.06)
coat_hem.scale = (1.02, 0.95, 0.85)
assign_mat(coat_hem, mat_white_trim)
smooth_mesh(coat_hem)
link_exclusively(coat_hem, col_moose)

bpy.ops.mesh.primitive_torus_add(major_radius=0.295, minor_radius=0.048, major_segments=28, minor_segments=12)
belt = bpy.context.active_object
belt.name = "Santa_BlackBelt"
belt.parent = santa_root
belt.location = (0.0, -0.02, 0.28)
belt.scale = (1.06, 0.98, 0.90)
assign_mat(belt, mat_black_boot)
smooth_mesh(belt)
link_exclusively(belt, col_moose)

bpy.ops.mesh.primitive_cube_add(size=1.0)
buckle = bpy.context.active_object
buckle.name = "Santa_GoldBuckle"
buckle.parent = santa_root
buckle.location = (0.0, -0.325, 0.28)
buckle.scale = (0.13, 0.04, 0.11)
assign_mat(buckle, mat_gold)
link_exclusively(buckle, col_moose)

# 4.2 骑跨在驼鹿身体两侧的双腿与黑皮长靴
for side in (-1.0, 1.0):
    bm_sleg = bmesh.new()
    # 大腿外跨向前下伸
    c1 = bmesh.ops.create_cone(bm_sleg, cap_ends=True, cap_tris=False, segments=16, radius1=0.095, radius2=0.115, depth=0.38)
    for v in c1["verts"]:
        v.co = Euler((math.radians(-35), side * math.radians(-38), 0), "XYZ").to_matrix() @ v.co + Vector((side * 0.30, -0.10, -0.06))
    create_mesh_obj(f"Santa_Leg_{'L' if side < 0 else 'R'}", bm_sleg, mat_santa_red, parent=santa_root)

    # 靴口白毛圈 + 黑皮靴
    bpy.ops.mesh.primitive_torus_add(major_radius=0.088, minor_radius=0.032, major_segments=18, minor_segments=10)
    cuff = bpy.context.active_object
    cuff.name = f"Santa_BootCuff_{'L' if side < 0 else 'R'}"
    cuff.parent = santa_root
    cuff.location = (side * 0.42, -0.20, -0.21)
    cuff.rotation_euler = (math.radians(20), side * math.radians(18), 0)
    assign_mat(cuff, mat_white_trim)
    smooth_mesh(cuff)
    link_exclusively(cuff, col_moose)

    bm_boot = bmesh.new()
    b_cyl = bmesh.ops.create_cone(bm_boot, cap_ends=True, cap_tris=False, segments=16, radius1=0.082, radius2=0.078, depth=0.22)
    for v in b_cyl["verts"]:
        v.co += Vector((0, 0, -0.10))
    b_toe = bmesh.ops.create_uvsphere(bm_boot, u_segments=14, v_segments=10, radius=0.085)
    for v in b_toe["verts"]:
        v.co = Vector((v.co.x * 0.95, v.co.y * 1.45 - 0.06, v.co.z * 0.72 - 0.19))
    create_mesh_obj(
        f"Santa_Boot_{'L' if side < 0 else 'R'}",
        bm_boot,
        mat_black_boot,
        parent=santa_root,
        loc=(side * 0.44, -0.22, -0.22),
        rot=(math.radians(12), side * math.radians(10), 0),
    )

# 4.3 圣诞老人慈祥圆脸、红鼻头、金丝眼镜、蓬松大白胡须与垂尾圣诞帽
santa_head = bpy.data.objects.new("Santa_Head_Pivot", None)
santa_head.parent = santa_root
santa_head.location = (0.0, -0.02, 0.76)
link_exclusively(santa_head, col_moose)

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=18, radius=0.215)
face = bpy.context.active_object
face.name = "Santa_Face"
face.parent = santa_head
face.location = (0, 0, 0.08)
assign_mat(face, mat_skin)
smooth_mesh(face)
link_exclusively(face, col_moose)

# 红扑扑圆鼻头与双颊 + 乌亮笑眼 + 金丝圆框眼镜
bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.048)
snose = bpy.context.active_object
snose.name = "Santa_RedNose"
snose.parent = santa_head
snose.location = (0.0, -0.215, 0.075)
assign_mat(snose, mat_rosy)
smooth_mesh(snose)
link_exclusively(snose, col_moose)

for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.024)
    seye = bpy.context.active_object
    seye.name = f"Santa_Eye_{'L' if side < 0 else 'R'}"
    seye.parent = santa_head
    seye.location = (side * 0.072, -0.195, 0.125)
    assign_mat(seye, mat_eye)
    smooth_mesh(seye)
    link_exclusively(seye, col_moose)

    # 金丝眼镜圆框
    bpy.ops.mesh.primitive_torus_add(major_radius=0.042, minor_radius=0.006, major_segments=20, minor_segments=8)
    glass = bpy.context.active_object
    glass.name = f"Santa_Glasses_{'L' if side < 0 else 'R'}"
    glass.parent = santa_head
    glass.location = (side * 0.072, -0.21, 0.122)
    glass.rotation_euler = (math.radians(90), 0, 0)
    assign_mat(glass, mat_gold)
    smooth_mesh(glass)
    link_exclusively(glass, col_moose)

# 浓密八字胡 + 云朵般蓬松层叠大白胡须
bm_beard = bmesh.new()
beard_puffs = [
    # 主胡须云团
    (0.0, -0.17, -0.04, 0.16, (1.15, 0.85, 1.15)),
    (-0.11, -0.14, 0.00, 0.125, (1.0, 0.85, 1.0)),
    (0.11, -0.14, 0.00, 0.125, (1.0, 0.85, 1.0)),
    (-0.07, -0.16, -0.13, 0.115, (1.0, 0.8, 1.1)),
    (0.07, -0.16, -0.13, 0.115, (1.0, 0.8, 1.1)),
    (0.0, -0.18, -0.20, 0.105, (0.95, 0.8, 1.1)),
    # 翘八字上唇胡
    (-0.065, -0.215, 0.035, 0.055, (1.45, 0.75, 0.72)),
    (0.065, -0.215, 0.035, 0.055, (1.45, 0.75, 0.72)),
    # 鬓角与后发白绒
    (-0.17, -0.03, 0.06, 0.09, (0.8, 1.1, 1.1)),
    (0.17, -0.03, 0.06, 0.09, (0.8, 1.1, 1.1)),
]
for bx, by, bz, brad, bscl in beard_puffs:
    sp = bmesh.ops.create_uvsphere(bm_beard, u_segments=16, v_segments=12, radius=brad)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * bscl[0] + bx, v.co.y * bscl[1] + by, v.co.z * bscl[2] + bz))
create_mesh_obj("Santa_FluffyBeard", bm_beard, mat_white_trim, parent=santa_head)

# 经典垂尾圣诞帽 (白绒帽圈 + 向后弯垂锥帽 + 大白绒球)
bpy.ops.mesh.primitive_torus_add(major_radius=0.205, minor_radius=0.058, major_segments=28, minor_segments=14)
hat_brim = bpy.context.active_object
hat_brim.name = "Santa_HatBrim"
hat_brim.parent = santa_head
hat_brim.location = (0.0, 0.01, 0.21)
hat_brim.rotation_euler = (math.radians(-12), 0, 0)
assign_mat(hat_brim, mat_white_trim)
smooth_mesh(hat_brim)
link_exclusively(hat_brim, col_moose)

bm_hat = bmesh.new()
hat_pts = [
    (0.0, 0.01, 0.22, 0.195),
    (0.02, 0.06, 0.35, 0.150),
    (0.05, 0.16, 0.44, 0.105),
    (0.08, 0.29, 0.42, 0.062),
    (0.10, 0.39, 0.31, 0.024),
]
h_rings = []
h_segs = 20
for idx_h, (hx, hy, hz, hrad) in enumerate(hat_pts):
    ring = []
    for s in range(h_segs):
        ang = (2.0 * math.pi * s) / h_segs
        ring.append(bm_hat.verts.new((hx + hrad * math.cos(ang), hy + hrad * 0.45 * math.sin(ang), hz + hrad * 0.88 * math.sin(ang) if idx_h > 2 else hz)))
    h_rings.append(ring)
# 更稳健地用沿切线法平面生成弯曲圣诞帽管道
bm_hat.clear()
h_rings = []
for idx_h, (hx, hy, hz, hrad) in enumerate(hat_pts):
    p_cur = Vector((hx, hy, hz))
    if idx_h < len(hat_pts) - 1:
        tang = (Vector(hat_pts[idx_h + 1][:3]) - p_cur).normalized()
    else:
        tang = (p_cur - Vector(hat_pts[idx_h - 1][:3])).normalized()
    n1 = tang.cross(Vector((0, 1, 0)) if abs(tang.y) < 0.85 else Vector((1, 0, 0))).normalized()
    n2 = tang.cross(n1).normalized()
    ring = [bm_hat.verts.new(p_cur + (n1 * math.cos(2 * math.pi * s / h_segs) + n2 * math.sin(2 * math.pi * s / h_segs)) * hrad) for s in range(h_segs)]
    h_rings.append(ring)
for i in range(len(h_rings) - 1):
    for s in range(h_segs):
        sn = (s + 1) % h_segs
        bm_hat.faces.new((h_rings[i][s], h_rings[i][sn], h_rings[i + 1][sn], h_rings[i + 1][s]))
c_hb = bm_hat.verts.new(hat_pts[0][:3])
c_ht = bm_hat.verts.new(hat_pts[-1][:3])
for s in range(h_segs):
    sn = (s + 1) % h_segs
    bm_hat.faces.new((h_rings[0][sn], h_rings[0][s], c_hb))
    bm_hat.faces.new((h_rings[-1][s], h_rings[-1][sn], c_ht))
create_mesh_obj("Santa_HatCone", bm_hat, mat_santa_red, parent=santa_head)

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.068)
pom = bpy.context.active_object
pom.name = "Santa_HatPomPom"
pom.parent = santa_head
pom.location = (0.10, 0.41, 0.29)
assign_mat(pom, mat_white_trim)
smooth_mesh(pom)
link_exclusively(pom, col_moose)

# 4.4 左臂牵金色能量缰绳 + 右臂高举挥手致意 (Santa_Arm_Wave)
# 左臂 (伸向前方握缰绳)
bm_arml = bmesh.new()
al_c = bmesh.ops.create_cone(bm_arml, cap_ends=True, cap_tris=False, segments=16, radius1=0.078, radius2=0.095, depth=0.40)
for v in al_c["verts"]:
    v.co = Euler((math.radians(58), math.radians(18), math.radians(-15)), "XYZ").to_matrix() @ v.co + Vector((-0.31, -0.18, 0.48))
create_mesh_obj("Santa_Arm_LeftRein", bm_arml, mat_santa_red, parent=santa_root)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.072)
mit_l = bpy.context.active_object
mit_l.name = "Santa_Mitten_L"
mit_l.parent = santa_root
mit_l.location = (-0.23, -0.37, 0.39)
assign_mat(mit_l, mat_mitten_green)
smooth_mesh(mit_l)
link_exclusively(mit_l, col_moose)

# 金色发光缰绳 (连接驼鹿口鼻两侧与圣诞老人左手)
for r_side in (-1.0, 1.0):
    c_rein = bpy.data.curves.new(f"Golden_Rein_{'L' if r_side < 0 else 'R'}_Curve", type="CURVE")
    c_rein.dimensions = "3D"
    c_rein.bevel_depth = 0.012
    c_rein.bevel_resolution = 3
    sp = c_rein.splines.new("NURBS")
    sp.points.add(3)
    # 挂在 moose_body 局部坐标系下
    pts_rein = [
        (r_side * 0.19, -1.28, 0.62, 1.0),
        (r_side * 0.24, -0.88, 0.56, 1.0),
        (r_side * 0.18, -0.52, 0.64, 1.0),
        (-0.23, -0.32, 0.77, 1.0),
    ]
    for pi, pval in enumerate(pts_rein):
        sp.points[pi].co = pval
    sp.use_endpoint_u = True
    rein_obj = bpy.data.objects.new(f"Moose_GoldenRein_{'L' if r_side < 0 else 'R'}", c_rein)
    assign_mat(rein_obj, mat_gold)
    link_exclusively(rein_obj, col_moose)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rein_obj
    rein_obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    rein_obj.parent = moose_body
    rein_obj.select_set(False)

# 右臂高举热情挥手 (Santa_Arm_Wave —— 原点在右肩关节!)
arm_wave_pivot = bpy.data.objects.new("Santa_Arm_Wave", None)
arm_wave_pivot.parent = santa_root
arm_wave_pivot.location = (0.28, -0.02, 0.58)
link_exclusively(arm_wave_pivot, col_moose)

bm_armr = bmesh.new()
ar_c = bmesh.ops.create_cone(bm_armr, cap_ends=True, cap_tris=False, segments=16, radius1=0.075, radius2=0.095, depth=0.40)
for v in ar_c["verts"]:
    v.co = Euler((math.radians(15), math.radians(-42), 0), "XYZ").to_matrix() @ v.co + Vector((0.14, -0.05, 0.16))
create_mesh_obj("Santa_Arm_RightMesh", bm_armr, mat_santa_red, parent=arm_wave_pivot)

bpy.ops.mesh.primitive_torus_add(major_radius=0.078, minor_radius=0.026, major_segments=16, minor_segments=10)
cuff_r = bpy.context.active_object
cuff_r.name = "Santa_SleeveCuff_R"
cuff_r.parent = arm_wave_pivot
cuff_r.location = (0.26, -0.09, 0.30)
cuff_r.rotation_euler = (math.radians(-15), math.radians(42), 0)
assign_mat(cuff_r, mat_white_trim)
smooth_mesh(cuff_r)
link_exclusively(cuff_r, col_moose)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.072)
mit_r = bpy.context.active_object
mit_r.name = "Santa_Mitten_R"
mit_r.parent = arm_wave_pivot
mit_r.location = (0.31, -0.11, 0.36)
assign_mat(mit_r, mat_mitten_green)
smooth_mesh(mit_r)
link_exclusively(mit_r, col_moose)

# 4.5 圣诞老人身后满载礼物的魔法大布袋 (Santa_GiftSack)
bm_sack = bmesh.new()
bmesh.ops.create_uvsphere(bm_sack, u_segments=22, v_segments=16, radius=1.0)
for v in bm_sack.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    pinch = 0.65 if z > 0.55 else 1.0
    v.co = Vector((x * 0.34 * pinch, y * 0.30 * pinch, z * 0.38))
sack_obj = create_mesh_obj(
    "Santa_GiftSack",
    bm_sack,
    mat_sack,
    parent=santa_root,
    loc=(-0.06, 0.36, 0.36),
    rot=(math.radians(-22), math.radians(-8), 0),
)

# 袋口露出的发光金色小礼盒
bpy.ops.mesh.primitive_cube_add(size=0.18)
sack_gift = bpy.context.active_object
sack_gift.name = "Santa_Sack_GlowingGift"
sack_gift.parent = sack_obj
sack_gift.location = (0.04, 0.02, 0.36)
sack_gift.rotation_euler = (0.3, 0.4, 0.5)
assign_mat(sack_gift, mat_gold)
link_exclusively(sack_gift, col_moose)

# ==============================================================================
# 5. 将圣诞老人与大角驼鹿摆放到圣诞树斜前上方的极光夜空中展示!
# ==============================================================================
root.location = (-2.65, -3.20, 4.35)
root.rotation_euler = (math.radians(10.0), math.radians(-8.0), math.radians(-52.0))
root.scale = (0.92, 0.92, 0.92)

print("SUCCESS: Built Santa Claus riding the Palmate-Antlered Astral Moose!")
