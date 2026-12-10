import math
import os
import shutil
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT_DIR = r"d:\antigravitywork\christmas-aurora-3d"
CONVOY_GLB = os.path.join(ROOT_DIR, "web", "assets", "felted_santa_convoy.glb")
BACKUP_DIR = os.path.join(ROOT_DIR, "backups_v28_glbs")
BACKUP_GLB = os.path.join(BACKUP_DIR, "felted_santa_convoy_pre_v33_1.glb")
QC_OUT = r"C:\Users\lm200\.gemini\antigravity\brain\e4f884d3-3f0c-444b-84b0-d93188741f27\scratch\convoy_rig_v33_1_qc.png"


def smoothstep(e0, e1, x):
    if abs(e1 - e0) < 1e-8:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def cluster_xy(verts, z_lo, z_hi, radius=0.22, min_count=5):
    band = [v for v in verts if z_lo <= v.z < z_hi]
    clusters = []
    for v in band:
        placed = False
        for c in clusters:
            cx, cy = c[0] / c[2], c[1] / c[2]
            if math.hypot(v.x - cx, v.y - cy) < radius:
                c[0] += v.x
                c[1] += v.y
                c[2] += 1
                placed = True
                break
        if not placed:
            clusters.append([v.x, v.y, 1])
    valid = [(c[0] / c[2], c[1] / c[2], c[2]) for c in clusters if c[2] >= min_count]
    valid.sort(key=lambda p: (p[1], p[0]))
    return valid


def classify_four_hooves(clusters_4):
    if len(clusters_4) < 4:
        raise RuntimeError(f"Expected 4 leg clusters, got {clusters_4}")
    top4 = sorted(clusters_4, key=lambda c: c[2], reverse=True)[:4]
    by_y = sorted(top4, key=lambda c: c[1])
    front_two = sorted(by_y[:2], key=lambda c: c[0])
    back_two = sorted(by_y[2:], key=lambda c: c[0])
    return {
        "FL": (front_two[0][0], front_two[0][1]),
        "FR": (front_two[1][0], front_two[1][1]),
        "BL": (back_two[0][0], back_two[0][1]),
        "BR": (back_two[1][0], back_two[1][1]),
    }


def rebuild_world_aligned_armature(arm_obj, bone_defs):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eds = arm_obj.data.edit_bones
    for eb in list(eds):
        eds.remove(eb)
    eb_map = {}
    for bname, p_bname, h_xyz in bone_defs:
        eb = eds.new(bname)
        eb.head = Vector(h_xyz)
        eb.tail = Vector(h_xyz) + Vector((0.0, 0.0, 0.20))
        eb.align_roll(Vector((0.0, -1.0, 0.0)))
        if p_bname and p_bname in eb_map:
            eb.parent = eb_map[p_bname]
        eb_map[bname] = eb
    bpy.ops.object.mode_set(mode="OBJECT")


def assign_weights(mesh_obj, arm_obj, weight_fn):
    mesh_obj.parent = arm_obj
    mesh_obj.matrix_parent_inverse = Matrix.Identity(4)
    mesh_obj.vertex_groups.clear()
    for mod in list(mesh_obj.modifiers):
        if mod.type == "ARMATURE":
            mesh_obj.modifiers.remove(mod)
    vgroups = {b.name: mesh_obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}
    for v in mesh_obj.data.vertices:
        wdict = weight_fn(v.co)
        tot = sum(wdict.values())
        if tot > 1e-6:
            for bname, w in wdict.items():
                if w > 1e-4:
                    vgroups[bname].add([v.index], w / tot, "REPLACE")
    amod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    amod.object = arm_obj


def fix_cervid_rig(prefix, mesh_name, arm_name, hip_z, belly_clear_z, knee_z, knee_half_band, straighten_moose=False):
    mesh_obj = bpy.data.objects[mesh_name]
    arm_obj = bpy.data.objects[arm_name]

    # Bake any object transform into local coordinates cleanly
    bpy.context.view_layer.update()
    if mesh_obj.matrix_world != Matrix.Identity(4):
        mw = mesh_obj.matrix_world.copy()
        for v in mesh_obj.data.vertices:
            v.co = mw @ v.co
        mesh_obj.matrix_world = Matrix.Identity(4)

    verts = [v.co for v in mesh_obj.data.vertices]
    if straighten_moose:
        hooves_init = classify_four_hooves(cluster_xy(verts, 0.02, 0.16))
        front_mid = Vector((0.5 * (hooves_init["FL"][0] + hooves_init["FR"][0]), 0.5 * (hooves_init["FL"][1] + hooves_init["FR"][1])))
        back_mid = Vector((0.5 * (hooves_init["BL"][0] + hooves_init["BR"][0]), 0.5 * (hooves_init["BL"][1] + hooves_init["BR"][1])))
        fwd_xy = front_mid - back_mid
        # Current angle relative to -Y (0, -1): atan2(dx, -dy)
        skew_angle = math.atan2(fwd_xy.x, -fwd_xy.y)
        rot_z = Matrix.Rotation(-skew_angle, 3, "Z")
        for v in mesh_obj.data.vertices:
            v.co = rot_z @ v.co
        verts = [v.co for v in mesh_obj.data.vertices]
        hooves_rot = classify_four_hooves(cluster_xy(verts, 0.02, 0.16))
        cx_shift = 0.25 * sum(p[0] for p in hooves_rot.values())
        cy_shift = 0.5 * (min(v.y for v in verts) + max(v.y for v in verts))
        for v in mesh_obj.data.vertices:
            v.co.x -= cx_shift
            v.co.y -= cy_shift
        mesh_obj.data.update()
        print(f"[{prefix}] Straightened diagonal yaw by {math.degrees(-skew_angle):.2f} deg, shifted ({cx_shift:.3f}, {cy_shift:.3f})")

    # Re-seat festive velvet collar & golden bells snugly directly against the chest/neck front surface!
    verts = [v.co for v in mesh_obj.data.vertices]
    max_h = max(v.z for v in verts)
    collar_z = 0.835 if prefix == "Reindeer" else 0.985
    chest_front_vs = [v for v in verts if collar_z - 0.045 <= v.z <= collar_z + 0.045 and abs(v.x) < 0.11]
    if chest_front_vs:
        front_y = min(v.y for v in chest_front_vs)
    else:
        front_y = -0.58 if prefix == "Reindeer" else -0.32
    strap_target = Vector((0.0, front_y - 0.008, collar_z))

    collar_obj = bpy.data.objects.get(f"{prefix}_FestiveCollar")
    bells_obj = bpy.data.objects.get(f"{prefix}_GoldenBells")
    if collar_obj:
        if collar_obj.matrix_world != Matrix.Identity(4):
            cmw = collar_obj.matrix_world.copy()
            for v in collar_obj.data.vertices:
                v.co = cmw @ v.co
            collar_obj.matrix_world = Matrix.Identity(4)
        c_vs = [v.co for v in collar_obj.data.vertices]
        c_cur = Vector((
            0.5 * (min(v.x for v in c_vs) + max(v.x for v in c_vs)),
            0.5 * (min(v.y for v in c_vs) + max(v.y for v in c_vs)),
            0.5 * (min(v.z for v in c_vs) + max(v.z for v in c_vs)),
        ))
        delta_c = strap_target - c_cur
        for v in collar_obj.data.vertices:
            v.co += delta_c
        collar_obj.data.update()
        if bells_obj:
            if bells_obj.matrix_world != Matrix.Identity(4):
                bmw = bells_obj.matrix_world.copy()
                for v in bells_obj.data.vertices:
                    v.co = bmw @ v.co
                bells_obj.matrix_world = Matrix.Identity(4)
            for v in bells_obj.data.vertices:
                v.co += delta_c
            bells_obj.data.update()
        print(f"[{prefix}] Snapped collar & bells snugly to chest front: {tuple(round(x, 3) for x in strap_target)}")

    verts = [v.co for v in mesh_obj.data.vertices]
    max_h = max(v.z for v in verts)

    hoof_xy = classify_four_hooves(cluster_xy(verts, 0.02, 0.15, radius=0.14))
    knee_clusters = cluster_xy(verts, knee_z - 0.055, knee_z + 0.055, radius=0.14)
    hip_clusters = cluster_xy(verts, hip_z - 0.105, hip_z - 0.025, radius=0.14)

    def nearest_xy(target_xy, pool, max_d=0.18):
        best = target_xy
        best_d = max_d
        for px, py, _cnt in pool:
            d = math.hypot(px - target_xy[0], py - target_xy[1])
            if d < best_d:
                best_d = d
                best = (px, py)
        return best

    knee_xy = {q: nearest_xy(hoof_xy[q], knee_clusters) for q in ["FL", "FR", "BL", "BR"]}
    hip_xy = {q: nearest_xy(knee_xy[q], hip_clusters) for q in ["FL", "FR", "BL", "BR"]}

    print(f"[{prefix}] max_h={max_h:.3f} hoof_xy={hoof_xy}")
    print(f"[{prefix}] knee_xy(z={knee_z:.3f})={knee_xy}")
    print(f"[{prefix}] hip_xy(z={hip_z:.3f})={hip_xy}")

    neck_joint = (0.0, -0.32 * max_h, 0.54 * max_h)
    b_root = f"{prefix}_Body"
    b_head = f"{prefix}_HeadPivot"
    bdefs = [
        (b_root, None, (0.0, 0.15, hip_z + 0.08)),
        (b_head, b_root, neck_joint),
    ]
    for q in ["FL", "FR", "BL", "BR"]:
        bdefs.append((f"{prefix}_Leg_{q}", b_root, (hip_xy[q][0], hip_xy[q][1], hip_z)))
        bdefs.append((f"{prefix}_Shin_{q}", f"{prefix}_Leg_{q}", (knee_xy[q][0], knee_xy[q][1], knee_z)))

    rebuild_world_aligned_armature(arm_obj, bdefs)

    # Interpolate each leg's shaft center at height z so every leg vertex binds 100% to its own anatomical shaft
    def shaft_xy_at_z(q, z):
        if z <= knee_z:
            t = max(0.0, min(1.0, (z - 0.06) / max(0.05, knee_z - 0.06)))
            return (
                hoof_xy[q][0] + (knee_xy[q][0] - hoof_xy[q][0]) * t,
                hoof_xy[q][1] + (knee_xy[q][1] - hoof_xy[q][1]) * t,
            )
        t = max(0.0, min(1.0, (z - knee_z) / max(0.05, hip_z - knee_z)))
        return (
            knee_xy[q][0] + (hip_xy[q][0] - knee_xy[q][0]) * t,
            knee_xy[q][1] + (hip_xy[q][1] - knee_xy[q][1]) * t,
        )

    def weight_fn(co):
        wh = smoothstep(neck_joint[1] + 0.08, neck_joint[1] - 0.18, co.y) * smoothstep(0.42 * max_h, 0.58 * max_h, co.z)
        out = {b_root: 0.0, b_head: wh}
        # Strictly zero leg weight at and above belly_clear_z -> 0.0% chest or belly tearing!
        if co.z < belly_clear_z:
            w_leg_band = (1.0 - smoothstep(hip_z - 0.045, belly_clear_z, co.z)) * (1.0 - wh)
            if w_leg_band > 1e-4:
                # Inverse-distance-power affinity to nearest of the 4 leg shafts, with radial guard near hip
                best_q = None
                best_d = 1e9
                for q in ["FL", "FR", "BL", "BR"]:
                    sx, sy = shaft_xy_at_z(q, co.z)
                    d = math.hypot(co.x - sx, co.y - sy)
                    if d < best_d:
                        best_d = d
                        best_q = q
                # Guard against any stray low belly tuft far from all 4 leg shafts near the upper transition
                radial_guard = 1.0
                if co.z > hip_z - 0.06:
                    radial_guard = 1.0 - smoothstep(0.145, 0.225, best_d)
                wq = w_leg_band * radial_guard
                if wq > 1e-4 and best_q:
                    w_shin = 1.0 - smoothstep(knee_z - knee_half_band, knee_z + knee_half_band, co.z)
                    out[f"{prefix}_Leg_{best_q}"] = wq * (1.0 - w_shin)
                    out[f"{prefix}_Shin_{best_q}"] = wq * w_shin
        out[b_root] = max(0.0, 1.0 - sum(out.values()))
        return out

    assign_weights(mesh_obj, arm_obj, weight_fn)

    for cname in [f"{prefix}_FestiveCollar", f"{prefix}_GoldenBells"]:
        c_obj = bpy.data.objects.get(cname)
        if c_obj:
            assign_weights(c_obj, arm_obj, lambda _co: {b_root: 0.72, b_head: 0.28})

    nose_obj = bpy.data.objects.get(f"{prefix}_RudolphNose")
    if nose_obj:
        assign_weights(nose_obj, arm_obj, lambda _co: {b_head: 1.0})


def normalize_santa_armature_axes():
    santa_arm = bpy.data.objects.get("Santa_Armature")
    if not santa_arm:
        return
    bpy.context.view_layer.objects.active = santa_arm
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in santa_arm.data.edit_bones:
        h = eb.head.copy()
        eb.tail = h + Vector((0.0, 0.0, 0.20))
        eb.align_roll(Vector((0.0, -1.0, 0.0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    print("[Santa_Armature] Normalized world-aligned bone axes")


def collect_hierarchy(root):
    res = [root]
    for ch in root.children_recursive:
        if ch.type == "MESH" and ch.name.lower().startswith("icosphere"):
            continue
        res.append(ch)
    return res


def render_pose_qc():
    sc = bpy.context.scene
    # Duplicate PlushReindeer_Root to test BOTH aerial gallop phases + Moose + Sleigh
    reindeer_root = bpy.data.objects["PlushReindeer_Root"]
    moose_root = bpy.data.objects["NordicMoose_Root"]
    sleigh_root = bpy.data.objects["RoyalSleigh_Group"]

    # Remove glTF importer icospheres before QC render
    for o in list(bpy.data.objects):
        if o.name.lower().startswith("icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)

    # Clone a second reindeer for tucked/gathered gallop phase inspection
    bpy.ops.object.select_all(action="DESELECT")
    for o in collect_hierarchy(reindeer_root):
        o.select_set(True)
    bpy.ops.object.duplicate()
    dup_roots = [o for o in bpy.context.selected_objects if o.parent is None]
    reindeer_tuck_root = dup_roots[0]
    reindeer_tuck_arm = next(o for o in reindeer_tuck_root.children_recursive if o.type == "ARMATURE")

    reindeer_arm = bpy.data.objects["Reindeer_Armature"]
    moose_arm = bpy.data.objects["Moose_Armature"]
    santa_arm = bpy.data.objects["Santa_Armature"]

    def pose_bone_x(arm_o, bname, angle_rad):
        pb = arm_o.pose.bones.get(bname)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler.x = angle_rad

    def pose_bone_y(arm_o, bname, angle_rad):
        pb = arm_o.pose.bones.get(bname)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler.y = angle_rad

    def pose_bone_z(arm_o, bname, angle_rad):
        pb = arm_o.pose.bones.get(bname)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler.z = angle_rad

    # Note: In our world-aligned bone space:
    # Bone +X = World +X, Bone +Y = World +Z (Up in Blender / +Y in glTF), Bone +Z = World -Y (Forward in Blender / +Z in glTF)
    # Rotating downward limb (-BoneY) around +BoneX:
    #   angle < 0 -> swings FORWARD (+BoneZ / glTF +Z)
    #   angle > 0 -> folds BACKWARD (-BoneZ / glTF -Z)

    # Pose 1: Reindeer Aerial Gallop Reach & Push (left reindeer)
    reindeer_root.location = (-2.4, 0.0, 0.25)
    reindeer_root.rotation_euler = (math.radians(5), 0, math.radians(-58))
    pose_bone_x(reindeer_arm, "Reindeer_Leg_FL", -0.34)   # front-left reaching forward
    pose_bone_x(reindeer_arm, "Reindeer_Shin_FL", +0.10)  # slight natural backward carpus bend (NEVER negative!)
    pose_bone_x(reindeer_arm, "Reindeer_Leg_FR", +0.18)   # front-right sweeping back/recovering
    pose_bone_x(reindeer_arm, "Reindeer_Shin_FR", +0.42)  # crisp anatomical backward carpus fold!
    pose_bone_x(reindeer_arm, "Reindeer_Leg_BL", +0.30)   # hind-left extending back
    pose_bone_x(reindeer_arm, "Reindeer_Shin_BL", -0.06)
    pose_bone_x(reindeer_arm, "Reindeer_Leg_BR", +0.16)
    pose_bone_x(reindeer_arm, "Reindeer_Shin_BR", +0.12)
    pose_bone_x(reindeer_arm, "Reindeer_HeadPivot", -0.06)

    # Pose 2: Reindeer Aerial Gallop Gather/Suspension (middle-left reindeer, pure profile view!)
    reindeer_tuck_root.location = (-0.5, 0.0, 0.30)
    reindeer_tuck_root.rotation_euler = (math.radians(-4), 0, math.radians(-82))
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Leg_FL", +0.12)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Shin_FL", +0.44)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Leg_FR", -0.26)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Shin_FR", +0.22)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Leg_BL", -0.26)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Shin_BL", +0.14)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Leg_BR", -0.14)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_Shin_BR", +0.10)
    pose_bone_x(reindeer_tuck_arm, "Reindeer_HeadPivot", +0.06)

    # Pose 3: Straightened Nordic Moose stepping cheerfully
    moose_root.location = (1.5, 0.1, 0.0)
    moose_root.rotation_euler = (0, 0, math.radians(-42))
    pose_bone_x(moose_arm, "Moose_Leg_FL", -0.28)
    pose_bone_x(moose_arm, "Moose_Shin_FL", +0.36)
    pose_bone_x(moose_arm, "Moose_Leg_FR", +0.12)
    pose_bone_x(moose_arm, "Moose_Shin_FR", +0.05)
    pose_bone_x(moose_arm, "Moose_HeadPivot", -0.10)

    # Pose 4: Seated Santa waving & turning head in RoyalSleigh
    sleigh_root.location = (3.8, 0.3, 0.0)
    sleigh_root.rotation_euler = (0, 0, math.radians(-35))
    pose_bone_y(santa_arm, "Santa_Head_Pivot", 0.35)
    pose_bone_z(santa_arm, "Santa_Arm_Wave", 0.28)

    bpy.ops.mesh.primitive_plane_add(size=24, location=(0.6, 0, -0.02))
    floor = bpy.context.active_object
    fmat = bpy.data.materials.new("QC_Floor")
    fmat.use_nodes = True
    bsdf = next(n for n in fmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.25, 0.36, 1.0)
    floor.data.materials.append(fmat)

    cam = bpy.data.objects.new("QC_Cam", bpy.data.cameras.new("QC_Cam"))
    sc.collection.objects.link(cam)
    cam.location = (0.55, -6.2, 1.35)
    cam.rotation_euler = (math.radians(84.0), 0, 0)
    cam.data.lens = 30
    sc.camera = cam

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(48), 0, math.radians(-26))
    sun.data.energy = 3.8

    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    sc.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(72), 0, math.radians(145))
    fill.data.energy = 2.2

    w_bg = bpy.data.worlds.new("NightQC")
    sc.world = w_bg
    w_bg.use_nodes = True
    w_bg.node_tree.nodes["Background"].inputs[0].default_value = (0.08, 0.14, 0.24, 1.0)

    os.makedirs(os.path.dirname(QC_OUT), exist_ok=True)
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = 1600
    sc.render.resolution_y = 640
    sc.render.filepath = QC_OUT
    bpy.ops.render.render(write_still=True)
    print("RENDERED_CONVOY_RIG_QC:", QC_OUT)


def main():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if not os.path.exists(BACKUP_GLB):
        shutil.copy2(CONVOY_GLB, BACKUP_GLB)
        print("Backed up original convoy GLB to:", BACKUP_GLB)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Import from backup so reruns are 100% idempotent
    bpy.ops.import_scene.gltf(filepath=BACKUP_GLB)

    # Remove glTF importer bone-shape helper meshes immediately
    for o in list(bpy.data.objects):
        if o.name.lower().startswith("icosphere"):
            bpy.data.objects.remove(o, do_unlink=True)

    # 1) Fix PlushReindeer_Root (belly starts at z=0.520m -> leg pivots at z=0.475m, zero weight >= 0.505m, knee at z=0.245m +- 0.06m)
    fix_cervid_rig(
        prefix="Reindeer",
        mesh_name="Reindeer_SculptedMesh",
        arm_name="Reindeer_Armature",
        hip_z=0.475,
        belly_clear_z=0.505,
        knee_z=0.245,
        knee_half_band=0.060,
        straighten_moose=False,
    )

    # 2) Fix NordicMoose_Root (straighten diagonal yaw so legs swing along sagittal plane; belly starts at z=0.78m -> leg pivots at z=0.680m, zero weight >= 0.725m, knee at z=0.350m +- 0.075m)
    fix_cervid_rig(
        prefix="Moose",
        mesh_name="Moose_SculptedMesh",
        arm_name="Moose_Armature",
        hip_z=0.680,
        belly_clear_z=0.725,
        knee_z=0.350,
        knee_half_band=0.075,
        straighten_moose=True,
    )

    # 3) Keep Santa_Armature world-aligned axes pristine
    normalize_santa_armature_axes()

    # 4) Export clean GLB with strictly the 3 convoy hierarchies
    export_objs = []
    for rname in ["PlushReindeer_Root", "NordicMoose_Root", "RoyalSleigh_Group"]:
        robj = bpy.data.objects[rname]
        export_objs.extend(collect_hierarchy(robj))

    bpy.ops.object.select_all(action="DESELECT")
    for o in export_objs:
        o.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=CONVOY_GLB,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=False,
        export_draco_mesh_compression_enable=False,
        export_materials="EXPORT",
    )
    print(f"EXPORTED FIXED CONVOY GLB: {CONVOY_GLB} ({os.path.getsize(CONVOY_GLB) / 1024:.1f} KB)")

    # 5) Render QC sheet posing the rigged assets
    render_pose_qc()


if __name__ == "__main__":
    main()
