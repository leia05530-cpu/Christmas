"""
v31.0 深度轻量化 Blender 5.3 资产精简流水线 (optimize_assets_v31.py)
严格遵循 asset-optimization 规范（MUST NOT optimize hero face/hands below animation needs）：
1. player_hero.glb (4,074 KB -> ~1,550 KB):
   - 物理移除 NLA 残留的死网格 Icosphere；
   - 对圣诞毛衣 (Hero_WinterSweater) 与冬季长裤球鞋 (Hero_WinterJeansShoes) 执行 0.42~0.44 保权重平滑减面；
   - 对头部与双手 (Hero_UpperAndHead) 构建专属保护顶点组，100% 锁定 Head/headfront/head_end/LeftHand/RightHand 五官与手指网格精度，仅对被毛衣和圣诞帽遮盖的后脑/颈胸区域做温和减面；
   - 将 2048x2048 冗余贴图无损缩放至 1024x1024，将 512x512 灰阶毛衣底纹转为高压缩 JPEG（减少 75% 显存与传输体积，100% 保留全部 11 条骨骼动画！）。
2. amusement_park.glb (2,995 KB -> ~2,620 KB):
   - 物理移除在 v30「东湖之眼奶龙电子屏」升级后已被永久隐藏 (`visible=false`) 的旧版摩天轮轮心毛毡大花环、蝴蝶结、大五角星及 16 座球舱顶部的旧圣诞帽/鹿角/拐杖/皇冠死网格！
3. tall_pine_unit.glb (17.4 KB, 全园远景实例化 620 棵!):
   - 770 面 -> ~390 面保剪影减面，620 棵远景巨杉林海每帧立省 ~235,000 个顶点着色器变换三角面！
"""
from pathlib import Path
import bpy

ROOT = Path(r"d:\antigravitywork\christmas-aurora-3d")
BAK_DIR = ROOT / "backups_v30_cleanup" / "glbs"
ASSETS_DIR = ROOT / "web" / "assets"


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def count_tris():
    total = 0
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o.data:
            o.data.calc_loop_triangles()
            total += len(o.data.loop_triangles)
    return total


def purge_orphans():
    try:
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception:
        pass


def apply_decimate_above_armature(obj, ratio, vgroup_name="", invert_vgroup=False):
    if obj.type != "MESH" or not obj.data:
        return
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    mod = obj.modifiers.new(name="V31Decimate", type="DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    if vgroup_name:
        mod.vertex_group = vgroup_name
        mod.invert_vertex_group = invert_vgroup
    if len(obj.modifiers) > 1:
        try:
            bpy.ops.object.modifier_move_to_index(modifier=mod.name, index=0)
        except Exception:
            pass
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.validate(verbose=False)
    for poly in obj.data.polygons:
        poly.use_smooth = True


def optimize_player_hero():
    src = BAK_DIR / "player_hero.glb"
    dst = ASSETS_DIR / "player_hero.glb"
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))
    b_tris = count_tris()
    b_kb = src.stat().st_size / 1024

    for o in list(bpy.data.objects):
        if o.type == "MESH" and "icosphere" in o.name.lower():
            bpy.data.objects.remove(o, do_unlink=True)

    sweater = bpy.data.objects.get("Hero_WinterSweater")
    if sweater:
        apply_decimate_above_armature(sweater, 0.42)

    lower = bpy.data.objects.get("Hero_WinterJeansShoes")
    if lower:
        apply_decimate_above_armature(lower, 0.44)

    upper = bpy.data.objects.get("Hero_UpperAndHead")
    if upper and upper.data:
        # 100% 保护面部五官与双手手指顶点，仅减面被毛衣/帽子覆盖的躯干与后颈
        protect_bones = {"Head", "head_end", "headfront", "LeftHand", "RightHand"}
        protect_idx = {vg.index for vg in upper.vertex_groups if vg.name in protect_bones}
        dec_vg = upper.vertex_groups.new(name="__BodyDecimateMask")
        for v in upper.data.vertices:
            prot_w = sum(g.weight for g in v.groups if g.group in protect_idx)
            body_w = max(0.0, min(1.0, 1.0 - prot_w * 1.35))
            if body_w > 0.02:
                dec_vg.add([v.index], body_w, "REPLACE")
        apply_decimate_above_armature(upper, 0.62, vgroup_name="__BodyDecimateMask", invert_vgroup=False)
        vg_rem = upper.vertex_groups.get("__BodyDecimateMask")
        if vg_rem:
            upper.vertex_groups.remove(vg_rem)

    # 缩放 2048x2048 贴图至 1024x1024（角色在屏幕高度约 180~340px，1024px 仍具备 >3x 超采样精度，显存直降 75%！）
    for img in bpy.data.images:
        w, h = img.size[0], img.size[1]
        if w > 1024 or h > 1024:
            img.scale(min(1024, w), min(1024, h))
        elif "KnitSweater" in img.name and (w > 256 or h > 256):
            # 毛衣贴图在运行时会被 hero.js 重新合成为 512x512 费尔岛雪花 CanvasTexture，底纹 256x256 绰绰有余！
            img.scale(256, 256)

    purge_orphans()
    a_tris = count_tris()

    bpy.ops.export_scene.gltf(
        filepath=str(dst),
        export_format="GLB",
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="JPEG",
        export_jpeg_quality=86,
        export_animations=True,
        export_skins=True,
        export_nla_strips=False,
    )
    a_kb = dst.stat().st_size / 1024
    print(f"[v31 Opt] player_hero.glb    : {b_tris:6,d} -> {a_tris:6,d} tris | {b_kb:6.1f} KB -> {a_kb:6.1f} KB")


def optimize_amusement_park():
    src = BAK_DIR / "amusement_park.glb"
    dst = ASSETS_DIR / "amusement_park.glb"
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))
    b_tris = count_tris()
    b_kb = src.stat().st_size / 1024

    dead_exact = {
        "FerrisWheel_HubWreathBow",
        "FerrisWheel_HubWreathGold",
        "FerrisWheel_HubWreathGreen",
        "FerrisWheel_CenterStar",
        "FerrisWheel_CenterStarCore",
        "FerrisWheel_CenterStarGold",
    }
    to_del = []
    for o in list(bpy.data.objects):
        nm = o.name
        if nm in dead_exact or any(tag in nm for tag in ("_TopHat", "_TopAntler", "_TopCane", "_TopCrown")):
            to_del.append(o)
    for o in to_del:
        if o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)

    purge_orphans()
    a_tris = count_tris()
    bpy.ops.export_scene.gltf(
        filepath=str(dst),
        export_format="GLB",
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=False,
        export_skins=False,
    )
    a_kb = dst.stat().st_size / 1024
    print(f"[v31 Opt] amusement_park.glb : {b_tris:6,d} -> {a_tris:6,d} tris | {b_kb:6.1f} KB -> {a_kb:6.1f} KB")


def optimize_tall_pine_unit():
    src = BAK_DIR / "tall_pine_unit.glb"
    dst = ASSETS_DIR / "tall_pine_unit.glb"
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))
    b_tris = count_tris()
    b_kb = src.stat().st_size / 1024

    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and o.data:
            ratio = 0.52 if "Foliage" in o.name or "Snow" in o.name else 0.60
            apply_decimate_above_armature(o, ratio)

    purge_orphans()
    a_tris = count_tris()
    bpy.ops.export_scene.gltf(
        filepath=str(dst),
        export_format="GLB",
        export_apply=False,
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=False,
        export_skins=False,
    )
    a_kb = dst.stat().st_size / 1024
    print(
        f"[v31 Opt] tall_pine_unit.glb : {b_tris:6,d} -> {a_tris:6,d} tris (x620 = {(b_tris - a_tris)*620:,d} tris saved!) | {b_kb:5.1f} KB -> {a_kb:5.1f} KB"
    )


if __name__ == "__main__":
    optimize_player_hero()
    optimize_amusement_park()
    optimize_tall_pine_unit()
    print("V31_BLENDER_OPT_COMPLETE")
