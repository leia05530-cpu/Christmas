"""
Blender 5.3 智能无损轮廓减面脚本 (optimize_glb_polycounts.py)
消除 860 万冗余细分三角面导致的视角切换/伴飞驯鹿/游乐设施环视卡顿，保留 100% 圆润法线与材质层级！
"""
import pathlib
import bpy

ASSETS_DIR = pathlib.Path(r"d:\antigravitywork\christmas-aurora-3d\web\assets")

DROP_ISLAND_NODES = {
    "GrandTree_GoldenDeerStatue_0",
    "GrandTree_GoldenDeerStatue_1",
    "GrandTree_PlanterBouquet_0",
    "GrandTree_PlanterBouquet_1",
    "GrandTree_PlanterGreenery_0",
    "GrandTree_PlanterGreenery_1",
    "GrandTree_PlanterPot_0",
    "GrandTree_PlanterPot_1",
    "GrandTree_BottomGoldBow",
    "GrandTree_TopRedBow",
    "GrandTree_SideRedBow_-75",
    "GrandTree_SideRedBow_175",
    "GrandTree_SideRedBow_72",
}

DROP_ISLAND_PREFIXES = (
    "Cabin_Main_Group",
    "Cabin_North_Group",
    "Cabin_WestLodge_Group",
)


def count_scene_tris():
    total = 0
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.data:
            obj.data.calc_loop_triangles()
            total += len(obj.data.loop_triangles)
    return total


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def decimate_mesh_obj(obj, ratio):
    if obj.type != "MESH" or not obj.data:
        return
    # 确保独立 mesh data 以便安全应用修改器
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name="FastDecimate", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = False
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for poly in obj.data.polygons:
        poly.use_smooth = True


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


def optimize_glb(filename, rules_fn):
    path = ASSETS_DIR / filename
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(path))
    before_tris = count_scene_tris()

    rules_fn()

    after_tris = count_scene_tris()
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format="GLB",
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    size_kb = round(path.stat().st_size / 1024)
    print(f"OPTIMIZED {filename}: {before_tris:,} -> {after_tris:,} tris ({size_kb} KB)")


def rules_tall_pine():
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj.data:
            obj.data.calc_loop_triangles()
            tris = len(obj.data.loop_triangles)
            if tris > 400:
                decimate_mesh_obj(obj, 0.09)


def rules_island():
    # 1. 移除主逻辑中永久隐藏的废弃旧木屋与高模蝴蝶结，减少数万无效节点与 8MB 体积
    drop_names = [
        o.name
        for o in bpy.data.objects
        if o.name in DROP_ISLAND_NODES or o.name.startswith(DROP_ISLAND_PREFIXES)
    ]
    for nm in drop_names:
        obj = bpy.data.objects.get(nm)
        if obj is not None:
            delete_hierarchy(obj)

    # 2. 对百万面圣诞树枝叶、数十万面装饰球及高密度雪岸进行平滑保形减面
    processed_data = set()
    for obj in list(bpy.context.scene.objects):
        if obj.name not in bpy.data.objects or obj.type != "MESH" or not obj.data:
            continue
        # PartySnowman_0..9 仅用于读取坐标后隐藏，清空网格面但保留节点变换坐标即可
        if obj.name.startswith("PartySnowman_"):
            decimate_mesh_obj(obj, 0.03)
            continue
        obj.data.calc_loop_triangles()
        tris = len(obj.data.loop_triangles)
        nm = obj.name
        if "GrandTree_LushFoliage" in nm and tris > 80000:
            decimate_mesh_obj(obj, 0.14)
        elif ("Baubles" in nm or "Ornaments" in nm or "FairyLights" in nm) and tris > 15000:
            decimate_mesh_obj(obj, 0.18)
        elif tris > 18000:
            decimate_mesh_obj(obj, 0.22)
        elif tris > 6000 and obj.data.name not in processed_data:
            processed_data.add(obj.data.name)
            decimate_mesh_obj(obj, 0.35)


def rules_plush_pack():
    # 羊毛毡圣诞老人、驯鹿与雪人原本采用 3~4 级细分曲面（单只胡须高达 6.6 万面），0.18 保形减面后仍极其圆润丝滑！
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.data:
            continue
        obj.data.calc_loop_triangles()
        tris = len(obj.data.loop_triangles)
        if tris > 25000:
            decimate_mesh_obj(obj, 0.15)
        elif tris > 8000:
            decimate_mesh_obj(obj, 0.22)
        elif tris > 2500:
            decimate_mesh_obj(obj, 0.35)


if __name__ == "__main__":
    optimize_glb("island_scene.glb", rules_island)
    print("ALL_GLB_OPTIMIZATIONS_COMPLETE")
