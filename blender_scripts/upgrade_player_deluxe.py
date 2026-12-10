"""
手办级精雕重制：专属可操控玩家角色【极光冬日小旅人 (Deluxe Collectible Edition)】
全面升级细节：
1. 2.5 头身潮玩手办比例，柔和婴儿肥脸型 + 大眼睛高光点 + 粉嫩腮红 + 小翘鼻 + 微笑弧线 + 暖栗色立体刘海与鬓发
2. 北欧毛绒护耳雪帽：云朵感蓬松羊羔绒帽圈、两侧垂坠带绒球护耳、自然弯垂针织帽尖 + 极光星芒发光绒球
3. 双层冬日探险服饰：内层束腰暖绒大衣（配焦糖皮腰带、金色方扣、胸前金色雪花扣）+ 外层波浪形极光星蓝小披肩斗篷 + 飘逸红围巾尾带
4. 精致翻盖探险双肩包：深棕包体 + 浅驼翻盖 + 双皮搭扣金环 + 顶部红白条纹卷毯 + 侧面金色小铃铛
5. 铁艺六角北极星提灯：黑铁弯钩手柄、上下六角灯盖、四根灯柱框住内部立体八角发光北极星芯
6. 双色拼接厚底雪地靴，所有可动关节原点 (Player_Body_Pivot / Head / Leg_L/R / Arm_L/R) 精准对齐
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
    bpy.context.scene.collection.objects.link(obj) if not obj.users_collection else None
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


# 清理旧角色集合
if "05_PlayerCharacter" in bpy.data.collections:
    old_c = bpy.data.collections["05_PlayerCharacter"]
    for o in list(old_c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_c)

col_player = get_or_create_collection("05_PlayerCharacter")

# 手办级精细材质调色盘
mat_coat_royal = make_mat("Mat_Player_RoyalBlueCoat", (0.08, 0.36, 0.68), roughness=0.48, coat=0.18)
mat_cape_cyan = make_mat("Mat_Player_AuroraCape", (0.12, 0.58, 0.82), roughness=0.42, coat=0.28)
mat_fleece = make_mat("Mat_Player_CreamFleece", (0.96, 0.95, 0.92), roughness=0.72)
mat_scarf_red = make_mat("Mat_Player_CrimsonScarf", (0.84, 0.09, 0.14), roughness=0.58)
mat_skin = make_mat("Mat_Player_PorcelainSkin", (0.99, 0.78, 0.67), roughness=0.40, coat=0.12)
mat_blush = make_mat("Mat_Player_PeachBlush", (0.96, 0.42, 0.44), roughness=0.45)
mat_hair = make_mat("Mat_Player_ChestnutHair", (0.24, 0.12, 0.06), roughness=0.52, coat=0.2)
mat_eye_dark = make_mat("Mat_Player_GlossyIris", (0.03, 0.04, 0.08), roughness=0.04, coat=0.95)
mat_eye_spark = make_mat("Mat_Player_EyeHighlight", (1.0, 1.0, 1.0), roughness=0.05, emit_color=(1.0, 1.0, 1.0), emit_strength=1.2)
mat_leather_dark = make_mat("Mat_Player_DarkLeather", (0.20, 0.10, 0.05), roughness=0.44, coat=0.25)
mat_leather_tan = make_mat("Mat_Player_TanLeather", (0.52, 0.30, 0.13), roughness=0.48)
mat_gold = make_mat("Mat_Player_WarmGold", (0.98, 0.78, 0.24), roughness=0.18, metallic=0.90, emit_color=(1.0, 0.78, 0.22), emit_strength=0.6)
mat_iron_frame = make_mat("Mat_Player_LanternIron", (0.09, 0.10, 0.13), roughness=0.36, metallic=0.85)
mat_star_core = make_mat("Mat_Player_LanternStar", (1.0, 0.88, 0.40), roughness=0.10, emit_color=(1.0, 0.82, 0.26), emit_strength=6.2)
mat_pom_aurora = make_mat("Mat_Player_AuroraPom", (0.28, 0.98, 0.90), roughness=0.22, emit_color=(0.18, 0.96, 0.86), emit_strength=3.2)


def make_bmesh_obj(name, bm, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), subsurf=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    link_exclusively(o, col_player)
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


# 根节点与身体中心枢轴 (脚底严格落在 z = 0)
player_root = bpy.data.objects.new("Player_Root", None)
link_exclusively(player_root, col_player)

body_pivot = bpy.data.objects.new("Player_Body_Pivot", None)
body_pivot.parent = player_root
body_pivot.location = (0.0, 0.0, 0.44)
link_exclusively(body_pivot, col_player)

# ==============================================================================
# 1. 双层束腰暖绒大衣 + 波浪极光披肩 + 腰带金扣 + 羊羔绒滚边
# ==============================================================================
# 1.1 内层束腰微喇冬日大衣 (带优雅腰线与蓬松裙摆衣褶)
bm_coat = bmesh.new()
u_s, v_s = 36, 12
coat_grid = []
for iv in range(v_s + 1):
    tv = iv / v_s  # 0 = 领口 (z=0.56), 1 = 下摆 (z=0.02)
    z = 0.56 * (1.0 - tv) + 0.02 * tv
    # 在 tv ≈ 0.42 处轻微收腰，往下自然蓬起成可爱的钟形大衣下摆
    waist_pinch = 1.0 - 0.14 * math.exp(-((tv - 0.40) ** 2) / 0.035)
    base_r = (0.15 + 0.185 * (tv ** 0.85)) * waist_pinch
    row = []
    for iu in range(u_s):
        ang = 2 * math.pi * iu / u_s
        pleat = 1.0 + 0.035 * (tv ** 1.5) * math.cos(8 * ang)
        rx = base_r * pleat
        ry = base_r * 0.88 * pleat
        row.append(bm_coat.verts.new((rx * math.cos(ang), ry * math.sin(ang), z)))
    coat_grid.append(row)

top_c = bm_coat.verts.new((0, 0, 0.56))
bot_c = bm_coat.verts.new((0, 0, 0.03))
for iu in range(u_s):
    iun = (iu + 1) % u_s
    bm_coat.faces.new((top_c, coat_grid[0][iu], coat_grid[0][iun]))
    for iv in range(v_s):
        bm_coat.faces.new((coat_grid[iv][iu], coat_grid[iv + 1][iu], coat_grid[iv + 1][iun], coat_grid[iv][iun]))
    bm_coat.faces.new((coat_grid[-1][iu], bot_c, coat_grid[-1][iun]))
make_bmesh_obj("Player_InnerCoat", bm_coat, mat_coat_royal, body_pivot, subsurf=1)

# 1.2 下摆云朵感羊羔绒滚边 + 正面竖向暖白绒门襟 + 金色圆纽扣
bm_trim = bmesh.new()
for k in range(24):
    ang = 2 * math.pi * k / 24.0
    sp = bmesh.ops.create_uvsphere(bm_trim, u_segments=10, v_segments=8, radius=0.058)
    for v in sp["verts"]:
        v.co = Vector((v.co.x * 1.15 + 0.315 * math.cos(ang), v.co.y * 1.05 + 0.278 * math.sin(ang), v.co.z * 0.88 + 0.025))
# 竖门襟白绒条
placket = bmesh.ops.create_cube(bm_trim, size=1.0)
for v in placket["verts"]:
    v.co = Vector((v.co.x * 0.075, v.co.y * 0.04 - 0.22, v.co.z * 0.50 + 0.27))
make_bmesh_obj("Player_FleeceTrim", bm_trim, mat_fleece, body_pivot, subsurf=1)

# 1.3 外层波浪花瓣短披肩斗篷 (Aurora Capelet)
bm_cape = bmesh.new()
cu_s, cv_s = 36, 7
cape_grid = []
for iv in range(cv_s + 1):
    tv = iv / cv_s
    ang_open = 0.0
    r_c = 0.16 + 0.165 * (tv ** 0.78)
    row = []
    for iu in range(cu_s):
        ang = 2 * math.pi * iu / cu_s
        scallop = 0.022 * (tv ** 1.3) * math.cos(10 * ang)
        z = 0.55 - 0.23 * tv + scallop
        row.append(bm_cape.verts.new(((r_c + scallop) * math.cos(ang), (r_c * 0.90 + scallop) * math.sin(ang), z)))
    cape_grid.append(row)
c_top = bm_cape.verts.new((0, 0, 0.55))
c_bot = bm_cape.verts.new((0, 0, 0.33))
for iu in range(cu_s):
    iun = (iu + 1) % cu_s
    bm_cape.faces.new((c_top, cape_grid[0][iu], cape_grid[0][iun]))
    for iv in range(cv_s):
        bm_cape.faces.new((cape_grid[iv][iu], cape_grid[iv + 1][iu], cape_grid[iv + 1][iun], cape_grid[iv][iun]))
    bm_cape.faces.new((cape_grid[-1][iu], c_bot, cape_grid[-1][iun]))
make_bmesh_obj("Player_AuroraCapelet", bm_cape, mat_cape_cyan, body_pivot, subsurf=1)

# 1.4 焦糖皮腰带 + 闪亮金腰扣 + 领口金色星芒胸针
bpy.ops.mesh.primitive_torus_add(major_radius=0.228, minor_radius=0.030, major_segments=28, minor_segments=12)
belt = bpy.context.active_object
belt.name = "Player_LeatherBelt"
belt.scale = (1.03, 0.90, 0.95)
assign_mat(belt, mat_leather_dark)
smooth_mesh(belt)
link_exclusively(belt, col_player)
belt.parent = body_pivot
belt.location = (0, 0, 0.26)

bm_gold_acc = bmesh.new()
bk = bmesh.ops.create_cube(bm_gold_acc, size=1.0)
for v in bk["verts"]:
    v.co = Vector((v.co.x * 0.095, v.co.y * 0.032 - 0.232, v.co.z * 0.082 + 0.26))
# 领口双金扣
for cx_b in (-0.045, 0.045):
    sp_b = bmesh.ops.create_uvsphere(bm_gold_acc, u_segments=12, v_segments=8, radius=0.026)
    for v in sp_b["verts"]:
        v.co += Vector((cx_b, -0.205, 0.48))
make_bmesh_obj("Player_GoldBuckles", bm_gold_acc, mat_gold, body_pivot, subsurf=1)

# ==============================================================================
# 2. 立体针织红围巾 + 背后飘逸双尾带 + 精致翻盖探险双肩包
# ==============================================================================
bm_scarf = bmesh.new()
# 双圈饱满围巾环
for z_off, mr in [(0.545, 0.168), (0.585, 0.158)]:
    for s in range(22):
        ang = 2 * math.pi * s / 22.0
        sp = bmesh.ops.create_uvsphere(bm_scarf, u_segments=10, v_segments=8, radius=0.052)
        for v in sp["verts"]:
            v.co = Vector((v.co.x * 1.15 + mr * math.cos(ang), v.co.y * 1.05 + mr * 0.94 * math.sin(ang), v.co.z * 0.85 + z_off))
# 胸前自然垂落的一截可爱围巾结
add_curved_tube(bm_scarf, [(-0.08, -0.17, 0.53), (-0.11, -0.22, 0.43), (-0.12, -0.23, 0.33)], [0.042, 0.048, 0.045], segs=12)
# 背后微微扬起的飘逸围巾长尾
add_curved_tube(bm_scarf, [(0.08, 0.15, 0.54), (0.13, 0.26, 0.46), (0.16, 0.34, 0.36)], [0.038, 0.044, 0.040], segs=12)
make_bmesh_obj("Player_KnitScarf", bm_scarf, mat_scarf_red, body_pivot, subsurf=1)

# 翻盖皮革双肩包 + 顶部卷毯 + 小铜铃
bm_pack = bmesh.new()
b_main = bmesh.ops.create_cube(bm_pack, size=1.0)
for v in b_main["verts"]:
    taper = 0.88 if v.co.z > 0 else 1.0
    v.co = Vector((v.co.x * 0.25 * taper, v.co.y * 0.145, v.co.z * 0.26))
make_bmesh_obj("Player_BackpackBody", bm_pack, mat_leather_dark, body_pivot, loc=(0.0, 0.24, 0.27), subsurf=2)

bm_flap = bmesh.new()
b_fl = bmesh.ops.create_cube(bm_flap, size=1.0)
for v in b_fl["verts"]:
    v.co = Vector((v.co.x * 0.255, v.co.y * 0.158, v.co.z * 0.095))
# 两条皮搭扣竖带
for sx_s in (-0.075, 0.075):
    st_b = bmesh.ops.create_cube(bm_flap, size=1.0)
    for v in st_b["verts"]:
        v.co = Vector((v.co.x * 0.028 + sx_s, v.co.y * 0.02 + 0.08, v.co.z * 0.18 - 0.06))
make_bmesh_obj("Player_BackpackFlap", bm_flap, mat_leather_tan, body_pivot, loc=(0.0, 0.245, 0.355), subsurf=1)

# 背包顶部的探险红色小睡袋卷 + 侧面金色小铃铛
bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.055, depth=0.27, rotation=(0, math.radians(90), 0))
roll = bpy.context.active_object
roll.name = "Player_Bedroll"
assign_mat(roll, mat_scarf_red)
smooth_mesh(roll)
link_exclusively(roll, col_player)
roll.parent = body_pivot
roll.location = (0.0, 0.23, 0.445)

bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.036)
pbell = bpy.context.active_object
pbell.name = "Player_PackBell"
assign_mat(pbell, mat_gold)
smooth_mesh(pbell)
link_exclusively(pbell, col_player)
pbell.parent = body_pivot
pbell.location = (-0.14, 0.28, 0.25)

# ==============================================================================
# 3. 手办级精致头部：婴儿肥脸型 + 高光大眼睛 + 腮红 + 栗色卷刘海与鬓发 + 护耳毛绒雪帽
# ==============================================================================
head_pivot = bpy.data.objects.new("Player_Head_Pivot", None)
head_pivot.parent = body_pivot
head_pivot.location = (0.0, 0.0, 0.59)
link_exclusively(head_pivot, col_player)

# 3.1 柔和婴儿肥脸颊塑形
bm_head = bmesh.new()
bmesh.ops.create_uvsphere(bm_head, u_segments=28, v_segments=22, radius=0.235)
for v in bm_head.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    # 下半脸颊微微饱满圆润 (Chubby cheeks)
    cheek = 1.0 + 0.09 * math.exp(-((z + 0.06) ** 2) / 0.018)
    v.co = Vector((x * 1.04 * cheek, y * 0.96 * cheek, z * 0.95 + 0.175))
make_bmesh_obj("Player_Face", bm_head, mat_skin, head_pivot, subsurf=1)

# 小巧圆润翘鼻头 + 双颊桃粉腮红
bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.026)
pnose = bpy.context.active_object
pnose.name = "Player_CuteNose"
pnose.scale = (1.05, 0.85, 0.88)
assign_mat(pnose, mat_blush)
smooth_mesh(pnose)
link_exclusively(pnose, col_player)
pnose.parent = head_pivot
pnose.location = (0.0, -0.232, 0.155)

for side in (-1.0, 1.0):
    # 大而有神的椭圆黑亮虹膜
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.038)
    peye = bpy.context.active_object
    peye.name = f"Player_Iris_{'L' if side < 0 else 'R'}"
    peye.scale = (0.88, 0.42, 1.12)
    peye.rotation_euler = (0, 0, side * math.radians(-8))
    assign_mat(peye, mat_eye_dark)
    smooth_mesh(peye)
    link_exclusively(peye, col_player)
    peye.parent = head_pivot
    peye.location = (side * 0.088, -0.215, 0.178)

    # 纯白眼神高光星点 (手办灵魂!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.013)
    hl = bpy.context.active_object
    hl.name = f"Player_EyeSpark_{'L' if side < 0 else 'R'}"
    assign_mat(hl, mat_eye_spark)
    smooth_mesh(hl)
    link_exclusively(hl, col_player)
    hl.parent = head_pivot
    hl.location = (side * 0.098, -0.232, 0.194)

    # 桃粉椭圆腮红贴片
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.036)
    bl = bpy.context.active_object
    bl.name = f"Player_Blush_{'L' if side < 0 else 'R'}"
    bl.scale = (1.15, 0.25, 0.65)
    bl.rotation_euler = (0, 0, side * math.radians(-18))
    assign_mat(bl, mat_blush)
    smooth_mesh(bl)
    link_exclusively(bl, col_player)
    bl.parent = head_pivot
    bl.location = (side * 0.138, -0.198, 0.132)

# 3.2 暖栗色蓬松刘海与两侧卷翘鬓发簇 (从前后左右看都有精致发丝体积!)
bm_hair = bmesh.new()
# 前额三缕斜分微翘刘海
bang_specs = [
    [(-0.09, -0.18, 0.29), (-0.05, -0.235, 0.255), (-0.02, -0.242, 0.218)],
    [(0.01, -0.19, 0.295), (0.04, -0.240, 0.258), (0.06, -0.242, 0.222)],
    [(0.09, -0.17, 0.285), (0.13, -0.218, 0.245), (0.15, -0.215, 0.205)],
    # 两侧垂落鬓角发束
    [(-0.19, -0.08, 0.25), (-0.235, -0.10, 0.17), (-0.225, -0.11, 0.09)],
    [(0.19, -0.08, 0.25), (0.235, -0.10, 0.17), (0.225, -0.11, 0.09)],
    # 后脑勺蓬松发尾簇
    [(-0.12, 0.19, 0.21), (-0.14, 0.235, 0.13), (-0.11, 0.24, 0.07)],
    [(0.0, 0.20, 0.21), (0.0, 0.248, 0.13), (0.0, 0.25, 0.065)],
    [(0.12, 0.19, 0.21), (0.14, 0.235, 0.13), (0.11, 0.24, 0.07)],
]
for bpts in bang_specs:
    add_curved_tube(bm_hair, bpts, [0.052, 0.040, 0.012], segs=10)
make_bmesh_obj("Player_HairLocks", bm_hair, mat_hair, head_pivot, subsurf=1)

# 3.3 云朵绒球厚帽圈 + 护耳垂片 + 弧形垂尾探险冬帽 + 发光极光大帽球
bm_brim = bmesh.new()
for k in range(22):
    ang = 2 * math.pi * k / 22.0
    sp = bmesh.ops.create_uvsphere(bm_brim, u_segments=10, v_segments=8, radius=0.068)
    for v in sp["verts"]:
        v.co = Euler((math.radians(-12), 0, 0), "XYZ").to_matrix() @ Vector((v.co.x * 1.15 + 0.225 * math.cos(ang), v.co.y * 1.15 + 0.215 * math.sin(ang), v.co.z * 0.92)) + Vector((0, 0.015, 0.285))
# 两侧可爱的羊羔绒护耳与小系绳绒球
for side in (-1.0, 1.0):
    ef = bmesh.ops.create_uvsphere(bm_brim, u_segments=12, v_segments=10, radius=0.065)
    for v in ef["verts"]:
        v.co = Vector((v.co.x * 0.55 + side * 0.235, v.co.y * 0.95 - 0.01, v.co.z * 1.35 + 0.19))
    epom = bmesh.ops.create_uvsphere(bm_brim, u_segments=10, v_segments=8, radius=0.036)
    for v in epom["verts"]:
        v.co += Vector((side * 0.235, -0.01, 0.075))
make_bmesh_obj("Player_FluffyHatBrim", bm_brim, mat_fleece, head_pivot, subsurf=1)

bm_hat = bmesh.new()
add_curved_tube(
    bm_hat,
    [
        (0.0, 0.015, 0.29),
        (0.0, 0.04, 0.42),
        (0.02, 0.12, 0.51),
        (0.04, 0.23, 0.50),
        (0.05, 0.31, 0.42),
    ],
    [0.225, 0.185, 0.130, 0.075, 0.028],
    segs=20,
)
make_bmesh_obj("Player_SlouchHat", bm_hat, mat_cape_cyan, head_pivot, subsurf=1)

bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=14, radius=0.076)
hpom = bpy.context.active_object
hpom.name = "Player_GlowingPom"
assign_mat(hpom, mat_pom_aurora)
smooth_mesh(hpom)
link_exclusively(hpom, col_player)
hpom.parent = head_pivot
hpom.location = (0.055, 0.33, 0.40)

# ==============================================================================
# 4. 独立双腿关节与双色拼接厚底雪地靴 (靴底严格齐平 z = 0.0!)
# ==============================================================================
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    leg_piv = bpy.data.objects.new(f"Player_Leg_{sname}", None)
    leg_piv.parent = body_pivot
    leg_piv.location = (side * 0.115, 0.0, 0.0)
    link_exclusively(leg_piv, col_player)

    # 暖白毛绒裤腿
    bm_l = bmesh.new()
    add_curved_tube(bm_l, [(0, 0, 0.02), (0, 0, -0.14), (0, 0, -0.29)], [0.078, 0.072, 0.068], segs=14)
    # 靴口羊羔绒翻边圈
    for k in range(12):
        ang = 2 * math.pi * k / 12.0
        sp = bmesh.ops.create_uvsphere(bm_l, u_segments=8, v_segments=6, radius=0.032)
        for v in sp["verts"]:
            v.co += Vector((0.076 * math.cos(ang), 0.076 * math.sin(ang), -0.285))
    make_bmesh_obj(f"Player_LegTights_{sname}", bm_l, mat_fleece, leg_piv, subsurf=1)

    # 焦糖色圆头雪地靴面 + 深棕防滑厚底 (底面在 -0.44，加上 body_pivot z=0.44 刚好世界 z=0.0!)
    bm_b = bmesh.new()
    b_up = bmesh.ops.create_uvsphere(bm_b, u_segments=16, v_segments=12, radius=0.092)
    for v in b_up["verts"]:
        vz = max(-0.055, v.co.z * 0.85)
        v.co = Vector((v.co.x * 0.90, v.co.y * 1.38 - 0.035, vz - 0.365))
    make_bmesh_obj(f"Player_BootUpper_{sname}", bm_b, mat_leather_tan, leg_piv, subsurf=1)

    bm_sole = bmesh.new()
    s_cyl = bmesh.ops.create_cone(bm_sole, cap_ends=True, cap_tris=False, segments=16, radius1=0.088, radius2=0.086, depth=0.036)
    for v in s_cyl["verts"]:
        v.co = Vector((v.co.x * 0.96, v.co.y * 1.42 - 0.035, v.co.z - 0.422))
    make_bmesh_obj(f"Player_BootSole_{sname}", bm_sole, mat_leather_dark, leg_piv, subsurf=1)

# ==============================================================================
# 5. 独立双臂关节 + 精致铁艺六角北极星提灯 (Player_StarLantern)
# ==============================================================================
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    arm_piv = bpy.data.objects.new(f"Player_Arm_{sname}", None)
    arm_piv.parent = body_pivot
    arm_piv.location = (side * 0.195, 0.0, 0.46)
    link_exclusively(arm_piv, col_player)

    bm_a = bmesh.new()
    add_curved_tube(
        bm_a,
        [(0, 0, 0.0), (side * 0.045, -0.01, -0.13), (side * 0.085, -0.03, -0.25)],
        [0.068, 0.064, 0.058],
        segs=14,
    )
    make_bmesh_obj(f"Player_Sleeve_{sname}", bm_a, mat_coat_royal, arm_piv, subsurf=1)

    # 袖口白绒圈
    bpy.ops.mesh.primitive_torus_add(major_radius=0.058, minor_radius=0.022, major_segments=16, minor_segments=10)
    cuff = bpy.context.active_object
    cuff.name = f"Player_Cuff_{sname}"
    cuff.rotation_euler = (0, side * math.radians(18), 0)
    assign_mat(cuff, mat_fleece)
    smooth_mesh(cuff)
    link_exclusively(cuff, col_player)
    cuff.parent = arm_piv
    cuff.location = (side * 0.085, -0.03, -0.25)

    # 红色连指保暖手套 (带可爱小拇指!)
    bm_mit = bmesh.new()
    ms = bmesh.ops.create_uvsphere(bm_mit, u_segments=14, v_segments=10, radius=0.054)
    for v in ms["verts"]:
        v.co = Vector((v.co.x * 0.92, v.co.y * 1.05, v.co.z * 1.12))
    th = bmesh.ops.create_uvsphere(bm_mit, u_segments=10, v_segments=8, radius=0.024)
    for v in th["verts"]:
        v.co += Vector((-side * 0.038, -0.032, 0.01))
    make_bmesh_obj(f"Player_Mitten_{sname}", bm_mit, mat_scarf_red, arm_piv, loc=(side * 0.098, -0.038, -0.305), subsurf=1)

    # 右手提着精雕铁艺六角北极星提灯
    if sname == "R":
        lantern_Center = Vector((0.115, -0.095, -0.455))
        bm_lf = bmesh.new()
        # 提手圆环
        add_curved_tube(
            bm_lf,
            [(0.10, -0.05, -0.31), (0.115, -0.095, -0.34), (0.115, -0.095, -0.365)],
            [0.010, 0.010, 0.012],
            segs=8,
        )
        # 上六角尖顶帽 + 下六角底座
        top_cap = bmesh.ops.create_cone(bm_lf, cap_ends=True, cap_tris=False, segments=6, radius1=0.098, radius2=0.015, depth=0.068)
        for v in top_cap["verts"]:
            v.co += lantern_Center + Vector((0, 0, 0.082))
        bot_cap = bmesh.ops.create_cone(bm_lf, cap_ends=True, cap_tris=False, segments=6, radius1=0.072, radius2=0.088, depth=0.035)
        for v in bot_cap["verts"]:
            v.co += lantern_Center + Vector((0, 0, -0.082))
        # 6 根纤细铁艺护栏竖柱
        for p_k in range(6):
            pang = 2 * math.pi * p_k / 6.0
            pillar = bmesh.ops.create_cone(bm_lf, cap_ends=False, cap_tris=False, segments=6, radius1=0.008, radius2=0.008, depth=0.14)
            for v in pillar["verts"]:
                v.co += lantern_Center + Vector((0.078 * math.cos(pang), 0.078 * math.sin(pang), 0.0))
        make_bmesh_obj("Player_LanternCage", bm_lf, mat_iron_frame, arm_piv)

        # 灯笼中央悬浮的立体八角发光小北极星核心
        bm_ls = bmesh.new()
        s_ring = []
        for si in range(16):
            sang = 2 * math.pi * si / 16.0
            rr = 0.068 if si % 4 == 0 else (0.045 if si % 2 == 0 else 0.020)
            s_ring.append(bm_ls.verts.new((rr * math.cos(sang), 0.0, rr * math.sin(sang))))
        fc = bm_ls.verts.new((0, -0.025, 0))
        bc = bm_ls.verts.new((0, 0.025, 0))
        for si in range(16):
            sinext = (si + 1) % 16
            bm_ls.faces.new((s_ring[si], s_ring[sinext], fc))
            bm_ls.faces.new((s_ring[sinext], s_ring[si], bc))
        make_bmesh_obj("Player_StarLanternCore", bm_ls, mat_star_core, arm_piv, loc=tuple(lantern_Center))

print("SUCCESS: Upgraded Player Character to Deluxe Collectible Edition!")
