r"""
v20.0 自然流体动捕级 3D 主角建模、步态与旋转木马跨鞍精修管线 (build_fluid_hero_v20.py)

针对用户反馈：「我操控的角色走路姿势和建模、坐旋转木马的时候动作都很僵硬」，定位并根除全部 5 项病灶：
1. 【根除建模“断肩耸肩”与僵硬水桶毛衣感】：
   - v18 用垂直平面切掉了原模型圆润的斜方肌与三角肌肩头，再插上笔直圆筒袖，导致肩膀有生硬折角台阶且摆臂僵直。
   - v20 完整保留原角色自然连肩袖（Shoulder + Upper Bicep，`t_arm <= 0.21`）的一体流形解剖曲面与原始 4 骨骼柔顺权重，并在 `t_arm = 0.21` 单环截面上通过顶点一一映射平滑桥接针织长袖（`bmesh.ops.smooth_vert` 法向与曲率连续融合），肩膀到袖口浑然天成、零折角断层！
   - 回调至更舒展灵动的潮玩少年比例（`leg_scale=0.76, torso_scale=0.88, torso_plump_xy=1.03, neck_len_scale=0.60, head_scale_xyz=(1.32, 1.30, 1.30)`），告别五短僵硬感！
2. 【根除走路/跑步“发条机器人”机械感 — 植入真实动作捕捉步态 (`Walking_A` & `Running_A`)】：
   - 提取 `grab3d_teen-character_rigged.glb` 自带的逐帧真实人体动捕 `walk` (24帧全关节：含脚掌 `ToeBase` 蹬地滚动、踝关节屈伸、膝髋非对称缓冲、骨盆重心横移倾转、胸椎反向扭转与锁骨/肘腕柔顺随动) 与 `run` (15帧)，经首尾循环无缝闭合、质心归零与脚底触地高度校准后直接烘焙至变形后骨架！
3. 【根除站立与待机“大字架肩”】：
   - 重做 `Idle` 为呼吸灵动待机（双肩自然下垂贴合身侧 `-31°`、手肘微曲放松、重心轻柔交替微移、头部自然呼吸微偏）。
4. 【根除坐旋转木马“青蛙劈叉悬空举手”与反向倒退】：
   - 重做 `Ride_Horse_Idle`（36帧双周期欢快随动）：大腿外展收敛至优雅贴鞍的 `21°`（配合收窄马腹与同向马鞍），双脚稳踏两侧鎏金马镫，双手自然前伸轻握旋转木马黄铜立杆，且随木马上下起伏呈现柔和的腰背律动、手肘缓冲与左右欢欣顾盼！
"""
import os
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Quaternion

CHAR_DIR = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\scratch\char_search"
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


def weld_and_clean_decimate(mesh_obj, target_tris=28000, weld_dist=0.0001):
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = mesh_obj
    mesh_obj.select_set(True)

    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=weld_dist)
    bpy.ops.object.mode_set(mode="OBJECT")

    cur_polys = len(mesh_obj.data.polygons)
    if cur_polys > target_tris:
        ratio = max(0.05, min(1.0, target_tris / float(cur_polys)))
        mod = mesh_obj.modifiers.new("CleanWebDecimate", "DECIMATE")
        mod.ratio = ratio
        if hasattr(mod, "delimit"):
            mod.delimit = {"UV", "MATERIAL"}
        while mesh_obj.modifiers[0] != mod:
            bpy.ops.object.modifier_move_up(modifier=mod.name)
        bpy.ops.object.modifier_apply(modifier=mod.name)

    for p in mesh_obj.data.polygons:
        p.use_smooth = True
    mesh_obj.select_set(False)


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


def create_knit_sweater_material(mat_name="Mat_Hero_Sweater", tex_size=512):
    img = bpy.data.images.new("Tex_Hero_KnitSweater", width=tex_size, height=tex_size, alpha=False)
    xs = np.linspace(0.0, 1.0, tex_size, endpoint=False, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, tex_size, endpoint=False, dtype=np.float32)[:, None]

    cols = 52.0
    rows = 52.0
    u_cell = (xs * cols) % 1.0
    v_cell = (ys * rows + np.abs(u_cell - 0.5) * 0.55) % 1.0
    wale = 0.5 + 0.5 * np.cos((u_cell - 0.5) * 2.0 * np.pi)
    loop = 0.5 + 0.5 * np.sin(v_cell * 2.0 * np.pi)
    cable = 0.5 + 0.5 * np.cos(xs * 14.0 * 2.0 * np.pi)

    is_rib = (ys < 0.16).astype(np.float32)
    rib_wave = 0.5 + 0.5 * np.cos(xs * 64.0 * 2.0 * np.pi)

    body_shade = 0.89 + 0.075 * wale * loop + 0.035 * cable
    rib_shade = 0.82 + 0.14 * rib_wave + 0.03 * loop
    shade = body_shade * (1.0 - is_rib) + rib_shade * is_rib

    base_rgb = np.array([0.16, 0.34, 0.64], dtype=np.float32)
    px = np.ones((tex_size, tex_size, 4), dtype=np.float32)
    px[:, :, 0] = np.clip(base_rgb[0] * shade, 0.0, 1.0)
    px[:, :, 1] = np.clip(base_rgb[1] * shade, 0.0, 1.0)
    px[:, :, 2] = np.clip(base_rgb[2] * shade, 0.0, 1.0)
    img.pixels[:] = px.ravel()
    img.pack()

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex_node = nt.nodes.new("ShaderNodeTexImage")
    tex_node.image = img
    nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
    set_bsdf(bsdf, ["Roughness"], 0.76)
    set_bsdf(bsdf, ["Metallic"], 0.0)
    return mat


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


def ensure_cyclic_smooth_fcurves(act):
    fcs = []
    if hasattr(act, "layers") and act.layers:
        for lay in act.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    fcs.extend(cb.fcurves)
    elif hasattr(act, "fcurves"):
        fcs = list(act.fcurves)
    for fc in fcs:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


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


def make_piecewise_z_mapper(z_ankle, z_hip, z_neck, leg_scale=0.76, torso_scale=0.88, z_head=None, neck_len_scale=None):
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
    z_ankle=0.145,
    z_hip=0.84,
    z_neck=1.285,
    leg_scale=0.76,
    torso_scale=0.88,
    torso_plump_xy=1.03,
    arm_len_scale=0.84,
    arm_girth_scale=1.10,
    head_scale=1.30,
    neck_len_scale=0.60,
    head_scale_xyz=(1.32, 1.30, 1.30),
):
    bpy.context.view_layer.update()
    mw_arm = arm_obj.matrix_world.copy()
    inv_arm = mw_arm.inverted()

    b_neck = arm_obj.data.bones.get("neck") or arm_obj.data.bones.get("Neck")
    b_head = arm_obj.data.bones.get("Head") or arm_obj.data.bones.get("head")
    b_larm = arm_obj.data.bones.get("LeftArm")
    b_rarm = arm_obj.data.bones.get("RightArm")
    b_lhand = arm_obj.data.bones.get("LeftHand")
    b_rhand = arm_obj.data.bones.get("RightHand")

    neck_old = mw_arm @ (b_neck.head_local if b_neck else b_head.head_local)
    head_old = mw_arm @ b_head.head_local
    sh_L_old = mw_arm @ b_larm.head_local
    sh_R_old = mw_arm @ b_rarm.head_local
    wr_L_old = mw_arm @ b_lhand.head_local if b_lhand else (sh_L_old + Vector((0.28, -0.06, -0.32)))
    wr_R_old = mw_arm @ b_rhand.head_local if b_rhand else (sh_R_old + Vector((-0.28, -0.06, -0.32)))
    dir_L = (wr_L_old - sh_L_old).normalized()
    dir_R = (wr_R_old - sh_R_old).normalized()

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

    def warp_arm_point(pw, sh_o, sh_n, u_dir, is_bone=False):
        rel = pw - sh_o
        if is_bone:
            return sh_n + rel * arm_len_scale
        along = rel.dot(u_dir)
        perp = rel - u_dir * along
        # Smoothly blend girth from 1.03 at shoulder (`along <= 0`) to `arm_girth_scale` along forearm so shoulder seam stays 100% flush!
        g_k = torso_plump_xy + (arm_girth_scale - torso_plump_xy) * smoothstep(0.0, 0.14, along)
        return sh_n + u_dir * (along * arm_len_scale) + perp * g_k

    def warp_body_point(pw):
        t_plump = smoothstep(0.18, 0.78, pw.z)
        if neck_len_scale is not None and pw.z > z_neck:
            t_nk = smoothstep(z_neck, head_old.z, pw.z)
            k_xy = (1.0 + (torso_plump_xy - 1.0) * t_plump) * (1.0 + 0.06 * t_nk)
        else:
            k_xy = 1.0 + (torso_plump_xy - 1.0) * t_plump
        return Vector((pw.x * k_xy, pw.y * k_xy, map_z(pw.z)))

    def warp_point_with_weights(pw, w_head, w_larm, w_rarm, is_bone=False):
        p_body = warp_body_point(pw)
        dh = pw - piv_old
        p_head = piv_new + Vector((dh.x * hs_x, dh.y * hs_y, dh.z * hs_z))
        p_larm = warp_arm_point(pw, sh_L_old, sh_L_new, dir_L, is_bone=is_bone)
        p_rarm = warp_arm_point(pw, sh_R_old, sh_R_new, dir_R, is_bone=is_bone)

        w_tot = w_head + w_larm + w_rarm
        if w_tot > 1.0:
            w_head /= w_tot
            w_larm /= w_tot
            w_rarm /= w_tot
            w_tot = 1.0
        w_b = 1.0 - w_tot
        return p_body * w_b + p_head * w_head + p_larm * w_larm + p_rarm * w_rarm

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
                    wh += g.weight * (0.16 if neck_len_scale is not None else 0.45)
                elif bn in l_arm_bones or bn.startswith("LeftHand"):
                    wla += g.weight
                elif bn in r_arm_bones or bn.startswith("RightHand"):
                    wra += g.weight
            pw_new = warp_point_with_weights(pw, wh, wla, wra, is_bone=False)
            if pw.z < 0.03:
                pw_new.z = max(0.0, pw_new.z)
            v.co = inv_m @ pw_new
        m_obj.data.update()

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
        hw_new = warp_point_with_weights(hw, wh, wla, wra, is_bone=True)
        if bone_len_w > 0.65:
            dir_w = (tw - hw).normalized()
            scale_dir = hs_z if wh > 0.5 else (arm_len_scale if (wla + wra) > 0.5 else leg_scale)
            tw_new = hw_new + dir_w * (bone_len_w * scale_dir)
        else:
            tw_new = warp_point_with_weights(tw, wh, wla, wra, is_bone=True)
            if (tw_new - hw_new).length < 1e-4:
                tw_new = hw_new + Vector((0, 0, 0.04))
        eb.head = inv_arm @ hw_new
        eb.tail = inv_arm @ tw_new
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def extract_mocap_world_deltas(arm_obj, act, leg_scale=0.76):
    """
    Samples EVERY frame of a real motion-captured Blender Action in world space BEFORE proportion warping,
    recording:
      - World-space rotation delta `dq_w = q_pose_w @ q_rest_w.inverted()` for every bone
      - World-space Hips translation delta `(dx, dy, dz)`
    Closes loop smoothly between frame 0 and frame N so `LoopRepeat` has zero seam!
    """
    reset_pose(arm_obj)
    mw = arm_obj.matrix_world.copy()
    rest_qw = {b.name: (mw @ b.matrix_local).to_quaternion() for b in arm_obj.data.bones}
    rest_hips_w = mw @ arm_obj.data.bones["Hips"].head_local

    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    if hasattr(act, "slots") and len(act.slots) > 0:
        arm_obj.animation_data.action_slot = act.slots[0]

    f0 = int(round(act.frame_range[0]))
    f1 = int(round(act.frame_range[1]))
    frames = list(range(f0, f1 + 1))

    raw_samples = []
    min_toe_dz = 999.0
    rest_ltoe_z = (mw @ arm_obj.data.bones["LeftToeBase"].head_local).z
    rest_rtoe_z = (mw @ arm_obj.data.bones["RightToeBase"].head_local).z

    for f in frames:
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        hw = mw @ arm_obj.pose.bones["Hips"].head
        d_hips = Vector(((hw.x - rest_hips_w.x) * 0.85, (hw.y - rest_hips_w.y) * 0.65, (hw.z - rest_hips_w.z) * leg_scale))
        ltoe_z = (mw @ arm_obj.pose.bones["LeftToeBase"].head).z - rest_ltoe_z
        rtoe_z = (mw @ arm_obj.pose.bones["RightToeBase"].head).z - rest_rtoe_z
        min_toe_dz = min(min_toe_dz, ltoe_z * leg_scale, rtoe_z * leg_scale)

        rot_map = {}
        for pb in arm_obj.pose.bones:
            qw = (mw @ pb.matrix).to_quaternion()
            dq = qw @ rest_qw[pb.name].inverted()
            rot_map[pb.name] = dq
        raw_samples.append((f - f0, d_hips, rot_map))

    arm_obj.animation_data.action = None
    reset_pose(arm_obj)

    # Seamlessly close loop (distribute tiny f_end - f_start residual linearly across the cycle so frame N == frame 0!)
    n_f = len(raw_samples)
    if n_f >= 3:
        _, dh_first, rm_first = raw_samples[0]
        _, dh_last, rm_last = raw_samples[-1]
        dh_err = dh_last - dh_first
        mean_x = sum(s[1].x for s in raw_samples[:-1]) / (n_f - 1)
        mean_y = sum(s[1].y for s in raw_samples[:-1]) / (n_f - 1)

        closed_samples = []
        for idx, (f_rel, dh, rm) in enumerate(raw_samples):
            u = idx / float(n_f - 1)
            dh_clean = Vector((
                dh.x - dh_err.x * u - mean_x,
                dh.y - dh_err.y * u - mean_y,
                dh.z - dh_err.z * u - min_toe_dz,
            ))
            rm_clean = {}
            for bname, dq in rm.items():
                q0 = rm_first[bname]
                q1 = rm_last[bname]
                if q0.dot(q1) < 0:
                    q1 = -q1
                # Slerp correction near the end so idx == n_f - 1 matches idx == 0 identically!
                q_err = q0 @ q1.inverted()
                q_corr = Quaternion((1, 0, 0, 0)).slerp(q_err, u)
                dq_fixed = (q_corr @ dq).normalized()
                rm_clean[bname] = dq_fixed
            closed_samples.append((f_rel, dh_clean, rm_clean))
        return closed_samples
    return raw_samples


def bake_world_deltas_to_action(arm_obj, act_name, samples):
    """Applies world-space rotation deltas & Hips translations in parent-to-child order onto the warped armature!"""
    act = bpy.data.actions.new(name=act_name)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act

    reset_pose(arm_obj)
    mw = arm_obj.matrix_world.copy()
    inv_mw = mw.inverted()
    rest_qw = {b.name: (mw @ b.matrix_local).to_quaternion() for b in arm_obj.data.bones}

    # Parent-before-child bone traversal order
    ordered_bones = []
    def visit(b):
        ordered_bones.append(b.name)
        for ch in b.children:
            visit(ch)
    for b in arm_obj.data.bones:
        if b.parent is None:
            visit(b)

    for f_rel, d_hips_w, rot_map in samples:
        reset_pose(arm_obj)
        translate_pose_bone_world(arm_obj, "Hips", d_hips_w)
        for bname in ordered_bones:
            pb = arm_obj.pose.bones.get(bname)
            dq_w = rot_map.get(bname)
            if not pb or not dq_w:
                continue
            target_qw = (dq_w @ rest_qw[bname]).normalized()
            cur_mw = mw @ pb.matrix
            cur_qw = cur_mw.to_quaternion()
            delta_q = target_qw @ cur_qw.inverted()
            R = delta_q.to_matrix().to_4x4()
            piv = mw @ pb.head
            T = Matrix.Translation(piv)
            pb.matrix = inv_mw @ (T @ R @ T.inverted()) @ cur_mw
            bpy.context.view_layer.update()
        key_all_pose_bones(arm_obj, f_rel, include_hips_loc=True)

    ensure_cyclic_smooth_fcurves(act)
    arm_obj.animation_data.action = None
    reset_pose(arm_obj)
    return act


def build_fluid_player_hero_v20():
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

    # STEP 0: Capture real motion-capture `walk` & `run` curves BEFORE clearing actions or warping proportions!
    raw_walk_act = bpy.data.actions.get("walk")
    raw_run_act = bpy.data.actions.get("run")
    mocap_walk_samples = extract_mocap_world_deltas(arm, raw_walk_act, leg_scale=0.76) if raw_walk_act else None
    mocap_run_samples = extract_mocap_world_deltas(arm, raw_run_act, leg_scale=0.76) if raw_run_act else None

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

    downscale_all_images_on_mesh(mesh_upper, 2048)
    downscale_all_images_on_mesh(mesh_lower, 1024)

    img_u = get_basecolor_image(mesh_upper)
    w_u, h_u = img_u.size
    px_u = np.array(img_u.pixels[:], dtype=np.float32).reshape((h_u, w_u, 4))
    rgb_u = px_u[:, :, :3]
    rgb_u = np.clip((rgb_u ** 0.84) + 0.03 * (1.0 - rgb_u), 0.0, 1.0)
    lum_u = 0.299 * rgb_u[:, :, 0] + 0.587 * rgb_u[:, :, 1] + 0.114 * rgb_u[:, :, 2]
    px_u[:, :, :3] = np.clip(lum_u[:, :, None] + (rgb_u - lum_u[:, :, None]) * 1.16, 0.0, 1.0)
    img_u.pixels[:] = px_u.ravel()
    img_u.update()

    img_l = get_basecolor_image(mesh_lower)
    w_l, h_l = img_l.size
    px_l = np.array(img_l.pixels[:], dtype=np.float32).reshape((h_l, w_l, 4))
    rgb_l = np.clip((px_l[:, :, :3] ** 0.86) + 0.02 * (1.0 - px_l[:, :, :3]), 0.0, 1.0)
    px_l[:, :, :3] = rgb_l

    mw_l = mesh_lower.matrix_world.copy()
    uv_layer_l = mesh_lower.data.uv_layers.active
    denim_samples = []
    if uv_layer_l:
        for poly in mesh_lower.data.polygons:
            v0 = mw_l @ mesh_lower.data.vertices[poly.vertices[0]].co
            if 0.52 <= v0.z <= 0.70 and abs(v0.x) < 0.20:
                uv0 = uv_layer_l.data[poly.loop_start].uv
                ix = min(w_l - 1, max(0, int((uv0.x % 1.0) * w_l)))
                iy = min(h_l - 1, max(0, int((uv0.y % 1.0) * h_l)))
                c = px_l[iy, ix, :3]
                if c[2] > c[0]:
                    denim_samples.append(c)
    denim_med = np.median(np.array(denim_samples), axis=0) if denim_samples else np.array([0.52, 0.64, 0.78], dtype=np.float32)
    for dy in range(24):
        for dx in range(24):
            grain = 0.97 + 0.06 * (((dx * 7 + dy * 13) % 11) / 10.0)
            px_l[dy, dx, :3] = np.clip(denim_med * grain, 0.0, 1.0)
            px_l[dy, dx, 3] = 1.0
    img_l.pixels[:] = px_l.ravel()
    img_l.update()

    if mesh_upper.data.materials:
        mesh_upper.data.materials[0].name = "Mat_Hero_Upper"
        bsdf_u0 = next((n for n in mesh_upper.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_u0:
            set_bsdf(bsdf_u0, ["Roughness"], 0.56)
    mat_sweater = create_knit_sweater_material("Mat_Hero_Sweater", tex_size=512)

    mat_earbud = bpy.data.materials.new("Mat_Hero_Earbud")
    mat_earbud.use_nodes = True
    bsdf_eb = next(n for n in mat_earbud.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(bsdf_eb, ["Base Color"], (0.97, 0.98, 1.0, 1.0))
    set_bsdf(bsdf_eb, ["Roughness"], 0.22)
    set_bsdf(bsdf_eb, ["Metallic"], 0.05)
    mesh_upper.data.materials.append(mat_earbud)
    EARBUD_MAT_IDX = len(mesh_upper.data.materials) - 1

    # Weld UV seams on both source meshes so all subsequent sculpting/bridging is 100% crack-free manifold!
    for mo in (mesh_upper, mesh_lower):
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = mo
        mo.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0001)
        bpy.ops.object.mode_set(mode="OBJECT")
        mo.select_set(False)

    mw_u = mesh_upper.matrix_world.copy()
    inv_u = mw_u.inverted()
    mat3_inv = inv_u.to_3x3()

    sh_L = arm.matrix_world @ arm.data.bones["LeftArm"].head_local
    wr_L = arm.matrix_world @ arm.data.bones["LeftHand"].head_local
    axis_L = wr_L - sh_L
    len_L2 = axis_L.length_squared

    sh_R = arm.matrix_world @ arm.data.bones["RightArm"].head_local
    wr_R = arm.matrix_world @ arm.data.bones["RightHand"].head_local
    axis_R = wr_R - sh_R
    len_R2 = axis_R.length_squared

    def arm_progress(pw):
        if pw.x > 0.135 and pw.z > 0.78:
            return (pw - sh_L).dot(axis_L) / len_L2
        if pw.x < -0.135 and pw.z > 0.78:
            return (pw - sh_R).dot(axis_R) / len_R2
        return -1.0

    # Duplicate `mesh_upper` BEFORE deleting torso/sleeves to build `Hero_WinterSweater` with 100% NATURAL ORGANIC SHOULDERS!
    mesh_sweater = mesh_upper.copy()
    mesh_sweater.data = mesh_upper.data.copy()
    mesh_sweater.name = "Hero_WinterSweater"
    sc.collection.objects.link(mesh_sweater)
    mesh_sweater.data.materials.clear()
    mesh_sweater.data.materials.append(mat_sweater)

    bm_u = bmesh.new()
    bm_u.from_mesh(mesh_upper.data)
    bm_u.verts.ensure_lookup_table()
    bm_u.normal_update()
    uv_u = bm_u.loops.layers.uv.active

    vert_is_shirt_tex = {}
    for v in bm_u.verts:
        is_blue = False
        if uv_u and v.link_loops:
            for lp in v.link_loops:
                uv = lp[uv_u].uv
                ix = min(w_u - 1, max(0, int((uv.x % 1.0) * w_u)))
                iy = min(h_u - 1, max(0, int((uv.y % 1.0) * h_u)))
                cr, cg, cb = px_u[iy, ix, :3]
                if cb > cr + 0.035 and cb > cg - 0.02:
                    is_blue = True
                    break
        vert_is_shirt_tex[v.index] = is_blue

    # A) Trim `mesh_upper` cleanly to ONLY Head + Hair + Deep Neck (`z >= 1.232`) AND Both Hands (`t_a >= 0.882`)!
    del_u = []
    for v in bm_u.verts:
        pw = mw_u @ v.co
        t_a = arm_progress(pw)
        is_hand = t_a >= 0.882 and abs(pw.x) > 0.34
        is_deep_neck = (1.232 <= pw.z < 1.272) and (abs(pw.x) < 0.088) and (-0.075 <= pw.y <= 0.085)
        is_head_or_neck = (pw.z >= 1.268 and abs(pw.x) < 0.22) and (not vert_is_shirt_tex[v.index] or pw.z >= 1.322)
        if not (is_hand or is_head_or_neck or is_deep_neck):
            del_u.append(v)
    bmesh.ops.delete(bm_u, geom=del_u, context="VERTS")
    bm_u.normal_update()
    bm_u.to_mesh(mesh_upper.data)
    bm_u.free()
    mesh_upper.data.update()

    # B) Build `Hero_WinterSweater` with 100% INTEGRATED NATURAL SHOULDERS + SEAMLESS WELDED LONG SLEEVES!
    #    Keep torso + natural sloped deltoids/upper sleeves (`t_a <= 0.295`), bisect cleanly at `t_a = 0.215` (before T-shirt cuff fold),
    #    and extrude/bridge the lower long sleeve directly from that exact 360° closed cut ring!
    bm_sw = bmesh.new()
    bm_sw.from_mesh(mesh_sweater.data)
    bm_sw.verts.ensure_lookup_table()
    bm_sw.normal_update()

    del_sw = []
    for v in bm_sw.verts:
        pw = mw_u @ v.co
        t_a = arm_progress(pw)
        is_front_skin_throat = (abs(pw.x) < 0.078) and (pw.y < -0.015) and (pw.z > 1.264) and (not vert_is_shirt_tex.get(v.index, False))
        is_high_neck_skin = (pw.z > 1.292) and (not vert_is_shirt_tex.get(v.index, False))
        in_torso = (abs(pw.x) <= 0.205) and (0.795 <= pw.z <= 1.318) and (not is_front_skin_throat) and (not is_high_neck_skin)
        in_upper_sleeve = (0.0 <= t_a <= 0.295) and (pw.z >= 1.02)
        if not (in_torso or in_upper_sleeve):
            del_sw.append(v)
            continue
        n_world = (mw_u.to_3x3() @ v.normal).normalized()
        hem_flare = 0.0032 * (1.0 - smoothstep(0.825, 0.92, pw.z)) if abs(pw.x) < 0.19 else 0.0
        v.co = inv_u @ (pw + n_world * (0.0022 + hem_flare))

    bmesh.ops.delete(bm_sw, geom=del_sw, context="VERTS")
    bmesh.ops.remove_doubles(bm_sw, verts=bm_sw.verts, dist=0.00012)

    # 1) Laser-level horizontal waist hem bisect at `z = 0.832`
    geom_all = list(bm_sw.verts) + list(bm_sw.edges) + list(bm_sw.faces)
    bmesh.ops.bisect_plane(
        bm_sw,
        geom=geom_all,
        dist=1e-5,
        plane_co=inv_u @ Vector((0.0, 0.0, 0.832)),
        plane_no=(mat3_inv @ Vector((0.0, 0.0, -1.0))).normalized(),
        clear_outer=True,
        clear_inner=False,
    )

    # 2) Bisect BOTH natural upper sleeves cleanly at `t_arm = 0.215` (pure single-loop bicep cross-section!)
    #    and bridge directly into smooth anatomical knit forearms down to `t_arm = 0.892`!
    b_lfa_w = arm.matrix_world @ arm.data.bones["LeftForeArm"].head_local
    b_rfa_w = arm.matrix_world @ arm.data.bones["RightForeArm"].head_local
    t_elbow_L = (b_lfa_w - sh_L).dot(axis_L) / len_L2
    t_elbow_R = (b_rfa_w - sh_R).dot(axis_R) / len_R2

    extra_sweater_objs = []
    T_CUT = 0.215

    for side_name, sh_v, ax_v, b_sh_nm, b_arm_nm, b_fa_nm, t_elb in [
        ("L", sh_L, axis_L, "LeftShoulder", "LeftArm", "LeftForeArm", t_elbow_L),
        ("R", sh_R, axis_R, "RightShoulder", "RightArm", "RightForeArm", t_elbow_R),
    ]:
        u_dir = ax_v.normalized()
        up_ortho = (Vector((0, 0, 1)) - u_dir * u_dir.z).normalized()
        fwd_ortho = u_dir.cross(up_ortho).normalized()
        p_cut = sh_v + ax_v * T_CUT

        side_faces = [
            f for f in bm_sw.faces
            if all(
                ((mw_u @ v.co).x > 0.13 if side_name == "L" else (mw_u @ v.co).x < -0.13)
                and (0.08 <= ((mw_u @ v.co) - sh_v).dot(ax_v) / ax_v.length_squared <= 0.33)
                and (((mw_u @ v.co) - (sh_v + ax_v * (((mw_u @ v.co) - sh_v).dot(ax_v) / ax_v.length_squared))).length <= 0.095)
                for v in f.verts
            )
        ]
        side_edges = list({e for f in side_faces for e in f.edges})
        side_verts = list({v for f in side_faces for v in f.verts})
        res_cut = bmesh.ops.bisect_plane(
            bm_sw,
            geom=side_verts + side_edges + side_faces,
            dist=1e-5,
            plane_co=inv_u @ p_cut,
            plane_no=(mat3_inv @ u_dir).normalized(),
            clear_outer=True,
            clear_inner=False,
        )

        # Extract ordered boundary loop at the cut plane and weld/extrude 22 smooth rings to the wrist!
        cut_edges = [g for g in res_cut["geom_cut"] if isinstance(g, bmesh.types.BMEdge) and g.is_valid]
        cut_verts = [g for g in res_cut["geom_cut"] if isinstance(g, bmesh.types.BMVert) and g.is_valid]

        wr_ring = [
            mw_u @ v.co for v in mesh_upper.data.vertices
            if ((mw_u @ v.co).x > 0.32 if side_name == "L" else (mw_u @ v.co).x < -0.32)
            and 0.882 <= ((mw_u @ v.co) - sh_v).dot(ax_v) / ax_v.length_squared <= 0.908
        ]
        c_end = sum(wr_ring, Vector((0, 0, 0))) / len(wr_ring) if wr_ring else (sh_v + ax_v * 0.892)
        c_elb = b_lfa_w if side_name == "L" else b_rfa_w
        r_end = (sum((p - c_end).length for p in wr_ring) / len(wr_ring) * 1.15) if wr_ring else 0.033

        # Walk the closed boundary loop in order (and fallback to 360° polar sort if any micro-branch exists)!
        adj = {v: [] for v in cut_verts}
        for e in cut_edges:
            v0, v1 = e.verts
            if v0 in adj and v1 in adj:
                adj[v0].append(v1)
                adj[v1].append(v0)

        loop_verts = []
        if cut_verts:
            start_v = next((v for v in cut_verts if len(adj[v]) == 1), cut_verts[0])
            cur_v = start_v
            prev_v = None
            visited = set()
            while cur_v and cur_v not in visited:
                visited.add(cur_v)
                loop_verts.append(cur_v)
                nxt = next((nb for nb in adj[cur_v] if nb != prev_v and nb not in visited), None)
                prev_v = cur_v
                cur_v = nxt

        c_cut_actual = sum((mw_u @ v.co for v in cut_verts), Vector((0, 0, 0))) / max(1, len(cut_verts))
        if len(loop_verts) < int(0.95 * len(cut_verts)):
            loop_verts = sorted(
                cut_verts,
                key=lambda vv: math.atan2(((mw_u @ vv.co) - c_cut_actual).dot(fwd_ortho), ((mw_u @ vv.co) - c_cut_actual).dot(up_ortho)),
            )

        print(f"[SLEEVE BRIDGE {side_name}] cut_verts={len(cut_verts)}, ordered_loop={len(loop_verts)}")

        # Parameterize each vertex on `loop_verts` by its polar offset & angle around `c_cut_actual`, then smoothly morph
        # into a clean cozy circular knit sleeve toward elbow (`c_elb`) and wrist (`c_end`)!
        loop_polar = []
        for v in loop_verts:
            rel = (mw_u @ v.co) - c_cut_actual
            du = rel.dot(up_ortho)
            df = rel.dot(fwd_ortho)
            ang = math.atan2(df, du)
            rad = math.hypot(du, df)
            loop_polar.append((ang, rad))

        # Ensure consistent winding direction so face normals point outward!
        if len(loop_verts) >= 8:
            n_rings = 22
            prev_ring = loop_verts
            new_sleeve_verts = []
            for ri in range(1, n_rings + 1):
                u_s = ri / float(n_rings)
                t_cur = T_CUT + u_s * (0.892 - T_CUT)
                if t_cur <= t_elb:
                    alpha = (t_cur - T_CUT) / max(1e-4, t_elb - T_CUT)
                    c_cur = c_cut_actual.lerp(c_elb, alpha)
                else:
                    alpha = (t_cur - t_elb) / max(1e-4, 0.892 - t_elb)
                    c_cur = c_elb.lerp(c_end, alpha)

                # Target circular sleeve radius: gently tapers from ~0.052 at bicep -> 0.044 at elbow -> `r_end` (~0.033) at cuff, with soft knit fullness!
                r_target = 0.051 * (1.0 - u_s) + r_end * u_s + 0.0028 * math.sin(u_s * math.pi)
                blend_circle = smoothstep(0.0, 0.36, u_s)

                cur_ring = []
                for ang, r_orig in loop_polar:
                    r_interp = r_orig * (1.0 - blend_circle) + r_target * blend_circle
                    p_w = c_cur + up_ortho * (math.cos(ang) * r_interp) + fwd_ortho * (math.sin(ang) * r_interp)
                    nv = bm_sw.verts.new(inv_u @ p_w)
                    cur_ring.append(nv)
                    new_sleeve_verts.append(nv)

                m_len = len(prev_ring)
                for k in range(m_len):
                    kn = (k + 1) % m_len
                    try:
                        bm_sw.faces.new((prev_ring[k], prev_ring[kn], cur_ring[kn], cur_ring[k]))
                    except ValueError:
                        pass
                prev_ring = cur_ring

            # Light Laplacian relaxation right across the cut ring + first 4 sleeve rings so shading across shoulder->sleeve is 100% invisible!
            seam_zone = list(loop_verts) + new_sleeve_verts[: len(loop_verts) * 4]
            bmesh.ops.smooth_vert(bm_sw, verts=seam_zone, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)

        # Add 3D ribbed knit cuff at wrist `c_end`
        q_rot = Vector((0, 0, 1)).rotation_difference(u_dir).to_matrix().to_4x4()
        bm_c = bmesh.new()
        segs_c = 32
        rings_c = 9
        cuff_len = 0.044
        grid_v = []
        for ri in range(rings_c):
            u_r = ri / (rings_c - 1)
            z_local = (u_r - 0.55) * cuff_len
            arch = math.sin(u_r * math.pi)
            taper = 1.06 - 0.18 * u_r
            rad = r_end * taper + 0.0046 * arch
            row = []
            for si in range(segs_c):
                ang = (si / segs_c) * 2.0 * math.pi
                rib = 1.0 + 0.028 * math.cos(ang * 14.0) * arch
                p_loc = Vector((math.cos(ang) * rad * rib, math.sin(ang) * rad * rib, z_local))
                row.append(bm_c.verts.new(inv_u @ (c_end + (q_rot @ p_loc))))
            grid_v.append(row)
        for ri in range(rings_c - 1):
            for si in range(segs_c):
                sn = (si + 1) % segs_c
                bm_c.faces.new((grid_v[ri][si], grid_v[ri][sn], grid_v[ri + 1][sn], grid_v[ri + 1][si]))
        wrist_inner = []
        for si in range(segs_c):
            ang = (si / segs_c) * 2.0 * math.pi
            p_loc = Vector((math.cos(ang) * r_end * 0.68, math.sin(ang) * r_end * 0.68, 0.45 * cuff_len))
            wrist_inner.append(bm_c.verts.new(inv_u @ (c_end + (q_rot @ p_loc))))
        for si in range(segs_c):
            sn = (si + 1) % segs_c
            bm_c.faces.new((grid_v[-1][si], grid_v[-1][sn], wrist_inner[sn], wrist_inner[si]))
        bm_c.normal_update()
        cuff_m = bpy.data.meshes.new(f"Cuff_{side_name}_M")
        bm_c.to_mesh(cuff_m)
        bm_c.free()
        uv_c = cuff_m.uv_layers.new(name=mesh_sweater.data.uv_layers.active.name)
        for poly in cuff_m.polygons:
            poly.use_smooth = True
            poly.material_index = 0
            for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
                vi = cuff_m.loops[li].vertex_index
                ri = min(rings_c - 1, vi // segs_c)
                si = vi % segs_c
                uv_c.data[li].uv = (si / float(segs_c), 0.02 + 0.12 * (ri / float(rings_c - 1)))
        cuff_obj = bpy.data.objects.new(f"Hero_Cuff_{side_name}", cuff_m)
        sc.collection.objects.link(cuff_obj)
        cuff_obj.matrix_world = mesh_sweater.matrix_world.copy()
        cuff_obj.data.materials.append(mat_sweater)
        cuff_obj.vertex_groups.new(name=b_fa_nm).add(list(range(len(cuff_m.vertices))), 1.0, "REPLACE")
        extra_sweater_objs.append(cuff_obj)

    # Recalculate consistent outward normals & cylindrical/tubular knit UVs across the unified sweater!
    bmesh.ops.recalc_face_normals(bm_sw, faces=bm_sw.faces)
    bm_sw.faces.ensure_lookup_table()
    uv_sw = bm_sw.loops.layers.uv.active
    if uv_sw:
        for f in bm_sw.faces:
            f.smooth = True
            f.material_index = 0
            zs_p = [(mw_u @ v.co).z for v in f.verts]
            xs_p = [abs((mw_u @ v.co).x) for v in f.verts]
            is_hem_rib = max(xs_p) < 0.20 and max(zs_p) <= 0.874
            for lp in f.loops:
                pw = mw_u @ lp.vert.co
                t_a = arm_progress(pw)
                if t_a > 0.08 and abs(pw.x) > 0.16:
                    sh_ref = sh_L if pw.x > 0 else sh_R
                    ax_ref = axis_L if pw.x > 0 else axis_R
                    u_d = ax_ref.normalized()
                    up_o = (Vector((0, 0, 1)) - u_d * u_d.z).normalized()
                    fw_o = u_d.cross(up_o).normalized()
                    rel = pw - (sh_ref + ax_ref * t_a)
                    ang = (math.atan2(rel.dot(fw_o), rel.dot(up_o)) / (2.0 * math.pi)) % 1.0
                    lp[uv_sw].uv = (ang, 0.20 + 0.76 * (1.0 - min(1.0, t_a / 0.90)))
                else:
                    ang = (math.atan2(pw.y, pw.x) / (2.0 * math.pi)) % 1.0
                    if is_hem_rib:
                        v_c = 0.02 + 0.12 * max(0.0, min(1.0, (pw.z - 0.832) / 0.042))
                    else:
                        v_c = 0.20 + 0.76 * max(0.0, min(1.0, (pw.z - 0.832) / 0.48))
                    lp[uv_sw].uv = (ang * 2.0, v_c)

    bm_sw.to_mesh(mesh_sweater.data)
    bm_sw.free()
    mesh_sweater.data.update()

    # Assign smooth anatomical skinning weights to newly bridged forearm vertices (`t_a > 0.205`) while keeping original weights on torso & shoulders!
    vg_map_sw = {vg.index: vg.name for vg in mesh_sweater.vertex_groups}
    vg_larm = mesh_sweater.vertex_groups.get("LeftArm") or mesh_sweater.vertex_groups.new(name="LeftArm")
    vg_lfa = mesh_sweater.vertex_groups.get("LeftForeArm") or mesh_sweater.vertex_groups.new(name="LeftForeArm")
    vg_rarm = mesh_sweater.vertex_groups.get("RightArm") or mesh_sweater.vertex_groups.new(name="RightArm")
    vg_rfa = mesh_sweater.vertex_groups.get("RightForeArm") or mesh_sweater.vertex_groups.new(name="RightForeArm")

    for v in mesh_sweater.data.vertices:
        pw = mw_u @ v.co
        t_a = arm_progress(pw)
        if t_a > 0.208 and abs(pw.x) > 0.18:
            # Clear any existing groups on newly extruded sleeve verts and assign smooth UpperArm <-> ForeArm blend across elbow!
            for vg in mesh_sweater.vertex_groups:
                vg.remove([v.index])
            if pw.x > 0:
                w_fa = smoothstep(t_elbow_L - 0.09, t_elbow_L + 0.09, t_a)
                if 1.0 - w_fa > 1e-4:
                    vg_larm.add([v.index], 1.0 - w_fa, "REPLACE")
                if w_fa > 1e-4:
                    vg_lfa.add([v.index], w_fa, "REPLACE")
            else:
                w_fa = smoothstep(t_elbow_R - 0.09, t_elbow_R + 0.09, t_a)
                if 1.0 - w_fa > 1e-4:
                    vg_rarm.add([v.index], 1.0 - w_fa, "REPLACE")
                if w_fa > 1e-4:
                    vg_rfa.add([v.index], w_fa, "REPLACE")

    # Add glossy AirPods Pro on Left Ear (`Mat_Hero_Earbud`)
    extra_upper_objs = []
    bm_ear = bmesh.new()
    res_head = bmesh.ops.create_uvsphere(bm_ear, u_segments=24, v_segments=18, radius=0.0072)
    ear_pos = Vector((0.085, -0.011, 1.452))
    for v in res_head["verts"]:
        p = Vector((v.co.x * 0.82, v.co.y * 1.08, v.co.z * 0.95))
        v.co = inv_u @ (ear_pos + p)
    res_stem = bmesh.ops.create_cone(bm_ear, cap_ends=True, cap_tris=False, segments=18, radius1=0.0024, radius2=0.0031, depth=0.016)
    rot_stem = Matrix.Rotation(math.radians(16), 3, "X") @ Matrix.Rotation(math.radians(-10), 3, "Y")
    stem_center = ear_pos + Vector((0.0015, -0.002, -0.0095))
    for v in res_stem["verts"]:
        v.co = inv_u @ (stem_center + rot_stem @ v.co)
    ear_m = bpy.data.meshes.new("Earbud_HD_M")
    bm_ear.to_mesh(ear_m)
    bm_ear.free()
    for p in ear_m.polygons:
        p.use_smooth = True
        p.material_index = EARBUD_MAT_IDX
    uv_ear = ear_m.uv_layers.new(name=mesh_upper.data.uv_layers.active.name)
    for lp in uv_ear.data:
        lp.uv = (0.5, 0.5)
    ear_obj = bpy.data.objects.new("Hero_LeftEarbud_HD", ear_m)
    sc.collection.objects.link(ear_obj)
    ear_obj.matrix_world = mesh_upper.matrix_world.copy()
    for mt in mesh_upper.data.materials:
        ear_obj.data.materials.append(mt)
    ear_obj.vertex_groups.new(name="Head").add(list(range(len(ear_m.vertices))), 1.0, "REPLACE")
    extra_upper_objs.append(ear_obj)

    # Add soft 3D ribbed crewneck collar hugging the anatomical neck contour (crisp round crewneck, zero boat-neck wideness or back gap!)
    collar_pts = [mw_u @ v.co for v in mesh_sweater.data.vertices if abs((mw_u @ v.co).x) < 0.095 and 1.245 <= (mw_u @ v.co).z <= 1.318]
    if collar_pts:
        bm_col = bmesh.new()
        segs_col = 44
        rings_col = 12
        cx_c = 0.0
        cy_c = 0.004
        rx_c = 0.068
        ry_c = 0.070
        grid_col = []
        tube_r = 0.0135
        for si in range(segs_col):
            ang = (si / segs_col) * 2.0 * math.pi
            cs_a, sn_a = math.cos(ang), math.sin(ang)
            z_center = 1.274 + 0.015 * sn_a - 0.003 * (cs_a ** 2)
            p_rim = Vector((cx_c + cs_a * rx_c, cy_c + sn_a * ry_c, z_center))
            out_dir = Vector((cs_a, sn_a, -0.15)).normalized()
            up_dir = Vector((0, 0, 1))
            row = []
            for ri in range(rings_col):
                phi = (ri / rings_col) * 2.0 * math.pi
                rib = 1.0 + 0.045 * math.cos(ang * 26.0)
                p_w = p_rim + (out_dir * math.cos(phi) + up_dir * math.sin(phi)) * (tube_r * rib)
                row.append(bm_col.verts.new(inv_u @ p_w))
            grid_col.append(row)
        for si in range(segs_col):
            sn = (si + 1) % segs_col
            for ri in range(rings_col):
                rn = (ri + 1) % rings_col
                bm_col.faces.new((grid_col[si][ri], grid_col[sn][ri], grid_col[sn][rn], grid_col[si][rn]))
        bm_col.normal_update()
        col_m = bpy.data.meshes.new("Sweater_Collar_M")
        bm_col.to_mesh(col_m)
        bm_col.free()
        uv_col = col_m.uv_layers.new(name=mesh_sweater.data.uv_layers.active.name)
        for poly in col_m.polygons:
            poly.use_smooth = True
            poly.material_index = 0
            for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
                vi = col_m.loops[li].vertex_index
                si = vi // rings_col
                ri = vi % rings_col
                uv_col.data[li].uv = (si / float(segs_col), 0.02 + 0.12 * (ri / float(rings_col)))
        col_obj = bpy.data.objects.new("Hero_SweaterCollar", col_m)
        sc.collection.objects.link(col_obj)
        col_obj.matrix_world = mesh_sweater.matrix_world.copy()
        col_obj.data.materials.append(mat_sweater)
        col_obj.vertex_groups.new(name="Spine").add(list(range(len(col_m.vertices))), 0.72, "REPLACE")
        col_obj.vertex_groups.new(name="neck").add(list(range(len(col_m.vertices))), 0.28, "REPLACE")
        extra_sweater_objs.append(col_obj)

    hem_slice = [mw_u @ v.co for v in mesh_sweater.data.vertices if abs((mw_u @ v.co).x) < 0.20 and 0.830 <= (mw_u @ v.co).z <= 0.850]
    if hem_slice:
        bm_w = bmesh.new()
        segs_w = 40
        cx_w = 0.5 * (min(p.x for p in hem_slice) + max(p.x for p in hem_slice))
        cy_w = 0.5 * (min(p.y for p in hem_slice) + max(p.y for p in hem_slice))
        rx_w = 0.48 * (max(p.x for p in hem_slice) - min(p.x for p in hem_slice))
        ry_w = 0.48 * (max(p.y for p in hem_slice) - min(p.y for p in hem_slice))
        outer_row = [bm_w.verts.new(inv_u @ Vector((cx_w + math.cos(2*math.pi*si/segs_w)*rx_w, cy_w + math.sin(2*math.pi*si/segs_w)*ry_w, 0.833))) for si in range(segs_w)]
        inner_row = [bm_w.verts.new(inv_u @ Vector((cx_w + math.cos(2*math.pi*si/segs_w)*rx_w*0.76, cy_w + math.sin(2*math.pi*si/segs_w)*ry_w*0.76, 0.831))) for si in range(segs_w)]
        for si in range(segs_w):
            sn = (si + 1) % segs_w
            bm_w.faces.new((inner_row[si], inner_row[sn], outer_row[sn], outer_row[si]))
        bm_w.normal_update()
        wb_m = bpy.data.meshes.new("Sweater_InnerSeal_M")
        bm_w.to_mesh(wb_m)
        bm_w.free()
        uv_wb = wb_m.uv_layers.new(name=mesh_sweater.data.uv_layers.active.name)
        for poly in wb_m.polygons:
            poly.use_smooth = True
            poly.material_index = 0
            for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
                uv_wb.data[li].uv = (0.5, 0.04)
        wb_obj = bpy.data.objects.new("Hero_SweaterInnerSeal", wb_m)
        sc.collection.objects.link(wb_obj)
        wb_obj.matrix_world = mesh_sweater.matrix_world.copy()
        wb_obj.data.materials.append(mat_sweater)
        wb_obj.vertex_groups.new(name="Hips").add(list(range(len(wb_m.vertices))), 1.0, "REPLACE")
        extra_sweater_objs.append(wb_obj)

    if extra_upper_objs:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = mesh_upper
        mesh_upper.select_set(True)
        for eo in extra_upper_objs:
            eo.select_set(True)
        bpy.ops.object.join()

    if extra_sweater_objs:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = mesh_sweater
        mesh_sweater.select_set(True)
        for eo in extra_sweater_objs:
            eo.select_set(True)
        bpy.ops.object.join()

    # Clean femur bleed from `mesh_sweater` lower hem so sweater hem never stretches weirdly when legs stride or sit!
    leg_bone_set = {"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}
    vg_u_hips = mesh_sweater.vertex_groups.get("Hips") or mesh_sweater.vertex_groups.new(name="Hips")
    vg_u_sp02 = mesh_sweater.vertex_groups.get("Spine02") or mesh_sweater.vertex_groups.new(name="Spine02")
    vg_u_map = {vg.index: vg.name for vg in mesh_sweater.vertex_groups}
    for v in mesh_sweater.data.vertices:
        pw = mesh_sweater.matrix_world @ v.co
        if abs(pw.x) < 0.22 and pw.z < 1.05:
            leg_w = 0.0
            for g in list(v.groups):
                bn = vg_u_map.get(g.group)
                if bn in leg_bone_set and g.weight > 1e-5:
                    leg_w += g.weight
                    mesh_sweater.vertex_groups[bn].remove([v.index])
            if leg_w > 1e-5:
                cur_hips = sum(g.weight for g in v.groups if vg_u_map.get(g.group) == "Hips")
                cur_sp02 = sum(g.weight for g in v.groups if vg_u_map.get(g.group) == "Spine02")
                sp_share = smoothstep(0.88, 0.98, pw.z) * 0.55
                vg_u_hips.add([v.index], cur_hips + leg_w * (1.0 - sp_share), "REPLACE")
                if sp_share > 0.01:
                    vg_u_sp02.add([v.index], cur_sp02 + leg_w * sp_share, "REPLACE")

    # Retarget lower mesh (`Hero_WinterJeansShoes`) cleanly!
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
            if avg_z > 0.73:
                for lp in f.loops:
                    uv = lp[uv_l].uv
                    ix = min(w_l - 1, max(0, int((uv.x % 1.0) * w_l)))
                    iy = min(h_l - 1, max(0, int((uv.y % 1.0) * h_l)))
                    cr, cg, cb = px_l[iy, ix, :3]
                    if cg > cb - 0.01:
                        has_green = True
                        break
            if has_green or avg_z > 0.785:
                for lp in f.loops:
                    pw = mw_l @ lp.vert.co
                    u_s = 0.002 + ((math.atan2(pw.y, pw.x) / (2.0 * math.pi)) % 1.0) * 0.018
                    v_s = 0.002 + max(0.0, min(1.0, (pw.z - 0.73) / 0.14)) * 0.018
                    lp[uv_l].uv = (u_s, v_s)

    del_l = []
    spine_center_xy = Vector((-0.003, 0.001))
    for idx_v, v in enumerate(bm_l.verts):
        pw_orig = mw_l @ v.co
        if pw_orig.z > 0.865 or (pw_orig.z > 0.72 and abs(pw_orig.x) > 0.24):
            del_l.append(v)
            continue
        pw = pw_orig + vert_deltas[idx_v]
        if pw.z < 0.0 and pw_orig.z < 0.05:
            pw.z = max(0.0, pw.z)
        if pw.z > 0.785:
            tuck = 0.22 * smoothstep(0.785, 0.855, pw.z)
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

    vg_names_all = {vg.index: vg.name for vg in mesh_lower.vertex_groups}
    for v in mesh_lower.data.vertices:
        pw = mesh_lower.matrix_world @ v.co
        z_start = 0.775 if pw.y < -0.02 else 0.795
        if pw.z > z_start:
            blend_hips = smoothstep(z_start, z_start + 0.048, pw.z)
            if blend_hips > 0.01:
                cur_w = {vg_names_all[g.group]: g.weight for g in v.groups if g.group in vg_names_all}
                sp_ratio = smoothstep(0.82, 0.855, pw.z) * 0.38
                new_w = {bn: w_val * (1.0 - blend_hips) for bn, w_val in cur_w.items()}
                new_w["Hips"] = new_w.get("Hips", 0.0) + (1.0 - sp_ratio) * blend_hips
                new_w["Spine02"] = new_w.get("Spine02", 0.0) + sp_ratio * blend_hips
                for vg in mesh_lower.vertex_groups:
                    if vg.name in new_w and new_w[vg.name] > 1e-4:
                        vg.add([v.index], new_w[vg.name], "REPLACE")
                    else:
                        vg.remove([v.index])

    # APPLY GRACEFUL, AGILE ~3.35-HEAD STYLIZED TEEN PROPORTIONING (supple silhouette, longer agile legs & natural shoulders!)
    apply_qchibi_rest_proportion(
        arm,
        [mesh_upper, mesh_sweater, mesh_lower],
        z_ankle=0.145,
        z_hip=0.84,
        z_neck=1.285,
        leg_scale=0.76,
        torso_scale=0.88,
        torso_plump_xy=1.03,
        arm_len_scale=0.84,
        arm_girth_scale=1.10,
        head_scale=1.30,
        neck_len_scale=0.60,
        head_scale_xyz=(1.32, 1.30, 1.30),
    )

    weld_and_clean_decimate(mesh_upper, target_tris=22000, weld_dist=0.00008)
    weld_and_clean_decimate(mesh_sweater, target_tris=15000, weld_dist=0.00008)
    weld_and_clean_decimate(mesh_lower, target_tris=16000, weld_dist=0.00008)

    if mesh_lower.data.materials:
        mesh_lower.data.materials[0].name = "Mat_Hero_Lower"
        bsdf_l0 = next((n for n in mesh_lower.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_l0:
            set_bsdf(bsdf_l0, ["Roughness"], 0.62)

    bpy.context.view_layer.update()
    raw_zs = [(mesh_upper.matrix_world @ v.co).z for v in mesh_upper.data.vertices] + [(mesh_lower.matrix_world @ v.co).z for v in mesh_lower.data.vertices]
    raw_h = max(raw_zs) - min(raw_zs)
    b_head_z = (arm.matrix_world @ arm.data.bones["Head"].head_local).z
    b_sp_z = (arm.matrix_world @ arm.data.bones["Spine"].head_local).z
    crown_z = max(raw_zs)
    print(f"[V20 HERO METRICS] raw_h={raw_h:.4f}m, head_z={b_head_z:.4f}, crown_above_head={(crown_z - b_head_z):.4f}m, spine_z={b_sp_z:.4f}")

    # ==========================================================================
    # AUTHOR ALL 11 FLUID SKELETAL ANIMATIONS (Real Mocap Walk/Run + Expressive Carousel & Idle!)
    # ==========================================================================
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    def make_custom_action(name, keyframes_fn):
        act = bpy.data.actions.new(name=name)
        arm.animation_data_create()
        arm.animation_data.action = act
        keyframes_fn()
        ensure_cyclic_smooth_fcurves(act)
        arm.animation_data.action = None
        reset_pose(arm)
        return act

    # 1) `Walking_A` & `Running_A`: Baked from 24-frame / 15-frame REAL human motion capture!
    act_walk = bake_world_deltas_to_action(arm, "Walking_A", mocap_walk_samples)
    act_run = bake_world_deltas_to_action(arm, "Running_A", mocap_run_samples)

    # Measure physical ground-stance stride speed of baked `Walking_A` & `Running_A` so Three.js `walkRef` / `runRef` have ZERO foot-slip!
    for label_s, act_s in [("WALK", act_walk), ("RUN", act_run)]:
        arm.animation_data_create()
        arm.animation_data.action = act_s
        if hasattr(act_s, "slots") and len(act_s.slots) > 0:
            arm.animation_data.action_slot = act_s.slots[0]
        f0_s, f1_s = int(round(act_s.frame_range[0])), int(round(act_s.frame_range[1]))
        ys_toe = []
        for fs in range(f0_s, f1_s + 1):
            sc.frame_set(fs)
            bpy.context.view_layer.update()
            ys_toe.append((arm.matrix_world @ arm.pose.bones["LeftToeBase"].head).y)
        stride_half = max(ys_toe) - min(ys_toe)
        dur_s = max(1e-3, (f1_s - f0_s) / 24.0)
        # Full cycle = 2 steps (approx 2 * stride_half distance per cycle)
        print(f"[MOCAP STRIDE {label_s}] frames={f1_s - f0_s}, dur={dur_s:.3f}s, foot_swing={stride_half:.3f}m, est_speed={(2.0 * stride_half / dur_s):.2f}m/s")
        arm.animation_data.action = None
        reset_pose(arm)

    # 2) `Idle`: Relaxed natural stance (arms lowered comfortably `-35°` by sides, thumbs forward / palms facing thighs, subtle contrapposto & breathing!)
    def kf_idle():
        for f in range(0, 73, 6):
            ph = (f / 72.0) * 2.0 * math.pi
            br = 0.5 - 0.5 * math.cos(ph * 2.0)      # Smooth 2x breathing per 3s cycle
            sw = math.sin(ph)                         # Gentle hip/head weight shift
            sw2 = math.cos(ph)
            reset_pose(arm)
            # Relaxed natural shoulder & arm hang beside outer pockets (zero A-pose stiffness, zero hands-in-front clasp!)
            rotate_pose_bone_world(arm, "LeftShoulder", (0, -1, 0), math.radians(-4.0 + 1.2 * br))
            rotate_pose_bone_world(arm, "RightShoulder", (0, -1, 0), math.radians(4.0 - 1.2 * br))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-32.0 + 1.4 * br))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(32.0 - 1.4 * br))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-2.0 + 2.2 * sw))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-1.5 - 2.2 * sw))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-10.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-9.5 - 2.0 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-9.0))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(9.0))
            rotate_pose_bone_world(arm, "LeftHand", (0, -1, 0), math.radians(-5.0))
            rotate_pose_bone_world(arm, "RightHand", (0, -1, 0), math.radians(5.0))

            # Subtle contrapposto hip shift & knee softness
            translate_pose_bone_world(arm, "Hips", (0.012 * sw, 0.0, -0.008 + 0.006 * br))
            rotate_pose_bone_world(arm, "Hips", (0, -1, 0), math.radians(1.8 * sw))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-3.0 - 2.0 * sw))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-3.0 + 2.0 * sw))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(5.0 + 3.0 * max(0.0, sw)))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(5.0 + 3.0 * max(0.0, -sw)))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-2.0))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(-2.0))

            rotate_pose_bone_world(arm, "Spine02", (0, -1, 0), math.radians(-1.5 * sw))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-1.8 * br))
            rotate_pose_bone_world(arm, "neck", (0, 0, 1), math.radians(2.5 * sw2))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(4.2 * sw))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(1.8 * sw2))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-1.5 + 2.0 * br))
            key_all_pose_bones(arm, f)

    # 3) `Ride_Horse_Idle`: Supple, joyful 48-frame equestrian carousel riding motion!
    #    - Graceful thigh drape (`20.5°` abduction) hugging the slimmed saddle, toes resting in golden stirrups
    #    - Both hands reaching forward & inward with vertical thumb-up grip around the central brass pole (`0.25m` ahead)
    #    - Supple equestrian posting/cushioning spine, elbow & ankle follow-through synced to the bobbing horse!
    def kf_ride_horse():
        for f in range(0, 49, 4):
            ph = (f / 48.0) * 2.0 * math.pi
            bob = math.sin(ph * 2.0)          # 2 galloping bobs per 2.0s cycle (1.0s per bob, synced in hero.js!)
            bob_lag = math.sin(ph * 2.0 - 0.60)
            look = math.sin(ph)               # Cheerful slow side-to-side sightseeing!
            reset_pose(arm)

            translate_pose_bone_world(arm, "Hips", (0.005 * look, 0.01, -0.150 + 0.016 * bob))
            rotate_pose_bone_world(arm, "Hips", (1, 0, 0), math.radians(5.0 + 4.2 * bob))

            # Supple equestrian leg drape: thighs hug saddle (`±20.5°`), knees softly cushioning (`52°`), heels gently springy in stirrups!
            for sgn, upleg, leg, foot, toe in [
                (1.0, "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"),
                (-1.0, "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase"),
            ]:
                rotate_pose_bone_world(arm, upleg, (1, 0, 0), math.radians(-45.0 - 4.5 * bob))
                rotate_pose_bone_world(arm, upleg, (0, 0, 1), math.radians(sgn * 20.5))
                rotate_pose_bone_world(arm, upleg, (0, -1, 0), math.radians(sgn * 4.5))
                rotate_pose_bone_world(arm, leg, (1, 0, 0), math.radians(52.0 + 5.5 * bob_lag))
                rotate_pose_bone_world(arm, leg, (0, -1, 0), math.radians(-sgn * 5.0))
                rotate_pose_bone_world(arm, foot, (1, 0, 0), math.radians(-8.0 - 4.0 * bob_lag))
                rotate_pose_bone_world(arm, toe, (1, 0, 0), math.radians(6.0))

            # Supple spine & cheerful sightseeing head motion
            rotate_pose_bone_world(arm, "Spine02", (1, 0, 0), math.radians(4.0 - 3.6 * bob_lag))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(3.0 - 2.8 * bob_lag))
            rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(4.0 * look))
            rotate_pose_bone_world(arm, "neck", (0, 0, 1), math.radians(5.5 * look))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(9.5 * look))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-2.5 + 3.6 * bob_lag))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(3.5 * look))

            # Relaxed arms reaching forward & inward at chest height to wrap vertically around the central brass pole (`0.25m` forward)
            # Right hand slightly higher on the pole than left hand — authentic human carousel posture, clear of chin/face!
            rotate_pose_bone_world(arm, "LeftShoulder", (0, -1, 0), math.radians(-5.0))
            rotate_pose_bone_world(arm, "RightShoulder", (0, -1, 0), math.radians(5.0))

            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-30.0))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-31.0 + 4.2 * bob_lag))
            rotate_pose_bone_world(arm, "LeftArm", (0, 0, 1), math.radians(-18.0))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-36.0 - 3.8 * bob_lag))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-33.0))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, -1, 0), math.radians(-62.0))
            rotate_pose_bone_world(arm, "LeftHand", (0, 0, 1), math.radians(-12.0))

            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(28.0))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-39.0 + 4.2 * bob_lag))
            rotate_pose_bone_world(arm, "RightArm", (0, 0, 1), math.radians(20.0))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-38.0 - 3.8 * bob_lag))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(35.0))
            rotate_pose_bone_world(arm, "RightForeArm", (0, -1, 0), math.radians(62.0))
            rotate_pose_bone_world(arm, "RightHand", (0, 0, 1), math.radians(12.0))

            key_all_pose_bones(arm, f)

    # 4) `Sit_Chair_Idle` (Mini Train / Ferris / Coaster): Hands resting naturally on thighs/lap instead of robotic zombie-arms!
    def kf_sit_chair():
        for f in range(0, 49, 6):
            ph = (f / 48.0) * 2.0 * math.pi
            br = 0.5 - 0.5 * math.cos(ph)
            look = math.sin(ph)
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.01, -0.25))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-84))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-84))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(82 + 2.0 * look))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(82 - 2.0 * look))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(2))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(2))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, 0, 1), math.radians(6))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, 0, 1), math.radians(-6))

            # Hands resting comfortably on knees/lap (`LeftArm` lowered `-28°`, forearms angled gently down onto lap)
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-28))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(28))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-24 - 1.2 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-24 - 1.2 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-42))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-42))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-22))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(22))
            rotate_pose_bone_world(arm, "LeftHand", (1, 0, 0), math.radians(18))
            rotate_pose_bone_world(arm, "RightHand", (1, 0, 0), math.radians(18))

            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-1.5 * br))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(6.5 * look))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(2.5 * look))
            key_all_pose_bones(arm, f)

    def kf_sit_sled():
        for f, br in [(0, 0.0), (12, 0.5), (24, 1.0), (36, 0.5), (48, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.03, -0.35))
            rotate_pose_bone_world(arm, "Spine02", (1, 0, 0), math.radians(8.0 + 2.0 * br))
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-95))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-95))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(30))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(30))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(14))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(14))
            rotate_pose_bone_world(arm, "LeftUpLeg", (0, 0, 1), math.radians(6))
            rotate_pose_bone_world(arm, "RightUpLeg", (0, 0, 1), math.radians(-6))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-26))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(26))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-36 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-36 - 2.0 * br))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-32))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-32))
            rotate_pose_bone_world(arm, "LeftForeArm", (0, 0, 1), math.radians(-16))
            rotate_pose_bone_world(arm, "RightForeArm", (0, 0, 1), math.radians(16))
            key_all_pose_bones(arm, f)

    def kf_jump_start():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.07))
        rotate_pose_bone_world(arm, "Spine02", (1, 0, 0), math.radians(10))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-32))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-32))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(52))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(52))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-24))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(24))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(26))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(26))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, 0.04))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-44))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-14))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(52))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(30))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-14))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(14))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-76))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-60))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-30))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-26))
        key_all_pose_bones(arm, 10)

    def kf_jump_idle():
        for f, ph in [(0, 0.0), (12, 1.0), (24, 0.0)]:
            reset_pose(arm)
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-38 - 6 * ph))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-16 + 6 * ph))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(50))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(38))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-14))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(14))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-62 - 8 * ph))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-54 + 8 * ph))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-28))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-28))
            key_all_pose_bones(arm, f)

    def kf_jump_land():
        reset_pose(arm)
        translate_pose_bone_world(arm, "Hips", (0, 0, -0.07))
        rotate_pose_bone_world(arm, "Spine02", (1, 0, 0), math.radians(9))
        rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(48))
        rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(48))
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-22))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(22))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-16))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-31.0))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(31.0))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-15))
        key_all_pose_bones(arm, 12)

    def kf_cheer():
        for f, sgn, lift in [(0, 0.0, 0.0), (8, 1.0, 1.0), (16, -1.0, 1.0), (24, 1.0, 1.0), (36, 0.0, 0.0)]:
            reset_pose(arm)
            if lift < 0.5:
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-31.0))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(31.0))
                rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-16))
                rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-15))
            else:
                rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-136))
                rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-136))
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(16 + 14 * sgn))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-16 + 14 * sgn))
                rotate_pose_bone_world(arm, "LeftForeArm", (0, -1, 0), math.radians(16 * sgn))
                rotate_pose_bone_world(arm, "RightForeArm", (0, -1, 0), math.radians(16 * sgn))
                rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-7))
                translate_pose_bone_world(arm, "Hips", (0, 0, 0.04))
            key_all_pose_bones(arm, f)

    def kf_interact():
        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-31.0))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(31.0))
        key_all_pose_bones(arm, 0)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-24))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-22))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-112))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(-14))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-38))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(16))
        key_all_pose_bones(arm, 6)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-24))
        rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(18))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(12))
        rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-80))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-8))
        rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(-15))
        rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(7))
        key_all_pose_bones(arm, 12)

        reset_pose(arm)
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-31.0))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(31.0))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-16))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-15))
        key_all_pose_bones(arm, 20)

    all_actions = [
        act_walk,
        act_run,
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
        print(f"EXPORTED V20 FLUID HERO: {out_p} ({os.path.getsize(out_p)/1024:.1f} KB)")


def render_v20_qc_sheet():
    """Renders 5 macro poses side-by-side: Relaxed Idle Front, Idle Back, Mocap Walk Stride, Mocap Run Stride, and Carousel Horse Riding ON ACTUAL HORSE + POLE!"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    specs = [
        ("Idle", 18, -2.15, 8, 0.0),
        ("Idle", 18, -1.25, 180, 0.0),
        ("Walking_A", 5, -0.32, 34, 0.0),
        ("Running_A", 3, 0.65, 42, 0.0),
        ("Ride_Horse_Idle", 12, 1.85, 38, 0.35),
    ]

    for idx_h, (act_target, frm, x_pos, yaw_deg, z_pos) in enumerate(specs):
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
            sc.frame_set(frm)
        hw = bpy.data.objects.new(f"HeroWrap_{idx_h}", None)
        sc.collection.objects.link(hw)
        for o in ih:
            if o.parent is None:
                o.parent = hw
        # Scale to exact in-game height 1.54m!
        hw.scale = (1.54 / 1.44, 1.54 / 1.44, 1.54 / 1.44)
        hw.location = (x_pos, 0.0, z_pos)
        hw.rotation_euler = (0, 0, math.radians(yaw_deg))

    # Add actual Carousel Horse + Brass Pole under Pose #5 (`x = 1.85`) to visually verify leg-to-saddle & hand-to-pole fit!
    bh_horse = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(WEB_ASSETS_DIR, "carousel_horse.glb"))
    ih_horse = [o for o in bpy.data.objects if o not in bh_horse]
    for o in list(ih_horse):
        if "icosphere" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)
            ih_horse.remove(o)
    horse_wrap = bpy.data.objects.new("CarouselHorse_QC", None)
    sc.collection.objects.link(horse_wrap)
    for o in ih_horse:
        if o.parent is None:
            o.parent = horse_wrap
    # Match new v20 carousel mount alignment: slimmed x=0.32, y/z=0.50, facing SAME forward direction (`yaw = 38°`) as rider, with pole at +0.25m ahead!
    fwd_x = math.sin(math.radians(38))
    fwd_y = -math.cos(math.radians(38))
    horse_wrap.scale = (0.32, 0.50, 0.50)
    horse_wrap.location = (1.85 + fwd_x * 0.18, fwd_y * 0.18, -0.62)
    horse_wrap.rotation_euler = (0, 0, math.radians(38))

    # Add brass pole in front of rider on horse (`0.25m` along rider's forward `-Y` rotated by `38°`)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.026, depth=2.4, location=(1.85 + fwd_x * 0.25, fwd_y * 0.25, 1.1))
    pole = bpy.context.active_object
    pmat = bpy.data.materials.new("QC_BrassPole")
    pmat.use_nodes = True
    pbsdf = next(n for n in pmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(pbsdf, ["Base Color"], (0.92, 0.72, 0.28, 1.0))
    set_bsdf(pbsdf, ["Metallic"], 0.8)
    set_bsdf(pbsdf, ["Roughness"], 0.22)
    pole.data.materials.append(pmat)

    bpy.ops.mesh.primitive_plane_add(size=18, location=(0, 0, 0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QC_Floor")
    fmat.use_nodes = True
    set_bsdf(next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), ["Base Color"], (0.88, 0.92, 0.97, 1.0))
    floor.data.materials.append(fmat)

    cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
    sc.collection.objects.link(cam)
    cam.location = (-0.15, -4.15, 0.96)
    cam.rotation_euler = (math.radians(86.0), 0, 0)
    cam.data.lens = 30
    sc.camera = cam

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-22))
    sun.data.energy = 3.5
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(68), 0, math.radians(148))
    fill.data.energy = 1.9

    w_bg = bpy.data.worlds.new("NightW")
    sc.world = w_bg
    bg_node = next(n for n in w_bg.node_tree.nodes if n.type == "BACKGROUND")
    bg_node.inputs[0].default_value = (0.13, 0.19, 0.29, 1.0)
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            pass
    sc.render.resolution_x = 2000
    sc.render.resolution_y = 880
    qc_path = os.path.join(ART_DIR, "v20_fluid_hero_and_carousel_qc.png")
    sc.render.filepath = qc_path
    bpy.ops.render.render(write_still=True)
    print("V20_QC_RENDERED:", qc_path)


if __name__ == "__main__":
    build_fluid_player_hero_v20()
    render_v20_qc_sheet()
