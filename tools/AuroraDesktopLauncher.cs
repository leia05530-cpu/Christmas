using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

[assembly: AssemblyTitle("极光圣诞夜 · 奇幻游乐园 3D")]
[assembly: AssemblyDescription("极光圣诞夜 · 奇幻游乐园 3D 独立桌面启动器")]
[assembly: AssemblyProduct("Aurora Wonderland 3D Desktop Edition")]
[assembly: AssemblyVersion("31.0.0.0")]

namespace AuroraNoelDesktop
{
    static class Program
    {
        [DllImport("user32.dll")]
        private static extern bool SetProcessDPIAware();

        private static string _appBaseDir;
        private static string _webRoot;
        private static string _shareZipPath;
        private static int _boundPort = 18096;
        private static TcpListener _listener;
        private static volatile bool _running = true;
        private static long _lastHeartbeatTicks = DateTime.UtcNow.Ticks;
        private static volatile bool _clientConnectedOnce = false;

        private static readonly Dictionary<string, string> MimeTypes = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            { ".html", "text/html; charset=utf-8" },
            { ".htm", "text/html; charset=utf-8" },
            { ".js", "text/javascript; charset=utf-8" },
            { ".mjs", "text/javascript; charset=utf-8" },
            { ".css", "text/css; charset=utf-8" },
            { ".json", "application/json; charset=utf-8" },
            { ".glb", "model/gltf-binary" },
            { ".gltf", "model/gltf+json" },
            { ".png", "image/png" },
            { ".jpg", "image/jpeg" },
            { ".jpeg", "image/jpeg" },
            { ".webp", "image/webp" },
            { ".svg", "image/svg+xml" },
            { ".ico", "image/x-icon" },
            { ".wasm", "application/wasm" },
            { ".task", "application/octet-stream" },
            { ".mp3", "audio/mpeg" },
            { ".mp4", "video/mp4" },
            { ".webm", "video/webm" },
            { ".wav", "audio/wav" },
            { ".txt", "text/plain; charset=utf-8" }
        };

        [STAThread]
        static void Main(string[] args)
        {
            try { SetProcessDPIAware(); } catch { }

            string exeDir = AppDomain.CurrentDomain.BaseDirectory;
            _appBaseDir = Path.GetFullPath(exeDir);
            string candidateWeb = Path.Combine(exeDir, "web");
            if (!Directory.Exists(candidateWeb))
            {
                string parentWeb = Path.GetFullPath(Path.Combine(exeDir, "..", "web"));
                if (Directory.Exists(parentWeb))
                {
                    candidateWeb = parentWeb;
                    _appBaseDir = Path.GetFullPath(Path.Combine(exeDir, ".."));
                }
            }

            if (!Directory.Exists(candidateWeb) || !File.Exists(Path.Combine(candidateWeb, "index.html")))
            {
                MessageBox.Show(
                    "未找到 3D 场景资源目录 (web\\index.html)。\n请保持【极光圣诞夜3D.exe】与【web】文件夹位于同一目录内再双击运行。",
                    "极光圣诞夜 3D — 资源目录缺失",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning
                );
                return;
            }

            _webRoot = Path.GetFullPath(candidateWeb);
            _shareZipPath = Path.Combine(_appBaseDir, "极光圣诞分享网页.zip");

            int port = BindAvailablePort();
            if (port <= 0)
            {
                MessageBox.Show(
                    "无法绑定本地端口启动内置 3D 引擎服务，请检查系统网络设置。",
                    "极光圣诞夜 3D — 启动失败",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }
            _boundPort = port;

            Thread serverThread = new Thread(AcceptLoop);
            serverThread.IsBackground = true;
            serverThread.Start();

            string appUrl = string.Format("http://127.0.0.1:{0}/?desktop=1&v=364", port);
            Process appProc = LaunchStandaloneAppWindow(appUrl);

            DateTime startUtc = DateTime.UtcNow;
            while (_running)
            {
                Thread.Sleep(1000);
                double elapsedFromStart = (DateTime.UtcNow - startUtc).TotalSeconds;
                DateTime lastBeat = new DateTime(Interlocked.Read(ref _lastHeartbeatTicks), DateTimeKind.Utc);
                double sinceBeat = (DateTime.UtcNow - lastBeat).TotalSeconds;

                bool procAlive = false;
                if (appProc != null)
                {
                    try { procAlive = !appProc.HasExited; } catch { procAlive = false; }
                }

                if (!procAlive)
                {
                    if (_clientConnectedOnce && sinceBeat > 16.0) break;
                    if (!_clientConnectedOnce && elapsedFromStart > 45.0) break;
                }
            }

            _running = false;
            try { _listener.Stop(); } catch { }
        }

        private static int BindAvailablePort()
        {
            int[] preferred = new int[] { 18096, 28096, 38096, 0 };
            // 优先绑定 127.0.0.1:18096，既保证零防火墙弹窗，又锁定稳定 Origin 使浏览器 D3D11 着色器缓存与磁盘缓存每次打开 100% 命中！
            foreach (int p in preferred)
            {
                try
                {
                    TcpListener l = new TcpListener(IPAddress.Loopback, p);
                    l.Start();
                    _listener = l;
                    return ((IPEndPoint)l.LocalEndpoint).Port;
                }
                catch { }
            }
            return -1;
        }

        private static List<string> DetectLanShareUrls()
        {
            List<string> urls = new List<string>();
            try
            {
                IPAddress[] addrs = Dns.GetHostAddresses(Dns.GetHostName());
                foreach (IPAddress ip in addrs)
                {
                    if (ip.AddressFamily == AddressFamily.InterNetwork && !IPAddress.IsLoopback(ip))
                    {
                        string s = ip.ToString();
                        if (!s.StartsWith("169.254."))
                        {
                            urls.Add(string.Format("http://{0}:{1}/?share=1", s, _boundPort));
                        }
                    }
                }
            }
            catch { }
            return urls;
        }

        private static Process LaunchStandaloneAppWindow(string url)
        {
            string[] browsers = new string[]
            {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Google\Chrome\Application\chrome.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86), @"Microsoft\Edge\Application\msedge.exe"),
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), @"Microsoft\Edge\Application\msedge.exe")
            };

            string profileDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AuroraWonderland3D_App_Profile");
            try { Directory.CreateDirectory(profileDir); } catch { }

            foreach (string bPath in browsers)
            {
                if (!string.IsNullOrEmpty(bPath) && File.Exists(bPath))
                {
                    try
                    {
                        ProcessStartInfo psi = new ProcessStartInfo();
                        psi.FileName = bPath;
                        psi.Arguments = string.Format(
                            "--app=\"{0}\" --window-size=1440,900 --user-data-dir=\"{1}\" --no-first-run --no-default-browser-check --enable-gpu-rasterization --ignore-gpu-blocklist --disable-features=msEdgeSidebarV2,Translate,CalculateNativeWinOcclusion --autoplay-policy=no-user-gesture-required",
                            url,
                            profileDir
                        );
                        psi.UseShellExecute = false;
                        psi.CreateNoWindow = true;
                        return Process.Start(psi);
                    }
                    catch { }
                }
            }

            try { Process.Start(new ProcessStartInfo(url) { UseShellExecute = true }); } catch { }
            return null;
        }

        private static void AcceptLoop()
        {
            while (_running)
            {
                try
                {
                    TcpClient client = _listener.AcceptTcpClient();
                    ThreadPool.QueueUserWorkItem(HandleClient, client);
                }
                catch
                {
                    if (!_running) break;
                }
            }
        }

        private static string ReadHttpHeaderBlock(NetworkStream stream, out int contentLength, out string rangeHeader)
        {
            contentLength = 0;
            rangeHeader = null;
            MemoryStream ms = new MemoryStream();
            int b;
            int matchState = 0;
            while (ms.Length < 65536 && (b = stream.ReadByte()) != -1)
            {
                ms.WriteByte((byte)b);
                if ((matchState == 0 && b == '\r') ||
                    (matchState == 1 && b == '\n') ||
                    (matchState == 2 && b == '\r') ||
                    (matchState == 3 && b == '\n'))
                {
                    matchState++;
                    if (matchState == 4) break;
                }
                else
                {
                    matchState = (b == '\r') ? 1 : 0;
                }
            }
            string headerText = Encoding.UTF8.GetString(ms.ToArray());
            string[] lines = headerText.Split(new string[] { "\r\n" }, StringSplitOptions.RemoveEmptyEntries);
            if (lines.Length == 0) return null;
            for (int i = 1; i < lines.Length; i++)
            {
                if (lines[i].StartsWith("Content-Length:", StringComparison.OrdinalIgnoreCase))
                {
                    int cl;
                    if (int.TryParse(lines[i].Substring(15).Trim(), out cl) && cl > 0)
                    {
                        contentLength = cl;
                    }
                }
                else if (lines[i].StartsWith("Range:", StringComparison.OrdinalIgnoreCase))
                {
                    rangeHeader = lines[i].Substring(6).Trim();
                }
            }
            return lines[0];
        }

        private static byte[] ReadExactBytes(NetworkStream stream, int count)
        {
            byte[] data = new byte[count];
            int offset = 0;
            while (offset < count)
            {
                int r = stream.Read(data, offset, count - offset);
                if (r <= 0) break;
                offset += r;
            }
            return data;
        }

        private static void HandleClient(object state)
        {
            TcpClient client = (TcpClient)state;
            try
            {
                client.NoDelay = true;
                client.ReceiveTimeout = 30000;
                client.SendTimeout = 180000;
                using (NetworkStream stream = client.GetStream())
                {
                    int contentLength;
                    string rangeHeader;
                    string requestLine = ReadHttpHeaderBlock(stream, out contentLength, out rangeHeader);
                    if (string.IsNullOrEmpty(requestLine)) return;

                    string[] parts = requestLine.Split(' ');
                    if (parts.Length < 2) return;

                    string method = parts[0].ToUpperInvariant();
                    string rawTarget = parts[1];
                    int qIdx = rawTarget.IndexOf('?');
                    if (qIdx >= 0) rawTarget = rawTarget.Substring(0, qIdx);

                    Interlocked.Exchange(ref _lastHeartbeatTicks, DateTime.UtcNow.Ticks);
                    _clientConnectedOnce = true;

                    if (rawTarget == "/__heartbeat")
                    {
                        WriteSimpleResponse(stream, "200 OK", "text/plain; charset=utf-8", Encoding.UTF8.GetBytes("ok"));
                        return;
                    }
                    if (rawTarget == "/__close")
                    {
                        WriteSimpleResponse(stream, "200 OK", "text/plain; charset=utf-8", Encoding.UTF8.GetBytes("bye"));
                        _running = false;
                        try { _listener.Stop(); } catch { }
                        return;
                    }
                    if (rawTarget == "/__card/ping")
                    {
                        JavaScriptSerializer jss = new JavaScriptSerializer();
                        Dictionary<string, object> resp = new Dictionary<string, object>();
                        resp["ok"] = true;
                        resp["save"] = true;
                        resp["lanUrls"] = DetectLanShareUrls();
                        WriteSimpleResponse(stream, "200 OK", "application/json; charset=utf-8", Encoding.UTF8.GetBytes(jss.Serialize(resp)));
                        return;
                    }
                    if (rawTarget == "/__card/download_share.zip" && File.Exists(_shareZipPath))
                    {
                        byte[] zipBytes = File.ReadAllBytes(_shareZipPath);
                        string hdr = string.Format(
                            "HTTP/1.1 200 OK\r\nContent-Type: application/zip\r\nContent-Length: {0}\r\nContent-Disposition: attachment; filename=\"aurora_christmas_share_web.zip\"\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",
                            zipBytes.Length
                        );
                        byte[] hb = Encoding.ASCII.GetBytes(hdr);
                        stream.Write(hb, 0, hb.Length);
                        stream.Write(zipBytes, 0, zipBytes.Length);
                        stream.Flush();
                        return;
                    }
                    if (method == "POST" && (rawTarget == "/__card/save" || rawTarget == "/__card/export_share"))
                    {
                        HandleCardPost(stream, rawTarget, contentLength);
                        return;
                    }

                    string relPath = Uri.UnescapeDataString(rawTarget).TrimStart('/');
                    if (string.IsNullOrEmpty(relPath)) relPath = "index.html";
                    relPath = relPath.Replace('/', Path.DirectorySeparatorChar);

                    string fullPath = Path.GetFullPath(Path.Combine(_webRoot, relPath));
                    if (!fullPath.StartsWith(_webRoot, StringComparison.OrdinalIgnoreCase) || !File.Exists(fullPath))
                    {
                        WriteSimpleResponse(stream, "404 Not Found", "text/plain; charset=utf-8", Encoding.UTF8.GetBytes("404 Not Found"));
                        return;
                    }

                    string ext = Path.GetExtension(fullPath);
                    string mime;
                    if (!MimeTypes.TryGetValue(ext, out mime)) mime = "application/octet-stream";

                    FileInfo fi = new FileInfo(fullPath);
                    long len = fi.Length;
                    bool isNoCache = ext.Equals(".html", StringComparison.OrdinalIgnoreCase) ||
                                     ext.Equals(".htm", StringComparison.OrdinalIgnoreCase) ||
                                     ext.Equals(".json", StringComparison.OrdinalIgnoreCase);
                    string cacheHeader = isNoCache ? "no-cache" : "public, max-age=31536000";

                    long rangeStart = 0;
                    long rangeEnd = len - 1;
                    bool isPartial = false;
                    if (!string.IsNullOrEmpty(rangeHeader) && len > 0 && rangeHeader.StartsWith("bytes=", StringComparison.OrdinalIgnoreCase))
                    {
                        string spec = rangeHeader.Substring(6).Split(',')[0].Trim();
                        int dash = spec.IndexOf('-');
                        if (dash >= 0)
                        {
                            string sPart = spec.Substring(0, dash).Trim();
                            string ePart = spec.Substring(dash + 1).Trim();
                            long parsedStart, parsedEnd;
                            if (sPart.Length > 0 && long.TryParse(sPart, out parsedStart))
                            {
                                rangeStart = parsedStart;
                                if (ePart.Length > 0 && long.TryParse(ePart, out parsedEnd))
                                {
                                    rangeEnd = Math.Min(len - 1, parsedEnd);
                                }
                                isPartial = (rangeStart >= 0 && rangeStart < len && rangeEnd >= rangeStart);
                            }
                            else if (sPart.Length == 0 && ePart.Length > 0 && long.TryParse(ePart, out parsedEnd) && parsedEnd > 0)
                            {
                                rangeStart = Math.Max(0, len - parsedEnd);
                                rangeEnd = len - 1;
                                isPartial = true;
                            }
                        }
                    }

                    long sendLen = isPartial ? (rangeEnd - rangeStart + 1) : len;
                    string header = isPartial
                        ? string.Format(
                            "HTTP/1.1 206 Partial Content\r\nContent-Type: {0}\r\nContent-Length: {1}\r\nContent-Range: bytes {2}-{3}/{4}\r\nAccept-Ranges: bytes\r\nCache-Control: {5}\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n",
                            mime,
                            sendLen,
                            rangeStart,
                            rangeEnd,
                            len,
                            cacheHeader
                        )
                        : string.Format(
                            "HTTP/1.1 200 OK\r\nContent-Type: {0}\r\nContent-Length: {1}\r\nAccept-Ranges: bytes\r\nCache-Control: {2}\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n",
                            mime,
                            len,
                            cacheHeader
                        );
                    byte[] headerBytes = Encoding.ASCII.GetBytes(header);
                    stream.Write(headerBytes, 0, headerBytes.Length);

                    if (method != "HEAD" && sendLen > 0)
                    {
                        byte[] buf = new byte[65536];
                        using (FileStream fs = new FileStream(fullPath, FileMode.Open, FileAccess.Read, FileShare.Read))
                        {
                            if (isPartial && rangeStart > 0)
                            {
                                fs.Seek(rangeStart, SeekOrigin.Begin);
                            }
                            long remaining = sendLen;
                            while (remaining > 0)
                            {
                                int toRead = (int)Math.Min(buf.Length, remaining);
                                int read = fs.Read(buf, 0, toRead);
                                if (read <= 0) break;
                                stream.Write(buf, 0, read);
                                remaining -= read;
                            }
                        }
                    }
                    stream.Flush();
                }
            }
            catch { }
            finally
            {
                try { client.Close(); } catch { }
            }
        }

        private static byte[] StripJpegExif(byte[] data)
        {
            if (data == null || data.Length < 4 || data[0] != 0xFF || data[1] != 0xD8) return data;
            MemoryStream ms = new MemoryStream();
            ms.WriteByte(0xFF);
            ms.WriteByte(0xD8);
            int pos = 2;
            while (pos + 4 <= data.Length)
            {
                if (data[pos] != 0xFF) return data;
                byte m = data[pos + 1];
                if (m == 0xFF) { pos++; continue; }
                if (m == 0xDA)
                {
                    ms.Write(data, pos, data.Length - pos);
                    break;
                }
                if ((m >= 0xD0 && m <= 0xD9) || m == 0x01)
                {
                    ms.Write(data, pos, 2);
                    pos += 2;
                    continue;
                }
                int ln = (data[pos + 2] << 8) | data[pos + 3];
                if (pos + 2 + ln > data.Length) return data;
                if (m != 0xE1 && m != 0xED && m != 0xFE)
                {
                    ms.Write(data, pos, 2 + ln);
                }
                pos += 2 + ln;
            }
            return ms.ToArray();
        }

        private static byte[] DecodeImageDataUrl(string dataUrl, out string ext)
        {
            ext = ".jpg";
            int comma = dataUrl.IndexOf(',');
            if (comma < 0) throw new Exception("无效图片数据");
            string head = dataUrl.Substring(0, comma).ToLowerInvariant();
            if (head.Contains("image/png")) ext = ".png";
            else if (head.Contains("image/webp")) ext = ".webp";
            byte[] raw = Convert.FromBase64String(dataUrl.Substring(comma + 1));
            if (ext == ".jpg") raw = StripJpegExif(raw);
            return raw;
        }

        private static string SafeWebRel(string rel)
        {
            if (string.IsNullOrEmpty(rel)) return null;
            int q = rel.IndexOf('?');
            if (q >= 0) rel = rel.Substring(0, q);
            rel = rel.Trim().TrimStart('.', '/').Replace('\\', '/');
            if (string.IsNullOrEmpty(rel) || rel.Contains(":")) return null;
            string full = Path.GetFullPath(Path.Combine(_webRoot, rel.Replace('/', Path.DirectorySeparatorChar)));
            if (!full.StartsWith(_webRoot, StringComparison.OrdinalIgnoreCase) || !File.Exists(full)) return null;
            return full.Substring(_webRoot.Length).TrimStart(Path.DirectorySeparatorChar).Replace('\\', '/');
        }

        private static string WriteCardAsset(string subDir, string fileName, byte[] raw)
        {
            string dir = Path.Combine(_webRoot, subDir.Replace('/', Path.DirectorySeparatorChar));
            Directory.CreateDirectory(dir);
            File.WriteAllBytes(Path.Combine(dir, fileName), raw);
            return "./" + subDir + "/" + fileName;
        }

        private static string GetStr(Dictionary<string, object> d, string key, string fb)
        {
            object v;
            return (d != null && d.TryGetValue(key, out v) && v != null) ? v.ToString().Trim() : fb;
        }

        private static void HandleCardPost(NetworkStream stream, string target, int contentLength)
        {
            JavaScriptSerializer jss = new JavaScriptSerializer();
            jss.MaxJsonLength = int.MaxValue;
            try
            {
                if (contentLength <= 0 || contentLength > 260 * 1024 * 1024)
                    throw new Exception("提交内容为空或超过上限");

                byte[] bodyBytes = ReadExactBytes(stream, contentLength);
                Dictionary<string, object> payload = jss.Deserialize<Dictionary<string, object>>(Encoding.UTF8.GetString(bodyBytes));
                Dictionary<string, object> cardIn = payload.ContainsKey("card") ? payload["card"] as Dictionary<string, object> : new Dictionary<string, object>();

                string cardPath = Path.Combine(_webRoot, "card.json");
                if (File.Exists(cardPath))
                {
                    try { File.Copy(cardPath, Path.Combine(_webRoot, "card.backup.json"), true); } catch { }
                }

                string stamp = DateTime.Now.ToString("yyyyMMddHHmmss");
                Dictionary<string, object> cardOut = new Dictionary<string, object>();
                cardOut["title"] = GetStr(cardIn, "title", "Merry Christmas");
                cardOut["to"] = GetStr(cardIn, "to", "最珍贵的你");
                cardOut["from"] = GetStr(cardIn, "from", "");
                cardOut["message"] = GetStr(cardIn, "message", "");
                cardOut["date"] = GetStr(cardIn, "date", "2026.12.25");
                cardOut["theme"] = GetStr(cardIn, "theme", "emerald");
                cardOut["snowMode"] = GetStr(cardIn, "snowMode", "normal");
                cardOut["showCover"] = !cardIn.ContainsKey("showCover") || Convert.ToBoolean(cardIn["showCover"]);
                cardOut["shareMode"] = false;
                cardOut["includeBuiltinSanta"] = !cardIn.ContainsKey("includeBuiltinSanta") || Convert.ToBoolean(cardIn["includeBuiltinSanta"]);
                cardOut["includeBuiltinAvatar"] = !cardIn.ContainsKey("includeBuiltinAvatar") || Convert.ToBoolean(cardIn["includeBuiltinAvatar"]);
                cardOut["heroProfile"] = cardIn.ContainsKey("heroProfile") ? cardIn["heroProfile"] : null;

                string avData = GetStr(payload, "avatarPhoto", "");
                if (avData.StartsWith("data:"))
                {
                    string ext;
                    byte[] raw = DecodeImageDataUrl(avData, out ext);
                    cardOut["avatarPhoto"] = WriteCardAsset("card_data/avatar", "hero_" + stamp + ext, raw);
                }
                else
                {
                    string rel = SafeWebRel(avData);
                    cardOut["avatarPhoto"] = rel != null ? "./" + rel : "";
                }

                List<Dictionary<string, object>> photosOut = new List<Dictionary<string, object>>();
                ArrayList photosIn = payload.ContainsKey("photos") ? payload["photos"] as ArrayList : null;
                if (photosIn != null)
                {
                    for (int i = 0; i < photosIn.Count; i++)
                    {
                        Dictionary<string, object> p = photosIn[i] as Dictionary<string, object>;
                        if (p == null) continue;
                        string cap = GetStr(p, "caption", "");
                        string pData = GetStr(p, "data", "");
                        Dictionary<string, object> item = null;
                        if (pData.StartsWith("data:"))
                        {
                            string ext;
                            byte[] raw = DecodeImageDataUrl(pData, out ext);
                            item = new Dictionary<string, object>();
                            item["src"] = WriteCardAsset("card_data/photos", string.Format("p_{0}_{1:D3}{2}", stamp, i, ext), raw);
                            item["caption"] = cap;
                        }
                        else
                        {
                            string rel = SafeWebRel(GetStr(p, "src", ""));
                            if (rel != null)
                            {
                                item = new Dictionary<string, object>();
                                item["src"] = "./" + rel;
                                item["caption"] = cap;
                            }
                        }
                        if (item == null) continue;

                        string th = GetStr(p, "thumb", "");
                        if (th.StartsWith("data:"))
                        {
                            try
                            {
                                string textExt;
                                byte[] traw = DecodeImageDataUrl(th, out textExt);
                                item["thumb"] = WriteCardAsset("card_data/photos/thumbs", string.Format("th_{0}_{1:D3}{2}", stamp, i, textExt), traw);
                            }
                            catch { }
                        }
                        else
                        {
                            string trel = SafeWebRel(th);
                            if (trel != null) item["thumb"] = "./" + trel;
                        }
                        photosOut.Add(item);
                    }
                }
                cardOut["photos"] = photosOut;

                List<string> minisOut = new List<string>();
                ArrayList minisIn = payload.ContainsKey("minis") ? payload["minis"] as ArrayList : null;
                if (minisIn != null)
                {
                    for (int i = 0; i < minisIn.Count; i++)
                    {
                        Dictionary<string, object> m = minisIn[i] as Dictionary<string, object>;
                        if (m != null)
                        {
                            string mData = GetStr(m, "data", "");
                            if (mData.StartsWith("data:"))
                            {
                                string ext;
                                byte[] raw = DecodeImageDataUrl(mData, out ext);
                                minisOut.Add(WriteCardAsset("card_data/mini", string.Format("m_{0}_{1:D2}{2}", stamp, i, ext), raw));
                            }
                            else
                            {
                                string rel = SafeWebRel(GetStr(m, "src", ""));
                                if (rel != null) minisOut.Add("./" + rel);
                            }
                        }
                    }
                }
                cardOut["minis"] = minisOut;

                File.WriteAllText(cardPath, jss.Serialize(cardOut), Encoding.UTF8);

                if (target == "/__card/save")
                {
                    Dictionary<string, object> okResp = new Dictionary<string, object>();
                    okResp["ok"] = true;
                    okResp["photoCount"] = photosOut.Count;
                    WriteSimpleResponse(stream, "200 OK", "application/json; charset=utf-8", Encoding.UTF8.GetBytes(jss.Serialize(okResp)));
                    return;
                }

                // 构建独立分享网页包 (极光圣诞分享网页/ + 极光圣诞分享网页.zip)
                string shareDir = Path.Combine(_appBaseDir, "极光圣诞分享网页");
                if (Directory.Exists(shareDir)) Directory.Delete(shareDir, true);
                Directory.CreateDirectory(shareDir);

                foreach (string fn in new string[] { "index.html", "favicon.ico" })
                {
                    string sf = Path.Combine(_webRoot, fn);
                    if (File.Exists(sf)) File.Copy(sf, Path.Combine(shareDir, fn), true);
                }
                foreach (string fd in new string[] { "src", "vendor", "assets", "card_data" })
                {
                    string sd = Path.Combine(_webRoot, fd);
                    if (Directory.Exists(sd)) CopyDirectoryRecursive(sd, Path.Combine(shareDir, fd));
                }

                cardOut["shareMode"] = true;
                File.WriteAllText(Path.Combine(shareDir, "card.json"), jss.Serialize(cardOut), Encoding.UTF8);

                if (File.Exists(_shareZipPath)) File.Delete(_shareZipPath);
                ZipFile.CreateFromDirectory(shareDir, _shareZipPath, CompressionLevel.Optimal, false);

                double mb = Math.Round(new FileInfo(_shareZipPath).Length / (1024.0 * 1024.0), 2);
                Dictionary<string, object> expResp = new Dictionary<string, object>();
                expResp["ok"] = true;
                expResp["shareDir"] = shareDir;
                expResp["zipName"] = "极光圣诞分享网页.zip";
                expResp["zipSizeMB"] = mb;
                expResp["downloadUrl"] = "/__card/download_share.zip?t=" + stamp;
                WriteSimpleResponse(stream, "200 OK", "application/json; charset=utf-8", Encoding.UTF8.GetBytes(jss.Serialize(expResp)));
            }
            catch (Exception ex)
            {
                Dictionary<string, object> errResp = new Dictionary<string, object>();
                errResp["ok"] = false;
                errResp["error"] = ex.Message;
                WriteSimpleResponse(stream, "500 Internal Server Error", "application/json; charset=utf-8", Encoding.UTF8.GetBytes(jss.Serialize(errResp)));
            }
        }

        private static void CopyDirectoryRecursive(string srcDir, string dstDir)
        {
            Directory.CreateDirectory(dstDir);
            foreach (string file in Directory.GetFiles(srcDir))
            {
                string dstFile = Path.Combine(dstDir, Path.GetFileName(file));
                if (file.EndsWith(".jpg", StringComparison.OrdinalIgnoreCase) || file.EndsWith(".jpeg", StringComparison.OrdinalIgnoreCase))
                {
                    File.WriteAllBytes(dstFile, StripJpegExif(File.ReadAllBytes(file)));
                }
                else
                {
                    File.Copy(file, dstFile, true);
                }
            }
            foreach (string dir in Directory.GetDirectories(srcDir))
            {
                CopyDirectoryRecursive(dir, Path.Combine(dstDir, Path.GetFileName(dir)));
            }
        }

        private static void WriteSimpleResponse(NetworkStream stream, string status, string contentType, byte[] body)
        {
            string header = string.Format(
                "HTTP/1.1 {0}\r\nContent-Type: {1}\r\nContent-Length: {2}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",
                status,
                contentType,
                body.Length
            );
            byte[] hb = Encoding.ASCII.GetBytes(header);
            stream.Write(hb, 0, hb.Length);
            if (body.Length > 0) stream.Write(body, 0, body.Length);
            stream.Flush();
        }
    }
}
