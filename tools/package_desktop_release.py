"""构建极光圣诞夜 3D 独立桌面启动包、编译原生 EXE、生成 ZIP 压缩包与桌面快捷方式"""
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(r"d:\antigravitywork\christmas-aurora-3d")
WEB_DIR = ROOT / "web"
PKG_DIR = ROOT / "极光圣诞夜3D_桌面启动包"
ZIP_PATH = ROOT / "极光圣诞夜3D_桌面启动包.zip"
CSC_EXE = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")

# 1. 生成多尺寸高清极光圣诞图标 (.ico & favicon)
subprocess.run(["python", str(ROOT / "tools" / "build_desktop_icon.py")], check=True)

# 2. 为 web/index.html 注入桌面图标与 ?desktop=1 专属心跳及关闭即退信号（保持开发服务器零404）
idx_path = WEB_DIR / "index.html"
html = idx_path.read_text(encoding="utf-8")
if 'rel="icon"' not in html:
    html = html.replace(
        "<title>",
        '<link rel="icon" type="image/x-icon" href="./favicon.ico" />\n  <title>',
        1,
    )
if "/__heartbeat" not in html:
    desktop_hook = """  <script>
    if (location.search.indexOf('desktop=1') !== -1) {
      setInterval(function () { fetch('/__heartbeat').catch(function () {}); }, 2500);
      window.addEventListener('pagehide', function () {
        if (navigator.sendBeacon) navigator.sendBeacon('/__close');
      });
    }
  </script>
  <script type="module" src="./src/main.js?v=36.4"></script>"""
    html = re.sub(
        r'  <script type="module" src="\./src/main\.js(?:\?[^"]*)?"></script>',
        desktop_hook,
        html,
        count=1,
    )
else:
    html = re.sub(
        r'<script type="module" src="\./src/main\.js(?:\?[^"]*)?"></script>',
        '<script type="module" src="./src/main.js?v=36.4"></script>',
        html,
        count=1,
    )
idx_path.write_text(html, encoding="utf-8")

# 3. 使用 Windows 原生 .NET 编译器编译零依赖、无黑框、带专属图标的 极光圣诞夜3D.exe
exe_root = ROOT / "极光圣诞夜3D.exe"
ico_path = ROOT / "aurora_christmas.ico"
cs_path = ROOT / "tools" / "AuroraDesktopLauncher.cs"

cmd_compile = [
    str(CSC_EXE),
    "/nologo",
    "/optimize+",
    "/target:winexe",
    f"/win32icon:{ico_path}",
    f"/out:{exe_root}",
    "/r:System.dll",
    "/r:System.Windows.Forms.dll",
    "/r:System.Web.Extensions.dll",
    "/r:System.IO.Compression.dll",
    "/r:System.IO.Compression.FileSystem.dll",
    str(cs_path),
]
subprocess.run(cmd_compile, check=True)
print(f"EXE_COMPILED: {exe_root} ({exe_root.stat().st_size} bytes)")

# 4. 组装干净独立的【极光圣诞夜3D_桌面启动包】目录（离线免安装，双击即玩！兼容用户正在运行桌面包内 EXE 的热更新场景）
PKG_DIR.mkdir(parents=True, exist_ok=True)
pkg_exe = PKG_DIR / "极光圣诞夜3D.exe"
try:
    shutil.copy2(exe_root, pkg_exe)
except PermissionError:
    print(f"NOTE: {pkg_exe} 正在运行中，已就地同步最新 web 资源并打包根目录最新 EXE 到 ZIP")
shutil.copy2(ico_path, PKG_DIR / "aurora_christmas.ico")
pkg_web = PKG_DIR / "web"
if pkg_web.exists():
    shutil.rmtree(pkg_web)
shutil.copytree(WEB_DIR, pkg_web)

shortcut_bat = """@echo off
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $desk = [Environment]::GetFolderPath('Desktop'); $exe = Get-ChildItem -LiteralPath '%~dp0' -Filter '*.exe' | Select-Object -First 1; $ico = Get-ChildItem -LiteralPath '%~dp0' -Filter '*.ico' | Select-Object -First 1; if ($exe) { $lnk = $ws.CreateShortcut((Join-Path $desk ([char]0x6781+[char]0x5149+[char]0x5723+[char]0x8BDE+[char]0x591C+'3D.lnk'))); $lnk.TargetPath = $exe.FullName; $lnk.WorkingDirectory = '%~dp0'; if ($ico) { $lnk.IconLocation = $ico.FullName }; $lnk.Save() }"
exit /b 0
"""
(PKG_DIR / "发送快捷方式到桌面.bat").write_text(shortcut_bat, encoding="ascii")

readme_txt = """============================================================
  🎄 极光圣诞夜 · 奇幻游乐园 3D（v36.4 圣诞老人七景巡游 · 圣诞歌开场交响 · 定制星光祝福版）
============================================================

【一键无黑框启动方式】
1. 直接双击桌面快捷方式，或双击本文件夹内的【极光圣诞夜3D.exe】。
2. 内置免安装高速本地 3D 服务引擎（支持 HTTP 206 视频流分段播放與无障碍自动播放圣诞歌），零黑框、离线瞬时秒开，关闭窗口后后台自动优雅退出无残留。

【v36.4 全新亮点】
- 🦌 圣诞老人与 6 驯鹿全园七大设施立体巡礼航线：
  · 告别单一圆圈，全新 396.5 米三维高低错落观赏航线依次飞临：22m 星钻圣诞树广场、18.6m 巴洛克旋转木马穹顶、北欧红木雪屋篝火市集、过山车 360° 大回环观景走廊、38m 镜面极光冰湖、42m「东湖之眼」奶龙摩天轮正前平视走廊与极光巨龙号站台；飞临设施时自动放慢速度盘旋、自然侧倾并转头挥手，点击底部【🦌 伴飞6驯鹿】即可跟随并 360° 自由环视！
- 🎵 开场五幕交响音效 + 三首经典圣诞颂歌自动联奏：
  · 星核觉醒、星钻点火竖琴滑音、星盘银铃、七层圣树攀升琶音与星冠点亮和弦层层递进，全程伴随《We Wish You a Merry Christmas》《铃儿响叮当》《平安夜》水晶八音盒温暖联奏！
- 💌 开场结束星光书写「圣诞快乐！」+ 展开场景后自由修改祝福语：
  · 开场聚树完成后，树顶北极星自动洒出流金星尘在夜空写出默认祝福语「圣诞快乐！」（保持单按钮纯净界面）；完全展开场景后，点击顶部【💌 祝福语：圣诞快乐！】或按 M 键即可随时修改为你想要的祝福文字并重新放飞星光书写！
"""
(PKG_DIR / "使用说明.txt").write_text(readme_txt, encoding="utf-8")

# 5. 打包生成可随处分发备份的便携 ZIP 压缩包
if ZIP_PATH.exists():
    ZIP_PATH.unlink()
with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for file_p in PKG_DIR.rglob("*"):
        if file_p.is_file():
            rel = file_p.relative_to(PKG_DIR)
            src_file = exe_root if rel.name == "极光圣诞夜3D.exe" else file_p
            arcname = str(Path("极光圣诞夜3D_桌面启动包") / rel)
            zf.write(src_file, arcname)

print(f"ZIP_CREATED: {ZIP_PATH} ({round(ZIP_PATH.stat().st_size / (1024 * 1024), 2)} MB)")
