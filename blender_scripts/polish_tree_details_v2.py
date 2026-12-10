"""
点睛微调 22m 奢华圣诞巨树的光学清晰度与纯白尖头木栅栏醒目度：
1. 调优 "Merry Christmas" 3D 金字与宽金丝带、底部金蝴蝶结的自发光强度，使每一个烫金字母笔画与丝绒折痕在 Bloom 下清晰锐利不过曝
2. 加高加宽树底纯白尖头木栅栏圈 (半径 6.2m，高 2.05m，板宽 0.34m) 并摆好金/红花盆松果花篮，使其在广场视野中洁白挺拔、一眼可见!
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Euler

# 1. 精细调校金色材质自发光，消除局部泛白过曝，凸显黄金金属质感与字母清晰边缘
mat_tweaks = {
    "Mat_GrandTree_MerrySign": 1.45,
    "Mat_GrandTree_GlitterRibbon": 0.95,
    "Mat_GrandTree_GoldFoil": 0.65,
    "Mat_GrandTree_StarTopper": 2.6,
    "Mat_GrandTree_WarmFairyLight": 3.2,
}
for mname, strength in mat_tweaks.items():
    m = bpy.data.materials.get(mname)
    if m and m.use_nodes:
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf and "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = strength

# 稍微放大 "Merry Christmas" 挂牌并微移出松枝表面使其字迹 100% 无遮挡锐利呈现
sign_obj = bpy.data.objects.get("GrandTree_MerryChristmasSign")
if sign_obj:
    sign_obj.location = (0.0, -2.75, 14.85)
    sign_obj.scale = (1.18, 1.18, 1.18)

red_bow = bpy.data.objects.get("GrandTree_TopRedBow")
if red_bow:
    red_bow.location = (0.0, -1.95, 17.35)
    red_bow.scale = (1.15, 1.15, 1.15)

# 2. 重建更挺拔醒目的树底纯白尖头木栅栏圈 (FENCE_R = 6.20m, 高 2.05m)
col_tree = bpy.data.collections.get("02_AuroraChristmasTree")
old_fence = bpy.data.objects.get("GrandTree_WhitePicketFence")
if old_fence:
    bpy.data.objects.remove(old_fence, do_unlink=True)

mat_fence = bpy.data.materials.get("Mat_GrandTree_WhiteFence")
BASE_Z = 0.45
FENCE_R = 6.20
n_pickets = 52
bm_f = bmesh.new()

for pi in range(n_pickets):
    ang = -math.pi * 0.5 + (2.0 * math.pi * pi) / n_pickets
    px, py = FENCE_R * math.cos(ang), FENCE_R * math.sin(ang)
    rot_p = Euler((0, 0, ang + math.pi * 0.5), "XYZ").to_matrix()
    bd = bmesh.ops.create_cube(bm_f, size=1.0)
    for v in bd["verts"]:
        v.co = rot_p @ Vector((v.co.x * 0.34, v.co.y * 0.08, v.co.z * 1.75 + 0.88)) + Vector((px, py, BASE_Z))
    tip = bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=4, radius1=0.24, radius2=0.01, depth=0.34)
    for v in tip["verts"]:
        v.co = rot_p @ (Euler((0, 0, math.radians(45)), "XYZ").to_matrix() @ Vector((v.co.x, v.co.y * 0.34, v.co.z + 1.92))) + Vector((px, py, BASE_Z))

for rail_z in (BASE_Z + 0.52, BASE_Z + 1.38):
    for si in range(n_pickets):
        a1 = (2 * math.pi * si) / n_pickets
        a2 = (2 * math.pi * (si + 1)) / n_pickets
        mx, my = FENCE_R * 0.985 * math.cos((a1 + a2) * 0.5), FENCE_R * 0.985 * math.sin((a1 + a2) * 0.5)
        seg_l = 2 * FENCE_R * math.sin(math.pi / n_pickets)
        rl = bmesh.ops.create_cube(bm_f, size=1.0)
        for v in rl["verts"]:
            v.co = Euler((0, 0, (a1 + a2) * 0.5 + math.pi * 0.5), "XYZ").to_matrix() @ Vector((v.co.x * seg_l, v.co.y * 0.07, v.co.z * 0.14)) + Vector((mx, my, rail_z))

bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
mf = bpy.data.meshes.new("GrandTree_WhitePicketFence_Mesh")
bm_f.to_mesh(mf)
bm_f.free()
of = bpy.data.objects.new("GrandTree_WhitePicketFence", mf)
of.data.materials.append(mat_fence)
col_tree.objects.link(of)

# 将金盆/红盆松果花篮同步移至纯白栅栏正前方两侧并放大至协调尺寸
for idx_p, sx_p in [(0, -2.35), (1, 2.35)]:
    pot = bpy.data.objects.get(f"GrandTree_PlanterPot_{idx_p}")
    bq = bpy.data.objects.get(f"GrandTree_PlanterBouquet_{idx_p}")
    if pot and bq:
        pot.location = (sx_p, -FENCE_R + 5.8 - 0.55, 0.0)
        pot.scale = (1.35, 1.35, 1.35)
        bq.location = (sx_p, -FENCE_R + 5.8 - 0.55, 0.0)
        bq.scale = (1.35, 1.35, 1.35)

# 重新导出 island_scene.glb 并保存 .blend
base_dir = r"d:\antigravitywork\christmas-aurora-3d"
bpy.ops.object.select_all(action="DESELECT")
for cn in ("01_FloatingSnowIsland", "02_AuroraChristmasTree", "03_NordicCabinArea"):
    c = bpy.data.collections.get(cn)
    if c:
        for o in c.all_objects:
            if o.type in {"MESH", "EMPTY"}:
                o.select_set(True)

bpy.ops.export_scene.gltf(
    filepath=os.path.join(base_dir, "web", "assets", "island_scene.glb"),
    export_format="GLB",
    use_selection=True,
    export_yup=True,
    export_apply=True,
    export_materials="EXPORT",
)
bpy.ops.object.select_all(action="DESELECT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(base_dir, "christmas_aurora_scene.blend"))
print("POLISHED GRAND TREE FENCE AND SIGN CLARITY!")
