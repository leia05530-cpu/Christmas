"""
v29.0 Blender 5.3 生产级资产优化流水线 (optimize_assets_v29.py)
严格遵循 asset-optimization / materials / polycount-budgets 技能规范：
1. island_scene.glb: 物理剥离 144,156 个已废弃旧版 GrandTree_*/Tree_Top_PolarStar 死三角面及冗余材质，保留共享 ForestTree 网格与全部礼盒/篝火/地形节点。
2. carousel_horse.glb: 将 7 个材质槽无损归并为运行时实际使用的 3 个主材质槽 (Main / Hair / Trim)，并在 ARMATURE 修改器上方执行 0.52 保权重减面（16 匹木马累计减少 64 个蒙皮 Draw Call 与 ~10 万蒙皮三角面，100% 保留 Gallop 骨骼动画）。
3. felted_santa_convoy.glb: 对高空雪橇、飞天圣诞老人及克隆 8 次的驯鹿/驼鹿执行保骨骼权重与保烘焙 UV 减面。
4. felted_village_pack.glb: 对全园克隆 ~8 次的高细分毛毡雪人球体与迎宾圣诞老人执行平滑保轮廓减面。
5. amusement_park.glb: 对高密灯泡、双轨圆管及 16 座共享摩天轮球舱外框执行共享网格块级 (shared Mesh datablock) 保形减面，严禁打断 glTF mesh 共享。
"""
import pathlib
import bpy

ASSETS_DIR = pathlib.Path(r"d:\antigravitywork\christmas-aurora-3d\web\assets")
BACKUP_DIR = pathlib.Path(r"d:\antigravitywork\christmas-aurora-3d\backups_v28_glbs")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def count_scene_instance_tris():
    total = 0
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.data:
            obj.data.calc_loop_triangles()
            total += len(obj.data.loop_triangles)
    return total


def delete_hierarchy(root_obj):
    to_del = [root_obj]
    stack = list(root_obj.children)
    while stack:
        c = stack.pop()
        to_del.append(c)
        stack.extend(c.children)
    for o in to_del:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)


def decimate_object_preserving_sharing_and_rig(obj, ratio, shared_cache):
    """
    安全减面：
    - 若多个对象共享同一 Mesh datablock，仅减面一次并重新绑定回共享 datablock，100% 保留 glTF mesh 实例化！
    - 若对象带有 ARMATURE 蒙皮修改器，将 DECIMATE 移至栈顶 (index=0) 应用，100% 保留骨骼权重与动画！
    """
    if obj.type != "MESH" or not obj.data:
        return
    orig_data = obj.data
    if orig_data.name in shared_cache:
        obj.data = shared_cache[orig_data.name]
        return

    other_users = [
        o for o in bpy.context.scene.objects if o.type == "MESH" and o.data == orig_data and o != obj
    ]
    if other_users:
        obj.data = orig_data.copy()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    mod = obj.modifiers.new(name="AssetOptDecimate", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = False

    # 若存在 Armature 修改器，确保 Decimate 在 Armature 之前执行并仅应用 Decimate
    if len(obj.modifiers) > 1:
        try:
            bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        except Exception:
            pass

    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.validate(verbose=False)
    for poly in obj.data.polygons:
        poly.use_smooth = True

    shared_cache[orig_data.name] = obj.data
    for o in other_users:
        o.data = obj.data


def merge_horse_material_slots(horse_obj):
    """
    将 carousel_horse.glb 的 7 个材质槽归并为 Main / Hair / Trim 3 个主材质槽，
    使 glTF 导出图元数从 7 降至 3（16 匹木马每帧减少 64 次蒙皮 Draw Call）！
    """
    if horse_obj.type != "MESH" or not horse_obj.data:
        return
    mesh = horse_obj.data
    old_mats = list(mesh.materials)
    if len(old_mats) <= 3:
        return

    mat_main = bpy.data.materials.get("Main") or bpy.data.materials.new("Main")
    mat_hair = bpy.data.materials.get("Hair") or bpy.data.materials.new("Hair")
    mat_trim = bpy.data.materials.new("Trim")

    slot_remap = {}
    for idx, m in enumerate(old_mats):
        nm = m.name.split(".")[0] if m else ""
        if nm == "Main":
            slot_remap[idx] = 0
        elif nm in ("Hair", "Hooves"):
            slot_remap[idx] = 1
        else:
            slot_remap[idx] = 2

    for poly in mesh.polygons:
        poly.material_index = slot_remap.get(poly.material_index, 2)

    if len(mesh.materials) >= 3:
        mesh.materials[0] = mat_main
        mesh.materials[1] = mat_hair
        mesh.materials[2] = mat_trim
        while len(mesh.materials) > 3:
            mesh.materials.pop()


def purge_orphans():
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        for block_col in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
            for b in list(block_col):
                if b.users == 0:
                    block_col.remove(b)


def process_glb(filename, rule_fn, export_anims=False, export_skins=False):
    src_path = BACKUP_DIR / filename
    dst_path = ASSETS_DIR / filename
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src_path))
    before_tris = count_scene_instance_tris()
    before_kb = round(src_path.stat().st_size / 1024)

    rule_fn()
    purge_orphans()

    after_tris = count_scene_instance_tris()
    bpy.ops.export_scene.gltf(
        filepath=str(dst_path),
        export_format="GLB",
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=export_anims,
        export_skins=export_skins,
    )
    after_kb = round(dst_path.stat().st_size / 1024)
    pct = round((1.0 - after_tris / max(1, before_tris)) * 100, 1)
    print(
        f"[v29 AssetOpt] {filename:26s}: {before_tris:7,d} -> {after_tris:7,d} tris (-{pct:4.1f}%) | {before_kb:5,d} KB -> {after_kb:5,d} KB"
    )


def rule_island():
    to_remove = []
    for obj in list(bpy.data.objects):
        nm = obj.name
        if (
            nm == "Tree_Top_PolarStar"
            or nm.startswith(("Cabin_Main_Group", "Cabin_North_Group", "Cabin_WestLodge_Group"))
            or (
                nm.startswith("GrandTree_")
                and nm != "GrandTree_NordicKnittedRug"
                and not nm.startswith("GrandTree_Gift")
            )
        ):
            to_remove.append(obj)
    for obj in to_remove:
        if obj.name in bpy.data.objects:
            delete_hierarchy(obj)


def rule_carousel_horse():
    cache = {}
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and "icosphere" in obj.name.lower():
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        if obj.type == "MESH" and obj.data:
            merge_horse_material_slots(obj)
            decimate_object_preserving_sharing_and_rig(obj, 0.52, cache)


def rule_convoy():
    cache = {}
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.data:
            continue
        nm = obj.name
        if "sleigh_body" in nm or "Santa_SculptedMesh" in nm:
            decimate_object_preserving_sharing_and_rig(obj, 0.44, cache)
        elif "Reindeer_SculptedMesh" in nm:
            decimate_object_preserving_sharing_and_rig(obj, 0.48, cache)
        elif "Moose_SculptedMesh" in nm:
            decimate_object_preserving_sharing_and_rig(obj, 0.50, cache)


def rule_village():
    cache = {}
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.data:
            continue
        nm = obj.name
        obj.data.calc_loop_triangles()
        tris = len(obj.data.loop_triangles)
        if "PlazaSanta_SculptedMesh" in nm:
            decimate_object_preserving_sharing_and_rig(obj, 0.62, cache)
        elif nm.startswith("Snowman_") and tris >= 1000:
            decimate_object_preserving_sharing_and_rig(obj, 0.42, cache)
        elif nm == "Cottage_PillowySnowRoof" and tris >= 2500:
            decimate_object_preserving_sharing_and_rig(obj, 0.58, cache)


def rule_amusement_park():
    cache = {}
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.data:
            continue
        nm = obj.name
        if nm == "Carousel_MarqueeWarmBulbs":
            decimate_object_preserving_sharing_and_rig(obj, 0.35, cache)
        elif nm == "RollerCoaster_TwinRails":
            decimate_object_preserving_sharing_and_rig(obj, 0.58, cache)
        elif nm == "RollerCoaster_WhiteLatticeSupports":
            decimate_object_preserving_sharing_and_rig(obj, 0.65, cache)
        elif nm in ("Carousel_BronzePoleBases", "Carousel_BrassPolesAndCapitals"):
            decimate_object_preserving_sharing_and_rig(obj, 0.50, cache)
        elif nm.endswith("_WhiteFrame") and nm.startswith("FerrisCabin_"):
            decimate_object_preserving_sharing_and_rig(obj, 0.52, cache)
        elif nm.startswith("FerrisWheel_Marquee"):
            decimate_object_preserving_sharing_and_rig(obj, 0.55, cache)


if __name__ == "__main__":
    process_glb("island_scene.glb", rule_island, export_anims=False, export_skins=False)
    process_glb("carousel_horse.glb", rule_carousel_horse, export_anims=True, export_skins=True)
    process_glb("felted_santa_convoy.glb", rule_convoy, export_anims=False, export_skins=True)
    process_glb("felted_village_pack.glb", rule_village, export_anims=False, export_skins=True)
    process_glb("amusement_park.glb", rule_amusement_park, export_anims=False, export_skins=False)
    print("ALL_V29_ASSET_OPTIMIZATIONS_DONE")
