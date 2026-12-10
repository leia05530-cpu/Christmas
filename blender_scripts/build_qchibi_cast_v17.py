r"""
v17.0 Q版大头潮玩比例全角色与圣诞老人精雕管线 (build_qchibi_cast_v17.py)
学习借鉴 YT-smart/christmas-card-skill 的超萌大头 Q 版圣诞老人 (`santa.jpg`) 与玩偶比例美学：
1. 玩家操控主角 (`player_hero.glb`) 升级为 ~2.75 头身精致大头 Q 版潮玩少年：
   - 大头灵动五官 + 蓬松栗棕碎盖 + 左耳无线白耳机 + 无背包圆领冬日针织长袖毛衣(带立体罗纹袖口) + 修身牛仔短长裤 + 饱满厚底小白鞋；
   - 采用“网格 + 骨骼静息态同步 C¹ 映射”（保留厚底小白鞋饱满度、缩短大小腿与躯干、按 `Head` 蒙皮权重无痕放大头颈、缩短手臂轴向并保持双手圆润），关节中心 0.0mm 误差；
   - 全新烘焙全套 11 组 Q 版鲜活多帧骨骼动画：
     `Idle`、`Walking_A` (Q版欢快小碎步)、`Running_A` (Q版迈步奔跑)、`Sit_Chair_Idle` (小火车/过山车/摩天轮端坐)、
     `Ride_Horse_Idle` (旋转木马跨鞍踩镫)、`Sit_Sled_Idle` (极光雪橇前伸乘骑)、
     `Jump_Start`、`Jump_Idle`、`Jump_Land`、`Cheer`、`Interact`。
2. 广场迎宾圣诞老人 (`PlazaSanta_Group`) 与皇家雪橇圣诞老人 (`Santa_Group`) 同步升级为 ~2.6 头身圆润大头 Q 版圣诞老人：
   - 完美呼应 `christmas-card-skill` 中 `santa.jpg` 的大头白胡须、鲜亮红绒帽、宽金扣腰带与圆头黑短靴比例，支持右手小臂欢快招手！
3. 保留皇家朱红鎏金雪橇与双关节折膝飞驰北极驯鹿、阔角驼鹿，全角色画风 100% 统一和谐。
"""
import os
import math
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


def make_piecewise_z_mapper(z_ankle, z_hip, z_neck, leg_scale=0.64, torso_scale=0.80, z_head=None, neck_len_scale=None):
    """Smooth piecewise vertical mapping that preserves chunky shoe height while shortening legs, torso & optionally neck!"""
    def map_z(z):
        if z <= z_ankle:
            return z
        if z <= z_hip:
            return z_ankle + (z - z_ankle) * leg_scale
        z_hip_new = z_ankle + (z_hip - z_ankle) * leg_scale
        if z <= z_neck:
            return z_hip_new + (z - z_hip) * torso_scale
        z_neck_new = z_hip_new + (z_neck - z_hip) * torso_scale
        if z_head is not None and neck_len_scale is not None:
            if z <= z_head:
                return z_neck_new + (z - z_neck) * neck_len_scale
            z_head_new = z_neck_new + (z_head - z_neck) * neck_len_scale
            return z_head_new + (z - z_head)
        return z_neck_new + (z - z_neck)
    return map_z


def apply_qchibi_rest_proportion(
    arm_obj,
    meshes,
    z_ankle=0.15,
    z_hip=0.88,
    z_neck=1.30,
    leg_scale=0.64,
    torso_scale=0.80,
    torso_plump_xy=1.07,
    arm_len_scale=0.76,
    head_scale=1.48,
    neck_len_scale=None,
    head_scale_xyz=None,
):
    """
    Applies a synchronized Q-Chibi proportion warp to BOTH mesh vertices (using skinning group weights
    so hanging beards/collars/hair stay 100% seamless!) AND armature EditBones!
    """
    bpy.context.view_layer.update()
    mw_arm = arm_obj.matrix_world.copy()
    inv_arm = mw_arm.inverted()

    b_neck = arm_obj.data.bones.get("neck") or arm_obj.data.bones.get("Neck")
    b_head = arm_obj.data.bones.get("Head") or arm_obj.data.bones.get("head")
    b_larm = arm_obj.data.bones.get("LeftArm")
    b_rarm = arm_obj.data.bones.get("RightArm")

    neck_old = mw_arm @ (b_neck.head_local if b_neck else b_head.head_local)
    head_old = mw_arm @ b_head.head_local
    sh_L_old = mw_arm @ b_larm.head_local
    sh_R_old = mw_arm @ b_rarm.head_local

    z_head_piv = head_old.z if neck_len_scale is not None else None
    map_z = make_piecewise_z_mapper(z_ankle, z_hip, z_neck, leg_scale, torso_scale, z_head=z_head_piv, neck_len_scale=neck_len_scale)
    neck_new = Vector((neck_old.x * torso_plump_xy, neck_old.y * torso_plump_xy, map_z(neck_old.z)))
    head_new = Vector((head_old.x * torso_plump_xy, head_old.y * torso_plump_xy, map_z(head_old.z)))
    sh_L_new = Vector((sh_L_old.x * torso_plump_xy, sh_L_old.y * torso_plump_xy, map_z(sh_L_old.z)))
    sh_R_new = Vector((sh_R_old.x * torso_plump_xy, sh_R_old.y * torso_plump_xy, map_z(sh_R_old.z)))

    hs_x, hs_y, hs_z = head_scale_xyz if head_scale_xyz is not None else (head_scale, head_scale, head_scale)
    piv_old = head_old if neck_len_scale is not None else neck_old
    piv_new = head_new if neck_len_scale is not None else neck_new

    head_bones = {"Head", "head", "head_end", "headfront"}
    neck_bones = {"neck", "Neck"}
    l_arm_bones = {"LeftArm", "LeftForeArm", "LeftHand"}
    r_arm_bones = {"RightArm", "RightForeArm", "RightHand"}

    def warp_body_point(pw):
        # Base body/leg/neck mapping (preserves chunky shoes z <= z_ankle, plumps torso gently, shortens neck if set)
        t_plump = smoothstep(0.18, 0.78, pw.z)
        if neck_len_scale is not None and pw.z > z_neck:
            # Slightly thicken neck XY by 1.12x so it transitions cutely into the big chibi head!
            t_nk = smoothstep(z_neck, head_old.z, pw.z)
            k_xy = (1.0 + (torso_plump_xy - 1.0) * t_plump) * (1.0 + 0.14 * t_nk)
        else:
            k_xy = 1.0 + (torso_plump_xy - 1.0) * t_plump
        return Vector((pw.x * k_xy, pw.y * k_xy, map_z(pw.z)))

    def warp_point_with_weights(pw, w_head, w_larm, w_rarm):
        p_body = warp_body_point(pw)
        dh = pw - piv_old
        p_head = piv_new + Vector((dh.x * hs_x, dh.y * hs_y, dh.z * hs_z))
        p_larm = sh_L_new + (pw - sh_L_old) * arm_len_scale
        p_rarm = sh_R_new + (pw - sh_R_old) * arm_len_scale

        w_tot = w_head + w_larm + w_rarm
        if w_tot > 1.0:
            w_head /= w_tot
            w_larm /= w_tot
            w_rarm /= w_tot
            w_tot = 1.0
        w_b = 1.0 - w_tot
        return p_body * w_b + p_head * w_head + p_larm * w_larm + p_rarm * w_rarm

    # 1) Warp all mesh vertices using exact bone group weights!
    for m_obj in meshes:
        mw_m = m_obj.matrix_world.copy()
        inv_m = mw_m.inverted()
        vg_map = {vg.index: vg.name for vg in m_obj.vertex_groups}
        for v in m_obj.data.vertices:
            pw = mw_m @ v.co
            wh = 0.0
            wla = 0.0
            wra = 0.0
            for g in v.groups:
                bn = vg_map.get(g.group, "")
                if bn in head_bones:
                    wh += g.weight
                elif bn in neck_bones:
                    wh += g.weight * (0.12 if neck_len_scale is not None else 0.45)
                elif bn in l_arm_bones or bn.startswith("LeftHand"):
                    wla += g.weight
                elif bn in r_arm_bones or bn.startswith("RightHand"):
                    wra += g.weight
            pw_new = warp_point_with_weights(pw, wh, wla, wra)
            if pw.z < 0.03:
                pw_new.z = max(0.0, pw_new.z)
            v.co = inv_m @ pw_new
        m_obj.data.update()

    # 2) Warp all EditBones on arm_obj identically so every joint matches 0.0mm!
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in arm_obj.data.edit_bones:
        bn = eb.name
        wh = 1.0 if bn in head_bones else ((0.0 if neck_len_scale is not None else 0.25) if bn in neck_bones else 0.0)
        wla = 1.0 if (bn in l_arm_bones or bn.startswith("LeftHand")) else 0.0
        wra = 1.0 if (bn in r_arm_bones or bn.startswith("RightHand")) else 0.0

        hw = mw_arm @ eb.head
        tw = mw_arm @ eb.tail
        bone_len_w = (tw - hw).length
        hw_new = warp_point_with_weights(hw, wh, wla, wra)
        if bone_len_w > 0.65:
            dir_w = (tw - hw).normalized()
            scale_dir = hs_z if wh > 0.5 else (arm_len_scale if (wla + wra) > 0.5 else leg_scale)
            tw_new = hw_new + dir_w * (bone_len_w * scale_dir)
        else:
            tw_new = warp_point_with_weights(tw, wh, wla, wra)
            if (tw_new - hw_new).length < 1e-4:
                tw_new = hw_new + Vector((0, 0, 0.04))
        eb.head = inv_arm @ hw_new
        eb.tail = inv_arm @ tw_new
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


# ==============================================================================
# PART 1: Build Exquisite Q-Chibi Teen Hero (`player_hero.glb`, ~2.75 heads tall!)
# ==============================================================================
def build_qchibi_player_hero():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 24

    bpy.ops.import_scene.gltf(filepath=os.path.join(CHAR_DIR, "grab3d_teen-character_rigged.glb"))
    for o in list(bpy.data.objects):
        if "icosphere" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)

    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    mesh_upper = next(o for o in bpy.data.objects if o.type == "MESH")
    mesh_upper.name = "Hero_UpperAndHead"

    if arm.animation_data:
        arm.animation_data_clear()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a, do_unlink=True)
    reset_pose(arm)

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
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a, do_unlink=True)
    if arm_hood.animation_data:
        arm_hood.animation_data_clear()
    reset_pose(arm_hood)

    downscale_all_images_on_mesh(mesh_upper, 1024)
    downscale_all_images_on_mesh(mesh_lower, 1024)

    img_u = get_basecolor_image(mesh_upper)
    w_u, h_u = img_u.size
    px_u = np.array(img_u.pixels[:], dtype=np.float32).reshape((h_u, w_u, 4))
    rgb_u = px_u[:, :, :3]
    rgb_u = np.clip((rgb_u ** 0.82) + 0.035 * (1.0 - rgb_u), 0.0, 1.0)
    lum_u = 0.299 * rgb_u[:, :, 0] + 0.587 * rgb_u[:, :, 1] + 0.114 * rgb_u[:, :, 2]
    px_u[:, :, :3] = np.clip(lum_u[:, :, None] + (rgb_u - lum_u[:, :, None]) * 1.18, 0.0, 1.0)
    px_u[0:4, 0:4, :3] = 0.96
    px_u[0:4, 0:4, 3] = 1.0
    img_u.pixels[:] = px_u.ravel()
    img_u.update()

    img_l = get_basecolor_image(mesh_lower)
    w_l, h_l = img_l.size
    px_l = np.array(img_l.pixels[:], dtype=np.float32).reshape((h_l, w_l, 4))
    rgb_l = np.clip((px_l[:, :, :3] ** 0.85) + 0.025 * (1.0 - px_l[:, :, :3]), 0.0, 1.0)
    px_l[:, :, :3] = rgb_l

    mw_l = mesh_lower.matrix_world.copy()
    uv_layer_l = mesh_lower.data.uv_layers.active
    denim_samples = []
    if uv_layer_l:
        for poly in mesh_lower.data.polygons:
            v0 = mw_l @ mesh_lower.data.vertices[poly.vertices[0]].co
            if 0.55 <= v0.z <= 0.71 and abs(v0.x) < 0.22:
                uv0 = uv_layer_l.data[poly.loop_start].uv
                ix = min(w_l - 1, max(0, int((uv0.x % 1.0) * w_l)))
                iy = min(h_l - 1, max(0, int((uv0.y % 1.0) * h_l)))
                c = px_l[iy, ix, :3]
                if c[2] > c[0]:
                    denim_samples.append(c)
    denim_med = np.median(np.array(denim_samples), axis=0) if denim_samples else np.array([0.52, 0.64, 0.78], dtype=np.float32)
    for dy in range(16):
        for dx in range(16):
            grain = 0.97 + 0.06 * (((dx * 7 + dy * 13) % 11) / 10.0)
            px_l[dy, dx, :3] = np.clip(denim_med * grain, 0.0, 1.0)
            px_l[dy, dx, 3] = 1.0
    img_l.pixels[:] = px_l.ravel()
    img_l.update()

    # Trim upper mesh + sculpt long winter sweater sleeves + ribbed cuffs + left wireless earbud (before Q-Chibi warp!)
    mw_u = mesh_upper.matrix_world.copy()
    inv_u = mw_u.inverted()
    bm_u = bmesh.new()
    bm_u.from_mesh(mesh_upper.data)
    bm_u.verts.ensure_lookup_table()
    bm_u.normal_update()
    uv_u = bm_u.loops.layers.uv.active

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
    for v in bm_u.verts:
        pw = mw_u @ v.co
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

        t_a = arm_progress(pw)
        if 0.24 <= t_a <= 0.905:
            n_world = (mw_u.to_3x3() @ v.normal).normalized()
            puff = 0.0052 * smoothstep(0.24, 0.36, t_a) * (1.0 - smoothstep(0.86, 0.905, t_a))
            v.co = inv_u @ (pw + n_world * puff)

    bmesh.ops.delete(bm_u, geom=del_u, context="VERTS")

    if uv_u:
        for f in bm_u.faces:
            ts = [arm_progress(mw_u @ v.co) for v in f.verts]
            avg_t = sum(ts) / len(ts)
            if 0.23 <= avg_t <= 0.918 and max(ts) < 0.942:
                for l in f.loops:
                    pw = mw_u @ l.vert.co
                    ang = (math.atan2(pw.y, pw.z - 1.08) / (2.0 * math.pi)) % 1.0
                    t_clamped = max(0.0, min(1.0, (avg_t - 0.23) / 0.69))
                    l[uv_u].uv = (
                        SW_U0 + ang * (SW_U1 - SW_U0),
                        SW_V0 + t_clamped * (SW_V1 - SW_V0),
                    )

    bm_u.to_mesh(mesh_upper.data)
    bm_u.free()
    mesh_upper.data.update()

    extra_objs = []
    bm_ear = bmesh.new()
    res_e = bmesh.ops.create_uvsphere(bm_ear, u_segments=10, v_segments=8, radius=0.0085)
    ear_pos = Vector((0.086, -0.012, 1.452))
    for v in res_e["verts"]:
        p = Vector((v.co.x * 0.75, v.co.y * 0.95, v.co.z * 1.65))
        if p.z < 0:
            p.x *= 0.55
            p.y *= 0.55
        v.co = inv_u @ (ear_pos + p)
    ear_m = bpy.data.meshes.new("Earbud_M")
    bm_ear.to_mesh(ear_m)
    bm_ear.free()
    for p in ear_m.polygons:
        p.use_smooth = True
    uv_ear = ear_m.uv_layers.new(name=mesh_upper.data.uv_layers.active.name)
    for l in uv_ear.data:
        l.uv = (0.001, 0.001)
    ear_obj = bpy.data.objects.new("Hero_LeftEarbud", ear_m)
    sc.collection.objects.link(ear_obj)
    ear_obj.matrix_world = mesh_upper.matrix_world.copy()
    ear_obj.data.materials.append(mesh_upper.data.materials[0])
    ear_obj.vertex_groups.new(name="Head").add(list(range(len(ear_m.vertices))), 1.0, "REPLACE")
    extra_objs.append(ear_obj)

    for side_name, sh_v, ax_v, bone_nm in [
        ("L", sh_L, axis_L, "LeftForeArm"),
        ("R", sh_R, axis_R, "RightForeArm"),
    ]:
        ring_pts = []
        for v in mesh_upper.data.vertices:
            pw = mw_u @ v.co
            if (pw.x > 0.14 if side_name == "L" else pw.x < -0.14) and pw.z > 0.80:
                ta = (pw - sh_v).dot(ax_v) / ax_v.length_squared
                if 0.885 <= ta <= 0.925:
                    ring_pts.append(pw)
        if ring_pts:
            center_w = sum(ring_pts, Vector((0, 0, 0))) / len(ring_pts)
            avg_rad = sum((p - center_w).length for p in ring_pts) / len(ring_pts)
            dir_u = ax_v.normalized()
            q_rot = Vector((0, 0, 1)).rotation_difference(dir_u).to_matrix().to_4x4()

            bm_c = bmesh.new()
            segs = 22
            rings = 6
            cuff_len = 0.038
            grid_v = []
            for ri in range(rings):
                u_r = ri / (rings - 1)
                z_local = (u_r - 0.5) * cuff_len
                arch = math.sin(u_r * math.pi)
                taper = 1.06 - 0.12 * u_r
                rad = avg_rad * taper + 0.0042 * arch
                row = []
                for si in range(segs):
                    ang = (si / segs) * 2.0 * math.pi
                    rib = 1.0 + 0.025 * math.cos(ang * 10.0) * arch
                    p_loc = Vector((math.cos(ang) * rad * rib, math.sin(ang) * rad * rib, z_local))
                    p_w = center_w + (q_rot @ p_loc)
                    row.append(bm_c.verts.new(inv_u @ p_w))
                grid_v.append(row)
            for ri in range(rings - 1):
                for si in range(segs):
                    sn = (si + 1) % segs
                    bm_c.faces.new((grid_v[ri][si], grid_v[ri][sn], grid_v[ri + 1][sn], grid_v[ri + 1][si]))
            bm_c.normal_update()
            cuff_m = bpy.data.meshes.new(f"Cuff_{side_name}_M")
            bm_c.to_mesh(cuff_m)
            bm_c.free()
            for p in cuff_m.polygons:
                p.use_smooth = True
            uv_c = cuff_m.uv_layers.new(name=mesh_upper.data.uv_layers.active.name)
            for idx_l in range(len(uv_c.data)):
                uv_c.data[idx_l].uv = (0.5 * (SW_U0 + SW_U1), 0.5 * (SW_V0 + SW_V1))
            cuff_obj = bpy.data.objects.new(f"Hero_Cuff_{side_name}", cuff_m)
            sc.collection.objects.link(cuff_obj)
            cuff_obj.matrix_world = mesh_upper.matrix_world.copy()
            cuff_obj.data.materials.append(mesh_upper.data.materials[0])
            cuff_obj.vertex_groups.new(name=bone_nm).add(list(range(len(cuff_m.vertices))), 1.0, "REPLACE")
            extra_objs.append(cuff_obj)

    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = mesh_upper
    mesh_upper.select_set(True)
    for eo in extra_objs:
        eo.select_set(True)
    bpy.ops.object.join()

    # Clean femur bleed from mesh_upper belly
    leg_bone_set = {"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}
    vg_u_hips = mesh_upper.vertex_groups.get("Hips") or mesh_upper.vertex_groups.new(name="Hips")
    vg_u_sp02 = mesh_upper.vertex_groups.get("Spine02") or mesh_upper.vertex_groups.new(name="Spine02")
    vg_u_map = {vg.index: vg.name for vg in mesh_upper.vertex_groups}
    for v in mesh_upper.data.vertices:
        pw = mesh_upper.matrix_world @ v.co
        if abs(pw.x) < 0.23 and pw.z < 1.05:
            leg_w = 0.0
            for g in list(v.groups):
                bn = vg_u_map.get(g.group)
                if bn in leg_bone_set and g.weight > 1e-5:
                    leg_w += g.weight
                    mesh_upper.vertex_groups[bn].remove([v.index])
            if leg_w > 1e-5:
                cur_hips = sum(g.weight for g in v.groups if vg_u_map.get(g.group) == "Hips")
                cur_sp02 = sum(g.weight for g in v.groups if vg_u_map.get(g.group) == "Spine02")
                sp_share = smoothstep(0.89, 0.98, pw.z) * 0.55
                vg_u_hips.add([v.index], cur_hips + leg_w * (1.0 - sp_share), "REPLACE")
                if sp_share > 0.01:
                    vg_u_sp02.add([v.index], cur_sp02 + leg_w * sp_share, "REPLACE")
            if pw.y < -0.025 and 0.835 <= pw.z <= 0.905:
                pw.y -= 0.009 * (1.0 - smoothstep(0.855, 0.905, pw.z))
                v.co = inv_u @ pw

    # Retarget lower mesh (`Hero_WinterJeansShoes`) onto `arm` before Q-Chibi warp!
    bone_deltas = {}
    for b_hood in arm_hood.data.bones:
        b_teen = arm.data.bones.get(b_hood.name)
        if b_teen:
            bone_deltas[b_hood.name] = (arm.matrix_world @ b_teen.head_local) - (arm_hood.matrix_world @ b_hood.head_local)

    vg_idx_to_name = {vg.index: vg.name for vg in mesh_lower.vertex_groups}
    vert_deltas = []
    for v in mesh_lower.data.vertices:
        pw = mw_l @ v.co
        tot_w = 0.0
        d_acc = Vector((0.0, 0.0, 0.0))
        for g in v.groups:
            bn = vg_idx_to_name.get(g.group)
            if bn and bn in bone_deltas and g.weight > 1e-4:
                d_acc += bone_deltas[bn] * g.weight
                tot_w += g.weight
        d_final = (d_acc / tot_w) if tot_w > 1e-4 else bone_deltas.get("Hips", Vector((0, 0, 0)))
        d_final.z *= smoothstep(0.02, 0.11, pw.z)
        vert_deltas.append(d_final)

    bm_l = bmesh.new()
    bm_l.from_mesh(mesh_lower.data)
    bm_l.verts.ensure_lookup_table()
    uv_l = bm_l.loops.layers.uv.active

    if uv_l:
        for f in bm_l.faces:
            v_ws = [mw_l @ v.co for v in f.verts]
            avg_z = sum(p.z for p in v_ws) / len(v_ws)
            has_green = False
            if avg_z > 0.74:
                for l in f.loops:
                    uv = l[uv_l].uv
                    ix = min(w_l - 1, max(0, int((uv.x % 1.0) * w_l)))
                    iy = min(h_l - 1, max(0, int((uv.y % 1.0) * h_l)))
                    cr, cg, cb = px_l[iy, ix, :3]
                    if cg > cb - 0.01:
                        has_green = True
                        break
            if has_green or avg_z > 0.795:
                for l in f.loops:
                    pw = mw_l @ l.vert.co
                    u_s = 0.002 + ((math.atan2(pw.y, pw.x) / (2.0 * math.pi)) % 1.0) * 0.011
                    v_s = 0.002 + max(0.0, min(1.0, (pw.z - 0.74) / 0.18)) * 0.011
                    l[uv_l].uv = (u_s, v_s)

    del_l = []
    spine_center_xy = Vector((-0.003, 0.001))
    for idx_v, v in enumerate(bm_l.verts):
        pw_orig = mw_l @ v.co
        if pw_orig.z > 0.915 or (pw_orig.z > 0.70 and abs(pw_orig.x) > 0.235):
            del_l.append(v)
            continue
        pw = pw_orig + vert_deltas[idx_v]
        if pw.z < 0.0 and pw_orig.z < 0.05:
            pw.z = max(0.0, pw.z)
        if pw.z > 0.855:
            tuck = 0.12 * smoothstep(0.855, 0.912, pw.z)
            pw.x = spine_center_xy.x + (pw.x - spine_center_xy.x) * (1.0 - tuck)
            pw.y = spine_center_xy.y + (pw.y - spine_center_xy.y) * (1.0 - tuck)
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

    vg_hips = mesh_lower.vertex_groups.get("Hips") or mesh_lower.vertex_groups.new(name="Hips")
    vg_sp02 = mesh_lower.vertex_groups.get("Spine02") or mesh_lower.vertex_groups.new(name="Spine02")
    vg_names_all = {vg.index: vg.name for vg in mesh_lower.vertex_groups}
    for v in mesh_lower.data.vertices:
        pw = mesh_lower.matrix_world @ v.co
        z_start = 0.795 if pw.y < -0.02 else 0.825
        if pw.z > z_start:
            blend_hips = smoothstep(z_start, z_start + 0.055, pw.z)
            if blend_hips > 0.01:
                cur_w = {vg_names_all[g.group]: g.weight for g in v.groups if g.group in vg_names_all}
                sp_ratio = smoothstep(0.875, 0.912, pw.z) * 0.45
                new_w = {bn: w_val * (1.0 - blend_hips) for bn, w_val in cur_w.items()}
                new_w["Hips"] = new_w.get("Hips", 0.0) + (1.0 - sp_ratio) * blend_hips
                new_w["Spine02"] = new_w.get("Spine02", 0.0) + sp_ratio * blend_hips
                for vg in mesh_lower.vertex_groups:
                    if vg.name in new_w and new_w[vg.name] > 1e-4:
                        vg.add([v.index], new_w[vg.name], "REPLACE")
                    else:
                        vg.remove([v.index])

    # APPLY SYNCHRONIZED Q-CHIBI VINYL DOLL PROPORTIONING (~2.7 heads tall, compact cute neck)!
    apply_qchibi_rest_proportion(
        arm,
        [mesh_upper, mesh_lower],
        z_ankle=0.145,
        z_hip=0.84,
        z_neck=1.285,
        leg_scale=0.64,
        torso_scale=0.80,
        torso_plump_xy=1.08,
        arm_len_scale=0.77,
        head_scale=1.50,
        neck_len_scale=0.36,
        head_scale_xyz=(1.56, 1.50, 1.44),
    )

    decimate_mesh_obj(mesh_upper, target_tris=18500)
    decimate_mesh_obj(mesh_lower, target_tris=12500)

    if mesh_upper.data.materials:
        mesh_upper.data.materials[0].name = "Mat_Hero_Upper"
    if mesh_lower.data.materials:
        mesh_lower.data.materials[0].name = "Mat_Hero_Lower"

    # Author ALL 11 Q-Chibi Skeletal Actions (including peppy Q-Chibi Walk & Run)!
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    def make_custom_action(name, keyframes_fn):
        act = bpy.data.actions.new(name=name)
        arm.animation_data_create()
        arm.animation_data.action = act
        keyframes_fn()
        arm.animation_data.action = None
        return act

    # 1) Idle (0..48, adorable Q-Chibi gentle bounce, head tilt & relaxed arms)
    def kf_idle():
        for f, br, sway in [(0, 0.0, -1.0), (12, 0.5, 0.0), (24, 1.0, 1.0), (36, 0.5, 0.0), (48, 0.0, -1.0)]:
            reset_pose(arm)
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-22.5 + 1.5 * br))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(22.5 - 1.5 * br))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-3.0 + 2.0 * sway))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-3.0 - 2.0 * sway))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-12.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-12.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-1.8 * br))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(2.8 * sway))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(3.8 * sway))
            translate_pose_bone_world(arm, "Hips", (0.005 * sway, 0, 0.008 * br))
            key_all_pose_bones(arm, f)

    # 2) Walking_A (0..24, brisk joyful Q-Chibi trot!)
    def kf_walk():
        for f in [0, 6, 12, 18, 24]:
            ph = (f / 24.0) * 2.0 * math.pi
            s = math.sin(ph)
            c = math.cos(ph)
            reset_pose(arm)
            # Left & Right leg swing
            th_L = -32.0 * s + 6.0
            th_R = 32.0 * s + 6.0
            kn_L = max(0.0, c) * 44.0 + 6.0
            kn_R = max(0.0, -c) * 44.0 + 6.0
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(th_L))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(th_R))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(kn_L))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(kn_R))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-10.0 * s))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(10.0 * s))
            # Opposite arm swing!
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-20.0))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(20.0))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(28.0 * s - 4.0))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-28.0 * s - 4.0))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-22.0 - max(0.0, -s) * 14.0))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-22.0 - max(0.0, s) * 14.0))
            # Cute Q-Chibi torso twist & head bob!
            rotate_pose_bone_world(arm, "Spine02", (0, 0, 1), math.radians(-6.0 * s))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(3.5 * s))
            bounce_z = abs(c) * 0.024 - 0.008
            translate_pose_bone_world(arm, "Hips", (0.010 * s, 0.0, bounce_z))
            key_all_pose_bones(arm, f)

    # 3) Running_A (0..16, energetic Q-Chibi sprint!)
    def kf_run():
        for f in [0, 4, 8, 12, 16]:
            ph = (f / 16.0) * 2.0 * math.pi
            s = math.sin(ph)
            c = math.cos(ph)
            reset_pose(arm)
            th_L = -48.0 * s + 8.0
            th_R = 48.0 * s + 8.0
            kn_L = max(0.0, c) * 68.0 + 14.0
            kn_R = max(0.0, -c) * 68.0 + 14.0
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(th_L))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(th_R))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(kn_L))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(kn_R))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-16.0 * s))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(16.0 * s))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-17.0))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(17.0))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(46.0 * s - 12.0))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-46.0 * s - 12.0))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-58.0))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-58.0))
            rotate_pose_bone_world(arm, "Spine02", (1, 0, 0), math.radians(9.0))
            rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(-9.0 * s))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-7.0))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(4.5 * s))
            bounce_z = abs(c) * 0.045 - 0.012
            translate_pose_bone_world(arm, "Hips", (0.012 * s, 0.0, bounce_z))
            key_all_pose_bones(arm, f)

    # 4) Sit_Chair_Idle (Mini Train / Coaster / Ferris Wheel — adorable level thighs, vertical stubby shins, flat sneakers!)
    def kf_sit_chair():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.01, -0.22))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-84))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-84))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(82))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(82))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(2))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(2))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, 0, 1), math.radians(5))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, 0, 1), math.radians(-5))

            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-20))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(20))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-30 - 1.5 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-30 - 1.5 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-38))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-38))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-12))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(12))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(4.0 * (br - 0.5)))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(2.5 * (br - 0.5)))
            key_all_pose_bones(arm, f)

    # 5) Ride_Horse_Idle (Baroque Carousel Horse Astride Saddle Pose!)
    def kf_ride_horse():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.01, -0.14 + 0.008 * br))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-50))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-50))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(64))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(64))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-14))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(-14))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, 0, 1), math.radians(33))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, 0, 1), math.radians(-33))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, -1, 0), math.radians(6))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, -1, 0), math.radians(-6))
            rotate_pose_bone_world(arm, "LeftLeg", (0, -1, 0), math.radians(-8))
            rotate_pose_bone_world(arm, "RightLeg", (0, -1, 0), math.radians(8))

            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-17))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(17))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-44 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-44 - 2.0 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-32))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-32))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-18))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(18))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(2.5 * br))
            key_all_pose_bones(arm, f)

    # 6) Sit_Sled_Idle (Personal Aurora Sled — cute stubby legs stretched comfortably forward!)
    def kf_sit_sled():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.03, -0.32))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-96))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-96))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(28))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(28))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(16))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(16))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, 0, 1), math.radians(5))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, 0, 1), math.radians(-5))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-38 - 1.5 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-38 - 1.5 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-30))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-30))
            key_all_pose_bones(arm, f)

    # 7..11) Jump_Start, Jump_Idle, Jump_Land, Cheer, Interact
    def kf_jump_start():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.06))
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
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.07))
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
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-22.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(22.5))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-12))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-12))
        key_all_pose_bones(arm, 12)

    def kf_cheer():
        for f, sgn, lift in [(0, 0.0, 0.0), (8, 1.0, 1.0), (16, -1.0, 1.0), (24, 1.0, 1.0), (36, 0.0, 0.0)]:
            reset_pose(arm)
            if lift < 0.5:
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-22.5))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(22.5))
                rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-12))
                rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-12))
            else:
                rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-136))
                rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-136))
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(18 + 14 * sgn))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-18 + 14 * sgn))
                rotate_pose_bone_world(arm, "LeftForeArm", (0, -1, 0), math.radians(16 * sgn))
                rotate_pose_bone_world(arm, "RightForeArm", (0, -1, 0), math.radians(16 * sgn))
                rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-7))
                translate_pose_bone_world(arm, "Hips", (0, 0, 0.04))
            key_all_pose_bones(arm, f)

    def kf_interact():
        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-22.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(22.5))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-25))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-112))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-38))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(16))
        key_all_pose_bones(arm, 6)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(18))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(12))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-80))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-8))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(-15))
        rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(7))
        key_all_pose_bones(arm, 12)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-22.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(22.5))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-12))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-12))
        key_all_pose_bones(arm, 20)

    all_actions = [
        make_custom_action("Walking_A", kf_walk),
        make_custom_action("Running_A", kf_run),
        make_custom_action("Idle", kf_idle),
        make_custom_action("Sit_Chair_Idle", kf_sit_chair),
        make_custom_action("Ride_Horse_Idle", kf_ride_horse),
        make_custom_action("Sit_Sled_Idle", kf_sit_sled),
        make_custom_action("Jump_Start", kf_jump_start),
        make_custom_action("Jump_Idle", kf_jump_idle),
        make_custom_action("Jump_Land", kf_jump_land),
        make_custom_action("Cheer", kf_cheer),
        make_custom_action("Interact", kf_interact),
    ]
    reset_pose(arm)
    bpy.ops.object.mode_set(mode="OBJECT")

    for act in all_actions:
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
        print(f"EXPORTED V17 Q-CHIBI HERO: {out_p} ({os.path.getsize(out_p)/1024:.1f} KB)")


# ==============================================================================
# PART 2: Build Matching Q-Chibi Santa (~2.6 heads tall, `santa.jpg` inspired!) + Convoy!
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
                if w > 1e-4:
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

    is_red = (r > g * 1.35) & (r > b * 1.35) & (r > 0.06)
    r_new = np.where(is_red, np.clip((r ** 0.66) * 1.14 + 0.055, 0.0, 1.0), r)
    g_new = np.where(is_red, np.clip((g ** 0.85) * 0.78 + 0.01, 0.0, 1.0), g)
    b_new = np.where(is_red, np.clip((b ** 0.85) * 0.78 + 0.01, 0.0, 1.0), b)

    is_white = (~is_red) & (sat < 0.22) & (maxc > 0.24)
    r_new = np.where(is_white, np.clip((r ** 0.54) * 1.05 + 0.065, 0.0, 1.0), r_new)
    g_new = np.where(is_white, np.clip((g ** 0.55) * 1.04 + 0.06, 0.0, 1.0), g_new)
    b_new = np.where(is_white, np.clip((b ** 0.57) * 1.02 + 0.055, 0.0, 1.0), b_new)

    is_other = (~is_red) & (~is_white) & (maxc > 0.08)
    r_new = np.where(is_other, np.clip((r ** 0.78) + 0.03, 0.0, 1.0), r_new)
    g_new = np.where(is_other, np.clip((g ** 0.80) + 0.024, 0.0, 1.0), g_new)
    b_new = np.where(is_other, np.clip((b ** 0.82) + 0.018, 0.0, 1.0), b_new)

    px[:, :, 0], px[:, :, 1], px[:, :, 2] = r_new, g_new, b_new
    img.pixels[:] = px.ravel()
    img.update()


def build_qchibi_santa(col, prefix, seated=False):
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
    reset_pose(arm_src)

    # Transform Santa into adorable ~2.6-head Q-Chibi Santa (inspired by christmas-card-skill's santa.jpg!) BEFORE posing!
    apply_qchibi_rest_proportion(
        arm_src,
        [char_mesh],
        z_ankle=0.16,
        z_hip=0.88,
        z_neck=1.358,
        leg_scale=0.62,
        torso_scale=0.80,
        torso_plump_xy=1.10,
        arm_len_scale=0.76,
        head_scale=1.54,
    )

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
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-88))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-26))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-42))
    else:
        rotate_pose_bone_world(arm_src, "LeftArm", (0, -1, 0), math.radians(-18))
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-16))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-26))
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-72))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-28))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-48))

    # Read exact posed world pivots from arm_src BEFORE removing arm_src!
    bpy.context.view_layer.update()
    piv_hips = (arm_src.matrix_world @ arm_src.pose.bones["Hips"].head).copy()
    piv_head = (arm_src.matrix_world @ arm_src.pose.bones["Head"].head).copy()
    piv_armL = (arm_src.matrix_world @ arm_src.pose.bones["LeftArm"].head).copy()
    piv_armR = (arm_src.matrix_world @ arm_src.pose.bones["RightArm"].head).copy()
    piv_faR = (arm_src.matrix_world @ arm_src.pose.bones["RightForeArm"].head).copy()

    # Preserve exact original head & arm vertex group memberships BEFORE applying modifier!
    vg_src_map = {vg.index: vg.name for vg in char_mesh.vertex_groups}
    saved_vweights = []
    for v in char_mesh.data.vertices:
        wh = 0.0
        wl = 0.0
        wr = 0.0
        wfr = 0.0
        for g in v.groups:
            bn = vg_src_map.get(g.group, "")
            if bn in ("Head", "head", "head_end", "headfront"):
                wh += g.weight
            elif bn == "neck":
                wh += g.weight * 0.5
            elif bn in ("LeftArm", "LeftForeArm", "LeftHand") or bn.startswith("LeftHand"):
                wl += g.weight
            elif bn == "RightArm":
                wr += g.weight
            elif bn in ("RightForeArm", "RightHand") or bn.startswith("RightHand"):
                wfr += g.weight
        saved_vweights.append((wh, wl, wr, wfr))

    bpy.ops.object.mode_set(mode="OBJECT")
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
    z_shift = 0.0
    if not seated:
        z_shift = min(v.co.z for v in char_mesh.data.vertices)
        for v in char_mesh.data.vertices:
            v.co.z -= z_shift
    char_mesh.data.update()
    char_mesh.select_set(False)
    bpy.data.objects.remove(arm_src, do_unlink=True)

    # Assign clean vertex groups BEFORE decimating so Decimate modifier interpolates exact beard/head/arm weights!
    char_mesh.vertex_groups.clear()
    if seated:
        g_root = char_mesh.vertex_groups.new(name="Santa_Body_Root")
        g_head = char_mesh.vertex_groups.new(name="Santa_Head_Pivot")
        g_wave = char_mesh.vertex_groups.new(name="Santa_Arm_Wave")
        for vi, (wh, _wl, wr, wfr) in enumerate(saved_vweights):
            wa = min(1.0, wr + wfr)
            wh_c = min(1.0 - wa, wh)
            wb = max(0.0, 1.0 - wa - wh_c)
            if wb > 1e-4:
                g_root.add([vi], wb, "REPLACE")
            if wh_c > 1e-4:
                g_head.add([vi], wh_c, "REPLACE")
            if wa > 1e-4:
                g_wave.add([vi], wa, "REPLACE")
        bdefs = [
            ("Santa_Body_Root", None, tuple(piv_hips)),
            ("Santa_Head_Pivot", "Santa_Body_Root", tuple(piv_head)),
            ("Santa_Arm_Wave", "Santa_Body_Root", tuple(piv_armR)),
        ]
    else:
        g_root = char_mesh.vertex_groups.new(name="PlazaSanta_Body_Root")
        g_head = char_mesh.vertex_groups.new(name="PlazaSanta_Head_Pivot")
        g_al = char_mesh.vertex_groups.new(name="PlazaSanta_Arm_L")
        g_ar = char_mesh.vertex_groups.new(name="PlazaSanta_Arm_R")
        g_far = char_mesh.vertex_groups.new(name="PlazaSanta_ForeArm_R")
        for vi, (wh, wl, wr, wfr) in enumerate(saved_vweights):
            tot = wh + wl + wr + wfr
            if tot > 1.0:
                wh, wl, wr, wfr = wh / tot, wl / tot, wr / tot, wfr / tot
                tot = 1.0
            wb = max(0.0, 1.0 - tot)
            if wb > 1e-4:
                g_root.add([vi], wb, "REPLACE")
            if wh > 1e-4:
                g_head.add([vi], wh, "REPLACE")
            if wl > 1e-4:
                g_al.add([vi], wl, "REPLACE")
            if wr > 1e-4:
                g_ar.add([vi], wr, "REPLACE")
            if wfr > 1e-4:
                g_far.add([vi], wfr, "REPLACE")
        dz_v = Vector((0, 0, z_shift))
        bdefs = [
            ("PlazaSanta_Body_Root", None, tuple(piv_hips - dz_v)),
            ("PlazaSanta_Head_Pivot", "PlazaSanta_Body_Root", tuple(piv_head - dz_v)),
            ("PlazaSanta_Arm_L", "PlazaSanta_Body_Root", tuple(piv_armL - dz_v)),
            ("PlazaSanta_Arm_R", "PlazaSanta_Body_Root", tuple(piv_armR - dz_v)),
            ("PlazaSanta_ForeArm_R", "PlazaSanta_Arm_R", tuple(piv_faR - dz_v)),
        ]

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
    arm_new = create_world_aligned_armature(f"{prefix}_Armature", col, root_grp, bdefs)
    char_mesh.parent = arm_new
    amod = char_mesh.modifiers.new("Armature", "ARMATURE")
    amod.object = arm_new
    return root_grp


def add_festive_bell_collar(col, arm_obj, neck_center, radius_xy, collar_rgb, prefix):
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

    _rx, ry = radius_xy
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


def build_dual_joint_cervid(col, glb_name, root_name, bone_prefix, target_height=1.84, spine_yaw_fix=0.0, straighten_head_yaw=0.0, is_reindeer=True):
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
    bdefs = [(b_root, None, (0.0, 0.0, hip_z)), (b_head, b_root, neck_joint)]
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
    for m in sleigh_meshes:
        downscale_all_images_on_mesh(m, 1024)
        img = get_basecolor_image(m)
        if not img:
            continue
        w, h = img.size
        px = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
        r, g, b = px[:, :, 0], px[:, :, 1], px[:, :, 2]
        is_pink_hull = (r > g * 1.30) & (b > g * 0.85) & (r > 0.16)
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
    # 1. Build Q-Chibi Player Hero (`player_hero.glb`)
    build_qchibi_player_hero()

    # 2. Build Q-Chibi Santa Convoy + Village Pack
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col_convoy = bpy.data.collections.new("Col_Convoy_V17")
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
        target_height=2.14,
        spine_yaw_fix=math.radians(15.3),
        straighten_head_yaw=0.0,
        is_reindeer=False,
    )

    sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
    col_convoy.objects.link(sleigh_grp)
    santa_seated = build_qchibi_santa(col_convoy, "Santa", seated=True)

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
    santa_seated.scale = (0.94, 0.94, 0.94)
    smesh = next(o for o in santa_seated.children_recursive if o.type == "MESH")
    min_sz = min(v.co.z for v in smesh.data.vertices) * 0.94
    santa_seated.location = (0.0, -0.52, 0.68 - min_sz)

    for side, sname in [(-1.0, "L"), (1.0, "R")]:
        hk = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
        hk.parent = sleigh_grp
        hk.location = (side * 0.58, -1.32, 1.15)
        col_convoy.objects.link(hk)

    export_objects_glb(collect_hierarchy(reindeer_grp), os.path.join(DL_OUT_DIR, "arctic_reindeer_rigged.glb"))
    export_objects_glb(collect_hierarchy(moose_grp), os.path.join(DL_OUT_DIR, "nordic_moose_rigged.glb"))
    export_objects_glb(list(col_convoy.all_objects), os.path.join(WEB_ASSETS_DIR, "felted_santa_convoy.glb"))

    col_village = bpy.data.collections.new("Col_Village_V17")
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

    plaza_santa_grp = build_qchibi_santa(col_village, "PlazaSanta", seated=False)
    export_objects_glb(collect_hierarchy(plaza_santa_grp), os.path.join(DL_OUT_DIR, "santa_claus_rigged.glb"))
    export_objects_glb(list(col_village.all_objects), village_path)

    # 3. Render High-Res V17 Q-Chibi Cast & Pose Lineup QC!
    for o in col_village.all_objects:
        if o != plaza_santa_grp and o not in plaza_santa_grp.children_recursive:
            o.hide_render = True

    for idx_h, (act_target, x_pos, yaw_deg, z_pos) in enumerate([
        ("Idle", -5.6, 12, 0.0),
        ("Walking_A", -4.4, 28, 0.0),
        ("Sit_Chair_Idle", -3.2, 55, 0.14),
        ("Ride_Horse_Idle", -1.9, 18, 0.16),
    ]):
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
            sc.frame_set(6 if "Walk" in act_target else 12)
        hw = bpy.data.objects.new(f"HeroWrap_{idx_h}", None)
        sc.collection.objects.link(hw)
        for o in ih:
            if o.parent is None:
                o.parent = hw
        hw.location = (x_pos, -0.9, z_pos)
        hw.rotation_euler = (0, 0, math.radians(yaw_deg))

    plaza_santa_grp.location = (-0.5, -0.7, 0.0)
    plaza_santa_grp.rotation_euler = (0, 0, math.radians(10))

    sleigh_grp.location = (1.7, 0.2, 0.0)
    sleigh_grp.rotation_euler = (0, 0, math.radians(-42))

    reindeer_grp.location = (4.0, -0.5, 0.20)
    reindeer_grp.rotation_euler = (math.radians(-8), 0, math.radians(-46))

    moose_grp.location = (5.8, 0.1, 0.0)
    moose_grp.rotation_euler = (0, 0, math.radians(-36))

    bpy.ops.mesh.primitive_plane_add(size=34, location=(0, 0, 0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QC_SnowFloor")
    fmat.use_nodes = True
    set_bsdf(next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), ["Base Color"], (0.88, 0.92, 0.97, 1.0))
    floor.data.materials.append(fmat)

    cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
    sc.collection.objects.link(cam)
    cam.location = (-0.1, -8.9, 1.72)
    cam.rotation_euler = (math.radians(82.5), 0, 0)
    cam.data.lens = 24
    sc.camera = cam

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-24))
    sun.data.energy = 3.8
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(68), 0, math.radians(148))
    fill.data.energy = 2.1

    w_bg = bpy.data.worlds.new("NightW")
    sc.world = w_bg
    w_bg.node_tree.nodes["Background"].inputs[0].default_value = (0.09, 0.17, 0.28, 1.0)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1960
    sc.render.resolution_y = 680
    qc_path = os.path.join(ART_DIR, "v17_qchibi_cast_and_poses_qc.png")
    sc.render.filepath = qc_path
    bpy.ops.render.render(write_still=True)
    print("V17_QCHIBI_CAST_COMPLETE:", qc_path)
