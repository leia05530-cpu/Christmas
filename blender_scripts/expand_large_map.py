"""
在正在运行的 Blender 5.3 实时窗口中将雪景岛屿扩建为直径 44 米 (半径 22m) 的广阔极光圣诞雪原大地图：
1. 重建 22m 半径高细分起伏雪原顶面 (中央平滑托起极光圣诞树，西侧下凹形成镜面结冰溜冰湖，外围柔和雪丘)
2. 扩建壮观的多棱浮空岛巨岩底座与 64 根环岛冰凌柱
3. 新增景观区域供玩家角色自由漫步探索：
   - 蜿蜒圆石步道网络 (连接中央圣树广场、东侧童话木屋村落、西侧极光冰湖、南侧迎宾大道)
   - 东侧童话暖光村落：主木屋 + 第二座温馨小木屋 + 温暖篝火火塘与原木坐凳 + 5 盏沿途复古暖光路灯
   - 西侧镜面极光溜冰湖 (Frozen Skating Pond) + 环湖发光水晶簇
   - 南侧迎宾雪人家族 (大中小三个可爱雪人) + 拐杖糖大道
   - 外圈环岛覆雪雪松林 (18 棵高低错落的北欧积雪松树，构成层次分明的林海边界)
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

random.seed(20261226)


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_exclusively(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def smooth_mesh(obj):
    if obj.type == "MESH" and obj.data:
        for p in obj.data.polygons:
            p.use_smooth = True


def set_bsdf_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return True
    return False


def make_mat(name, color, roughness=0.5, metallic=0.0, emit_color=None, emit_strength=0.0, coat=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if len(color) == 3:
        color = (*color, 1.0)
    set_bsdf_input(bsdf, ["Base Color"], color)
    set_bsdf_input(bsdf, ["Roughness"], roughness)
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    if emit_color is not None and emit_strength > 0:
        if len(emit_color) == 3:
            emit_color = (*emit_color, 1.0)
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], emit_color)
        set_bsdf_input(bsdf, ["Emission Strength"], emit_strength)
    if coat > 0:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], coat)
    return mat


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


col_island = get_or_create_collection("01_FloatingSnowIsland")
col_tree = get_or_create_collection("02_AuroraChristmasTree")
col_cabin = get_or_create_collection("03_NordicCabinArea")

# 清理旧的小岛屿与旧木屋区物体（保留 02_AuroraChristmasTree 的树体、彩球与礼盒）
for o in list(col_island.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for o in list(col_cabin.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# 材质获取与新增
mat_snow = make_mat("Mat_Snow_Pure", (0.90, 0.95, 1.0), roughness=0.38, coat=0.35)
mat_rock = make_mat("Mat_Island_Rock", (0.07, 0.09, 0.16), roughness=0.78, metallic=0.12)
mat_ice = make_mat("Mat_Aurora_Ice", (0.48, 0.88, 1.0), roughness=0.12, emit_color=(0.18, 0.78, 1.0), emit_strength=0.65, coat=0.8)
mat_pond_ice = make_mat("Mat_Skating_MirrorIce", (0.52, 0.88, 0.98), roughness=0.05, metallic=0.18, emit_color=(0.12, 0.62, 0.88), emit_strength=0.38, coat=0.95)
mat_stone_path = make_mat("Mat_Path_Stone", (0.26, 0.30, 0.38), roughness=0.65, metallic=0.08)
mat_crystal_cyan = make_mat("Mat_Crystal_Cyan", (0.15, 0.95, 0.85), roughness=0.10, emit_color=(0.10, 1.0, 0.82), emit_strength=3.2)
mat_crystal_violet = make_mat("Mat_Crystal_Violet", (0.68, 0.28, 1.0), roughness=0.12, emit_color=(0.65, 0.25, 1.0), emit_strength=2.8)
mat_pine = make_mat("Mat_Pine_DeepEmerald", (0.025, 0.17, 0.125), roughness=0.52, coat=0.25)
mat_trunk = make_mat("Mat_Tree_Trunk", (0.16, 0.085, 0.045), roughness=0.82)
mat_cabin_wood = make_mat("Mat_Cabin_Wood", (0.20, 0.10, 0.05), roughness=0.72)
mat_window_warm = make_mat("Mat_Cabin_WarmWindow", (1.0, 0.78, 0.32), roughness=0.12, emit_color=(1.0, 0.66, 0.18), emit_strength=5.5)
mat_fire_glow = make_mat("Mat_Campfire_Flame", (1.0, 0.48, 0.08), roughness=0.15, emit_color=(1.0, 0.45, 0.06), emit_strength=6.5)
mat_iron = make_mat("Mat_Dark_Iron", (0.08, 0.09, 0.11), roughness=0.42, metallic=0.82)
mat_orn_red = make_mat("Mat_Ornament_Ruby", (0.82, 0.05, 0.10), roughness=0.14, metallic=0.78, coat=0.6)
mat_carrot = make_mat("Mat_Carrot_Orange", (0.95, 0.36, 0.06), roughness=0.45)

ISLAND_RADIUS = 22.0
POND_CENTER = Vector((-9.2, 1.8))
POND_RADIUS = 4.6

# ==============================================================================
# 1. 构建半径 22m (直径 44m) 的广阔极光雪原浮空大岛
# ==============================================================================
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
for v in bm.verts:
    x, y, z = v.co.x, v.co.y, v.co.z
    angle = math.atan2(y, x)
    rim_wave = 1.0 + 0.055 * math.sin(angle * 6.0) + 0.035 * math.cos(angle * 9.0 + 0.8)
    nx = x * ISLAND_RADIUS * rim_wave
    ny = y * ISLAND_RADIUS * rim_wave
    r_dist = math.hypot(nx, ny)

    if z >= 0.0:
        # 中心树台平稳在 z ≈ 0.48m，外围带有开阔自然的缓坡起伏，边缘轻微隆起雪堤感
        center_mound = 0.16 * math.exp(-(r_dist * r_dist) / 22.0)
        rolling_hills = 0.26 * math.sin(nx * 0.21 + 0.4) * math.cos(ny * 0.19 - 0.3) * min(1.0, (r_dist / 8.0) ** 1.5)
        # 西侧冰湖盆地凹陷
        d_pond = math.hypot(nx - POND_CENTER.x, ny - POND_CENTER.y)
        pond_dip = -0.52 * math.exp(-((d_pond / (POND_RADIUS * 0.95)) ** 2.6))
        nz = z * 0.36 + 0.14 + center_mound + rolling_hills + pond_dip
    else:
        nz = z * 0.85
    v.co = Vector((nx, ny, nz))

mesh_snow = bpy.data.meshes.new("Island_SnowCap_Mesh")
bm.to_mesh(mesh_snow)
bm.free()
snow_obj = bpy.data.objects.new("Island_SnowCap", mesh_snow)
assign_mat(snow_obj, mat_snow)
smooth_mesh(snow_obj)
link_exclusively(snow_obj, col_island)
bpy.context.view_layer.update()


def surface_z(x, y, fallback=0.45):
    hit, loc, norm, idx = snow_obj.ray_cast(Vector((x, y, 12.0)), Vector((0.0, 0.0, -1.0)))
    if hit:
        return loc.z
    return fallback


# 1.2 壮观的倒锥形浮空岛岩体底座 (匹配 22m 半径)
bm_rock = bmesh.new()
rings, segs = 11, 36
ring_verts = []
for i in range(rings):
    t = i / (rings - 1)
    z = -0.25 - (t ** 1.18) * 11.5
    base_r = (ISLAND_RADIUS - 0.55) * ((1.0 - t) ** 0.76)
    row = []
    for j in range(segs):
        ang = (2.0 * math.pi * j) / segs + i * 0.06
        facet = 1.0 + 0.07 * math.sin(ang * 7.0 + t * 4.5) + 0.04 * math.cos(ang * 11.0 - t * 3.0)
        r = max(0.12, base_r * facet)
        row.append(bm_rock.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
    ring_verts.append(row)

for i in range(rings - 1):
    for j in range(segs):
        jn = (j + 1) % segs
        bm_rock.faces.new((ring_verts[i][j], ring_verts[i][jn], ring_verts[i + 1][jn], ring_verts[i + 1][j]))
top_c = bm_rock.verts.new((0, 0, -0.25))
bot_c = bm_rock.verts.new((0, 0, -12.2))
for j in range(segs):
    jn = (j + 1) % segs
    bm_rock.faces.new((ring_verts[0][jn], ring_verts[0][j], top_c))
    bm_rock.faces.new((ring_verts[-1][j], ring_verts[-1][jn], bot_c))
bmesh.ops.recalc_face_normals(bm_rock, faces=bm_rock.faces)
m_rock = bpy.data.meshes.new("Island_FloatingRock_Mesh")
bm_rock.to_mesh(m_rock)
bm_rock.free()
o_rock = bpy.data.objects.new("Island_FloatingRock", m_rock)
assign_mat(o_rock, mat_rock)
link_exclusively(o_rock, col_island)

# 1.3 环岛 60 根晶莹垂挂大冰凌
bm_ice = bmesh.new()
for k in range(60):
    ang = (2.0 * math.pi * k) / 60.0 + random.uniform(-0.03, 0.03)
    rim_wave = 1.0 + 0.055 * math.sin(ang * 6.0) + 0.035 * math.cos(ang * 9.0 + 0.8)
    rr = (ISLAND_RADIUS - 0.35) * rim_wave
    ix, iy = rr * math.cos(ang), rr * math.sin(ang)
    ilen = random.uniform(1.1, 2.9)
    irad = random.uniform(0.14, 0.28)
    mc = bmesh.ops.create_cone(bm_ice, cap_ends=True, cap_tris=True, segments=7, radius1=irad, radius2=0.015, depth=ilen)
    for v in mc["verts"]:
        v.co.z = -v.co.z
        v.co += Vector((ix, iy, -0.25 - ilen * 0.42))
m_ice = bpy.data.meshes.new("Island_Icicles_Mesh")
bm_ice.to_mesh(m_ice)
bm_ice.free()
o_ice = bpy.data.objects.new("Island_Icicles", m_ice)
assign_mat(o_ice, mat_ice)
smooth_mesh(o_ice)
link_exclusively(o_ice, col_island)

# ==============================================================================
# 2. 西侧镜面极光结冰溜冰湖 (Frozen Aurora Skating Pond) + 环岛极光水晶群
# ==============================================================================
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=POND_RADIUS * 0.92, depth=0.08, location=(POND_CENTER.x, POND_CENTER.y, 0.24))
pond_obj = bpy.context.active_object
pond_obj.name = "Frozen_Skating_Pond"
pond_obj.scale = (1.08, 0.92, 1.0)
bpy.ops.object.transform_apply(scale=True)
assign_mat(pond_obj, mat_pond_ice)
smooth_mesh(pond_obj)
link_exclusively(pond_obj, col_island)

# 10 簇发光极光冰晶簇点缀冰湖岸边与雪岛远端
crystal_spots = [
    (-13.6, 3.8, mat_crystal_cyan, 1.25),
    (-11.8, -2.2, mat_crystal_violet, 1.05),
    (-6.2, 5.8, mat_crystal_cyan, 1.15),
    (-14.5, -5.5, mat_crystal_cyan, 1.35),
    (13.5, 6.2, mat_crystal_violet, 1.30),
    (5.5, 13.8, mat_crystal_cyan, 1.20),
    (-4.8, 14.5, mat_crystal_violet, 1.25),
    (14.8, -6.8, mat_crystal_cyan, 1.30),
    (-8.5, -13.2, mat_crystal_violet, 1.15),
    (7.8, -13.5, mat_crystal_cyan, 1.10),
]
for idx, (cx, cy, cmat, scale_f) in enumerate(crystal_spots):
    bm_c = bmesh.new()
    for s in range(6):
        h = random.uniform(0.75, 1.65) * scale_f
        rad = h * 0.18
        segs_c = 6
        bot_r = [bm_c.verts.new((rad * math.cos(2 * math.pi * g / segs_c), rad * math.sin(2 * math.pi * g / segs_c), 0.0)) for g in range(segs_c)]
        mid_r = [bm_c.verts.new((rad * 0.82 * math.cos(2 * math.pi * g / segs_c), rad * 0.82 * math.sin(2 * math.pi * g / segs_c), h * 0.72)) for g in range(segs_c)]
        tip_v = bm_c.verts.new((0, 0, h))
        bot_v = bm_c.verts.new((0, 0, -0.15))
        nverts = bot_r + mid_r + [tip_v, bot_v]
        for g in range(segs_c):
            gn = (g + 1) % segs_c
            bm_c.faces.new((bot_r[g], bot_r[gn], mid_r[gn], mid_r[g]))
            bm_c.faces.new((mid_r[g], mid_r[gn], tip_v))
            bm_c.faces.new((bot_r[gn], bot_r[g], bot_v))
        rot = Euler((random.uniform(-0.45, 0.45), random.uniform(-0.45, 0.45), random.uniform(0, 6.28)), "XYZ").to_matrix()
        off = Vector((random.uniform(-0.28, 0.28), random.uniform(-0.28, 0.28), 0.0))
        for v in nverts:
            v.co = rot @ v.co + off
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    mc = bpy.data.meshes.new(f"Aurora_Crystals_{idx}_Mesh")
    bm_c.to_mesh(mc)
    bm_c.free()
    oc = bpy.data.objects.new(f"Aurora_Crystals_{idx}", mc)
    oc.location = (cx, cy, surface_z(cx, cy) - 0.06)
    assign_mat(oc, cmat)
    link_exclusively(oc, col_island)

# ==============================================================================
# 3. 蜿蜒雪地石板步道网络 (引导玩家漫步全岛!)
# ==============================================================================
bm_stones = bmesh.new()
path_Definitions = [
    # 南向迎宾主步道: 从 (0, -3.3) 走到 (0, -15.5)
    [(0.25 * math.sin(t * 4.0), -3.4 - t * 12.0) for t in [i / 18.0 for i in range(19)]],
    # 东向童话村落步道: 从 (3.2, -1.0) 走到 (11.5, -2.5)
    [(3.2 + t * 8.2, -1.0 - 1.4 * math.sin(t * 3.14)) for t in [i / 14.0 for i in range(15)]],
    # 西向溜冰冰湖步道: 从 (-3.2, 0.4) 走到 (-5.2, 1.4)
    [(-3.1 - t * 2.4, 0.3 + t * 1.1) for t in [i / 5.0 for i in range(6)]],
]
for p_list in path_Definitions:
    for sx, sy in p_list:
        sz = surface_z(sx, sy)
        rad_s = random.uniform(0.32, 0.46)
        s_cyl = bmesh.ops.create_cone(bm_stones, cap_ends=True, cap_tris=False, segments=12, radius1=rad_s, radius2=rad_s, depth=0.08)
        yaw = random.uniform(0, math.pi)
        for v in s_cyl["verts"]:
            v.co.x *= 1.18
            v.co.y *= 0.88
            v.co = Euler((0, 0, yaw), "XYZ").to_matrix() @ v.co + Vector((sx, sy, sz + 0.015))
m_path = bpy.data.meshes.new("Island_StonePathways_Mesh")
bm_stones.to_mesh(m_path)
bm_stones.free()
o_path = bpy.data.objects.new("Island_StonePathways", m_path)
assign_mat(o_path, mat_stone_path)
smooth_mesh(o_path)
link_exclusively(o_path, col_island)

# ==============================================================================
# 4. 东侧北欧童话暖光木屋村落 (2 座木屋 + 温暖篝火营地 + 沿途 6 盏复古暖光街灯)
# ==============================================================================
def create_nordic_cabin(prefix, cx, cy, yaw_deg, scale_f=1.0):
    cz = surface_z(cx, cy) - 0.06
    c_root = bpy.data.objects.new(f"{prefix}_Group", None)
    c_root.location = (cx, cy, cz)
    c_root.rotation_euler = (0, 0, math.radians(yaw_deg))
    c_root.scale = (scale_f, scale_f, scale_f)
    link_exclusively(c_root, col_cabin)

    def attach(obj, loc, rot=(0, 0, 0), scl=(1, 1, 1)):
        obj.parent = c_root
        obj.location = loc
        obj.rotation_euler = rot
        obj.scale = scl
        link_exclusively(obj, col_cabin)

    bpy.ops.mesh.primitive_cube_add(size=1.0)
    walls = bpy.context.active_object
    walls.name = f"{prefix}_Walls"
    walls.scale = (2.05, 1.65, 1.42)
    bpy.ops.object.transform_apply(scale=True)
    assign_mat(walls, mat_cabin_wood)
    attach(walls, (0, 0, 0.70))

    bm_roof = bmesh.new()
    rw, rd, rh = 1.35, 1.10, 1.08
    vf1, vf2, vf3 = bm_roof.verts.new((-rw, -rd, 0)), bm_roof.verts.new((rw, -rd, 0)), bm_roof.verts.new((0, -rd, rh))
    vb1, vb2, vb3 = bm_roof.verts.new((-rw, rd, 0)), bm_roof.verts.new((rw, rd, 0)), bm_roof.verts.new((0, rd, rh))
    bm_roof.faces.new((vf1, vf2, vf3))
    bm_roof.faces.new((vb2, vb1, vb3))
    bm_roof.faces.new((vf2, vb2, vb3, vf3))
    bm_roof.faces.new((vb1, vf1, vf3, vb3))
    bm_roof.faces.new((vf1, vb1, vb2, vf2))
    bmesh.ops.recalc_face_normals(bm_roof, faces=bm_roof.faces)
    mr = bpy.data.meshes.new(f"{prefix}_Roof_Mesh")
    bm_roof.to_mesh(mr)
    bm_roof.free()
    roof = bpy.data.objects.new(f"{prefix}_SnowRoof", mr)
    bpy.context.scene.collection.objects.link(roof)
    bpy.context.view_layer.objects.active = roof
    bpy.ops.object.modifier_add(type="BEVEL")
    roof.modifiers["Bevel"].width = 0.10
    roof.modifiers["Bevel"].segments = 3
    bpy.ops.object.modifier_apply(modifier="Bevel")
    assign_mat(roof, mat_snow)
    smooth_mesh(roof)
    attach(roof, (0, 0, 1.36))

    bpy.ops.mesh.primitive_cube_add(size=1.0)
    chim = bpy.context.active_object
    chim.name = f"{prefix}_Chimney"
    assign_mat(chim, mat_rock)
    attach(chim, (0.55, 0.35, 2.05), scl=(0.32, 0.32, 0.80))

    for wi, (wloc, wscl) in enumerate([
        ((-0.54, -0.835, 0.78), (0.42, 0.04, 0.44)),
        ((0.54, -0.835, 0.78), (0.42, 0.04, 0.44)),
        ((-1.035, 0.0, 0.78), (0.04, 0.48, 0.44)),
        ((1.035, 0.0, 0.78), (0.04, 0.48, 0.44)),
    ]):
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        w = bpy.context.active_object
        w.name = f"{prefix}_WarmWindow_{wi}"
        assign_mat(w, mat_window_warm)
        attach(w, wloc, scl=wscl)

    bpy.ops.mesh.primitive_cube_add(size=1.0)
    door = bpy.context.active_object
    door.name = f"{prefix}_Door"
    assign_mat(door, mat_trunk)
    attach(door, (0.0, -0.835, 0.48), scl=(0.44, 0.05, 0.88))


# 村落 1 号主木屋 + 2 号北侧温馨木屋
create_nordic_cabin("Cabin_Main", 9.6, -2.6, yaw_deg=-52.0, scale_f=1.12)
create_nordic_cabin("Cabin_North", 8.2, 4.8, yaw_deg=-125.0, scale_f=0.95)

# 村落中央温暖篝火火塘与原木长凳 (Cozy Campfire)
cf_x, cf_y = 7.2, 0.8
cf_z = surface_z(cf_x, cf_y)
bm_cf = bmesh.new()
for s_i in range(10):
    ang = 2 * math.pi * s_i / 10.0
    st = bmesh.ops.create_icosphere(bm_cf, subdivisions=1, radius=0.14)
    for v in st["verts"]:
        v.co += Vector((cf_x + 0.52 * math.cos(ang), cf_y + 0.52 * math.sin(ang), cf_z + 0.06))
m_cf_ring = bpy.data.meshes.new("Campfire_StoneRing_Mesh")
bm_cf.to_mesh(m_cf_ring)
bm_cf.free()
o_cf_ring = bpy.data.objects.new("Campfire_StoneRing", m_cf_ring)
assign_mat(o_cf_ring, mat_stone_path)
link_exclusively(o_cf_ring, col_cabin)

bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.34, radius2=0.02, depth=0.68, location=(cf_x, cf_y, cf_z + 0.34))
flame = bpy.context.active_object
flame.name = "Campfire_GlowingFlame"
assign_mat(flame, mat_fire_glow)
smooth_mesh(flame)
link_exclusively(flame, col_cabin)

# 两根原木坐凳围绕篝火
for b_idx, (bx_off, by_off, byaw) in enumerate([(-1.35, -0.65, 30), (0.85, 1.25, -45)]):
    lx_b, ly_b = cf_x + bx_off, cf_y + by_off
    lz_b = surface_z(lx_b, ly_b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.16, depth=1.35, location=(lx_b, ly_b, lz_b + 0.16), rotation=(math.radians(90), 0, math.radians(byaw)))
    bench = bpy.context.active_object
    bench.name = f"Campfire_LogBench_{b_idx}"
    assign_mat(bench, mat_trunk)
    smooth_mesh(bench)
    link_exclusively(bench, col_cabin)

# 沿步道布置 6 盏复古暖光街灯
lantern_coords = [
    (4.6, -2.4),
    (7.4, -3.2),
    (-4.8, 1.8),
    (-1.8, -6.2),
    (1.8, -10.5),
    (5.8, 3.2),
]
for l_i, (lx, ly) in enumerate(lantern_coords):
    lz = surface_z(lx, ly) - 0.03
    bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.048, depth=2.15, location=(lx, ly, lz + 1.05))
    p = bpy.context.active_object
    p.name = f"Lantern_Post_{l_i}"
    assign_mat(p, mat_iron)
    smooth_mesh(p)
    link_exclusively(p, col_cabin)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.18, location=(lx, ly, lz + 2.18))
    g = bpy.context.active_object
    g.name = f"Lantern_WarmGlobe_{l_i}"
    assign_mat(g, mat_window_warm)
    smooth_mesh(g)
    link_exclusively(g, col_cabin)

    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.26, radius2=0.03, depth=0.19, location=(lx, ly, lz + 2.36))
    c = bpy.context.active_object
    c.name = f"Lantern_Cap_{l_i}"
    assign_mat(c, mat_iron)
    smooth_mesh(c)
    link_exclusively(c, col_cabin)

# ==============================================================================
# 5. 雪人家族 (3 个大小不一的憨萌雪人) 与更新圣诞树外圈礼盒贴地高度
# ==============================================================================
def create_snowman(prefix, sx, sy, yaw_deg, scl=1.0):
    sz_b = surface_z(sx, sy) - 0.04
    yaw = math.radians(yaw_deg)
    for si, (zoff, srad) in enumerate([(0.34, 0.42), (0.88, 0.31), (1.32, 0.22)]):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=srad * scl, location=(sx, sy, sz_b + zoff * scl))
        sb = bpy.context.active_object
        sb.name = f"{prefix}_Body_{si}"
        sb.scale = (1.0, 1.0, 0.92)
        assign_mat(sb, mat_snow)
        smooth_mesh(sb)
        link_exclusively(sb, col_cabin)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.20 * scl, minor_radius=0.055 * scl, location=(sx, sy, sz_b + 1.14 * scl))
    sc = bpy.context.active_object
    sc.name = f"{prefix}_Scarf"
    assign_mat(sc, mat_orn_red)
    smooth_mesh(sc)
    link_exclusively(sc, col_cabin)

    dx, dy = math.sin(yaw), -math.cos(yaw)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.045 * scl, radius2=0.005, depth=0.22 * scl, location=(sx + dx * 0.26 * scl, sy + dy * 0.26 * scl, sz_b + 1.33 * scl))
    ns = bpy.context.active_object
    ns.name = f"{prefix}_Nose"
    ns.rotation_euler = (math.radians(90), 0, yaw)
    assign_mat(ns, mat_carrot)
    smooth_mesh(ns)
    link_exclusively(ns, col_cabin)

    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.24 * scl, depth=0.04 * scl, location=(sx, sy, sz_b + 1.52 * scl))
    hb = bpy.context.active_object
    hb.name = f"{prefix}_HatBrim"
    assign_mat(hb, mat_iron)
    link_exclusively(hb, col_cabin)

    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.16 * scl, depth=0.26 * scl, location=(sx, sy, sz_b + 1.66 * scl))
    ht = bpy.context.active_object
    ht.name = f"{prefix}_HatTop"
    assign_mat(ht, mat_iron)
    link_exclusively(ht, col_cabin)


create_snowman("Snowman_Papa", -3.8, -3.2, 28, scl=1.08)
create_snowman("Snowman_Mama", -4.9, -2.5, 42, scl=0.90)
create_snowman("Snowman_Baby", -4.3, -4.1, 18, scl=0.66)

# 更新树下礼盒与拐杖糖贴合新雪地表面
for idx in range(7):
    box = bpy.data.objects.get(f"Gift_Box_{idx}")
    rib = bpy.data.objects.get(f"Gift_Ribbon_{idx}")
    if box and rib:
        sz = box.dimensions.z
        gz = surface_z(box.location.x, box.location.y) - 0.02
        box.location.z = gz + sz * 0.5
        rib.location.z = gz + sz * 0.5

for c_idx in range(5):
    cane = bpy.data.objects.get(f"Candy_Cane_{c_idx}")
    if cane:
        cane.location.z = surface_z(cane.location.x, cane.location.y) - 0.03

# ==============================================================================
# 6. 外围环岛 18 棵高低错落的覆雪雪松林 (Snowy Pine Woods)
# ==============================================================================
pine_angles = [
    18, 36, 56, 75, 94, 112, 132, 150, 168,
    192, 212, 232, 248, 295, 315, 336, 352, 82,
]
for p_i, deg in enumerate(pine_angles):
    ang = math.radians(deg)
    dist = random.uniform(15.2, 19.2)
    px, py = dist * math.cos(ang), dist * math.sin(ang)
    pz = surface_z(px, py) - 0.05
    h_scale = random.uniform(0.85, 1.45)

    bm_pt = bmesh.new()
    # 树干
    tr = bmesh.ops.create_cone(bm_pt, cap_ends=True, cap_tris=False, segments=10, radius1=0.22 * h_scale, radius2=0.08 * h_scale, depth=0.9 * h_scale)
    for v in tr["verts"]:
        v.co += Vector((0, 0, 0.42 * h_scale))
    m_tr = bpy.data.meshes.new(f"OuterPine_Trunk_{p_i}_Mesh")
    bm_pt.to_mesh(m_tr)
    bm_pt.free()
    o_tr = bpy.data.objects.new(f"OuterPine_Trunk_{p_i}", m_tr)
    o_tr.location = (px, py, pz)
    assign_mat(o_tr, mat_trunk)
    smooth_mesh(o_tr)
    link_exclusively(o_tr, col_island)

    # 3 层松冠 + 顶部白雪尖
    bm_pf = bmesh.new()
    for ti, (tz, tr1, td) in enumerate([(0.95, 1.05, 1.15), (1.65, 0.82, 1.05), (2.28, 0.56, 0.92)]):
        cn = bmesh.ops.create_cone(bm_pf, cap_ends=True, cap_tris=False, segments=14, radius1=tr1 * h_scale, radius2=0.04 * h_scale, depth=td * h_scale)
        for v in cn["verts"]:
            v.co += Vector((0, 0, tz * h_scale))
    m_pf = bpy.data.meshes.new(f"OuterPine_Foliage_{p_i}_Mesh")
    bm_pf.to_mesh(m_pf)
    bm_pf.free()
    o_pf = bpy.data.objects.new(f"OuterPine_Foliage_{p_i}", m_pf)
    o_pf.location = (px, py, pz)
    assign_mat(o_pf, mat_pine)
    smooth_mesh(o_pf)
    link_exclusively(o_pf, col_island)

    bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=0.38 * h_scale, radius2=0.02, depth=0.52 * h_scale, location=(px, py, pz + 2.52 * h_scale))
    snow_tip = bpy.context.active_object
    snow_tip.name = f"OuterPine_SnowTip_{p_i}"
    assign_mat(snow_tip, mat_snow)
    smooth_mesh(snow_tip)
    link_exclusively(snow_tip, col_island)

print("SUCCESS: Expanded snow island to 44m diameter with village, skating pond, stone paths, campfire, and snowy pine woods!")
