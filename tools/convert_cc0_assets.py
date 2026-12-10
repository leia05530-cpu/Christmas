"""
将下载的 CC0 开源骨骼动画模型整理进 web/assets：
1. KayKit Character Pack: Adventures (Kay Lousberg, CC0) -> player_hero.glb（带 76 段专业动作：待机/走/跑/跳/坐/欢呼等）
2. Quaternius Ultimate Animated Animals (CC0) -> reindeer_stag.glb / carousel_horse.glb
   原始 .gltf 为 base64 内嵌 buffer，这里无损转为二进制 .glb 以减小体积、加快加载。
用法：python tools/convert_cc0_assets.py <assetprobe 下载目录>
"""
import base64
import glob
import json
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(r"d:\antigravitywork\christmas-aurora-3d")
ASSETS = ROOT / "web" / "assets"
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "AppData/Local/Temp/assetprobe"


def gltf_embedded_to_glb(src: Path, dst: Path, keep_anims=None):
    j = json.loads(src.read_text(encoding="utf-8"))
    assert len(j["buffers"]) == 1, "仅支持单 buffer"
    uri = j["buffers"][0]["uri"]
    data = base64.b64decode(uri.split(",", 1)[1])

    if keep_anims:
        j["animations"] = [a for a in j.get("animations", []) if a["name"] in keep_anims]

    j["buffers"][0].pop("uri")
    j["buffers"][0]["byteLength"] = len(data)
    js = json.dumps(j, separators=(",", ":")).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    bin_chunk = data + b"\x00" * ((4 - len(data) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(bin_chunk)
    with open(dst, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack("<II", len(bin_chunk), 0x004E4942))
        f.write(bin_chunk)
    print(f"GLB: {dst.name} {dst.stat().st_size / 1024:.0f} KB")


ASSETS.mkdir(parents=True, exist_ok=True)

mage = glob.glob(str(SRC / "kaykit" / "*" / "addons" / "*" / "Characters" / "gltf" / "Mage.glb"))[0]
shutil.copy2(mage, ASSETS / "player_hero.glb")
print(f"GLB: player_hero.glb {(ASSETS / 'player_hero.glb').stat().st_size / 1024:.0f} KB")

gltf_embedded_to_glb(SRC / "Stag.gltf", ASSETS / "reindeer_stag.glb", keep_anims={"Gallop", "Idle", "Walk"})
gltf_embedded_to_glb(SRC / "Horse_White.gltf", ASSETS / "carousel_horse.glb", keep_anims={"Gallop"})

(ASSETS / "THIRD_PARTY_LICENSES.txt").write_text(
    """第三方 CC0 公共领域资产说明
================================
player_hero.glb      —— KayKit Character Pack: Adventures 1.0（作者 Kay Lousberg, kaylousberg.com），CC0 1.0
reindeer_stag.glb    —— Quaternius Ultimate Animated Animals「Stag」（quaternius.com），CC0 1.0
carousel_horse.glb   —— Quaternius Ultimate Animated Animals「Horse_White」（quaternius.com），CC0 1.0
以上资产均为公共领域授权，可自由用于个人与商业项目。
""",
    encoding="utf-8",
)
print("DONE")
