r"""
v16 全角色精修建模、无包冬装潮流少年、正红金边皇家雪橇与全骨骼自然动作重构管线 (build_perfected_cast_v16.py)

核心升级与根因修复：
1. 玩家主角 (`player_hero.glb`):
   - 采用清爽无背包精雕少年 (`grab3d_teen-character_rigged.glb`) 的蓬松微分碎盖短发、灵动少年五官与圆领卫衣躯干，彻底告别笨重灰色双肩包“龟壳感”；
   - 将短袖前臂雕刻延展为【冬日罗纹收口长袖圆领卫衣】并映射至统一卫衣布料 UV 区，支持照片一键提取发色/肤色/整件长袖卫衣色（含左耳白色无线蓝牙耳机细节）；
   - 下半身无缝衔接修身冬日浅蓝牛仔长裤与厚底小白鞋，头身比微调为精致协调的 ~5.1 头身；
   - 修复 Blender 5.3 Slotted Action NLA 导出截断 Bug（显式绑定 `strip.action_slot`），完整导出 10 条鲜活多关键帧动画：
     `Idle` (双臂自然垂落呼吸待机)、`Walking_A`、`Running_A`、`Sit_Chair_Idle` (过山车/摩天轮/小火车/雪橇自然坐姿)、
     `Ride_Horse_Idle` (旋转木马专属跨骑马鞍双腿分垂姿态，彻底消除双脚翘到胸前 Bug！)、
     `Jump_Start`、`Jump_Idle`、`Jump_Land`、`Cheer` (高举双手欢呼雀跃)、`Interact` (转身挥臂投掷雪球)。
2. 皇家正红金边雪橇 (`RoyalSleigh_Group`) & 圣诞老人 (`PlazaSanta_Group` / `Santa_Group`):
   - 将原本偏粉紫色的雪橇漆面重塑为浓郁正统【圣诞皇家绯红漆面 + 香槟金滑橇】；
   - 分区精修圣诞老人贴图（红丝绒大衣饱满鲜亮、胡须滚边纯净雪白、面颊红润眉眼清晰），新增前臂挥手骨骼 `PlazaSanta_ForeArm_R` 实现自然招手。
3. 双关节飞跃北极驯鹿 (`PlushReindeer_Root`) & 北欧阔角驼鹿 (`NordicMoose_Root`):
   - 升级为【大腿 + 小腿/蹄部】双段式四肢骨骼 (`*_Leg_FL` -> `*_Shin_FL` 等共 8 段腿骨)，空中飞驰呈现真实屈膝折蹄奔跃弧线，彻底告别直棍摆腿；
   - 佩戴精致【圣诞红/森绿丝绒颈圈 + 璀璨金铜铃铛】，暖栗色皮毛与雪白胸毛明亮柔和。
"""
import os
import sys
import math
import shutil
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix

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


def smoothstep(edge0, edge1, x):
    if abs(edge1 - edge0) < 1e-8:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def decimate_mesh_obj(mesh_obj, target_tris=20000):
    cur_polys = len(mesh_obj.data.polygons)
    if cur_polys <= target_tris:
        return
    ratio = max(0.04, min(1.0, target_tris / float(cur_polys)))
    bpy.ops.object.select_all(action="DESELECT")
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


def get_basecolor_image(mesh_obj):
    for mat in mesh_obj.data.materials:
        if not mat or not mat.node_tree:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and bsdf.inputs["Base Color"].is_linked:
            src = bsdf.inputs["Base Color"].links[0].from_node
            if src.type == "TEX_IMAGE" and src.image:
                return src.image
    return None


def downscale_all_images_on_mesh(mesh_obj, max_dim=1024):
    for mat in mesh_obj.data.materials:
        if not mat or not mat.node_tree:
            continue
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                if n.image.size[0] > max_dim or n.image.size[1] > max_dim:
                    n.image.scale(min(max_dim, n.image.size[0]), min(max_dim, n.image.size[1]))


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
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()


def key_all_pose_bones(arm_obj, frame, include_hips_loc=True):
    # CRITICAL: Save posed matrix_basis BEFORE frame_set(), because frame_set() re-evaluates existing fcurves and overwrites unkeyed pose bones!
    saved = {
        pb.name: (pb.matrix_basis.to_quaternion(), pb.matrix_basis.to_translation())
        for pb in arm_obj.pose.bones
    }
    bpy.context.scene.frame_set(frame)
    for pb in arm_obj.pose.bones:
        q, loc = saved[pb.name]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q
        pb.keyframe_insert(data_path="rotation_quaternion", frame=frame)
        if include_hips_loc and pb.name == "Hips":
            pb.location = loc
            pb.keyframe_insert(data_path="location", frame=frame)


def push_action_to_nla_blender5(arm_obj, act, track_name):
    """Explicitly binds Blender 5.x ActionSlot & frame range so glTF NLA export preserves 100% of keyframes!"""
    act.use_fake_user = True
    if not arm_obj.animation_data:
        arm_obj.animation_data_create()
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = track_name
    f_start = float(act.frame_range[0])
    f_end = float(act.frame_range[1])
    strip = track.strips.new(act.name, int(max(1, round(f_start) + 1)), act)
    strip.name = act.name
    if hasattr(strip, "action_slot") and len(act.slots) > 0:
        strip.action_slot = act.slots[0]
    strip.action_frame_start = f_start
    strip.action_frame_end = f_end


# ==============================================================================
# PART 1: Build Exquisite Backpack-Free Winter Sweater Teen Hero (`player_hero.glb`)
# ==============================================================================
def build_perfected_player_hero():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24

    # 1. Import clean teen-character_rigged (expressive face, fluffy chestnut hair, clean sweater torso & sculpted hands!)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CHAR_DIR, "grab3d_teen-character_rigged.glb"))
    for o in list(bpy.data.objects):
        if "icosphere" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    mesh_upper = next(o for o in bpy.data.objects if o.type == "MESH")
    mesh_upper.name = "Hero_UpperAndHead"

    # Rename native walk/run actions before clearing active pose!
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
    reset_pose(arm)

    # 2. Import hoodie-teen_rigged ONLY for winter denim jeans + chunky white sneakers!
    before_h = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CHAR_DIR, "grab3d_hoodie_teen_rigged.glb"))
    imp_h = [o for o in bpy.data.objects if o not in before_h]
    for o in list(imp_h):
        if "icosphere" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)
            imp_h.remove(o)
    arm_hood = next(o for o in imp_h if o.type == "ARMATURE")
    mesh_lower = next(o for o in imp_h if o.type == "MESH")
    mesh_lower.name = "Hero_WinterJeansShoes"
    # Delete extra duplicate walk/run actions imported from hoodie-teen
    for a in list(bpy.data.actions):
        if a not in (act_walk, act_run):
            bpy.data.actions.remove(a, do_unlink=True)
    if arm_hood.animation_data:
        arm_hood.animation_data_clear()
    reset_pose(arm_hood)

    downscale_all_images_on_mesh(mesh_upper, 1024)
    downscale_all_images_on_mesh(mesh_lower, 1024)

    # Brighten & warm up upper face/hair/sweater diffuse texture gently
    img_u = get_basecolor_image(mesh_upper)
    w_u, h_u = img_u.size
    px_u = np.array(img_u.pixels[:], dtype=np.float32).reshape((h_u, w_u, 4))
    rgb_u = px_u[:, :, :3]
    rgb_u = np.clip((rgb_u ** 0.84) + 0.03 * (1.0 - rgb_u), 0.0, 1.0)
    lum_u = 0.299 * rgb_u[:, :, 0] + 0.587 * rgb_u[:, :, 1] + 0.114 * rgb_u[:, :, 2]
    px_u[:, :, :3] = np.clip(lum_u[:, :, None] + (rgb_u - lum_u[:, :, None]) * 1.15, 0.0, 1.0)
    img_u.pixels[:] = px_u.ravel()
    img_u.update()

    img_l = get_basecolor_image(mesh_lower)
    w_l, h_l = img_l.size
    px_l = np.array(img_l.pixels[:], dtype=np.float32).reshape((h_l, w_l, 4))
    rgb_l = np.clip((px_l[:, :, :3] ** 0.86) + 0.02 * (1.0 - px_l[:, :, :3]), 0.0, 1.0)
    px_l[:, :, :3] = rgb_l
    img_l.pixels[:] = px_l.ravel()
    img_l.update()

    # 3. Trim mesh_upper: remove summer cargo shorts + bare calves + orange-trimmed sneakers,
    #    KEEP 100% of Head, Hair, Crewneck Sweater, Arms, Wrists & Sculpted Hands!
    #    AND sculpt forearm geometry into cozy long winter sweater sleeves mapped to the blue sweater UV patch!
    mw_u = mesh_upper.matrix_world
    inv_u = mw_u.inverted()
    vg_u = {vg.index: vg.name for vg in mesh_upper.vertex_groups}

    bm_u = bmesh.new()
    bm_u.from_mesh(mesh_upper.data)
    bm_u.verts.ensure_lookup_table()
    bm_u.normal_update()
    uv_u = bm_u.loops.layers.uv.active

    # Clean blue sweater UV patch on img_u: ux in [0.431..0.451], uy in [0.228..0.248]
    SW_U0, SW_U1 = 0.432, 0.450
    SW_V0, SW_V1 = 0.229, 0.247

    sh_L = Vector((0.157, 0.044, 1.259))
    wr_L = Vector((0.441, -0.029, 0.928))
    axis_L = wr_L - sh_L
    len_L2 = axis_L.length_squared

    sh_R = Vector((-0.153, 0.045, 1.263))
    wr_R = Vector((-0.445, -0.030, 0.928))
    axis_R = wr_R - sh_R
    len_R2 = axis_R.length_squared

    def arm_progress(pw):
        if pw.x > 0.14 and pw.z > 0.80:
            return (pw - sh_L).dot(axis_L) / len_L2
        if pw.x < -0.14 and pw.z > 0.80:
            return (pw - sh_R).dot(axis_R) / len_R2
        return -1.0

    del_u = []
    neck_piv = Vector((0.0, -0.002, 1.305))
    for v in bm_u.verts:
        pw = mw_u @ v.co
        # Keep hands & arms (|x| > 0.24 and z > 0.78)
        is_arm_or_hand = abs(pw.x) > 0.24 and pw.z > 0.78
        is_shirt = False
        if not is_arm_or_hand and pw.z > 0.825 and abs(pw.x) < 0.26 and uv_u and v.link_loops:
            uv = v.link_loops[0][uv_u].uv
            ix = min(w_u - 1, max(0, int((uv.x % 1.0) * w_u)))
            iy = min(h_u - 1, max(0, int((uv.y % 1.0) * h_u)))
            cr, cg, cb = px_u[iy, ix, :3]
            if cb > cr + 0.04:
                is_shirt = True
        if pw.z < 0.895 and not is_shirt and not is_arm_or_hand:
            del_u.append(v)
            continue

        # Sculpt long winter sweater sleeve thickness + neat ribbed cuff right above wrist!
        t_a = arm_progress(pw)
        if 0.22 <= t_a <= 0.935:
            n_world = (mw_u.to_3x3() @ v.normal).normalized()
            cuff_bump = 0.0032 * math.exp(-((t_a - 0.895) / 0.035) ** 2)
            puff = (0.0052 + cuff_bump) * smoothstep(0.22, 0.34, t_a) * (1.0 - smoothstep(0.905, 0.938, t_a))
            pw = pw + n_world * puff
            v.co = inv_u @ pw
        elif pw.z > 1.305 and abs(pw.x) < 0.22:
            # Subtle 1.09x stylized head/hair proportion boost for crisp 3rd-person readability & charm!
            w_hd = smoothstep(1.305, 1.365, pw.z)
            pw_scaled = neck_piv + (pw - neck_piv) * (1.0 + 0.09 * w_hd)
            v.co = inv_u @ pw_scaled

    bmesh.ops.delete(bm_u, geom=del_u, context="VERTS")

    # Remap bare upper-arm/forearm faces (0.24 <= t_arm <= 0.925) onto the clean sweater UV block!
    if uv_u:
        for f in bm_u.faces:
            ts = [arm_progress(mw_u @ v.co) for v in f.verts]
            avg_t = sum(ts) / len(ts)
            if 0.23 <= avg_t <= 0.922 and max(ts) < 0.945:
                for l in f.loops:
                    pw = mw_u @ l.vert.co
                    ang = (math.atan2(pw.y, pw.z - 1.08) / (2.0 * math.pi)) % 1.0
                    t_clamped = max(0.0, min(1.0, (avg_t - 0.23) / 0.70))
                    l[uv_u].uv = (
                        SW_U0 + ang * (SW_U1 - SW_U0),
                        SW_V0 + t_clamped * (SW_V1 - SW_V0),
                    )

    # Add signature white wireless earbud on Left Ear (matching user's uploaded photo!)
    bm_ear = bmesh.new()
    res_e = bmesh.ops.create_uvsphere(bm_ear, u_segments=10, v_segments=8, radius=0.0085)
    ear_pos = neck_piv + (Vector((0.086, -0.012, 1.452)) - neck_piv) * 1.09
    for v in res_e["verts"]:
        # Stem + bud shape
        p = Vector((v.co.x * 0.75, v.co.y * 0.95, v.co.z * 1.65))
        if p.z < 0:
            p.x *= 0.55
            p.y *= 0.55
        v.co = inv_u @ (ear_pos + p)
    # Find a pure white texel on img_u (eye sclera / sneaker highlight) or paint 4x4 white corner at (0,0)
    px_u[0:4, 0:4, :3] = 0.96
    px_u[0:4, 0:4, 3] = 1.0
    img_u.pixels[:] = px_u.ravel()
    img_u.update()

    ear_m = bpy.data.meshes.new("Earbud_M")
    bm_ear.to_mesh(ear_m)
    bm_ear.free()
    for p in ear_m.polygons:
        p.use_smooth = True
    uv_ear = ear_m.uv_layers.new(name=mesh_upper.data.uv_layers.active.name)
    for l in uv_ear.data:
        l.uv = (0.001, 0.001)

    bm_u.to_mesh(mesh_upper.data)
    bm_u.free()
    mesh_upper.data.update()

    ear_obj = bpy.data.objects.new("Hero_LeftEarbud", ear_m)
    sc.collection.objects.link(ear_obj)
    ear_obj.matrix_world = mesh_upper.matrix_world.copy()
    ear_obj.data.materials.append(mesh_upper.data.materials[0])
    vg_head = ear_obj.vertex_groups.new(name="Head")
    vg_head.add(list(range(len(ear_m.vertices))), 1.0, "REPLACE")

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = mesh_upper
    mesh_upper.select_set(True)
    ear_obj.select_set(True)
    bpy.ops.object.join()

    # 4. Trim mesh_lower: keep ONLY pure light-blue denim jeans + chunky white sneakers (ZERO green hoodie hem!)
    mw_l = mesh_lower.matrix_world
    bm_l = bmesh.new()
    bm_l.from_mesh(mesh_lower.data)
    bm_l.verts.ensure_lookup_table()
    uv_l = bm_l.loops.layers.uv.active

    del_l = []
    for v in bm_l.verts:
        pw = mw_l @ v.co
        is_green_hem = False
        if pw.z > 0.78 and uv_l and v.link_loops:
            uv = v.link_loops[0][uv_l].uv
            ix = min(w_l - 1, max(0, int((uv.x % 1.0) * w_l)))
            iy = min(h_l - 1, max(0, int((uv.y % 1.0) * h_l)))
            cr, cg, cb = px_l[iy, ix, :3]
            if cg > cb + 0.02 and cg >= cr - 0.02:
                is_green_hem = True
        if pw.z > 0.865 or abs(pw.x) > 0.25 or is_green_hem:
            del_l.append(v)
        else:
            t_z = max(0.0, min(1.0, pw.z / 0.85))
            pw.y -= 0.044 * t_z
            pw.z += 0.012 * (t_z ** 2)
            if pw.z > 0.81:
                shrink = 1.0 - 0.08 * smoothstep(0.81, 0.865, pw.z)
                pw.x *= shrink
                pw.y *= shrink
            v.co = inv_u @ pw

    bmesh.ops.delete(bm_l, geom=del_l, context="VERTS")
    bm_l.to_mesh(mesh_lower.data)
    bm_l.free()
    mesh_lower.data.update()

    mesh_lower.parent = arm
    mesh_lower.matrix_world = mesh_upper.matrix_world.copy()
    for mod in mesh_lower.modifiers:
        if mod.type == "ARMATURE":
            mod.object = arm
    bpy.data.objects.remove(arm_hood, do_unlink=True)

    decimate_mesh_obj(mesh_upper, target_tris=18000)
    decimate_mesh_obj(mesh_lower, target_tris=12000)

    if mesh_upper.data.materials:
        mesh_upper.data.materials[0].name = "Mat_Hero_Upper"
    if mesh_lower.data.materials:
        mesh_lower.data.materials[0].name = "Mat_Hero_Lower"

    # 5. Author 10 Natural Multi-Keyframe Skeletal Actions (with Blender 5.3 Slot Fix!)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    def make_custom_action(name, keyframes_fn):
        act = bpy.data.actions.new(name=name)
        arm.animation_data_create()
        arm.animation_data.action = act
        keyframes_fn()
        arm.animation_data.action = None
        return act

    # 1) Idle (0..48, 2.0s: arms naturally relaxed down beside pockets, soft chest breath & subtle head sway!)
    def kf_idle():
        for f, br, sway in [(0, 0.0, -1.0), (12, 0.5, 0.0), (24, 1.0, 1.0), (36, 0.5, 0.0), (48, 0.0, -1.0)]:
            reset_pose(arm)
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5 + 1.2 * br))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5 - 1.2 * br))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-3.0 + 1.5 * sway))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-3.0 - 1.5 * sway))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-11.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-11.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-1.6 * br))
            rotate_pose_bone_world(arm, "Spine02", (0, -1, 0), math.radians(1.2 * sway))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(3.2 * sway))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(1.8 * (br - 0.5)))
            translate_pose_bone_world(arm, "Hips", (0.004 * sway, 0, 0.008 * br))
            key_all_pose_bones(arm, f)

    # 2) Sit_Chair_Idle (0..36, 1.5s: natural chair/coaster/train/sled seated posture!)
    def kf_sit_chair():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.03, -0.35))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-88))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-88))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, 0, 1), math.radians(6))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, 0, 1), math.radians(-6))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(82))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(82))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-6))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(-6))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-42 - 1.5 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-42 - 1.5 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-26))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-26))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(3.5 * (br - 0.5)))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(2.2 * br))
            key_all_pose_bones(arm, f)

    # 3) Ride_Horse_Idle (0..36, 1.5s: DEDICATED Carousel Horse Astride Saddle Pose — legs straddling saddle naturally!)
    def kf_ride_horse():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.01, -0.24 + 0.008 * br))
            # Natural 15-deg thigh abduction across the horse saddle + 58-deg knee bend + slight inward shin hug!
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, -1, 0), math.radians(15))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, -1, 0), math.radians(-15))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-44))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-44))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(58))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(58))
            rotate_pose_bone_world(arm, "LeftLeg", (0, -1, 0), math.radians(-7))
            rotate_pose_bone_world(arm, "RightLeg", (0, -1, 0), math.radians(7))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-8))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(-8))
            # Hands reaching forward & inward to hold the golden carousel pole!
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-16))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(16))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-48 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-48 - 2.0 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-28))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-28))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-16))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(16))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-2.5 * br))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(2.5 * br))
            key_all_pose_bones(arm, f)

    # 4) Jump_Start (0..10), Jump_Idle (0..24), Jump_Land (0..12)
    def kf_jump_start():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.09))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-30))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-30))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(46))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(46))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(16))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(24))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(24))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, 0.04))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-42))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-12))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(48))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(28))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-8))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(8))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-78))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-62))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-24))
        key_all_pose_bones(arm, 10)

    def kf_jump_idle():
        for f, ph in [(0, 0.0), (12, 1.0), (24, 0.0)]:
            reset_pose(arm)
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-38 - 6 * ph))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-16 + 6 * ph))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(48))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(36))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-6))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(6))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-64 - 8 * ph))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-58 + 8 * ph))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-26))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-26))
            key_all_pose_bones(arm, f)

    def kf_jump_land():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.11))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(46))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(46))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-14))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(14))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-18))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-11))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-11))
        key_all_pose_bones(arm, 12)

    # 5) Cheer (0..36, joyful two-arm celebration wave!)
    def kf_cheer():
        for f, sgn, lift in [(0, 0.0, 0.0), (8, 1.0, 1.0), (16, -1.0, 1.0), (24, 1.0, 1.0), (36, 0.0, 0.0)]:
            reset_pose(arm)
            if lift < 0.5:
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
                rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-11))
                rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-11))
            else:
                rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-142))
                rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-142))
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(14 + 16 * sgn))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-14 + 16 * sgn))
                rotate_pose_bone_world(arm, "LeftForeArm", (0, -1, 0), math.radians(18 * sgn))
                rotate_pose_bone_world(arm, "RightForeArm", (0, -1, 0), math.radians(18 * sgn))
                rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-8))
                translate_pose_bone_world(arm, "Hips", (0, 0, 0.045))
            key_all_pose_bones(arm, f)

    # 6) Interact (0..20, crisp right-arm snowball throw & friendly wave!)
    def kf_interact():
        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
        key_all_pose_bones(arm, 0)

        # Wind up
        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-25))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-118))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-12))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-42))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(18))
        key_all_pose_bones(arm, 6)

        # Release / throw forward
        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(18))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(10))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-82))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-8))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(-16))
        rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(8))
        key_all_pose_bones(arm, 12)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-11))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-11))
        key_all_pose_bones(arm, 20)

    all_actions = [
        act_walk,
        act_run,
        make_custom_action("Idle", kf_idle),
        make_custom_action("Sit_Chair_Idle", kf_sit_chair),
        make_custom_action("Ride_Horse_Idle", kf_ride_horse),
        make_custom_action("Jump_Start", kf_jump_start),
        make_custom_action("Jump_Idle", kf_jump_idle),
        make_custom_action("Jump_Land", kf_jump_land),
        make_custom_action("Cheer", kf_cheer),
        make_custom_action("Interact", kf_interact),
    ]
    reset_pose(arm)
    bpy.ops.object.mode_set(mode="OBJECT")

    for act in all_actions:
        if act:
            push_action_to_nla_blender5(arm, act, act.name)

    hero_out = os.path.join(WEB_ASSETS_DIR, "player_hero.glb")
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
        print(f"EXPORTED V16 HERO GLB: {out_p} ({os.path.getsize(out_p)/1024:.1f} KB)")


# ==============================================================================
# PART 2: Build Royal Crimson Sleigh, Expressive Rosy Santa & Dual-Jointed Cervids!
# ==============================================================================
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
        eb.tail = Vector(h_xyz) + Vector((0.0, 0.0, 0.20))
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


def grade_santa_diffuse(mesh_obj):
    downscale_all_images_on_mesh(mesh_obj, 1024)
    img = get_basecolor_image(mesh_obj)
    if not img:
        return
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    r, g, b = px[:, :, 0], px[:, :, 1], px[:, :, 2]
    maxc = np.maximum(np.maximum(r, g), b)
    minc = np.minimum(np.minimum(r, g), b)
    sat = (maxc - minc) / np.maximum(1e-4, maxc)

    # 1) Red velvet coat & hat: rich festive crimson without muddy black shadows
    is_red = (r > g * 1.35) & (r > b * 1.35) & (r > 0.06)
    r_new = np.where(is_red, np.clip((r ** 0.68) * 1.12 + 0.05, 0.0, 1.0), r)
    g_new = np.where(is_red, np.clip((g ** 0.85) * 0.78 + 0.01, 0.0, 1.0), g)
    b_new = np.where(is_red, np.clip((b ** 0.85) * 0.78 + 0.01, 0.0, 1.0), b)

    # 2) White fur trim & fluffy beard: crisp snow-cream white (zero grey muddiness!)
    is_white = (~is_red) & (sat < 0.22) & (maxc > 0.24)
    r_new = np.where(is_white, np.clip((r ** 0.56) * 1.04 + 0.06, 0.0, 1.0), r_new)
    g_new = np.where(is_white, np.clip((g ** 0.57) * 1.03 + 0.055, 0.0, 1.0), g_new)
    b_new = np.where(is_white, np.clip((b ** 0.59) * 1.01 + 0.05, 0.0, 1.0), b_new)

    # 3) Face skin & gold buckle: gentle warm lift while keeping dark eyes/brows/boots crisp!
    is_other = (~is_red) & (~is_white) & (maxc > 0.08)
    r_new = np.where(is_other, np.clip((r ** 0.80) + 0.025, 0.0, 1.0), r_new)
    g_new = np.where(is_other, np.clip((g ** 0.82) + 0.020, 0.0, 1.0), g_new)
    b_new = np.where(is_other, np.clip((b ** 0.84) + 0.015, 0.0, 1.0), b_new)

    px[:, :, 0], px[:, :, 1], px[:, :, 2] = r_new, g_new, b_new
    img.pixels[:] = px.ravel()
    img.update()


def build_refined_santa(col, prefix, seated=False):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_santa_rigged_m.glb"))
    imp = [o for o in bpy.data.objects if o not in before]
    arm_src = next(o for o in imp if o.type == "ARMATURE")
    char_mesh = next(o for o in imp if o.type == "MESH" and "char" in o.name.lower())
    for o in imp:
        if o not in (arm_src, char_mesh):
            bpy.data.objects.remove(o, do_unlink=True)

    grade_santa_diffuse(char_mesh)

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
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-46))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-30))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (0, 0, 1), math.radians(-16))
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-98))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-16))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-38))
    else:
        # Warm natural welcoming pose: left hand relaxed near coat front, right arm bent in a friendly wave!
        rotate_pose_bone_world(arm_src, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-16))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-26))
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-78))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-22))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-52))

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
            ("Santa_Arm_Wave", "Santa_Body_Root", (-0.23, 0.0, 1.30)),
        ]

        def w_fn(co):
            wh = smoothstep(1.32, 1.48, co.z) * (1.0 - smoothstep(-0.18, -0.30, co.x))
            wa = smoothstep(-0.18, -0.30, co.x) * smoothstep(1.02, 1.22, co.z)
            wb = max(0.0, 1.0 - wh - wa)
            return {"Santa_Body_Root": wb, "Santa_Head_Pivot": wh, "Santa_Arm_Wave": wa}
    else:
        bdefs = [
            ("PlazaSanta_Body_Root", None, (0.0, 0.0, 0.90)),
            ("PlazaSanta_Head_Pivot", "PlazaSanta_Body_Root", (0.0, -0.01, 1.40)),
            ("PlazaSanta_Arm_L", "PlazaSanta_Body_Root", (0.23, 0.01, 1.31)),
            ("PlazaSanta_Arm_R", "PlazaSanta_Body_Root", (-0.23, 0.01, 1.31)),
            ("PlazaSanta_ForeArm_R", "PlazaSanta_Arm_R", (-0.42, -0.10, 1.42)),
        ]

        def w_fn(co):
            wh = smoothstep(1.35, 1.50, co.z) * (1.0 - smoothstep(0.18, 0.30, abs(co.x)))
            wl = smoothstep(0.19, 0.32, co.x) * smoothstep(0.88, 1.18, co.z)
            wr_total = smoothstep(-0.19, -0.30, co.x) * smoothstep(1.02, 1.22, co.z)
            wfr = wr_total * smoothstep(-0.36, -0.48, co.x)
            wr = max(0.0, wr_total - wfr)
            wb = max(0.0, 1.0 - wh - wl - wr - wfr)
            return {
                "PlazaSanta_Body_Root": wb,
                "PlazaSanta_Head_Pivot": wh,
                "PlazaSanta_Arm_L": wl,
                "PlazaSanta_Arm_R": wr,
                "PlazaSanta_ForeArm_R": wfr,
            }

    arm_new = create_world_aligned_armature(f"{prefix}_Armature", col, root_grp, bdefs)
    bind_mesh_to_armature(char_mesh, arm_new, w_fn)
    return root_grp


def add_festive_bell_collar(col, arm_obj, neck_center, radius_xy, tilt_rad, collar_rgb, prefix):
    """Adds a festive velvet harness collar + 3 golden sleigh bells around the cervid's neck!"""
    m_collar = bpy.data.materials.new(f"Mat_{prefix}_VelvetCollar")
    m_collar.use_nodes = True
    bsdf_c = next(n for n in m_collar.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(bsdf_c, ["Base Color"], (*collar_rgb, 1.0))
    set_bsdf(bsdf_c, ["Roughness"], 0.72)

    m_gold = bpy.data.materials.new(f"Mat_{prefix}_SleighBells")
    m_gold.use_nodes = True
    bsdf_g = next(n for n in m_gold.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(bsdf_g, ["Base Color"], (0.98, 0.78, 0.28, 1.0))
    set_bsdf(bsdf_g, ["Metallic"], 0.78)
    set_bsdf(bsdf_g, ["Roughness"], 0.24)
    set_bsdf(bsdf_g, ["Emission Color", "Emission"], (1.0, 0.76, 0.24, 1.0))
    set_bsdf(bsdf_g, ["Emission Strength"], 0.35)

    # Snug festive velvet chest pendant + 3 golden sleigh bells nestled on the front chest fur!
    rx, ry = radius_xy
    strap_pos = neck_center + Vector((0.0, -(ry * 0.58), -0.065))
    bm_c = bmesh.new()
    res_p = bmesh.ops.create_uvsphere(bm_c, u_segments=14, v_segments=10, radius=0.046)
    for v in res_p["verts"]:
        v.co = strap_pos + Vector((v.co.x * 2.0, v.co.y * 0.42, v.co.z * 0.62))
    cm = bpy.data.meshes.new(f"{prefix}_Collar_M")
    bm_c.to_mesh(cm)
    bm_c.free()
    for p in cm.polygons:
        p.use_smooth = True
    c_obj = bpy.data.objects.new(f"{prefix}_FestiveCollar", cm)
    c_obj.data.materials.append(m_collar)
    col.objects.link(c_obj)
    bind_mesh_to_armature(c_obj, arm_obj, lambda _co: {f"{prefix}_Body": 0.72, f"{prefix}_HeadPivot": 0.28})

    bm_b = bmesh.new()
    for dx, dz, b_rad in [(0.0, -0.028, 0.036), (-0.062, -0.015, 0.026), (0.062, -0.015, 0.026)]:
        b_pos = strap_pos + Vector((dx, -0.022, dz))
        res = bmesh.ops.create_uvsphere(bm_b, u_segments=12, v_segments=8, radius=b_rad)
        for v in res["verts"]:
            v.co = v.co + b_pos
    bm = bpy.data.meshes.new(f"{prefix}_Bells_M")
    bm_b.to_mesh(bm)
    bm_b.free()
    for p in bm.polygons:
        p.use_smooth = True
    b_obj = bpy.data.objects.new(f"{prefix}_GoldenBells", bm)
    b_obj.data.materials.append(m_gold)
    col.objects.link(b_obj)
    bind_mesh_to_armature(b_obj, arm_obj, lambda _co: {f"{prefix}_Body": 0.72, f"{prefix}_HeadPivot": 0.28})


def build_dual_joint_cervid(col, glb_name, root_name, bone_prefix, target_height=1.88, spine_yaw_fix=0.0, straighten_head_yaw=0.0, is_reindeer=True):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, glb_name))
    imp = [o for o in bpy.data.objects if o not in before]
    mesh_obj = next(o for o in imp if o.type == "MESH")
    for o in imp:
        if o != mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    downscale_all_images_on_mesh(mesh_obj, 1024)
    img = get_basecolor_image(mesh_obj)
    if img:
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
        rgb = px[:, :, :3]
        gamma = 0.58 if is_reindeer else 0.50
        lift = 0.075 if is_reindeer else 0.105
        rgb = np.clip((rgb ** gamma) + lift * (1.0 - rgb), 0.0, 1.0)
        lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
        rgb = np.clip(lum[:, :, None] + (rgb - lum[:, :, None]) * 1.20, 0.0, 1.0)
        # Warm golden-chestnut tint on midtones so moose/reindeer never look cold grey-brown!
        rgb[:, :, 0] = np.clip(rgb[:, :, 0] * 1.04, 0.0, 1.0)
        rgb[:, :, 2] = np.clip(rgb[:, :, 2] * 0.94, 0.0, 1.0)
        px[:, :, :3] = rgb
        img.pixels[:] = px.ravel()
        img.update()

    decimate_mesh_obj(mesh_obj, target_tris=15500)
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
            w_h = smoothstep(-0.28 * sc_f, -0.52 * sc_f, v.co.y) * smoothstep(0.68 * sc_f, 0.95 * sc_f, v.co.z)
            if w_h > 1e-4:
                r_head = Matrix.Rotation(straighten_head_yaw * w_h, 3, "Z")
                v.co = neck_piv + r_head @ (v.co - neck_piv)

    mesh_obj.data.update()
    for mat in mesh_obj.data.materials:
        if mat:
            mat.name = f"Mat_Textured_{bone_prefix}"

    verts = [v.co for v in mesh_obj.data.vertices]
    max_h = max(v.z for v in verts)
    hip_z = 0.39 * max_h
    knee_z = 0.20 * max_h

    upper_joints = {}
    lower_joints = {}
    for qname, fx, fy in [
        ("FL", lambda x: x < 0, lambda y: y < 0),
        ("FR", lambda x: x > 0, lambda y: y < 0),
        ("BL", lambda x: x < 0, lambda y: y > 0),
        ("BR", lambda x: x > 0, lambda y: y > 0),
    ]:
        uvs_hi = [v for v in verts if 0.24 * max_h < v.z < 0.38 * max_h and fx(v.x) and fy(v.y)]
        uvs_lo = [v for v in verts if 0.12 * max_h < v.z < 0.24 * max_h and fx(v.x) and fy(v.y)]
        jx_hi = sum(v.x for v in uvs_hi) / len(uvs_hi) if uvs_hi else (-0.15 if "L" in qname else 0.15)
        jy_hi = sum(v.y for v in uvs_hi) / len(uvs_hi) if uvs_hi else (-0.35 if "F" in qname else 0.35)
        jx_lo = sum(v.x for v in uvs_lo) / len(uvs_lo) if uvs_lo else jx_hi
        jy_lo = sum(v.y for v in uvs_lo) / len(uvs_lo) if uvs_lo else jy_hi
        upper_joints[qname] = (jx_hi, jy_hi, hip_z)
        lower_joints[qname] = (jx_lo, jy_lo, knee_z)

    neck_joint = (0.0, -0.32 * max_h, 0.54 * max_h)
    root_grp = bpy.data.objects.new(root_name, None)
    col.objects.link(root_grp)

    b_root = f"{bone_prefix}_Body"
    b_head = f"{bone_prefix}_HeadPivot"
    bdefs = [
        (b_root, None, (0.0, 0.0, hip_z)),
        (b_head, b_root, neck_joint),
    ]
    for q in ["FL", "FR", "BL", "BR"]:
        b_up = f"{bone_prefix}_Leg_{q}"
        b_lo = f"{bone_prefix}_Shin_{q}"
        bdefs.append((b_up, b_root, upper_joints[q]))
        bdefs.append((b_lo, b_up, lower_joints[q]))

    arm_obj = create_world_aligned_armature(f"{bone_prefix}_Armature", col, root_grp, bdefs)

    def cervid_weights(co):
        wh = smoothstep(neck_joint[1] + 0.08, neck_joint[1] - 0.18, co.y) * smoothstep(0.42 * max_h, 0.58 * max_h, co.z)
        w_leg_band = (1.0 - smoothstep(hip_z - 0.08, hip_z + 0.05, co.z)) * (1.0 - wh)
        out = {b_root: 0.0, b_head: wh}
        if w_leg_band > 1e-4:
            sx = smoothstep(-0.04, 0.04, co.x)
            sy = smoothstep(-0.05, 0.08, co.y)
            w_shin_frac = 1.0 - smoothstep(knee_z - 0.04, knee_z + 0.04, co.z)
            quads = {
                "FL": w_leg_band * (1.0 - sx) * (1.0 - sy),
                "FR": w_leg_band * sx * (1.0 - sy),
                "BL": w_leg_band * (1.0 - sx) * sy,
                "BR": w_leg_band * sx * sy,
            }
            for q, wq in quads.items():
                out[f"{bone_prefix}_Leg_{q}"] = wq * (1.0 - w_shin_frac)
                out[f"{bone_prefix}_Shin_{q}"] = wq * w_shin_frac
        out[b_root] = max(0.0, 1.0 - sum(out.values()))
        return out

    mesh_obj.name = f"{bone_prefix}_SculptedMesh"
    bind_mesh_to_armature(mesh_obj, arm_obj, cervid_weights)

    # Measure neck cross-section around z = 0.50*max_h to fit the festive collar & golden sleigh bells snugly!
    neck_slice = [v for v in verts if 0.44 * max_h < v.z < 0.56 * max_h and v.y < -0.12 * max_h]
    if neck_slice:
        nx_c = 0.5 * (min(v.x for v in neck_slice) + max(v.x for v in neck_slice))
        nx_r = max(0.11, 0.52 * (max(v.x for v in neck_slice) - min(v.x for v in neck_slice)))
        ny_c = 0.5 * (min(v.y for v in neck_slice) + max(v.y for v in neck_slice))
        ny_r = max(0.13, 0.46 * (max(v.y for v in neck_slice) - min(v.y for v in neck_slice)))
        collar_c = Vector((nx_c, ny_c, 0.49 * max_h))
    else:
        nx_r, ny_r = 0.14, 0.16
        collar_c = Vector((0.0, -0.28 * max_h, 0.49 * max_h))

    add_festive_bell_collar(
        col,
        arm_obj,
        collar_c,
        (nx_r, ny_r),
        tilt_rad=math.radians(38),
        collar_rgb=(0.78, 0.08, 0.14) if is_reindeer else (0.09, 0.42, 0.22),
        prefix=bone_prefix,
    )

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


def grade_sleigh_crimson_gold(sleigh_meshes):
    """Transforms the pastel bubblegum-pink sleigh hull into classic Royal Crimson Lacquer + Champagne Gold!"""
    for m in sleigh_meshes:
        downscale_all_images_on_mesh(m, 1024)
        img = get_basecolor_image(m)
        if not img:
            continue
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
        r, g, b = px[:, :, 0], px[:, :, 1], px[:, :, 2]
        # Pastel rose/pink sleigh body has R > G * 1.35 and B >= G * 0.92 (whereas warm gold has G > B * 1.35!)
        is_pink_hull = (r > g * 1.30) & (b > g * 0.85) & (r > 0.16)
        # Preserve wood/scrollwork shading ratio while shifting to deep glossy Christmas crimson!
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        shade = np.clip(lum / 0.42, 0.32, 1.35)
        px[:, :, 0] = np.where(is_pink_hull, np.clip(0.58 * shade + 0.04, 0.0, 1.0), np.clip(r ** 0.88, 0.0, 1.0))
        px[:, :, 1] = np.where(is_pink_hull, np.clip(0.035 * shade, 0.0, 1.0), np.clip(g ** 0.88, 0.0, 1.0))
        px[:, :, 2] = np.where(is_pink_hull, np.clip(0.055 * shade, 0.0, 1.0), np.clip(b ** 0.88, 0.0, 1.0))
        img.pixels[:] = px.ravel()
        img.update()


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


if __name__ == "__main__":
    # 1. Build Perfected Player Hero (`player_hero.glb`)
    build_perfected_player_hero()

    # 2. Build Convoy + Village Pack
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col_convoy = bpy.data.collections.new("Col_Convoy_V16")
    sc.collection.children.link(col_convoy)

    reindeer_grp = build_dual_joint_cervid(
        col_convoy,
        "grab3d_reindeer_preview.glb",
        "PlushReindeer_Root",
        "Reindeer",
        target_height=1.84,
        spine_yaw_fix=0.0,
        straighten_head_yaw=math.radians(-16),
        is_reindeer=True,
    )
    moose_grp = build_dual_joint_cervid(
        col_convoy,
        "grab3d_moose_preview.glb",
        "NordicMoose_Root",
        "Moose",
        target_height=2.16,
        spine_yaw_fix=math.radians(15.3),
        straighten_head_yaw=0.0,
        is_reindeer=False,
    )

    sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
    col_convoy.objects.link(sleigh_grp)
    santa_seated = build_refined_santa(col_convoy, "Santa", seated=True)

    before_sl = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_sleigh_preview.glb"))
    imp_sl = [o for o in bpy.data.objects if o not in before_sl]
    sleigh_meshes = [o for o in imp_sl if o.type == "MESH"]
    for o in imp_sl:
        if o not in sleigh_meshes:
            bpy.data.objects.remove(o, do_unlink=True)
    grade_sleigh_crimson_gold(sleigh_meshes)

    SLEIGH_SCALE = 1.22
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
    santa_seated.scale = (0.90, 0.90, 0.90)
    smesh = next(o for o in santa_seated.children_recursive if o.type == "MESH")
    min_sz = min(v.co.z for v in smesh.data.vertices) * 0.90
    santa_seated.location = (0.0, -0.54, 0.67 - min_sz)

    for side, sname in [(-1.0, "L"), (1.0, "R")]:
        hk = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
        hk.parent = sleigh_grp
        hk.location = (side * 0.58, -1.32, 1.15)
        col_convoy.objects.link(hk)

    export_objects_glb(collect_hierarchy(reindeer_grp), os.path.join(DL_OUT_DIR, "arctic_reindeer_rigged.glb"))
    export_objects_glb(collect_hierarchy(moose_grp), os.path.join(DL_OUT_DIR, "nordic_moose_rigged.glb"))
    export_objects_glb(
        [o for o in collect_hierarchy(sleigh_grp) if not o.name.startswith("Santa")],
        os.path.join(DL_OUT_DIR, "christmas_sleigh.glb"),
    )
    export_objects_glb(list(col_convoy.all_objects), os.path.join(WEB_ASSETS_DIR, "felted_santa_convoy.glb"))

    # Update felted_village_pack.glb with Refined PlazaSanta!
    col_village = bpy.data.collections.new("Col_Village_V16")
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

    plaza_santa_grp = build_refined_santa(col_village, "PlazaSanta", seated=False)
    export_objects_glb(collect_hierarchy(plaza_santa_grp), os.path.join(DL_OUT_DIR, "santa_claus_rigged.glb"))
    export_objects_glb(list(col_village.all_objects), village_path)

    # 3. Render High-Res V16 Cast & Pose Lineup Sheet (Hero Front + Hero Astride Saddle + Plaza Santa + Crimson Sleigh + Dual-Joint Galloping Reindeer + Moose!)
    for o in col_village.all_objects:
        if o != plaza_santa_grp and o not in plaza_santa_grp.children_recursive:
            o.hide_render = True

    # Import exported player_hero.glb TWICE: once in natural Idle, once in Ride_Horse_Idle to visually verify astride pose & Idle arms!
    for idx_h, (act_target, x_pos, yaw_deg) in enumerate([("Idle", -5.5, 14), ("Ride_Horse_Idle", -4.0, 24)]):
        bh = set(bpy.data.objects)
        acts_before = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=os.path.join(WEB_ASSETS_DIR, "player_hero.glb"))
        ih = [o for o in bpy.data.objects if o not in bh]
        new_acts = [a for a in bpy.data.actions if a not in acts_before]
        ha = next(o for o in ih if o.type == "ARMATURE")
        act_found = next((a for a in new_acts if a.name.startswith(act_target)), None)
        if act_found:
            ha.animation_data_create()
            ha.animation_data.action = act_found
            if len(act_found.slots) > 0:
                ha.animation_data.action_slot = act_found.slots[0]
            sc.frame_set(12)
        hw = bpy.data.objects.new(f"HeroWrap_{idx_h}", None)
        sc.collection.objects.link(hw)
        for o in ih:
            if o.parent is None:
                o.parent = hw
        hw.location = (x_pos, -0.8, 0.24 if "Horse" in act_target else 0.0)
        hw.rotation_euler = (0, 0, math.radians(yaw_deg))

    plaza_santa_grp.location = (-2.5, -0.6, 0.0)
    plaza_santa_grp.rotation_euler = (0, 0, math.radians(10))

    sleigh_grp.location = (0.1, 0.3, 0.0)
    sleigh_grp.rotation_euler = (0, 0, math.radians(-42))

    # Pose Reindeer with dual-joint knee/hock bend to verify lifelike gallop!
    r_arm = next(o for o in reindeer_grp.children if o.type == "ARMATURE")
    bpy.context.view_layer.objects.active = r_arm
    bpy.ops.object.mode_set(mode="POSE")
    for bn, ang in [
        ("Reindeer_Leg_FL", 0.52),
        ("Reindeer_Shin_FL", -0.68),
        ("Reindeer_Leg_FR", -0.32),
        ("Reindeer_Shin_FR", -0.25),
        ("Reindeer_Leg_BL", -0.48),
        ("Reindeer_Shin_BL", 0.45),
        ("Reindeer_Leg_BR", 0.38),
        ("Reindeer_Shin_BR", 0.52),
    ]:
        r_arm.pose.bones[bn].rotation_mode = "XYZ"
        r_arm.pose.bones[bn].rotation_euler = (ang, 0, 0)
    bpy.ops.object.mode_set(mode="OBJECT")

    reindeer_grp.location = (2.5, -0.5, 0.24)
    reindeer_grp.rotation_euler = (math.radians(-8), 0, math.radians(-46))

    moose_grp.location = (4.6, 0.1, 0.0)
    moose_grp.rotation_euler = (0, 0, math.radians(-36))

    bpy.ops.mesh.primitive_plane_add(size=32, location=(0, 0, 0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QC_SnowFloor")
    fmat.use_nodes = True
    set_bsdf(next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), ["Base Color"], (0.88, 0.92, 0.97, 1.0))
    floor.data.materials.append(fmat)

    cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
    sc.collection.objects.link(cam)
    cam.location = (-0.25, -9.2, 1.85)
    cam.rotation_euler = (math.radians(82), 0, 0)
    cam.data.lens = 25
    sc.camera = cam

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-24))
    sun.data.energy = 3.8
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(68), 0, math.radians(148))
    fill.data.energy = 2.0

    w_bg = bpy.data.worlds.new("NightW")
    sc.world = w_bg
    w_bg.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.16, 0.28, 1.0)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1860
    sc.render.resolution_y = 680
    qc_path = os.path.join(ART_DIR, "v16_perfected_cast_and_poses_qc.png")
    sc.render.filepath = qc_path
    bpy.ops.render.render(write_still=True)
    print("V16_CAST_COMPLETE:", qc_path)
