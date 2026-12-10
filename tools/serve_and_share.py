#!/usr/bin/env python3
"""
极光圣诞夜 · 奇幻游乐园 3D (v19.0) — 本机预览、同 Wi-Fi 手机扫码 & 纯净脱敏分享网页打包服务
功能：
1. 启动支持同局域网手机微信/相机扫码直连的多线程 HTTP 服务 (默认端口 8096)：
   python tools/serve_and_share.py
2. 接收网页端【🎁 分享网页】工作台的保存 (`POST /__card/save`) 与一键导出分享压缩包 (`POST /__card/export_share`)：
   - 自动剥离所有上传照片中的 EXIF / GPS 定位 / 相机型号等隐私元数据（保留照片旋转方向）；
   - 生成只包含网页运行所需文件的纯净静态站点 `极光圣诞分享网页/` 与 `极光圣诞分享网页.zip`（自动开启好友拆封封面模式 `shareMode: true`）；
   - 生成的 `.zip` 或文件夹可直接拖入 豆包网页发布 / 腾讯云 EdgeOne Pages / Cloudflare Pages / Netlify Drop / GitHub Pages 生成公网链接发给微信好友！
3. 支持命令行直接导出分享包：
   python tools/serve_and_share.py --export-only
"""
import argparse
import base64
import binascii
import json
import mimetypes
import os
import re
import shutil
import socket
import ssl
import struct
import sys
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = ROOT_DIR / "web"
SHARE_OUT_DIR = ROOT_DIR / "极光圣诞分享网页"
SHARE_ZIP_PATH = ROOT_DIR / "极光圣诞分享网页.zip"
SHARE_MARKER = ".aurora-christmas-share"

MAX_POST_BYTES = 260 * 1024 * 1024
DATA_URL_RX = re.compile(r"^data:([\w/+.-]+);base64,(.*)$", re.S)
MIME_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}

mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("application/octet-stream", ".task")


# ============================================================================
# 1. 零第三方依赖剥离 JPEG / PNG / WebP 的 GPS 定位与相机 EXIF 元数据（保留方向）
# ============================================================================
def _jpeg_orientation(app1: bytes) -> int:
    try:
        t = app1[6:]
        le = t[:2] == b"II"
        endian = "<" if le else ">"
        off = struct.unpack(endian + "I", t[4:8])[0]
        n = struct.unpack(endian + "H", t[off : off + 2])[0]
        for i in range(n):
            e = t[off + 2 + i * 12 : off + 14 + i * 12]
            if struct.unpack(endian + "H", e[:2])[0] == 0x0112:
                v = struct.unpack(endian + "H", e[8:10])[0]
                return v if 1 <= v <= 8 else 1
    except Exception:
        pass
    return 1


def _minimal_exif(orient: int) -> bytes:
    tiff = (
        b"MM\x00*"
        + struct.pack(">I", 8)
        + struct.pack(">H", 1)
        + struct.pack(">HHIHH", 0x0112, 3, 1, orient, 0)
        + struct.pack(">I", 0)
    )
    body = b"Exif\x00\x00" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(body) + 2) + body


def strip_jpeg_privacy(data: bytes) -> bytes:
    if data[:2] != b"\xff\xd8":
        return data
    out = [b"\xff\xd8"]
    pos = 2
    orient = 1
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return data
        m = data[pos + 1]
        if m == 0xFF:
            pos += 1
            continue
        if m == 0xDA:
            out.append(data[pos:])
            break
        if 0xD0 <= m <= 0xD9 or m == 0x01:
            out.append(data[pos : pos + 2])
            pos += 2
            continue
        ln = struct.unpack(">H", data[pos + 2 : pos + 4])[0]
        seg = data[pos : pos + 2 + ln]
        payload = seg[4:]
        if m == 0xE1:
            if payload[:6] == b"Exif\x00\x00":
                orient = _jpeg_orientation(payload)
        elif (
            m in (0xED, 0xFE)
            or (m == 0xE2 and not payload.startswith(b"ICC_PROFILE"))
            or (0xE3 <= m <= 0xEF and m != 0xEE)
        ):
            pass
        else:
            out.append(seg)
        pos += 2 + ln
    else:
        return data
    if orient != 1:
        out.insert(1, _minimal_exif(orient))
    return b"".join(out)


def strip_png_privacy(data: bytes) -> bytes:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return data
    out = [data[:8]]
    pos = 8
    while pos + 8 <= len(data):
        ln = struct.unpack(">I", data[pos : pos + 4])[0]
        typ = data[pos + 4 : pos + 8]
        chunk = data[pos : pos + 12 + ln]
        if typ not in (b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"):
            out.append(chunk)
        pos += 12 + ln
        if typ == b"IEND":
            break
    return b"".join(out)


def strip_webp_privacy(data: bytes) -> bytes:
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return data
    out = []
    pos = 12
    while pos + 8 <= len(data):
        typ = data[pos : pos + 4]
        ln = struct.unpack("<I", data[pos + 4 : pos + 8])[0]
        chunk = data[pos : pos + 8 + ln + (ln & 1)]
        if typ not in (b"EXIF", b"XMP "):
            if typ == b"VP8X":
                chunk = chunk[:8] + bytes([chunk[8] & ~0x0C]) + chunk[9:]
            out.append(chunk)
        pos += 8 + ln + (ln & 1)
    body = b"WEBP" + b"".join(out)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def strip_image_privacy(data: bytes, ext: str) -> bytes:
    e = ext.lower()
    if e in (".jpg", ".jpeg"):
        return strip_jpeg_privacy(data)
    if e == ".png":
        return strip_png_privacy(data)
    if e == ".webp":
        return strip_webp_privacy(data)
    return data


# ============================================================================
# 2. 保存定制贺卡数据 (card.json + card_data/) 与构建独立静态分享网页包
# ============================================================================
def _decode_image_data_url(data_url: str):
    m = DATA_URL_RX.match(data_url or "")
    if not m:
        raise ValueError("无效的图片 DataURL")
    mime = m.group(1).lower()
    if mime not in MIME_EXT:
        raise ValueError(f"不支持的图片格式: {mime}")
    try:
        raw = base64.b64decode(m.group(2), validate=False)
    except binascii.Error as exc:
        raise ValueError("图片 Base64 数据损坏") from exc
    ext = MIME_EXT[mime]
    return strip_image_privacy(raw, ext), ext


def _safe_web_rel(web_root: Path, rel_str: str):
    if not isinstance(rel_str, str) or not rel_str:
        return None
    cleaned = rel_str.split("?")[0].strip().lstrip("./").replace("\\", "/")
    if not cleaned or ":" in cleaned or cleaned.startswith("/"):
        return None
    full = (web_root / cleaned).resolve()
    if not str(full).startswith(str(web_root.resolve()) + os.sep) or not full.is_file():
        return None
    return full.relative_to(web_root.resolve()).as_posix()


def save_card_payload_to_web(web_root: Path, payload: dict) -> dict:
    card_path = web_root / "card.json"
    prev_card = {}
    if card_path.is_file():
        try:
            prev_card = json.loads(card_path.read_text(encoding="utf-8"))
            (web_root / "card.backup.json").write_text(
                json.dumps(prev_card, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            prev_card = {}

    stamp = time.strftime("%Y%m%d%H%M%S")
    card_in = payload.get("card") or {}
    card_out = {
        "title": str(card_in.get("title") or "Merry Christmas").strip()[:40],
        "to": str(card_in.get("to") or "最珍贵的你").strip()[:32],
        "from": str(card_in.get("from") or "").strip()[:32],
        "message": str(card_in.get("message") or "").replace("\r", "").strip()[:600],
        "date": str(card_in.get("date") or "2026.12.25").strip()[:24],
        "theme": str(card_in.get("theme") or "emerald"),
        "snowMode": str(card_in.get("snowMode") or "normal"),
        "showCover": bool(card_in.get("showCover", True)),
        "shareMode": False,
        "includeBuiltinSanta": bool(card_in.get("includeBuiltinSanta", True)),
        "includeBuiltinAvatar": bool(card_in.get("includeBuiltinAvatar", True)),
        "heroProfile": card_in.get("heroProfile") if isinstance(card_in.get("heroProfile"), dict) else None,
        "avatarPhoto": "",
        "photos": [],
        "minis": [],
    }

    def write_asset(subdir: str, filename: str, raw_bytes: bytes) -> str:
        target_dir = web_root / subdir
        target_dir.mkdir(parents=True, exist_ok=True)
        rel = f"{subdir}/{filename}"
        (web_root / rel).write_bytes(raw_bytes)
        return f"./{rel}"

    # 1) 角色定制头像
    av_data = payload.get("avatarPhoto") or ""
    if isinstance(av_data, str) and av_data.startswith("data:"):
        raw, ext = _decode_image_data_url(av_data)
        card_out["avatarPhoto"] = write_asset("card_data/avatar", f"hero_{stamp}{ext}", raw)
    elif isinstance(av_data, str) and av_data:
        rel = _safe_web_rel(web_root, av_data)
        if rel:
            card_out["avatarPhoto"] = f"./{rel}"
    elif prev_card.get("avatarPhoto"):
        rel = _safe_web_rel(web_root, prev_card.get("avatarPhoto"))
        if rel:
            card_out["avatarPhoto"] = f"./{rel}"

    # 2) 圣诞树拍立得照片 + 缩略图
    photos_out = []
    for i, p in enumerate(payload.get("photos") or []):
        if not isinstance(p, dict):
            continue
        cap = str(p.get("caption") or "")[:60]
        item = None
        if isinstance(p.get("data"), str) and p["data"].startswith("data:"):
            raw, ext = _decode_image_data_url(p["data"])
            src_rel = write_asset("card_data/photos", f"p_{stamp}_{i:03d}{ext}", raw)
            item = {"src": src_rel, "caption": cap}
        else:
            rel = _safe_web_rel(web_root, p.get("src") or "")
            if rel:
                item = {"src": f"./{rel}", "caption": cap}
        if not item:
            continue

        th = p.get("thumb")
        if isinstance(th, str) and th.startswith("data:"):
            try:
                traw, text_ext = _decode_image_data_url(th)
                item["thumb"] = write_asset("card_data/photos/thumbs", f"th_{stamp}_{i:03d}{text_ext}", traw)
            except Exception:
                pass
        elif isinstance(th, str) and th:
            trel = _safe_web_rel(web_root, th)
            if trel:
                item["thumb"] = f"./{trel}"
        photos_out.append(item)
    card_out["photos"] = photos_out

    # 3) 广场 3D 跳舞吉祥物贴图
    minis_out = []
    for i, m in enumerate(payload.get("minis") or []):
        if isinstance(m, dict) and isinstance(m.get("data"), str) and m["data"].startswith("data:"):
            raw, ext = _decode_image_data_url(m["data"])
            minis_out.append(write_asset("card_data/mini", f"m_{stamp}_{i:02d}{ext}", raw))
        else:
            src_val = m.get("src") if isinstance(m, dict) else m
            rel = _safe_web_rel(web_root, src_val or "")
            if rel:
                minis_out.append(f"./{rel}")
    card_out["minis"] = minis_out

    tmp_path = web_root / "card.json.tmp"
    tmp_path.write_text(json.dumps(card_out, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, card_path)
    return card_out


def build_clean_share_package(web_root: Path, out_dir: Path, zip_path: Path, card_override: dict = None) -> dict:
    """生成可直接部署到任何静态托管平台的纯净脱敏分享网页包"""
    if out_dir.exists():
        marker = out_dir / SHARE_MARKER
        if marker.exists() or out_dir.name == "极光圣诞分享网页":
            for child in out_dir.iterdir():
                if child.name == ".edgeone":
                    continue
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()
        else:
            raise RuntimeError(f"输出目录已存在且非分享副本目录: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / SHARE_MARKER).write_text("aurora-christmas-3d-share\n", encoding="utf-8")

    # 1) 复制核心前端代码、引擎依赖与 3D 乐园模型（排除 card.backup.json 与未引用历史冗余文件）
    for fname in ("index.html", "favicon.ico"):
        src_f = web_root / fname
        if src_f.is_file():
            shutil.copy2(src_f, out_dir / fname)

    for folder in ("src", "vendor", "assets"):
        src_d = web_root / folder
        if src_d.is_dir():
            dst_d = out_dir / folder
            shutil.copytree(src_d, dst_d, dirs_exist_ok=True)
            # 对 assets 内的所有图片执行去隐私元数据清洗
            for img_p in dst_d.rglob("*"):
                if img_p.is_file() and img_p.suffix.lower() in MIME_EXT.values():
                    img_p.write_bytes(strip_image_privacy(img_p.read_bytes(), img_p.suffix))

    # 2) 读取并写入开启了好友拆封模式 (`shareMode: true`) 的 card.json，且仅拷贝实际引用的定制照片与吉祥物
    card_data = card_override
    if card_data is None:
        cfile = web_root / "card.json"
        card_data = json.loads(cfile.read_text(encoding="utf-8")) if cfile.is_file() else {}
    share_card = dict(card_data)
    share_card["shareMode"] = True

    def copy_referenced_asset(rel_url: str) -> str:
        rel = _safe_web_rel(web_root, rel_url)
        if not rel:
            return ""
        src_p = web_root / rel
        dst_p = out_dir / rel
        dst_p.parent.mkdir(parents=True, exist_ok=True)
        raw = src_p.read_bytes()
        if src_p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            raw = strip_image_privacy(raw, src_p.suffix)
        dst_p.write_bytes(raw)
        return f"./{rel}"

    if share_card.get("avatarPhoto"):
        share_card["avatarPhoto"] = copy_referenced_asset(share_card["avatarPhoto"])

    clean_photos = []
    for p in share_card.get("photos") or []:
        src_u = p.get("src") if isinstance(p, dict) else p
        copied_src = copy_referenced_asset(src_u)
        if not copied_src:
            continue
        item = {"src": copied_src, "caption": (p.get("caption") if isinstance(p, dict) else "") or ""}
        th_u = p.get("thumb") if isinstance(p, dict) else ""
        if th_u:
            copied_th = copy_referenced_asset(th_u)
            if copied_th:
                item["thumb"] = copied_th
        clean_photos.append(item)
    share_card["photos"] = clean_photos

    clean_minis = []
    for m in share_card.get("minis") or []:
        copied_m = copy_referenced_asset(m if isinstance(m, str) else m.get("src", ""))
        if copied_m:
            clean_minis.append(copied_m)
    share_card["minis"] = clean_minis

    (out_dir / "card.json").write_text(json.dumps(share_card, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3) 打包成单压缩包 (可直接上传 豆包网页发布 / Netlify Drop / Cloudflare Pages / EdgeOne)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fp in sorted(out_dir.rglob("*")):
            if fp.is_file() and fp.name != SHARE_MARKER and ".edgeone" not in fp.parts:
                zf.write(fp, fp.relative_to(out_dir).as_posix())

    size_mb = round(zip_path.stat().st_size / (1024 * 1024), 2)
    return {
        "shareDir": str(out_dir),
        "zipPath": str(zip_path),
        "zipName": zip_path.name,
        "zipSizeMB": size_mb,
        "photoCount": len(clean_photos),
    }


def detect_lan_ipv4_list():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127.") and not ip.startswith("169.254."):
            ips.append(ip)
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and not ip.startswith("169.254.") and ip not in ips:
                ips.append(ip)
    except Exception:
        pass
    return ips


def ensure_local_https_cert(lan_ips):
    """使用 cryptography 生成包含本机局域网 IP SAN 的自签名证书，让手机同 Wi-Fi 扫码可通过 HTTPS 开启前置摄像头手势！"""
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID

        cert_dir = Path(tempfile.gettempdir()) / "aurora_christmas_ssl"
        cert_dir.mkdir(parents=True, exist_ok=True)
        ip_tag = "_".join(ip.replace(".", "-") for ip in sorted(lan_ips)) or "local"
        cert_path = cert_dir / f"cert_{ip_tag}.pem"
        key_path = cert_dir / f"key_{ip_tag}.pem"
        if cert_path.is_file() and key_path.is_file():
            return cert_path, key_path

        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        subject = issuer = x509.Name(
            [
                x509.NameAttribute(NameOID.COMMON_NAME, lan_ips[0] if lan_ips else "localhost"),
                x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Aurora Wonderland 3D Local HTTPS"),
            ]
        )
        san_entries = [x509.DNSName("localhost"), x509.IPAddress(ip_address("127.0.0.1"))]
        for ip_str in lan_ips:
            try:
                san_entries.append(x509.IPAddress(ip_address(ip_str)))
            except Exception:
                pass

        now = datetime.now(timezone.utc)
        cert = (
            x509.CertificateBuilder()
            .subject_name(subject)
            .issuer_name(issuer)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=1))
            .not_valid_after(now + timedelta(days=825))
            .add_extension(x509.SubjectAlternativeName(san_entries), critical=False)
            .sign(key, hashes.SHA256())
        )
        cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        key_path.write_bytes(
            key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )
        return cert_path, key_path
    except Exception as exc:
        print(f"HTTPS_CERT_NOTE: {exc}", flush=True)
        return None, None


class ShareAwareHandler(SimpleHTTPRequestHandler):
    server_port = 8096
    https_port = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def log_message(self, format, *args):
        pass

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Accept-Ranges", "bytes")
        clean_p = (getattr(self, "path", "") or "").split("?")[0].lower()
        has_ver = "?v=" in (getattr(self, "path", "") or "")
        is_heavy_asset = clean_p.endswith(
            (".glb", ".gltf", ".wasm", ".task", ".png", ".jpg", ".jpeg", ".webp", ".ico", ".mp4", ".webm")
        ) or "/vendor/" in clean_p
        if is_heavy_asset or (has_ver and clean_p.endswith((".js", ".mjs", ".css"))):
            # 允许浏览器磁盘缓存与 V8 WebAssembly/JS 字节码编译缓存命中，每次重新打开零重复解码！
            self.send_header("Cache-Control", "public, max-age=86400")
        else:
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def copyfile(self, source, outputfile):
        try:
            shutil.copyfileobj(source, outputfile, length=262144)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def _send_json(self, status: int, data: dict):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        clean_path = self.path.split("?")[0]
        if clean_path == "/__heartbeat":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ok")
            return
        if clean_path == "/__card/ping":
            ips = detect_lan_ipv4_list()
            lan_urls = [f"http://{ip}:{self.server_port}/?share=1" for ip in ips]
            https_urls = (
                [f"https://{ip}:{self.https_port}/?share=1" for ip in ips]
                if self.https_port > 0
                else []
            )
            return self._send_json(
                200,
                {
                    "ok": True,
                    "save": True,
                    "version": "22.0",
                    "httpPort": self.server_port,
                    "httpsPort": self.https_port,
                    "lanUrls": lan_urls,
                    "httpsLanUrls": https_urls,
                },
            )
        if clean_path == "/__card/download_share.zip" and SHARE_ZIP_PATH.is_file():
            raw = SHARE_ZIP_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Content-Disposition", 'attachment; filename="aurora_christmas_share_web.zip"')
            self.end_headers()
            self.wfile.write(raw)
            return

        range_hdr = self.headers.get("Range")
        if range_hdr and range_hdr.lower().startswith("bytes="):
            local_p = Path(self.translate_path(self.path))
            if local_p.is_file():
                fsize = local_p.stat().st_size
                spec = range_hdr[6:].split(",")[0].strip()
                if "-" in spec and fsize > 0:
                    s_str, e_str = spec.split("-", 1)
                    try:
                        if s_str.strip():
                            start = int(s_str.strip())
                            end = min(fsize - 1, int(e_str.strip())) if e_str.strip() else fsize - 1
                        else:
                            suffix = int(e_str.strip())
                            start = max(0, fsize - suffix)
                            end = fsize - 1
                        if 0 <= start <= end < fsize:
                            send_len = end - start + 1
                            ctype = self.guess_type(str(local_p))
                            self.send_response(206)
                            self.send_header("Content-Type", ctype)
                            self.send_header("Content-Range", f"bytes {start}-{end}/{fsize}")
                            self.send_header("Content-Length", str(send_len))
                            self.end_headers()
                            try:
                                with local_p.open("rb") as fp:
                                    fp.seek(start)
                                    rem = send_len
                                    while rem > 0:
                                        chunk = fp.read(min(262144, rem))
                                        if not chunk:
                                            break
                                        self.wfile.write(chunk)
                                        rem -= len(chunk)
                            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                                pass
                            return
                    except ValueError:
                        pass
        return super().do_GET()

    def do_POST(self):
        clean_path = self.path.split("?")[0]
        if clean_path not in ("/__card/save", "/__card/export_share"):
            return self._send_json(404, {"ok": False, "error": "未知接口"})

        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_POST_BYTES:
            return self._send_json(413, {"ok": False, "error": "请求体积超出限制或为空"})

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            saved_card = save_card_payload_to_web(WEB_DIR, payload)
            if clean_path == "/__card/save":
                return self._send_json(
                    200,
                    {
                        "ok": True,
                        "photoCount": len(saved_card.get("photos") or []),
                        "card": saved_card,
                    },
                )
            info = build_clean_share_package(WEB_DIR, SHARE_OUT_DIR, SHARE_ZIP_PATH, saved_card)
            return self._send_json(
                200,
                {
                    "ok": True,
                    **info,
                    "downloadUrl": f"/__card/download_share.zip?t={int(time.time())}",
                },
            )
        except Exception as exc:
            return self._send_json(500, {"ok": False, "error": str(exc)})


def main():
    parser = argparse.ArgumentParser(description="极光圣诞奇幻乐园 3D — 预览与分享网页打包服务")
    parser.add_argument("--port", type=int, default=8096, help="HTTP 监听端口 (默认 8096)")
    parser.add_argument("--https-port", type=int, default=8443, help="HTTPS 监听端口，供手机局域网开启摄像头手势 (默认 8443)")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址 (默认 0.0.0.0 支持同 Wi-Fi 手机扫码)")
    parser.add_argument("--export-only", action="store_true", help="仅从当前 web/ 构建分享网页包并退出")
    args = parser.parse_args()

    if args.export_only:
        info = build_clean_share_package(WEB_DIR, SHARE_OUT_DIR, SHARE_ZIP_PATH)
        print(f"SHARE_DIR: {info['shareDir']}")
        print(f"SHARE_ZIP: {info['zipPath']} ({info['zipSizeMB']} MB)")
        return

    ShareAwareHandler.server_port = args.port
    lan_ips = detect_lan_ipv4_list()

    cert_path, key_path = ensure_local_https_cert(lan_ips)
    if cert_path and key_path:
        for hp in range(args.https_port, args.https_port + 12):
            try:
                https_srv = ThreadingHTTPServer((args.host, hp), ShareAwareHandler)
                ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
                https_srv.socket = ctx.wrap_socket(https_srv.socket, server_side=True)
                ShareAwareHandler.https_port = hp
                t = threading.Thread(target=https_srv.serve_forever, daemon=True)
                t.start()
                break
            except OSError:
                continue

    srv = ThreadingHTTPServer((args.host, args.port), ShareAwareHandler)
    print(f"LOCAL_URL: http://localhost:{args.port}/?v=364", flush=True)
    for ip in lan_ips:
        print(f"MOBILE_LAN_URL: http://{ip}:{args.port}/?share=1", flush=True)
        if ShareAwareHandler.https_port > 0:
            print(f"MOBILE_HTTPS_CAMERA_URL: https://{ip}:{ShareAwareHandler.https_port}/?share=1", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
