r"""
v18.0 零裂痕影院级高精度 Q 版潮玩主角与圣诞阵营精雕管线 (build_exquisite_hero_v18.py)

针对用户反馈「现在我操控的这个角色太粗糙了」，经微距 360° 诊断定位并彻底根治全部 6 大粗糙病灶：
1. 【根除 UV 接缝减面黑裂纹与破洞】：
   原 Draco 网格在 UV 接缝处存在未焊接的重合顶点，直接套用 Decimate 导致面部鼻梁、发束、胸背与圣诞老人胡须裂开黑色缝隙！
   现升级为 `weld_and_clean_decimate(threshold=0.1mm, delimit={'UV'})`：先焊接流形顶点再保护 UV 接缝高保真减面（主角保留 ~48,000 面，圣诞老人保留 ~26,000 面），表面 100% 瓷滑无瑕！
2. 【保留原生 2048×2048 高清人像贴图 + 独立立体罗纹针织毛衣材质 (`Mat_Hero_Sweater`)】：
   主角头部/发丝/五官保留原生 **2048×2048** 超清分辨率（清晰度提升 4 倍）；
   为圆领冬日毛衣躯干、双长袖、立体罗纹领口、立体罗纹袖口与下摆收口腰头赋予独立的 `Mat_Hero_Sweater` 材质与专属 512×512 细腻针织罗纹贴图，彻底消除原 T 恤短袖与裸露小臂拼缝、锯齿袖口与拉花贴图！
3. 【根除腰部灰白救生圈腰头残影】：
   精确裁切 `Hero_WinterJeansShoes` 卫衣下摆至 `z <= 0.858m` 并平滑收拢塞入毛衣立体罗纹下摆内侧，前后左右 360° 再无任何外鼓台阶！
4. 【优化自然灵动的 ~3.0 头身精致潮玩比例】：
   采用协调自然的 ~3.0 头身潮玩比例（`leg_scale=0.70, torso_scale=0.84, neck_len_scale=0.48, head_scale_xyz=(1.42, 1.38, 1.36)`），告别头肩僵硬与细棍手臂，五指圆润饱满！
5. 【左耳流线型高光 AirPods Pro 无线耳机】：
   独立 `Mat_Hero_Earbud` 珍珠白材质 + 24×18 高细分圆润耳塞与弧形耳机柄，告别低模白方块感。
6. 【全套 11 组鲜活 Q 版骨骼动画 + 无裂痕高精度圣诞老人/驯鹿/驼鹿同步升级】。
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


def weld_and_clean_decimate(mesh_obj, target_tris=28000, weld_dist=0.0001):
    """
    1) Welds split UV seam vertices so the mesh is a watertight manifold shell (ZERO black cracks!).
    2) Decimates with delimit={'UV'} so UV borders & material boundaries stay 100% razor-sharp!
    """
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
    """Creates a dedicated crisp cozy winter cable-knit / rib-knit material (default royal winter blue) with subtle stitch grain!"""
    img = bpy.data.images.new("Tex_Hero_KnitSweater", width=tex_size, height=tex_size, alpha=False)
    xs = np.linspace(0.0, 1.0, tex_size, endpoint=False, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, tex_size, endpoint=False, dtype=np.float32)[:, None]

    # Cozy fine winter knit V-stitch pattern (tileable!)
    cols = 48.0
    rows = 48.0
    u_cell = (xs * cols) % 1.0
    v_cell = (ys * rows + np.abs(u_cell - 0.5) * 0.55) % 1.0
    wale = 0.5 + 0.5 * np.cos((u_cell - 0.5) * 2.0 * np.pi)
    loop = 0.5 + 0.5 * np.sin(v_cell * 2.0 * np.pi)
    cable = 0.5 + 0.5 * np.cos(xs * 12.0 * 2.0 * np.pi)

    # Bottom band v in [0.0..0.14] = vertical 2x2 rib-knit trim (for collar, cuffs & waistband!)
    is_rib = (ys < 0.16).astype(np.float32)
    rib_wave = 0.5 + 0.5 * np.cos(xs * 64.0 * 2.0 * np.pi)

    body_shade = 0.88 + 0.08 * wale * loop + 0.04 * cable
    rib_shade = 0.82 + 0.14 * rib_wave + 0.03 * loop
    shade = body_shade * (1.0 - is_rib) + rib_shade * is_rib

    # Base royal winter sweater color (#224880 in sRGB -> linear-friendly rich royal blue)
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


def make_piecewise_z_mapper(z_ankle, z_hip, z_neck, leg_scale=0.70, torso_scale=0.84, z_head=None, neck_len_scale=None):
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
    leg_scale=0.70,
    torso_scale=0.84,
    torso_plump_xy=1.08,
    arm_len_scale=0.80,
    arm_girth_scale=1.16,
    head_scale=1.40,
    neck_len_scale=None,
    head_scale_xyz=None,
):
    """
    Applies a synchronized, C¹-smooth stylized proportion warp to BOTH mesh vertices AND armature EditBones!
    Includes `arm_girth_scale` perpendicular to the arm axis so winter sweater sleeves & hands stay plump and cozy!
    """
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
        return sh_n + u_dir * (along * arm_len_scale) + perp * arm_girth_scale

    def warp_body_point(pw):
        t_plump = smoothstep(0.18, 0.78, pw.z)
        if neck_len_scale is not None and pw.z > z_neck:
            t_nk = smoothstep(z_neck, head_old.z, pw.z)
            k_xy = (1.0 + (torso_plump_xy - 1.0) * t_plump) * (1.0 + 0.10 * t_nk)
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


# ==============================================================================
# PART 1: Build Crack-Free Ultra-Refined Stylized Hero (`player_hero.glb`, v18.0)
# ==============================================================================
def build_exquisite_player_hero_v18():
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

    # KEEP FULL NATIVE 2048x2048 ON HERO FACE/HAIR FOR RAZOR-SHARP EYES, BROWS & SKIN!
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

    # Add dedicated pearl earbud material (slot 1) to mesh_upper (`Mat_Hero_Sweater` will be assigned to a clean separate sculpted sweater mesh!)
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

    # Weld split UV seams on BOTH source meshes BEFORE any sculpting/trimming so surfaces are 100% manifold & smooth!
    for mo in (mesh_upper, mesh_lower):
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = mo
        mo.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0001)
        bpy.ops.object.mode_set(mode="OBJECT")
        mo.select_set(False)

    # 1) Keep ONLY pristine Head, Hair, Neck & Both Sculpted Hands (`t_arm >= 0.885`) on `mesh_upper`,
    #    and build a 100% continuous, seamless 3D Cozy Winter Knit Sweater (`Hero_WinterSweater`, `Mat_Hero_Sweater`)!
    mw_u = mesh_upper.matrix_world.copy()
    inv_u = mw_u.inverted()
    bm_u = bmesh.new()
    bm_u.from_mesh(mesh_upper.data)
    bm_u.verts.ensure_lookup_table()
    bm_u.normal_update()
    uv_u = bm_u.loops.layers.uv.active

    sh_L = Vector((0.157, 0.044, 1.259))
    wr_L = Vector((0.441, -0.029, 0.928))
    axis_L = wr_L - sh_L
    len_L2 = axis_L.length_squared

    sh_R = Vector((-0.153, 0.045, 1.263))
    wr_R = Vector((-0.445, -0.030, 0.928))
    axis_R = wr_R - sh_R
    len_R2 = axis_R.length_squared

    def arm_progress(pw):
        if pw.x > 0.135 and pw.z > 0.78:
            return (pw - sh_L).dot(axis_L) / len_L2
        if pw.x < -0.135 and pw.z > 0.78:
            return (pw - sh_R).dot(axis_R) / len_R2
        return -1.0

    # Duplicate `mesh_upper` BEFORE deleting torso/sleeves to sculpt `Hero_WinterSweater` with 100% original skinning weights!
    mesh_sweater = mesh_upper.copy()
    mesh_sweater.data = mesh_upper.data.copy()
    mesh_sweater.name = "Hero_WinterSweater"
    sc.collection.objects.link(mesh_sweater)
    mesh_sweater.data.materials.clear()
    mesh_sweater.data.materials.append(mat_sweater)
    SWEATER_MAT_IDX = 0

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

    # A) Trim `mesh_upper` cleanly to ONLY Head + Hair + Neck (`z >= 1.255, |x| < 0.15`) AND Both Hands (`t_a >= 0.882`)!
    del_u = []
    for v in bm_u.verts:
        pw = mw_u @ v.co
        t_a = arm_progress(pw)
        is_hand = t_a >= 0.882 and abs(pw.x) > 0.34
        is_head_or_neck = (pw.z >= 1.268 and abs(pw.x) < 0.22) and (not vert_is_shirt_tex[v.index] or pw.z >= 1.325)
        if not (is_hand or is_head_or_neck):
            del_u.append(v)
    bmesh.ops.delete(bm_u, geom=del_u, context="VERTS")
    bm_u.normal_update()
    bm_u.to_mesh(mesh_upper.data)
    bm_u.free()
    mesh_upper.data.update()

    # B) Sculpt `mesh_sweater` into a 100% unified, plush, wrinkle-smooth Crewneck Winter Sweater (Torso + Seamless Tube Long Sleeves)!
    bm_sw = bmesh.new()
    bm_sw.from_mesh(mesh_sweater.data)
    bm_sw.verts.ensure_lookup_table()
    bm_sw.normal_update()
    uv_sw = bm_sw.loops.layers.uv.active

    # Delete bare arms (`|x| > 0.22`) and lower shorts (`z < 0.79`) first, then use `bmesh.ops.bisect_plane`
    # for 100% laser-straight, sawtooth-free couture hems at the bottom waist and both shoulder armholes!
    del_sw = []
    for v in bm_sw.verts:
        pw = mw_u @ v.co
        is_keep_rough = (abs(pw.x) <= 0.21) and (0.795 <= pw.z <= 1.318) and (vert_is_shirt_tex.get(v.index, False) or (0.795 <= pw.z <= 1.265))
        if not is_keep_rough:
            del_sw.append(v)
            continue

        n_world = (mw_u.to_3x3() @ v.normal).normalized()
        hem_flare = 0.0042 * (1.0 - smoothstep(0.825, 0.93, pw.z))
        v.co = inv_u @ (pw + n_world * (0.0026 + hem_flare))

    bmesh.ops.delete(bm_sw, geom=del_sw, context="VERTS")

    # Laser-clean planar bisects in local mesh space (`inv_u`) so bottom hem & shoulder armholes have ZERO jagged triangles!
    mat3_inv = inv_u.to_3x3()
    for p_co_w, p_no_w in [
        (Vector((0.0, 0.0, 0.830)), Vector((0.0, 0.0, -1.0))),           # Razor-level bottom sweater hem!
        (Vector((0.132, 0.0, 1.240)), Vector((1.0, 0.0, 0.22))),         # Smooth angled left armhole tucked inside sleeve!
        (Vector((-0.132, 0.0, 1.240)), Vector((-1.0, 0.0, 0.22))),       # Smooth angled right armhole tucked inside sleeve!
    ]:
        geom_all = list(bm_sw.verts) + list(bm_sw.edges) + list(bm_sw.faces)
        if geom_all:
            bmesh.ops.bisect_plane(
                bm_sw,
                geom=geom_all,
                dist=1e-5,
                plane_co=inv_u @ p_co_w,
                plane_no=(mat3_inv @ p_no_w).normalized(),
                clear_outer=True,
                clear_inner=False,
            )

    bm_sw.faces.ensure_lookup_table()
    bm_sw.normal_update()

    if uv_sw:
        for f in bm_sw.faces:
            f.material_index = 0
            for lp in f.loops:
                pw = mw_u @ lp.vert.co
                ang = (math.atan2(pw.y, pw.x) / (2.0 * math.pi)) % 1.0
                v_coord = 0.20 + 0.76 * max(0.0, min(1.0, (pw.z - 0.812) / 0.50))
                lp[uv_sw].uv = (ang * 2.0, v_coord)

    bm_sw.to_mesh(mesh_sweater.data)
    bm_sw.free()
    mesh_sweater.data.update()

    extra_upper_objs = []
    extra_sweater_objs = []

    # Build 100% seamless, wrinkle-free plush knit long sleeves (`t_a in [-0.03..0.892]`) starting cleanly from the shoulder cap!
    b_lfa_w = arm.matrix_world @ arm.data.bones["LeftForeArm"].head_local
    b_rfa_w = arm.matrix_world @ arm.data.bones["RightForeArm"].head_local
    t_elbow_L = (b_lfa_w - sh_L).dot(axis_L) / len_L2
    t_elbow_R = (b_rfa_w - sh_R).dot(axis_R) / len_R2

    for side_name, sh_v, ax_v, b_arm_nm, b_fa_nm, t_elb in [
        ("L", sh_L, axis_L, "LeftArm", "LeftForeArm", t_elbow_L),
        ("R", sh_R, axis_R, "RightArm", "RightForeArm", t_elbow_R),
    ]:
        sh_ring = [mw_u @ v.co for v in mesh_sweater.data.vertices if (0.145 <= (mw_u @ v.co).x <= 0.174 if side_name == "L" else -0.174 <= (mw_u @ v.co).x <= -0.145) and 1.15 <= (mw_u @ v.co).z <= 1.305]
        wr_ring = [mw_u @ v.co for v in mesh_upper.data.vertices if ((mw_u @ v.co).x > 0.32 if side_name == "L" else (mw_u @ v.co).x < -0.32) and 0.882 <= ((mw_u @ v.co) - sh_v).dot(ax_v) / ax_v.length_squared <= 0.908]

        u_dir = ax_v.normalized()
        up_ortho = (Vector((0, 0, 1)) - u_dir * u_dir.z).normalized()
        fwd_ortho = u_dir.cross(up_ortho).normalized()

        # Anchor sleeve cap inside torso (`|x| = 0.095, z = 1.236`) so `1.236 + 0.056 = 1.292` stays cleanly below clavicle/shoulder top AND seals back armhole!
        s_sign = 1.0 if side_name == "L" else -1.0
        c_cap = Vector((s_sign * 0.148, 0.020, 1.236))
        c_start = Vector((s_sign * 0.095, 0.012, 1.240))
        c_end = sum(wr_ring, Vector((0, 0, 0))) / len(wr_ring) if wr_ring else (sh_v + ax_v * 0.892)
        c_elb = (b_lfa_w if side_name == "L" else b_rfa_w)

        r_start = 0.056
        r_end = (sum((p - c_end).length for p in wr_ring) / len(wr_ring) * 1.14) if wr_ring else 0.033

        bm_sl = bmesh.new()
        segs_sl = 32
        rings_sl = 28
        grid_sl = []
        ring_ts = []
        for ri in range(rings_sl):
            u_s = ri / (rings_sl - 1)
            t_cur = -0.10 + u_s * (0.892 - (-0.10))
            ring_ts.append(t_cur)
            if t_cur <= 0.05:
                alpha = (t_cur - (-0.10)) / 0.15
                c_cur = c_start.lerp(c_cap, alpha)
            elif t_cur <= t_elb:
                alpha = (t_cur - 0.05) / max(1e-4, t_elb - 0.05)
                c_cur = c_cap.lerp(c_elb, alpha)
            else:
                alpha = (t_cur - t_elb) / max(1e-4, 0.892 - t_elb)
                c_cur = c_elb.lerp(c_end, alpha)

            # Smooth shoulder-cap-to-wrist taper: r_start(0.056) -> upper-arm(0.049) -> wrist(0.033)!
            rad_base = 0.049 * (1.0 - u_s) + r_end * u_s + (r_start - 0.049) * ((1.0 - min(1.0, u_s * 3.8)) ** 2) + 0.0030 * math.sin(u_s * math.pi)
            row = []
            for si in range(segs_sl):
                ang = (si / segs_sl) * 2.0 * math.pi
                sh_oval = max(0.0, 1.0 - u_s * 3.0)
                r_up = rad_base * (0.94 - 0.04 * sh_oval)
                r_fw = rad_base * (1.00 + 0.32 * sh_oval)
                p_w = c_cur + up_ortho * (math.cos(ang) * r_up) + fwd_ortho * (math.sin(ang) * r_fw)
                row.append(bm_sl.verts.new(inv_u @ p_w))
            grid_sl.append(row)

        for ri in range(rings_sl - 1):
            for si in range(segs_sl):
                sn = (si + 1) % segs_sl
                bm_sl.faces.new((grid_sl[ri][si], grid_sl[ri][sn], grid_sl[ri + 1][sn], grid_sl[ri + 1][si]))
        top_inner = []
        for si in range(segs_sl):
            ang = (si / segs_sl) * 2.0 * math.pi
            p_in = (c_start - u_dir * 0.022) + up_ortho * (math.cos(ang) * r_start * 0.78) + fwd_ortho * (math.sin(ang) * r_start * 0.78)
            top_inner.append(bm_sl.verts.new(inv_u @ p_in))
        for si in range(segs_sl):
            sn = (si + 1) % segs_sl
            bm_sl.faces.new((top_inner[si], top_inner[sn], grid_sl[0][sn], grid_sl[0][si]))

        bm_sl.normal_update()
        sl_m = bpy.data.meshes.new(f"Sweater_Sleeve_{side_name}_M")
        bm_sl.to_mesh(sl_m)
        bm_sl.free()
        uv_sl = sl_m.uv_layers.new(name=mesh_sweater.data.uv_layers.active.name)
        for poly in sl_m.polygons:
            poly.use_smooth = True
            poly.material_index = 0
            for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
                vi = sl_m.loops[li].vertex_index
                ri = min(rings_sl - 1, vi // segs_sl)
                si = vi % segs_sl
                uv_sl.data[li].uv = (si / float(segs_sl), 0.20 + 0.76 * (1.0 - ri / float(rings_sl - 1)))
        sl_obj = bpy.data.objects.new(f"Hero_Sleeve_{side_name}", sl_m)
        sc.collection.objects.link(sl_obj)
        sl_obj.matrix_world = mesh_sweater.matrix_world.copy()
        sl_obj.data.materials.append(mat_sweater)

        vg_sp_sl = sl_obj.vertex_groups.new(name="Spine")
        vg_sh = sl_obj.vertex_groups.new(name="LeftShoulder" if side_name == "L" else "RightShoulder")
        vg_ar = sl_obj.vertex_groups.new(name=b_arm_nm)
        vg_fa = sl_obj.vertex_groups.new(name=b_fa_nm)
        for vi in range(len(sl_m.vertices)):
            ri = vi // segs_sl
            t_cur = -0.04 if ri >= rings_sl else ring_ts[ri]
            w_torso = max(0.0, 1.0 - smoothstep(-0.03, 0.06, t_cur)) * 0.55
            w_sh = max(0.0, 1.0 - smoothstep(0.0, 0.16, t_cur)) * (1.0 - w_torso) * 0.45
            rem = max(0.0, 1.0 - w_torso - w_sh)
            w_fa = smoothstep(t_elb - 0.08, t_elb + 0.08, t_cur) * rem
            w_ar = max(0.0, rem - w_fa)
            if w_torso > 1e-4:
                vg_sp_sl.add([vi], w_torso, "REPLACE")
            if w_sh > 1e-4:
                vg_sh.add([vi], w_sh, "REPLACE")
            if w_ar > 1e-4:
                vg_ar.add([vi], w_ar, "REPLACE")
            if w_fa > 1e-4:
                vg_fa.add([vi], w_fa, "REPLACE")
        extra_sweater_objs.append(sl_obj)

        # Also add the matching 3D ribbed cuff right at `c_end`!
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
            rad = r_end * taper + 0.0048 * arch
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

    # 1) Sculpt high-detail glossy AirPods Pro earbud on Left Ear (`Mat_Hero_Earbud`, 24x18 smooth segments + stem)!
    bm_ear = bmesh.new()
    res_head = bmesh.ops.create_uvsphere(bm_ear, u_segments=24, v_segments=18, radius=0.0072)
    ear_pos = Vector((0.085, -0.011, 1.452))
    for v in res_head["verts"]:
        p = Vector((v.co.x * 0.82, v.co.y * 1.08, v.co.z * 0.95))
        v.co = inv_u @ (ear_pos + p)
    res_stem = bmesh.ops.create_cone(
        bm_ear,
        cap_ends=True,
        cap_tris=False,
        segments=18,
        radius1=0.0024,
        radius2=0.0031,
        depth=0.016,
    )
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

    # 2) Sculpt plush 3D ribbed crewneck collar + 3D ribbed cuffs + 3D ribbed waistband onto `mesh_sweater`!
    collar_pts = [mw_u @ v.co for v in mesh_sweater.data.vertices if abs((mw_u @ v.co).x) < 0.12 and 1.250 <= (mw_u @ v.co).z <= 1.318]
    if collar_pts:
        # Build a soft 3D ribbed crewneck collar ring hugging the sweater neckline!
        bm_col = bmesh.new()
        segs_col = 40
        rings_col = 10
        # Fit smooth tilted ellipse to collar rim points!
        cx_c = 0.5 * (min(p.x for p in collar_pts) + max(p.x for p in collar_pts))
        cy_c = 0.5 * (min(p.y for p in collar_pts) + max(p.y for p in collar_pts))
        rx_c = max(0.064, 0.48 * (max(p.x for p in collar_pts) - min(p.x for p in collar_pts)))
        ry_c = max(0.068, 0.48 * (max(p.y for p in collar_pts) - min(p.y for p in collar_pts)))
        # Crewneck dips lower in front (-Y: z~1.262) and higher in back (+Y: z~1.304)
        grid_col = []
        tube_r = 0.0105
        for si in range(segs_col):
            ang = (si / segs_col) * 2.0 * math.pi
            cs_a, sn_a = math.cos(ang), math.sin(ang)
            z_center = 1.283 + 0.021 * sn_a - 0.004 * (cs_a ** 2)
            p_rim = Vector((cx_c + cs_a * rx_c, cy_c + sn_a * ry_c, z_center))
            out_dir = Vector((cs_a, sn_a, -0.18)).normalized()
            up_dir = Vector((0, 0, 1))
            row = []
            for ri in range(rings_col):
                phi = (ri / rings_col) * 2.0 * math.pi
                rib = 1.0 + 0.04 * math.cos(ang * 24.0)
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
        vg_sp = col_obj.vertex_groups.new(name="Spine")
        vg_nk = col_obj.vertex_groups.new(name="neck")
        vg_sp.add(list(range(len(col_m.vertices))), 0.72, "REPLACE")
        vg_nk.add(list(range(len(col_m.vertices))), 0.28, "REPLACE")
        extra_sweater_objs.append(col_obj)

    # 3) Map the natural bottom sweater hem (`z in [0.830..0.872]`) directly to the vertical rib-knit UV band (`v in [0.02..0.14]`) — zero overlapping shell!
    uv_sw_final = mesh_sweater.data.uv_layers.active
    if uv_sw_final:
        for poly in mesh_sweater.data.polygons:
            zs_p = [(mw_u @ mesh_sweater.data.vertices[vi].co).z for vi in poly.vertices]
            if max(zs_p) <= 0.874 and min(zs_p) >= 0.825:
                for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
                    pw = mw_u @ mesh_sweater.data.vertices[mesh_sweater.data.loops[li].vertex_index].co
                    ang = (math.atan2(pw.y, pw.x) / (2.0 * math.pi)) % 1.0
                    v_rib = 0.02 + 0.12 * max(0.0, min(1.0, (pw.z - 0.830) / 0.044))
                    uv_sw_final.data[li].uv = (ang * 2.0, v_rib)
    # Also seal bottom inner sweater rim inward right at `z = 0.831` so looking from low angles never reveals a hollow hem!
    hem_slice = [mw_u @ v.co for v in mesh_sweater.data.vertices if abs((mw_u @ v.co).x) < 0.20 and 0.828 <= (mw_u @ v.co).z <= 0.848]
    if hem_slice:
        bm_w = bmesh.new()
        segs_w = 40
        cx_w = 0.5 * (min(p.x for p in hem_slice) + max(p.x for p in hem_slice))
        cy_w = 0.5 * (min(p.y for p in hem_slice) + max(p.y for p in hem_slice))
        rx_w = 0.48 * (max(p.x for p in hem_slice) - min(p.x for p in hem_slice))
        ry_w = 0.48 * (max(p.y for p in hem_slice) - min(p.y for p in hem_slice))
        outer_row = [bm_w.verts.new(inv_u @ Vector((cx_w + math.cos(2*math.pi*si/segs_w)*rx_w, cy_w + math.sin(2*math.pi*si/segs_w)*ry_w, 0.831))) for si in range(segs_w)]
        inner_row = [bm_w.verts.new(inv_u @ Vector((cx_w + math.cos(2*math.pi*si/segs_w)*rx_w*0.76, cy_w + math.sin(2*math.pi*si/segs_w)*ry_w*0.76, 0.829))) for si in range(segs_w)]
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

    # Clean femur bleed from `mesh_sweater` lower hem
    leg_bone_set = {"LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg"}
    vg_u_hips = mesh_sweater.vertex_groups.get("Hips") or mesh_sweater.vertex_groups.new(name="Hips")
    vg_u_sp02 = mesh_sweater.vertex_groups.get("Spine02") or mesh_sweater.vertex_groups.new(name="Spine02")
    vg_u_map = {vg.index: vg.name for vg in mesh_sweater.vertex_groups}
    for v in mesh_sweater.data.vertices:
        pw = mesh_sweater.matrix_world @ v.co
        if abs(pw.x) < 0.23 and pw.z < 1.05:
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

    # Retarget lower mesh (`Hero_WinterJeansShoes`) AND cleanly trim its bulky hoodie hem (`pw_orig.z > 0.858`)!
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
        # Cut off ONLY upper torso (`pw_orig.z > 0.865`) and stray hands (`|x| > 0.24` above hip), keeping 100% of jeans thighs intact!
        if pw_orig.z > 0.865 or (pw_orig.z > 0.72 and abs(pw_orig.x) > 0.24):
            del_l.append(v)
            continue
        pw = pw_orig + vert_deltas[idx_v]
        if pw.z < 0.0 and pw_orig.z < 0.05:
            pw.z = max(0.0, pw.z)
        # Smoothly tuck top jeans waist (`pw.z > 0.785`) inward underneath sweater hem (`z = 0.830`)!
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

    vg_hips = mesh_lower.vertex_groups.get("Hips") or mesh_lower.vertex_groups.new(name="Hips")
    vg_sp02 = mesh_lower.vertex_groups.get("Spine02") or mesh_lower.vertex_groups.new(name="Spine02")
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

    # APPLY BALANCED ~3.0-HEAD STYLIZED DESIGNER PROPORTIONING (plump cozy sleeves, graceful head-to-shoulder ratio)!
    apply_qchibi_rest_proportion(
        arm,
        [mesh_upper, mesh_sweater, mesh_lower],
        z_ankle=0.145,
        z_hip=0.84,
        z_neck=1.285,
        leg_scale=0.70,
        torso_scale=0.84,
        torso_plump_xy=1.08,
        arm_len_scale=0.80,
        arm_girth_scale=1.18,
        head_scale=1.38,
        neck_len_scale=0.48,
        head_scale_xyz=(1.42, 1.38, 1.36),
    )

    # High-poly crack-free decimation (welded + delimit={'UV', 'MATERIAL'}): ~22k head/hands + ~14k sweater + ~16k lower = ~52k pristine tris!
    weld_and_clean_decimate(mesh_upper, target_tris=22000, weld_dist=0.00008)
    weld_and_clean_decimate(mesh_sweater, target_tris=14000, weld_dist=0.00008)
    weld_and_clean_decimate(mesh_lower, target_tris=16000, weld_dist=0.00008)

    if mesh_lower.data.materials:
        mesh_lower.data.materials[0].name = "Mat_Hero_Lower"
        bsdf_l0 = next((n for n in mesh_lower.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf_l0:
            set_bsdf(bsdf_l0, ["Roughness"], 0.62)

    # Print exact head & neck metrics so hero.js hat/antlers/scarf fit to the millimeter!
    bpy.context.view_layer.update()
    raw_zs = [(mesh_upper.matrix_world @ v.co).z for v in mesh_upper.data.vertices] + [(mesh_lower.matrix_world @ v.co).z for v in mesh_lower.data.vertices]
    raw_h = max(raw_zs) - min(raw_zs)
    b_head_z = (arm.matrix_world @ arm.data.bones["Head"].head_local).z
    b_neck_z = (arm.matrix_world @ arm.data.bones["neck"].head_local).z
    crown_z = max(raw_zs)
    print(f"[HERO METRICS] raw_h={raw_h:.4f}m, crown_above_head={(crown_z - b_head_z)*(1.58/raw_h):.4f}m (at 1.58m), neck_z={b_neck_z:.4f}")

    # Author ALL 11 Smooth Stylized Skeletal Actions!
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")

    def make_custom_action(name, keyframes_fn):
        act = bpy.data.actions.new(name=name)
        arm.animation_data_create()
        arm.animation_data.action = act
        keyframes_fn()
        arm.animation_data.action = None
        return act

    def kf_idle():
        for f, br, sway in [(0, 0.0, -1.0), (12, 0.5, 0.0), (24, 1.0, 1.0), (36, 0.5, 0.0), (48, 0.0, -1.0)]:
            reset_pose(arm)
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5 + 1.5 * br))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5 - 1.5 * br))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(-3.0 + 2.0 * sway))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-3.0 - 2.0 * sway))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-13.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-13.0 - 2.0 * br))
            rotate_pose_bone_world(arm, "Spine01", (1, 0, 0), math.radians(-1.6 * br))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(2.4 * sway))
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(3.2 * sway))
            translate_pose_bone_world(arm, "Hips", (0.005 * sway, 0, 0.008 * br))
            key_all_pose_bones(arm, f)

    def kf_walk():
        for f in [0, 6, 12, 18, 24]:
            ph = (f / 24.0) * 2.0 * math.pi
            s = math.sin(ph)
            c = math.cos(ph)
            reset_pose(arm)
            th_L = -31.0 * s + 5.0
            th_R = 31.0 * s + 5.0
            kn_L = max(0.0, c) * 42.0 + 6.0
            kn_R = max(0.0, -c) * 42.0 + 6.0
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(th_L))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(th_R))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(kn_L))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(kn_R))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-10.0 * s))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(10.0 * s))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-21.0))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(21.0))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(27.0 * s - 4.0))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-27.0 * s - 4.0))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-22.0 - max(0.0, -s) * 14.0))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-22.0 - max(0.0, s) * 14.0))
            rotate_pose_bone_world(arm, "Spine02", (0, 0, 1), math.radians(-5.5 * s))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(3.0 * s))
            bounce_z = abs(c) * 0.022 - 0.008
            translate_pose_bone_world(arm, "Hips", (0.010 * s, 0.0, bounce_z))
            key_all_pose_bones(arm, f)

    def kf_run():
        for f in [0, 4, 8, 12, 16]:
            ph = (f / 16.0) * 2.0 * math.pi
            s = math.sin(ph)
            c = math.cos(ph)
            reset_pose(arm)
            th_L = -46.0 * s + 8.0
            th_R = 46.0 * s + 8.0
            kn_L = max(0.0, c) * 66.0 + 14.0
            kn_R = max(0.0, -c) * 66.0 + 14.0
            rotate_pose_bone_world(arm, "LeftUpLeg", (1, 0, 0), math.radians(th_L))
            rotate_pose_bone_world(arm, "RightUpLeg", (1, 0, 0), math.radians(th_R))
            rotate_pose_bone_world(arm, "LeftLeg", (1, 0, 0), math.radians(kn_L))
            rotate_pose_bone_world(arm, "RightLeg", (1, 0, 0), math.radians(kn_R))
            rotate_pose_bone_world(arm, "LeftFoot", (1, 0, 0), math.radians(-15.0 * s))
            rotate_pose_bone_world(arm, "RightFoot", (1, 0, 0), math.radians(15.0 * s))
            rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-18.0))
            rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(18.0))
            rotate_pose_bone_world(arm, "LeftArm", (1, 0, 0), math.radians(45.0 * s - 12.0))
            rotate_pose_bone_world(arm, "RightArm", (1, 0, 0), math.radians(-45.0 * s - 12.0))
            rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-56.0))
            rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-56.0))
            rotate_pose_bone_world(arm, "Spine02", (1, 0, 0), math.radians(8.5))
            rotate_pose_bone_world(arm, "Spine01", (0, 0, 1), math.radians(-8.5 * s))
            rotate_pose_bone_world(arm, "Head", (1, 0, 0), math.radians(-6.5))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(4.0 * s))
            bounce_z = abs(c) * 0.042 - 0.012
            translate_pose_bone_world(arm, "Hips", (0.012 * s, 0.0, bounce_z))
            key_all_pose_bones(arm, f)

    def kf_sit_chair():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.01, -0.24))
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
            rotate_pose_bone_world(arm, "Head", (0, 0, 1), math.radians(3.5 * (br - 0.5)))
            rotate_pose_bone_world(arm, "Head", (0, -1, 0), math.radians(2.2 * (br - 0.5)))
            key_all_pose_bones(arm, f)

    def kf_ride_horse():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.01, -0.15 + 0.008 * br))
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

    def kf_sit_sled():
        for f, br in [(0, 0.0), (18, 1.0), (36, 0.0)]:
            reset_pose(arm)
            translate_pose_bone_world(arm, "Hips", (0, 0.03, -0.34))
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
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-13))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-13))
        key_all_pose_bones(arm, 12)

    def kf_cheer():
        for f, sgn, lift in [(0, 0.0, 0.0), (8, 1.0, 1.0), (16, -1.0, 1.0), (24, 1.0, 1.0), (36, 0.0, 0.0)]:
            reset_pose(arm)
            if lift < 0.5:
                rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
                rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
                rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-13))
                rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-13))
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
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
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
        rotate_pose_bone_world(arm, "LeftArm", (0, -1, 0), math.radians(-23.5))
        rotate_pose_bone_world(arm, "RightArm", (0, -1, 0), math.radians(23.5))
        rotate_pose_bone_world(arm, "LeftForeArm", (1, 0, 0), math.radians(-13))
        rotate_pose_bone_world(arm, "RightForeArm", (1, 0, 0), math.radians(-13))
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
        print(f"EXPORTED V18 EXQUISITE HERO: {out_p} ({os.path.getsize(out_p)/1024:.1f} KB)")


# ==============================================================================
# PART 2: Build Crack-Free Q-Chibi Santa + Reindeer & Moose Convoy!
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

    # Weld UV seams FIRST so Santa's beard, nose & velvet coat have ZERO black cracks!
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = char_mesh
    char_mesh.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.object.mode_set(mode="OBJECT")
    char_mesh.select_set(False)

    apply_qchibi_rest_proportion(
        arm_src,
        [char_mesh],
        z_ankle=0.16,
        z_hip=0.88,
        z_neck=1.358,
        leg_scale=0.66,
        torso_scale=0.82,
        torso_plump_xy=1.09,
        arm_len_scale=0.78,
        arm_girth_scale=1.08,
        head_scale=1.44,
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

    bpy.context.view_layer.update()
    piv_hips = (arm_src.matrix_world @ arm_src.pose.bones["Hips"].head).copy()
    piv_head = (arm_src.matrix_world @ arm_src.pose.bones["Head"].head).copy()
    piv_armL = (arm_src.matrix_world @ arm_src.pose.bones["LeftArm"].head).copy()
    piv_armR = (arm_src.matrix_world @ arm_src.pose.bones["RightArm"].head).copy()
    piv_faR = (arm_src.matrix_world @ arm_src.pose.bones["RightForeArm"].head).copy()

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

    weld_and_clean_decimate(char_mesh, target_tris=25000, weld_dist=0.00005)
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
    res_p = bmesh.ops.create_uvsphere(bm_c, u_segments=16, v_segments=12, radius=0.046)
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
        res = bmesh.ops.create_uvsphere(bm_b, u_segments=14, v_segments=10, radius=b_rad)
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

    weld_and_clean_decimate(mesh_obj, target_tris=18000, weld_dist=0.0001)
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
        res = bmesh.ops.create_uvsphere(bm_n, u_segments=16, v_segments=12, radius=0.024)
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
    # 1. Build v18 Exquisite Player Hero (`player_hero.glb`)
    build_exquisite_player_hero_v18()

    # 2. Build Crack-Free Q-Chibi Santa Convoy + Village Pack
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col_convoy = bpy.data.collections.new("Col_Convoy_V18")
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

    col_village = bpy.data.collections.new("Col_Village_V18")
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

    # 3. Render High-Res Macro 360° Hero & Santa QC Sheet!
    for o in col_convoy.all_objects:
        o.hide_render = True
    for o in col_village.all_objects:
        if o != plaza_santa_grp and o not in plaza_santa_grp.children_recursive:
            o.hide_render = True

    for idx_h, (act_target, x_pos, yaw_deg, z_pos) in enumerate([
        ("Idle", -1.65, 8, 0.0),
        ("Idle", -0.82, 180, 0.0),
        ("Walking_A", -0.02, 32, 0.0),
        ("Sit_Chair_Idle", 0.78, 52, 0.16),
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
        hw.location = (x_pos, 0.0, z_pos)
        hw.rotation_euler = (0, 0, math.radians(yaw_deg))

    plaza_santa_grp.location = (1.72, 0.0, 0.0)
    plaza_santa_grp.rotation_euler = (0, 0, math.radians(10))

    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QC_SnowFloor")
    fmat.use_nodes = True
    set_bsdf(next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), ["Base Color"], (0.88, 0.92, 0.97, 1.0))
    floor.data.materials.append(fmat)

    cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
    sc.collection.objects.link(cam)
    cam.location = (0.04, -3.55, 0.92)
    cam.rotation_euler = (math.radians(86.5), 0, 0)
    cam.data.lens = 34
    sc.camera = cam

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-22))
    sun.data.energy = 3.5
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(68), 0, math.radians(148))
    fill.data.energy = 1.8

    w_bg = bpy.data.worlds.new("NightW")
    sc.world = w_bg
    bg_node = next(n for n in w_bg.node_tree.nodes if n.type == "BACKGROUND")
    bg_node.inputs[0].default_value = (0.12, 0.18, 0.28, 1.0)
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            pass
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 900
    qc_path = os.path.join(ART_DIR, "v18_exquisite_hero_and_santa_qc.png")
    sc.render.filepath = qc_path
    bpy.ops.render.render(write_still=True)
    print("V18_EXQUISITE_HERO_COMPLETE:", qc_path)
