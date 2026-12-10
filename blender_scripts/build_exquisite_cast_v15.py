r"""
v15 全员同体系 CC0 高精雕塑 + 暖光明亮贴图重构管线 (build_exquisite_cast_v15.py)
彻底解决“建模不好看、圣诞老人/驼鹿/主角比例不对、不够精致、颜色阴暗、飞鹿脚不动”五大痛点：
1. 自己操控的主角 (`player_hero.glb`):
   - 采用与圣诞老人同源同比例 (5.8头身) 的高精连帽双肩包蓬松短发少年 (`grab3d_hoodie_teen_rigged.glb`)，保留照片同款蓬松碎盖短发、连帽卫衣、背包肩带、修身牛仔裤与厚底小白鞋！
   - 保留原生专业动作库 `Walking_A` (24帧循环行走) 与 `Running_A` (15帧循环奔跑)，并基于 24 骨骼精确烘焙 `Idle` (自然呼吸待机)、`Sit_Chair_Idle` (过山车/摩天轮/雪橇坐姿)、`Jump_Start`、`Jump_Idle`、`Jump_Land`、`Cheer` (欢呼高举双手)、`Interact` (挥手/掷雪球) 共 9 条完整 NLA 动画轨道！
2. 圣诞老人 (`PlazaSanta_Group` & 雪橇 `Santa_Group`):
   - 采用同源精雕圣诞老人 (`grab3d_santa_rigged_m.glb`)，对漫反射贴图执行暗部柔光提亮与暖红增艳，红丝绒羊羔绒滚边、蓬松卷胡须与金皮带扣温润明亮，绝不发黑！
3. 北极白胸驯鹿 (`PlushReindeer_Root`) & 北欧掌状巨角驼鹿 (`NordicMoose_Root`):
   - 采用同源精雕驯鹿与驼鹿 (`grab3d_reindeer_preview.glb` / `grab3d_moose_preview.glb`)，执行暗部提亮与暖金绒毛调色，彻底消除黑影感；
   - 绑定完全独立无冲突骨骼 (`Reindeer_Leg_FL/FR/BL/BR` vs `Moose_Leg_FL/FR/BL/BR`)，空中飞驰四蹄大幅度交替迈跃！
"""
import bpy
import bmesh
import math
import os
import shutil
from mathutils import Vector, Matrix, Euler

CHAR_DIR = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\scratch\char_search"
CAND_DIR = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\scratch\candidate_models"
DL_OUT_DIR = r"d:\antigravitywork\christmas-aurora-3d\downloaded_models"
WEB_ASSETS_DIR = r"d:\antigravitywork\christmas-aurora-3d\web\assets"
ART_DIR = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27"

os.makedirs(DL_OUT_DIR, exist_ok=True)
os.makedirs(WEB_ASSETS_DIR, exist_ok=True)


def set_bsdf(bsdf, names, val):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def brighten_and_downscale_diffuse(objs, gamma=0.66, sat=1.20, shadow_lift=0.07, max_dim=1024):
    """Brightens baked dark crevices on Base Color textures ONLY (leaves Normal/Roughness linear data intact!)"""
    processed = set()
    for o in objs:
        if o.type != "MESH":
            continue
        for mat in o.data.materials:
            if not mat or not mat.node_tree:
                continue
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    if n.image.size[0] > max_dim or n.image.size[1] > max_dim:
                        n.image.scale(min(max_dim, n.image.size[0]), min(max_dim, n.image.size[1]))
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not bsdf or not bsdf.inputs["Base Color"].is_linked:
                continue
            src = bsdf.inputs["Base Color"].links[0].from_node
            if src.type == "TEX_IMAGE" and src.image and src.image.name not in processed:
                img = src.image
                processed.add(img.name)
                px = list(img.pixels)
                for i in range(0, len(px), 4):
                    r, g, b = px[i], px[i + 1], px[i + 2]
                    r = min(1.0, (r ** gamma) + shadow_lift * (1.0 - r))
                    g = min(1.0, (g ** gamma) + shadow_lift * (1.0 - g))
                    b = min(1.0, (b ** gamma) + shadow_lift * (1.0 - b))
                    lum = 0.299 * r + 0.587 * g + 0.114 * b
                    px[i] = max(0.0, min(1.0, lum + (r - lum) * sat))
                    px[i + 1] = max(0.0, min(1.0, lum + (g - lum) * sat))
                    px[i + 2] = max(0.0, min(1.0, lum + (b - lum) * sat))
                img.pixels[:] = px
                img.update()


def decimate_mesh_obj(mesh_obj, target_tris=20000):
    cur_polys = len(mesh_obj.data.polygons)
    if cur_polys <= target_tris:
        return
    ratio = max(0.04, min(1.0, target_tris / float(cur_polys)))
    bpy.context.view_layer.objects.active = mesh_obj
    mesh_obj.select_set(True)
    mod = mesh_obj.modifiers.new("WebDecimate", "DECIMATE")
    mod.ratio = ratio
    while mesh_obj.modifiers[0] != mod:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mesh_obj.select_set(False)
    for p in mesh_obj.data.polygons:
        p.use_smooth = True


def rotate_pose_bone_world(arm_obj, bone_name, axis_vec, angle_rad):
    pb = arm_obj.pose.bones.get(bone_name)
    if not pb:
        return
    R = Matrix.Rotation(angle_rad, 4, Vector(axis_vec).normalized())
    piv = arm_obj.matrix_world @ pb.head
    T = Matrix.Translation(piv)
    pb.matrix = arm_obj.matrix_world.inverted() @ (T @ R @ T.inverted()) @ arm_obj.matrix_world @ pb.matrix
    bpy.context.view_layer.update()


def translate_pose_bone_world(arm_obj, bone_name, delta_world):
    pb = arm_obj.pose.bones.get(bone_name)
    if not pb:
        return
    T = Matrix.Translation(Vector(delta_world))
    pb.matrix = arm_obj.matrix_world.inverted() @ T @ arm_obj.matrix_world @ pb.matrix
    bpy.context.view_layer.update()


def reset_pose(arm_obj):
    for pb in arm_obj.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()


def key_all_pose_bones(arm_obj, frame, include_hips_loc=True):
    bpy.context.scene.frame_set(frame)
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if include_hips_loc and pb.name == "Hips":
            pb.keyframe_insert(data_path="location", frame=frame)


def push_action_to_nla(arm_obj, act, track_name):
    act.use_fake_user = True
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = track_name
    start_f = max(0, int(act.frame_range[0]))
    strip = track.strips.new(act.name, start_f, act)
    strip.name = act.name


# ==============================================================================
# PART 1: Build Exquisite Hoodie-Teen Player Hero (`player_hero.glb`)
# ==============================================================================
def build_exquisite_player_hero():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24

    # Backup original KayKit hero once
    hero_out = os.path.join(WEB_ASSETS_DIR, "player_hero.glb")
    hero_bak = os.path.join(WEB_ASSETS_DIR, "player_hero_kaykit_bak.glb")
    if os.path.exists(hero_out) and not os.path.exists(hero_bak):
        shutil.copy2(hero_out, hero_bak)

    bpy.ops.import_scene.gltf(filepath=os.path.join(CHAR_DIR, "grab3d_hoodie_teen_rigged.glb"))
    for o in list(bpy.data.objects):
        if "icosphere" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    char_mesh = next(o for o in bpy.data.objects if o.type == "MESH")
    char_mesh.name = "Hero_HoodieTeenMesh"

    # Face +Y in glTF (+Z forward in Three.js! Wait: in Blender glTF export, -Y in Blender becomes +Z in Three.js!)
    # Let's verify: in Blender, headfront of hoodie-teen was y=-0.054 -> -12.256, meaning he ALREADY faces -Y in Blender (+Z in Three.js)!
    brighten_and_downscale_diffuse([char_mesh], gamma=0.78, sat=1.16, shadow_lift=0.05, max_dim=1024)
    decimate_mesh_obj(char_mesh, target_tris=24000)

    for mat in char_mesh.data.materials:
        if mat:
            mat.name = "Mat_Textured_HeroTeen"

    # Rename native walk/run actions to exact names expected by hero.js!
    act_walk = bpy.data.actions.get("walk")
    act_run = bpy.data.actions.get("run")
    if act_walk:
        act_walk.name = "Walking_A"
    if act_run:
        act_run.name = "Running_A"

    if arm.animation_data:
        arm.animation_data.action = None
        for tr in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(tr)

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    # Helper to author a clean multi-keyframe action
    def make_custom_action(name, keyframes_fn):
        act = bpy.data.actions.new(name=name)
        arm.animation_data_create()
        arm.animation_data.action = act
        keyframes_fn()
        arm.animation_data.action = None
        return act

    # 1) Idle (frames 0..48, 2.0s natural relaxed breathing, arms relaxed down from A-pose!)
    def kf_idle():
        for f, breath in [(0, 0.0), (24, 1.0), (48, 0.0)]:
            reset_pose(arm)
            # Relax arms from A-pose closer to body sides
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18 + 1.5 * breath))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18 - 1.5 * breath))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-10 - 2.0 * breath))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-10 - 2.0 * breath))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-1.5 * breath))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(2.5 * (breath - 0.5)))
            translate_pose_bone_world(arm, "Hips", (0, 0, 0.008 * breath))
            key_all_pose_bones(arm, f)

    # 2) Sit_Chair_Idle (frames 0..36, compact seated posture so shoes never poke below Coaster/Sled floors!)
    def kf_sit():
        for f, b in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.04, -0.36))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-92))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-92))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(82))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(82))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-8))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(-8))
            # Hands resting forward on lap / safety bar!
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-16))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(16))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-42))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-42))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-28))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-28))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(2.0 * b))
            key_all_pose_bones(arm, f)

    # 3) Jump_Start (0..10) & Jump_Idle (0..24) & Jump_Land (0..10)
    def kf_jump_start():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.08))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(42))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(42))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(22))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(22))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-35))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(12))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(36))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(24))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-75))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-60))
        key_all_pose_bones(arm, 10)

    def kf_jump_idle():
        for f, ph in [(0, 0.0), (12, 1.0), (24, 0.0)]:
            reset_pose(arm)
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-32 - 5 * ph))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-14 + 5 * ph))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(42))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(34))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-58 - 8 * ph))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-58 + 8 * ph))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(12))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-12))
            key_all_pose_bones(arm, f)

    def kf_jump_land():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.10))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-26))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-26))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(42))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(42))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-10))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(10))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18))
        key_all_pose_bones(arm, 10)

    # 4) Cheer (0..32, joyful two-arm celebration wave!)
    def kf_cheer():
        for f, sgn in [(0, 0.0), (8, 1.0), (16, -1.0), (24, 1.0), (32, 0.0)]:
            reset_pose(arm)
            if f in (0, 32):
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18))
            else:
                rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-135))
                rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-135))
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(18 + 14 * sgn))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-18 + 14 * sgn))
                rotate_pose_bone_world(arm, "LeftForeArm", (0, -1, 0), math.radians(16 * sgn))
                rotate_pose_bone_world(arm, "RightForeArm", (0, -1, 0), math.radians(16 * sgn))
                translate_pose_bone_world(arm, "Hips", (0, 0, 0.04 * abs(sgn)))
            key_all_pose_bones(arm, f)

    # 5) Interact (0..20, crisp right-arm snowball throw / friendly wave!)
    def kf_interact():
        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-115))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-35))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(14))
        key_all_pose_bones(arm, 6)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-78))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-5))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(-12))
        key_all_pose_bones(arm, 12)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18))
        key_all_pose_bones(arm, 20)

    created_acts = [
        act_walk,
        act_run,
        make_custom_action("Idle", kf_idle),
        make_custom_action("Sit_Chair_Idle", kf_sit),
        make_custom_action("Jump_Start", kf_jump_start),
        make_custom_action("Jump_Idle", kf_jump_idle),
        make_custom_action("Jump_Land", kf_jump_land),
        make_custom_action("Cheer", kf_cheer),
        make_custom_action("Interact", kf_interact),
    ]
    reset_pose(arm)
    bpy.ops.object.mode_set(mode="OBJECT")

    for act in created_acts:
        if act:
            push_action_to_nla(arm, act, act.name)

    for out_p in [hero_out, os.path.join(DL_OUT_DIR, "hoodie_teen_hero_rigged.glb")]:
        bpy.ops.export_scene.gltf(
            filepath=out_p,
            export_format="GLB",
            export_yup=True,
            export_apply=False,
            export_animations=True,
            export_animation_mode="NLA_TRACKS",
            export_draco_mesh_compression_enable=False,
            export_materials="EXPORT",
        )
        print(f"EXPORTED HERO GLB: {out_p} ({os.path.getsize(out_p)/1024:.1f} KB)")


# ==============================================================================
# PART 2: Build Brightened Cohesive Santa, Sleigh, Reindeer & Moose!
# ==============================================================================
def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def create_world_aligned_armature(arm_name, col, parent_obj, bone_defs):
    arm_data = bpy.data.armatures.new(arm_name + "_Data")
    arm_obj = bpy.data.objects.new(arm_name, arm_data)
    col.objects.link(arm_obj)
    if parent_obj:
        arm_obj.parent = parent_obj
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb_map = {}
    for bname, p_bname, h_xyz in bone_defs:
        eb = arm_data.edit_bones.new(bname)
        eb.head = Vector(h_xyz)
        eb.tail = Vector(h_xyz) + Vector((0.0, 0.0, 0.22))
        eb.align_roll(Vector((0.0, -1.0, 0.0)))
        if p_bname and p_bname in eb_map:
            eb.parent = eb_map[p_bname]
        eb_map[bname] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def bind_mesh_to_armature(mesh_obj, arm_obj, weight_fn):
    mesh_obj.parent = arm_obj
    mesh_obj.vertex_groups.clear()
    for m in list(mesh_obj.modifiers):
        if m.type == "ARMATURE":
            mesh_obj.modifiers.remove(m)
    vgroups = {b.name: mesh_obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}
    for v in mesh_obj.data.vertices:
        co = mesh_obj.matrix_local @ v.co
        wdict = weight_fn(co)
        tot = sum(wdict.values())
        if tot > 1e-6:
            for bname, w in wdict.items():
                if w > 1e-4 and bname in vgroups:
                    vgroups[bname].add([v.index], w / tot, "REPLACE")
    amod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    amod.object = arm_obj


def build_bright_sculpted_santa(col, prefix, seated=False):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_santa_rigged_m.glb"))
    imp = [o for o in bpy.data.objects if o not in before]
    arm_src = next(o for o in imp if o.type == "ARMATURE")
    char_mesh = next(o for o in imp if o.type == "MESH" and "char" in o.name.lower())
    for o in imp:
        if o not in (arm_src, char_mesh):
            bpy.data.objects.remove(o, do_unlink=True)

    # Brighten Santa's red velvet coat, white fur & rosy face so there is ZERO dark/gloomy look!
    brighten_and_downscale_diffuse([char_mesh], gamma=0.65, sat=1.24, shadow_lift=0.07, max_dim=1024)

    if arm_src.animation_data:
        arm_src.animation_data_clear()
    bpy.context.view_layer.objects.active = arm_src
    bpy.ops.object.mode_set(mode="POSE")
    reset_pose(arm_src)

    if seated:
        rotate_pose_bone_world(arm_src, "LeftUpLeg", (1, 0, 0), math.radians(-82))
        rotate_pose_bone_world(arm_src, "RightUpLeg", (1, 0, 0), math.radians(-82))
        rotate_pose_bone_world(arm_src, "LeftLeg", (1, 0, 0), math.radians(76))
        rotate_pose_bone_world(arm_src, "RightLeg", (1, 0, 0), math.radians(76))
        rotate_pose_bone_world(arm_src, "LeftFoot", (1, 0, 0), math.radians(-10))
        rotate_pose_bone_world(arm_src, "RightFoot", (1, 0, 0), math.radians(-10))
        rotate_pose_bone_world(arm_src, "Spine", (1, 0, 0), math.radians(-5))
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-48))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (0, 0, 1), math.radians(-16))
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-122))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-12))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-22))
    else:
        rotate_pose_bone_world(arm_src, "LeftArm", (0, -1, 0), math.radians(-14))
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-18))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-22))
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-118))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-14))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-24))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    bpy.context.view_layer.objects.active = char_mesh
    char_mesh.select_set(True)
    for mod in list(char_mesh.modifiers):
        if mod.type == "ARMATURE":
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.update()
    wmat = char_mesh.matrix_world.copy()
    char_mesh.parent = None
    char_mesh.matrix_world = Matrix.Identity(4)
    for v in char_mesh.data.vertices:
        v.co = wmat @ v.co
    if not seated:
        min_z = min(v.co.z for v in char_mesh.data.vertices)
        for v in char_mesh.data.vertices:
            v.co.z -= min_z
    char_mesh.data.update()
    char_mesh.select_set(False)
    bpy.data.objects.remove(arm_src, do_unlink=True)

    decimate_mesh_obj(char_mesh, target_tris=18500)
    char_mesh.name = f"{prefix}_SculptedMesh"
    for c in list(char_mesh.users_collection):
        c.objects.unlink(char_mesh)
    col.objects.link(char_mesh)

    for mat in char_mesh.data.materials:
        if mat:
            mat.name = f"Mat_Textured_{prefix}"

    root_grp = bpy.data.objects.new(f"{prefix}_Group", None)
    col.objects.link(root_grp)

    if seated:
        bdefs = [
            ("Santa_Body_Root", None, (0.0, 0.0, 0.85)),
            ("Santa_Head_Pivot", "Santa_Body_Root", (0.0, -0.02, 1.38)),
            ("Santa_Arm_Wave", "Santa_Body_Root", (-0.23, 0.0, 1.32)),
        ]

        def w_fn(co):
            wh = smoothstep(1.32, 1.48, co.z) * (1.0 - smoothstep(-0.18, -0.30, co.x))
            wa = smoothstep(-0.18, -0.32, co.x) * smoothstep(1.05, 1.24, co.z)
            wb = max(0.0, 1.0 - wh - wa)
            return {"Santa_Body_Root": wb, "Santa_Head_Pivot": wh, "Santa_Arm_Wave": wa}
    else:
        bdefs = [
            ("PlazaSanta_Body_Root", None, (0.0, 0.0, 0.90)),
            ("PlazaSanta_Head_Pivot", "PlazaSanta_Body_Root", (0.0, -0.01, 1.40)),
            ("PlazaSanta_Arm_L", "PlazaSanta_Body_Root", (0.23, 0.01, 1.31)),
            ("PlazaSanta_Arm_R", "PlazaSanta_Body_Root", (-0.23, 0.01, 1.32)),
        ]

        def w_fn(co):
            wh = smoothstep(1.35, 1.50, co.z) * (1.0 - smoothstep(0.18, 0.30, abs(co.x)))
            wl = smoothstep(0.19, 0.32, co.x) * smoothstep(0.92, 1.18, co.z)
            wr = smoothstep(-0.19, -0.32, co.x) * smoothstep(0.98, 1.22, co.z)
            wb = max(0.0, 1.0 - wh - wl - wr)
            return {
                "PlazaSanta_Body_Root": wb,
                "PlazaSanta_Head_Pivot": wh,
                "PlazaSanta_Arm_L": wl,
                "PlazaSanta_Arm_R": wr,
            }

    arm_new = create_world_aligned_armature(f"{prefix}_Armature", col, root_grp, bdefs)
    bind_mesh_to_armature(char_mesh, arm_new, w_fn)
    return root_grp


def build_bright_sculpted_cervid(col, glb_name, root_name, bone_prefix, target_height=1.94, spine_yaw_fix=0.0, straighten_head_yaw=0.0, is_reindeer=True):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, glb_name))
    imp = [o for o in bpy.data.objects if o not in before]
    mesh_obj = next(o for o in imp if o.type == "MESH")
    for o in imp:
        if o != mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    # Strongly lift dark fur shadows so Reindeer & Moose coats glow with warm golden-cinnamon & cream fur!
    brighten_and_downscale_diffuse(
        [mesh_obj],
        gamma=0.60 if is_reindeer else 0.52,
        sat=1.22,
        shadow_lift=0.08 if is_reindeer else 0.11,
        max_dim=1024,
    )
    decimate_mesh_obj(mesh_obj, target_tris=16000)

    for c in list(mesh_obj.users_collection):
        c.objects.unlink(mesh_obj)
    col.objects.link(mesh_obj)

    bpy.context.view_layer.update()
    rot_m = Matrix.Rotation(spine_yaw_fix, 4, "Z")
    for v in mesh_obj.data.vertices:
        v.co = rot_m @ (mesh_obj.matrix_world @ v.co)
    mesh_obj.matrix_world = Matrix.Identity(4)

    zs = [v.co.z for v in mesh_obj.data.vertices]
    min_z, max_z = min(zs), max(zs)
    hoof_xs = [v.co.x for v in mesh_obj.data.vertices if v.co.z < min_z + 0.12]
    cx = 0.5 * (min(hoof_xs) + max(hoof_xs)) if hoof_xs else 0.0
    cy = 0.5 * (min(v.co.y for v in mesh_obj.data.vertices) + max(v.co.y for v in mesh_obj.data.vertices))
    sc_f = target_height / max(max_z - min_z, 0.01)

    for v in mesh_obj.data.vertices:
        v.co = Vector(((v.co.x - cx) * sc_f, (v.co.y - cy) * sc_f, (v.co.z - min_z) * sc_f))

    if abs(straighten_head_yaw) > 1e-4:
        neck_piv = Vector((0.0, -0.34 * sc_f, 0.92 * sc_f))
        for v in mesh_obj.data.vertices:
            w = smoothstep(-0.28 * sc_f, -0.52 * sc_f, v.co.y) * smoothstep(0.68 * sc_f, 0.95 * sc_f, v.co.z)
            if w > 1e-4:
                r_head = Matrix.Rotation(straighten_head_yaw * w, 3, "Z")
                v.co = neck_piv + r_head @ (v.co - neck_piv)

    mesh_obj.data.update()
    for mat in mesh_obj.data.materials:
        if mat:
            mat.name = f"Mat_Textured_{bone_prefix}"

    verts = [v.co for v in mesh_obj.data.vertices]
    max_h = max(v.z for v in verts)
    hip_z = 0.38 * max_h
    leg_joints = {}
    for qname, fx, fy in [
        ("FL", lambda x: x < 0, lambda y: y < 0),
        ("FR", lambda x: x > 0, lambda y: y < 0),
        ("BL", lambda x: x < 0, lambda y: y > 0),
        ("BR", lambda x: x > 0, lambda y: y > 0),
    ]:
        lv = [v for v in verts if 0.16 * max_h < v.z < 0.34 * max_h and fx(v.x) and fy(v.y)]
        jx = sum(v.x for v in lv) / len(lv) if lv else (-0.15 if "L" in qname else 0.15)
        jy = sum(v.y for v in lv) / len(lv) if lv else (-0.35 if "F" in qname else 0.35)
        leg_joints[qname] = (jx, jy, hip_z)

    neck_joint = (0.0, -0.32 * max_h, 0.55 * max_h)

    root_grp = bpy.data.objects.new(root_name, None)
    col.objects.link(root_grp)

    b_root = f"{bone_prefix}_Body"
    b_head = f"{bone_prefix}_HeadPivot"
    b_fl = f"{bone_prefix}_Leg_FL"
    b_fr = f"{bone_prefix}_Leg_FR"
    b_bl = f"{bone_prefix}_Leg_BL"
    b_br = f"{bone_prefix}_Leg_BR"

    bdefs = [
        (b_root, None, (0.0, 0.0, hip_z)),
        (b_head, b_root, neck_joint),
        (b_fl, b_root, leg_joints["FL"]),
        (b_fr, b_root, leg_joints["FR"]),
        (b_bl, b_root, leg_joints["BL"]),
        (b_br, b_root, leg_joints["BR"]),
    ]
    arm_obj = create_world_aligned_armature(f"{bone_prefix}_Armature", col, root_grp, bdefs)

    def cervid_weights(co):
        wh = smoothstep(neck_joint[1] + 0.08, neck_joint[1] - 0.18, co.y) * smoothstep(0.42 * max_h, 0.58 * max_h, co.z)
        w_leg_band = (1.0 - smoothstep(hip_z - 0.10, hip_z + 0.06, co.z)) * (1.0 - wh)
        wfl = wfr = wbl = wbr = 0.0
        if w_leg_band > 1e-4:
            sx = smoothstep(-0.04, 0.04, co.x)
            sy = smoothstep(-0.05, 0.08, co.y)
            wfl = w_leg_band * (1.0 - sx) * (1.0 - sy)
            wfr = w_leg_band * sx * (1.0 - sy)
            wbl = w_leg_band * (1.0 - sx) * sy
            wbr = w_leg_band * sx * sy
        wb = max(0.0, 1.0 - wh - wfl - wfr - wbl - wbr)
        return {b_root: wb, b_head: wh, b_fl: wfl, b_fr: wfr, b_bl: wbl, b_br: wbr}

    mesh_obj.name = f"{bone_prefix}_SculptedMesh"
    bind_mesh_to_armature(mesh_obj, arm_obj, cervid_weights)

    if is_reindeer:
        muzzle_candidates = [v for v in verts if 0.48 * max_h < v.z < 0.68 * max_h]
        snout_vs = sorted(muzzle_candidates, key=lambda v: v.y)[:10]
        nose_tip = Vector((
            sum(v.x for v in snout_vs) / len(snout_vs),
            min(v.y for v in snout_vs) - 0.004,
            sum(v.z for v in snout_vs) / len(snout_vs),
        ))
        m_nose = bpy.data.materials.new("Mat_Rudolph_GlowNose")
        m_nose.use_nodes = True
        bsdf = next(n for n in m_nose.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        set_bsdf(bsdf, ["Base Color"], (1.0, 0.12, 0.12, 1.0))
        set_bsdf(bsdf, ["Roughness"], 0.20)
        set_bsdf(bsdf, ["Emission Color", "Emission"], (1.0, 0.15, 0.10, 1.0))
        set_bsdf(bsdf, ["Emission Strength"], 2.2)
        bm_n = bmesh.new()
        res = bmesh.ops.create_uvsphere(bm_n, u_segments=14, v_segments=10, radius=0.024)
        for v in res["verts"]:
            v.co = v.co + nose_tip
        nm = bpy.data.meshes.new("RudolphNose_M")
        bm_n.to_mesh(nm)
        bm_n.free()
        for p in nm.polygons:
            p.use_smooth = True
        n_obj = bpy.data.objects.new("Reindeer_RudolphNose", nm)
        n_obj.data.materials.append(m_nose)
        col.objects.link(n_obj)
        bind_mesh_to_armature(n_obj, arm_obj, lambda _co: {b_head: 1.0})

    return root_grp


def collect_hierarchy(root):
    res = [root]
    for ch in root.children_recursive:
        res.append(ch)
    return res


def export_objects_glb(objs, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_draco_mesh_compression_enable=False,
        export_materials="EXPORT",
    )
    print(f"EXPORTED GLB: {filepath} ({os.path.getsize(filepath)/1024:.1f} KB)")


# Execute Part 1: Player Hero!
build_exquisite_player_hero()

# Execute Part 2: Convoy + Village + Showcase Render!
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col_convoy = bpy.data.collections.new("Col_Convoy_V15")
sc.collection.children.link(col_convoy)

reindeer_grp = build_bright_sculpted_cervid(
    col_convoy,
    "grab3d_reindeer_preview.glb",
    "PlushReindeer_Root",
    "Reindeer",
    target_height=1.92,
    spine_yaw_fix=0.0,
    straighten_head_yaw=math.radians(-16),
    is_reindeer=True,
)
moose_grp = build_bright_sculpted_cervid(
    col_convoy,
    "grab3d_moose_preview.glb",
    "NordicMoose_Root",
    "Moose",
    target_height=2.28,
    spine_yaw_fix=math.radians(15.3),
    straighten_head_yaw=0.0,
    is_reindeer=False,
)

# Build Sleigh + Seated Bright Santa
sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
col_convoy.objects.link(sleigh_grp)
santa_seated = build_bright_sculpted_santa(col_convoy, "Santa", seated=True)

before_sl = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_sleigh_preview.glb"))
imp_sl = [o for o in bpy.data.objects if o not in before_sl]
sleigh_meshes = [o for o in imp_sl if o.type == "MESH"]
for o in imp_sl:
    if o not in sleigh_meshes:
        bpy.data.objects.remove(o, do_unlink=True)
brighten_and_downscale_diffuse(sleigh_meshes, gamma=0.82, sat=1.18, shadow_lift=0.04, max_dim=1024)

SLEIGH_SCALE = 1.18
for m in sleigh_meshes:
    bpy.context.view_layer.update()
    for v in m.data.vertices:
        v.co = (m.matrix_world @ v.co) * SLEIGH_SCALE
    m.matrix_world = Matrix.Identity(4)
    for c in list(m.users_collection):
        c.objects.unlink(m)
    col_convoy.objects.link(m)
    m.parent = sleigh_grp
    for mat in m.data.materials:
        if mat:
            if "glow" in m.name.lower() or "glow" in mat.name.lower():
                mat.name = "Mat_Sleigh_LanternGlow"
                bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf:
                    set_bsdf(bsdf, ["Base Color"], (1.0, 0.94, 0.70, 1.0))
                    set_bsdf(bsdf, ["Emission Color", "Emission"], (1.0, 0.82, 0.36, 1.0))
                    set_bsdf(bsdf, ["Emission Strength"], 3.5)
            else:
                mat.name = "Mat_Textured_ChristmasSleigh"

santa_seated.parent = sleigh_grp
santa_seated.scale = (0.88, 0.88, 0.88)
smesh = next(o for o in santa_seated.children_recursive if o.type == "MESH")
min_sz = min(v.co.z for v in smesh.data.vertices) * 0.88
santa_seated.location = (0.0, -0.52, 0.65 - min_sz)

for side, sname in [(-1.0, "L"), (1.0, "R")]:
    hk = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
    hk.parent = sleigh_grp
    hk.location = (side * 0.56, -1.28, 1.12)
    col_convoy.objects.link(hk)

export_objects_glb(collect_hierarchy(reindeer_grp), os.path.join(DL_OUT_DIR, "arctic_reindeer_rigged.glb"))
export_objects_glb(collect_hierarchy(moose_grp), os.path.join(DL_OUT_DIR, "nordic_moose_rigged.glb"))
export_objects_glb(
    [o for o in collect_hierarchy(sleigh_grp) if not o.name.startswith("Santa")],
    os.path.join(DL_OUT_DIR, "christmas_sleigh.glb"),
)
export_objects_glb(list(col_convoy.all_objects), os.path.join(WEB_ASSETS_DIR, "felted_santa_convoy.glb"))

# Update felted_village_pack.glb with Bright Sculpted PlazaSanta!
col_village = bpy.data.collections.new("Col_Village_V15")
sc.collection.children.link(col_village)
backup_v6 = os.path.join(WEB_ASSETS_DIR, "felted_village_pack_v6_bak.glb")
village_path = os.path.join(WEB_ASSETS_DIR, "felted_village_pack.glb")
src_village = backup_v6 if os.path.exists(backup_v6) else village_path

before_v = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=src_village)
imp_v = [o for o in bpy.data.objects if o not in before_v]
for o in list(imp_v):
    if "PlazaSanta" in o.name:
        bpy.data.objects.remove(o, do_unlink=True)
    else:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col_village.objects.link(o)

plaza_santa_grp = build_bright_sculpted_santa(col_village, "PlazaSanta", seated=False)
export_objects_glb(collect_hierarchy(plaza_santa_grp), os.path.join(DL_OUT_DIR, "santa_claus_rigged.glb"))
export_objects_glb(list(col_village.all_objects), village_path)

# ==============================================================================
# PART 3: Render High-Res Full Cast QC Lineup (Hero + Santa + Sleigh + Galloping Reindeer + Moose)
# ==============================================================================
for o in col_village.all_objects:
    if o != plaza_santa_grp and o not in plaza_santa_grp.children_recursive:
        o.hide_render = True

before_h = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(WEB_ASSETS_DIR, "player_hero.glb"))
imp_h = [o for o in bpy.data.objects if o not in before_h]
h_arm = next(o for o in imp_h if o.type == "ARMATURE")
# Set Hero to Idle pose so arms hang naturally!
idle_act = next((a for a in bpy.data.actions if "Idle" in a.name and "Sit" not in a.name and "Jump" not in a.name), None)
if idle_act:
    h_arm.animation_data_create()
    h_arm.animation_data.action = idle_act
    sc.frame_set(12)
hero_wrap = bpy.data.objects.new("HeroWrap", None)
sc.collection.objects.link(hero_wrap)
for o in imp_h:
    if o.parent is None:
        o.parent = hero_wrap
hero_wrap.location = (-5.3, -0.7, 0.0)
hero_wrap.rotation_euler = (0, 0, math.radians(18))

plaza_santa_grp.location = (-3.5, -0.6, 0.0)
plaza_santa_grp.rotation_euler = (0, 0, math.radians(10))

sleigh_grp.location = (-0.5, 0.3, 0.0)
sleigh_grp.rotation_euler = (0, 0, math.radians(-45))

# Pose Reindeer mid-gallop to verify unique leg bones work!
r_arm = next(o for o in reindeer_grp.children if o.type == "ARMATURE")
bpy.context.view_layer.objects.active = r_arm
bpy.ops.object.mode_set(mode="POSE")
for bn, ang in [("Reindeer_Leg_FL", 0.46), ("Reindeer_Leg_FR", -0.34), ("Reindeer_Leg_BL", -0.44), ("Reindeer_Leg_BR", 0.36)]:
    r_arm.pose.bones[bn].rotation_mode = "XYZ"
    r_arm.pose.bones[bn].rotation_euler = (ang, 0, 0)
bpy.ops.object.mode_set(mode="OBJECT")

reindeer_grp.location = (2.3, -0.5, 0.18)
reindeer_grp.rotation_euler = (math.radians(-6), 0, math.radians(-48))

moose_grp.location = (4.8, 0.1, 0.0)
moose_grp.rotation_euler = (0, 0, math.radians(-38))

bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 0, 0))
floor = bpy.context.active_object
fmat = bpy.data.materials.new("QC_SnowFloor")
fmat.use_nodes = True
set_bsdf(next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), ["Base Color"], (0.88, 0.92, 0.97, 1.0))
floor.data.materials.append(fmat)

cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
sc.collection.objects.link(cam)
cam.location = (-0.25, -8.0, 1.85)
cam.rotation_euler = (math.radians(81), 0, 0)
cam.data.lens = 28
sc.camera = cam

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(48), 0, math.radians(-24))
sun.data.energy = 3.8
fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
sc.collection.objects.link(fill)
fill.rotation_euler = (math.radians(68), 0, math.radians(148))
fill.data.energy = 2.0

w = bpy.data.worlds.new("NightW")
sc.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.06, 0.14, 0.24, 1.0)

for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
    try:
        sc.render.engine = eng
        break
    except Exception:
        pass

sc.render.resolution_x = 1720
sc.render.resolution_y = 660
qc_path = os.path.join(ART_DIR, "v15_exquisite_full_cast_lineup.png")
sc.render.filepath = qc_path
bpy.ops.render.render(write_still=True)
print("V15_FULL_CAST_COMPLETE:", qc_path)
