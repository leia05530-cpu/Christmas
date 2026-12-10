/**
 * 3D 充气照片吉祥物引擎 v17.0 (mini_mascot.js)
 * 学习借鉴并适配自 YT-smart/christmas-card-skill (MIT License) 的招牌玩法：
 * 1. 自动从四周漫水填充抠图 -> 2D 距离场计算 -> 正反面圆润充气 3D 网格缝合 + 照片贴图
 * 2. 自动搭建 11 骨骼蒙皮骨架 (root / spine / head / 左右大臂小臂 / 左右大腿小腿)
 * 3. 内置 10+ 种鲜活人格动作：
 *    刀马舞 (daoma + 扎马步 squat + 高抬腿 knees)、鼓掌 (clap)、小飞机盘旋 (plane)、
 *    躺地蹬腿打滚 (tantrum)、挠头 (scratch)、跺脚生气 (angry)、张开双臂转圈 (spread)、
 *    坐地晃脚 (sit)、双人击掌欢呼 (highfive)、弯腰戳一戳 (poke)、站立挥手 (idle)
 * 4. 支持点击原地后空翻蹦跳 (tap)、按住拎到半空乱蹬腿挥手 (drag) 与松手抛落弹跳挤压回弹 (fall)！
 * 5. 支持“虚线小人模板对齐 + 只有头像自动补齐红毛衣身体 (fillMascotBody)”
 */
import * as THREE from 'three';
import { toAppCoords, toAppNDC } from './viewport.js?v=38.1';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const sstep = (a, b, x) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const lerp = (a, b, t) => a + (b - a) * t;

function mkCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return c;
}

/* ---------- 标准 Q 版大头虚线小人模板 (3:4 画布，坐标 0~1) ---------- */
export const MASCOT_TEMPLATE = {
  aspect: 0.75,
  joints: {
    neck: 0.505,
    armTop: 0.495,
    armBot: 0.60,
    crotch: 0.82,
    shL: { x: 0.30, y: 0.548 },
    shR: { x: 0.70, y: 0.548 },
    handL: { x: 0.035, y: 0.548 },
    handR: { x: 0.965, y: 0.548 },
    hipL: { x: 0.39, y: 0.82 },
    hipR: { x: 0.61, y: 0.82 },
    footL: { x: 0.39, y: 0.975 },
    footR: { x: 0.61, y: 0.975 },
  },
  path(ctx, W, H) {
    const rr = (x0, y0, x1, y1, r) => {
      const rw = (x1 - x0) * W;
      const rh = (y1 - y0) * H;
      const rad = Math.min(r * W, rw * 0.5, rh * 0.5);
      if (ctx.roundRect) {
        ctx.roundRect(x0 * W, y0 * H, rw, rh, rad);
      } else {
        ctx.rect(x0 * W, y0 * H, rw, rh);
      }
    };
    ctx.beginPath();
    ctx.ellipse(0.5 * W, 0.29 * H, 0.3 * W, 0.255 * H, 0, 0, Math.PI * 2);
    rr(0.02, 0.505, 0.98, 0.592, 0.04);
    rr(0.285, 0.49, 0.715, 0.83, 0.06);
    rr(0.30, 0.79, 0.485, 0.985, 0.04);
    rr(0.515, 0.79, 0.70, 0.985, 0.04);
  },
};

export function loadMascotImage(src) {
  if (src && (src instanceof HTMLCanvasElement || (src instanceof HTMLImageElement && src.complete && src.naturalWidth > 0))) {
    return Promise.resolve(src);
  }
  return new Promise((res, rej) => {
    const im = new Image();
    im.crossOrigin = 'anonymous';
    im.onload = () => res(im);
    im.onerror = rej;
    im.src = src;
  });
}

const pxIsBg = (d, i) => {
  const mn = Math.min(d[i], d[i + 1], d[i + 2]);
  const mx = Math.max(d[i], d[i + 1], d[i + 2]);
  return d[i + 3] < 128 || (mn > 236 && mx - mn < 16);
};

export function isTorsoMostlyEmpty(c) {
  const W = c.width;
  const H = c.height;
  const d = c.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, W, H).data;
  const st = Math.max(1, Math.round(W / 150));
  let n = 0;
  let k = 0;
  for (let v = Math.round(0.60 * H); v < 0.80 * H; v += st) {
    for (let u = Math.round(0.31 * W); u < 0.69 * W; u += st) {
      n++;
      if (!pxIsBg(d, (v * W + u) * 4)) k++;
    }
  }
  return k / Math.max(1, n) < 0.35;
}

export function drawDefaultMascotBody(g, W, H, sweater) {
  const gr = g.createLinearGradient(0, 0, W, 0);
  gr.addColorStop(0, '#f6f1e8');
  gr.addColorStop(0.5, '#efe8dc');
  gr.addColorStop(1, '#e4dacb');
  g.fillStyle = gr;
  MASCOT_TEMPLATE.path(g, W, H);
  g.fill();
  if (sweater) {
    const r = g.createLinearGradient(0.285 * W, 0, 0.715 * W, 0);
    r.addColorStop(0, '#dc3c35');
    r.addColorStop(1, '#ae1f1c');
    g.save();
    g.beginPath();
    if (g.roundRect) g.roundRect(0.285 * W, 0.49 * H, 0.43 * W, 0.34 * H, 0.06 * W);
    else g.rect(0.285 * W, 0.49 * H, 0.43 * W, 0.34 * H);
    g.clip();
    g.fillStyle = r;
    g.fillRect(0, 0, W, H);
    // 暖白毛绒下摆与领边 + 金扣子
    g.fillStyle = '#f6f1e8';
    g.fillRect(0.28 * W, 0.785 * H, 0.44 * W, 0.052 * H);
    g.fillStyle = '#ebbd52';
    for (const y of [0.60, 0.67, 0.74]) {
      g.beginPath();
      g.arc(0.5 * W, y * H, W * 0.017, 0, Math.PI * 2);
      g.fill();
    }
    g.restore();
  }
}

export function fillMascotBody(c, overlay = false) {
  const W = c.width;
  const H = c.height;
  const x = c.getContext('2d', { willReadFrequently: true });
  const im = x.getImageData(0, 0, W, H);
  const d = im.data;
  const b = mkCanvas(W, H);
  const g = b.getContext('2d', { willReadFrequently: true });
  drawDefaultMascotBody(g, W, H, isTorsoMostlyEmpty(c));
  const bd = g.getImageData(0, 0, W, H).data;
  const out = overlay ? new ImageData(W, H) : im;
  const o = out.data;
  let n = 0;
  for (let i = 0; i < d.length; i += 4) {
    const a = bd[i + 3] / 255;
    if (a < 0.03 || !pxIsBg(d, i)) continue;
    n++;
    for (let ch = 0; ch < 3; ch++) {
      o[i + ch] = bd[i + ch] * a + 255 * (1 - a);
    }
    o[i + 3] = overlay ? Math.round(a * 255) : 255;
  }
  if (!n) return overlay ? null : c;
  if (!overlay) {
    x.putImageData(im, 0, 0);
    return c;
  }
  const oc = mkCanvas(W, H);
  oc.getContext('2d').putImageData(out, 0, 0);
  return oc;
}

/**
 * 自动识别人像自拍/生活照中的【人脸+头发】核心包围框（排除头顶树冠、天空或远处街道背景）
 * 返回原图坐标系下的 { fcx, fcy, fw, fh }
 */
export function detectPortraitHeadBox(im) {
  const iw = im.naturalWidth || im.width || 480;
  const ih = im.naturalHeight || im.height || 640;
  const k = 160 / Math.max(iw, ih);
  const w = Math.max(16, Math.round(iw * k));
  const h = Math.max(16, Math.round(ih * k));
  const c = mkCanvas(w, h);
  const x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(im, 0, 0, w, h);

  let data;
  try {
    data = x.getImageData(0, 0, w, h).data;
  } catch (_e) {
    return { fcx: iw * 0.5, fcy: ih * 0.42, fw: iw * 0.65, fh: ih * 0.62 };
  }

  // 1) 若是白底/透明底全身小人图，优先取前景整体上端头部区
  let bgCnt = 0;
  for (let i = 0; i < w * h; i++) {
    if (pxIsBg(data, i * 4)) bgCnt++;
  }
  if (bgCnt > w * h * 0.32) {
    let x0 = w, x1 = 0, y0 = h, y1 = 0;
    for (let v = 0; v < h; v++) {
      for (let u = 0; u < w; u++) {
        if (!pxIsBg(data, (v * w + u) * 4)) {
          x0 = Math.min(x0, u);
          x1 = Math.max(x1, u);
          y0 = Math.min(y0, v);
          y1 = Math.max(y1, v);
        }
      }
    }
    if (x1 > x0 && y1 > y0) {
      const boxH = y1 - y0;
      const headBot = Math.min(y1, y0 + boxH * 0.54);
      return {
        fcx: ((x0 + x1) * 0.5) / k,
        fcy: ((y0 + headBot) * 0.5) / k,
        fw: Math.max(boxH * 0.52, (x1 - x0) * 0.68) / k,
        fh: (headBot - y0) / k,
      };
    }
  }

  // 2) 实拍背景人像：基于水平中央带暖肤色像素分位数定位面部（严格排除两侧暖黄外墙/路灯柱），再向上覆盖蓬松头发！
  const xs = [];
  const ys = [];
  for (let v = Math.round(h * 0.30); v < Math.round(h * 0.88); v++) {
    for (let u = Math.round(w * 0.24); u < Math.round(w * 0.76); u++) {
      const o = (v * w + u) * 4;
      const r = data[o];
      const g = data[o + 1];
      const b = data[o + 2];
      const lum = 0.299 * r + 0.587 * g + 0.114 * b;
      // 真实人脸暖蜜桃肤色判据（R 明显高于 G，排除暖黄墙壁 R≈G）
      const isSkin =
        r > 135 &&
        g > 82 &&
        b > 62 &&
        r > g + 18 &&
        g > b + 4 &&
        r - b >= 28 &&
        r - b <= 105 &&
        lum < 224;
      if (isSkin) {
        const cxWeight = Math.abs(u / w - 0.5) < 0.18 ? 3 : 1;
        for (let rep = 0; rep < cxWeight; rep++) {
          xs.push(u);
          ys.push(v);
        }
      }
    }
  }

  if (xs.length >= 20) {
    xs.sort((a, b) => a - b);
    ys.sort((a, b) => a - b);
    const q = (arr, p) => arr[Math.min(arr.length - 1, Math.max(0, Math.floor(arr.length * p)))];
    const sx0 = q(xs, 0.12);
    const sx1 = q(xs, 0.88);
    const sy0 = q(ys, 0.12);
    const sy1 = q(ys, 0.92);
    const faceW = Math.max(w * 0.18, sx1 - sx0);
    const faceH = Math.max(h * 0.14, sy1 - sy0);
    const faceCx = (sx0 + sx1) * 0.5;
    // 向上预留 0.92 倍脸高容纳刘海与蓬松发顶，向下至下巴底缘
    const headTop = Math.max(0, sy0 - faceH * 0.92);
    const headBot = Math.min(h, sy1 + faceH * 0.08);
    const headH = Math.max(h * 0.26, headBot - headTop);
    const headW = Math.max(faceW * 1.48, headH * 0.85);
    return {
      fcx: faceCx / k,
      fcy: ((headTop + headBot) * 0.5) / k,
      fw: Math.min(iw, headW / k),
      fh: Math.min(ih, headH / k),
    };
  }

  return { fcx: iw * 0.5, fcy: ih * 0.58, fw: iw * 0.56, fh: ih * 0.48 };
}

/**
 * 将任意头像/生活照自动聚焦人脸与头发放入模板大头圆圈，并补齐圣诞红毛衣身体
 */
export async function composeHeadAvatarMascotCanvas(srcUrl) {
  const im = await loadMascotImage(srcUrl);
  const W = 480;
  const H = 640;
  const hb = detectPortraitHeadBox(im);
  const c = mkCanvas(W, H);
  const x = c.getContext('2d', { willReadFrequently: true });
  x.fillStyle = '#ffffff';
  x.fillRect(0, 0, W, H);

  const rx = 0.30 * W * 1.02;
  const ry = 0.255 * H * 1.02;
  const cx = 0.5 * W;
  const cy = 0.29 * H;

  x.save();
  x.beginPath();
  x.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  x.clip();

  const sc = Math.max((rx * 2.04) / Math.max(1, hb.fw), (ry * 2.04) / Math.max(1, hb.fh));
  const iw = im.naturalWidth || im.width;
  const ih = im.naturalHeight || im.height;
  const dw = iw * sc;
  const dh = ih * sc;
  x.drawImage(im, cx - hb.fcx * sc, cy - hb.fcy * sc, dw, dh);

  // 柔和奶白绒边内描边，自然过渡头像边缘背景，宛如精致潮玩胸章大头娃娃
  x.strokeStyle = '#f5eee2';
  x.lineWidth = W * 0.026;
  x.beginPath();
  x.ellipse(cx, cy, rx - W * 0.008, ry - W * 0.008, 0, 0, Math.PI * 2);
  x.stroke();
  x.restore();

  fillMascotBody(c, false);
  return c;
}

/* ---------- 1. 漫水填充抠图 ---------- */
function cutout(img, GW, tpl) {
  const iw = img.naturalWidth || img.width;
  const ih = img.naturalHeight || img.height;
  const GH = Math.round((GW * ih) / iw);
  const c = mkCanvas(GW, GH);
  const x = c.getContext('2d', { willReadFrequently: true });
  x.drawImage(img, 0, 0, GW, GH);
  const d = x.getImageData(0, 0, GW, GH).data;
  const bgLike = new Uint8Array(GW * GH);
  for (let i = 0; i < GW * GH; i++) {
    const r = d[i * 4];
    const g = d[i * 4 + 1];
    const b = d[i * 4 + 2];
    const a = d[i * 4 + 3];
    const mn = Math.min(r, g, b);
    const mx = Math.max(r, g, b);
    bgLike[i] = a < 128 || (mn > 236 && mx - mn < 16) ? 1 : 0;
  }
  const bg = new Uint8Array(GW * GH);
  const st = [];
  const push = (i) => {
    if (!bg[i] && bgLike[i]) {
      bg[i] = 1;
      st.push(i);
    }
  };
  for (let i = 0; i < GW; i++) {
    push(i);
    push((GH - 1) * GW + i);
  }
  for (let j = 0; j < GH; j++) {
    push(j * GW);
    push(j * GW + GW - 1);
  }
  while (st.length) {
    const i = st.pop();
    const u = i % GW;
    const v = (i / GW) | 0;
    if (u > 0) push(i - 1);
    if (u < GW - 1) push(i + 1);
    if (v > 0) push(i - GW);
    if (v < GH - 1) push(i + GW);
  }
  let m = new Uint8Array(GW * GH);
  for (let i = 0; i < m.length; i++) m[i] = bg[i] ? 0 : 1;

  if (tpl) {
    const tc = mkCanvas(GW, GH);
    const tx = tc.getContext('2d', { willReadFrequently: true });
    tx.fillStyle = '#fff';
    tx.strokeStyle = '#fff';
    tx.lineJoin = 'round';
    MASCOT_TEMPLATE.path(tx, GW, GH);
    tx.fill();
    tx.lineWidth = GW * 0.07;
    tx.stroke();
    const td = tx.getImageData(0, 0, GW, GH).data;
    let bgN = 0;
    for (let i = 0; i < bg.length; i++) bgN += bg[i];
    const plain = bgN / bg.length < 0.18;
    if (plain) {
      tx.clearRect(0, 0, GW, GH);
      MASCOT_TEMPLATE.path(tx, GW, GH);
      tx.fill();
      tx.lineWidth = GW * 0.02;
      tx.stroke();
    }
    const td2 = plain ? tx.getImageData(0, 0, GW, GH).data : td;
    for (let i = 0; i < m.length; i++) {
      const inT = td2[i * 4 + 3] > 128;
      m[i] = plain ? (inT ? 1 : 0) : m[i] && inT ? 1 : 0;
    }
  }

  const e = new Uint8Array(m.length);
  for (let v = 1; v < GH - 1; v++) {
    for (let u = 1; u < GW - 1; u++) {
      const i = v * GW + u;
      e[i] = m[i] & m[i - 1] & m[i + 1] & m[i - GW] & m[i + GW];
    }
  }
  m = e;

  const lab = new Int32Array(m.length);
  let best = 0;
  let bestN = 0;
  let id = 0;
  for (let s = 0; s < m.length; s++) {
    if (!m[s] || lab[s]) continue;
    id++;
    let n = 0;
    const q = [s];
    lab[s] = id;
    while (q.length) {
      const i = q.pop();
      n++;
      const u = i % GW;
      const nb = [u > 0 ? i - 1 : -1, u < GW - 1 ? i + 1 : -1, i - GW, i + GW];
      for (const k of nb) {
        if (k >= 0 && k < m.length && m[k] && !lab[k]) {
          lab[k] = id;
          q.push(k);
        }
      }
    }
    if (n > bestN) {
      bestN = n;
      best = id;
    }
  }
  for (let i = 0; i < m.length; i++) m[i] = lab[i] === best ? 1 : 0;
  return { mask: m, GW, GH };
}

/* ---------- 2. 2D 距离场 ---------- */
function distance(m, GW, GH) {
  const D = new Float32Array(GW * GH);
  const INF = 1e9;
  for (let i = 0; i < D.length; i++) D[i] = m[i] ? INF : 0;
  const at = (u, v) => (u < 0 || v < 0 || u >= GW || v >= GH ? 0 : D[v * GW + u]);
  for (let v = 0; v < GH; v++) {
    for (let u = 0; u < GW; u++) {
      const i = v * GW + u;
      if (!D[i]) continue;
      D[i] = Math.min(D[i], at(u - 1, v) + 1, at(u, v - 1) + 1, at(u - 1, v - 1) + 1.414, at(u + 1, v - 1) + 1.414);
    }
  }
  for (let v = GH - 1; v >= 0; v--) {
    for (let u = GW - 1; u >= 0; u--) {
      const i = v * GW + u;
      if (!D[i]) continue;
      D[i] = Math.min(D[i], at(u + 1, v) + 1, at(u, v + 1) + 1, at(u + 1, v + 1) + 1.414, at(u - 1, v + 1) + 1.414);
    }
  }
  return D;
}

/* ---------- 3. 轮廓关节识别 ---------- */
function detectPose(m, GW, GH, tpl) {
  const M = (u, v) => u >= 0 && v >= 0 && u < GW && v < GH && m[v * GW + u] === 1;
  let top = GH;
  let bot = 0;
  for (let v = 0; v < GH; v++) {
    for (let u = 0; u < GW; u++) {
      if (M(u, v)) {
        top = Math.min(top, v);
        bot = Math.max(bot, v);
      }
    }
  }
  const Hc = Math.max(10, bot - top + 1);
  if (tpl) {
    const T = MASCOT_TEMPLATE.joints;
    const P = (q) => ({ u: q.x * GW, v: q.y * GH });
    const cx = GW / 2;
    const J = {
      top,
      bot,
      cx,
      tw: (0.715 - 0.285) * GW,
      crotch: T.crotch * GH,
      Hc,
      tpose: true,
      neck: T.neck * GH,
      armTop: T.armTop * GH,
      armBot: T.armBot * GH,
      shL: P(T.shL),
      shR: P(T.shR),
      handL: P(T.handL),
      handR: P(T.handR),
      hipL: P(T.hipL),
      hipR: P(T.hipR),
      footL: P(T.footL),
      footR: P(T.footR),
    };
    J.waist = lerp(J.neck, J.crotch, 0.62);
    return J;
  }

  const span = (v) => {
    let a = GW;
    let b = -1;
    for (let u = 0; u < GW; u++) {
      if (M(u, v)) {
        a = Math.min(a, u);
        b = Math.max(b, u);
      }
    }
    return [a, b];
  };
  const [l1, r1] = span(Math.round(top + Hc * 0.86));
  const cx = (l1 + r1) / 2;
  const tw = Math.max(8, r1 - l1);
  let crotch = top + Math.round(Hc * 0.84);
  for (let v = bot; v > top + Hc * 0.5; v--) {
    if (!M(Math.round(cx), v)) continue;
    crotch = v;
    break;
  }
  if (bot - crotch < Hc * 0.06) crotch = top + Math.round(Hc * 0.84);

  const footX = (side) => {
    let s = 0;
    let n = 0;
    for (let v = bot - Math.round(Hc * 0.08); v <= bot; v++) {
      for (let u = 0; u < GW; u++) {
        if (M(u, v) && (u - cx) * side > 0) {
          s += u;
          n++;
        }
      }
    }
    return n ? s / n : cx + side * tw * 0.25;
  };
  const fL = footX(-1);
  const fR = footX(1);

  let wmax = 0;
  let vmax = -1;
  for (let v = Math.round(top + Hc * 0.25); v < top + Hc * 0.82; v++) {
    const [a, b] = span(v);
    if (b - a > wmax) {
      wmax = b - a;
      vmax = v;
    }
  }
  const wide = [];
  if (wmax > tw * 1.8) {
    const ok = (v) => {
      const [a, b] = span(v);
      return b - a > wmax * 0.82 && cx - a > tw * 0.8 && b - cx > tw * 0.8;
    };
    let v0 = vmax;
    let v1 = vmax;
    while (v0 > top && ok(v0 - 1)) v0--;
    while (v1 < bot && ok(v1 + 1)) v1++;
    for (let v = v0; v <= v1; v++) wide.push(v);
  }

  const J = {
    top,
    bot,
    cx,
    tw,
    crotch,
    Hc,
    footL: { u: fL, v: bot },
    footR: { u: fR, v: bot },
    hipL: { u: lerp(cx, fL, 0.85), v: crotch },
    hipR: { u: lerp(cx, fR, 0.85), v: crotch },
  };
  if (wide.length > Hc * 0.03) {
    const aT = wide[0];
    const aB = wide[wide.length - 1];
    const k = Math.max(2, Math.round(Hc * 0.03));
    const inBand = (u) => {
      for (let v = aT; v <= aB; v++) if (M(u, v)) return true;
      return false;
    };
    const colMid = (u) => {
      let s = 0;
      let n = 0;
      for (let v = aT - 2; v <= aB + 2; v++) {
        if (M(u, v)) {
          s += v;
          n++;
        }
      }
      return n ? s / n : (aT + aB) / 2;
    };
    for (const side of [-1, 1]) {
      let sh = null;
      let tip = null;
      for (let u = Math.round(cx); u >= 0 && u < GW; u += side) {
        if (!inBand(u)) {
          if (sh !== null) break;
          continue;
        }
        if (sh === null && !M(u, aT - k) && !M(u, aB + k)) sh = u;
        if (sh !== null) tip = u;
      }
      if (sh === null) {
        sh = cx + side * tw * 0.5;
        tip = cx + side * tw * 0.9;
      }
      const xs = [];
      const ys = [];
      for (const f of [0.25, 0.4, 0.55, 0.7, 0.85]) {
        const u = Math.round(lerp(sh, tip, f));
        xs.push(u);
        ys.push(colMid(u));
      }
      const mx = xs.reduce((a, b) => a + b) / xs.length;
      const my = ys.reduce((a, b) => a + b) / ys.length;
      let num = 0;
      let den = 0;
      xs.forEach((x0, i) => {
        num += (x0 - mx) * (ys[i] - my);
        den += (x0 - mx) ** 2;
      });
      const slope = den ? num / den : 0;
      const at = (u) => my + slope * (u - mx);
      const shIn = sh - side * Math.abs(tip - sh) * 0.15;
      J[side < 0 ? 'shL' : 'shR'] = { u: shIn, v: at(shIn) };
      J[side < 0 ? 'handL' : 'handR'] = { u: tip, v: at(tip) };
    }
    J.armTop = aT - Math.round(k * 0.6);
    J.armBot = aB + Math.round(k * 0.6);
    J.tpose = true;
    J.neck = aT + (aB - aT) * 0.35;
  } else {
    for (const side of [-1, 1]) {
      J[side < 0 ? 'shL' : 'shR'] = { u: cx + side * tw * 0.42, v: top + Hc * 0.6 };
      J[side < 0 ? 'handL' : 'handR'] = { u: cx + side * tw * 0.55, v: top + Hc * 0.82 };
    }
    J.armTop = top + Hc * 0.56;
    J.armBot = top + Hc * 0.86;
    J.tpose = false;
    J.neck = top + Hc * 0.58;
  }
  J.waist = lerp(J.neck, crotch, 0.62);
  return J;
}

/* ---------- 4. 充气 3D 网格与 11 骨骼蒙皮 ---------- */
const B = { root: 0, spine: 1, head: 2, uaL: 3, faL: 4, uaR: 5, faR: 6, thL: 7, shinL: 8, thR: 9, shinR: 10 };

function buildGeometry(cut, height, tpl) {
  const { mask: m, GW, GH } = cut;
  const D = distance(m, GW, GH);
  const J = detectPose(m, GW, GH, tpl);
  let dmax = 1;
  for (let i = 0; i < D.length; i++) dmax = Math.max(dmax, D[i]);

  const { top, bot, cx, Hc } = J;
  const s = height / Hc;
  const X = (u) => (u - cx) * s;
  const Y = (v) => (bot - v) * s;
  const P = (q) => ({ x: X(q.u), y: Y(q.v) });

  const jt = {
    neck: { x: 0, y: Y(J.neck) },
    waist: { x: 0, y: Y(J.waist) },
    shL: P(J.shL),
    shR: P(J.shR),
    handL: P(J.handL),
    handR: P(J.handR),
    hipL: P(J.hipL),
    hipR: P(J.hipR),
    footL: P(J.footL),
    footR: P(J.footR),
    tpose: J.tpose,
    H: height,
  };
  for (const sd of ['L', 'R']) {
    jt['elbow' + sd] = { x: lerp(jt['sh' + sd].x, jt['hand' + sd].x, 0.5), y: lerp(jt['sh' + sd].y, jt['hand' + sd].y, 0.5) };
    jt['knee' + sd] = { x: lerp(jt['hip' + sd].x, jt['foot' + sd].x, 0.5), y: lerp(jt['hip' + sd].y, jt['foot' + sd].y, 0.5) };
    const dx = Math.abs(jt['hand' + sd].x - jt['sh' + sd].x);
    const dy = jt['hand' + sd].y - jt['sh' + sd].y;
    jt['rest' + sd] = Math.atan2(dx, -dy);
  }
  const armLen = (sd) => Math.hypot(jt['hand' + sd].x - jt['sh' + sd].x, jt['hand' + sd].y - jt['sh' + sd].y) || 1;
  const idx = new Int32Array(GW * GH).fill(-1);
  const pos = [];
  const uv = [];
  const si = [];
  const sw = [];
  const zOf = (i) => {
    const d = Math.max(0, D[i] - 1);
    return s * Math.min(d * 1.5, Math.sqrt(d * dmax) * 0.74);
  };

  const weightsAt = (u, v) => {
    const x = X(u);
    const y = Y(v);
    for (const sd of ['L', 'R']) {
      const sh = jt['sh' + sd];
      const hd = jt['hand' + sd];
      const side = sd === 'L' ? -1 : 1;
      const inBand = v >= J.armTop && v <= J.armBot;
      const out = (x - sh.x) * side;
      if (inBand && out > -s * 1.5) {
        const L = armLen(sd);
        const t = clamp(((x - sh.x) * (hd.x - sh.x) + (y - sh.y) * (hd.y - sh.y)) / (L * L));
        const wBody = 1 - sstep(-0.02, 0.12, t);
        const wFore = sstep(0.4, 0.6, t);
        const ua = sd === 'L' ? B.uaL : B.uaR;
        const fa = sd === 'L' ? B.faL : B.faR;
        return [
          [B.spine, wBody],
          [ua, (1 - wBody) * (1 - wFore)],
          [fa, (1 - wBody) * wFore],
        ];
      }
    }
    const legW = sstep(J.crotch - Hc * 0.05, J.crotch + Hc * 0.02, v);
    if (legW > 0) {
      const sd = u < cx ? 'L' : 'R';
      const hp = jt['hip' + sd];
      const ft = jt['foot' + sd];
      const t = clamp((hp.y - y) / Math.max(0.01, hp.y - ft.y));
      const wShin = sstep(0.4, 0.6, t);
      const th = sd === 'L' ? B.thL : B.thR;
      const sh = sd === 'L' ? B.shinL : B.shinR;
      return [
        [B.root, 1 - legW],
        [th, legW * (1 - wShin)],
        [sh, legW * wShin],
      ];
    }
    const wHead = 1 - sstep(J.neck - Hc * 0.04, J.neck + Hc * 0.05, v);
    const wSpine = (1 - wHead) * (1 - sstep(J.waist - Hc * 0.05, J.waist + Hc * 0.05, v));
    return [
      [B.head, wHead],
      [B.spine, wSpine],
      [B.root, 1 - wHead - wSpine],
    ];
  };

  const addV = (u, v, z) => {
    pos.push(X(u), Y(v), z);
    uv.push((u + 0.5) / GW, 1 - (v + 0.5) / GH);
    const w = weightsAt(u, v).filter((a) => a[1] > 1e-4);
    let tot = 0;
    for (const a of w) tot += a[1];
    for (let k = 0; k < 4; k++) {
      si.push(w[k] ? w[k][0] : 0);
      sw.push(w[k] ? w[k][1] / tot : 0);
    }
  };

  for (let v = 0; v < GH; v++) {
    for (let u = 0; u < GW; u++) {
      const i = v * GW + u;
      if (m[i]) {
        idx[i] = pos.length / 3;
        addV(u, v, zOf(i));
      }
    }
  }
  const nF = pos.length / 3;
  for (let v = 0; v < GH; v++) {
    for (let u = 0; u < GW; u++) {
      const i = v * GW + u;
      if (m[i]) addV(u, v, -zOf(i) * 0.82);
    }
  }

  const ind = [];
  for (let v = 0; v < GH - 1; v++) {
    for (let u = 0; u < GW - 1; u++) {
      const a = idx[v * GW + u];
      const b = idx[v * GW + u + 1];
      const c = idx[(v + 1) * GW + u];
      const d = idx[(v + 1) * GW + u + 1];
      const tri = (p, q, r) => {
        if (p < 0 || q < 0 || r < 0) return;
        ind.push(p, r, q);
        ind.push(p + nF, q + nF, r + nF);
      };
      if (a >= 0 && b >= 0 && c >= 0 && d >= 0) {
        tri(a, b, c);
        tri(b, d, c);
      } else {
        tri(a, b, d);
        tri(a, d, c);
        tri(a, b, c);
        tri(b, d, c);
      }
    }
  }

  const inM = (u, v) => u >= 0 && v >= 0 && u < GW && v < GH && m[v * GW + u];
  for (let v = 0; v < GH; v++) {
    for (let u = 0; u < GW; u++) {
      if (!inM(u, v)) continue;
      const a = idx[v * GW + u];
      if (inM(u + 1, v) && (!inM(u, v - 1) || !inM(u + 1, v - 1))) {
        const b = idx[v * GW + u + 1];
        ind.push(a, b, a + nF, b, b + nF, a + nF);
      }
      if (inM(u + 1, v) && (!inM(u, v + 1) || !inM(u + 1, v + 1))) {
        const b = idx[v * GW + u + 1];
        ind.push(a, a + nF, b, b, a + nF, b + nF);
      }
      if (inM(u, v + 1) && (!inM(u - 1, v) || !inM(u - 1, v + 1))) {
        const b = idx[(v + 1) * GW + u];
        ind.push(a, a + nF, b, b, a + nF, b + nF);
      }
      if (inM(u, v + 1) && (!inM(u + 1, v) || !inM(u + 1, v + 1))) {
        const b = idx[(v + 1) * GW + u];
        ind.push(a, b, a + nF, b, b + nF, a + nF);
      }
    }
  }

  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
  const col = new Float32Array(pos.length);
  for (let i = 0; i < pos.length / 3; i++) {
    const k = i < nF ? 1.0 : 0.94;
    col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = k;
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setIndex(ind);
  g.computeVertexNormals();
  return { geo: g, jt };
}

function buildSkeleton(jt) {
  const bone = (name, x, y, parent, px = 0, py = 0) => {
    const b = new THREE.Bone();
    b.name = name;
    b.position.set(x - px, y - py, 0);
    if (parent) parent.add(b);
    return b;
  };
  const root = bone('root', 0, jt.waist.y * 0.82 + jt.hipL.y * 0.18);
  const R0 = root.position;
  const spine = bone('spine', 0, jt.waist.y, root, 0, R0.y);
  const head = bone('head', 0, jt.neck.y, spine, 0, jt.waist.y);
  const arm = (sd) => {
    const sh = jt['sh' + sd];
    const el = jt['elbow' + sd];
    const ua = bone('ua' + sd, sh.x, sh.y, spine, 0, jt.waist.y);
    const fa = bone('fa' + sd, el.x, el.y, ua, sh.x, sh.y);
    return [ua, fa];
  };
  const leg = (sd) => {
    const hp = jt['hip' + sd];
    const kn = jt['knee' + sd];
    const th = bone('th' + sd, hp.x, hp.y, root, 0, R0.y);
    const sn = bone('shin' + sd, kn.x, kn.y, th, hp.x, hp.y);
    return [th, sn];
  };
  const [uaL, faL] = arm('L');
  const [uaR, faR] = arm('R');
  const [thL, shinL] = leg('L');
  const [thR, shinR] = leg('R');
  const bones = [root, spine, head, uaL, faL, uaR, faR, thL, shinL, thR, shinR];
  return { bones, root, spine, head, uaL, faL, uaR, faR, thL, shinL, thR, shinR };
}

/* ---------- 5. 创建可跳舞、可拎起抛落的 3D 照片吉祥物 ---------- */
export async function createPhotoMascot(opt) {
  const {
    src,
    height = 1.72,
    position = new THREE.Vector3(),
    camera,
    dom,
    onSound = () => {},
    groundAt = () => 0.45,
    canInteract = () => true,
    template = false,
  } = opt;

  const img = await loadMascotImage(src);
  const cut = cutout(img, 120, template);
  const { geo, jt } = buildGeometry(cut, height, template);

  const nw = img.naturalWidth || img.width;
  const nh = img.naturalHeight || img.height;
  const tw = Math.min(1024, nw);
  const tc = mkCanvas(tw, Math.round((tw * nh) / nw));
  tc.getContext('2d').drawImage(img, 0, 0, tc.width, tc.height);
  const tex = new THREE.CanvasTexture(tc);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;

  const mat = new THREE.MeshStandardMaterial({
    map: tex,
    emissiveMap: tex,
    emissive: new THREE.Color(0xfff8f0),
    emissiveIntensity: 0.42,
    vertexColors: true,
    roughness: 0.64,
    metalness: 0.0,
    envMapIntensity: 0.68,
  });

  const SK = buildSkeleton(jt);
  const mesh = new THREE.SkinnedMesh(geo, mat);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  mesh.add(SK.root);
  mesh.bind(new THREE.Skeleton(SK.bones));

  const body = new THREE.Group();
  body.add(mesh);
  const group = new THREE.Group();
  group.add(body);
  group.position.copy(position);

  const sc = mkCanvas(64, 64);
  const sx = sc.getContext('2d');
  const sg = sx.createRadialGradient(32, 32, 0, 32, 32, 32);
  sg.addColorStop(0, 'rgba(0,0,0,0.48)');
  sg.addColorStop(1, 'rgba(0,0,0,0)');
  sx.fillStyle = sg;
  sx.fillRect(0, 0, 64, 64);
  const shadow = new THREE.Mesh(
    new THREE.PlaneGeometry(1, 1),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(sc), transparent: true, depthWrite: false })
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.renderOrder = 2;

  const root = new THREE.Group();
  root.add(group, shadow);
  const W = Math.abs(jt.handR.x - jt.handL.x) * 0.7 + height * 0.25;

  const S = {
    speed: 1,
    enabled: true,
    mode: 'dance',
    modeT: 0,
    blend: null,
    face: null,
    dance: true,
    danceT: Math.random() * 4,
    jump: null,
    drag: null,
    fall: null,
    vel: new THREE.Vector3(),
    yaw: 0,
    home: position.clone(),
    squash: 0,
    pose: {
      lean: 0,
      bend: 0,
      hip: 0,
      hipX: 0,
      twist: 0,
      headTilt: 0,
      headYaw: 0,
      armL: 0.3,
      armR: 0.3,
      elbowL: 0,
      elbowR: 0,
      fwdL: 0,
      fwdR: 0,
      legL: 0,
      legR: 0,
      kickL: 0,
      kickR: 0,
      splay: 0,
    },
  };

  const restDir = {
    L: new THREE.Vector3(jt.elbowL.x - jt.shL.x, jt.elbowL.y - jt.shL.y, 0).normalize(),
    R: new THREE.Vector3(jt.elbowR.x - jt.shR.x, jt.elbowR.y - jt.shR.y, 0).normalize(),
  };
  const _qz = new THREE.Quaternion();
  const _qf = new THREE.Quaternion();
  const _d = new THREE.Vector3();
  const _ax = new THREE.Vector3();
  const _Z = new THREE.Vector3(0, 0, 1);

  function setArm(bone, sd, rz, fwd) {
    _qz.setFromAxisAngle(_Z, rz);
    _d.copy(restDir[sd]).applyQuaternion(_qz);
    _ax.set(_d.y, -_d.x, 0);
    if (_ax.lengthSq() < 1e-6) _ax.set(1, 0, 0);
    _ax.normalize();
    _qf.setFromAxisAngle(_ax, fwd);
    bone.quaternion.copy(_qf).multiply(_qz);
  }

  const R0x = SK.root.position.x;
  function applyPose(p) {
    SK.root.rotation.set(0, p.twist, p.hip);
    SK.root.position.x = R0x + p.hipX;
    SK.spine.rotation.set(p.bend, -p.twist * 0.75, p.lean - p.hip * 1.15);
    SK.head.rotation.set(0, p.headYaw, p.headTilt);
    const up = (r) => clamp((r - 1.2) / 1.2) * 0.5;
    setArm(SK.uaL, 'L', -(p.armL - jt.restL), up(p.armL) + p.fwdL);
    SK.faL.rotation.z = -p.elbowL;
    setArm(SK.uaR, 'R', p.armR - jt.restR, up(p.armR) + p.fwdR);
    SK.faR.rotation.z = p.elbowR;
    SK.thL.rotation.set(-p.legL * 1.1 - p.kickL, 0, -p.splay - p.hip);
    SK.shinL.rotation.x = p.legL * 1.9;
    SK.thR.rotation.set(-p.legR * 1.1 - p.kickR, 0, p.splay - p.hip);
    SK.shinR.rotation.x = p.legR * 1.9;
  }

  const BPM = 120;
  const beat = 60 / BPM;
  function reset(p) {
    p.lean = p.bend = p.hip = p.hipX = p.twist = p.headTilt = p.headYaw = 0;
    p.elbowL = p.elbowR = p.fwdL = p.fwdR = 0;
    p.legL = p.legR = p.kickL = p.kickR = p.splay = 0;
  }

  function daoma(b, p, out) {
    const cyc = Math.floor(b / 4);
    const u = b % 4;
    const mir = Math.floor(cyc / 2) % 2 === 1;
    const A = mir ? 'R' : 'L';
    const H = mir ? 'L' : 'R';
    const side = mir ? -1 : 1;
    const TOP = { arm: -1.72, el: -0.75, fwd: 0.72 };
    const LOW = { arm: 0.5, el: -0.35, fwd: 0.35 };
    const ss = (a, c, x) => {
      const t = clamp((x - a) / (c - a));
      return t * t * (3 - 2 * t);
    };
    const flick = (a) => {
      const t = (u - a) / 0.5;
      if (t <= 0 || t >= 1) return 0;
      if (t < 0.28) return Math.sin(((t / 0.28) * Math.PI) / 2);
      if (t < 0.5) return lerp(1, -0.55, 1 - Math.pow(1 - (t - 0.28) / 0.22, 2));
      return -0.55 * (1 - ss(0.5, 1, t));
    };
    const up = 1 - Math.pow(1 - clamp(u / 0.4), 3);
    const k = u < 1 ? 1 - up : 0.16 * ss(1.3, 1.6, u) + 0.16 * ss(2.3, 2.6, u) + 0.68 * ss(3, 3.45, u);
    const arm = lerp(TOP.arm, LOW.arm, k);
    const fwd = lerp(TOP.fwd, LOW.fwd, k) + Math.sin(k * Math.PI) * 0.22;
    const fl = flick(1) + flick(2);
    const el = lerp(TOP.el, LOW.el, k) + 0.62 * fl;
    p['arm' + A] = arm;
    p['fwd' + A] = fwd;
    p['elbow' + A] = el;
    p['arm' + H] = 0.66;
    p['fwd' + H] = 0.35;
    p['elbow' + H] = -1.35;
    const s0 = Math.sin(b * Math.PI);
    const sway = Math.sign(s0) * Math.pow(Math.abs(s0), 0.55);
    const bounce = Math.abs(s0);
    p.hip = 0.27 * sway;
    p.twist = 0.36 * sway;
    p.hipX = 0.07 * sway;
    const reach = 1 - k;
    p.lean = side * 0.12 * reach;
    p.headTilt = -side * 0.14 * reach - 0.06 * sway + 0.05 * fl;
    p.headYaw = side * 0.15 * reach;
    p.legL = 0.12 + 0.3 * Math.max(0, sway);
    p.legR = 0.12 + 0.3 * Math.max(0, -sway);
    out.x = 0;
    out.y = 0;
    out.spin = side * 0.34 * reach;
    out.sq = -0.05 * bounce;
  }

  function squat(b, p, out) {
    const k = b % 1;
    const f = Math.sin(b * Math.PI * 2);
    p.splay = 0.38;
    p.legL = p.legR = 0.35;
    p.armL = p.armR = 1.45 + 0.08 * Math.sin(b * Math.PI);
    p.elbowL = 0.45 * f;
    p.elbowR = -0.45 * f;
    p.lean = Math.sin(b * Math.PI) * 0.06;
    p.headTilt = -p.lean * 1.5;
    out.x = 0;
    out.y = 0;
    out.spin = 0;
    out.sq = -0.16 - 0.05 * Math.abs(Math.sin(k * Math.PI));
  }

  function knees(b, p, out) {
    const n = Math.floor(b);
    const k = b - n;
    const L = n % 2 === 0;
    const up = Math.sin(k * Math.PI);
    p['leg' + (L ? 'L' : 'R')] = 0.95 * up;
    p['leg' + (L ? 'R' : 'L')] = 0.05;
    p['arm' + (L ? 'R' : 'L')] = 0.4 + 1.2 * up;
    p['elbow' + (L ? 'R' : 'L')] = 0.9 * up;
    p['arm' + (L ? 'L' : 'R')] = 0.3;
    p['elbow' + (L ? 'L' : 'R')] = -0.5 * up;
    p.lean = (L ? -1 : 1) * 0.07 * up;
    p.headTilt = (L ? 1 : -1) * 0.1 * up;
    out.x = 0;
    out.y = up * 0.16;
    out.spin = 0;
    out.sq = k < 0.12 || k > 0.88 ? -0.08 : 0;
  }

  function danceMove(T, p, out) {
    const b = T / beat;
    const bar = b % 24;
    reset(p);
    if (bar < 16) daoma(bar, p, out);
    else if (bar < 20) squat(bar - 16, p, out);
    else knees(bar - 20, p, out);
  }

  function idleMove(t, p, out) {
    reset(p);
    const br = Math.sin(t * 1.6);
    p.lean = Math.sin(t * 0.7) * 0.025;
    p.headTilt = Math.sin(t * 0.55) * 0.07;
    p.armL = 0.28 + br * 0.04;
    p.armR = 0.28 + br * 0.04;
    const w = t % 9 < 2.2 ? Math.sin(((t % 9) / 2.2) * Math.PI) : 0;
    if (w > 0) {
      p.armR = lerp(0.28, 1.95, Math.min(1, w * 1.6));
      p.elbowR = 0.35 + Math.sin(t * 12) * 0.35 * w;
      p.headTilt += 0.1 * w;
    }
    out.x = 0;
    out.y = 0;
    out.spin = 0;
    out.sq = br * 0.012;
  }

  function clapMove(T, p, out) {
    const c = Math.abs(Math.sin(T * Math.PI * 2.6));
    const hit = Math.pow(1 - c, 6);
    p.armL = p.armR = 0.32 + 0.38 * c;
    p.fwdL = p.fwdR = 0.95;
    p.elbowL = p.elbowR = -1.75 + 0.35 * c;
    p.headTilt = Math.sin(T * 2.6) * 0.12;
    p.lean = Math.sin(T * 1.3) * 0.05;
    p.legL = p.legR = 0.1 + 0.12 * hit;
    out.x = 0;
    out.y = 0.03 * hit;
    out.spin = Math.sin(T * 0.9) * 0.12;
    out.sq = -0.05 * hit;
  }

  function planeMove(T, p, out) {
    const bank = Math.sin(T * 1.25);
    p.armL = 1.55 + 0.18 * Math.sin(T * 5) - bank * 0.25;
    p.armR = 1.55 + 0.18 * Math.sin(T * 5 + 1) + bank * 0.25;
    p.elbowL = p.elbowR = 0.1;
    p.lean = -bank * 0.12;
    p.headTilt = bank * 0.18;
    p.legL = Math.max(0, Math.sin(T * 9)) * 0.3;
    p.legR = Math.max(0, -Math.sin(T * 9)) * 0.3;
    out.x = Math.sin(T * 0.62) * 0.25;
    out.y = Math.abs(Math.sin(T * 9)) * 0.03;
    out.spin = Math.sin(T * 0.62) * 0.8;
    out.sq = 0;
    out.tilt = bank * 0.32;
  }

  function tantrumMove(T, p, out) {
    p.legL = 0.45 + 0.45 * Math.sin(T * 9);
    p.legR = 0.45 + 0.45 * Math.sin(T * 9 + Math.PI);
    p.kickL = p.kickR = 0.15;
    p.armL = 1.4 + 0.7 * Math.sin(T * 7);
    p.armR = 1.4 + 0.7 * Math.sin(T * 7 + 2.2);
    p.elbowL = 0.5 + 0.4 * Math.sin(T * 8);
    p.elbowR = 0.5 + 0.4 * Math.sin(T * 8 + 1);
    p.headYaw = Math.sin(T * 6) * 0.35;
    const ph = T % 3.4;
    const full = ph < 0.9 ? ((1 - Math.cos((ph / 0.9) * Math.PI)) / 2) * Math.PI * 2 : 0;
    out.x = 0;
    out.y = 0;
    out.spin = 0;
    out.sq = 0;
    out.lie = 1;
    out.roll = Math.sin(T * 2.3) * 0.45 + full;
  }

  function scratchMove(T, p, out) {
    p.armR = 2.55;
    p.elbowR = 1.55 + Math.sin(T * 14) * 0.16;
    p.fwdR = 0.2;
    p.armL = 0.64;
    p.fwdL = 0.3;
    p.elbowL = -1.35;
    p.headTilt = 0.22 + Math.sin(T * 1.5) * 0.05;
    p.headYaw = -0.15;
    p.hip = Math.sin(T * 1.1) * 0.08;
    p.legL = 0.1 + Math.max(0, Math.sin(T * 1.1)) * 0.15;
    out.x = 0;
    out.y = 0;
    out.spin = 0.12;
    out.sq = 0;
  }

  function angryMove(T, p, out) {
    const st = Math.sin(T * 6.5);
    p.armL = p.armR = 0.62;
    p.elbowL = p.elbowR = 0.55;
    p.fwdL = p.fwdR = 0.1;
    p.legL = Math.max(0, st) * 0.5;
    p.legR = Math.max(0, -st) * 0.5;
    p.lean = st * 0.05;
    p.headYaw = Math.sin(T * 9) * 0.28;
    p.headTilt = -0.08;
    out.x = 0;
    out.y = 0;
    out.spin = 0;
    out.sq = -0.08 * Math.pow(Math.abs(Math.cos(T * 6.5)), 8);
  }

  function spreadMove(T, p, out) {
    const open = clamp((T - 0.7) / 0.35);
    const k = open * open * (3 - 2 * open);
    p.armL = lerp(-0.45, 1.58, k);
    p.armR = lerp(-0.45, 1.58, k);
    p.fwdL = p.fwdR = 0.9 * (1 - k);
    p.elbowL = p.elbowR = lerp(-0.4, 0.05, k);
    p.headTilt = 0.1 * k;
    p.legL = p.legR = 0.08;
    out.x = 0;
    out.y = Math.abs(Math.sin(T * 4)) * 0.02 * k;
    out.spin = Math.max(0, T - 1.1) * 1.3;
    out.sq = 0;
  }

  const hipY = (jt.hipL.y + jt.hipR.y) / 2;
  function sitMove(T, p, out) {
    p.kickL = 1.45 + Math.sin(T * 2.4) * 0.14;
    p.kickR = 1.45 + Math.sin(T * 2.4 + 1.6) * 0.14;
    p.legL = p.legR = 0;
    p.armL = p.armR = 0.42;
    p.fwdL = p.fwdR = -0.55;
    p.elbowL = p.elbowR = 0;
    p.headYaw = Math.sin(T * 0.6) * 0.45;
    p.headTilt = Math.sin(T * 0.9) * 0.1;
    p.lean = Math.sin(T * 0.5) * 0.05;
    out.x = 0;
    out.y = -hipY * 0.88;
    out.spin = 0;
    out.sq = 0;
  }

  function highfiveMove(T, p, out) {
    const raise = clamp(T / 0.35);
    const slap = T > 0.35 && T < 0.55 ? Math.sin(((T - 0.35) / 0.2) * Math.PI) : 0;
    const hop = T > 0.55 && T < 1.15 ? Math.sin(((T - 0.55) / 0.6) * Math.PI) : 0;
    p.armL = lerp(0.3, 2.55, raise) + slap * 0.2;
    p.elbowL = 0.15 + slap * 0.35;
    p.fwdL = 0.35 + slap * 0.6;
    p.armR = T > 0.55 ? 0.3 + 2.1 * hop + 0.2 : 0.3;
    p.elbowR = 0.2 * hop;
    p.headTilt = 0.12 * raise;
    p.legL = p.legR = 0.35 * hop;
    p.splay = 0.15 * hop;
    out.x = 0;
    out.y = 0.55 * hop;
    out.spin = 0;
    out.sq = T > 1.1 && T < 1.3 ? -0.12 : 0;
    if (T > 1.3) clapMove(T, p, out);
  }

  function pokeMove(T, p, out) {
    const k = Math.abs(Math.sin(T * 5.5));
    p.bend = 0.6;
    p.armL = 0.35 + 0.45 * k;
    p.fwdL = 1.05;
    p.elbowL = -0.25 - 0.25 * k;
    p.armR = 0.45;
    p.elbowR = -1.3;
    p.fwdR = 0.3;
    p.headTilt = 0.1 + Math.sin(T * 3) * 0.06;
    p.legL = p.legR = 0.22;
    p.hip = Math.sin(T * 2.2) * 0.06;
    out.x = 0;
    out.y = 0;
    out.spin = 0;
    out.sq = -0.04 * k;
  }

  const MOVES = {
    highfive: highfiveMove,
    poke: pokeMove,
    dance: (T, p, o) => danceMove(T, p, o),
    clap: clapMove,
    plane: planeMove,
    tantrum: tantrumMove,
    scratch: scratchMove,
    angry: angryMove,
    spread: spreadMove,
    sit: sitMove,
  };
  const POSE_KEYS = ['lean', 'bend', 'hip', 'hipX', 'twist', 'headTilt', 'headYaw', 'armL', 'armR', 'elbowL', 'elbowR', 'fwdL', 'fwdR', 'legL', 'legR', 'kickL', 'kickR', 'splay'];
  const OUT_KEYS = ['x', 'y', 'spin', 'sq', 'lie', 'roll', 'tilt'];

  /* ---- 指针交互：轻点蹦跳空翻，按住拖拽拎起乱蹬 ---- */
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const plane = new THREE.Plane();
  const hit = new THREE.Vector3();
  const tmp = new THREE.Vector3();

  const toNDC = (e) => {
    const p = toAppNDC(e.clientX, e.clientY);
    ndc.set(p.x, p.y);
  };
  function hitTest(e) {
    toNDC(e);
    ray.setFromCamera(ndc, camera);
    return ray.intersectObject(mesh, false)[0];
  }
  function onDown(e) {
    if (!S.enabled || !canInteract() || e.button !== 0) return;
    mesh.computeBoundingSphere();
    const h = hitTest(e);
    if (!h) return;
    e.stopImmediatePropagation();
    try {
      dom.setPointerCapture(e.pointerId);
    } catch (_er) {}
    camera.getWorldDirection(tmp);
    tmp.y = 0;
    if (tmp.lengthSq() < 1e-4) tmp.set(0, 0, -1);
    tmp.normalize();
    plane.setFromNormalAndCoplanarPoint(tmp, h.point);
    const local = group.parent ? group.parent.worldToLocal(h.point.clone()) : h.point.clone();
    const ap = toAppCoords(e.clientX, e.clientY);
    S.drag = { id: e.pointerId, off: group.position.clone().sub(local), x0: ap.x, y0: ap.y, moved: false };
    S.fall = null;
    S.jump = null;
    S.vel.set(0, 0, 0);
  }
  function onMove(e) {
    if (!S.drag || e.pointerId !== S.drag.id) return;
    e.stopImmediatePropagation();
    const ap = toAppCoords(e.clientX, e.clientY);
    if (Math.hypot(ap.x - S.drag.x0, ap.y - S.drag.y0) > 6 && !S.drag.moved) {
      S.drag.moved = true;
      onSound('lift');
    }
    if (!S.drag.moved) return;
    dom.style.cursor = 'grabbing';
    toNDC(e);
    ray.setFromCamera(ndc, camera);
    if (ray.ray.intersectPlane(plane, hit)) {
      const target = (group.parent ? group.parent.worldToLocal(hit.clone()) : hit.clone()).add(S.drag.off);
      const gy = groundAt(target.x, target.z);
      target.y = Math.max(gy + 0.35, target.y + 0.25);
      if (target.distanceTo(S.home) > 10.5) {
        target.sub(S.home).setLength(10.5).add(S.home);
      }
      group.position.copy(target);
    }
  }
  function onUp(e) {
    if (!S.drag || e.pointerId !== S.drag.id) return;
    e.stopImmediatePropagation();
    try {
      dom.releasePointerCapture(e.pointerId);
    } catch (_er) {}
    const d = S.drag;
    S.drag = null;
    dom.style.cursor = '';
    if (!d.moved) {
      tap();
      return;
    }
    S.fall = {
      vy: clamp(S.vel.y, -12, 10),
      vx: clamp(S.vel.x, -8, 8),
      vz: clamp(S.vel.z, -8, 8),
    };
    onSound('drop');
  }

  dom.addEventListener('pointerdown', onDown, true);
  dom.addEventListener('pointermove', onMove, true);
  dom.addEventListener('pointerup', onUp, true);
  dom.addEventListener('pointercancel', onUp, true);

  function tap() {
    if (S.jump || S.fall) return;
    S.jump = { t: 0, spin: Math.random() < 0.5 ? 1 : -1 };
    onSound('boing');
  }

  const out = { x: 0, y: 0, spin: 0, sq: 0, lie: 0, roll: 0, tilt: 0 };
  const prev = new THREE.Vector3();
  const _q1 = new THREE.Quaternion();
  const _q2 = new THREE.Quaternion();
  const _Y = new THREE.Vector3(0, 1, 0);
  const _X = new THREE.Vector3(1, 0, 0);
  const _Zb = new THREE.Vector3(0, 0, 1);

  function update(t, dt) {
    const p = S.pose;
    prev.copy(group.position);
    const gY = groundAt(group.position.x, group.position.z);

    if (S.drag && S.drag.moved) {
      const v = S.vel;
      reset(p);
      p.lean = clamp(-v.x * 0.1, -0.5, 0.5);
      p.headTilt = Math.sin(t * 9) * 0.12 - p.lean * 0.4;
      p.headYaw = Math.sin(t * 5) * 0.15;
      p.armL = 2.0 + Math.sin(t * 14) * 0.3;
      p.armR = 2.0 + Math.sin(t * 14 + 1) * 0.3;
      p.elbowL = p.elbowR = 0.25 + Math.sin(t * 11) * 0.25;
      p.legL = 0.35 + Math.sin(t * 16) * 0.35;
      p.legR = 0.35 + Math.sin(t * 16 + Math.PI) * 0.35;
      p.splay = 0.15;
      body.rotation.z = lerp(body.rotation.z, clamp(-v.x * 0.08, -0.5, 0.5), 0.2);
      body.scale.set(1, 1, 1);
    } else if (S.fall) {
      const F = S.fall;
      F.vy -= 22 * dt;
      group.position.x += F.vx * dt;
      group.position.z += F.vz * dt;
      group.position.y += F.vy * dt;
      F.vx *= 0.98;
      F.vz *= 0.98;
      reset(p);
      p.armL = p.armR = 1.95;
      p.elbowL = p.elbowR = 0.2;
      p.legL = 0.4;
      p.legR = 0.2;
      p.splay = 0.25;
      p.headTilt = Math.sin(t * 10) * 0.1;
      const landY = groundAt(group.position.x, group.position.z);
      if (group.position.y <= landY) {
        group.position.y = landY;
        if (Math.abs(F.vy) > 3) {
          S.squash = clamp(Math.abs(F.vy) * 0.03, 0, 0.35);
          F.vy = -F.vy * 0.38;
          onSound('land');
        } else {
          S.fall = null;
          S.squash = 0.2;
        }
      }
      body.rotation.z *= 0.85;
    } else if (S.jump) {
      const J = S.jump;
      J.t += dt;
      const k = J.t / 0.9;
      if (k >= 1) {
        S.jump = null;
        S.squash = 0.22;
      } else {
        const h = Math.sin(k * Math.PI);
        reset(p);
        body.rotation.y = J.spin * k * k * (3 - 2 * k) * Math.PI * 2;
        p.armL = p.armR = 0.3 + 1.75 * h;
        p.elbowL = p.elbowR = 0.2 * h;
        p.legL = p.legR = h * 0.45;
        p.splay = h * 0.2;
        p.headTilt = 0.15 * h;
        group.position.y = gY + h * 0.95;
      }
    } else {
      S.modeT += dt;
      if (S.mode === 'dance') S.danceT += dt;
      out.lie = out.roll = out.tilt = 0;
      const mv = MOVES[S.mode];
      if (mv) {
        reset(p);
        mv(S.mode === 'dance' ? S.danceT : S.modeT, p, out);
      } else {
        idleMove(t, p, out);
      }
      const back = tmp.copy(S.home).sub(group.position);
      back.y = 0;
      const lying = out.lie > 0.01 || S.mode === 'sit';
      const dist = back.length();
      if (dist > 0.05 && !lying) {
        group.position.addScaledVector(back, Math.min(1, dt * (S.mode === 'dance' ? 0.85 : 1.15) * S.speed));
        const w = clamp(dist / 0.4);
        const f = 10 + (S.speed - 1) * 4;
        const sw = S.speed > 1.5 ? 0.7 : 0.5;
        p.legL = lerp(p.legL, Math.max(0, Math.sin(t * f)) * sw, w);
        p.legR = lerp(p.legR, Math.max(0, -Math.sin(t * f)) * sw, w);
        p.armL = lerp(p.armL, 0.3 + Math.max(0, -Math.sin(t * f)) * sw * 1.2, w);
        p.armR = lerp(p.armR, 0.3 + Math.max(0, Math.sin(t * f)) * sw * 1.2, w);
        if (S.speed > 1.5) {
          p.bend = lerp(p.bend, 0.18, w);
          out.y += Math.abs(Math.sin(t * f)) * 0.06 * w;
        }
      }
      if (S.blend) {
        S.blend.t += dt;
        const k0 = clamp(S.blend.t / 0.55);
        const k = k0 * k0 * (3 - 2 * k0);
        for (const key of POSE_KEYS) p[key] = lerp(S.blend.p[key], p[key], k);
        for (const key of OUT_KEYS) out[key] = lerp(S.blend.o[key], out[key], k);
        if (k0 >= 1) S.blend = null;
      }
      const curGround = groundAt(group.position.x, group.position.z);
      group.position.y = curGround + out.y + out.lie * 0.42;
      body.position.x = out.x;
      body.quaternion
        .setFromAxisAngle(_Y, out.spin)
        .multiply(_q1.setFromAxisAngle(_X, -out.lie * (Math.PI / 2)))
        .multiply(_q2.setFromAxisAngle(_Y, out.roll))
        .multiply(_q1.setFromAxisAngle(_Zb, out.tilt));
      body.scale.set(1 - out.sq * 0.5, 1 + out.sq, 1 - out.sq * 0.5);
    }

    if (S.squash > 0.001) {
      body.scale.set(1 + S.squash * 0.6, 1 - S.squash, 1 + S.squash * 0.6);
      S.squash *= Math.pow(0.02, dt);
    }
    if (dt > 1e-4) {
      S.vel.lerp(tmp.copy(group.position).sub(prev).divideScalar(dt), 0.35);
    }

    const wp = group.getWorldPosition(tmp);
    const mvx = S.vel.x;
    const mvz = S.vel.z;
    const walking = Math.hypot(mvx, mvz) > 0.35 && !S.drag && !S.fall;
    const want =
      S.face != null && !S.drag
        ? S.face
        : walking
        ? Math.atan2(mvx, mvz)
        : Math.atan2(camera.position.x - wp.x, camera.position.z - wp.z);
    let dy = want - S.yaw;
    dy = Math.atan2(Math.sin(dy), Math.cos(dy));
    S.yaw += dy * Math.min(1, dt * 3.2);
    group.rotation.y = S.yaw;

    applyPose(p);
    const finG = groundAt(group.position.x, group.position.z);
    const hgt = Math.max(0, group.position.y - finG);
    shadow.position.set(group.position.x, finG + 0.02, group.position.z);
    const ss = W / (1 + hgt * 0.5);
    shadow.scale.set(ss, ss * 0.62, 1);
    shadow.material.opacity = clamp(1 - hgt * 0.25, 0.14, 0.9);
  }

  return {
    group: root,
    mesh,
    update,
    tap,
    hitTest,
    joints: jt,
    skeleton: SK,
    setDance(on) {
      this.setMode(on ? 'dance' : 'idle');
      S.danceT = 0;
    },
    setMode(m, { face = null, danceT = null } = {}) {
      if (m === S.mode && face === S.face && danceT == null) return;
      S.blend = { t: 0, p: { ...S.pose }, o: { ...out } };
      S.mode = m;
      S.modeT = 0;
      S.dance = m === 'dance';
      S.face = face;
      if (m === 'dance') S.danceT = danceT ?? Math.random() * 6;
    },
    set speed(v) {
      S.speed = v;
    },
    get speed() {
      return S.speed;
    },
    get mode() {
      return S.mode;
    },
    launch(from, v) {
      group.position.copy(from);
      S.jump = null;
      S.drag = null;
      S.fall = { vx: v.x, vy: v.y, vz: v.z };
    },
    get dancing() {
      return S.dance;
    },
    get busy() {
      return !!S.drag;
    },
    setHome(v) {
      S.home.copy(v);
    },
    get pos() {
      return group.position;
    },
    get airborne() {
      return !!(S.drag || S.fall || S.jump);
    },
    set enabled(v) {
      S.enabled = !!v;
    },
    get enabled() {
      return S.enabled;
    },
    destroy() {
      dom.removeEventListener('pointerdown', onDown, true);
      dom.removeEventListener('pointermove', onMove, true);
      dom.removeEventListener('pointerup', onUp, true);
      dom.removeEventListener('pointercancel', onUp, true);
      root.parent?.remove(root);
      geo.dispose();
      mat.dispose();
      tex.dispose();
      shadow.geometry.dispose();
      shadow.material.map.dispose();
      shadow.material.dispose();
    },
  };
}

export function createMascotSound(ctxGetter) {
  return (kind) => {
    const a = ctxGetter && ctxGetter();
    if (!a) return;
    if (a.state === 'suspended') {
      a.resume().catch(() => {});
    }
    const t = a.currentTime + 0.01;
    const o = a.createOscillator();
    const g = a.createGain();
    o.connect(g).connect(a.destination);
    if (kind === 'boing') {
      o.type = 'sine';
      o.frequency.setValueAtTime(260, t);
      o.frequency.exponentialRampToValueAtTime(720, t + 0.18);
      o.frequency.exponentialRampToValueAtTime(380, t + 0.4);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.14, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.5);
      o.start(t);
      o.stop(t + 0.52);
    } else if (kind === 'lift') {
      o.type = 'triangle';
      o.frequency.setValueAtTime(300, t);
      o.frequency.exponentialRampToValueAtTime(560, t + 0.12);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(0.11, t + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.16);
      o.start(t);
      o.stop(t + 0.18);
    } else if (kind === 'drop') {
      o.type = 'sine';
      o.frequency.setValueAtTime(480, t);
      o.frequency.exponentialRampToValueAtTime(180, t + 0.22);
      g.gain.setValueAtTime(0.09, t);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.25);
      o.start(t);
      o.stop(t + 0.27);
    } else if (kind === 'land') {
      o.type = 'sine';
      o.frequency.setValueAtTime(170, t);
      o.frequency.exponentialRampToValueAtTime(72, t + 0.12);
      g.gain.setValueAtTime(0.14, t);
      g.gain.exponentialRampToValueAtTime(0.0001, t + 0.15);
      o.start(t);
      o.stop(t + 0.17);
    }
  };
}
