"""
导出 Web 3D 所需的两个模块化 GLB 资产：
1. web/assets/island_scene.glb  (浮空雪岛 + 流光极光圣诞树 + 双星环 + 北欧暖光木屋 + 街灯 + 小雪人)
2. web/assets/santa_moose.glb   (原点归零、关节标准姿态的圣诞老人骑乘大角驼鹿层级模型)
随后为 Blender 窗口中的场景添加 240 帧环绕飞行与四蹄奔腾动画，并保存完整 .blend 工程文件与高清渲染海报。
"""
import bpy
import os
import math

base_dir = r"d:\antigravitywork\christmas-aurora-3d"
assets_dir = os.path.join(base_dir, "web", "assets")
os.makedirs(assets_dir, exist_ok=True)


def select_collections(col_names):
    bpy.ops.object.select_all(action="DESELECT")
    count = 0
    for cname in col_names:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for obj in col.all_objects:
            if obj.type in {"MESH", "EMPTY"}:
                obj.select_set(True)
                count += 1
    return count


# 1. 导出静态与局部可动主场景 island_scene.glb
n_island = select_collections(["01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"])
island_glb = os.path.join(assets_dir, "island_scene.glb")
bpy.ops.export_scene.gltf(
    filepath=island_glb,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)
print(f"Exported island_scene.glb ({n_island} objects) -> {island_glb}")

# 2. 将 SantaOnMoose_Root 临时归零、四肢回中立关节零位后导出 santa_moose.glb
root = bpy.data.objects.get("SantaOnMoose_Root")
leg_names = ["Moose_Leg_FL", "Moose_Leg_FR", "Moose_Leg_BL", "Moose_Leg_BR"]

saved_root_loc = root.location.copy()
saved_root_rot = root.rotation_euler.copy()
saved_root_scl = root.scale.copy()
saved_leg_rots = {}

root.location = (0.0, 0.0, 0.0)
root.rotation_euler = (0.0, 0.0, 0.0)
root.scale = (1.0, 1.0, 1.0)

for lname in leg_names:
    lobj = bpy.data.objects.get(lname)
    if lobj:
        saved_leg_rots[lname] = lobj.rotation_euler.copy()
        lobj.rotation_euler = (0.0, 0.0, 0.0)

bpy.context.view_layer.update()

n_moose = select_collections(["04_SantaOnMoose"])
moose_glb = os.path.join(assets_dir, "santa_moose.glb")
bpy.ops.export_scene.gltf(
    filepath=moose_glb,
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=False,  # 保留关节局部原点与层级变换！
    export_materials="EXPORT",
)
print(f"Exported santa_moose.glb ({n_moose} objects) -> {moose_glb}")

# 3. 恢复空中腾跃姿态，并在 Blender 工程中添加 240 帧空中环绕盘旋与奔跑关键帧！
for lname, lrot in saved_leg_rots.items():
    lobj = bpy.data.objects.get(lname)
    if lobj:
        lobj.rotation_euler = lrot

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 240

# 清理旧动画数据
for obj_anim in [root] + [bpy.data.objects.get(n) for n in leg_names + ["Santa_Arm_Wave", "Tree_StarRing_Outer", "Tree_StarRing_Inner"]]:
    if obj_anim and obj_anim.animation_data:
        obj_anim.animation_data_clear()

# 为 Blender 时间轴录制环绕圣诞树飞行关键帧 (第 1 帧正好在镜头左前上方黄金构图位!)
total_frames = 240
start_angle = math.radians(-128.0)
for f in range(1, total_frames + 2, 4):
    t = (f - 1) / total_frames
    ang = start_angle + t * 2.0 * math.pi
    orbit_r = 4.65 + 0.45 * math.sin(t * 4.0 * math.pi)
    px = orbit_r * math.cos(ang)
    py = orbit_r * math.sin(ang)
    pz = 4.25 + 0.75 * math.sin(t * 6.0 * math.pi)

    # 切线方向: (-sin(ang), cos(ang))，因为局部 -Y 为正前方，故 rot_z = ang
    dz = 0.75 * (6.0 * math.pi / total_frames) * math.cos(t * 6.0 * math.pi) * 8.0
    root.location = (px, py, pz)
    root.rotation_euler = (dz * 0.35, math.radians(-10.0), ang)
    root.scale = (0.92, 0.92, 0.92)
    root.keyframe_insert(data_path="location", frame=f)
    root.keyframe_insert(data_path="rotation_euler", frame=f)

    # 四蹄飞奔步态与圣诞老人挥手
    gallop = t * 12.0 * 2.0 * math.pi
    fl = bpy.data.objects.get("Moose_Leg_FL")
    fr = bpy.data.objects.get("Moose_Leg_FR")
    bl = bpy.data.objects.get("Moose_Leg_BL")
    br = bpy.data.objects.get("Moose_Leg_BR")
    wave = bpy.data.objects.get("Santa_Arm_Wave")
    if fl and fr and bl and br:
        fl.rotation_euler = (0.52 * math.sin(gallop), 0, 0)
        fr.rotation_euler = (0.52 * math.sin(gallop + 0.65), 0, 0)
        bl.rotation_euler = (0.50 * math.sin(gallop + math.pi), 0, 0)
        br.rotation_euler = (0.50 * math.sin(gallop + math.pi + 0.65), 0, 0)
        for lo in (fl, fr, bl, br):
            lo.keyframe_insert(data_path="rotation_euler", frame=f)
    if wave:
        wave.rotation_euler = (0, 0.32 * math.sin(gallop * 0.5), 0)
        wave.keyframe_insert(data_path="rotation_euler", frame=f)

# 回到第 18 帧（圣诞老人与大角驼鹿正飞越圣诞树左前方黄金视角！）
scene.frame_set(18)
bpy.ops.object.select_all(action="DESELECT")

# 4. 保存完整 Blender 工程文件
blend_path = os.path.join(base_dir, "christmas_aurora_scene.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print(f"Saved Blender project -> {blend_path}")
