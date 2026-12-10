"""与正在运行的 Blender 实时窗口 (blender-mcp Socket 9876) 通信的桥接客户端"""
import sys
import json
import time
from pathlib import Path
from blender_mcp.server import BlenderConnection


def get_conn(retries: int = 10, delay: float = 1.0) -> BlenderConnection:
    last_err = None
    for _ in range(retries):
        conn = BlenderConnection(host="localhost", port=9876)
        if conn.connect():
            return conn
        time.sleep(delay)
    raise RuntimeError(f"无法连接到 Blender MCP 实时服务 (localhost:9876): {last_err}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python mcp_bridge.py [ping|run <script.py>|screenshot <out.png>]")
        sys.exit(1)

    cmd = sys.argv[1]
    conn = get_conn()
    try:
        if cmd == "ping":
            res = conn.send_command("get_scene_info", {})
            print(json.dumps(res, ensure_ascii=False, indent=2))
        elif cmd == "run":
            script_path = Path(sys.argv[2]).resolve()
            code = script_path.read_text(encoding="utf-8")
            res = conn.send_command("execute_code", {"code": code})
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if res.get("status") == "error":
                sys.exit(2)
        elif cmd == "screenshot":
            out_path = str(Path(sys.argv[2]).resolve())
            res = conn.send_command(
                "get_viewport_screenshot",
                {"max_size": 1200, "filepath": out_path, "format": "png"},
            )
            print(json.dumps(res, ensure_ascii=False, indent=2))
            if res.get("status") == "error":
                sys.exit(2)
        else:
            print(f"Unknown command: {cmd}")
            sys.exit(1)
    finally:
        conn.disconnect()


if __name__ == "__main__":
    main()
