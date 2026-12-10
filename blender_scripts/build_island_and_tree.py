"""
在正在运行的 Blender 5.3 实时窗口中构建：
1. 暗夜极光世界环境与戏剧化冷暖光影
2. 奇幻浮空雪景星岛 (积雪丘陵、倒锥浮空岩体、边缘垂挂冰凌、发光极光水晶簇)
3. 流光粒子极光圣诞树 (8层花瓣波浪松枝、层叠积雪冠、双螺旋极光金青灯带、72颗挂饰彩球与发光灯珠、树顶八角北极星与双星环、树下丝带礼盒与拐杖糖)
4. 北欧童话暖光小木屋、复古街灯与戴礼帽围巾的小雪人
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

random.seed(20261225)


# ==============================================================================
# 工具函数：兼容 Blender 5.x 的材质、集合与平滑着色
# ==============================================================================
def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block_col in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.lights, bpy.data.cameras):
        for block in list(block_col):
            if block.users == 0:
                block_col.remove(block)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_exclusively(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def smooth_mesh(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def set_bsdf_input(bsdf, candidate_names, value):
    for name in candidate_names:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = value
            return True
    return False


def make_material(
    name,
    base_color=(1.0, 1.0, 1.0, 1.0),
    roughness=0.5,
    metallic=0.0,
    emission_color=None,
    emission_strength=0.0,
    transmission=0.0,
    coat=0.0,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")

    if len(base_color) == 3:
        base_color = (*base_color, 1.0)
    set_bsdf_input(bsdf, ["Base Color"], base_color)
    set_bsdf_input(bsdf, ["Roughness"], roughness)
    set_bsdf_input(bsdf, ["Metallic"], metallic)

    if emission_color is not None and emission_strength > 0.0:
        if len(emission_color) == 3:
            emission_color = (*emission_color, 1.0)
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], emission_color)
        set_bsdf_input(bsdf, ["Emission Strength"], emission_strength)

    if transmission > 0.0:
        set_bsdf_input(bsdf, ["Transmission Weight", "Transmission"], transmission)
    if coat > 0.0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)

    return mat


def assign_material(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


# ==============================================================================
# 1. 场景环境与光影设置
# ==============================================================================
clear_scene()
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 240
scene.render.fps = 30

# 设置暗夜极光世界背景
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg_node = world.node_tree.nodes.get("Background")
if bg_node:
    bg_node.inputs[0].default_value = (0.012, 0.024, 0.065, 1.0)
    bg_node.inputs[1].default_value = 0.85

col_env = get_or_create_collection("00_Environment")
col_island = get_or_create_collection("01_FloatingSnowIsland")
col_tree = get_or_create_collection("02_AuroraChristmasTree")
col_cabin = get_or_create_collection("03_NordicCabinArea")

# 极光青主天光 + 星云紫轮廓光 + 圣诞树暖金点光
def add_light(name, ltype, loc, rot_deg, energy, color, size=4.0):
    ldata = bpy.data.lights.new(name=name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == "AREA" and hasattr(ldata, "size"):
        ldata.size = size
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = loc
    lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_exclusively(lobj, col_env)
    return lobj

add_light("Key_Aurora_Cyan", "AREA", (-6.0, -7.0, 12.0), (35, 0, -35), 450.0, (0.35, 0.95, 0.88), size=8.0)
add_light("Rim_Nebula_Violet", "AREA", (8.0, 7.0, 9.0), (50, 0, 140), 320.0, (0.68, 0.38, 1.0), size=7.0)
add_light("Tree_Warm_CoreLight", "POINT", (0.0, 0.0, 4.2), (0, 0, 0), 180.0, (1.0, 0.76, 0.36))
add_light("Star_Top_Beacon", "POINT", (0.0, 0.0, 7.6), (0, 0, 0), 220.0, (1.0, 0.88, 0.45))

# 预设核心材质库
mat_snow = make_material("Mat_Snow_Pure", (0.90, 0.95, 1.0), roughness=0.38, coat=0.35)
mat_rock = make_material("Mat_Island_Rock", (0.07, 0.09, 0.16), roughness=0.78, metallic=0.12)
mat_ice = make_material(
    "Mat_Aurora_Ice",
    (0.48, 0.88, 1.0),
    roughness=0.12,
    emission_color=(0.18, 0.78, 1.0),
    emission_strength=0.65,
    coat=0.8,
)
mat_crystal_cyan = make_material(
    "Mat_Crystal_Cyan",
    (0.15, 0.95, 0.85),
    roughness=0.10,
    metallic=0.1,
    emission_color=(0.10, 1.0, 0.82),
    emission_strength=3.2,
)
mat_crystal_violet = make_material(
    "Mat_Crystal_Violet",
    (0.68, 0.28, 1.0),
    roughness=0.12,
    metallic=0.1,
    emission_color=(0.65, 0.25, 1.0),
    emission_strength=2.8,
)
mat_pine = make_material("Mat_Pine_DeepEmerald", (0.025, 0.17, 0.125), roughness=0.52, coat=0.25)
mat_trunk = make_material("Mat_Tree_Trunk", (0.16, 0.085, 0.045), roughness=0.82)
mat_gold_glow = make_material(
    "Mat_Star_GoldGlow",
    (1.0, 0.84, 0.32),
    roughness=0.18,
    metallic=0.85,
    emission_color=(1.0, 0.78, 0.22),
    emission_strength=5.2,
)
mat_cyan_glow = make_material(
    "Mat_Ribbon_CyanGlow",
    (0.18, 0.98, 0.90),
    roughness=0.15,
    emission_color=(0.12, 0.96, 0.88),
    emission_strength=4.2,
)
mat_warm_bulb = make_material(
    "Mat_Bulb_WarmGold",
    (1.0, 0.82, 0.35),
    roughness=0.15,
    emission_color=(1.0, 0.72, 0.20),
    emission_strength=4.5,
)
mat_pink_bulb = make_material(
    "Mat_Bulb_NebulaPink",
    (1.0, 0.36, 0.78),
    roughness=0.15,
    emission_color=(1.0, 0.28, 0.72),
    emission_strength=3.8,
)
mat_orn_red = make_material("Mat_Ornament_Ruby", (0.82, 0.05, 0.10), roughness=0.14, metallic=0.78, coat=0.6)
mat_orn_gold = make_material("Mat_Ornament_Gold", (0.96, 0.74, 0.22), roughness=0.16, metallic=0.92, coat=0.5)
mat_orn_blue = make_material("Mat_Ornament_Sapphire", (0.10, 0.42, 0.95), roughness=0.14, metallic=0.75, coat=0.6)


# ==============================================================================
# 2. 构建奇幻浮空雪景星岛 (Floating Snow Island)
# ==============================================================================
def build_floating_island():
    # 2.1 厚实的起伏雪冠顶面
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        r_xy = math.hypot(x, y)
        angle = math.atan2(y, x)
        # 边缘自然花瓣起伏
        rim_wave = 1.0 + 0.06 * math.sin(angle * 5.0) + 0.04 * math.cos(angle * 8.0 + 1.1)
        nx = x * 7.4 * rim_wave
        ny = y * 7.4 * rim_wave
        if z >= 0.0:
            # 上表面柔和雪丘起伏，中心略微隆起托起圣诞树
            hill = 0.42 * math.exp(-(nx * nx + ny * ny) / 14.0) + 0.12 * math.sin(nx * 0.55) * math.cos(ny * 0.55)
            nz = z * 0.62 + hill
        else:
            # 雪层下缘饱满收边
            nz = z * 0.52
        v.co = Vector((nx, ny, nz))

    mesh_snow = bpy.data.meshes.new("Island_SnowCap_Mesh")
    bm.to_mesh(mesh_snow)
    bm.free()
    obj_snow = bpy.data.objects.new("Island_SnowCap", mesh_snow)
    obj_snow.location = (0, 0, 0)
    assign_material(obj_snow, mat_snow)
    smooth_mesh(obj_snow)
    link_exclusively(obj_snow, col_island)

    # 2.2 倒锥形奇幻浮空岩体底座 (带切面感)
    bm = bmesh.new()
    rings = 10
    segs = 28
    ring_verts = []
    for i in range(rings):
        t = i / (rings - 1)  # 0 (top) -> 1 (bottom tip)
        z = -0.15 - (t ** 1.15) * 5.1
        base_r = 7.05 * ((1.0 - t) ** 0.78)
        row = []
        for j in range(segs):
            ang = (2.0 * math.pi * j) / segs + i * 0.08
            facet = 1.0 + 0.08 * math.sin(ang * 6.0 + t * 5.0) + 0.05 * math.cos(ang * 9.0 - t * 3.0)
            r = max(0.06, base_r * facet)
            row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        ring_verts.append(row)

    for i in range(rings - 1):
        for j in range(segs):
            jn = (j + 1) % segs
            bm.faces.new((ring_verts[i][j], ring_verts[i][jn], ring_verts[i + 1][jn], ring_verts[i + 1][j]))

    # 封顶和封底尖端
    top_center = bm.verts.new((0, 0, -0.15))
    bot_center = bm.verts.new((0, 0, -5.55))
    for j in range(segs):
        jn = (j + 1) % segs
        bm.faces.new((ring_verts[0][jn], ring_verts[0][j], top_center))
        bm.faces.new((ring_verts[-1][j], ring_verts[-1][jn], bot_center))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_rock = bpy.data.meshes.new("Island_FloatingRock_Mesh")
    bm.to_mesh(mesh_rock)
    bm.free()
    obj_rock = bpy.data.objects.new("Island_FloatingRock", mesh_rock)
    assign_material(obj_rock, mat_rock)
    # 岩石保留硬朗低多边形晶面质感 (不 smooth)
    link_exclusively(obj_rock, col_island)

    # 2.3 浮空岛底部发光极光能量核心水晶 + 边缘垂挂冰凌
    bm_ice = bmesh.new()
    for k in range(36):
        ang = (2.0 * math.pi * k) / 36.0 + random.uniform(-0.04, 0.04)
        rim_wave = 1.0 + 0.06 * math.sin(ang * 5.0) + 0.04 * math.cos(ang * 8.0 + 1.1)
        rr = 7.18 * rim_wave
        ix, iy = rr * math.cos(ang), rr * math.sin(ang)
        ilen = random.uniform(0.65, 1.85)
        irad = random.uniform(0.09, 0.18)
        m_cone = bmesh.ops.create_cone(
            bm_ice,
            cap_ends=True,
            cap_tris=True,
            segments=7,
            radius1=irad,
            radius2=0.01,
            depth=ilen,
        )
        for v in m_cone["verts"]:
            # Cone 默认上大下小还是上小下大？radius1 在 -depth/2，翻转使其尖端朝下
            v.co.z = -v.co.z
            v.co += Vector((ix, iy, -0.18 - ilen * 0.42))
    mesh_icicles = bpy.data.meshes.new("Island_Icicles_Mesh")
    bm_ice.to_mesh(mesh_icicles)
    bm_ice.free()
    obj_icicles = bpy.data.objects.new("Island_Icicles", mesh_icicles)
    assign_material(obj_icicles, mat_ice)
    smooth_mesh(obj_icicles)
    link_exclusively(obj_icicles, col_island)

    # 2.4 岛面边缘 6 簇发光极光冰晶簇
    cluster_spots = [
        (-5.2, -2.6, 0.12, mat_crystal_cyan),
        (-4.5, 3.8, 0.12, mat_crystal_violet),
        (4.8, 3.6, 0.12, mat_crystal_cyan),
        (1.6, 5.6, 0.10, mat_crystal_violet),
        (-1.8, -5.5, 0.10, mat_crystal_cyan),
        (0.0, -5.45, -5.2, mat_crystal_cyan),  # 岛底悬浮大核心晶簇
    ]
    for idx, (cx, cy, cz, cmat) in enumerate(cluster_spots):
        bm_c = bmesh.new()
        shard_count = 6 if cz > -1.0 else 9
        for s in range(shard_count):
            h = random.uniform(0.65, 1.45) if cz > -1.0 else random.uniform(1.0, 1.9)
            rad = h * 0.19
            # 六棱柱 + 尖顶水晶
            segs_c = 6
            bot_ring = [bm_c.verts.new((rad * math.cos(2 * math.pi * g / segs_c), rad * math.sin(2 * math.pi * g / segs_c), 0.0)) for g in range(segs_c)]
            mid_ring = [bm_c.verts.new((rad * 0.82 * math.cos(2 * math.pi * g / segs_c), rad * 0.82 * math.sin(2 * math.pi * g / segs_c), h * 0.72)) for g in range(segs_c)]
            tip_v = bm_c.verts.new((0, 0, h))
            bot_v = bm_c.verts.new((0, 0, -0.1))
            new_verts = bot_ring + mid_ring + [tip_v, bot_v]
            for g in range(segs_c):
                gn = (g + 1) % segs_c
                bm_c.faces.new((bot_ring[g], bot_ring[gn], mid_ring[gn], mid_ring[g]))
                bm_c.faces.new((mid_ring[g], mid_ring[gn], tip_v))
                bm_c.faces.new((bot_ring[gn], bot_ring[g], bot_v))

            tilt_x = random.uniform(-0.48, 0.48)
            tilt_y = random.uniform(-0.48, 0.48)
            if cz < -1.0:
                tilt_x += math.pi  # 岛底晶簇朝下生长
            rot = Euler((tilt_x, tilt_y, random.uniform(0, math.pi * 2)), "XYZ").to_matrix()
            offset = Vector((random.uniform(-0.22, 0.22), random.uniform(-0.22, 0.22), 0.0))
            for v in new_verts:
                v.co = rot @ v.co + offset

        bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
        m_c = bpy.data.meshes.new(f"Aurora_Crystals_{idx}_Mesh")
        bm_c.to_mesh(m_c)
        bm_c.free()
        o_c = bpy.data.objects.new(f"Aurora_Crystals_{idx}", m_c)
        o_c.location = (cx, cy, cz)
        assign_material(o_c, cmat)
        link_exclusively(o_c, col_island)


# ==============================================================================
# 3. 构建流光粒子极光圣诞树 (Aurora Christmas Tree)
# ==============================================================================
def create_scalloped_tier(name, z_base, height, r_bottom, r_top, lobes, material, thickness=0.22, snow_cap=False):
    """用数学曲面生成自然波浪花瓣垂枝松冠"""
    bm = bmesh.new()
    u_segs = 64
    v_segs = 10
    grid = []
    for iv in range(v_segs + 1):
        tv = iv / v_segs  # 0 = top, 1 = bottom skirt
        # 外扩弧线（微凹自然松枝垂感）
        r_base = r_top + (r_bottom - r_top) * (tv ** 0.88)
        row = []
        for iu in range(u_segs):
            ang = (2.0 * math.pi * iu) / u_segs
            lobe_wave = math.cos(lobes * ang)
            # 越靠近下摆，花瓣裙边起伏越明显，枝尖略微上翘与垂坠交替
            r = r_base * (1.0 + 0.14 * (tv ** 1.2) * lobe_wave)
            z = z_base + height * (1.0 - tv) + 0.08 * (tv ** 1.4) * lobe_wave
            if snow_cap:
                z += 0.045
                r *= 1.015
            row.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        grid.append(row)

    # 内壁底封，赋予饱满体积感
    inner_ring = []
    for iu in range(u_segs):
        ang = (2.0 * math.pi * iu) / u_segs
        r_in = max(0.08, r_bottom * 0.42)
        inner_ring.append(bm.verts.new((r_in * math.cos(ang), r_in * math.sin(ang), z_base + thickness)))

    top_center = bm.verts.new((0.0, 0.0, z_base + height + (0.05 if snow_cap else 0.0)))
    bot_center = bm.verts.new((0.0, 0.0, z_base + thickness))

    for iu in range(u_segs):
        iun = (iu + 1) % u_segs
        bm.faces.new((top_center, grid[0][iu], grid[0][iun]))
        for iv in range(v_segs):
            bm.faces.new((grid[iv][iu], grid[iv + 1][iu], grid[iv + 1][iun], grid[iv][iun]))
        bm.faces.new((grid[-1][iu], inner_ring[iu], inner_ring[iun], grid[-1][iun]))
        bm.faces.new((inner_ring[iu], bot_center, inner_ring[iun]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    assign_material(obj, material)
    smooth_mesh(obj)
    link_exclusively(obj, col_tree)
    return obj


def build_aurora_christmas_tree():
    base_z = 0.42

    # 3.1 树干与根部积雪环
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.52, radius2=0.18, depth=2.2, location=(0, 0, base_z + 1.0))
    trunk = bpy.context.active_object
    trunk.name = "Tree_Trunk"
    assign_material(trunk, mat_trunk)
    smooth_mesh(trunk)
    link_exclusively(trunk, col_tree)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.72, minor_radius=0.28, major_segments=32, minor_segments=16, location=(0, 0, base_z + 0.05))
    snow_base = bpy.context.active_object
    snow_base.name = "Tree_BaseSnowDrift"
    snow_base.scale = (1.2, 1.2, 0.65)
    assign_material(snow_base, mat_snow)
    smooth_mesh(snow_base)
    link_exclusively(snow_base, col_tree)

    # 3.2 8 层波浪松冠 + 8 层边缘柔雪冠
    tiers = [
        # (z_offset, height, r_bottom, r_top, lobes)
        (0.65, 1.25, 2.55, 1.35, 11),
        (1.42, 1.18, 2.22, 1.15, 11),
        (2.15, 1.12, 1.90, 0.96, 10),
        (2.85, 1.05, 1.58, 0.78, 10),
        (3.50, 0.98, 1.28, 0.60, 9),
        (4.12, 0.90, 0.98, 0.44, 9),
        (4.70, 0.82, 0.70, 0.26, 8),
        (5.22, 0.78, 0.44, 0.04, 7),
    ]

    ornament_positions = []
    for idx, (zo, h, rb, rt, lobes) in enumerate(tiers):
        create_scalloped_tier(f"Tree_PineTier_{idx}", base_z + zo, h, rb, rt, lobes, mat_pine)
        # 在每层松枝下缘局部点缀雪冠层（稍薄、覆盖波峰上半部）
        create_scalloped_tier(f"Tree_SnowTier_{idx}", base_z + zo + h * 0.34, h * 0.67, rb * 0.74, rt * 0.98, lobes, mat_snow, thickness=0.06, snow_cap=True)

        # 记录每层花瓣尖端挂饰坐标
        for l_idx in range(lobes):
            if (idx + l_idx) % 2 == 0 or idx >= 5:
                ang = (2.0 * math.pi * l_idx) / lobes + idx * 0.21
                r_tip = rb * 1.08
                z_tip = base_z + zo + 0.04
                ornament_positions.append((r_tip * math.cos(ang), r_tip * math.sin(ang), z_tip, idx, l_idx))

    # 3.3 双螺旋极光能量流光丝带 (暖金 + 极光青)
    for r_idx, (phase_shift, rmat, bevel_r) in enumerate([(0.0, mat_gold_glow, 0.042), (math.pi, mat_cyan_glow, 0.036)]):
        curve_data = bpy.data.curves.new(f"Aurora_SpiralRibbon_{r_idx}_Curve", type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.bevel_depth = bevel_r
        curve_data.bevel_resolution = 4
        spline = curve_data.splines.new("NURBS")
        pts = 90
        spline.points.add(pts - 1)
        for p in range(pts):
            t = p / (pts - 1)
            z = base_z + 0.72 + t * 5.05
            rad = (1.0 - t) * 2.48 + 0.16 + 0.06 * math.sin(t * 25.0)
            ang = t * 4.5 * 2.0 * math.pi + phase_shift
            spline.points[p].co = (rad * math.cos(ang), rad * math.sin(ang), z, 1.0)
        spline.use_endpoint_u = True
        ribbon_obj = bpy.data.objects.new(f"Tree_SpiralRibbon_{r_idx}", curve_data)
        assign_material(ribbon_obj, rmat)
        # 转为网格以便 GLB 100% 完美导出
        link_exclusively(ribbon_obj, col_tree)
        bpy.context.view_layer.objects.active = ribbon_obj
        ribbon_obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        ribbon_obj.select_set(False)

    # 3.4 批量生成挂饰彩球与流光灯珠 (按材质合并网格，高性能且精致)
    orn_buckets = {
        "Ornaments_Ruby": (mat_orn_red, []),
        "Ornaments_Gold": (mat_orn_gold, []),
        "Ornaments_Sapphire": (mat_orn_blue, []),
        "Bulbs_WarmGold": (mat_warm_bulb, []),
        "Bulbs_AuroraCyan": (mat_cyan_glow, []),
        "Bulbs_NebulaPink": (mat_pink_bulb, []),
    }
    bucket_keys = list(orn_buckets.keys())
    for k_i, (ox, oy, oz, tier_i, lobe_i) in enumerate(ornament_positions):
        bkey = bucket_keys[k_i % len(bucket_keys)]
        rad = 0.105 - tier_i * 0.005 if "Ornaments" in bkey else 0.075 - tier_i * 0.003
        orn_buckets[bkey][1].append((ox, oy, oz - rad * 0.65, max(0.045, rad)))

    for bname, (bmat, items) in orn_buckets.items():
        if not items:
            continue
        bm_o = bmesh.new()
        for ox, oy, oz, orad in items:
            res = bmesh.ops.create_uvsphere(bm_o, u_segments=16, v_segments=12, radius=orad)
            for v in res["verts"]:
                v.co += Vector((ox, oy, oz))
        m_o = bpy.data.meshes.new(f"Tree_{bname}_Mesh")
        bm_o.to_mesh(m_o)
        bm_o.free()
        o_obj = bpy.data.objects.new(f"Tree_{bname}", m_o)
        assign_material(o_obj, bmat)
        smooth_mesh(o_obj)
        link_exclusively(o_obj, col_tree)

    # 3.5 树顶伯利恒八角北极星 (Tree_Top_PolarStar) + 双层可旋转星环
    star_z = base_z + 6.32
    bm_star = bmesh.new()
    pts_n = 16
    ring_v = []
    for i in range(pts_n):
        ang = (2.0 * math.pi * i) / pts_n
        if i % 4 == 0:
            rr = 0.58  # 4 主星芒
        elif i % 2 == 0:
            rr = 0.38  # 4 副星芒
        else:
            rr = 0.14  # 内凹谷
        # 竖直平面 (X-Z) 站立的八角星
        ring_v.append(bm_star.verts.new((rr * math.cos(ang), 0.0, rr * math.sin(ang))))
    front_c = bm_star.verts.new((0.0, -0.15, 0.0))
    back_c = bm_star.verts.new((0.0, 0.15, 0.0))
    for i in range(pts_n):
        inext = (i + 1) % pts_n
        bm_star.faces.new((ring_v[i], ring_v[inext], front_c))
        bm_star.faces.new((ring_v[inext], ring_v[i], back_c))
    bmesh.ops.recalc_face_normals(bm_star, faces=bm_star.faces)
    m_star = bpy.data.meshes.new("Tree_Top_PolarStar_Mesh")
    bm_star.to_mesh(m_star)
    bm_star.free()
    obj_star = bpy.data.objects.new("Tree_Top_PolarStar", m_star)
    obj_star.location = (0.0, 0.0, star_z)
    assign_material(obj_star, mat_gold_glow)
    link_exclusively(obj_star, col_tree)

    # 双层星轨光环 (独立对象方便网页实时旋转)
    for rname, maj_r, min_r, rot_d, rmat in [
        ("Tree_StarRing_Outer", 0.72, 0.022, (62, 18, 0), mat_cyan_glow),
        ("Tree_StarRing_Inner", 0.52, 0.018, (-48, -25, 30), mat_gold_glow),
    ]:
        bpy.ops.mesh.primitive_torus_add(major_radius=maj_r, minor_radius=min_r, major_segments=48, minor_segments=12, location=(0.0, 0.0, star_z))
        robj = bpy.context.active_object
        robj.name = rname
        robj.rotation_euler = tuple(math.radians(a) for a in rot_d)
        assign_material(robj, rmat)
        smooth_mesh(robj)
        link_exclusively(robj, col_tree)

    # 3.6 树下精美圣诞丝带礼盒群
    gift_specs = [
        ((-1.45, -1.25, 0.42), (0.56, 0.52, 0.46), 22, mat_orn_red, mat_orn_gold),
        ((-0.85, -1.75, 0.40), (0.42, 0.42, 0.52), -15, mat_orn_blue, mat_cyan_glow),
        ((1.35, -1.35, 0.41), (0.60, 0.48, 0.42), 38, mat_pine, mat_orn_gold),
        ((0.75, -1.85, 0.39), (0.38, 0.38, 0.36), -28, mat_crystal_violet, mat_orn_gold),
        ((-1.85, 0.65, 0.40), (0.50, 0.50, 0.48), 50, mat_orn_gold, mat_orn_red),
        ((1.75, 0.95, 0.40), (0.48, 0.54, 0.44), -42, mat_orn_red, mat_cyan_glow),
        ((0.15, 1.90, 0.39), (0.54, 0.46, 0.42), 12, mat_orn_blue, mat_orn_gold),
    ]
    for g_idx, ((gx, gy, gz), (sx, sy, sz), rot_z, box_mat, rib_mat) in enumerate(gift_specs):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(gx, gy, gz + sz * 0.5))
        box = bpy.context.active_object
        box.name = f"Gift_Box_{g_idx}"
        box.scale = (sx, sy, sz)
        box.rotation_euler = (0, 0, math.radians(rot_z))
        bpy.ops.object.modifier_add(type="BEVEL")
        box.modifiers["Bevel"].width = 0.04
        box.modifiers["Bevel"].segments = 2
        bpy.ops.object.modifier_apply(modifier="Bevel")
        assign_material(box, box_mat)
        smooth_mesh(box)
        link_exclusively(box, col_tree)

        # 十字丝带 + 顶部蝴蝶结环
        bm_r = bmesh.new()
        r1 = bmesh.ops.create_cube(bm_r, size=1.0)
        for v in r1["verts"]:
            v.co.x *= sx * 1.03
            v.co.y *= 0.08
            v.co.z *= sz * 1.03
        r2 = bmesh.ops.create_cube(bm_r, size=1.0)
        for v in r2["verts"]:
            v.co.x *= 0.08
            v.co.y *= sy * 1.03
            v.co.z *= sz * 1.03
        for loop_ang in (-0.45, 0.45):
            b_s = bmesh.ops.create_uvsphere(bm_r, u_segments=12, v_segments=8, radius=0.09)
            for v in b_s["verts"]:
                v.co.x *= 1.5
                v.co.y *= 0.7
                v.co = Euler((0, loop_ang, 0.3), "XYZ").to_matrix() @ v.co + Vector((loop_ang * 0.18, 0, sz * 0.54))
        m_rib = bpy.data.meshes.new(f"Gift_Ribbon_{g_idx}_Mesh")
        bm_r.to_mesh(m_rib)
        bm_r.free()
        o_rib = bpy.data.objects.new(f"Gift_Ribbon_{g_idx}", m_rib)
        o_rib.location = (gx, gy, gz + sz * 0.5)
        o_rib.rotation_euler = (0, 0, math.radians(rot_z))
        assign_material(o_rib, rib_mat)
        smooth_mesh(o_rib)
        link_exclusively(o_rib, col_tree)


# ==============================================================================
# 4. 北欧童话暖光小木屋、复古街灯与小雪人
# ==============================================================================
def build_nordic_cabin_and_snowman():
    cabin_center = Vector((3.55, 2.35, 0.32))
    cabin_yaw = math.radians(-135.0)  # 面向岛中央与镜头方向

    mat_cabin_wood = make_material("Mat_Cabin_Wood", (0.20, 0.10, 0.05), roughness=0.72)
    mat_window_warm = make_material(
        "Mat_Cabin_WarmWindow",
        (1.0, 0.78, 0.32),
        roughness=0.12,
        emission_color=(1.0, 0.66, 0.18),
        emission_strength=5.5,
    )
    mat_iron = make_material("Mat_Dark_Iron", (0.08, 0.09, 0.11), roughness=0.42, metallic=0.82)
    mat_carrot = make_material("Mat_Carrot_Orange", (0.95, 0.36, 0.06), roughness=0.45)

    # 创建一个父级 Empty 方便整体朝向摆放
    cabin_root = bpy.data.objects.new("Nordic_Cabin_Group", None)
    cabin_root.location = cabin_center
    cabin_root.rotation_euler = (0, 0, cabin_yaw)
    link_exclusively(cabin_root, col_cabin)

    def parent_local(obj, loc, rot=(0, 0, 0), scl=(1, 1, 1)):
        obj.parent = cabin_root
        obj.location = loc
        obj.rotation_euler = rot
        obj.scale = scl
        link_exclusively(obj, col_cabin)

    # 木屋主体墙面
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    walls = bpy.context.active_object
    walls.name = "Cabin_Walls"
    walls.scale = (1.75, 1.45, 1.25)
    bpy.ops.object.transform_apply(scale=True)
    assign_material(walls, mat_cabin_wood)
    parent_local(walls, (0, 0, 0.62))

    # 人字形厚积雪屋顶 (三棱柱造型 + 圆角平滑)
    bm_roof = bmesh.new()
    rw, rd, rh = 1.18, 0.96, 0.95
    v_f1 = bm_roof.verts.new((-rw, -rd, 0.0))
    v_f2 = bm_roof.verts.new((rw, -rd, 0.0))
    v_f3 = bm_roof.verts.new((0.0, -rd, rh))
    v_b1 = bm_roof.verts.new((-rw, rd, 0.0))
    v_b2 = bm_roof.verts.new((rw, rd, 0.0))
    v_b3 = bm_roof.verts.new((0.0, rd, rh))
    bm_roof.faces.new((v_f1, v_f2, v_f3))
    bm_roof.faces.new((v_b2, v_b1, v_b3))
    bm_roof.faces.new((v_f2, v_b2, v_b3, v_f3))
    bm_roof.faces.new((v_b1, v_f1, v_f3, v_b3))
    bm_roof.faces.new((v_f1, v_b1, v_b2, v_f2))
    bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)
    m_roof = bpy.data.meshes.new("Cabin_SnowRoof_Mesh")
    bm_roof.to_mesh(m_roof)
    bm_roof.free()
    roof = bpy.data.objects.new("Cabin_SnowRoof", m_roof)
    bpy.context.scene.collection.objects.link(roof)
    bpy.context.view_layer.objects.active = roof
    bpy.ops.object.modifier_add(type="BEVEL")
    roof.modifiers["Bevel"].width = 0.09
    roof.modifiers["Bevel"].segments = 3
    bpy.ops.object.modifier_apply(modifier="Bevel")
    assign_material(roof, mat_snow)
    smooth_mesh(roof)
    parent_local(roof, (0, 0, 1.20))

    # 烟囱 + 漂浮小雪烟团
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    chimney = bpy.context.active_object
    chimney.name = "Cabin_Chimney"
    assign_material(chimney, mat_rock)
    parent_local(chimney, (0.48, 0.32, 1.85), scl=(0.28, 0.28, 0.72))

    # 发光温暖窗户 (正面与侧面)
    for w_idx, (wloc, wscl) in enumerate([
        ((-0.46, -0.735, 0.70), (0.36, 0.04, 0.38)),
        ((0.46, -0.735, 0.70), (0.36, 0.04, 0.38)),
        ((-0.885, 0.0, 0.70), (0.04, 0.42, 0.38)),
        ((0.885, 0.0, 0.70), (0.04, 0.42, 0.38)),
    ]):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        win = bpy.context.active_object
        win.name = f"Cabin_WarmWindow_{w_idx}"
        assign_material(win, mat_window_warm)
        parent_local(win, wloc, scl=wscl)

    # 木门与迷你圣诞花环
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    door = bpy.context.active_object
    door.name = "Cabin_Door"
    assign_material(door, mat_trunk)
    parent_local(door, (0.0, -0.735, 0.44), scl=(0.38, 0.05, 0.76))

    bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.035, major_segments=20, minor_segments=10)
    wreath = bpy.context.active_object
    wreath.name = "Cabin_DoorWreath"
    assign_material(wreath, mat_pine)
    smooth_mesh(wreath)
    parent_local(wreath, (0.0, -0.77, 0.58), rot=(math.radians(90), 0, 0))

    # 复古暖光街灯 (位于木屋门前小径旁)
    lamp_pos = Vector((2.25, 0.95, 0.38))
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.045, depth=1.95, location=(lamp_pos.x, lamp_pos.y, lamp_pos.z + 0.95))
    post = bpy.context.active_object
    post.name = "Lantern_Post"
    assign_material(post, mat_iron)
    smooth_mesh(post)
    link_exclusively(post, col_cabin)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.17, location=(lamp_pos.x, lamp_pos.y, lamp_pos.z + 1.98))
    lantern_bulb = bpy.context.active_object
    lantern_bulb.name = "Lantern_WarmGlobe"
    assign_material(lantern_bulb, mat_window_warm)
    smooth_mesh(lantern_bulb)
    link_exclusively(lantern_bulb, col_cabin)

    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.25, radius2=0.03, depth=0.18, location=(lamp_pos.x, lamp_pos.y, lamp_pos.z + 2.16))
    lantern_hat = bpy.context.active_object
    lantern_hat.name = "Lantern_Cap"
    assign_material(lantern_hat, mat_iron)
    smooth_mesh(lantern_hat)
    link_exclusively(lantern_hat, col_cabin)

    # 憨萌戴礼帽围巾小雪人 (位于左前方雪坡)
    sm_pos = Vector((-2.95, -2.05, 0.36))
    sm_yaw = math.radians(32.0)
    for s_idx, (sz_off, srad) in enumerate([(0.34, 0.42), (0.88, 0.31), (1.32, 0.22)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=srad, location=(sm_pos.x, sm_pos.y, sm_pos.z + sz_off))
        sb = bpy.context.active_object
        sb.name = f"Snowman_Body_{s_idx}"
        sb.scale = (1.0, 1.0, 0.92)
        assign_material(sb, mat_snow)
        smooth_mesh(sb)
        link_exclusively(sb, col_cabin)

    # 红围巾 + 胡萝卜鼻 + 黑礼帽
    bpy.ops.mesh.primitive_torus_add(major_radius=0.20, minor_radius=0.055, location=(sm_pos.x, sm_pos.y, sm_pos.z + 1.14))
    scarf = bpy.context.active_object
    scarf.name = "Snowman_Scarf"
    assign_material(scarf, mat_orn_red)
    smooth_mesh(scarf)
    link_exclusively(scarf, col_cabin)

    dir_x, dir_y = math.sin(sm_yaw), -math.cos(sm_yaw)
    bpy.ops.mesh.primitive_cone_add(
        vertices=12,
        radius1=0.045,
        radius2=0.005,
        depth=0.22,
        location=(sm_pos.x + dir_x * 0.26, sm_pos.y + dir_y * 0.26, sm_pos.z + 1.33),
    )
    nose = bpy.context.active_object
    nose.name = "Snowman_CarrotNose"
    nose.rotation_euler = (math.radians(90), 0, sm_yaw)
    assign_material(nose, mat_carrot)
    smooth_mesh(nose)
    link_exclusively(nose, col_cabin)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.24, depth=0.04, location=(sm_pos.x, sm_pos.y, sm_pos.z + 1.52))
    hat_brim = bpy.context.active_object
    hat_brim.name = "Snowman_HatBrim"
    assign_material(hat_brim, mat_iron)
    smooth_mesh(hat_brim)
    link_exclusively(hat_brim, col_cabin)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.16, depth=0.26, location=(sm_pos.x, sm_pos.y, sm_pos.z + 1.66))
    hat_top = bpy.context.active_object
    hat_top.name = "Snowman_HatTop"
    assign_material(hat_top, mat_iron)
    smooth_mesh(hat_top)
    link_exclusively(hat_top, col_cabin)


build_floating_island()
build_aurora_christmas_tree()
build_nordic_cabin_and_snowman()

# 设置摄像机与 3D 视口最佳观赏角度
cam_data = bpy.data.cameras.new("Aurora_MainCam")
cam_data.lens = 36.0
cam_obj = bpy.data.objects.new("Aurora_MainCam", cam_data)
cam_obj.location = (0.0, -14.8, 5.8)
cam_obj.rotation_euler = (math.radians(72.5), 0.0, 0.0)
link_exclusively(cam_obj, col_env)
scene.camera = cam_obj

for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == "VIEW_3D":
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.shading.type = "MATERIAL"
                    space.region_3d.view_perspective = "CAMERA"

print("SUCCESS: Built Floating Snow Island, Aurora Christmas Tree, and Nordic Cabin!")
