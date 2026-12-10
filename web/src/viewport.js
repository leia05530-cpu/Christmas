/**
 * 极光圣诞奇幻乐园 v22.0 · 手机扫码自动全屏横屏引擎与触控坐标映射器 (viewport.js)
 * 核心能力：
 * 1. 当手机竖握打开页面（微信扫码 / Safari / Chrome，即使开启了系统竖屏锁定）时，
 *    自动为 <html> 注入 `force-mobile-landscape` 并按精确像素尺寸旋转 90° 铺满全屏，呈现 16:9 影院横屏视野！
 * 2. 若用户将手机物理横放且系统已切换为原生横屏 (window.innerWidth >= window.innerHeight)，自动切回 0° 原生横屏，绝不双重旋转！
 * 3. 统一转换所有 Pointer / Touch / NDC / 摇杆与视角滑动增量，确保横屏旋转状态下触控 100% 精准跟手！
 */

export function isHandheldDevice() {
  const w = window.innerWidth || 1280;
  const h = window.innerHeight || 800;
  const minSide = Math.min(w, h);
  const maxSide = Math.max(w, h);
  const finePointer = Boolean(window.matchMedia && window.matchMedia('(any-pointer: fine)').matches);
  const coarse = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  const touch = 'ontouchstart' in window || (navigator.maxTouchPoints || 0) > 0;
  const mobileUA = /Android|iPhone|iPad|iPod|Mobile|MicroMessenger/i.test(navigator.userAgent || '');
  // 真实手机/平板UA或纯触屏小视口才判定为掌上设备，避免 1280x720 触控笔记本或内置测试视口误触发 90° 旋转或触控键！
  if (mobileUA && minSide <= 960) return true;
  if (!finePointer && coarse && minSide <= 920 && maxSide <= 1180) return true;
  if (!finePointer && touch && minSide <= 560) return true;
  return maxSide <= 900 && minSide <= 500;
}

let _lastPhysW = -1;
let _lastPhysH = -1;
let _lastRotated = null;
let _lastHandheld = null;

export function syncMobileLandscapeViewport() {
  const docEl = document.documentElement;
  if (!docEl) return false;
  const vv = window.visualViewport;
  const physW = Math.max(2, Math.round((vv && vv.width) || window.innerWidth || 390));
  const physH = Math.max(2, Math.round((vv && vv.height) || window.innerHeight || 844));
  const handheld = isHandheldDevice();
  const shouldRotate = handheld && physW < physH;

  const unchanged =
    _lastRotated === shouldRotate &&
    _lastHandheld === handheld &&
    Math.abs(physW - _lastPhysW) < 2 &&
    Math.abs(physH - _lastPhysH) < 2;
  if (unchanged) {
    return shouldRotate;
  }
  _lastPhysW = physW;
  _lastPhysH = physH;
  _lastRotated = shouldRotate;
  _lastHandheld = handheld;

  if (shouldRotate) {
    docEl.classList.add('force-mobile-landscape');
    docEl.style.setProperty('--phys-w', `${physW}px`);
    docEl.style.setProperty('--phys-h', `${physH}px`);
    docEl.style.setProperty('--app-w', `${physH}px`);
    docEl.style.setProperty('--app-h', `${physW}px`);
  } else {
    docEl.classList.remove('force-mobile-landscape');
    docEl.style.removeProperty('--phys-w');
    docEl.style.removeProperty('--phys-h');
    docEl.style.removeProperty('--app-w');
    docEl.style.removeProperty('--app-h');
  }

  if (document.body) {
    document.body.classList.toggle('mobile-landscape-hud', handheld);
  }
  return shouldRotate;
}

export function isForcedLandscape() {
  return document.documentElement.classList.contains('force-mobile-landscape');
}

export function getAppSize() {
  const vv = window.visualViewport;
  const physW = Math.max(2, Math.round((vv && vv.width) || window.innerWidth || 1280));
  const physH = Math.max(2, Math.round((vv && vv.height) || window.innerHeight || 800));
  if (isForcedLandscape()) {
    return { width: physH, height: physW, rotated: true };
  }
  return { width: physW, height: physH, rotated: false };
}

/**
 * 将浏览器物理视口事件坐标 (e.clientX, e.clientY) 转换为横屏应用逻辑坐标 (x: 0..appW, y: 0..appH)
 * 当 body 以 top:0; left:physW; transform-origin:0 0; rotate(90deg) 顺时针旋转时：
 * 物理 X = physW - appY, 物理 Y = appX  =>  appX = clientY, appY = physW - clientX
 */
export function toAppCoords(clientX, clientY) {
  if (isForcedLandscape()) {
    const vv = window.visualViewport;
    const physW = (vv && vv.width) || window.innerWidth || 390;
    return {
      x: clientY,
      y: physW - clientX,
    };
  }
  return { x: clientX, y: clientY };
}

/**
 * 将浏览器物理位移增量 (dClientX, dClientY) 转换为横屏应用逻辑位移增量 (dx, dy)
 */
export function toAppDelta(dClientX, dClientY) {
  if (isForcedLandscape()) {
    return {
      dx: dClientY,
      dy: -dClientX,
    };
  }
  return { dx: dClientX, dy: dClientY };
}

/**
 * 将事件坐标直接转换为 Three.js 标准设备坐标 NDC (-1..+1)
 */
export function toAppNDC(clientX, clientY) {
  const { width, height } = getAppSize();
  const { x, y } = toAppCoords(clientX, clientY);
  return {
    x: (x / Math.max(1, width)) * 2 - 1,
    y: -(y / Math.max(1, height)) * 2 + 1,
  };
}

/**
 * 计算某个元素中心点在横屏应用逻辑坐标系中的位置（如虚拟摇杆圆心）
 */
export function getElementAppCenter(el) {
  const rc = el.getBoundingClientRect();
  const cxPhys = rc.left + rc.width * 0.5;
  const cyPhys = rc.top + rc.height * 0.5;
  return toAppCoords(cxPhys, cyPhys);
}

/**
 * 在支持 Screen Orientation API 的安卓浏览器全屏时尝试锁定原生横屏（静默降级不报错）
 */
export function tryLockNativeLandscape() {
  try {
    if (screen.orientation && typeof screen.orientation.lock === 'function') {
      screen.orientation.lock('landscape').catch(() => {});
    }
  } catch (_e) {}
}

syncMobileLandscapeViewport();
window.addEventListener('resize', syncMobileLandscapeViewport);
window.addEventListener('orientationchange', () => {
  syncMobileLandscapeViewport();
  setTimeout(syncMobileLandscapeViewport, 120);
  setTimeout(syncMobileLandscapeViewport, 360);
});
if (window.visualViewport) {
  window.visualViewport.addEventListener('resize', syncMobileLandscapeViewport);
}
