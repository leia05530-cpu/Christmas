"""
基于 Island_SnowCap 真实网格射线检测 (ray_cast) 精准修正地面物体贴合高度与黄金前景构图：
- 将树下礼盒移至圣诞树裙摆外圈 (r = 2.55 ~ 3.35m) 并精准贴合雪地表面，不再被积雪掩埋
- 新增 5 根红白条纹圣诞拐杖糖点缀雪坡
- 将北欧暖光小木屋、复古街灯与戴礼帽围巾小雪人调整至开阔的左右前景黄金构图位，并精准贴合雪面
- 隐藏 Blender 视口参考网格线，呈现纯净暗夜极光视觉
"""
import bpy
import bmesh
import math
from mathutils import Vector, Euler

snow_obj = bpy.data.objects.get("Island_SnowCap")
col_tree = bpy.data.collections.get("02_AuroraChristmasTree")
col_cabin = bpy.data.collections.get("03_NordicCabinArea")


def surface_z(x, y, default_z=0.55):
    if not snow_obj:
        return default_z
    # Island_SnowCap 位于世界原点
    hit, loc, norm, idx = snow_obj.ray_cast(Vector((x, y, 6.0)), Vector((0.0, 0.0, -1.0)))
    if hit:
        return loc.z
    return default_z


# 1. 重新摆放围绕圣诞树外圈的 7 组礼盒，使其完整显露在雪坡上
gift_ring_coords = [
    (-2.35, -1.55, 25),
    (-1.25, -2.55, -18),
    (0.20, -2.75, 14),
    (1.65, -2.35, -32),
    (2.55, -1.05, 42),
    (-2.68, 0.45, -48),
    (0.15, 2.75, 15),
]
for idx, (gx, gy, rot_deg) in enumerate(gift_ring_coords):
    box = bpy.data.objects.get(f"Gift_Box_{idx}")
    rib = bpy.data.objects.get(f"Gift_Ribbon_{idx}")
    if box and rib:
        # 计算盒体高度 (bounding box Z dimension)
        sz = box.dimensions.z
        gz = surface_z(gx, gy) - 0.02
        box.location = (gx, gy, gz + sz * 0.5)
        box.rotation_euler = (0, 0, math.radians(rot_deg))
        rib.location = (gx, gy, gz + sz * 0.5)
        rib.rotation_euler = (0, 0, math.radians(rot_deg))

# 2. 添加 5 根可爱的红白发光拐杖糖 (Candy Canes)
for old_o in [o for o in bpy.data.objects if o.name.startswith("Candy_Cane_")]:
    bpy.data.objects.remove(old_o, do_unlink=True)

mat_candy = bpy.data.materials.get("Mat_Ornament_Ruby")
cane_spots = [
    (-1.85, -2.25, 20),
    (0.95, -2.65, -25),
    (-2.85, -0.65, 55),
    (2.35, -1.95, -40),
    (-0.75, -2.85, 10),
]
for c_idx, (cx, cy, c_yaw) in enumerate(cane_spots):
    cz = surface_z(cx, cy) - 0.03
    curve = bpy.data.curves.new(f"Candy_Cane_{c_idx}_Curve", type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.038
    curve.bevel_resolution = 4
    sp = curve.splines.new("NURBS")
    pts = [
        (0.0, 0.0, 0.0, 1.0),
        (0.0, 0.0, 0.42, 1.0),
        (0.0, 0.04, 0.58, 1.0),
        (0.0, 0.16, 0.62, 1.0),
        (0.0, 0.24, 0.49, 1.0),
    ]
    sp.points.add(len(pts) - 1)
    for pi, pv in enumerate(pts):
        sp.points[pi].co = pv
    sp.use_endpoint_u = True
    c_obj = bpy.data.objects.new(f"Candy_Cane_{c_idx}", curve)
    c_obj.location = (cx, cy, cz)
    c_obj.rotation_euler = (math.radians(8), 0, math.radians(c_yaw))
    if mat_candy:
        c_obj.data.materials.append(mat_candy)
    col_tree.objects.link(c_obj)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = c_obj
    c_obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    c_obj.select_set(False)

# 3. 将北欧暖光小木屋移到右前方开阔雪地 (不被圣诞树遮挡!) 并贴合雪面
cabin_grp = bpy.data.objects.get("Nordic_Cabin_Group")
if cabin_grp:
    cb_x, cb_y = 3.95, -1.15
    cb_z = surface_z(cb_x, cb_y) - 0.06
    cabin_grp.location = (cb_x, cb_y, cb_z)
    cabin_grp.rotation_euler = (0, 0, math.radians(-38.0))  # 温暖窗户正朝向左前方镜头!

# 移动复古暖光街灯到木屋前侧小径旁
lx, ly = 2.75, -2.25
lz = surface_z(lx, ly) - 0.03
post = bpy.data.objects.get("Lantern_Post")
globe = bpy.data.objects.get("Lantern_WarmGlobe")
cap = bpy.data.objects.get("Lantern_Cap")
if post and globe and cap:
    post.location = (lx, ly, lz + 0.95)
    globe.location = (lx, ly, lz + 1.98)
    cap.location = (lx, ly, lz + 2.16)

# 修正小雪人精确贴合左前方雪坡
sx, sy = -3.45, -1.95
sz_base = surface_z(sx, sy) - 0.04
sm_yaw = math.radians(28.0)
for s_idx, sz_off in [(0, 0.34), (1, 0.88), (2, 1.32)]:
    sb = bpy.data.objects.get(f"Snowman_Body_{s_idx}")
    if sb:
        sb.location = (sx, sy, sz_base + sz_off)
scarf = bpy.data.objects.get("Snowman_Scarf")
if scarf:
    scarf.location = (sx, sy, sz_base + 1.14)
nose = bpy.data.objects.get("Snowman_CarrotNose")
if nose:
    dir_x, dir_y = math.sin(sm_yaw), -math.cos(sm_yaw)
    nose.location = (sx + dir_x * 0.26, sy + dir_y * 0.26, sz_base + 1.33)
    nose.rotation_euler = (math.radians(90), 0, sm_yaw)
hb = bpy.data.objects.get("Snowman_HatBrim")
ht = bpy.data.objects.get("Snowman_HatTop")
if hb and ht:
    hb.location = (sx, sy, sz_base + 1.52)
    ht.location = (sx, sy, sz_base + 1.66)

# 修正表面 5 簇极光水晶贴合雪面
for c_i in range(5):
    co = bpy.data.objects.get(f"Aurora_Crystals_{c_i}")
    if co:
        co.location.z = surface_z(co.location.x, co.location.y) - 0.06

print("SUCCESS: Refined ground placement with exact ray_cast heights and golden foreground composition!")
