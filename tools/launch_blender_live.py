"""Blender 5.3 实时窗口启动引导脚本：自动启用 blender_mcp 插件并开启 9876 实时联动服务"""
import bpy
import addon_utils


def _bootstrap_mcp_live():
    try:
        addon_utils.enable("blender_mcp", default_set=True, persistent=True)
        print("[AuroraLive] Enabled blender_mcp addon.")
    except Exception as exc:
        print(f"[AuroraLive] Enable addon warning: {exc}")

    try:
        scene = bpy.context.scene
        if hasattr(scene, "blendermcp_port"):
            scene.blendermcp_port = 9876
        if hasattr(scene, "blendermcp_auto_start_server"):
            scene.blendermcp_auto_start_server = True
        bpy.ops.blendermcp.start_server()
        print("[AuroraLive] Started BlenderMCP server on localhost:9876")
    except Exception as exc:
        print(f"[AuroraLive] Start server warning: {exc}")

    try:
        bpy.ops.wm.save_userpref()
    except Exception as exc:
        print(f"[AuroraLive] Save userpref warning: {exc}")

    # 将 3D 视口调整为实时材质/渲染光影模式，方便实时观看建模效果
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.shading.type = "RENDERED"
                        space.shading.use_scene_lights = True
                        space.shading.use_scene_world = True
    return None


bpy.app.timers.register(_bootstrap_mcp_live, first_interval=1.0)
