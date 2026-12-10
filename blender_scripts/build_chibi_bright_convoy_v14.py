r"""
v14 明亮童话 Q 版 2.3 头身比圣诞老人 & 铃铛萌鹿 (与玩家主角 KayKit 比例 100% 统一！)
核心改进：
1. 采用外部专业建模师制作的 2.3 头身比 Q 版圣诞老人 (`bk_felt_santa.blend`) 与红项圈金铃铛萌鹿 (`bk_deer_collar.blend`)，彻底消除与玩家主角的头身比违和感！
2. 解决 Cycles 程序节点导出变黑问题：将两者的 6 槽细分材质转换为温暖、明亮、干净的定格动画毛毡/手办 PBR 材质（高饱和圣诞正红、奶油白羊羔绒、暖杏圆脸、肉桂焦糖小鹿绒毛、红金铃铛颈圈），告别“黑暗写实风”！
3. 彻底修复空中拉车驯鹿脚不动 Bug：PlushReindeer_Root 与 CuteMoose_Root 采用完全独立不重名的骨骼名称 (`Reindeer_*` vs `Moose_*`)，防止 Blender glTF 导出时给重名骨骼追加 `.001` 后缀！
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

CAND_DIR = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\scratch\candidate_models"
DL_OUT_DIR = r"d:\antigravitywork\christmas-aurora-3d\downloaded_models"
WEB_ASSETS_DIR = r"d:\antigravitywork\christmas-aurora-3d\web\assets"
HERO_GLB = os.path.join(WEB_ASSETS_DIR, "player_hero.glb")
ART_DIR = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27"

os.makedirs(DL_OUT_DIR, exist_ok=True)
os.makedirs(WEB_ASSETS_DIR, exist_ok=True)


def set_bsdf(bsdf, names, val):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def make_bright_mat(name, color, rough=0.78, metallic=0.0, sheen=0.25, emit=None, emit_str=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf(bsdf, ["Base Color"], (*color, 1.0))
    set_bsdf(bsdf, ["Roughness"], rough)
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Sheen Weight", "Sheen"], sheen)
    set_bsdf(bsdf, ["Sheen Roughness"], 0.65)
    # 轻微同色系暖光漫射，防止夜晚暗部变黑，同时保持色彩饱满浓郁不泛白！
    ec = emit if emit is not None else color
    es = emit_str if emit is not None else 0.16
    if es > 0:
        set_bsdf(bsdf, ["Emission Color", "Emission"], (*ec, 1.0))
        set_bsdf(bsdf, ["Emission Strength"], es)
    return m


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


def append_mesh_from_blend(blend_path, obj_name, col):
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        if obj_name in data_from.objects:
            data_to.objects = [obj_name]
    obj = data_to.objects[0]
    col.objects.link(obj)
    bpy.context.view_layer.update()
    wmat = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = Matrix.Identity(4)
    for v in obj.data.vertices:
        v.co = wmat @ v.co
    obj.data.update()

    # Apply Subsurf level 1 so silhouettes are super smooth & round like KayKit hero!
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    sub = obj.modifiers.new("SmoothSub", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=sub.name)
    for p in obj.data.polygons:
        p.use_smooth = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=0.8)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    return obj


def build_chibi_santa(col, prefix, seated=False, target_height=1.74):
    """
    Imports 2.3-head-tall Chibi Santa (`santa_clos`), applies bright warm toy/felt materials,
    poses from T-pose into natural welcoming wave or seated sleigh-driving posture,
    and binds clean unique bones!
    """
    santa_mesh = append_mesh_from_blend(os.path.join(CAND_DIR, "bk_felt_santa.blend"), "santa_clos", col)
    santa_mesh.name = f"{prefix}_ChibiMesh"

    # Ground Z=0 and scale to match Hero height (1.72m -> 1.74m with hat pom)
    zs = [v.co.z for v in santa_mesh.data.vertices]
    min_z, max_z = min(zs), max(zs)
    sc_f = target_height / max(max_z - min_z, 0.01)
    for v in santa_mesh.data.vertices:
        v.co = Vector((v.co.x * sc_f, v.co.y * sc_f, (v.co.z - min_z) * sc_f))
    santa_mesh.data.update()

    # Replace 6 procedural Cycles slots with rich, vivid, warm Toy/Felt PBR materials!
    m_skin = make_bright_mat("Mat_Felt_ChibiSkin", (0.98, 0.65, 0.50), rough=0.65, sheen=0.2)
    m_coal = make_bright_mat("Mat_Bead_GlossBlack", (0.05, 0.05, 0.07), rough=0.16, sheen=0.0, emit=(0, 0, 0), emit_str=0.0)
    m_fleece = make_bright_mat("Mat_Felt_SnowWhite", (0.98, 0.97, 0.95), rough=0.85, sheen=0.35)
    m_beard = make_bright_mat("Mat_Felt_WarmBeard", (0.96, 0.95, 0.93), rough=0.84, sheen=0.35)
    m_red = make_bright_mat("Mat_Felt_FestiveRed", (0.85, 0.05, 0.08), rough=0.76, sheen=0.25)
    m_gold = make_bright_mat("Mat_WarmGoldBuckle", (0.99, 0.76, 0.18), rough=0.24, metallic=0.75, sheen=0.05, emit=(1.0, 0.76, 0.20), emit_str=0.28)

    new_mats = [m_skin, m_coal, m_fleece, m_beard, m_red, m_gold]
    for idx_m, nm in enumerate(new_mats):
        if idx_m < len(santa_mesh.material_slots):
            santa_mesh.material_slots[idx_m].material = nm
        else:
            santa_mesh.data.materials.append(nm)

    # Pose T-pose arms (and legs if seated) smoothly directly on vertex coordinates!
    # Shoulders in scaled space: X = ±0.31, Y = -0.02, Z = 0.80
    sh_L = Vector((0.30, -0.02, 0.80))   # Character's Left Arm (+X)
    sh_R = Vector((-0.30, -0.02, 0.80))  # Character's Right Arm (-X)
    hip_z = 0.36

    for v in santa_mesh.data.vertices:
        p = v.co.copy()
        # Left arm (+X > 0.28): bring down & slightly forward
        w_la = smoothstep(0.26, 0.38, p.x) * smoothstep(0.54, 0.68, p.z) * (1.0 - smoothstep(0.96, 1.06, p.z))
        if w_la > 1e-4:
            if seated:
                # Reach forward to hold sleigh reins (-Y)
                r1 = Euler((math.radians(0), math.radians(38 * w_la), math.radians(-56 * w_la)), "XYZ").to_matrix()
            else:
                # Relaxed cheerful open-arm welcome!
                r1 = Euler((math.radians(0), math.radians(44 * w_la), math.radians(-22 * w_la)), "XYZ").to_matrix()
            p = sh_L + r1 @ (p - sh_L)

        # Right arm (-X < -0.28): raised cheerful wave!
        w_ra = smoothstep(-0.26, -0.38, p.x) * smoothstep(0.54, 0.68, p.z) * (1.0 - smoothstep(0.96, 1.06, p.z))
        if w_ra > 1e-4:
            # Lift up (+Y rot negative -> +Z) and slightly forward (+Z rot positive -> -Y)
            r2 = Euler((math.radians(0), math.radians(26 * w_ra), math.radians(24 * w_ra)), "XYZ").to_matrix()
            p = sh_R + r2 @ (p - sh_R)

        # Seated legs: fold short cute boots forward (-Y) so he sits snugly on sleigh cushion!
        if seated:
            w_leg = 1.0 - smoothstep(0.26, 0.40, p.z)
            if w_leg > 1e-4:
                hip_piv = Vector((p.x, -0.02, hip_z))
                r_leg = Matrix.Rotation(math.radians(-68 * w_leg), 3, "X")
                p = hip_piv + r_leg @ (p - hip_piv)

        v.co = p
    santa_mesh.data.update()

    # Re-zero ground for standing Santa
    if not seated:
        mz = min(v.co.z for v in santa_mesh.data.vertices)
        for v in santa_mesh.data.vertices:
            v.co.z -= mz
        santa_mesh.data.update()

    root_grp = bpy.data.objects.new(f"{prefix}_Group", None)
    col.objects.link(root_grp)

    if seated:
        bdefs = [
            ("Santa_Body_Root", None, (0.0, 0.0, 0.58)),
            ("Santa_Head_Pivot", "Santa_Body_Root", (0.0, -0.02, 0.96)),
            ("Santa_Arm_Wave", "Santa_Body_Root", (-0.30, -0.02, 0.80)),
        ]

        def w_fn(co):
            wh = smoothstep(0.94, 1.08, co.z) * (1.0 - smoothstep(-0.26, -0.38, co.x))
            wa = smoothstep(-0.26, -0.40, co.x) * smoothstep(0.58, 0.72, co.z)
            wb = max(0.0, 1.0 - wh - wa)
            return {"Santa_Body_Root": wb, "Santa_Head_Pivot": wh, "Santa_Arm_Wave": wa}
    else:
        bdefs = [
            ("PlazaSanta_Body_Root", None, (0.0, 0.0, 0.58)),
            ("PlazaSanta_Head_Pivot", "PlazaSanta_Body_Root", (0.0, -0.02, 0.96)),
            ("PlazaSanta_Arm_L", "PlazaSanta_Body_Root", (0.30, -0.02, 0.80)),
            ("PlazaSanta_Arm_R", "PlazaSanta_Body_Root", (-0.30, -0.02, 0.80)),
        ]

        def w_fn(co):
            wh = smoothstep(0.94, 1.08, co.z) * (1.0 - smoothstep(0.26, 0.38, abs(co.x)))
            wl = smoothstep(0.26, 0.40, co.x) * smoothstep(0.52, 0.68, co.z)
            wr = smoothstep(-0.26, -0.40, co.x) * smoothstep(0.58, 0.72, co.z)
            wb = max(0.0, 1.0 - wh - wl - wr)
            return {
                "PlazaSanta_Body_Root": wb,
                "PlazaSanta_Head_Pivot": wh,
                "PlazaSanta_Arm_L": wl,
                "PlazaSanta_Arm_R": wr,
            }

    arm_obj = create_world_aligned_armature(f"{prefix}_Armature", col, root_grp, bdefs)
    bind_mesh_to_armature(santa_mesh, arm_obj, w_fn)
    return root_grp


def build_cute_reindeer_or_moose(col, root_name, bone_prefix, is_moose_variant=False, target_height=1.78):
    """
    Imports cute chibi reindeer with red bell collar (`deer` from `bk_deer_collar.blend`),
    converts its 6 slots to bright warm caramel/cinnamon felt & gold bell materials,
    adds adorable eye highlights & glowing Rudolph nose, and binds UNIQUE bone names (`bone_prefix_*`)
    so glTF exporter NEVER renames them to `.001`!
    """
    deer_mesh = append_mesh_from_blend(os.path.join(CAND_DIR, "bk_deer_collar.blend"), "deer", col)
    deer_mesh.name = f"{bone_prefix}_ChibiMesh"

    zs = [v.co.z for v in deer_mesh.data.vertices]
    min_z, max_z = min(zs), max(zs)
    ys = [v.co.y for v in deer_mesh.data.vertices]
    cy = 0.5 * (min(ys) + max(ys))
    sc_f = target_height / max(max_z - min_z, 0.01)

    for v in deer_mesh.data.vertices:
        vx = v.co.x * sc_f * (1.14 if is_moose_variant else 1.0)
        vy = (v.co.y - cy) * sc_f * (1.08 if is_moose_variant else 1.0)
        vz = (v.co.z - min_z) * sc_f
        # For Moose variant: flare upper antlers wider & palmate-thick!
        if is_moose_variant and vz > 0.74 * target_height:
            ant_w = smoothstep(0.74 * target_height, 0.88 * target_height, vz)
            vx *= 1.0 + 0.34 * ant_w
            vy *= 1.0 + 0.25 * ant_w
        v.co = Vector((vx, vy, vz))
    deer_mesh.data.update()

    # Slot mapping in bk_deer_collar.blend:
    # 0: Body main coat ("Hair")
    # 1: Chest patch, inner ears & muzzle ("Brown Fur")
    # 2: Hooves, big oval eyes & nose ("Leather Base 01")
    # 3: Antlers ("Wood")
    # 4: Collar bells ("gold")
    # 5: Neck collar ("Car leather red")
    if not is_moose_variant:
        m_coat = make_bright_mat(f"Mat_Felt_{bone_prefix}Coat", (0.62, 0.30, 0.11), rough=0.78, sheen=0.25)
        m_cream = make_bright_mat(f"Mat_Felt_{bone_prefix}Cream", (0.96, 0.84, 0.66), rough=0.82, sheen=0.3)
        m_antler = make_bright_mat(f"Mat_Felt_{bone_prefix}Antler", (0.95, 0.85, 0.68), rough=0.72, sheen=0.2)
        m_collar = make_bright_mat(f"Mat_Felt_{bone_prefix}Collar", (0.88, 0.05, 0.10), rough=0.60, sheen=0.2)
    else:
        # Warm roasted-caramel Moose with golden-amber antlers & festive forest-green collar!
        m_coat = make_bright_mat(f"Mat_Felt_{bone_prefix}Coat", (0.46, 0.22, 0.08), rough=0.78, sheen=0.25)
        m_cream = make_bright_mat(f"Mat_Felt_{bone_prefix}Cream", (0.90, 0.74, 0.54), rough=0.82, sheen=0.3)
        m_antler = make_bright_mat(f"Mat_Felt_{bone_prefix}Antler", (0.95, 0.76, 0.44), rough=0.68, sheen=0.2)
        m_collar = make_bright_mat(f"Mat_Felt_{bone_prefix}Collar", (0.08, 0.56, 0.28), rough=0.60, sheen=0.2)

    m_gloss = make_bright_mat(f"Mat_Bead_{bone_prefix}Gloss", (0.05, 0.05, 0.07), rough=0.14, sheen=0.0, emit=(0, 0, 0), emit_str=0.0)
    m_bells = make_bright_mat(f"Mat_Gold_{bone_prefix}Bells", (0.99, 0.78, 0.24), rough=0.22, metallic=0.78, sheen=0.1, emit=(1.0, 0.78, 0.24), emit_str=0.30)

    for idx_m, nm in enumerate([m_coat, m_cream, m_gloss, m_antler, m_bells, m_collar]):
        if idx_m < len(deer_mesh.material_slots):
            deer_mesh.material_slots[idx_m].material = nm
        else:
            deer_mesh.data.materials.append(nm)

    # Measure exact leg & neck joints in scaled coordinates!
    verts = [v.co for v in deer_mesh.data.vertices]
    max_h = max(v.z for v in verts)
    hip_z = 0.35 * max_h

    leg_joints = {}
    for qname, fx, fy in [
        ("FL", lambda x: x < 0, lambda y: y < 0.02),
        ("FR", lambda x: x > 0, lambda y: y < 0.02),
        ("BL", lambda x: x < 0, lambda y: y >= 0.02),
        ("BR", lambda x: x > 0, lambda y: y >= 0.02),
    ]:
        lv = [v for v in verts if 0.14 * max_h < v.z < 0.30 * max_h and fx(v.x) and fy(v.y)]
        jx = sum(v.x for v in lv) / len(lv) if lv else (-0.12 if "L" in qname else 0.12)
        jy = sum(v.y for v in lv) / len(lv) if lv else (-0.22 if "F" in qname else 0.22)
        leg_joints[qname] = (jx, jy, hip_z)

    neck_joint = (0.0, -0.14 * max_h, 0.52 * max_h)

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

    def deer_weights(co):
        wh = smoothstep(0.49 * max_h, 0.60 * max_h, co.z) * smoothstep(0.05 * max_h, -0.16 * max_h, co.y)
        w_leg_band = (1.0 - smoothstep(hip_z - 0.06, hip_z + 0.04, co.z)) * (1.0 - wh)
        wfl = wfr = wbl = wbr = 0.0
        if w_leg_band > 1e-4:
            sx = smoothstep(-0.03, 0.03, co.x)
            sy = smoothstep(-0.04, 0.06, co.y)
            wfl = w_leg_band * (1.0 - sx) * (1.0 - sy)
            wfr = w_leg_band * sx * (1.0 - sy)
            wbl = w_leg_band * (1.0 - sx) * sy
            wbr = w_leg_band * sx * sy
        wb = max(0.0, 1.0 - wh - wfl - wfr - wbl - wbr)
        return {b_root: wb, b_head: wh, b_fl: wfl, b_fr: wfr, b_bl: wbl, b_br: wbr}

    bind_mesh_to_armature(deer_mesh, arm_obj, deer_weights)

    # Add cute kawaii white eye sparkle dots + glowing Rudolph red nose on reindeer!
    eye_polys = [p for p in deer_mesh.data.polygons if p.material_index == 2]
    eye_vs = [deer_mesh.data.vertices[vi].co for p in eye_polys for vi in p.vertices if deer_mesh.data.vertices[vi].co.z > 0.50 * max_h]
    if eye_vs:
        # Nose tip is minimum Y among upper slot-2 vertices; eyes are left/right above nose
        snout_vs = sorted(eye_vs, key=lambda v: v.y)[:16]
        nose_pt = Vector((
            sum(v.x for v in snout_vs) / len(snout_vs),
            min(v.y for v in snout_vs) - 0.010,
            sum(v.z for v in snout_vs) / len(snout_vs),
        ))
        if not is_moose_variant:
            m_rnose = make_bright_mat("Mat_Rudolph_GlowNose", (1.0, 0.14, 0.14), rough=0.20, sheen=0.0, emit=(1.0, 0.16, 0.12), emit_str=2.2)
            bm_n = bmesh.new()
            res = bmesh.ops.create_uvsphere(bm_n, u_segments=16, v_segments=12, radius=0.040)
            for v in res["verts"]:
                v.co = v.co + nose_pt
            nm = bpy.data.meshes.new(f"{bone_prefix}_RudolphNose_M")
            bm_n.to_mesh(nm)
            bm_n.free()
            for p in nm.polygons:
                p.use_smooth = True
            n_obj = bpy.data.objects.new("Reindeer_RudolphNose", nm)
            n_obj.data.materials.append(m_rnose)
            col.objects.link(n_obj)
            bind_mesh_to_armature(n_obj, arm_obj, lambda _co: {b_head: 1.0})

        # Cute white eye catchlights so dark eyes sparkle brightly at night!
        left_eye_vs = [v for v in eye_vs if v.x < -0.04 and v.z > nose_pt.z + 0.04]
        right_eye_vs = [v for v in eye_vs if v.x > 0.04 and v.z > nose_pt.z + 0.04]
        if left_eye_vs and right_eye_vs:
            m_spark = make_bright_mat(f"Mat_{bone_prefix}_EyeSpark", (1.0, 1.0, 1.0), rough=0.08, sheen=0.0, emit=(1.0, 1.0, 1.0), emit_str=1.2)
            bm_sp = bmesh.new()
            for evs, sx in [(left_eye_vs, -1.0), (right_eye_vs, 1.0)]:
                ecx = sum(v.x for v in evs) / len(evs) + sx * 0.008
                ecy = min(v.y for v in evs) - 0.006
                ecz = sum(v.z for v in evs) / len(evs) + 0.022
                res = bmesh.ops.create_uvsphere(bm_sp, u_segments=10, v_segments=8, radius=0.015)
                for v in res["verts"]:
                    v.co = v.co + Vector((ecx, ecy, ecz))
            spm = bpy.data.meshes.new(f"{bone_prefix}_EyeSpark_M")
            bm_sp.to_mesh(spm)
            bm_sp.free()
            sp_obj = bpy.data.objects.new(f"{bone_prefix}_EyeSparkle", spm)
            sp_obj.data.materials.append(m_spark)
            col.objects.link(sp_obj)
            bind_mesh_to_armature(sp_obj, arm_obj, lambda _co: {b_head: 1.0})

    return root_grp


def build_bright_sleigh_with_chibi_santa(col):
    sleigh_grp = bpy.data.objects.new("RoyalSleigh_Group", None)
    col.objects.link(sleigh_grp)

    # Build Chibi Santa BEFORE importing grab3d_sleigh_preview.glb so sleigh's textures stay 100% untouched!
    santa_seated = build_chibi_santa(col, "Santa", seated=True, target_height=1.70)
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(CAND_DIR, "grab3d_sleigh_preview.glb"))
    imp = [o for o in bpy.data.objects if o not in before]
    sleigh_meshes = [o for o in imp if o.type == "MESH"]
    for o in imp:
        if o not in sleigh_meshes:
            bpy.data.objects.remove(o, do_unlink=True)

    SLEIGH_SCALE = 1.15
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
                        set_bsdf(bsdf, ["Base Color"], (1.0, 0.94, 0.70, 1.0))
                        set_bsdf(bsdf, ["Emission Color", "Emission"], (1.0, 0.82, 0.36, 1.0))
                        set_bsdf(bsdf, ["Emission Strength"], 3.5)
                else:
                    mat.name = "Mat_Textured_ChristmasSleigh"

    santa_seated.parent = sleigh_grp
    santa_mesh = next(o for o in santa_seated.children_recursive if o.type == "MESH")
    min_sz = min(v.co.z for v in santa_mesh.data.vertices)
    # Place Chibi Santa prominently on the front velvet bench so his cheerful face & waving arm are clearly visible above front scroll!
    santa_seated.location = (0.0, -0.44, 0.66 - min_sz)

    for side, sname in [(-1.0, "L"), (1.0, "R")]:
        hk = bpy.data.objects.new(f"Sleigh_ReinHook_{sname}", None)
        hk.parent = sleigh_grp
        hk.location = (side * 0.55, -1.25, 1.10)
        col.objects.link(hk)

    return sleigh_grp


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


# ==============================================================================
# 1. Build Convoy & Standalone Reusable Chibi GLBs
# ==============================================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
col_convoy = bpy.data.collections.new("Col_Convoy_V14")
sc.collection.children.link(col_convoy)

# Build Santa & cervids FIRST before importing sleigh so append_mesh_from_blend doesn't collide with sleigh's 'Image_0' texture names!
reindeer_grp = build_cute_reindeer_or_moose(
    col_convoy, "PlushReindeer_Root", "Reindeer", is_moose_variant=False, target_height=1.78
)
moose_grp = build_cute_reindeer_or_moose(
    col_convoy, "NordicMoose_Root", "Moose", is_moose_variant=True, target_height=1.96
)
# Purge any unused packed images brought in from .blend libraries before importing sleigh GLB!
for img in list(bpy.data.images):
    if img.users == 0:
        bpy.data.images.remove(img)
sleigh_grp = build_bright_sleigh_with_chibi_santa(col_convoy)

export_objects_glb(collect_hierarchy(reindeer_grp), os.path.join(DL_OUT_DIR, "arctic_reindeer_rigged.glb"))
export_objects_glb(collect_hierarchy(moose_grp), os.path.join(DL_OUT_DIR, "nordic_moose_rigged.glb"))
export_objects_glb(
    [o for o in collect_hierarchy(sleigh_grp) if not o.name.startswith("Santa")],
    os.path.join(DL_OUT_DIR, "christmas_sleigh.glb"),
)
export_objects_glb(list(col_convoy.all_objects), os.path.join(WEB_ASSETS_DIR, "felted_santa_convoy.glb"))

# Verify exported bone names inside felted_santa_convoy.glb!
col_verify = bpy.data.collections.new("Col_Verify")
before_chk = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(WEB_ASSETS_DIR, "felted_santa_convoy.glb"))
imp_chk = [o for o in bpy.data.objects if o not in before_chk]
for o in imp_chk:
    if o.type == "ARMATURE":
        print("VERIFY EXPORTED ARMATURE:", o.name, "BONES:", [b.name for b in o.data.bones])
for o in imp_chk:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.data.collections.remove(col_verify)

# ==============================================================================
# 2. Update felted_village_pack.glb with 2.3-Head-Tall Chibi PlazaSanta!
# ==============================================================================
col_village = bpy.data.collections.new("Col_Village_V14")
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

plaza_santa_grp = build_chibi_santa(col_village, "PlazaSanta", seated=False, target_height=1.74)
export_objects_glb(collect_hierarchy(plaza_santa_grp), os.path.join(DL_OUT_DIR, "santa_claus_rigged.glb"))
export_objects_glb(list(col_village.all_objects), village_path)

# ==============================================================================
# 3. Render Side-by-Side Lineup WITH Player Hero (`player_hero.glb`) + Gallop Pose Test!
# ==============================================================================
for o in col_village.all_objects:
    if o != plaza_santa_grp and o not in plaza_santa_grp.children_recursive:
        o.hide_render = True

# Import Player Hero right next to PlazaSanta to prove 1:1 matching chibi proportions!
before_h = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=HERO_GLB)
imp_h = [o for o in bpy.data.objects if o not in before_h]
for nm in ("Spellbook", "Spellbook_open", "1H_Wand", "2H_Staff", "Mage_Hat", "Mage_Cape", "Icosphere"):
    for o in list(imp_h):
        if nm.lower() in o.name.lower():
            o.hide_render = True
hero_wrap = bpy.data.objects.new("HeroWrap", None)
sc.collection.objects.link(hero_wrap)
for o in imp_h:
    if o.parent is None:
        o.parent = hero_wrap
hero_wrap.scale = (1.72 / 2.20, 1.72 / 2.20, 1.72 / 2.20)
hero_wrap.location = (-5.1, -0.5, 0.0)
hero_wrap.rotation_euler = (0, 0, math.radians(16))

plaza_santa_grp.location = (-3.4, -0.5, 0.0)
plaza_santa_grp.rotation_euler = (0, 0, math.radians(10))

sleigh_grp.location = (-0.5, 0.3, 0.0)
sleigh_grp.rotation_euler = (0, 0, math.radians(-42))

# Pose Reindeer legs mid-gallop in QC render to visually prove legs animate cleanly!
r_arm = next(o for o in reindeer_grp.children if o.type == "ARMATURE")
bpy.context.view_layer.objects.active = r_arm
bpy.ops.object.mode_set(mode="POSE")
r_arm.pose.bones["Reindeer_Leg_FL"].rotation_mode = "XYZ"
r_arm.pose.bones["Reindeer_Leg_FR"].rotation_mode = "XYZ"
r_arm.pose.bones["Reindeer_Leg_BL"].rotation_mode = "XYZ"
r_arm.pose.bones["Reindeer_Leg_BR"].rotation_mode = "XYZ"
r_arm.pose.bones["Reindeer_Leg_FL"].rotation_euler = (0.48, 0, 0)
r_arm.pose.bones["Reindeer_Leg_FR"].rotation_euler = (-0.36, 0, 0)
r_arm.pose.bones["Reindeer_Leg_BL"].rotation_euler = (-0.46, 0, 0)
r_arm.pose.bones["Reindeer_Leg_BR"].rotation_euler = (0.38, 0, 0)
bpy.ops.object.mode_set(mode="OBJECT")

reindeer_grp.location = (2.3, -0.5, 0.22)
reindeer_grp.rotation_euler = (math.radians(-6), 0, math.radians(-48))

moose_grp.location = (4.6, -0.3, 0.0)
moose_grp.rotation_euler = (0, 0, math.radians(-35))

bpy.ops.mesh.primitive_plane_add(size=28, location=(0, 0, 0))
floor = bpy.context.active_object
floor.data.materials.append(make_bright_mat("QC_SnowFloor", (0.88, 0.92, 0.97), rough=0.88, sheen=0.4, emit=(0, 0, 0), emit_str=0.0))

cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
sc.collection.objects.link(cam)
cam.location = (-0.25, -8.2, 1.95)
cam.rotation_euler = (math.radians(80), 0, 0)
cam.data.lens = 28
sc.camera = cam

sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(48), 0, math.radians(-24))
sun.data.energy = 3.6

fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
sc.collection.objects.link(fill)
fill.rotation_euler = (math.radians(65), 0, math.radians(145))
fill.data.energy = 1.6

w = bpy.data.worlds.new("NightW")
sc.world = w
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.05, 0.13, 0.22, 1.0)
bg.inputs[1].default_value = 1.0

for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
    try:
        sc.render.engine = eng
        break
    except Exception:
        pass

sc.render.resolution_x = 1680
sc.render.resolution_y = 660
qc_path = os.path.join(ART_DIR, "v14_chibi_bright_lineup_with_hero.png")
sc.render.filepath = qc_path
bpy.ops.render.render(write_still=True)
print("V14_QC_RENDER_COMPLETE:", qc_path)
