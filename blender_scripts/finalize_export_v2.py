"""瞬时完成 2.0 大世界 santa_moose.glb 与 island_scene.glb 导出并调整全景镜头截图"""
import bpy
import os
import math

base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")


def export_collection_glb(col_names, filename, apply_mods=True):
    bpy.ops.object.select_all(action="DESELECT")
    cnt = 0
    for cn in col_names:
        c = bpy.data.collections.get(cn)
        if c:
            for o in c.all_objects:
                if o.type in {"MESH", "EMPTY"}:
                    o.select_set(True)
                    cnt += 1
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(assets_dir, filename),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=apply_mods,
        export_materials="EXPORT",
    )
    print(f"Exported {filename} ({cnt} objects)")


col_moose = bpy.data.collections.get("04_SantaOnMoose")
t_root = bpy.data.objects.get("SantaOnMoose_Root")
st_reins = bpy.data.objects.get("Team_StaticGoldenReins")

if t_root and col_moose:
    sv_l, sv_r, sv_s = t_root.location.copy(), t_root.rotation_euler.copy(), t_root.scale.copy()
    t_root.location = (0, 0, 0)
    t_root.rotation_euler = (0, 0, 0)
    t_root.scale = (1, 1, 1)
    if st_reins and st_reins.name in col_moose.objects:
        col_moose.objects.unlink(st_reins)
    bpy.context.view_layer.update()
    export_collection_glb(["04_SantaOnMoose"], "santa_moose.glb", apply_mods=False)
    if st_reins and st_reins.name not in col_moose.objects:
        col_moose.objects.link(st_reins)
    t_root.location, t_root.rotation_euler, t_root.scale = sv_l, sv_r, sv_s

export_collection_glb(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"], "island_scene.glb", apply_mods=True)

cam = bpy.data.objects.get("Aurora_MainCam")
if cam:
    cam.location = (0.0, -46.0, 14.2)
    cam.rotation_euler = (math.radians(77.5), 0.0, 0.0)
    cam.data.clip_end = 500.0

bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print("FINAL EXPORT V2 COMPLETED!")
