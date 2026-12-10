"""
对主角 (player_hero.glb) 与旋转木马骏马 (carousel_horse.glb) 执行 Catmull-Clark 曲面细分圆润化 + 全平滑法线处理，
彻底消除低多边形折面棱角感，同时 100% 保留骨骼权重与全部骨骼动画！
"""
import bpy
import os

ASSETS = r"d:\antigravitywork\christmas-aurora-3d\web\assets"


def smooth_subdivide_rigged_glb(in_path, out_path, levels=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=in_path)

    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            continue
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        # 合并重合硬边顶点（保留UV与骨骼权重），让细分后曲面如毛绒手办般圆润连贯！
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0005)
        bpy.ops.object.mode_set(mode="OBJECT")

        # 将 Subsurf 放在 Armature 之前并应用到网格基底，骨骼权重与 UV 自动平滑插值
        sub = obj.modifiers.new(name="SmoothPlush", type="SUBSURF")
        sub.levels = levels
        sub.render_levels = levels
        # 移到修改器栈最顶部（在 Armature 之前）后应用
        while obj.modifiers.find(sub.name) > 0:
            bpy.ops.object.modifier_move_up(modifier=sub.name)
        bpy.ops.object.modifier_apply(modifier=sub.name)

        for p in obj.data.polygons:
            p.use_smooth = True
        obj.select_set(False)

    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_skins=True,
    )
    print(f"SMOOTHED: {os.path.basename(out_path)} ({os.path.getsize(out_path) // 1024} KB)")


smooth_subdivide_rigged_glb(
    os.path.join(ASSETS, "player_hero.glb"),
    os.path.join(ASSETS, "player_hero.glb"),
    levels=1,
)
smooth_subdivide_rigged_glb(
    os.path.join(ASSETS, "carousel_horse.glb"),
    os.path.join(ASSETS, "carousel_horse.glb"),
    levels=1,
)
