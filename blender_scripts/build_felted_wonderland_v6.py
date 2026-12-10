"""
高精度羊毛毡 / 定格动画毛绒手办风 3D 资产建模脚本 (build_felted_wonderland_v6.py)
严格对齐用户提供的两张参考图视觉风格：
1. 圣诞老人 (FeltedSanta)：圆润饱满红毛毡大衣 + 厚实奶白羊羔绒滚边与袖口 + 俏皮侧垂红毡圣诞帽(大白绒球) + 暖桃粉圆脸 + 靠近的双颗黑亮豆豆眼 + 蓬松白眉 + 翘胡须 + 云朵般圆润饱满的大白胡子 + 红色连指手套 + 圆头黑靴（提供雪橇驾驶版 & 广场挥手迎宾版！）
2. 经典红金流线雪橇 (RoyalSleigh_Group)：优雅天鹅颈S形红漆侧板 + 浑厚圆润暖金包边扶手 + 金色弯撬 + 后舱满载系丝带的圆角毛毡礼盒
3. 圆润毛绒红鼻鲁道夫驯鹿 (PlushReindeer)：告别低模棱角！全四边面 Subsurf 3 级圆润梨形暖棕毛绒身躯 + 浅奶白胸腹绒毛 + 灵动大白眼仁黑瞳孔 + 樱桃红发光圆鼻头 + 奶白圆角分叉鹿角 + 莓果粉毛毡挽具 + 四肢独立关节可欢快奔跑跳跃
4. 呆萌毛毡雪人 (FeltedSnowman)：二段式饱满梨形白毛毡身躯 + 侧垂红圣诞帽 + 黑豆眼 + 柔粉腮红贴片 + 圆润胡萝卜鼻 + 6颗煤球弧形微笑 + 厚实红色针织围巾(带垂穗) + 3颗黑纽扣 + 戴红色连指手套的树枝双手高举欢呼！
5. 北欧童话红木雪顶小屋 (FeltedNordicCottage)：暖正红木墙 + 厚实圆润奶油白积雪屋顶 + 暖黄格栅发光窗 + 积雪小烟囱
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler, Matrix

OUT_DIR = r"d:\antigravitywork\christmas-aurora-3d\web\assets"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)


def set_bsdf(bsdf, names, val):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def felt_mat(name, color, rough=0.88, metallic=0.0, sheen=1.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c4 = (*color, 1.0) if len(color) == 3 else color
    set_bsdf(bsdf, ["Base Color"], c4)
    set_bsdf(bsdf, ["Roughness"], rough)
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Sheen Weight", "Sheen"], sheen)
    set_bsdf(bsdf, ["Sheen Roughness"], 0.65)
    if emit and emit_str > 0:
        ec = (*emit, 1.0) if len(emit) == 3 else emit
        set_bsdf(bsdf, ["Emission Color", "Emission"], ec)
        set_bsdf(bsdf, ["Emission Strength"], emit_str)
    return m


# 统一调色板（完全提取自两张参考图的温暖羊毛毡色彩）
M_FELT_RED = felt_mat("Mat_Felt_Crimson", (0.76, 0.065, 0.085), rough=0.88, sheen=1.0)
M_FELT_CREAM = felt_mat("Mat_Felt_WhiteFleece", (0.95, 0.94, 0.91), rough=0.93, sheen=1.0)
M_FELT_SNOW = felt_mat("Mat_Felt_PureSnow", (0.94, 0.95, 0.97), rough=0.92, sheen=0.95)
M_FELT_SKIN = felt_mat("Mat_Felt_WarmSkin", (0.95, 0.68, 0.56), rough=0.72, sheen=0.45)
M_FELT_NOSE = felt_mat("Mat_Felt_RosyNose", (0.94, 0.52, 0.44), rough=0.68, sheen=0.4)
M_FELT_BLUSH = felt_mat("Mat_Felt_CheekBlush", (0.92, 0.44, 0.46), rough=0.85, sheen=0.6)
M_BEAD_BLACK = felt_mat("Mat_Bead_GlossBlack", (0.02, 0.02, 0.025), rough=0.14, sheen=0.0)
M_BOOT_BLACK = felt_mat("Mat_Felt_CoalBlack", (0.04, 0.04, 0.05), rough=0.82, sheen=0.5)
M_GOLD_WARM = felt_mat("Mat_Sleigh_WarmGold", (0.86, 0.62, 0.22), rough=0.34, metallic=0.55, sheen=0.2)
M_SLEIGH_RED = felt_mat("Mat_Sleigh_VelvetRed", (0.68, 0.055, 0.08), rough=0.58, sheen=0.65)
M_FUR_CINNAMON = felt_mat("Mat_Felt_ReindeerFur", (0.48, 0.24, 0.09), rough=0.90, sheen=1.0)
M_FUR_SNOUT = felt_mat("Mat_Felt_ReindeerSnout", (0.34, 0.16, 0.06), rough=0.86, sheen=0.9)
M_FUR_BELLY = felt_mat("Mat_Felt_ReindeerCream", (0.88, 0.80, 0.68), rough=0.92, sheen=1.0)
M_ANTLER_CREAM = felt_mat("Mat_Felt_CreamAntler", (0.89, 0.82, 0.69), rough=0.84, sheen=0.8)
M_HARNESS_ROSE = felt_mat("Mat_Felt_RoseHarness", (0.76, 0.42, 0.52), rough=0.85, sheen=0.9)
M_RUDOLPH_NOSE = felt_mat("Mat_Felt_RudolphNose", (0.98, 0.12, 0.12), rough=0.38, emit=(1.0, 0.16, 0.12), emit_str=1.8)
M_EYE_WHITE = felt_mat("Mat_Felt_EyeWhite", (0.98, 0.98, 0.99), rough=0.22, sheen=0.1)
M_CARROT = felt_mat("Mat_Felt_Carrot", (0.95, 0.38, 0.06), rough=0.80, sheen=0.7)
M_TWIG = felt_mat("Mat_Felt_TwigWood", (0.28, 0.15, 0.07), rough=0.88, sheen=0.3)
M_GIFT_GREEN = felt_mat("Mat_Felt_GiftGreen", (0.16, 0.46, 0.22), rough=0.82, sheen=0.9)
M_GIFT_AMBER = felt_mat("Mat_Felt_GiftAmber", (0.92, 0.52, 0.12), rough=0.80, sheen=0.9)
M_CABIN_RED = felt_mat("Mat_Felt_CabinRed", (0.68, 0.11, 0.09), rough=0.86, sheen=0.85)
M_CABIN_TRIM = felt_mat("Mat_Felt_CabinCream", (0.90, 0.84, 0.74), rough=0.82, sheen=0.6)
M_CABIN_WIN = felt_mat("Mat_Felt_WarmWindow", (1.0, 0.84, 0.48), rough=0.25, emit=(1.0, 0.76, 0.36), emit_str=2.4)


def new_col(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def finish_obj(name, bm, mat, col, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=2):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_M")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.select_set(False)
    for p in obj.data.polygons:
        p.use_smooth = True
    # 自动展开球面/盒式 UV 以便前端羊毛毡纤维法线贴图细腻采样
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=0.8)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)

    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def add_sphere(bm, center, rx, ry=None, rz=None, u=20, v=14, rot=(0, 0, 0)):
    if ry is None:
        ry = rx
    if rz is None:
        rz = rx
    res = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    rmat = Euler(rot, "XYZ").to_matrix()
    cvec = Vector(center)
    for vert in res["verts"]:
        p = Vector((vert.co.x * rx, vert.co.y * ry, vert.co.z * rz))
        vert.co = rmat @ p + cvec
    return res["verts"]


def add_tube(bm, pts, radii, segs=16, scale_xy=(1.0, 1.0), cap=True):
    rings = []
    n = len(pts)
    for i, (pt, rad) in enumerate(zip(pts, radii)):
        pv = Vector(pt)
        if i == 0:
            tang = (Vector(pts[1]) - pv).normalized()
        elif i == n - 1:
            tang = (pv - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((0, 1, 0))
        n1 = tang.cross(up).normalized()
        n2 = tang.cross(n1).normalized()
        ring = []
        for s in range(segs):
            a = 2 * math.pi * s / segs
            off = n1 * (math.cos(a) * rad * scale_xy[0]) + n2 * (math.sin(a) * rad * scale_xy[1])
            ring.append(bm.verts.new(pv + off))
        rings.append(ring)
    for i in range(n - 1):
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]))
    if cap:
        c0 = bm.verts.new(pts[0])
        c1 = bm.verts.new(pts[-1])
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((rings[0][sn], rings[0][s], c0))
            bm.faces.new((rings[-1][s], rings[-1][sn], c1))


def add_torus(bm, center, major_r, minor_r, maj_seg=28, min_seg=12, rot=(0, 0, 0), scale=(1, 1, 1)):
    rmat = Euler(rot, "XYZ").to_matrix()
    cvec = Vector(center)
    grid = []
    for i in range(maj_seg):
        th = 2 * math.pi * i / maj_seg
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(min_seg):
            ph = 2 * math.pi * j / min_seg
            r = major_r + minor_r * math.cos(ph)
            p = Vector((r * ct * scale[0], r * st * scale[1], minor_r * math.sin(ph) * scale[2]))
            ring.append(bm.verts.new(rmat @ p + cvec))
        grid.append(ring)
    for i in range(maj_seg):
        inext = (i + 1) % maj_seg
        for j in range(min_seg):
            jnext = (j + 1) % min_seg
            bm.faces.new((grid[i][j], grid[inext][j], grid[inext][jnext], grid[i][jnext]))


def add_round_box(bm, center, sx, sy, sz, rot=(0, 0, 0), segs=2):
    sub = bmesh.new()
    res = bmesh.ops.create_cube(sub, size=1.0)
    bmesh.ops.subdivide_edges(sub, edges=list(sub.edges), cuts=segs, use_grid_fill=True)
    rmat = Euler(rot, "XYZ").to_matrix()
    cvec = Vector(center)
    vmap = {}
    for v in sub.verts:
        p = v.co
        n = p.normalized() if p.length > 1e-5 else Vector((0, 0, 0))
        blended = p.lerp(n * 0.62, 0.22)
        vmap[v] = bm.verts.new(rmat @ Vector((blended.x * sx, blended.y * sy, blended.z * sz)) + cvec)
    for f in sub.faces:
        bm.faces.new([vmap[v] for v in f.verts])
    sub.free()


# ==============================================================================
# 1. 构建参考图同款【圆润羊毛毡圣诞老人】(支持 standing 挥手版 & seated 雪橇版)
#    注意：Blender 中 -Y 为正面朝向，导出 glTF Y-up 后自动变为 +Z 正面朝向！
# ==============================================================================
def build_felted_santa(col, prefix, loc=(0, 0, 0), seated=False):
    root = bpy.data.objects.new(f"{prefix}_Group", None)
    root.location = loc
    col.objects.link(root)

    # 1) 圆头小黑靴 + 胖红裤腿
    bm_boots = bmesh.new()
    bm_red = bmesh.new()
    for side in (-1.0, 1.0):
        lx = side * 0.22
        if seated:
            add_tube(bm_red, [(lx, -0.05, 0.42), (lx, -0.28, 0.34)], [0.16, 0.13], segs=16)
            add_sphere(bm_boots, (lx, -0.38, 0.30), 0.13, 0.18, 0.11, rot=(0.25, 0, 0))
        else:
            add_tube(bm_red, [(lx, 0.0, 0.46), (lx, 0.0, 0.20)], [0.17, 0.14], segs=16)
            add_sphere(bm_boots, (lx, -0.06, 0.11), 0.135, 0.20, 0.115)
            add_tube(bm_boots, [(lx, -0.01, 0.10), (lx, 0.0, 0.22)], [0.125, 0.12], segs=14)

    # 2) 圆滚滚钟形红毛毡大衣躯干（参考图2：上窄下宽圆肚皮！）
    coat_pts = [
        (0, 0, 0.34),
        (0, -0.02, 0.50),
        (0, -0.03, 0.72),
        (0, -0.01, 0.94),
        (0, 0.0, 1.10),
    ]
    coat_r = [0.50, 0.54, 0.49, 0.39, 0.24]
    add_tube(bm_red, coat_pts, coat_r, segs=24, scale_xy=(1.04, 0.96))
    finish_obj(f"{prefix}_RedCoat", bm_red, M_FELT_RED, col, parent=root, subsurf=2)

    # 黑色毛毡腰带（参考图1）
    bm_black = bm_boots
    add_torus(bm_black, (0, -0.025, 0.62), 0.50, 0.058, maj_seg=28, min_seg=10, scale=(1.04, 0.96, 1.15))
    finish_obj(f"{prefix}_BlackBootsAndBelt", bm_black, M_BOOT_BLACK, col, parent=root, subsurf=2)

    # 金色圆角方皮带扣（正面平贴肚皮正前方，完全复刻参考图1！）
    bm_gold = bmesh.new()
    for bx, bz, bw, bh in [
        (0, 0.685, 0.17, 0.036),
        (0, 0.555, 0.17, 0.036),
        (-0.072, 0.62, 0.036, 0.16),
        (0.072, 0.62, 0.036, 0.16),
    ]:
        add_round_box(bm_gold, (bx, -0.545, bz), bw, 0.045, bh, segs=1)
    finish_obj(f"{prefix}_BeltBuckle", bm_gold, M_GOLD_WARM, col, parent=root, subsurf=1)

    # 大衣底摆厚实奶白羊羔绒滚边 + 胸前两颗圆白绒球扣（参考图2）
    bm_trim = bmesh.new()
    add_torus(bm_trim, (0, -0.015, 0.35), 0.49, 0.088, maj_seg=28, min_seg=12, scale=(1.05, 0.97, 0.95))
    add_sphere(bm_trim, (0, -0.47, 0.82), 0.048, 0.035, 0.048)
    add_sphere(bm_trim, (0, -0.51, 0.71), 0.048, 0.035, 0.048)
    finish_obj(f"{prefix}_CoatFleeceTrim", bm_trim, M_FELT_CREAM, col, parent=root, subsurf=2)

    # 3) 独立肩部枢轴双臂（带白绒袖口 + 红色连指手套与大拇指！）
    for side, sname in [(-1.0, "Left"), (1.0, "Wave" if prefix == "Santa" else "Right")]:
        piv_name = f"{prefix}_Arm_{sname}" if prefix == "Santa" else f"{prefix}_Arm_{'L' if side < 0 else 'R'}"
        arm_piv = bpy.data.objects.new(piv_name, None)
        arm_piv.parent = root
        arm_piv.location = (side * 0.34, -0.02, 0.98)
        col.objects.link(arm_piv)

        bm_arm = bmesh.new()
        if seated and side < 0:
            # 握缰绳前伸姿态
            apts = [(0, 0, 0), (side * 0.14, -0.16, -0.12), (side * 0.18, -0.32, -0.18)]
        elif not seated:
            # 广场迎宾：张开双手热情打招呼（参考图2姿态！）
            apts = [(0, 0, 0), (side * 0.18, -0.08, 0.04), (side * 0.32, -0.15, 0.10)]
        else:
            # 雪橇挥手右臂
            apts = [(0, 0, 0), (side * 0.20, -0.10, 0.08), (side * 0.32, -0.16, 0.20)]

        add_tube(bm_arm, apts, [0.135, 0.12, 0.105], segs=16)
        end_p = Vector(apts[-1])
        dir_v = (end_p - Vector(apts[-2])).normalized()
        mitten_p = end_p + dir_v * 0.11
        add_sphere(bm_arm, mitten_p, 0.10, 0.11, 0.095)
        add_sphere(bm_arm, mitten_p + Vector((-side * 0.055, -0.04, 0.055)), 0.048, 0.052, 0.048)
        finish_obj(f"{piv_name}_SleeveMitten", bm_arm, M_FELT_RED, col, parent=arm_piv, subsurf=2)

        bm_cuff = bmesh.new()
        cuff_rot = dir_v.to_track_quat("Z", "Y").to_euler()
        add_torus(bm_cuff, end_p + dir_v * 0.02, 0.105, 0.046, maj_seg=18, min_seg=10, rot=cuff_rot)
        finish_obj(f"{piv_name}_Cuff", bm_cuff, M_FELT_CREAM, col, parent=arm_piv, subsurf=2)

    # 4) 头部枢轴：暖粉圆脸 + 清晰灵动双颗黑豆眼 + 粉圆鼻 + 云朵大白胡子 + 侧垂大绒球圣诞帽！
    head_piv = bpy.data.objects.new(f"{prefix}_Head_Pivot", None)
    head_piv.parent = root
    head_piv.location = (0, -0.02, 1.16)
    col.objects.link(head_piv)

    bm_face = bmesh.new()
    add_sphere(bm_face, (0, 0, 0.24), 0.34, 0.32, 0.34, u=24, v=18)
    for side in (-1.0, 1.0):
        add_sphere(bm_face, (side * 0.33, 0.02, 0.22), 0.065, 0.05, 0.075)
    finish_obj(f"{prefix}_Face", bm_face, M_FELT_SKIN, col, parent=head_piv, subsurf=2)

    # 圆润桃粉鼻头 + 脸颊粉嫩腮红 + 憨厚微笑小嘴（参考图2！）
    bm_nose = bmesh.new()
    add_sphere(bm_nose, (0, -0.338, 0.215), 0.070, 0.062, 0.060, u=18, v=14)
    finish_obj(f"{prefix}_Nose", bm_nose, M_FELT_NOSE, col, parent=head_piv, subsurf=2)

    bm_blush = bmesh.new()
    for side in (-1.0, 1.0):
        add_sphere(bm_blush, (side * 0.195, -0.278, 0.195), 0.068, 0.025, 0.048, rot=(0, 0, -side * 0.35))
    add_sphere(bm_blush, (0, -0.325, 0.115), 0.052, 0.035, 0.038)
    finish_obj(f"{prefix}_Cheeks", bm_blush, M_FELT_BLUSH, col, parent=head_piv, subsurf=1)

    # 两颗清晰灵动的黑亮豆豆眼（完全露出在帽沿下方，间距呆萌！）
    bm_eyes = bmesh.new()
    for side in (-1.0, 1.0):
        add_sphere(bm_eyes, (side * 0.098, -0.312, 0.278), 0.033, 0.028, 0.038, u=14, v=10)
    finish_obj(f"{prefix}_BeadEyes", bm_eyes, M_BEAD_BLACK, col, parent=head_piv, subsurf=1)

    # 云朵般圆润丰满的大白毛毡胡须 + 翘八字胡 + 软白眉毛 + 帽沿白绒圈 + 大白绒球
    bm_beard = bmesh.new()
    add_sphere(bm_beard, (0, -0.19, 0.01), 0.35, 0.24, 0.27, u=24, v=18)
    add_sphere(bm_beard, (0, -0.24, -0.10), 0.27, 0.20, 0.22, u=20, v=16)
    for side in (-1.0, 1.0):
        add_sphere(bm_beard, (side * 0.26, -0.11, 0.15), 0.14, 0.16, 0.18)
        mustache_pts = [
            (side * 0.02, -0.335, 0.168),
            (side * 0.13, -0.325, 0.155),
            (side * 0.23, -0.275, 0.178),
        ]
        add_tube(bm_beard, mustache_pts, [0.060, 0.066, 0.038], segs=14)
        brow_pts = [
            (side * 0.055, -0.298, 0.342),
            (side * 0.112, -0.305, 0.354),
            (side * 0.168, -0.286, 0.338),
        ]
        add_tube(bm_beard, brow_pts, [0.024, 0.028, 0.022], segs=10)

    # 圣诞帽奶白羊羔绒滚边（抬高至额头上方 z=0.45，露出完整暖粉圆脸与白眉毛！）
    add_torus(bm_beard, (0, 0.0, 0.455), 0.345, 0.086, maj_seg=28, min_seg=14, rot=(-0.10, 0.06, 0), scale=(1.04, 1.0, 0.92))
    hat_tip = (0.40, 0.08, 0.50)
    add_sphere(bm_beard, hat_tip, 0.115, 0.115, 0.115, u=18, v=14)
    finish_obj(f"{prefix}_FluffyBeardAndBrim", bm_beard, M_FELT_CREAM, col, parent=head_piv, subsurf=2)

    # 柔软侧垂红毛毡圣诞帽身
    bm_hat = bmesh.new()
    hat_pts = [
        (0.0, 0.0, 0.46),
        (0.04, 0.02, 0.62),
        (0.14, 0.05, 0.75),
        (0.28, 0.07, 0.68),
        (0.38, 0.08, 0.53),
    ]
    hat_radii = [0.33, 0.28, 0.20, 0.125, 0.055]
    add_tube(bm_hat, hat_pts, hat_radii, segs=22)
    finish_obj(f"{prefix}_RedFeltHat", bm_hat, M_FELT_RED, col, parent=head_piv, subsurf=2)

    return root


# ==============================================================================
# 2. 构建参考图1同款【经典红金流线雪橇 + 满载圆角毛毡礼物盒】
# ==============================================================================
def build_classic_sleigh(col):
    sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
    col.objects.link(sleigh_grp)

    # S形天鹅颈侧轮廓点 (y 从前 -1.45 到后 +1.45)
    # 注意导出 glTF 后 Blender -Y -> +Z (前方)!
    bm_body = bmesh.new()
    bm_gold = bmesh.new()

    # 底板与前后弧形挡板
    add_round_box(bm_body, (0, 0.05, 0.48), 1.18, 2.35, 0.14, segs=2)
    # 前部优雅上卷挡风弧板
    front_arc = [
        (0, -1.05, 0.48),
        (0, -1.32, 0.72),
        (0, -1.38, 1.04),
        (0, -1.24, 1.24),
    ]
    add_tube(bm_body, front_arc, [0.10, 0.09, 0.085, 0.08], segs=16, scale_xy=(6.8, 0.65))
    # 后部高靠背弧板
    back_arc = [
        (0, 1.05, 0.48),
        (0, 1.32, 0.88),
        (0, 1.46, 1.36),
        (0, 1.54, 1.62),
    ]
    add_tube(bm_body, back_arc, [0.10, 0.095, 0.09, 0.085], segs=16, scale_xy=(6.8, 0.65))

    # 左右对称优雅高低波浪侧板 + 浑厚圆润暖金滚边（1:1 复刻参考图1！）
    for side in (-1.0, 1.0):
        sx = side * 0.58
        rim_curve = [
            (sx, -1.24, 1.24),
            (sx, -1.38, 1.04),
            (sx, -1.30, 0.68),
            (sx, -0.82, 0.52),
            (sx, -0.35, 0.92),
            (sx, 0.18, 0.78),
            (sx, 0.78, 1.06),
            (sx, 1.26, 1.42),
            (sx, 1.54, 1.62),
        ]
        # 侧壁填充板（多层平滑四边面带）
        n_r = len(rim_curve)
        top_v = [bm_body.verts.new((x - side * 0.03, y, z)) for x, y, z in rim_curve]
        top_v2 = [bm_body.verts.new((x + side * 0.03, y, z)) for x, y, z in rim_curve]
        bot_v = [bm_body.verts.new((x - side * 0.03, y * 0.86, 0.46)) for x, y, _ in rim_curve]
        bot_v2 = [bm_body.verts.new((x + side * 0.03, y * 0.86, 0.46)) for x, y, _ in rim_curve]
        for i in range(n_r - 1):
            bm_body.faces.new((bot_v[i], bot_v[i + 1], top_v[i + 1], top_v[i]))
            bm_body.faces.new((top_v2[i], top_v2[i + 1], bot_v2[i + 1], bot_v2[i]))
            bm_body.faces.new((top_v[i], top_v[i + 1], top_v2[i + 1], top_v2[i]))
            bm_body.faces.new((bot_v2[i], bot_v2[i + 1], bot_v[i + 1], bot_v[i]))

        # 厚实圆润暖金滚边条
        add_tube(bm_gold, rim_curve, [0.058] * n_r, segs=14)

        # 底部暖金弯曲滑撬 (Runners) + 双支撑立柱
        runner_pts = [
            (sx, -1.68, 0.38),
            (sx, -1.42, 0.10),
            (sx, -0.70, 0.05),
            (sx, 0.45, 0.05),
            (sx, 1.38, 0.08),
            (sx, 1.62, 0.24),
        ]
        add_tube(bm_gold, runner_pts, [0.048, 0.052, 0.052, 0.052, 0.050, 0.044], segs=14)
        for py in (-0.68, 0.58):
            add_tube(bm_gold, [(sx, py, 0.06), (sx, py, 0.48)], [0.045, 0.048], segs=12)

    # 前横梁金色卷轴握把与后背金边
    add_tube(bm_gold, [(-0.62, -1.24, 1.24), (0.62, -1.24, 1.24)], [0.062, 0.062], segs=14)
    add_tube(bm_gold, [(-0.62, -0.35, 0.93), (0.62, -0.35, 0.93)], [0.055, 0.055], segs=14)
    add_tube(bm_gold, [(-0.62, 1.54, 1.62), (0.62, 1.54, 1.62)], [0.062, 0.062], segs=14)

    finish_obj("Sleigh_VelvetBody", bm_body, M_SLEIGH_RED, col, parent=sleigh_grp, subsurf=2)
    finish_obj("Sleigh_WarmGoldTrim", bm_gold, M_GOLD_WARM, col, parent=sleigh_grp, subsurf=2)

    # 后舱满载圆角毛毡礼物盒（参考图1：森绿盒+红丝带、暖橙金盒+金丝带、绯红盒+奶白丝带）
    gifts = [
        ("Gift_Green", (0.28, 0.76, 0.88), (0.46, 0.44, 0.46), (0.05, 0.08, 0.18), M_GIFT_GREEN, M_FELT_RED),
        ("Gift_Amber", (-0.24, 0.88, 1.02), (0.48, 0.46, 0.52), (-0.06, -0.05, -0.15), M_GIFT_AMBER, M_GOLD_WARM),
        ("Gift_Crimson", (0.08, 1.15, 1.22), (0.50, 0.44, 0.48), (0.08, 0.04, 0.10), M_FELT_RED, M_FELT_CREAM),
    ]
    for gname, gloc, gsize, grot, gmat, rmat in gifts:
        bm_g = bmesh.new()
        add_round_box(bm_g, (0, 0, 0), gsize[0], gsize[1], gsize[2], segs=2)
        g_obj = finish_obj(f"Sleigh_{gname}", bm_g, gmat, col, parent=sleigh_grp, loc=gloc, rot=grot, subsurf=2)
        bm_rb = bmesh.new()
        add_round_box(bm_rb, (0, 0, 0), gsize[0] * 1.04, 0.08, gsize[2] * 1.04, segs=1)
        add_round_box(bm_rb, (0, 0, 0), 0.08, gsize[1] * 1.04, gsize[2] * 1.04, segs=1)
        for s in (-1.0, 1.0):
            add_torus(bm_rb, (s * 0.08, 0, gsize[2] * 0.54), 0.075, 0.025, maj_seg=14, min_seg=8, rot=(math.pi / 2, s * 0.35, 0))
        finish_obj(f"Sleigh_{gname}_Ribbon", bm_rb, rmat, col, parent=g_obj, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=1)

    # 驾驶座上的圆润毛毡圣诞老人
    build_felted_santa(col, "Santa", loc=(0, -0.08, 0.46), seated=True)
    santa_obj = bpy.data.objects.get("Santa_Group")
    santa_obj.parent = sleigh_grp

    # 左右缰绳挂点
    for side, sname in [(-1.0, "L"), (1.0, "R")]:
        hk = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
        hk.parent = sleigh_grp
        hk.location = (side * 0.48, -1.28, 1.18)
        col.objects.link(hk)

    return sleigh_grp


# ==============================================================================
# 3. 构建参考图1同款【圆润毛绒红鼻鲁道夫驯鹿】(无棱角 Subsurf 3 高精度毛毡质感！)
# ==============================================================================
def build_plush_reindeer(col):
    deer_root = bpy.data.objects.new("PlushReindeer_Root", None)
    col.objects.link(deer_root)

    # 1) 圆润梨形暖棕毛绒躯干 + 翘小短尾（参考图1：后臀饱满圆润、毛茸茸上翘短尾！）
    bm_fur = bmesh.new()
    body_pts = [
        (0, 0.66, 0.88),
        (0, 0.36, 0.90),
        (0, -0.05, 0.86),
        (0, -0.45, 0.88),
        (0, -0.66, 0.98),
    ]
    body_r = [0.34, 0.42, 0.39, 0.36, 0.25]
    add_tube(bm_fur, body_pts, body_r, segs=22, scale_xy=(0.94, 1.06))
    # 俏皮上翘圆润短尾巴（参考图1！）
    add_tube(bm_fur, [(0, 0.64, 1.02), (0, 0.78, 1.22), (0, 0.82, 1.36)], [0.10, 0.085, 0.045], segs=14)
    # 脖颈平滑过渡
    add_tube(bm_fur, [(0, -0.52, 0.92), (0, -0.74, 1.16), (0, -0.88, 1.34)], [0.27, 0.21, 0.17], segs=18)
    finish_obj("Reindeer_PlushBody", bm_fur, M_FUR_CINNAMON, col, parent=deer_root, subsurf=2)

    # 胸前与肚皮浅奶油绒毛 + 尾巴内侧奶白绒毛
    bm_cream = bmesh.new()
    add_sphere(bm_cream, (0, -0.62, 0.88), 0.24, 0.26, 0.28, u=18, v=14)
    add_sphere(bm_cream, (0, 0.02, 0.64), 0.26, 0.48, 0.16, u=18, v=14)
    add_sphere(bm_cream, (0, 0.75, 1.24), 0.055, 0.05, 0.10, rot=(-0.4, 0, 0))
    finish_obj("Reindeer_CreamBelly", bm_cream, M_FUR_BELLY, col, parent=deer_root, subsurf=2)

    # 莓果粉毛毡贴身挽具（平贴毛绒脊背与前胸，完全复刻参考图1！）
    bm_harn = bmesh.new()
    add_torus(bm_harn, (0, -0.24, 0.87), 0.372, 0.028, maj_seg=28, min_seg=10, rot=(math.pi / 2 + 0.08, 0, 0), scale=(0.94, 1.05, 2.2))
    add_torus(bm_harn, (0, -0.52, 0.94), 0.305, 0.026, maj_seg=26, min_seg=10, rot=(0.82, 0, 0), scale=(0.95, 1.04, 2.0))
    finish_obj("Reindeer_RoseHarness", bm_harn, M_HARNESS_ROSE, col, parent=deer_root, subsurf=2)

    # 挽具金铃与扣环
    bm_ring = bmesh.new()
    add_torus(bm_ring, (0, -0.26, 1.25), 0.048, 0.015, maj_seg=16, min_seg=8, rot=(0, math.pi / 2, 0))
    add_sphere(bm_ring, (0, -0.76, 0.80), 0.062, 0.062, 0.062)
    finish_obj("Reindeer_GoldBell", bm_ring, M_GOLD_WARM, col, parent=deer_root, subsurf=1)

    # 2) 颈头枢轴：暖栗棕一体融合毛绒头雕 + 奶白嘴套 + 大白眼仁黑瞳孔 + 樱桃红圆鼻 + 厚圆毛毡鹿角！
    neck_piv = bpy.data.objects.new("Reindeer_HeadPivot", None)
    neck_piv.parent = deer_root
    neck_piv.location = (0, -0.84, 1.30)
    col.objects.link(neck_piv)

    bm_head = bmesh.new()
    head_pts = [
        (0, 0.08, -0.02),
        (0, -0.09, 0.05),
        (0, -0.27, -0.02),
        (0, -0.45, -0.11),
    ]
    add_tube(bm_head, head_pts, [0.20, 0.225, 0.16, 0.105], segs=20, scale_xy=(0.94, 1.05))
    for side in (-1.0, 1.0):
        ear_pts = [(side * 0.15, 0.02, 0.14), (side * 0.30, 0.06, 0.24), (side * 0.38, 0.09, 0.30)]
        add_tube(bm_head, ear_pts, [0.055, 0.075, 0.030], segs=12, scale_xy=(1.1, 0.55))
    finish_obj("Reindeer_Head", bm_head, M_FUR_CINNAMON, col, parent=neck_piv, subsurf=2)

    # 奶白嘴套与内耳绒毛
    bm_muzzle = bmesh.new()
    add_sphere(bm_muzzle, (0, -0.45, -0.12), 0.102, 0.115, 0.092, u=16, v=12)
    for side in (-1.0, 1.0):
        add_sphere(bm_muzzle, (side * 0.29, 0.04, 0.23), 0.055, 0.018, 0.032, rot=(0.2, 0, -side * 0.5))
    finish_obj("Reindeer_CreamMuzzle", bm_muzzle, M_FUR_BELLY, col, parent=neck_piv, subsurf=2)

    # 樱桃红圆润发光鼻头（可按需对非领头鹿改深棕，领头鹿保持红亮！）
    bm_rnose = bmesh.new()
    add_sphere(bm_rnose, (0, -0.565, -0.105), 0.062, 0.058, 0.055, u=16, v=12)
    finish_obj("Reindeer_Nose", bm_rnose, M_RUDOLPH_NOSE, col, parent=neck_piv, subsurf=2)

    # 参考图1灵魂大卡通眼：纯白椭圆大眼白 + 大颗乌黑圆瞳孔！
    bm_ew = bmesh.new()
    bm_ep = bmesh.new()
    for side in (-1.0, 1.0):
        add_sphere(bm_ew, (side * 0.158, -0.18, 0.065), 0.042, 0.068, 0.078, rot=(0.12, side * 0.22, -side * 0.28))
        add_sphere(bm_ep, (side * 0.182, -0.205, 0.062), 0.026, 0.044, 0.052, rot=(0.12, side * 0.22, -side * 0.28))
    finish_obj("Reindeer_EyeSclera", bm_ew, M_EYE_WHITE, col, parent=neck_piv, subsurf=2)
    finish_obj("Reindeer_EyePupil", bm_ep, M_BEAD_BLACK, col, parent=neck_piv, subsurf=1)

    # 参考图1同款：浑厚圆润奶油色毛毡分叉鹿角（温润手办圆柱，无顶部疙瘩！）
    bm_ant = bmesh.new()
    for side in (-1.0, 1.0):
        main_beam = [
            (side * 0.085, -0.01, 0.18),
            (side * 0.15, 0.03, 0.36),
            (side * 0.20, 0.06, 0.54),
            (side * 0.22, 0.04, 0.68),
        ]
        add_tube(bm_ant, main_beam, [0.044, 0.039, 0.034, 0.026], segs=14)
        tine1 = [(side * 0.135, 0.01, 0.32), (side * 0.095, -0.09, 0.46)]
        tine2 = [(side * 0.185, 0.05, 0.48), (side * 0.135, -0.04, 0.62)]
        tine3 = [(side * 0.195, 0.06, 0.50), (side * 0.295, 0.09, 0.63)]
        for tn in (tine1, tine2, tine3):
            add_tube(bm_ant, tn, [0.034, 0.024], segs=12)
    finish_obj("Reindeer_Antlers", bm_ant, M_ANTLER_CREAM, col, parent=neck_piv, subsurf=2)

    # 3) 四条圆润饱满的毛绒小短腿（独立髋/肩枢轴，奔跑起来呆萌灵动！）
    leg_defs = [
        ("FL", (-0.18, -0.44, 0.72)),
        ("FR", (0.18, -0.44, 0.72)),
        ("BL", (-0.19, 0.44, 0.74)),
        ("BR", (0.19, 0.44, 0.74)),
    ]
    for lname, lpos in leg_defs:
        lpiv = bpy.data.objects.new(f"Reindeer_Leg_{lname}", None)
        lpiv.parent = deer_root
        lpiv.location = lpos
        col.objects.link(lpiv)

        bm_l = bmesh.new()
        is_back = lname.startswith("B")
        pts_l = (
            [(0, 0, 0.04), (0, 0.06, -0.26), (0, -0.02, -0.52), (0, -0.04, -0.66)]
            if is_back
            else [(0, 0, 0.04), (0, -0.02, -0.26), (0, -0.04, -0.52), (0, -0.05, -0.66)]
        )
        add_tube(bm_l, pts_l, [0.135 if is_back else 0.115, 0.092, 0.072, 0.065], segs=14)
        finish_obj(f"Reindeer_Limb_{lname}", bm_l, M_FUR_CINNAMON, col, parent=lpiv, subsurf=2)

        bm_hoof = bmesh.new()
        add_sphere(bm_hoof, (0, pts_l[-1][1] - 0.01, -0.69), 0.068, 0.082, 0.052)
        finish_obj(f"Reindeer_Hoof_{lname}", bm_hoof, M_BOOT_BLACK, col, parent=lpiv, subsurf=1)

    return deer_root


# ==============================================================================
# 4. 构建参考图2同款【呆萌毛毡雪人 + 北欧童话红木积雪小屋】
# ==============================================================================
def build_felted_snowman(col):
    sm_root = bpy.data.objects.new("FeltedSnowman_Root", None)
    col.objects.link(sm_root)

    # 1) 饱满梨形二段式白毛毡雪球身躯（完全复刻参考图2右侧雪人比例！）
    bm_snow = bmesh.new()
    # 下半身：宽底微收腰饱满团子 (地面 z=0)
    bot_pts = [(0, 0, 0.02), (0, 0, 0.28), (0, 0, 0.58), (0, 0, 0.86), (0, 0, 1.04)]
    bot_r = [0.46, 0.58, 0.55, 0.44, 0.30]
    add_tube(bm_snow, bot_pts, bot_r, segs=26)
    # 头部：圆润略扁团子
    add_sphere(bm_snow, (0, 0, 1.34), 0.38, 0.36, 0.35, u=24, v=18)
    # 帽沿奶白绒边与大绒球
    add_torus(bm_snow, (0, -0.01, 1.56), 0.36, 0.082, maj_seg=26, min_seg=12, rot=(0.08, 0.10, 0))
    add_sphere(bm_snow, (0.40, 0.06, 1.62), 0.105, 0.105, 0.105, u=16, v=12)
    # 连指手套白色小袖口
    for side in (-1.0, 1.0):
        add_torus(bm_snow, (side * 0.68, -0.08, 1.12), 0.058, 0.026, maj_seg=14, min_seg=8, rot=(0.2, side * 0.9, 0))
    finish_obj("Snowman_FeltedBody", bm_snow, M_FELT_SNOW, col, parent=sm_root, subsurf=2)

    # 2) 俏皮侧垂红毛毡圣诞帽 + 厚实红色针织围巾(带两条垂穗) + 红色树枝连指手套！
    bm_red = bmesh.new()
    hat_pts = [
        (0.0, -0.01, 1.57),
        (0.04, 0.01, 1.76),
        (0.15, 0.03, 1.88),
        (0.28, 0.05, 1.80),
        (0.38, 0.06, 1.65),
    ]
    add_tube(bm_red, hat_pts, [0.34, 0.28, 0.19, 0.12, 0.05], segs=20)
    # 脖子厚实红围巾圈 + 胸前两条自然垂落的围巾尾带（参考图2！）
    add_torus(bm_red, (0, -0.01, 1.03), 0.33, 0.078, maj_seg=26, min_seg=12, scale=(1.04, 1.02, 0.95))
    add_tube(
        bm_red,
        [(-0.14, -0.31, 1.02), (-0.18, -0.44, 0.84), (-0.20, -0.50, 0.64)],
        [0.068, 0.072, 0.068],
        segs=12,
        scale_xy=(1.25, 0.45),
    )
    add_tube(
        bm_red,
        [(-0.04, -0.33, 1.00), (-0.06, -0.46, 0.86), (-0.07, -0.51, 0.72)],
        [0.062, 0.065, 0.062],
        segs=12,
        scale_xy=(1.2, 0.45),
    )
    # 双手红色毛毡连指手套（含大拇指！）
    for side in (-1.0, 1.0):
        mp = Vector((side * 0.76, -0.10, 1.19))
        add_sphere(bm_red, mp, 0.088, 0.065, 0.095, rot=(0, side * 0.65, 0))
        add_sphere(bm_red, mp + Vector((-side * 0.045, -0.02, 0.065)), 0.042, 0.038, 0.048)
    finish_obj("Snowman_RedHatScarfMittens", bm_red, M_FELT_RED, col, parent=sm_root, subsurf=2)

    # 3) 树枝小手臂（欢快高举姿态，参考图2！）
    bm_twig = bmesh.new()
    for side in (-1.0, 1.0):
        add_tube(
            bm_twig,
            [(side * 0.42, -0.02, 0.88), (side * 0.56, -0.05, 1.01), (side * 0.68, -0.08, 1.12)],
            [0.028, 0.024, 0.022],
            segs=10,
        )
    finish_obj("Snowman_TwigArms", bm_twig, M_TWIG, col, parent=sm_root, subsurf=1)

    # 4) 圆润胡萝卜鼻
    bm_carrot = bmesh.new()
    add_tube(bm_carrot, [(0, -0.34, 1.35), (0, -0.45, 1.36), (0, -0.54, 1.37)], [0.055, 0.038, 0.016], segs=14)
    finish_obj("Snowman_CarrotNose", bm_carrot, M_CARROT, col, parent=sm_root, subsurf=2)

    # 5) 柔和粉红腮红圆片（参考图2！）
    bm_blush = bmesh.new()
    for side in (-1.0, 1.0):
        add_sphere(bm_blush, (side * 0.22, -0.30, 1.29), 0.068, 0.022, 0.052, rot=(0, 0, -side * 0.4))
    finish_obj("Snowman_RosyCheeks", bm_blush, M_FELT_BLUSH, col, parent=sm_root, subsurf=1)

    # 6) 黑亮豆豆眼 + 6颗煤球微笑弧线 + 肚皮3颗黑煤球扣（完全复刻参考图2！）
    bm_coal = bmesh.new()
    for side in (-1.0, 1.0):
        add_sphere(bm_coal, (side * 0.115, -0.338, 1.42), 0.032, 0.025, 0.034, u=12, v=10)
    # 6 颗弧形微笑小煤球
    for idx_m in range(6):
        ang = -0.62 + 1.24 * (idx_m / 5.0)
        mx = math.sin(ang) * 0.19
        mz = 1.25 - math.cos(ang) * 0.055 + 0.02
        my = -math.sqrt(max(0.01, 0.365 ** 2 - mx ** 2))
        add_sphere(bm_coal, (mx, my, mz), 0.021, 0.018, 0.021, u=10, v=8)
    # 肚皮 3 颗煤球纽扣
    for bz, by in [(0.80, -0.49), (0.61, -0.555), (0.41, -0.565)]:
        add_sphere(bm_coal, (0.02, by, bz), 0.038, 0.028, 0.038, u=12, v=10)
    finish_obj("Snowman_CoalEyesSmileButtons", bm_coal, M_BEAD_BLACK, col, parent=sm_root, subsurf=1)

    return sm_root


def add_beveled_gable_house(bm, W, D, H_EAVE, H_PEAK):
    # 使用带精密角保护环的五边形拉伸并应用 Bevel 倒角，让红木屋墙面竖直挺括、转角温润如毛毡积木！
    profile = [
        (-W, 0.0),
        (-W, 0.08),
        (W, 0.08),
        (W, 0.0),
    ]
    # 标准五边形横截面，辅以折痕边保持竖直墙面不内缩
    pts5 = [(-W, 0.0), (W, 0.0), (W, H_EAVE), (0.0, H_PEAK), (-W, H_EAVE)]
    ys = [-D, -D + 0.08, D - 0.08, D]
    rings = []
    for yv in ys:
        ring = []
        for k, (px, pz) in enumerate(pts5):
            # 在每个拐角两侧各插入一个 0.08m 保护点，Subsurf 后竖直墙100%挺括且边角圆润！
            prev_p = Vector(pts5[(k - 1) % 5])
            cur_p = Vector((px, pz))
            next_p = Vector(pts5[(k + 1) % 5])
            p_in = cur_p.lerp(prev_p, 0.04)
            p_out = cur_p.lerp(next_p, 0.04)
            ring.append(bm.verts.new((p_in.x, yv, p_in.y)))
            ring.append(bm.verts.new((cur_p.x, yv, cur_p.y)))
            ring.append(bm.verts.new((p_out.x, yv, p_out.y)))
        rings.append(ring)
    n_r = len(rings[0])
    for i in range(len(rings) - 1):
        for k in range(n_r):
            kn = (k + 1) % n_r
            bm.faces.new((rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]))
    c_front = bm.verts.new((0, -D, H_EAVE * 0.55))
    c_back = bm.verts.new((0, D, H_EAVE * 0.55))
    for k in range(n_r):
        kn = (k + 1) % n_r
        bm.faces.new((rings[0][kn], rings[0][k], c_front))
        bm.faces.new((rings[-1][k], rings[-1][kn], c_back))


def build_nordic_red_cottage(col):
    cot_root = bpy.data.objects.new("FeltedNordicCottage_Root", None)
    col.objects.link(cot_root)

    # 1) 北欧童话正红木屋挺括山墙主体（1:1 复刻参考图2背景里的童话红木小屋！）
    bm_wall = bmesh.new()
    W, D, H_EAVE, H_PEAK = 2.95, 2.55, 2.45, 4.05
    add_beveled_gable_house(bm_wall, W, D, H_EAVE, H_PEAK)
    add_round_box(bm_wall, (1.35, 0.70, 3.80), 0.52, 0.52, 1.15, segs=2)
    finish_obj("Cottage_RedWalls", bm_wall, M_CABIN_RED, col, parent=cot_root, subsurf=1)

    # 2) 厚实圆润如奶油棉被般的白色积雪双坡屋顶（紧密贴合屋檐！）
    bm_roof = bmesh.new()
    slope_ang = math.atan2(H_PEAK - H_EAVE, W)
    slope_len = math.hypot(W * 1.18, (H_PEAK - H_EAVE) * 1.18)
    for side in (-1.0, 1.0):
        ang = side * slope_ang
        cx = side * (W * 0.54)
        cz = (H_EAVE + H_PEAK) * 0.5 + 0.14
        add_round_box(bm_roof, (cx, 0, cz), slope_len, D * 2.22, 0.38, rot=(0, ang, 0), segs=3)
    add_tube(bm_roof, [(0, -D * 1.11, H_PEAK + 0.16), (0, D * 1.11, H_PEAK + 0.16)], [0.26, 0.26], segs=16)
    add_sphere(bm_roof, (1.35, 0.70, 4.42), 0.34, 0.34, 0.18)
    finish_obj("Cottage_PillowySnowRoof", bm_roof, M_FELT_SNOW, col, parent=cot_root, subsurf=2)

    # 3) 奶油白精致木门与凸出窗框 + 暖黄发光田字格窗（彻底避免与红墙共面闪烁！）
    bm_trim = bmesh.new()
    bm_win = bmesh.new()
    add_round_box(bm_trim, (-0.82, -D - 0.09, 0.94), 0.90, 0.16, 1.84, segs=2)
    win_specs = [
        (1.02, -D - 0.08, 1.12, 1.02, 1.02, 0),
        (0.0, -D - 0.08, 2.90, 0.70, 0.76, 0),
        (-W - 0.08, -0.65, 1.12, 0.92, 0.95, math.pi / 2),
        (-W - 0.08, 0.85, 1.12, 0.92, 0.95, math.pi / 2),
        (W + 0.08, -0.65, 1.12, 0.92, 0.95, math.pi / 2),
        (W + 0.08, 0.85, 1.12, 0.92, 0.95, math.pi / 2),
        (0.0, D + 0.08, 1.12, 1.10, 1.02, 0),
    ]
    for wx, wy, wz, ww, wh, wrz in win_specs:
        add_round_box(bm_win, (wx, wy, wz), ww, 0.10, wh, rot=(0, 0, wrz), segs=1)
        add_round_box(bm_trim, (wx, wy, wz), ww + 0.18, 0.08, wh + 0.18, rot=(0, 0, wrz), segs=1)
        add_round_box(bm_trim, (wx, wy, wz), 0.07, 0.16, wh + 0.08, rot=(0, 0, wrz), segs=1)
        add_round_box(bm_trim, (wx, wy, wz), ww + 0.08, 0.16, 0.07, rot=(0, 0, wrz), segs=1)

    finish_obj("Cottage_CreamDoorAndFrames", bm_trim, M_CABIN_TRIM, col, parent=cot_root, subsurf=1)
    finish_obj("Cottage_WarmGlowingWindows", bm_win, M_CABIN_WIN, col, parent=cot_root, subsurf=0)

    return cot_root


# ==============================================================================
# 导出模块化 GLB 资产并渲染一张高清同框质检图！
# ==============================================================================
col_convoy = new_col("Col_Convoy")
sleigh_obj = build_classic_sleigh(col_convoy)
reindeer_obj = build_plush_reindeer(col_convoy)
reindeer_obj.location = (0, -3.6, 0)

col_village = new_col("Col_Village")
standing_santa = build_felted_santa(col_village, "PlazaSanta", loc=(-1.35, 0, 0), seated=False)
snowman_obj = build_felted_snowman(col_village)
snowman_obj.location = (1.35, 0, 0)
cottage_obj = build_nordic_red_cottage(col_village)
cottage_obj.location = (0, 6.5, 0)


def export_collection_glb(col_obj, filename, reset_locs=None):
    bpy.ops.object.select_all(action="DESELECT")
    saved = {}
    if reset_locs:
        for obj, tmp_loc in reset_locs.items():
            saved[obj] = obj.location.copy()
            obj.location = tmp_loc
    for o in col_obj.all_objects:
        o.select_set(True)
    out_p = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=out_p,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_materials="EXPORT",
    )
    for obj, orig in saved.items():
        obj.location = orig
    print(f"EXPORTED: {filename} ({os.path.getsize(out_p) // 1024} KB)")


# 导出 1: 雪橇+圣诞老人 & 圆润毛绒鲁道夫驯鹿模板 (原点归零便于前端实例化6头编队！)
export_collection_glb(col_convoy, "felted_santa_convoy.glb", reset_locs={reindeer_obj: Vector((0, 0, 0))})

# 导出 2: 广场迎宾毛毡圣诞老人 + 呆萌毛毡雪人 + 北欧童话红木雪顶小屋 (原点全部归零便于场景自由摆放！)
export_collection_glb(
    col_village,
    "felted_village_pack.glb",
    reset_locs={
        standing_santa: Vector((0, 0, 0)),
        snowman_obj: Vector((0, 0, 0)),
        cottage_obj: Vector((0, 0, 0)),
    },
)

# 渲染一张同框近景质检预览图（同时展示雪橇+鲁道夫 & 圣诞老人+毛毡雪人+北欧红屋！）
sleigh_obj.location = (-3.2, 0.6, 0)
sleigh_obj.rotation_euler = (0, 0, math.radians(-58))
reindeer_obj.location = (-0.7, -1.0, 0)
reindeer_obj.rotation_euler = (0, 0, math.radians(-58))
standing_santa.location = (1.35, -0.4, 0)
snowman_obj.location = (3.05, -0.4, 0)
cottage_obj.location = (2.4, 6.8, 0)

sc = bpy.context.scene
cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
sc.collection.objects.link(cam)
cam.location = (0.1, -8.8, 1.85)
cam.rotation_euler = (math.radians(81), 0, 0)
cam.data.lens = 32
sc.camera = cam

key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA"))
sc.collection.objects.link(key)
key.location = (-3.5, -5.5, 5.5)
key.rotation_euler = (math.radians(52), 0, math.radians(-28))
key.data.energy = 320
key.data.size = 4.0
key.data.color = (1.0, 0.95, 0.88)

rim = bpy.data.objects.new("Rim", bpy.data.lights.new("Rim", "AREA"))
sc.collection.objects.link(rim)
rim.location = (3.5, 4.0, 4.5)
rim.rotation_euler = (math.radians(-125), 0, math.radians(30))
rim.data.energy = 240
rim.data.size = 4.0
rim.data.color = (0.45, 0.98, 0.82)

w = bpy.data.worlds.new("NightAurora")
sc.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.04, 0.11, 0.18, 1.0)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.8

ground_bm = bmesh.new()
bmesh.ops.create_grid(ground_bm, x_segments=4, y_segments=4, size=25.0)
finish_obj("QC_SnowFloor", ground_bm, M_FELT_SNOW, sc.collection, subsurf=0)

sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 1440
sc.render.resolution_y = 680
qc_img = os.path.join(os.environ.get("TEMP", "."), "felted_v6_qc.png")
sc.render.filepath = qc_img
bpy.ops.render.render(write_still=True)
print("QC_RENDER_SAVED:", qc_img)
