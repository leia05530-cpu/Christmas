r"""
基于全网优选 CC0 高精雕塑造型的圣诞老人、礼盒提灯雪橇、北极白胸驯鹿与巨角驼鹿构建管线 (v13)
数据源：Grab3D CC0 1.0 Universal (Public Domain) 烘焙 PBR 模型资产
输出：
1. d:\antigravitywork\christmas-aurora-3d\downloaded_models\ (4份独立可直接复用的标准非Draco WebGL .glb)
   - santa_claus_rigged.glb
   - christmas_sleigh.glb
   - arctic_reindeer_rigged.glb
   - nordic_moose_rigged.glb
2. d:\antigravitywork\christmas-aurora-3d\web\assets\felted_santa_convoy.glb
   - RoyalSleigh_Group (高精提灯礼盒雪橇 + 坐姿挥手绑定版圣诞老人 + 左右缰绳挂点)
   - PlushReindeer_Root (高精白胸北极驯鹿 + 圣诞红金铃铛挽具 + 6骨骼无缝奔跑蒙皮)
   - NordicMoose_Root (高精巨角驼鹿 + 圣诞红金铃铛颈圈 + 6骨骼无缝蒙皮)
3. d:\antigravitywork\christmas-aurora-3d\web\assets\felted_village_pack.glb
   - 保留原有 FeltedNordicCottage_Root 与 FeltedSnowman_Root
   - 替换 PlazaSanta_Group 为高精迎宾挥手绑定版圣诞老人
"""
import bpy
import bmesh
import math
import os
import shutil
from mathutils import Vector, Matrix, Euler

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


def make_pbr_mat(name, color, rough=0.45, metallic=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    set_bsdf(bsdf, ["Base Color"], (*color, 1.0))
    set_bsdf(bsdf, ["Roughness"], rough)
    set_bsdf(bsdf, ["Metallic"], metallic)
    if emit and emit_str > 0:
        set_bsdf(bsdf, ["Emission Color", "Emission"], (*emit, 1.0))
        set_bsdf(bsdf, ["Emission Strength"], emit_str)
    return m


def downscale_images(max_dim=1024):
    for img in bpy.data.images:
        if img.size[0] > max_dim or img.size[1] > max_dim:
            nw = min(max_dim, img.size[0])
            nh = min(max_dim, img.size[1])
            img.scale(nw, nh)


def decimate_mesh_obj(mesh_obj, target_tris=15000):
    cur_polys = len(mesh_obj.data.polygons)
    if cur_polys <= target_tris:
        return
    ratio = max(0.03, min(1.0, target_tris / float(cur_polys)))
    bpy.context.view_layer.objects.active = mesh_obj
    mesh_obj.select_set(True)
    mod = mesh_obj.modifiers.new("WebDecimate", "DECIMATE")
    mod.ratio = ratio
    # Move decimate to top if armature exists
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


def create_world_aligned_armature(arm_name, col, parent_obj, bone_defs):
    """
    bone_defs: list of (bone_name, parent_bone_name_or_None, head_xyz)
    Every bone points +Z in Blender (+Y Up in Three.js) with roll aligned so:
      Three.js Bone +X = Right (+X), +Y = Up (+Z_bl), +Z = Forward (-Y_bl)!
    """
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
    """
    weight_fn(co: Vector) -> dict[bone_name, float]
    """
    mesh_obj.parent = arm_obj
    # Clear old vertex groups & modifiers
    mesh_obj.vertex_groups.clear()
    for m in list(mesh_obj.modifiers):
        if m.type == "ARMATURE":
            mesh_obj.modifiers.remove(m)

    vgroups = {}
    for b in arm_obj.data.bones:
        vgroups[b.name] = mesh_obj.vertex_groups.new(name=b.name)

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


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def build_posed_santa(col, prefix, seated=False):
    """
    Imports grab3d_santa_rigged_m.glb, poses via its 24-bone humanoid rig,
    applies the pose cleanly, decimates to ~16k tris, and binds our clean
    world-aligned animation bones expected by main.js!
    """
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_santa_rigged_m.glb"))
    imp = [o for o in bpy.data.objects if o not in before]

    arm_src = next(o for o in imp if o.type == "ARMATURE")
    char_mesh = next(o for o in imp if o.type == "MESH" and "char" in o.name.lower())
    for o in imp:
        if o not in (arm_src, char_mesh):
            bpy.data.objects.remove(o, do_unlink=True)

    if arm_src.animation_data:
        arm_src.animation_data_clear()
    bpy.context.view_layer.objects.active = arm_src
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm_src.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()

    if seated:
        # 坐姿驾驶：绕 +X 负角度将大腿向前(-Y)抬起，正角度将小腿向下折入脚踏舱！
        rotate_pose_bone_world(arm_src, "LeftUpLeg", (1, 0, 0), math.radians(-82))
        rotate_pose_bone_world(arm_src, "RightUpLeg", (1, 0, 0), math.radians(-82))
        rotate_pose_bone_world(arm_src, "LeftLeg", (1, 0, 0), math.radians(76))
        rotate_pose_bone_world(arm_src, "RightLeg", (1, 0, 0), math.radians(76))
        rotate_pose_bone_world(arm_src, "LeftFoot", (1, 0, 0), math.radians(-10))
        rotate_pose_bone_world(arm_src, "RightFoot", (1, 0, 0), math.radians(-10))
        rotate_pose_bone_world(arm_src, "Spine", (1, 0, 0), math.radians(-5))
        # LeftArm (A-pose下垂): 绕 +X 负向向前(-Y)抬起握住雪橇前横梁缰绳！
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-48))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-28))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (0, 0, 1), math.radians(-16))
        # RightArm (A-pose下垂): 绕 +X 负向大幅前举向上(-122 deg)，白手套高举过肩热情挥手！
        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-122))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-12))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-22))
    else:
        # 站姿广场迎宾：左臂微前伸自然放松，右臂高举过肩向游客热情挥手！
        rotate_pose_bone_world(arm_src, "LeftArm", (1, 0, 0), math.radians(-22))
        rotate_pose_bone_world(arm_src, "LeftForeArm", (1, 0, 0), math.radians(-24))

        rotate_pose_bone_world(arm_src, "RightArm", (1, 0, 0), math.radians(-118))
        rotate_pose_bone_world(arm_src, "RightArm", (0, -1, 0), math.radians(-14))
        rotate_pose_bone_world(arm_src, "RightForeArm", (1, 0, 0), math.radians(-24))

    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Apply posed armature modifier AND bake world_mat (0.01 FBX scale!) into vertices!
    bpy.context.view_layer.objects.active = char_mesh
    char_mesh.select_set(True)
    for mod in list(char_mesh.modifiers):
        if mod.type == "ARMATURE":
            bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.context.view_layer.update()
    world_mat = char_mesh.matrix_world.copy()
    char_mesh.parent = None
    char_mesh.matrix_world = Matrix.Identity(4)
    for v in char_mesh.data.vertices:
        v.co = world_mat @ v.co
    if not seated:
        min_z = min(v.co.z for v in char_mesh.data.vertices)
        for v in char_mesh.data.vertices:
            v.co.z -= min_z
    char_mesh.data.update()
    char_mesh.select_set(False)
    bpy.data.objects.remove(arm_src, do_unlink=True)

    decimate_mesh_obj(char_mesh, target_tris=16500)
    zs_chk = [v.co.z for v in char_mesh.data.vertices]
    ys_chk = [v.co.y for v in char_mesh.data.vertices]
    print(f"POSED SANTA ({prefix}, seated={seated}): Y=[{min(ys_chk):.3f},{max(ys_chk):.3f}] Z=[{min(zs_chk):.3f},{max(zs_chk):.3f}]")
    char_mesh.name = f"{prefix}_SculptedMesh"
    for c in list(char_mesh.users_collection):
        c.objects.unlink(char_mesh)
    col.objects.link(char_mesh)

    # Rename material clearly so Three.js preserves its baked PBR textures
    for mat in char_mesh.data.materials:
        if mat:
            mat.name = f"Mat_Textured_{prefix}"

    root_grp = bpy.data.objects.new(f"{prefix}_Group", None)
    col.objects.link(root_grp)

    if seated:
        # Seated pivots: Body, Santa_Head_Pivot, Santa_Arm_Wave (right arm at X < 0)
        bdefs = [
            (f"{prefix}_Body", None, (0.0, 0.0, 0.85)),
            ("Santa_Head_Pivot", f"{prefix}_Body", (0.0, -0.02, 1.38)),
            ("Santa_Arm_Wave", f"{prefix}_Body", (-0.23, 0.0, 1.32)),
        ]

        def w_fn(co):
            wh = smoothstep(1.32, 1.48, co.z) * (1.0 - smoothstep(-0.18, -0.30, co.x))
            wa = smoothstep(-0.18, -0.32, co.x) * smoothstep(1.05, 1.24, co.z)
            wb = max(0.0, 1.0 - wh - wa)
            return {f"{prefix}_Body": wb, "Santa_Head_Pivot": wh, "Santa_Arm_Wave": wa}
    else:
        bdefs = [
            (f"{prefix}_Body", None, (0.0, 0.0, 0.90)),
            ("PlazaSanta_Head_Pivot", f"{prefix}_Body", (0.0, -0.01, 1.40)),
            ("PlazaSanta_Arm_L", f"{prefix}_Body", (0.23, 0.01, 1.31)),
            ("PlazaSanta_Arm_R", f"{prefix}_Body", (-0.23, 0.01, 1.32)),
        ]

        def w_fn(co):
            wh = smoothstep(1.35, 1.50, co.z) * (1.0 - smoothstep(0.18, 0.30, abs(co.x)))
            wl = smoothstep(0.19, 0.32, co.x) * smoothstep(0.92, 1.18, co.z)
            wr = smoothstep(-0.19, -0.32, co.x) * smoothstep(0.98, 1.22, co.z)
            wb = max(0.0, 1.0 - wh - wl - wr)
            return {
                f"{prefix}_Body": wb,
                "PlazaSanta_Head_Pivot": wh,
                "PlazaSanta_Arm_L": wl,
                "PlazaSanta_Arm_R": wr,
            }

    arm_new = create_world_aligned_armature(f"{prefix}_Armature", col, root_grp, bdefs)
    bind_mesh_to_armature(char_mesh, arm_new, w_fn)
    return root_grp


def add_festive_collar(col, parent_arm, bone_name, neck_pt, radius_x, radius_z, tilt_x, add_rudolph_nose=None):
    """Adds a festive crimson velvet collar with warm gold sleigh bells parented to neck/body!"""
    m_red = make_pbr_mat("Mat_Collar_Crimson", (0.78, 0.06, 0.09), rough=0.52)
    m_gold = make_pbr_mat("Mat_Collar_WarmGold", (0.95, 0.74, 0.24), rough=0.24, metallic=0.82, emit=(1.0, 0.72, 0.2), emit_str=0.25)

    bm = bmesh.new()
    maj_seg, min_seg = 28, 10
    rmat = Euler((tilt_x, 0.0, 0.0), "XYZ").to_matrix()
    cvec = Vector(neck_pt)
    grid = []
    for i in range(maj_seg):
        th = 2 * math.pi * i / maj_seg
        ct, st = math.cos(th), math.sin(th)
        ring = []
        for j in range(min_seg):
            ph = 2 * math.pi * j / min_seg
            mr = 0.030
            p = Vector(((radius_x + mr * math.cos(ph)) * ct, (radius_z + mr * math.cos(ph)) * st, mr * math.sin(ph)))
            ring.append(bm.verts.new(rmat @ p + cvec))
        grid.append(ring)
    for i in range(maj_seg):
        inext = (i + 1) % maj_seg
        for j in range(min_seg):
            jnext = (j + 1) % min_seg
            bm.faces.new((grid[i][j], grid[inext][j], grid[inext][jnext], grid[i][jnext]))

    collar_mesh = bpy.data.meshes.new("FestiveCollar_M")
    bm.to_mesh(collar_mesh)
    bm.free()
    for p in collar_mesh.polygons:
        p.use_smooth = True
    collar_obj = bpy.data.objects.new("FestiveCollar", collar_mesh)
    collar_obj.data.materials.append(m_red)
    col.objects.link(collar_obj)
    bind_mesh_to_armature(collar_obj, parent_arm, lambda _co: {bone_name: 1.0})

    # Gold bells around collar
    bm_b = bmesh.new()
    for ang_deg in (-55, -20, 15, 50):
        a = math.radians(ang_deg) - math.pi / 2
        bp = rmat @ Vector(((radius_x + 0.036) * math.cos(a), (radius_z + 0.036) * math.sin(a), -0.01)) + cvec
        res = bmesh.ops.create_uvsphere(bm_b, u_segments=12, v_segments=8, radius=0.040)
        for v in res["verts"]:
            v.co = v.co + bp
    bell_mesh = bpy.data.meshes.new("CollarBells_M")
    bm_b.to_mesh(bell_mesh)
    bm_b.free()
    for p in bell_mesh.polygons:
        p.use_smooth = True
    bell_obj = bpy.data.objects.new("FestiveCollar_Bells", bell_mesh)
    bell_obj.data.materials.append(m_gold)
    col.objects.link(bell_obj)
    bind_mesh_to_armature(bell_obj, parent_arm, lambda _co: {bone_name: 1.0})

    if add_rudolph_nose is not None:
        m_nose = make_pbr_mat("Mat_Rudolph_GlowNose", (1.0, 0.12, 0.12), rough=0.25, emit=(1.0, 0.16, 0.10), emit_str=2.6)
        bm_n = bmesh.new()
        res = bmesh.ops.create_uvsphere(bm_n, u_segments=14, v_segments=10, radius=0.042)
        np_vec = Vector(add_rudolph_nose)
        for v in res["verts"]:
            v.co = v.co + np_vec
        nm = bpy.data.meshes.new("RudolphNose_M")
        bm_n.to_mesh(nm)
        bm_n.free()
        for p in nm.polygons:
            p.use_smooth = True
        n_obj = bpy.data.objects.new("Reindeer_RudolphNose", nm)
        n_obj.data.materials.append(m_nose)
        col.objects.link(n_obj)
        bind_mesh_to_armature(n_obj, parent_arm, lambda _co: {"Reindeer_HeadPivot": 1.0})


def build_rigged_cervid(col, glb_name, root_name, target_height=1.92, spine_yaw_fix=0.0, straighten_head_yaw=0.0, is_reindeer=True):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, glb_name))
    imp = [o for o in bpy.data.objects if o not in before]
    mesh_obj = next(o for o in imp if o.type == "MESH")
    for o in imp:
        if o != mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    for c in list(mesh_obj.users_collection):
        c.objects.unlink(mesh_obj)
    col.objects.link(mesh_obj)

    decimate_mesh_obj(mesh_obj, target_tris=13500 if is_reindeer else 15000)

    # Bake transform: spine alignment + center X between hooves + ground Z=0 + scale to target_height!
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

    # Gently straighten head yaw if sculpted slightly sideways so flying convoy looks straight ahead (-Y)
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
            mat.name = f"Mat_Textured_{root_name}"

    # Measure scaled joint positions automatically from actual geometry!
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
        if lv:
            jx = sum(v.x for v in lv) / len(lv)
            jy = sum(v.y for v in lv) / len(lv)
        else:
            jx = -0.15 if "L" in qname else 0.15
            jy = -0.35 if "F" in qname else 0.35
        leg_joints[qname] = (jx, jy, hip_z)

    neck_joint = (0.0, -0.32 * max_h, 0.55 * max_h)

    root_grp = bpy.data.objects.new(root_name, None)
    col.objects.link(root_grp)

    bdefs = [
        ("Body_Root", None, (0.0, 0.0, hip_z)),
        ("Reindeer_HeadPivot", "Body_Root", neck_joint),
        ("Reindeer_Leg_FL", "Body_Root", leg_joints["FL"]),
        ("Reindeer_Leg_FR", "Body_Root", leg_joints["FR"]),
        ("Reindeer_Leg_BL", "Body_Root", leg_joints["BL"]),
        ("Reindeer_Leg_BR", "Body_Root", leg_joints["BR"]),
    ]
    arm_obj = create_world_aligned_armature(f"{root_name}_Armature", col, root_grp, bdefs)

    def cervid_weights(co):
        # Smooth head/neck weight
        wh = smoothstep(neck_joint[1] + 0.08, neck_joint[1] - 0.18, co.y) * smoothstep(0.42 * max_h, 0.58 * max_h, co.z)
        # Smooth leg weights below hip_z
        w_leg_band = (1.0 - smoothstep(hip_z - 0.10, hip_z + 0.06, co.z)) * (1.0 - wh)
        wfl = wfr = wbl = wbr = 0.0
        if w_leg_band > 1e-4:
            sx = smoothstep(-0.04, 0.04, co.x)  # 0 on left (X<0), 1 on right (X>0)
            sy = smoothstep(-0.05, 0.08, co.y)  # 0 on front (Y<0), 1 on back (Y>0)
            wfl = w_leg_band * (1.0 - sx) * (1.0 - sy)
            wfr = w_leg_band * sx * (1.0 - sy)
            wbl = w_leg_band * (1.0 - sx) * sy
            wbr = w_leg_band * sx * sy
        wb = max(0.0, 1.0 - wh - wfl - wfr - wbl - wbr)
        return {
            "Body_Root": wb,
            "Reindeer_HeadPivot": wh,
            "Reindeer_Leg_FL": wfl,
            "Reindeer_Leg_FR": wfr,
            "Reindeer_Leg_BL": wbl,
            "Reindeer_Leg_BR": wbr,
        }

    mesh_obj.name = f"{root_name}_SculptedMesh"
    bind_mesh_to_armature(mesh_obj, arm_obj, cervid_weights)

    if is_reindeer:
        # Find actual snout tip below antlers (0.48*max_h .. 0.68*max_h) for optional lead-pair Rudolph glow
        muzzle_candidates = [v for v in verts if 0.48 * max_h < v.z < 0.68 * max_h]
        snout_vs = sorted(muzzle_candidates, key=lambda v: v.y)[:10]
        nose_tip = Vector((
            sum(v.x for v in snout_vs) / len(snout_vs),
            min(v.y for v in snout_vs) - 0.004,
            sum(v.z for v in snout_vs) / len(snout_vs),
        ))
        m_nose = make_pbr_mat("Mat_Rudolph_GlowNose", (0.92, 0.05, 0.05), rough=0.22, emit=(1.0, 0.12, 0.08), emit_str=1.6)
        bm_n = bmesh.new()
        res = bmesh.ops.create_uvsphere(bm_n, u_segments=14, v_segments=10, radius=0.023)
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
        bind_mesh_to_armature(n_obj, arm_obj, lambda _co: {"Reindeer_HeadPivot": 1.0})
    return root_grp


def build_sleigh_with_santa(col):
    sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
    col.objects.link(sleigh_grp)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_sleigh_preview.glb"))
    imp = [o for o in bpy.data.objects if o not in before]
    sleigh_meshes = [o for o in imp if o.type == "MESH"]
    for o in imp:
        if o not in sleigh_meshes:
            bpy.data.objects.remove(o, do_unlink=True)

    SLEIGH_SCALE = 1.18
    for m in sleigh_meshes:
        bpy.context.view_layer.update()
        for v in m.data.vertices:
            v.co = (m.matrix_world @ v.co) * SLEIGH_SCALE
        m.matrix_world = Matrix.Identity(4)
        for c in list(m.users_collection):
            c.objects.unlink(m)
        col.objects.link(m)
        m.parent = sleigh_grp
        for mat in m.data.materials:
            if mat:
                if "glow" in m.name.lower() or "glow" in mat.name.lower():
                    mat.name = "Mat_Sleigh_LanternGlow"
                    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf:
                        set_bsdf(bsdf, ["Base Color"], (1.0, 0.92, 0.65, 1.0))
                        set_bsdf(bsdf, ["Emission Color", "Emission"], (1.0, 0.78, 0.32, 1.0))
                        set_bsdf(bsdf, ["Emission Strength"], 3.2)
                else:
                    mat.name = "Mat_Textured_ChristmasSleigh"

    # Build seated Santa & position him cleanly on the green velvet bench cushion!
    santa_seated = build_posed_santa(col, "Santa", seated=True)
    santa_seated.parent = sleigh_grp
    santa_seated.scale = (0.88, 0.88, 0.88)
    # Cushion is at y ~ -0.44..-0.60, floor at z ~ 0.65 (scaled 1.18x): place seated hips at z ~ 0.86, boots at z ~ 0.66!
    santa_mesh = next(o for o in santa_seated.children_recursive if o.type == "MESH")
    min_sz = min(v.co.z for v in santa_mesh.data.vertices) * 0.88
    santa_seated.location = (0.0, -0.52, 0.65 - min_sz)

    for side, sname in [(-1.0, "L"), (1.0, "R")]:
        hk = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
        hk.parent = sleigh_grp
        hk.location = (side * 0.56, -1.28, 1.12)
        col.objects.link(hk)

    return sleigh_grp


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


# ==============================================================================
# STEP 1: Build Convoy Scene (RoyalSleigh_Group + PlushReindeer_Root + NordicMoose_Root)
# ==============================================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col_convoy = bpy.data.collections.new("Col_Convoy_V13")
sc.collection.children.link(col_convoy)

sleigh_grp = build_sleigh_with_santa(col_convoy)
reindeer_grp = build_rigged_cervid(
    col_convoy,
    "grab3d_reindeer_preview.glb",
    "PlushReindeer_Root",
    target_height=1.92,
    spine_yaw_fix=0.0,
    straighten_head_yaw=math.radians(-16),
    is_reindeer=True,
)
moose_grp = build_rigged_cervid(
    col_convoy,
    "grab3d_moose_preview.glb",
    "NordicMoose_Root",
    target_height=2.32,
    spine_yaw_fix=math.radians(15.3),
    straighten_head_yaw=0.0,
    is_reindeer=False,
)

# Downscale 2K maps -> 1K so total GLB stays crisp & fast!
downscale_images(1024)

# Export standalone reusable GLBs into downloaded_models/
def collect_hierarchy(root):
    res = [root]
    for ch in root.children_recursive:
        res.append(ch)
    return res

export_objects_glb(collect_hierarchy(reindeer_grp), os.path.join(DL_OUT_DIR, "arctic_reindeer_rigged.glb"))
export_objects_glb(collect_hierarchy(moose_grp), os.path.join(DL_OUT_DIR, "nordic_moose_rigged.glb"))
export_objects_glb(
    [o for o in collect_hierarchy(sleigh_grp) if not o.name.startswith("Santa")],
    os.path.join(DL_OUT_DIR, "christmas_sleigh.glb"),
)

# Export live park felted_santa_convoy.glb
export_objects_glb(list(col_convoy.all_objects), os.path.join(WEB_ASSETS_DIR, "felted_santa_convoy.glb"))

# ==============================================================================
# STEP 2: Update felted_village_pack.glb (Keep Cottage & Snowman, Upgrade PlazaSanta_Group!)
# ==============================================================================
col_village = bpy.data.collections.new("Col_Village_V13")
sc.collection.children.link(col_village)

village_path = os.path.join(WEB_ASSETS_DIR, "felted_village_pack.glb")
# Backup v6 original once
backup_v6 = os.path.join(WEB_ASSETS_DIR, "felted_village_pack_v6_bak.glb")
if os.path.exists(village_path) and not os.path.exists(backup_v6):
    shutil.copy2(village_path, backup_v6)

src_village = backup_v6 if os.path.exists(backup_v6) else village_path
before_v = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=src_village)
imp_v = [o for o in bpy.data.objects if o not in before_v]

# Remove old PlazaSanta objects, keep FeltedNordicCottage_Root & FeltedSnowman_Root
for o in list(imp_v):
    if "PlazaSanta" in o.name:
        bpy.data.objects.remove(o, do_unlink=True)
    else:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col_village.objects.link(o)

plaza_santa_grp = build_posed_santa(col_village, "PlazaSanta", seated=False)
downscale_images(1024)

export_objects_glb(collect_hierarchy(plaza_santa_grp), os.path.join(DL_OUT_DIR, "santa_claus_rigged.glb"))
export_objects_glb(list(col_village.all_objects), village_path)

# ==============================================================================
# STEP 3: Render High-Res Close-Up Quality Check Preview!
# ==============================================================================
for o in col_village.all_objects:
    if o != plaza_santa_grp and o not in plaza_santa_grp.children_recursive:
        o.hide_render = True

sleigh_grp.location = (-3.0, 0.4, 0.0)
sleigh_grp.rotation_euler = (0, 0, math.radians(-48))

reindeer_grp.location = (0.0, -0.8, 0.0)
reindeer_grp.rotation_euler = (0, 0, math.radians(-42))

moose_grp.location = (2.8, 0.2, 0.0)
moose_grp.rotation_euler = (0, 0, math.radians(-38))

plaza_santa_grp.location = (-5.6, -0.6, 0.0)
plaza_santa_grp.rotation_euler = (0, 0, math.radians(22))

bpy.ops.mesh.primitive_plane_add(size=26, location=(0, 0, 0))
floor = bpy.context.active_object
fmat = make_pbr_mat("QC_Floor", (0.86, 0.90, 0.96), rough=0.88)
floor.data.materials.append(fmat)

cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
sc.collection.objects.link(cam)
cam.location = (-1.1, -8.2, 2.05)
cam.rotation_euler = (math.radians(79), 0, 0)
cam.data.lens = 28
sc.camera = cam

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(48), 0, math.radians(-26))
sun.data.energy = 3.8

fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
sc.collection.objects.link(fill)
fill.rotation_euler = (math.radians(65), 0, math.radians(145))
fill.data.energy = 1.6

w = bpy.data.worlds.new("NightW")
sc.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.05, 0.11, 0.19, 1.0)
bg.inputs[1].default_value = 1.0

for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
    try:
        sc.render.engine = eng
        break
    except Exception:
        pass

sc.render.resolution_x = 1600
sc.render.resolution_y = 680
qc_path = os.path.join(ART_DIR, "v13_upgraded_santa_reindeer_moose_qc.png")
sc.render.filepath = qc_path
bpy.ops.render.render(write_still=True)
print("QC_RENDER_COMPLETE:", qc_path)
