"""
在 Blender 5.3 中构建专属可操控玩家角色：【极光冬日小旅人 (Aurora Winter Explorer)】
- 局部原点位于双脚鞋底中心 (0, 0, 0)，面朝 -Y（导出 glTF 后局部 +Z 为正前方，完美匹配 Three.js lookAt 与地形贴合）
- 独立可动关节层级：
  - Player_Body_Pivot (支持奔跑弹跳与前倾)
  - Player_Head_Pivot (圆润笑脸、冬日极光绒球帽、温暖红围巾)
  - Player_Arm_L / Player_Arm_R (右手提着一盏散发暖金光芒的北极星小提灯!)
  - Player_Leg_L / Player_Leg_R (独立髋关节原点，支持丝滑交替奔跑与跳跃姿态)
随后重新导出 island_scene.glb 与 player_character.glb，并保存更新 christmas_aurora_scene.blend!
"""
import bpy
import bmesh
import math
import os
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


if "05_PlayerCharacter" in bpy.data.collections:
    old_c = bpy.data.collections["05_PlayerCharacter"]
    for o in list(old_c.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old_c)

col_player = get_or_create_collection("05_PlayerCharacter")

# 专属主角配色材质 (与红色圣诞老人形成鲜明区分：皇家冰蓝极光斗篷 + 暖白羊羔绒 + 圣诞红围巾 + 发光星灯)
mat_cloak = make_mat("Mat_Player_AuroraCloak", (0.09, 0.48, 0.78), roughness=0.46, coat=0.25)
mat_white = make_mat("Mat_Player_FluffyTrim", (0.96, 0.97, 1.0), roughness=0.62)
mat_scarf = make_mat("Mat_Player_RedScarf", (0.86, 0.08, 0.14), roughness=0.52)
mat_skin = make_mat("Mat_Player_Skin", (0.98, 0.74, 0.62), roughness=0.45)
mat_boot = make_mat("Mat_Player_CocoaBoot", (0.20, 0.11, 0.06), roughness=0.42, coat=0.3)
mat_pack = make_mat("Mat_Player_Backpack", (0.48, 0.28, 0.12), roughness=0.65)
mat_eye = make_mat("Mat_Glossy_Eye", (0.02, 0.02, 0.025), roughness=0.06, coat=0.9)
mat_star_glow = make_mat("Mat_Player_StarGlow", (1.0, 0.86, 0.36), roughness=0.12, metallic=0.5, emit_color=(1.0, 0.80, 0.25), emit_strength=4.8)
mat_pom_glow = make_mat("Mat_Player_CyanPom", (0.25, 0.98, 0.90), roughness=0.2, emit_color=(0.18, 0.96, 0.88), emit_strength=2.8)

player_root = bpy.data.objects.new("Player_Root", None)
link_exclusively(player_root, col_player)

body_pivot = bpy.data.objects.new("Player_Body_Pivot", None)
body_pivot.parent = player_root
body_pivot.location = (0.0, 0.0, 0.42)
link_exclusively(body_pivot, col_player)


def make_part(name, bm, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(m)
    bm.free()
    o = bpy.data.objects.new(name, m)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    assign_mat(o, mat)
    smooth_mesh(o)
    link_exclusively(o, col_player)
    return o


# 1. A 字形可爱冬日斗篷大衣躯干 + 下摆白绒边 + 探险小背包
bm_coat = bmesh.new()
bmesh.ops.create_cone(bm_coat, cap_ends=True, cap_tris=False, segments=24, radius1=0.31, radius2=0.15, depth=0.56)
for v in bm_coat.verts:
    v.co.y *= 0.86
    v.co.z += 0.26
make_part("Player_Coat", bm_coat, mat_cloak, body_pivot)

bpy.ops.mesh.primitive_torus_add(major_radius=0.29, minor_radius=0.055, major_segments=24, minor_segments=12)
hem = bpy.context.active_object
hem.name = "Player_CoatHem"
hem.parent = body_pivot
hem.location = (0.0, 0.0, 0.02)
hem.scale = (1.02, 0.88, 0.85)
assign_mat(hem, mat_white)
smooth_mesh(hem)
link_exclusively(hem, col_player)

# 小巧探险背包 + 金色睡袋卷
bpy.ops.mesh.primitive_cube_add(size=1.0)
pack = bpy.context.active_object
pack.name = "Player_Backpack"
pack.parent = body_pivot
pack.location = (0.0, 0.21, 0.28)
pack.scale = (0.26, 0.15, 0.28)
bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.modifier_add(type="BEVEL")
pack.modifiers["Bevel"].width = 0.04
pack.modifiers["Bevel"].segments = 2
bpy.ops.object.modifier_apply(modifier="Bevel")
assign_mat(pack, mat_pack)
smooth_mesh(pack)
link_exclusively(pack, col_player)

# 2. 温暖红围巾 + 圆润可爱的头部 + 极光绒球冬帽
bpy.ops.mesh.primitive_torus_add(major_radius=0.165, minor_radius=0.052, major_segments=22, minor_segments=12)
scarf = bpy.context.active_object
scarf.name = "Player_Scarf"
scarf.parent = body_pivot
scarf.location = (0.0, 0.0, 0.54)
assign_mat(scarf, mat_scarf)
smooth_mesh(scarf)
link_exclusively(scarf, col_player)

head_pivot = bpy.data.objects.new("Player_Head_Pivot", None)
head_pivot.parent = body_pivot
head_pivot.location = (0.0, 0.0, 0.58)
link_exclusively(head_pivot, col_player)

bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=18, radius=0.22)
head = bpy.context.active_object
head.name = "Player_Head"
head.parent = head_pivot
head.location = (0.0, 0.0, 0.16)
assign_mat(head, mat_skin)
smooth_mesh(head)
link_exclusively(head, col_player)

for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.026)
    eye = bpy.context.active_object
    eye.name = f"Player_Eye_{'L' if side < 0 else 'R'}"
    eye.parent = head_pivot
    eye.location = (side * 0.078, -0.198, 0.165)
    assign_mat(eye, mat_eye)
    smooth_mesh(eye)
    link_exclusively(eye, col_player)

# 毛绒雪地帽圈 + 圆顶冬帽 + 发光极光帽顶球 (方便玩家在雪夜远距离一眼看到自己的角色!)
bpy.ops.mesh.primitive_torus_add(major_radius=0.21, minor_radius=0.055, major_segments=24, minor_segments=12)
hat_brim = bpy.context.active_object
hat_brim.name = "Player_HatBrim"
hat_brim.parent = head_pivot
hat_brim.location = (0.0, 0.01, 0.27)
hat_brim.rotation_euler = (math.radians(-10), 0, 0)
assign_mat(hat_brim, mat_white)
smooth_mesh(hat_brim)
link_exclusively(hat_brim, col_player)

bm_cap = bmesh.new()
bmesh.ops.create_uvsphere(bm_cap, u_segments=22, v_segments=14, radius=0.225)
for v in bm_cap.verts:
    if v.co.z < -0.05:
        v.co.z = -0.05
    v.co.z *= 1.12
make_part("Player_WinterCap", bm_cap, mat_cloak, head_pivot, loc=(0.0, 0.015, 0.27), rot=(math.radians(-10), 0, 0))

bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.072)
pom = bpy.context.active_object
pom.name = "Player_GlowingPom"
pom.parent = head_pivot
pom.location = (0.0, 0.06, 0.54)
assign_mat(pom, mat_pom_glow)
smooth_mesh(pom)
link_exclusively(pom, col_player)

# 3. 独立双腿关节 (原点在髋部 z = 0.42，靴底精准落在世界 z = 0.0!)
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    leg_piv = bpy.data.objects.new(f"Player_Leg_{sname}", None)
    leg_piv.parent = body_pivot
    leg_piv.location = (side * 0.115, 0.0, 0.0)
    link_exclusively(leg_piv, col_player)

    bm_l = bmesh.new()
    lc = bmesh.ops.create_cone(bm_l, cap_ends=True, cap_tris=False, segments=14, radius1=0.068, radius2=0.082, depth=0.30)
    for v in lc["verts"]:
        v.co.z -= 0.18
    make_part(f"Player_LegMesh_{sname}", bm_l, mat_white, leg_piv)

    bm_b = bmesh.new()
    bs = bmesh.ops.create_uvsphere(bm_b, u_segments=14, v_segments=10, radius=0.088)
    for v in bs["verts"]:
        v.co = Vector((v.co.x * 0.88, v.co.y * 1.32 - 0.03, max(-0.07, v.co.z * 0.78) - 0.35))
    make_part(f"Player_Boot_{sname}", bm_b, mat_boot, leg_piv)

# 4. 独立双臂关节 + 右手温暖北极星小提灯 (Player_StarLantern)
for side, sname in [(-1.0, "L"), (1.0, "R")]:
    arm_piv = bpy.data.objects.new(f"Player_Arm_{sname}", None)
    arm_piv.parent = body_pivot
    arm_piv.location = (side * 0.20, 0.0, 0.46)
    link_exclusively(arm_piv, col_player)

    bm_a = bmesh.new()
    ac = bmesh.ops.create_cone(bm_a, cap_ends=True, cap_tris=False, segments=14, radius1=0.058, radius2=0.072, depth=0.30)
    for v in ac["verts"]:
        v.co = Euler((0, side * math.radians(-18), 0), "XYZ").to_matrix() @ (v.co + Vector((0, 0, -0.14)))
    make_part(f"Player_ArmMesh_{sname}", bm_a, mat_cloak, arm_piv)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=10, radius=0.056)
    hand = bpy.context.active_object
    hand.name = f"Player_Mitten_{sname}"
    hand.parent = arm_piv
    hand.location = (side * 0.09, -0.02, -0.29)
    assign_mat(hand, mat_scarf)
    smooth_mesh(hand)
    link_exclusively(hand, col_player)

    # 右手提着一盏精致发光星灯，照亮雪地漫步之路
    if sname == "R":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=12, radius=0.078)
        lantern = bpy.context.active_object
        lantern.name = "Player_StarLantern"
        lantern.parent = arm_piv
        lantern.location = (0.11, -0.10, -0.39)
        assign_mat(lantern, mat_star_glow)
        smooth_mesh(lantern)
        link_exclusively(lantern, col_player)

# ==============================================================================
# 5. 导出资产：player_character.glb 与扩建后的大地图 island_scene.glb
# ==============================================================================
base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)


def select_cols(names):
    bpy.ops.object.select_all(action="DESELECT")
    cnt = 0
    for n in names:
        col = bpy.data.collections.get(n)
        if not col:
            continue
        for o in col.all_objects:
            if o.type in {"MESH", "EMPTY"}:
                o.select_set(True)
                cnt += 1
    return cnt


# 5.1 导出原点归零的 player_character.glb
player_root.location = (0.0, 0.0, 0.0)
player_root.rotation_euler = (0.0, 0.0, 0.0)
bpy.context.view_layer.update()

n_p = select_cols(["05_PlayerCharacter"])
player_glb = os.path.join(assets_dir, "player_character.glb")
bpy.ops.export_scene.gltf(
    filepath=player_glb,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=False,
    export_materials="EXPORT",
)
print(f"Exported player_character.glb ({n_p} objects) -> {player_glb}")

# 5.2 重新导出扩建后的 44m 大地图 island_scene.glb
n_isl = select_cols(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"])
island_glb = os.path.join(assets_dir, "island_scene.glb")
bpy.ops.export_scene.gltf(
    filepath=island_glb,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)
print(f"Exported expanded island_scene.glb ({n_isl} objects) -> {island_glb}")

# 5.3 在 Blender 场景中把玩家角色摆放到南侧迎宾步道起点供视口展示，并调整全景相机拍全大地图
snow_obj = bpy.data.objects.get("Island_SnowCap")
pz_start = 0.45
if snow_obj:
    hit, loc, _, _ = snow_obj.ray_cast(Vector((0.0, -7.5, 10.0)), Vector((0.0, 0.0, -1.0)))
    if hit:
        pz_start = loc.z
player_root.location = (0.0, -7.5, pz_start)

cam = bpy.data.objects.get("Aurora_MainCam")
if cam:
    cam.location = (0.0, -26.5, 9.8)
    cam.rotation_euler = (math.radians(71.5), 0.0, 0.0)

# 同步扩宽圣诞老人骑驼鹿在 Blender 中的环岛半径
blend_path = os.path.join(base_dir, "christmas_aurora_scene.blend")
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print("SUCCESS: Built Player Character, exported expanded assets, and saved .blend!")
