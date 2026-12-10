/**
 * 22米恢弘圣树奇幻玩法与照片吉祥物系统 v21.0 (tree_magic.js)
 * 学习借鉴并深度融合 YT-smart/christmas-card-skill (MIT License) 四大核心魅力：
 * 1. 🖼️ 圣诞树挂拍立得照片 + 高清拍立得查看器 (#photo-lightbox) + 照片/吉祥物管理面板 (IndexedDB 持久化)
 * 2. ✨ 22米圣树「无缩地柔光升腾溶解 · 璀璨三旋臂星河与双层悬浮拍立得环廊」魔法切换
 * 3. 💌 树顶北极星「火花粒子写字祝福」系统 (点击树下礼盒或按 M 键触发，支持自定义编辑贺卡祝福语并本地保存)
 * 4. 🧸 树前广场 3D 充气照片吉祥物小剧场 (`santa_mini.jpg` + 玩家照片吉祥物，自动跳刀马舞/击掌/追跑/打滚/戳一戳)
 * 5. ✋ 无画面静默 AI 手势控制 (MediaPipe Hands 后台推理，屏幕零摄像头预览框：👋左右挥手丝滑旋转圣树、✋张掌散开星河、✊握拳合拢、☝️食指星光光标、🤏捏合看照片)
 */
import * as THREE from 'three';
import {
  MASCOT_TEMPLATE,
  createPhotoMascot,
  createMascotSound,
  fillMascotBody,
  isTorsoMostlyEmpty,
  composeHeadAvatarMascotCanvas,
  detectPortraitHeadBox,
  loadMascotImage,
} from './mini_mascot.js?v=38.1';
import {
  getAppSize,
  isForcedLandscape,
  isHandheldDevice,
  toAppCoords,
} from './viewport.js?v=38.1';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (x, a, b) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const eio = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

function mkCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w));
  c.height = Math.max(1, Math.round(h));
  return c;
}

function rng(seed = 2026) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

/* ---------- IndexedDB 存储：树上照片与自定义 3D 吉祥物刷新后依然保留 ---------- */
const treeDB = {
  _db: null,
  open() {
    return (this._db ||= new Promise((res) => {
      try {
        const req = indexedDB.open('aurora-xmas-tree-v17', 1);
        req.onupgradeneeded = () => {
          if (!req.result.objectStoreNames.contains('items')) {
            req.result.createObjectStore('items', { keyPath: 'id' });
          }
        };
        req.onsuccess = () => res(req.result);
        req.onerror = () => res(null);
      } catch (_e) {
        res(null);
      }
    }));
  },
  async tx(mode, fn) {
    const db = await this.open();
    if (!db) return null;
    return new Promise((res) => {
      try {
        const t = db.transaction('items', mode);
        const st = t.objectStore('items');
        const r = fn(st);
        t.oncomplete = () => res(r && r.result);
        t.onerror = () => res(null);
      } catch (_e) {
        res(null);
      }
    });
  },
  put(obj) {
    return this.tx('readwrite', (st) => st.put({ ...obj, at: Date.now() }));
  },
  async all() {
    const r = await this.tx('readonly', (st) => st.getAll());
    return (r || []).sort((a, b) => (a.at || 0) - (b.at || 0));
  },
  del(id) {
    return this.tx('readwrite', (st) => st.delete(id));
  },
  clear() {
    return this.tx('readwrite', (st) => st.clear());
  },
};

/* ---------- 生成温暖复古拍立得相纸贴图 ---------- */
function renderPolaroidCanvas(img, W = 512, caption = '') {
  const H = Math.round(W * 1.2);
  const pad = Math.round(W * 0.068);
  const inner = W - pad * 2;
  const c = mkCanvas(W, H);
  const x = c.getContext('2d');

  const g = x.createLinearGradient(0, 0, 0, H);
  g.addColorStop(0, '#fbf8f1');
  g.addColorStop(1, '#ede3d1');
  x.fillStyle = g;
  x.fillRect(0, 0, W, H);

  x.strokeStyle = 'rgba(130, 100, 60, 0.22)';
  x.lineWidth = Math.max(1, W * 0.006);
  x.strokeRect(1, 1, W - 2, H - 2);

  const iw = img.naturalWidth || img.width || 256;
  const ih = img.naturalHeight || img.height || 256;
  const s = Math.max(inner / iw, inner / ih);
  const sw = inner / s;
  const sh = inner / s;
  x.save();
  x.beginPath();
  x.rect(pad, pad, inner, inner);
  x.clip();
  x.drawImage(img, (iw - sw) / 2, (ih - sh) / 2, sw, sh, pad, pad, inner, inner);
  const vg = x.createRadialGradient(W / 2, pad + inner / 2, inner * 0.34, W / 2, pad + inner / 2, inner * 0.78);
  vg.addColorStop(0, 'rgba(0,0,0,0)');
  vg.addColorStop(1, 'rgba(20,10,5,0.18)');
  x.fillStyle = vg;
  x.fillRect(pad, pad, inner, inner);
  x.restore();

  x.strokeStyle = 'rgba(0,0,0,0.08)';
  x.strokeRect(pad, pad, inner, inner);

  if (caption) {
    x.fillStyle = '#5c4632';
    x.font = `600 ${Math.max(12, Math.round(W * 0.052))}px "Kaiti SC", "STKaiti", "KaiTi", "Microsoft YaHei", serif`;
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    x.fillText(caption.slice(0, 14), W / 2, pad + inner + (H - pad - inner) * 0.52);
  } else {
    // 金色小雪花暗纹
    x.fillStyle = 'rgba(198, 150, 58, 0.45)';
    x.font = `${Math.max(11, Math.round(W * 0.044))}px serif`;
    x.textAlign = 'center';
    x.textBaseline = 'middle';
    x.fillText('✦ Aurora Christmas ✦', W / 2, pad + inner + (H - pad - inner) * 0.54);
  }
  return c;
}

/* ---------- 生成节日手绘记忆示例卡（初始挂满圣诞树，用户上传后可替换或追加） ---------- */
function renderFestiveMemoryDemo(idx) {
  const S = 512;
  const c = mkCanvas(S, S);
  const x = c.getContext('2d');
  const themes = [
    { bg0: '#0d2240', bg1: '#1d4c6e', acc: '#64f5d8', title: '极光初雪之夜', icon: '🌌' },
    { bg0: '#3b101c', bg1: '#7a1f2e', acc: '#ffd678', title: '圣诞热红酒市集', icon: '🎄' },
    { bg0: '#132d26', bg1: '#235946', acc: '#ffe6a3', title: '环树蒸汽小火车', icon: '🚂' },
    { bg0: '#1c183b', bg1: '#3b2d6e', acc: '#ff9ad5', title: '花环摩天轮之巅', icon: '🎡' },
    { bg0: '#2d1c12', bg1: '#633d22', acc: '#ffd27a', title: '皇家巴洛克木马', icon: '🎠' },
    { bg0: '#0f2838', bg1: '#1c546e', acc: '#8ef6ff', title: '飞天驯鹿雪橇队', icon: '🦌' },
    { bg0: '#2e1429', bg1: '#61264f', acc: '#ffe094', title: '漫天孔明许愿灯', icon: '🏮' },
    { bg0: '#15243b', bg1: '#284b73', acc: '#ffcf70', title: '极光巨龙大回环', icon: '🎢' },
    { bg0: '#2b1818', bg1: '#5c2828', acc: '#fff0c2', title: '姜饼屋温暖壁炉', icon: '🏠' },
  ];
  const th = themes[idx % themes.length];
  const gr = x.createLinearGradient(0, 0, 0, S);
  gr.addColorStop(0, th.bg0);
  gr.addColorStop(1, th.bg1);
  x.fillStyle = gr;
  x.fillRect(0, 0, S, S);

  // 柔光极光带
  const ag = x.createRadialGradient(S * 0.5, S * 0.25, 10, S * 0.5, S * 0.3, S * 0.55);
  ag.addColorStop(0, th.acc + '66');
  ag.addColorStop(1, 'rgba(255,255,255,0)');
  x.fillStyle = ag;
  x.fillRect(0, 0, S, S);

  // 远景雪坡与松树剪影
  const r = rng(100 + idx * 37);
  for (let i = 0; i < 48; i++) {
    x.fillStyle = `rgba(255,255,255,${0.35 + r() * 0.55})`;
    x.beginPath();
    x.arc(r() * S, r() * S * 0.78, 1.2 + r() * 3.2, 0, Math.PI * 2);
    x.fill();
  }
  x.fillStyle = 'rgba(240, 247, 255, 0.92)';
  x.beginPath();
  x.moveTo(0, S);
  x.quadraticCurveTo(S * 0.32, S * 0.76, S * 0.65, S * 0.84);
  x.quadraticCurveTo(S * 0.85, S * 0.88, S, S * 0.79);
  x.lineTo(S, S);
  x.closePath();
  x.fill();

  // 金色双线画框
  x.strokeStyle = th.acc;
  x.lineWidth = 3;
  x.strokeRect(22, 22, S - 44, S - 44);

  // 中心节日徽章与标题
  x.font = '108px "Segoe UI Emoji", "Apple Color Emoji", sans-serif';
  x.textAlign = 'center';
  x.textBaseline = 'middle';
  x.fillText(th.icon, S / 2, S * 0.43);

  x.fillStyle = '#ffffff';
  x.font = 'bold 36px "Microsoft YaHei", "PingFang SC", sans-serif';
  x.fillText(th.title, S / 2, S * 0.67);

  x.fillStyle = th.acc;
  x.font = '600 20px Georgia, serif';
  x.fillText('2026 · MERRY CHRISTMAS', S / 2, S * 0.75);

  return { canvas: c, caption: th.title };
}

export class ChristmasTreeMagicSystem {
  constructor(options) {
    this.scene = options.scene;
    this.camera = options.camera;
    this.renderer = options.renderer;
    this.islandRoot = options.islandRoot;
    this.wonderlandFX = options.wonderlandFX;
    this.auraPoints = options.auraPoints || null;
    this.sampleGroundHeight = options.sampleGroundHeight || (() => 0.45);
    this.obstacleCircles = options.obstacleCircles || [];
    this.getAudioContext = options.getAudioContext || (() => null);
    this.isMuted = options.isMuted || (() => false);
    this.canMascotInteract = options.canMascotInteract || (() => true);
    this.onOrbitDelta = options.onOrbitDelta || (() => {});
    this.onScatterBlend = options.onScatterBlend || (() => {});
    this.onToast = options.onToast || (() => {});
    this.assetVer = options.assetVer || '?v=21.0';
    this.initialCard = options.initialCard || null;
    this.isShareViewer = Boolean(this.initialCard && this.initialCard.isShareViewer);

    // 14.5m 黄金比例七层精雕冷杉圣诞树几何包络参数 (x=0, z=0, y=0.68..14.56m)，树顶五角金星上方留有澄澈极光夜空，入场一眼完整尽览！
    this.TREE = {
      y0: 0.68,
      H: 13.15,
      Rb: 4.88,
      starBaseY: 14.56,
      cloudCenter: new THREE.Vector3(0, 7.1, 0),
    };
    this.RIB = { turns: 3.4, a0: 0.58, h0: 0.045, hs: 0.84 };
    this.PHOTO_LEAN = Math.atan((this.TREE.Rb * 0.96) / this.TREE.H) * 0.94;

    // 圣树总旋转枢轴：统一承载 7,800 簇精雕松针枝叶、流金缎带、珍珠串、镜面彩球、暖金微灯、五角顶星、拍立得与散开星河！
    this.treeSpinGroup = new THREE.Group();
    this.treeSpinGroup.name = 'GrandTree_MasterSpinPivot';
    this.scene.add(this.treeSpinGroup);
    this.treeYaw = 0;
    this.treeSpinVel = 0;
    this._camLocal = new THREE.Vector3();

    this.photoItems = [];
    this.photos = [];
    this.photoGroup = new THREE.Group();
    this.photoGroup.name = 'GrandTree_PolaroidOrnaments';
    this.treeSpinGroup.add(this.photoGroup);
    this.photoClickMeshes = [];
    this.giftClickMeshes = [];
    this.photoSharedMats = null;
    this.lbIndex = 0;

    // 7层精雕棱镜星钻冷杉程序化树体组件引用（纯 GPU uScatter + uIntroGrow 统一驱动，散开与创世生长零 CPU 矩阵循环！）
    this.FIR = {
      group: null,
      trunk: null,
      innerTiers: null,
      limbsIM: null,
      ldata: [],
      branchesIM: null,
      bdata: [],
      ribbon: null,
      ribIdx: 0,
      silkRibbon: null,
      silkRibIdx: 0,
      pearlsIM: null,
      pearlN: 0,
      pdata: [],
      ornamentsIM: null,
      odata: [],
      bellsIM: null,
      bowsIM: null,
      candlesIM: null,
      lightsPts: null,
      prismStardustPts: null,
      baseRipplePts: null,
      starGroup: null,
      starMesh: null,
      starCrystalOrb: null,
      starFinial: null,
      starHalo: null,
      uScatter: { value: 0 },
      uIntroGrow: { value: 1.0 },
      uCrownIgnite: { value: 1.0 },
      uTime: { value: 0 },
    };

    // 圣诞树银河散开状态
    this.SC = {
      e: 0,
      target: 0,
      last: -1,
      starNode: null,
      starBasePos: new THREE.Vector3(0, 14.56, 0),
      nebulaGroup: null,
      nebulaSprites: [],
      sparkPoints: null,
      ribbonDust: null,
      cubesIM: null,
      ballsIM: null,
      pieces: [],
      pointsScale: { value: 600 },
    };

    // 星光粒子写字祝福状态（开场动画结束后固定只浮现纯英文「Merry Christmas」，完全展开场景后可随时自定义修改祝福语）
    this.CARD_KEY = 'aurora-xmas-blessing-v36_1';
    this.cardData = {
      title: 'Merry Christmas',
      to: '',
      message: '',
      from: '',
      date: '',
    };
    if (this.initialCard && (this.initialCard.hasCardFile || this.isShareViewer)) {
      for (const k of ['title', 'to', 'message', 'from', 'date']) {
        if (this.initialCard[k] !== undefined && this.initialCard[k] !== null) {
          this.cardData[k] = String(this.initialCard[k]);
        }
      }
    }
    if (!this.isShareViewer) {
      this.loadSavedBlessingText();
    }
    this.msgFX = {
      writing: false,
      settledStatic: false,
      stageGreeting: false,
      raf: 0,
      tickFn: null,
      sprite: null,
      afterClose: null,
    };

    // 树前 3D 充气吉祥物小剧场状态
    this.mascotGroup = new THREE.Group();
    this.mascotGroup.name = 'TreePlaza_PhotoMascots';
    this.scene.add(this.mascotGroup);
    this.mascots = [];
    this.pairs = [];
    this.mascotSnd = createMascotSound(() => (this.isMuted() ? null : this.getAudioContext()));

    // 虚线小人对齐工坊状态
    this.AL = {
      img: null,
      srcUrl: '',
      revokeOnClose: false,
      x: 0,
      y: 0,
      s: 1,
      r: 0,
      base: 1,
      W: 330,
      H: 440,
      headOnly: false,
      fb: null,
      ptrs: new Map(),
      pinch: null,
      raf: 0,
    };

    // AI 摄像头手势控制状态（支持独立后台 Worker 零阻塞推理）
    this.HAND = {
      on: false,
      starting: false,
      permissionDenied: false,
      worker: null,
      workerReady: false,
      workerBusy: false,
      lmk: null,
      lmkPromise: null,
      stream: null,
      cand: '',
      stable: 0,
      label: '',
      palmX: null,
      cur: { x: 0, y: 0 },
      ptr: { x: 0, y: 0, on: false },
      pinchP: 0,
      hover: -1,
      lastHoverMs: 0,
      lastHoverX: -999,
      lastHoverY: -999,
      pinchAt: 0,
      lastVideoT: -1,
      lastApplyMs: 0,
      _retryBound: false,
    };

    this._v3 = new THREE.Vector3();
    this._v3b = new THREE.Vector3();
    this._m4 = new THREE.Matrix4();
    this._q4 = new THREE.Quaternion();
    this._euler = new THREE.Euler();
    this._ray = new THREE.Raycaster();
    this._ndc = new THREE.Vector2();
    this._mgTab = 'photos';
  }

  treeSmoothRadiusAt(h) {
    // 平滑圆锥外包络（供流金缎带、悬垂珍珠串与拍立得挂绳精确贴合）
    return this.TREE.Rb * (1 - h) * 0.94 + 0.14;
  }

  treeRadiusAt(h) {
    // 7层立体飞檐裙摆分明的诺贝尔冷杉轮廓 Rt(h)（每层底部自然外扬、层腰微收，彻底摆脱生硬单圆锥感！）
    const f = (h * 7) % 1;
    const flare = Math.pow(1 - f, 1.38);
    return this.TREE.Rb * Math.pow(Math.max(0, 1 - h), 1.02) * (0.64 + 0.36 * flare) + 0.08;
  }

  treeYAt(h) {
    return this.TREE.y0 + h * this.TREE.H;
  }

  _ribbonBandsAt(a) {
    const out = [];
    const per = Math.PI * 2;
    const { turns, a0, h0, hs } = this.RIB;
    for (let k = -1; k <= turns + 1; k++) {
      const wrapped = (((a - a0) % per) + per) % per;
      const t = (wrapped + per * k) / (turns * per);
      if (t >= 0 && t <= 1) {
        out.push({ h: h0 + t * hs, t });
      }
    }
    return out;
  }

  _fitBetweenRibbon(h, a, drop, hh) {
    const H = this.TREE.H;
    const top = (d) => d - drop / H;
    const bot = (d) => d - (drop + hh + 0.08) / H;
    const bands = this._ribbonBandsAt(a).map((b) => {
      const half = (0.28 * (1 - b.t * 0.46) * 0.5 + 0.14) / H;
      return [b.h - half, b.h + half];
    });
    const hits = (d) => bands.some(([lo, hi]) => bot(d) < hi && top(d) > lo);
    if (!hits(h)) return h;
    for (let k = 1; k <= 65; k++) {
      for (const sg of [1, -1]) {
        const d = h + sg * k * 0.004;
        if (d > 0.11 && d < 0.88 && !hits(d)) return d;
      }
    }
    return h;
  }

  onResize() {
    const h = getAppSize().height || 720;
    const pr = this.renderer.getPixelRatio();
    this.SC.pointsScale.value = (h * pr) / (2 * Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)));
  }

  async init() {
    this.onResize();
    this._collectGrandTreeNodes();
    this._setupGalaxyScatter();
    this._bindDomUI();
    await this._initPhotosOnly();
  }

  bindIslandGifts(islandRoot) {
    if (!islandRoot) return;
    this.islandRoot = islandRoot;
    const giftPalettes = [
      [0xb3121f, 0xe8c873],
      [0xf3e6cc, 0xc9952f],
      [0x195432, 0xf1d98a],
      [0x8f0e19, 0xf3e3b5],
      [0xd4a640, 0xb3121f],
    ];
    islandRoot.traverse((o) => {
      if (!o.name) return;
      if (o.name === 'GrandTree_NordicKnittedRug') return;
      if (o.name.startsWith('GrandTree_GiftBox_')) {
        if (o.isMesh && !o.userData.isBlessingGift) {
          o.userData.isBlessingGift = true;
          this.giftClickMeshes.push(o);
          const gIdx = parseInt(o.name.split('_').pop() || '0', 10) || 0;
          const [boxHex] = giftPalettes[gIdx % giftPalettes.length];
          o.material = new THREE.MeshStandardMaterial({
            color: boxHex,
            roughness: 0.48,
            metalness: 0.06,
            envMapIntensity: 0.68,
            emissive: boxHex,
            emissiveIntensity: 0.08,
          });
        }
        return;
      }
      if (o.name.startsWith('GrandTree_GiftRibbon_')) {
        if (o.isMesh && !o.userData.isBlessingGift) {
          o.userData.isBlessingGift = true;
          this.giftClickMeshes.push(o);
          const gIdx = parseInt(o.name.split('_').pop() || '0', 10) || 0;
          const [, ribHex] = giftPalettes[gIdx % giftPalettes.length];
          o.material = new THREE.MeshStandardMaterial({
            color: ribHex,
            roughness: 0.26,
            metalness: 0.78,
            envMapIntensity: 1.25,
            emissive: ribHex,
            emissiveIntensity: 0.12,
          });
        }
        return;
      }
      if (o.name === 'Tree_Top_PolarStar' || o.name.startsWith('GrandTree_')) {
        o.visible = false;
      }
    });
  }

  /* ============================================================================
   * 1. 隐藏旧版低模圆锥壳体，精雕 7,800 簇分层松针诺贝尔冷杉 + 流金缎带 + 珍珠串 + 立体五角顶星
   * ========================================================================== */
  _collectGrandTreeNodes() {
    if (this.islandRoot) {
      this.bindIslandGifts(this.islandRoot);
    }

    this._buildArtisanNobleFir();

    if (this.auraPoints) {
      this.treeSpinGroup.attach(this.auraPoints);
    }
  }

  _injectInstancedScatterShader(mat, uScatterUniform, cacheKey) {
    const uGrowUniform = this.FIR.uIntroGrow;
    mat.customProgramCacheKey = () => cacheKey;
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.uScatter = uScatterUniform;
      shader.uniforms.uIntroGrow = uGrowUniform;
      shader.vertexShader = shader.vertexShader
        .replace(
          '#include <common>',
          /* glsl */ `
          #include <common>
          attribute float aTh;
          attribute float aGrowH;
          uniform float uScatter;
          uniform float uIntroGrow;
        `
        )
        .replace(
          '#include <begin_vertex>',
          /* glsl */ `
          #include <begin_vertex>
          float _scDissolve = smoothstep(aTh * 0.35, aTh * 0.35 + 0.16, uScatter);
          float _growKeep = smoothstep(aGrowH * 0.84, aGrowH * 0.84 + 0.16, uIntroGrow);
          float _scKeep = (1.0 - _scDissolve) * _growKeep;
          transformed *= max(_scKeep, 0.002);
        `
        )
        .replace(
          '#include <project_vertex>',
          /* glsl */ `
          #include <project_vertex>
          if (_scKeep <= 0.004) {
            gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
          }
        `
        );
    };
    return mat;
  }

  _buildArtisanNobleFir() {
    const r = rng(20261225);
    const rand = (a, b) => a + (b - a) * r();
    const pick = (arr) => arr[Math.floor(r() * arr.length)];
    const isMob = isHandheldDevice();

    const grp = new THREE.Group();
    grp.name = 'ArtisanNobleFir_Root';
    this.treeSpinGroup.add(grp);
    this.FIR.group = grp;

    const up = new THREE.Vector3(0, 1, 0);
    const m4 = new THREE.Matrix4();
    const q4 = new THREE.Quaternion();
    const v3 = new THREE.Vector3();
    const cc = new THREE.Color();
    const uScatter = this.FIR.uScatter;

    const mergeParts = (parts) => {
      const P = [];
      const N = [];
      const C = [];
      const tmpC = new THREE.Color();
      for (const [g0, hex] of parts) {
        const g = g0.index ? g0.toNonIndexed() : g0;
        if (!g.getAttribute('normal')) g.computeVertexNormals();
        tmpC.set(hex);
        const pa = g.getAttribute('position');
        const na = g.getAttribute('normal');
        for (let i = 0; i < pa.count; i++) {
          P.push(pa.getX(i), pa.getY(i), pa.getZ(i));
          N.push(na.getX(i), na.getY(i), na.getZ(i));
          C.push(tmpC.r, tmpC.g, tmpC.b);
        }
      }
      const out = new THREE.BufferGeometry();
      out.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
      out.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
      out.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
      return out;
    };

    // 1) 暖深雪松木主树干 + 外探木质枝干（GPU uScatter 消融，零 CPU 循环！）
    const TH = this.treeYAt(0.96);
    const trunkMat = new THREE.MeshStandardMaterial({
      color: 0x4a2c17,
      roughness: 0.90,
      metalness: 0.0,
      envMapIntensity: 0.28,
    });
    const trunk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.06, 0.42, TH, 12).translate(0, TH * 0.5, 0),
      trunkMat
    );
    trunk.castShadow = true;
    grp.add(trunk);
    this.FIR.trunk = trunk;

    const limbGeo = new THREE.CylinderGeometry(0.55, 1.0, 1.0, 5, 1).translate(0, 0.5, 0);
    const WH = isMob ? 10 : 14;
    const ldata = [];
    for (let w = 0; w < WH; w++) {
      const h = 0.03 + (w / WH) * 0.88;
      const n = Math.max(3, Math.round(6 - h * 3.5));
      const a0 = r() * Math.PI * 2;
      for (let k = 0; k < n; k++) {
        const a = a0 + (k / n) * Math.PI * 2 + rand(-0.22, 0.22);
        const Rr = this.treeRadiusAt(h);
        const startR = Rr * 0.48;
        const L = Rr * rand(0.36, 0.48);
        const r0 = 0.058 * (1 - h) + 0.018;
        const dir = new THREE.Vector3(Math.sin(a), -rand(0.14, 0.30), Math.cos(a)).normalize();
        const p = new THREE.Vector3(Math.sin(a) * startR, this.treeYAt(h) + rand(-0.06, 0.06), Math.cos(a) * startR);
        const th = clamp(rand(0, 0.35) + h * 0.25);
        ldata.push({ p, q: new THREE.Quaternion().setFromUnitVectors(up, dir), L, r: r0, th, h });
      }
    }
    const limbThArr = new Float32Array(ldata.length);
    const limbGrowArr = new Float32Array(ldata.length);
    const limbMat = this._injectInstancedScatterShader(trunkMat.clone(), uScatter, 'fir_limb_scatter_v250');
    const limbsIM = new THREE.InstancedMesh(limbGeo, limbMat, ldata.length);
    ldata.forEach((l, i) => {
      m4.compose(l.p, l.q, v3.set(l.r, l.L, l.r));
      limbsIM.setMatrixAt(i, m4);
      limbThArr[i] = l.th;
      limbGrowArr[i] = l.h;
    });
    limbGeo.setAttribute('aTh', new THREE.InstancedBufferAttribute(limbThArr, 1));
    limbGeo.setAttribute('aGrowH', new THREE.InstancedBufferAttribute(limbGrowArr, 1));
    limbsIM.instanceMatrix.needsUpdate = true;
    grp.add(limbsIM);
    this.FIR.limbsIM = limbsIM;
    this.FIR.ldata = ldata;

    // 2) 七层宝塔深邃丝绒翡翠内影核（提供高对比度暗部承托，让表层万千棱镜星钻与挂片晶莹浮现，告别死板泥塑感！）
    const innerParts = [];
    for (let t = 0; t < 7; t++) {
      const hLo = t / 7;
      const hHi = Math.min(0.985, (t + 1.22) / 7);
      const yLo = this.treeYAt(hLo) - 0.12;
      const yHi = this.treeYAt(hHi);
      const segH = yHi - yLo;
      const rBot = this.treeRadiusAt(hLo + 0.02) * 0.66;
      const rTop = t === 6 ? 0.04 : this.treeRadiusAt(Math.min(0.96, hHi)) * 0.44;
      const cg = new THREE.CylinderGeometry(rTop, rBot, segH, 24, 1, false).translate(0, yLo + segH * 0.5, 0);
      innerParts.push([cg, t % 2 === 0 ? '#041812' : '#072219']);
    }
    const innerGeo = mergeParts(innerParts);
    const innerTiers = new THREE.Mesh(
      innerGeo,
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.94,
        metalness: 0.0,
        emissive: 0x051c14,
        emissiveIntensity: 0.18,
      })
    );
    innerTiers.castShadow = true;
    innerTiers.receiveShadow = true;
    grp.add(innerTiers);
    this.FIR.innerTiers = innerTiers;

    // 3) 3,100 簇深邃午夜冷杉松针枝束（裙边缀满银霜冰晶与珠光香槟梢尖，100% GPU uScatter + uIntroGrow 驱动！）
    const branchCount = isMob ? 1650 : 3100;
    const coneGeo = new THREE.ConeGeometry(0.088, 1.0, 6, 1).translate(0, 0.5, 0).toNonIndexed();
    coneGeo.computeVertexNormals();
    const posAttr = coneGeo.getAttribute('position');
    const vCols = new Float32Array(posAttr.count * 3);
    for (let i = 0; i < posAttr.count; i++) {
      const yNorm = clamp(posAttr.getY(i), 0, 1);
      const shade = 0.36 + 0.64 * Math.pow(yNorm, 0.85);
      vCols[i * 3] = shade * (0.94 + 0.12 * yNorm);
      vCols[i * 3 + 1] = shade;
      vCols[i * 3 + 2] = shade * (0.98 + 0.14 * yNorm);
    }
    coneGeo.setAttribute('color', new THREE.BufferAttribute(vCols, 3));

    const branchMat = this._injectInstancedScatterShader(
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.64,
        metalness: 0.08,
        envMapIntensity: 0.68,
        emissive: 0x092b1c,
        emissiveIntensity: 0.24,
      }),
      uScatter,
      'fir_branch_scatter_v250'
    );
    const branchesIM = new THREE.InstancedMesh(coneGeo, branchMat, branchCount);

    const leafPalette = ['#08301c', '#0d4026', '#135232', '#1a643d', '#0f482c', '#207247'];
    const rawBranches = [];
    for (let i = 0; i < branchCount; i++) {
      const h = 1 - Math.sqrt(r()) * 0.988;
      const tierFrac = (h * 7) % 1;
      const a = r() * Math.PI * 2;
      const Rr = this.treeRadiusAt(h);
      const radFrac = h > 0.88 ? rand(0.20, 0.84) : rand(0.50, 0.90);
      const rb = Rr * radFrac;
      const L = clamp((Rr - rb) * 1.18 + rand(0.12, 0.30), 0.36, 1.22);
      const droop = lerp(0.56, 0.24, tierFrac) + rand(-0.08, 0.10);
      const dir = new THREE.Vector3(Math.sin(a), -droop, Math.cos(a))
        .add(new THREE.Vector3(rand(-0.15, 0.15), rand(-0.05, 0.05), rand(-0.15, 0.15)))
        .normalize();
      const q = new THREE.Quaternion().setFromUnitVectors(up, dir);
      const p = new THREE.Vector3(Math.sin(a) * rb, this.treeYAt(h) + rand(-0.06, 0.12), Math.cos(a) * rb);
      const w = rand(1.78, 2.65) * (0.80 + L * 0.20);
      const th = clamp(rand(0, 0.42) + h * 0.24);
      const isSilverRim = tierFrac < 0.24 && radFrac > 0.72 && r() < 0.44;
      const isChampagneTip = !isSilverRim && tierFrac < 0.30 && radFrac > 0.76 && r() < 0.28;
      const hex = isSilverRim
        ? r() < 0.55
          ? '#e8f4ff'
          : '#c6e2fa'
        : isChampagneTip
        ? '#f7e4b4'
        : pick(leafPalette);
      rawBranches.push({
        p,
        q,
        L,
        w,
        h,
        th,
        radFrac,
        hex,
        dh: rand(-0.012, 0.012),
        ds: isSilverRim || isChampagneTip ? 0 : rand(-0.02, 0.04),
        dl: rand(-0.02, 0.04),
      });
    }
    rawBranches.sort((a, b) => b.radFrac - a.radFrac);
    const branchThArr = new Float32Array(rawBranches.length);
    const branchGrowArr = new Float32Array(rawBranches.length);
    const bdata = [];
    for (let i = 0; i < rawBranches.length; i++) {
      const rbItem = rawBranches[i];
      bdata.push({ p: rbItem.p, q: rbItem.q, L: rbItem.L, w: rbItem.w, h: rbItem.h, th: rbItem.th });
      branchThArr[i] = rbItem.th;
      branchGrowArr[i] = rbItem.h;
      m4.compose(rbItem.p, rbItem.q, v3.set(rbItem.w, rbItem.L, rbItem.w));
      branchesIM.setMatrixAt(i, m4);
      cc.set(rbItem.hex).offsetHSL(rbItem.dh, rbItem.ds, rbItem.dl);
      branchesIM.setColorAt(i, cc);
    }
    coneGeo.setAttribute('aTh', new THREE.InstancedBufferAttribute(branchThArr, 1));
    coneGeo.setAttribute('aGrowH', new THREE.InstancedBufferAttribute(branchGrowArr, 1));
    branchesIM.instanceMatrix.needsUpdate = true;
    if (branchesIM.instanceColor) branchesIM.instanceColor.needsUpdate = true;
    grp.add(branchesIM);
    this.FIR.branchesIM = branchesIM;
    this.FIR.bdata = bdata;

    // 4) 纤巧优雅的悬垂流金丝缎带（自然重力微垂弧线 + 0.27m 精致宽度，绝不死板勒树！）
    const ribSeg = 640;
    const { turns, a0: ribA0, h0: ribH0, hs: ribHs } = this.RIB;
    const rv = [];
    const ri = [];
    const slope = new THREE.Vector3();
    const nrm = new THREE.Vector3();
    for (let i = 0; i <= ribSeg; i++) {
      const t = i / ribSeg;
      const h = ribH0 + t * ribHs;
      const a = t * turns * Math.PI * 2 + ribA0;
      const festoon = Math.abs(Math.sin(t * turns * Math.PI * 5.0)) * 0.14 * (1 - t * 0.45);
      const rad = this.treeSmoothRadiusAt(h) + 0.16 + festoon * 0.22;
      const width = 0.27 * (1 - t * 0.46);
      const wav = Math.sin(t * 92.0) * 0.045;
      nrm.set(Math.sin(a), 0, Math.cos(a));
      slope.set(Math.sin(a) * 0.36, -1, Math.cos(a) * 0.36).normalize();
      v3.set(Math.sin(a) * (rad + wav), this.treeYAt(h) - festoon, Math.cos(a) * (rad + wav));
      rv.push(v3.x + slope.x * width * 0.5, v3.y + slope.y * width * 0.5, v3.z + slope.z * width * 0.5);
      rv.push(
        v3.x - slope.x * width * 0.5 + nrm.x * 0.038,
        v3.y - slope.y * width * 0.5,
        v3.z - slope.z * width * 0.5 + nrm.z * 0.038
      );
      if (i < ribSeg) {
        const k = i * 2;
        ri.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
      }
    }
    const ribGeo = new THREE.BufferGeometry();
    ribGeo.setAttribute('position', new THREE.Float32BufferAttribute(rv, 3));
    ribGeo.setIndex(ri);
    ribGeo.computeVertexNormals();
    const ribbon = new THREE.Mesh(
      ribGeo,
      new THREE.MeshStandardMaterial({
        color: 0xf5d782,
        metalness: 0.84,
        roughness: 0.22,
        transparent: true,
        opacity: 0.88,
        side: THREE.DoubleSide,
        emissive: 0xebbe5e,
        emissiveIntensity: 0.20,
        envMapIntensity: 1.35,
      })
    );
    grp.add(ribbon);
    this.FIR.ribbon = ribbon;
    this.FIR.ribIdx = ri.length;

    // 5) 双圈交织悬垂弧线珍珠花环串（主串柔白珍珠 + 副串暖香槟金珠，营造橱窗级奢华层次感！）
    const pearlN1 = isMob ? 320 : 520;
    const pearlN2 = isMob ? 220 : 360;
    const pearlN = pearlN1 + pearlN2;
    const pearlsIM = new THREE.InstancedMesh(
      new THREE.SphereGeometry(0.064, 8, 6),
      new THREE.MeshStandardMaterial({
        color: 0xffffff,
        metalness: 0.45,
        roughness: 0.18,
        emissive: 0xfff2d8,
        emissiveIntensity: 0.16,
        envMapIntensity: 1.05,
      }),
      pearlN
    );
    const pdata = [];
    for (let i = 0; i < pearlN1; i++) {
      const t = i / pearlN1;
      const h = 0.055 + t * 0.82;
      const a = t * 3.3 * Math.PI * 2 + 2.42;
      const sag = Math.abs(Math.sin(t * 3.3 * Math.PI * 4.5)) * 0.28 * (1 - t * 0.35);
      const rad = this.treeSmoothRadiusAt(h) + 0.12;
      const pt = new THREE.Vector3(Math.sin(a) * rad, this.treeYAt(h) - sag, Math.cos(a) * rad);
      m4.makeTranslation(pt.x, pt.y, pt.z);
      pearlsIM.setMatrixAt(i, m4);
      pearlsIM.setColorAt(i, cc.set('#fbf4e6'));
      pdata.push(pt);
    }
    for (let j = 0; j < pearlN2; j++) {
      const idx = pearlN1 + j;
      const t = j / pearlN2;
      const h = 0.09 + t * 0.76;
      const a = -t * 2.8 * Math.PI * 2 + 1.05;
      const sag = Math.abs(Math.sin(t * 2.8 * Math.PI * 4.0)) * 0.25 * (1 - t * 0.35);
      const rad = this.treeSmoothRadiusAt(h) + 0.10;
      const pt = new THREE.Vector3(Math.sin(a) * rad, this.treeYAt(h) - sag, Math.cos(a) * rad);
      m4.compose(pt, q4.identity(), v3.setScalar(0.84));
      pearlsIM.setMatrixAt(idx, m4);
      pearlsIM.setColorAt(idx, cc.set(j % 4 === 0 ? '#d81b2a' : '#f2cf78'));
      pdata.push(pt);
    }
    pearlsIM.instanceMatrix.needsUpdate = true;
    if (pearlsIM.instanceColor) pearlsIM.instanceColor.needsUpdate = true;
    grp.add(pearlsIM);
    this.FIR.pearlsIM = pearlsIM;
    this.FIR.pearlN = pearlN;
    this.FIR.pdata = pdata;

    // 6) 典雅高反光香槟金/暖金珠光/丝绒深红/森绿描金琉璃彩球（含精致鎏金挂帽！100% GPU 顶点着色器驱动，0 CPU 循环！）
    const ornCount = isMob ? 105 : 168;
    const ornGeo = mergeParts([
      [new THREE.SphereGeometry(1.0, 16, 12), '#ffffff'],
      [new THREE.CylinderGeometry(0.24, 0.28, 0.24, 8).translate(0, 1.02, 0), '#f4d27a'],
    ]);
    const ornBaseArr = new Float32Array(ornCount * 4); // pos.x, pos.y, pos.z, scale
    const ornExArr = new Float32Array(ornCount * 4); // ex.x, ex.y, ex.z, d0
    const ornMetaArr = new Float32Array(ornCount * 2); // h, ph

    const ornMat = new THREE.MeshStandardMaterial({
      vertexColors: true,
      color: 0xffffff,
      metalness: 0.86,
      roughness: 0.16,
      envMapIntensity: 1.72,
      emissive: 0x331d0a,
      emissiveIntensity: 0.16,
    });
    ornMat.customProgramCacheKey = () => 'fir_ornament_gpu_v262';
    ornMat.onBeforeCompile = (shader) => {
      shader.uniforms.uScatter = this.FIR.uScatter;
      shader.uniforms.uIntroGrow = this.FIR.uIntroGrow;
      shader.uniforms.uTime = this.FIR.uTime;
      shader.vertexShader = shader.vertexShader
        .replace(
          '#include <common>',
          /* glsl */ `
          #include <common>
          attribute vec4 aOrnBase;
          attribute vec4 aOrnEx;
          attribute vec2 aOrnMeta;
          uniform float uScatter;
          uniform float uIntroGrow;
          uniform float uTime;
        `
        )
        .replace(
          '#include <begin_vertex>',
          /* glsl */ `
          #include <begin_vertex>
          float _ornGrow = smoothstep(aOrnMeta.x * 0.84, aOrnMeta.x * 0.84 + 0.15, uIntroGrow);
          float _ornK = clamp((uScatter - aOrnEx.w) / 0.35, 0.0, 1.0);
          float _ornE = _ornK * _ornK * (3.0 - 2.0 * _ornK);
          float _ornBob = sin(uTime * 1.15 + aOrnMeta.y) * 0.18 * _ornE;
          vec3 _ornCenter = aOrnBase.xyz + aOrnEx.xyz * _ornE + vec3(0.0, _ornBob, 0.0);
          transformed = transformed * (aOrnBase.w * max(_ornGrow, 0.001)) + _ornCenter;
        `
        )
        .replace(
          '#include <project_vertex>',
          /* glsl */ `
          #include <project_vertex>
          if (_ornGrow <= 0.004) {
            gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
          }
        `
        );
    };

    const ornamentsIM = new THREE.InstancedMesh(ornGeo, ornMat, ornCount);
    const ornPalette = [
      '#e2b44c',
      '#f1d584',
      '#cc1626',
      '#f8ebd0',
      '#d49d32',
      '#b81120',
      '#ebd082',
      '#1e683b',
      '#df4d5a',
    ];
    m4.identity();
    for (let i = 0; i < ornCount; i++) {
      const h = 0.04 + Math.pow(r(), 1.20) * 0.86;
      const a = i * 2.39996 + rand(-0.18, 0.18);
      const rad = this.treeRadiusAt(h) * rand(0.93, 1.03);
      const px = Math.sin(a) * rad;
      const py = this.treeYAt(h) - 0.09;
      const pz = Math.cos(a) * rad;
      const s = rand(0.16, 0.29) * (1 - h * 0.40);
      const exAng = a + rand(-0.6, 0.6);
      const exRad = 5.8 + rand(0, 6.4);
      ornBaseArr[i * 4] = px;
      ornBaseArr[i * 4 + 1] = py;
      ornBaseArr[i * 4 + 2] = pz;
      ornBaseArr[i * 4 + 3] = s;
      ornExArr[i * 4] = Math.sin(exAng) * exRad - px;
      ornExArr[i * 4 + 1] = this.TREE.cloudCenter.y + rand(-2.6, 3.4) - py;
      ornExArr[i * 4 + 2] = Math.cos(exAng) * exRad - pz;
      ornExArr[i * 4 + 3] = 0.10 + rand(0, 0.35);
      ornMetaArr[i * 2] = h;
      ornMetaArr[i * 2 + 1] = r() * Math.PI * 2;
      ornamentsIM.setMatrixAt(i, m4);
      ornamentsIM.setColorAt(i, cc.set(pick(ornPalette)));
    }
    ornGeo.setAttribute('aOrnBase', new THREE.InstancedBufferAttribute(ornBaseArr, 4));
    ornGeo.setAttribute('aOrnEx', new THREE.InstancedBufferAttribute(ornExArr, 4));
    ornGeo.setAttribute('aOrnMeta', new THREE.InstancedBufferAttribute(ornMetaArr, 2));
    ornamentsIM.frustumCulled = false;
    ornamentsIM.instanceMatrix.needsUpdate = true;
    if (ornamentsIM.instanceColor) ornamentsIM.instanceColor.needsUpdate = true;
    grp.add(ornamentsIM);
    this.FIR.ornamentsIM = ornamentsIM;

    // 6B) 28 朵立体圣诞红丝绒蝴蝶结 + 34 枚鎏金圣诞小铜铃 + 48 盏欧式暖白泪滴烛光球（纯 GPU uScatter + uIntroGrow 驱动！）
    const bowCount = isMob ? 18 : 28;
    const bowGeo = mergeParts([
      [new THREE.SphereGeometry(0.068, 8, 6), '#f4cd6c'],
      [new THREE.ConeGeometry(0.16, 0.28, 8).rotateZ(Math.PI * 0.5).translate(-0.13, 0.02, 0).scale(1.0, 0.72, 0.42), '#d11525'],
      [new THREE.ConeGeometry(0.16, 0.28, 8).rotateZ(-Math.PI * 0.5).translate(0.13, 0.02, 0).scale(1.0, 0.72, 0.42), '#d11525'],
      [new THREE.BoxGeometry(0.075, 0.28, 0.024).rotateZ(0.32).translate(-0.085, -0.15, 0.01), '#b5101e'],
      [new THREE.BoxGeometry(0.075, 0.28, 0.024).rotateZ(-0.32).translate(0.085, -0.15, 0.01), '#b5101e'],
    ]);
    const bowThArr = new Float32Array(bowCount);
    const bowGrowArr = new Float32Array(bowCount);
    const bowMat = this._injectInstancedScatterShader(
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.42,
        metalness: 0.14,
        emissive: 0x4c070e,
        emissiveIntensity: 0.24,
        envMapIntensity: 0.85,
      }),
      uScatter,
      'fir_bow_scatter_v250'
    );
    const bowsIM = new THREE.InstancedMesh(bowGeo, bowMat, bowCount);
    for (let i = 0; i < bowCount; i++) {
      const tier = i % 6;
      const h = (tier + 0.22) / 7 + rand(-0.018, 0.022);
      const a = (i / bowCount) * Math.PI * 2 + tier * 0.52 + 0.15;
      const rad = this.treeRadiusAt(h) * 0.99 + 0.06;
      v3.set(Math.sin(a) * rad, this.treeYAt(h) - 0.02, Math.cos(a) * rad);
      q4.setFromEuler(this._euler.set(-0.14, a, 0, 'YXZ'));
      const sc = lerp(1.18, 0.76, h);
      m4.compose(v3, q4, this._v3b.set(sc, sc, sc));
      bowsIM.setMatrixAt(i, m4);
      bowThArr[i] = clamp(0.10 + h * 0.36);
      bowGrowArr[i] = h;
    }
    bowGeo.setAttribute('aTh', new THREE.InstancedBufferAttribute(bowThArr, 1));
    bowGeo.setAttribute('aGrowH', new THREE.InstancedBufferAttribute(bowGrowArr, 1));
    bowsIM.instanceMatrix.needsUpdate = true;
    grp.add(bowsIM);
    this.FIR.bowsIM = bowsIM;

    const bellCount = isMob ? 22 : 34;
    const bellGeo = mergeParts([
      [new THREE.CylinderGeometry(0.048, 0.125, 0.18, 10).translate(0, -0.06, 0), '#f6d472'],
      [new THREE.TorusGeometry(0.122, 0.020, 6, 12).rotateX(Math.PI * 0.5).translate(0, -0.15, 0), '#ffe494'],
      [new THREE.SphereGeometry(0.042, 8, 6).translate(0, -0.17, 0), '#e5a938'],
      [new THREE.SphereGeometry(0.045, 8, 6).translate(0, 0.04, 0.03), '#ce1626'],
    ]);
    const bellThArr = new Float32Array(bellCount);
    const bellGrowArr = new Float32Array(bellCount);
    const bellMat = this._injectInstancedScatterShader(
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.20,
        metalness: 0.88,
        emissive: 0x5c3e0c,
        emissiveIntensity: 0.24,
        envMapIntensity: 1.65,
      }),
      uScatter,
      'fir_bell_scatter_v250'
    );
    const bellsIM = new THREE.InstancedMesh(bellGeo, bellMat, bellCount);
    for (let i = 0; i < bellCount; i++) {
      const tier = i % 7;
      const h = (tier + 0.12) / 7 + rand(0.0, 0.03);
      const a = (i / bellCount) * Math.PI * 2 + 0.42;
      const rad = this.treeRadiusAt(h) * 0.98 + 0.04;
      v3.set(Math.sin(a) * rad, this.treeYAt(h) - 0.05, Math.cos(a) * rad);
      q4.setFromEuler(this._euler.set(0.08, a, Math.sin(i * 1.7) * 0.10, 'YXZ'));
      const sc = lerp(1.22, 0.74, h);
      m4.compose(v3, q4, this._v3b.set(sc, sc, sc));
      bellsIM.setMatrixAt(i, m4);
      bellThArr[i] = clamp(0.08 + h * 0.36);
      bellGrowArr[i] = h;
    }
    bellGeo.setAttribute('aTh', new THREE.InstancedBufferAttribute(bellThArr, 1));
    bellGeo.setAttribute('aGrowH', new THREE.InstancedBufferAttribute(bellGrowArr, 1));
    bellsIM.instanceMatrix.needsUpdate = true;
    grp.add(bellsIM);
    this.FIR.bellsIM = bellsIM;

    const candleCount = isMob ? 32 : 52;
    const candleGeo = new THREE.SphereGeometry(0.072, 8, 8).scale(0.82, 1.48, 0.82).translate(0, 0.08, 0);
    const candleThArr = new Float32Array(candleCount);
    const candleGrowArr = new Float32Array(candleCount);
    const candleMat = this._injectInstancedScatterShader(
      new THREE.MeshStandardMaterial({
        color: 0xfff6dc,
        roughness: 0.24,
        metalness: 0.10,
        emissive: 0xffcb70,
        emissiveIntensity: 1.55,
      }),
      uScatter,
      'fir_candle_scatter_v250'
    );
    const candlesIM = new THREE.InstancedMesh(candleGeo, candleMat, candleCount);
    for (let i = 0; i < candleCount; i++) {
      const tier = i % 7;
      const h = (tier + 0.16) / 7 + rand(-0.01, 0.03);
      const a = i * 2.39996 + 1.1;
      const rad = this.treeRadiusAt(h) * 0.94;
      v3.set(Math.sin(a) * rad, this.treeYAt(h) + 0.06, Math.cos(a) * rad);
      const sc = lerp(1.12, 0.72, h);
      m4.compose(v3, q4.identity(), this._v3b.set(sc, sc, sc));
      candlesIM.setMatrixAt(i, m4);
      candleThArr[i] = clamp(0.08 + h * 0.34);
      candleGrowArr[i] = h;
    }
    candleGeo.setAttribute('aTh', new THREE.InstancedBufferAttribute(candleThArr, 1));
    candleGeo.setAttribute('aGrowH', new THREE.InstancedBufferAttribute(candleGrowArr, 1));
    candlesIM.instanceMatrix.needsUpdate = true;
    grp.add(candlesIM);
    this.FIR.candlesIM = candlesIM;

    // 6C) 反向交织冰晶珠光流光丝带（与香槟金主丝带构成优雅双螺旋礼服线条，复刻 frame_010 & frame_015！）
    {
      const silkSeg = 520;
      const sv = [];
      const si = [];
      const sSlope = new THREE.Vector3();
      const sNrm = new THREE.Vector3();
      for (let i = 0; i <= silkSeg; i++) {
        const t = i / silkSeg;
        const h = 0.035 + t * 0.88;
        const a = -t * 4.2 * Math.PI * 2 + 1.85;
        const festoon = Math.abs(Math.sin(t * 4.2 * Math.PI * 4.0)) * 0.11 * (1 - t * 0.45);
        const rad = this.treeRadiusAt(h) * 1.01 + 0.06;
        const width = 0.14 * (1 - t * 0.50);
        sNrm.set(Math.sin(a), 0, Math.cos(a));
        sSlope.set(Math.sin(a) * 0.34, -1, Math.cos(a) * 0.34).normalize();
        v3.set(Math.sin(a) * rad, this.treeYAt(h) - festoon, Math.cos(a) * rad);
        sv.push(v3.x + sSlope.x * width * 0.5, v3.y + sSlope.y * width * 0.5, v3.z + sSlope.z * width * 0.5);
        sv.push(
          v3.x - sSlope.x * width * 0.5 + sNrm.x * 0.02,
          v3.y - sSlope.y * width * 0.5,
          v3.z - sSlope.z * width * 0.5 + sNrm.z * 0.02
        );
        if (i < silkSeg) {
          const k = i * 2;
          si.push(k, k + 1, k + 2, k + 1, k + 3, k + 2);
        }
      }
      const silkGeo = new THREE.BufferGeometry();
      silkGeo.setAttribute('position', new THREE.Float32BufferAttribute(sv, 3));
      silkGeo.setIndex(si);
      silkGeo.computeVertexNormals();
      const silkRibbon = new THREE.Mesh(
        silkGeo,
        new THREE.MeshBasicMaterial({
          color: 0xeaf8ff,
          transparent: true,
          opacity: 0.52,
          side: THREE.DoubleSide,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      grp.add(silkRibbon);
      this.FIR.silkRibbon = silkRibbon;
      this.FIR.silkRibIdx = si.length;
    }

    // 7) 1,080 颗暖琥珀呼吸灯 + 8,600 颗七层飞檐棱镜星钻粒子衣（复刻《下载.mp4》frame_014~015 晶莹剔透珠宝星尘质感！）
    const lightN = isMob ? 560 : 1080;
    const lPos = new Float32Array(lightN * 3);
    const lCol = new Float32Array(lightN * 3);
    const lSize = new Float32Array(lightN);
    const lPhase = new Float32Array(lightN);
    const lGrow = new Float32Array(lightN);
    const lightHexes = ['#ffd48e', '#fff0cf', '#ffc368', '#ffe3a8', '#fff8e8'];
    for (let i = 0; i < lightN; i++) {
      const h = Math.pow(r(), 1.18) * 0.95;
      const a = r() * Math.PI * 2;
      const rad = this.treeRadiusAt(h) * rand(0.80, 1.04);
      lPos[i * 3] = Math.sin(a) * rad;
      lPos[i * 3 + 1] = this.treeYAt(h) + rand(-0.10, 0.10);
      lPos[i * 3 + 2] = Math.cos(a) * rad;
      cc.set(pick(lightHexes)).multiplyScalar(rand(1.65, 2.35));
      lCol[i * 3] = cc.r;
      lCol[i * 3 + 1] = cc.g;
      lCol[i * 3 + 2] = cc.b;
      lSize[i] = rand(0.11, 0.20);
      lPhase[i] = r();
      lGrow[i] = h;
    }
    const lGeo = new THREE.BufferGeometry();
    lGeo.setAttribute('position', new THREE.BufferAttribute(lPos, 3));
    lGeo.setAttribute('aColor', new THREE.BufferAttribute(lCol, 3));
    lGeo.setAttribute('aSize', new THREE.BufferAttribute(lSize, 1));
    lGeo.setAttribute('aPhase', new THREE.BufferAttribute(lPhase, 1));
    lGeo.setAttribute('aGrowH', new THREE.BufferAttribute(lGrow, 1));
    const lightsPts = new THREE.Points(
      lGeo,
      new THREE.ShaderMaterial({
        uniforms: {
          uTime: { value: 0 },
          uScale: this.SC.pointsScale,
          uOpacity: { value: 1.0 },
          uIntroGrow: this.FIR.uIntroGrow,
        },
        vertexShader: /* glsl */ `
          attribute vec3 aColor;
          attribute float aSize;
          attribute float aPhase;
          attribute float aGrowH;
          uniform float uTime, uScale, uIntroGrow;
          varying vec3 vColor;
          varying float vAlpha;
          void main() {
            float gVis = smoothstep(aGrowH * 0.84, aGrowH * 0.84 + 0.14, uIntroGrow);
            float tw = 0.48 + 0.52 * sin(uTime * (1.2 + aPhase * 2.3) + aPhase * 42.0);
            vec4 mv = modelViewMatrix * vec4(position, 1.0);
            float dist = -mv.z;
            if (dist <= 0.6 || gVis <= 0.002) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vColor = vec3(0.0);
              vAlpha = 0.0;
              return;
            }
            gl_Position = projectionMatrix * mv;
            gl_PointSize = clamp(aSize * uScale * (0.76 + 0.34 * tw) * gVis / dist, 1.0, 14.0);
            vColor = aColor;
            vAlpha = tw * gVis;
          }
        `,
        fragmentShader: /* glsl */ `
          uniform float uOpacity;
          varying vec3 vColor;
          varying float vAlpha;
          void main() {
            float d = length(gl_PointCoord - 0.5);
            if (d > 0.5 || uOpacity <= 0.001) discard;
            float a = smoothstep(0.5, 0.0, d);
            a = a * a;
            float core = smoothstep(0.16, 0.0, d) * 1.25;
            gl_FragColor = vec4(vColor * (a + core * 1.40), clamp((a + core) * vAlpha * uOpacity, 0.0, 1.0));
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    lightsPts.frustumCulled = false;
    grp.add(lightsPts);
    this.FIR.lightsPts = lightsPts;

    // 7B) 5,400 颗常驻棱镜星钻与十字星芒粒子裙边 + 基座同心星轨波纹环（高纯度低重叠填充率，兼顾晶莹珠宝感与极致稳帧！）
    {
      const dustN = isMob ? 2800 : 5400;
      const pPos = new Float32Array(dustN * 3);
      const pCol = new Float32Array(dustN * 3);
      const pMeta = new Float32Array(dustN * 4); // x: size, y: phase, z: growH, w: crossStarFlag
      const prismPal = [
        '#ffffff',
        '#fff3d1',
        '#ffd478',
        '#9eeeff',
        '#64f5df',
        '#ffb8e6',
        '#d4b8ff',
        '#ffe59e',
      ];
      for (let i = 0; i < dustN; i++) {
        // 60% 聚焦在 7 层飞檐裙摆边缘形成晶莹星钻蕾丝边，40% 散布于树冠表层
        let h;
        if (i < dustN * 0.58) {
          const tier = i % 7;
          h = clamp((tier + Math.pow(r(), 2.2) * 0.42) / 7, 0.005, 0.985);
        } else {
          h = 1 - Math.sqrt(r()) * 0.988;
        }
        const a = r() * Math.PI * 2;
        const rad = this.treeRadiusAt(h) * rand(0.95, 1.06);
        pPos[i * 3] = Math.sin(a) * rad;
        pPos[i * 3 + 1] = this.treeYAt(h) + rand(-0.08, 0.08);
        pPos[i * 3 + 2] = Math.cos(a) * rad;

        const isCrossGlint = r() < 0.16 ? 1.0 : 0.0;
        cc.set(pick(prismPal)).multiplyScalar(isCrossGlint > 0.5 ? 1.85 : 1.35);
        pCol[i * 3] = cc.r;
        pCol[i * 3 + 1] = cc.g;
        pCol[i * 3 + 2] = cc.b;

        pMeta[i * 4] = isCrossGlint > 0.5 ? rand(0.16, 0.28) : rand(0.055, 0.125);
        pMeta[i * 4 + 1] = r() * Math.PI * 2;
        pMeta[i * 4 + 2] = h;
        pMeta[i * 4 + 3] = isCrossGlint;
      }
      const pGeo = new THREE.BufferGeometry();
      pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
      pGeo.setAttribute('aColor', new THREE.BufferAttribute(pCol, 3));
      pGeo.setAttribute('aMeta', new THREE.BufferAttribute(pMeta, 4));

      const prismPts = new THREE.Points(
        pGeo,
        new THREE.ShaderMaterial({
          uniforms: {
            uTime: { value: 0 },
            uScale: this.SC.pointsScale,
            uScatter: this.FIR.uScatter,
            uIntroGrow: this.FIR.uIntroGrow,
          },
          vertexShader: /* glsl */ `
            attribute vec3 aColor;
            attribute vec4 aMeta;
            uniform float uTime, uScale, uScatter, uIntroGrow;
            varying vec3 vColor;
            varying float vAlpha;
            varying float vCross;
            void main() {
              float sz = aMeta.x;
              float ph = aMeta.y;
              float gh = aMeta.z;
              vCross = aMeta.w;
              float growVis = smoothstep(gh * 0.84, gh * 0.84 + 0.15, uIntroGrow);
              float scFade = 1.0 - smoothstep(0.04, 0.36, uScatter);
              float vis = growVis * scFade;
              vec4 mv = modelViewMatrix * vec4(position, 1.0);
              float dist = -mv.z;
              if (vis <= 0.002 || dist <= 0.6) {
                gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
                gl_PointSize = 0.0;
                vColor = vec3(0.0);
                vAlpha = 0.0;
                return;
              }
              float s01 = 0.5 + 0.5 * sin(uTime * (1.8 + fract(ph) * 3.4) + ph * 9.0);
              float tw = vCross > 0.5 ? pow(s01, 3.0) : (0.35 + 0.65 * s01 * s01);
              float growSpark = sin(clamp((uIntroGrow - gh * 0.84) / 0.18, 0.0, 1.0) * 3.14159265);
              gl_Position = projectionMatrix * mv;
              gl_PointSize = clamp(sz * uScale * (0.72 + 0.55 * tw + growSpark * 0.55) / dist, 1.0, 20.0);
              vColor = aColor * (0.85 + 0.75 * tw + growSpark * 0.9);
              vAlpha = vis * (0.38 + 0.62 * tw);
            }
          `,
          fragmentShader: /* glsl */ `
            varying vec3 vColor;
            varying float vAlpha;
            varying float vCross;
            void main() {
              if (vAlpha <= 0.002) discard;
              vec2 uv = gl_PointCoord - 0.5;
              float d = length(uv);
              if (d > 0.5) discard;
              float core = exp(-d * d * 26.0);
              float spike = 0.0;
              if (vCross > 0.5) {
                spike = (exp(-abs(uv.x) * 32.0) * exp(-abs(uv.y) * 5.2) + exp(-abs(uv.y) * 32.0) * exp(-abs(uv.x) * 5.2)) * 0.85;
              }
              float a = clamp((core + spike) * vAlpha, 0.0, 1.0);
              gl_FragColor = vec4(vColor * (core * 1.15 + spike), a);
            }
          `,
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      prismPts.frustumCulled = false;
      grp.add(prismPts);
      this.FIR.prismStardustPts = prismPts;

      // 树底地面同心流金星尘光环 (复刻 frame_015 圣树脚下金色微光星涟漪)
      const ripN = isMob ? 640 : 1200;
      const rPos = new Float32Array(ripN * 3);
      const rMeta = new Float32Array(ripN * 3); // radius, angle, phase
      for (let i = 0; i < ripN; i++) {
        const ringBand = i % 4;
        const rad = 3.2 + ringBand * 1.65 + rand(-0.35, 0.35);
        const ang = r() * Math.PI * 2;
        rPos[i * 3] = Math.cos(ang) * rad;
        rPos[i * 3 + 1] = 0.50;
        rPos[i * 3 + 2] = Math.sin(ang) * rad;
        rMeta[i * 3] = rad;
        rMeta[i * 3 + 1] = ang;
        rMeta[i * 3 + 2] = r() * Math.PI * 2;
      }
      const rGeo = new THREE.BufferGeometry();
      rGeo.setAttribute('position', new THREE.BufferAttribute(rPos, 3));
      rGeo.setAttribute('aMeta', new THREE.BufferAttribute(rMeta, 3));
      const baseRipplePts = new THREE.Points(
        rGeo,
        new THREE.ShaderMaterial({
          uniforms: {
            uTime: { value: 0 },
            uScale: this.SC.pointsScale,
            uScatter: this.FIR.uScatter,
            uIntroGrow: this.FIR.uIntroGrow,
          },
          vertexShader: /* glsl */ `
            attribute vec3 aMeta;
            uniform float uTime, uScale, uScatter, uIntroGrow;
            varying float vAlpha;
            varying float vGold;
            void main() {
              float rad = aMeta.x;
              float ang = aMeta.y + uTime * (0.14 - rad * 0.012);
              float ph = aMeta.z;
              vec3 p = vec3(cos(ang) * rad, 0.50 + sin(uTime * 1.5 + ph) * 0.03, sin(ang) * rad);
              float vis = smoothstep(0.02, 0.25, uIntroGrow) * (1.0 - smoothstep(0.1, 0.5, uScatter));
              vec4 mv = modelViewMatrix * vec4(p, 1.0);
              float dist = -mv.z;
              if (vis <= 0.002 || dist <= 0.6) {
                gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
                gl_PointSize = 0.0;
                vAlpha = 0.0;
                vGold = 0.0;
                return;
              }
              float tw = 0.45 + 0.55 * sin(uTime * 2.6 + ph * 7.0);
              gl_Position = projectionMatrix * mv;
              gl_PointSize = clamp(0.085 * uScale * (0.7 + 0.5 * tw) / dist, 1.0, 11.0);
              vAlpha = vis * tw * smoothstep(10.5, 3.2, rad) * 0.72;
              vGold = fract(ph * 3.7);
            }
          `,
          fragmentShader: /* glsl */ `
            varying float vAlpha;
            varying float vGold;
            void main() {
              float d = length(gl_PointCoord - 0.5);
              if (d > 0.5 || vAlpha <= 0.002) discard;
              float c = exp(-d * d * 22.0);
              vec3 col = mix(vec3(1.0, 0.86, 0.48), vec3(0.82, 0.95, 1.0), step(0.72, vGold));
              gl_FragColor = vec4(col * 1.35 * c, c * vAlpha);
            }
          `,
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      baseRipplePts.frustumCulled = false;
      grp.add(baseRipplePts);
      this.FIR.baseRipplePts = baseRipplePts;
    }

    // 8) 复刻《下载.mp4》(frame_012 ~ frame_015) 树巅传奇王冠：
    //    【半透明幻彩流转星云水晶球冠 + 内嵌立体倒角伯利恒五角金星核 + 锐利十二芒光学衍射星辉】！
    const starGroup = new THREE.Group();
    starGroup.name = 'Tree_Top_PolarStar';
    starGroup.position.set(0, this.TREE.starBaseY + 0.14, 0);
    const starShape = new THREE.Shape();
    for (let i = 0; i < 10; i++) {
      const sr = i % 2 ? 0.25 : 0.62;
      const sa = Math.PI * 0.5 + (i * Math.PI) / 5;
      if (i === 0) starShape.moveTo(Math.cos(sa) * sr, Math.sin(sa) * sr);
      else starShape.lineTo(Math.cos(sa) * sr, Math.sin(sa) * sr);
    }
    const starGeo = new THREE.ExtrudeGeometry(starShape, {
      depth: 0.14,
      bevelEnabled: true,
      bevelThickness: 0.068,
      bevelSize: 0.048,
      bevelSegments: 3,
    });
    starGeo.center();
    const starGoldMat = new THREE.MeshStandardMaterial({
      color: 0xfff0a6,
      metalness: 0.94,
      roughness: 0.12,
      emissive: 0xffd66b,
      emissiveIntensity: 1.15,
      envMapIntensity: 1.85,
    });
    const starMesh = new THREE.Mesh(starGeo, starGoldMat);
    starGroup.add(starMesh);

    // 外层幻彩流转星云水晶宝球 (Nebula Crystal Crown Orb — 复刻 frame_013 球体内部青粉鎏金星云折射与菲涅尔虹彩光边！)
    const crystalOrbMat = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uCrownIgnite: this.FIR.uCrownIgnite,
      },
      vertexShader: /* glsl */ `
        varying vec3 vNormalView;
        varying vec3 vViewDir;
        varying vec3 vLocalPos;
        void main() {
          vLocalPos = position;
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          vNormalView = normalize(normalMatrix * normal);
          vViewDir = normalize(-mv.xyz);
          gl_Position = projectionMatrix * mv;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform float uTime;
        uniform float uCrownIgnite;
        varying vec3 vNormalView;
        varying vec3 vViewDir;
        varying vec3 vLocalPos;

        void main() {
          if (uCrownIgnite <= 0.005) discard;
          vec3 N = normalize(vNormalView);
          vec3 V = normalize(vViewDir);
          float ndv = clamp(dot(N, V), 0.0, 1.0);
          float fresnel = pow(1.0 - ndv, 2.4);

          // 球内流转三维星云旋涡纹
          vec3 p = normalize(vLocalPos);
          float sw1 = sin(p.x * 5.2 + p.y * 4.1 - uTime * 1.6 + sin(p.z * 4.5 + uTime));
          float sw2 = cos(p.z * 6.0 - p.y * 3.8 + uTime * 1.25);
          float neb = clamp(0.5 + 0.28 * sw1 + 0.22 * sw2, 0.0, 1.0);

          vec3 cCyan = vec3(0.36, 0.90, 1.0);
          vec3 cRose = vec3(1.0, 0.56, 0.88);
          vec3 cGold = vec3(1.0, 0.90, 0.58);
          vec3 nebCol = mix(cCyan, cRose, smoothstep(0.25, 0.78, neb));
          nebCol = mix(nebCol, cGold, pow(ndv, 2.2) * 0.68);

          vec3 rimCol = mix(vec3(0.72, 0.94, 1.0), vec3(1.0, 0.88, 0.65), 0.5 + 0.5 * sin(uTime * 2.0 + p.y * 3.0));
          vec3 finalCol = nebCol * (0.42 + 0.48 * neb) + rimCol * fresnel * 1.55;
          float alpha = clamp((0.20 + 0.58 * fresnel + 0.14 * neb) * uCrownIgnite, 0.0, 0.88);
          gl_FragColor = vec4(finalCol, alpha);
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const starCrystalOrb = new THREE.Mesh(new THREE.SphereGeometry(0.86, 36, 28), crystalOrbMat);
    starCrystalOrb.renderOrder = 5;
    starGroup.add(starCrystalOrb);
    this.FIR.starCrystalOrb = starCrystalOrb;

    // 承接树梢与星云水晶球的精致鎏金莲座塔尖
    const starFinial = new THREE.Mesh(
      mergeParts([
        [new THREE.CylinderGeometry(0.05, 0.16, 0.64, 12).translate(0, -0.96, 0), '#e8bc52'],
        [new THREE.TorusGeometry(0.24, 0.035, 8, 20).rotateX(Math.PI * 0.5).translate(0, -0.78, 0), '#fff0a8'],
      ]),
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        metalness: 0.92,
        roughness: 0.18,
        emissive: 0xd99b2e,
        emissiveIntensity: 0.42,
      })
    );
    starGroup.add(starFinial);
    this.FIR.starFinial = starFinial;

    // 高清 512x512 十二芒锐利光学星芒衍射辉光 (复刻 frame_012 ~ frame_015 惊艳长针芒！)
    const shCv = mkCanvas(512, 512);
    const shCtx = shCv.getContext('2d');
    const shGrad = shCtx.createRadialGradient(256, 256, 0, 256, 256, 240);
    shGrad.addColorStop(0.0, 'rgba(255, 254, 245, 0.96)');
    shGrad.addColorStop(0.09, 'rgba(255, 240, 192, 0.62)');
    shGrad.addColorStop(0.24, 'rgba(185, 232, 255, 0.18)');
    shGrad.addColorStop(0.55, 'rgba(255, 200, 130, 0.03)');
    shGrad.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
    shCtx.fillStyle = shGrad;
    shCtx.fillRect(0, 0, 512, 512);

    const raySpecs = [
      [0, 246, 4.2, 0.92],
      [Math.PI * 0.5, 246, 4.2, 0.92],
      [Math.PI * 0.25, 178, 2.8, 0.62],
      [-Math.PI * 0.25, 178, 2.8, 0.62],
      [Math.PI / 6, 118, 1.8, 0.36],
      [-Math.PI / 6, 118, 1.8, 0.36],
      [Math.PI / 3, 118, 1.8, 0.36],
      [-Math.PI / 3, 118, 1.8, 0.36],
    ];
    for (const [rAng, rLen, rWid, rAlpha] of raySpecs) {
      shCtx.save();
      shCtx.translate(256, 256);
      shCtx.rotate(rAng);
      const rg = shCtx.createLinearGradient(-rLen, 0, rLen, 0);
      rg.addColorStop(0.0, 'rgba(190, 235, 255, 0.0)');
      rg.addColorStop(0.32, `rgba(220, 242, 255, ${(rAlpha * 0.28).toFixed(3)})`);
      rg.addColorStop(0.47, `rgba(255, 246, 214, ${(rAlpha * 0.78).toFixed(3)})`);
      rg.addColorStop(0.50, `rgba(255, 255, 255, ${rAlpha.toFixed(3)})`);
      rg.addColorStop(0.53, `rgba(255, 246, 214, ${(rAlpha * 0.78).toFixed(3)})`);
      rg.addColorStop(0.68, `rgba(255, 215, 235, ${(rAlpha * 0.28).toFixed(3)})`);
      rg.addColorStop(1.0, 'rgba(255, 210, 240, 0.0)');
      shCtx.fillStyle = rg;
      shCtx.beginPath();
      shCtx.ellipse(0, 0, rLen, rWid, 0, 0, Math.PI * 2);
      shCtx.fill();
      shCtx.restore();
    }
    const shTex = new THREE.CanvasTexture(shCv);
    shTex.colorSpace = THREE.SRGBColorSpace;
    const starHalo = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: shTex,
        transparent: true,
        opacity: 0.78,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    starHalo.scale.setScalar(5.4);
    starGroup.add(starHalo);

    grp.add(starGroup);
    this.FIR.starGroup = starGroup;
    this.FIR.starMesh = starMesh;
    this.FIR.starHalo = starHalo;
    this.SC.starNode = starGroup;
    this.SC.starBasePos.copy(starGroup.position);
  }

  /* ============================================================================
   * 2. 🖼️ 圣诞树挂拍立得照片 + card.json 分享副本 / IndexedDB 双源存取 + 拍立得查看器
   * ========================================================================== */
  _resolveItemSrc(it) {
    if (!it) return '';
    if (!it.src && it.img && typeof it.img.toDataURL === 'function') {
      try {
        it.src = it.img.toDataURL('image/jpeg', 0.86);
      } catch (_e) {
        it.src = '';
      }
    }
    return it.src || '';
  }

  async _initPhotosOnly() {
    const ic = this.initialCard;
    const saved = this.isShareViewer ? [] : await treeDB.all();
    this._cachedDbSaved = saved;
    const hiddenKeys = new Set(saved.filter((o) => o.kind === 'hide').map((o) => o.key));
    const savedPhotos = saved.filter((o) => o.kind === 'photo');
    const cardPhotos = ic && Array.isArray(ic.photos) ? ic.photos : [];

    // 1) 优先加载本机 IndexedDB 照片；若为空则瞬间生成节日手绘示例卡（延迟按需 JPEG 编码，冷启动省去 9 次同步压缩卡顿！）
    if (cardPhotos.length > 0 && (this.isShareViewer || savedPhotos.length === 0)) {
      for (let i = 0; i < cardPhotos.length; i++) {
        const cp = cardPhotos[i];
        const fullSrc = typeof cp === 'string' ? cp : cp.src;
        const thumbSrc = (typeof cp === 'object' && cp.thumb) || fullSrc;
        const cap = (typeof cp === 'object' && cp.caption) || '圣诞留影';
        const key = `card:${fullSrc || i}`;
        if (!fullSrc || hiddenKeys.has(key)) continue;
        try {
          const im = await loadMascotImage(thumbSrc);
          this.photoItems.push({
            key,
            src: fullSrc,
            thumbSrc,
            img: im,
            caption: cap,
            fromCard: true,
            demo: false,
          });
        } catch (_e) {}
      }
    }

    if (savedPhotos.length > 0) {
      for (const sp of savedPhotos) {
        try {
          const im = await loadMascotImage(sp.src);
          this.photoItems.push({
            id: sp.id,
            key: sp.id,
            src: sp.src,
            img: im,
            caption: sp.caption || '圣诞记忆',
            user: true,
          });
        } catch (_e) {}
      }
    }

    if (this.photoItems.length === 0) {
      for (let i = 0; i < 9; i++) {
        const key = `demo:${i}`;
        if (hiddenKeys.has(key)) continue;
        const dm = renderFestiveMemoryDemo(i);
        this.photoItems.push({
          key,
          src: '',
          img: dm.canvas,
          caption: dm.caption,
          demo: true,
        });
      }
    }
    this.layoutPhotos();
  }

  async initBackgroundMascots() {
    if (this._mascotsInited) return;
    this._mascotsInited = true;
    const ic = this.initialCard;
    const saved = this._cachedDbSaved || (this.isShareViewer ? [] : await treeDB.all());
    const hiddenKeys = new Set(saved.filter((o) => o.kind === 'hide').map((o) => o.key));
    const savedMascots = saved.filter((o) => o.kind === 'mini');
    const cardMinis = ic && Array.isArray(ic.minis) ? ic.minis : [];

    const wantSanta = !ic || ic.includeBuiltinSanta !== false;
    if (wantSanta && !hiddenKeys.has('builtin:santa_mini')) {
      await this.spawnMascot(`./assets/santa_mini.jpg${this.assetVer}`, {
        template: false,
        key: 'builtin:santa_mini',
        dropFromSky: false,
      });
    }
    for (let i = 0; i < cardMinis.length; i++) {
      const mSrc = typeof cardMinis[i] === 'string' ? cardMinis[i] : cardMinis[i]?.src;
      const key = `cardmini:${mSrc || i}`;
      if (!mSrc || hiddenKeys.has(key)) continue;
      await this.spawnMascot(mSrc, {
        template: true,
        key,
        dropFromSky: false,
      });
    }
    for (const sm of savedMascots) {
      await this.spawnMascot(sm.src, {
        template: true,
        id: sm.id,
        key: sm.id,
        dropFromSky: false,
      });
    }
  }

  _makeThumbDataUrl(imgOrCanvas, maxShortSide = 480) {
    if (!imgOrCanvas) return '';
    const iw = imgOrCanvas.naturalWidth || imgOrCanvas.width || 256;
    const ih = imgOrCanvas.naturalHeight || imgOrCanvas.height || 256;
    const minSide = Math.min(iw, ih);
    const scale = minSide > maxShortSide ? maxShortSide / minSide : 1;
    const cw = Math.max(1, Math.round(iw * scale));
    const ch = Math.max(1, Math.round(ih * scale));
    const cv = mkCanvas(cw, ch);
    cv.getContext('2d').drawImage(imgOrCanvas, 0, 0, cw, ch);
    try {
      return cv.toDataURL('image/jpeg', 0.82);
    } catch (_e) {
      return '';
    }
  }

  exportSharePayload() {
    const photos = this.photoItems
      .filter((it) => !it.demo)
      .map((it) => {
        const cleanSrc = String(it.src || '').split('?')[0];
        const isData = cleanSrc.startsWith('data:');
        const thumb = it.thumbSrc ? String(it.thumbSrc).split('?')[0] : this._makeThumbDataUrl(it.img, 480);
        return isData
          ? { data: it.src, thumb, caption: it.caption || '' }
          : { src: cleanSrc, thumb, caption: it.caption || '' };
      });

    const includeBuiltinSanta = this.mascots.some((m) => m.key === 'builtin:santa_mini');
    const includeBuiltinAvatar = this.mascots.some((m) => m.key === 'builtin:avatar_mini');
    const minis = this.mascots
      .filter((m) => m.key !== 'builtin:santa_mini' && m.key !== 'builtin:avatar_mini')
      .map((m) => {
        const raw = m.fullDataUrl || m.thumb || '';
        if (raw.startsWith('data:')) return { data: raw };
        return { src: String(raw).split('?')[0] };
      })
      .filter((x) => x.data || x.src);

    return { photos, minis, includeBuiltinSanta, includeBuiltinAvatar };
  }

  layoutPhotos() {
    const oldPos = new Map(this.photos.map((p) => [p.item, p.pivot.position.clone()]));
    for (const p of this.photos) {
      this.photoGroup.remove(p.pivot);
      p.front.geometry.dispose();
      p.front.material.dispose();
      p.back.geometry.dispose();
      p.line.geometry.dispose();
      if (p.halo) p.halo.material.dispose();
    }
    this.photos.length = 0;
    this.photoClickMeshes.length = 0;

    const items = this.photoItems.slice(0, 96);
    const n = items.length;
    if (!n) return;

    // 适配 15.5 米七层精雕冷杉的黄金比例拍立得尺寸 (768px 高清纹理 + 8x 各向异性过滤，自动避让流金缎带！)
    const size = clamp(Math.sqrt(18 / n) * 0.84, 0.58, 1.14);
    const texW = n > 36 ? 384 : n > 16 ? 512 : 768;
    const aniso = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());

    if (!this.photoSharedMats) {
      const hc = mkCanvas(128, 128);
      const hx = hc.getContext('2d');
      const hg = hx.createRadialGradient(64, 64, 4, 64, 64, 64);
      hg.addColorStop(0, 'rgba(255, 234, 175, 0.92)');
      hg.addColorStop(0.42, 'rgba(255, 198, 102, 0.42)');
      hg.addColorStop(0.76, 'rgba(130, 240, 224, 0.14)');
      hg.addColorStop(1, 'rgba(255, 198, 102, 0)');
      hx.fillStyle = hg;
      hx.fillRect(0, 0, 128, 128);
      const haloTex = new THREE.CanvasTexture(hc);
      haloTex.colorSpace = THREE.SRGBColorSpace;

      this.photoSharedMats = {
        back: new THREE.MeshStandardMaterial({ color: 0xf0e7d5, roughness: 0.88 }),
        line: new THREE.MeshStandardMaterial({ color: 0xc41624, roughness: 0.52, emissive: 0x4a060c, emissiveIntensity: 0.18 }),
        clip: new THREE.MeshStandardMaterial({ color: 0xf2c15a, metalness: 0.85, roughness: 0.25 }),
        clipGeo: new THREE.BoxGeometry(0.10, 0.13, 0.042),
        haloTex,
      };
    }

    const hMin = 0.12;
    const hMax = 0.79;
    const u0 = (1 - hMin) ** 2;
    const u1 = (1 - hMax) ** 2;
    const rGen = rng(777);

    items.forEach((it, i) => {
      const f = n === 1 ? 0.36 : (i + 0.5) / n;
      const hRaw = 1 - Math.sqrt(lerp(u0, u1, f));
      // 黄金角螺旋排布，前几张优先朝向南侧迎宾广场 (+Z 方向)，并智能避让流金缎带落在翠绿松针层间！
      const a = i === 0 ? 0.22 : i === 1 ? -0.36 : i * 2.39996 + 0.68;
      const w = size;
      const hh = size * 1.2;
      const drop = 0.24 + size * 0.08;
      const hp = this._fitBetweenRibbon(hRaw, a, drop, hh);
      const r = this.treeSmoothRadiusAt(hp) + 0.18;
      const home = new THREE.Vector3(Math.sin(a) * r, this.treeYAt(hp), Math.cos(a) * r);

      const pivot = new THREE.Group();
      pivot.position.copy(oldPos.get(it) || home);
      pivot.rotation.y = a;

      if (!it.tex || it.texW !== texW) {
        it.tex?.dispose();
        const cv = renderPolaroidCanvas(it.img, texW, it.caption || '');
        it.tex = new THREE.CanvasTexture(cv);
        it.tex.colorSpace = THREE.SRGBColorSpace;
        it.tex.anisotropy = aniso;
        it.texW = texW;
      }

      const front = new THREE.Mesh(
        new THREE.PlaneGeometry(w, hh),
        new THREE.MeshBasicMaterial({
          map: it.tex,
          color: 0xf7f1e6,
        })
      );
      front.position.set(0, -drop - hh / 2, 0.025);
      front.castShadow = false;

      const back = new THREE.Mesh(new THREE.PlaneGeometry(w, hh), this.photoSharedMats.back);
      back.rotation.y = Math.PI;
      back.position.set(0, -drop - hh / 2, 0.016);

      // 散开星河态专属暖金星芒柔光背衬
      const halo = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: this.photoSharedMats.haloTex,
          transparent: true,
          opacity: 0,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      halo.position.set(0, -drop - hh / 2, -0.04);
      halo.scale.set(w * 2.45, hh * 2.35, 1);
      halo.visible = false;

      // 红丝带挂绳从枝叶伸出连向金色夹子
      const pA = new THREE.Vector3(0, 0.22, -0.48);
      const pB = new THREE.Vector3(0, -drop + 0.04, 0.032);
      const strLen = pA.distanceTo(pB);
      const lineGeo = new THREE.CylinderGeometry(0.018, 0.018, strLen, 6);
      const line = new THREE.Mesh(lineGeo, this.photoSharedMats.line);
      line.position.copy(pA).lerp(pB, 0.5);
      line.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), pB.clone().sub(pA).normalize());

      const clip = new THREE.Mesh(this.photoSharedMats.clipGeo, this.photoSharedMats.clip);
      clip.position.set(0, -drop + 0.02, 0.036);

      const swing = new THREE.Group();
      swing.add(halo, front, back, line, clip);
      pivot.add(swing);

      const idx = this.photos.length;
      front.userData.treePhotoIndex = idx;
      back.userData.treePhotoIndex = idx;
      this.photoClickMeshes.push(front, back);

      // 散开成梦幻星河时的 360° 舒适平视双层悬浮画廊 (R = 7.4..9.1m, Y = 4.1..8.4m)
      const scAng = (i / Math.max(1, n)) * Math.PI * 2 + 0.14;
      const scRad = 7.45 + (i % 2) * 1.48;
      const scY = 5.65 + ((i % 3) - 1) * 1.52 + Math.sin(i * 1.7 + 0.4) * 0.28;
      const scatterPos = new THREE.Vector3(Math.sin(scAng) * scRad, scY, Math.cos(scAng) * scRad);

      this.photos.push({
        item: it,
        pivot,
        swing,
        front,
        back,
        halo,
        line,
        home,
        hNorm: hp,
        scatterPos,
        d0: 0.12 + rGen() * 0.36,
        ph: rGen() * Math.PI * 2,
        src: it.src,
        caption: it.caption || '',
      });
      this.photoGroup.add(pivot);
    });

    const badgeEl = document.getElementById('tree-photo-count');
    if (badgeEl) badgeEl.textContent = String(this.photos.length);
  }

  async addUserPhotosFromFiles(fileList) {
    const files = [...fileList].filter((f) => !f.type || f.type.startsWith('image/'));
    if (!files.length) {
      this.onToast('请选择 JPG / PNG / WebP 格式图片');
      return 0;
    }
    const loaded = [];
    for (const f of files) {
      const cv = await this._fileToScaledCanvas(f, 1400);
      if (cv) loaded.push({ canvas: cv, name: (f.name || '').replace(/\.[^.]+$/, '') });
    }
    if (!loaded.length) {
      this.onToast('图片读取失败，请尝试换一张 JPG 或 PNG 照片');
      return 0;
    }
    // 首次添加用户真实照片时自动撤下纯手绘 demo 示例卡，让用户的照片成为主角！
    if (this.photoItems.some((it) => it.demo)) {
      const keep = this.photoItems.filter((it) => !it.demo);
      this.photoItems.length = 0;
      this.photoItems.push(...keep);
    }
    for (let k = 0; k < loaded.length; k++) {
      const { canvas, name } = loaded[k];
      const src = canvas.toDataURL('image/jpeg', 0.88);
      const id = `up_${Date.now()}_${k}`;
      const caption = name ? name.slice(0, 12) : '圣诞留影';
      this.photoItems.unshift({
        id,
        key: id,
        src,
        img: canvas,
        caption,
        user: true,
      });
      await treeDB.put({ id, kind: 'photo', src, caption });
    }
    this.layoutPhotos();
    this.onToast(`🖼️ 已将 ${loaded.length} 张拍立得照片挂上 22 米圣诞树！（点击照片可放大欣赏）`);
    return loaded.length;
  }

  _fileToScaledCanvas(file, maxDim = 1400) {
    return new Promise((res) => {
      const url = URL.createObjectURL(file);
      const im = new Image();
      im.onload = () => {
        const k = Math.min(1, maxDim / Math.max(im.naturalWidth, im.naturalHeight));
        const c = mkCanvas(im.naturalWidth * k, im.naturalHeight * k);
        c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
        URL.revokeObjectURL(url);
        res(c);
      };
      im.onerror = () => {
        URL.revokeObjectURL(url);
        res(null);
      };
      im.src = url;
    });
  }

  openLightbox(idx, byHand = false) {
    if (!this.photos.length) return;
    const modal = document.getElementById('photo-lightbox');
    if (!modal) return;
    modal.classList.add('show');
    modal.classList.toggle('hand-mode', !!byHand);
    this.showLightboxPhoto(idx);
  }

  showLightboxPhoto(idx) {
    if (!this.photos.length) return;
    this.lbIndex = ((idx % this.photos.length) + this.photos.length) % this.photos.length;
    const p = this.photos[this.lbIndex];
    const imgEl = document.getElementById('lb-img');
    const capEl = document.getElementById('lb-caption');
    const cntEl = document.getElementById('lb-count');
    const prevBtn = document.getElementById('lb-prev');
    const nextBtn = document.getElementById('lb-next');
    if (imgEl) imgEl.src = p.src || this._resolveItemSrc(p.item);
    if (capEl) capEl.textContent = p.caption || '✦ 极光圣诞记忆 ✦';
    if (cntEl) cntEl.textContent = `${this.lbIndex + 1} / ${this.photos.length}`;
    const many = this.photos.length > 1;
    if (prevBtn) prevBtn.style.display = many ? '' : 'none';
    if (nextBtn) nextBtn.style.display = many ? '' : 'none';
  }

  closeLightbox() {
    const modal = document.getElementById('photo-lightbox');
    if (modal) modal.classList.remove('show');
  }

  /* ============================================================================
   * 3. ✨ 22米圣树「无缩地柔光溶解 · 璀璨三旋臂星河与悬浮拍立得环廊」魔法切换
   * ========================================================================== */
  _setupGalaxyScatter() {
    const r = rng(1225);
    const rand = (a, b) => a + (b - a) * r();
    const pick = (arr) => arr[Math.floor(r() * arr.length)];

    // A) 三层梦幻柔光星云核（承载于 treeSpinGroup 中央 y=7.6m，散开时营造温暖深邃的星云纵深感）
    const nebGroup = new THREE.Group();
    nebGroup.position.copy(this.TREE.cloudCenter);
    nebGroup.visible = false;
    const nebCv = mkCanvas(256, 256);
    const nx = nebCv.getContext('2d');
    const ng = nx.createRadialGradient(128, 128, 0, 128, 128, 128);
    ng.addColorStop(0, 'rgba(255, 252, 240, 1.0)');
    ng.addColorStop(0.24, 'rgba(255, 224, 152, 0.62)');
    ng.addColorStop(0.58, 'rgba(255, 178, 96, 0.18)');
    ng.addColorStop(1, 'rgba(255, 160, 80, 0.0)');
    nx.fillStyle = ng;
    nx.fillRect(0, 0, 256, 256);
    const nebTex = new THREE.CanvasTexture(nebCv);
    nebTex.colorSpace = THREE.SRGBColorSpace;

    const nebConfigs = [
      { col: 0xffd884, sc: 12.0, op: 0.075, pos: [0, 0, 0], ph: 0.0 },
      { col: 0xff8ec8, sc: 9.2, op: 0.052, pos: [-1.0, 0.6, 0.5], ph: 2.1 },
      { col: 0x6af5e2, sc: 14.8, op: 0.048, pos: [1.0, -0.4, -0.6], ph: 4.2 },
    ];
    for (const cfg of nebConfigs) {
      const sp = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: nebTex,
          color: cfg.col,
          transparent: true,
          opacity: 0,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      sp.position.set(cfg.pos[0], cfg.pos[1], cfg.pos[2]);
      sp.scale.setScalar(cfg.sc);
      nebGroup.add(sp);
      this.SC.nebulaSprites.push({ sp, baseSc: cfg.sc, baseOp: cfg.op, ph: cfg.ph });
    }
    this.treeSpinGroup.add(nebGroup);
    this.SC.nebulaGroup = nebGroup;

    // B) 15,500 颗 HDR 璀璨三旋臂流金星河 + 远空梦幻散景星尘
    const P = [];
    const C = [];
    const S = [];
    const Rn = [];
    const Th = [];
    const SK = [];
    const DL = [];
    const GL = [];
    const col = new THREE.Color();

    const pal = ['#ffd878', '#ffc454', '#fff2d2', '#ff8fb8', '#5ef2dc', '#88d4ff', '#ffb86c', '#e6c8ff'];
    const starPal = ['#fff8ea', '#ffd98a', '#9ee6ff', '#74f5e2', '#ffb2d0', '#ffffff'];

    const skyPt = () => {
      const shell = pick([34, 46, 60]);
      const rad = shell * rand(0.90, 1.15);
      const a = r() * Math.PI * 2;
      const el = Math.asin(rand(0.10, 0.94));
      return [Math.cos(el) * Math.sin(a) * rad, 5.2 + Math.sin(el) * rad * 0.72, Math.cos(el) * Math.cos(a) * rad];
    };

    const addPt = (x, y, z, hex, sz, th, hNorm) => {
      P.push(x, y, z);
      col.set(r() < 0.72 ? hex : pick(starPal));
      C.push(col.r, col.g, col.b);
      S.push(sz);
      Rn.push(r());
      Th.push(th);
      if (r() < 0.54) {
        // 3 旋臂立体交织星云丝带（围绕 (0, 8.0, 0) 舒展倾斜，避免平视堆叠发白，呈现深邃梦幻星河！）
        const gr = 5.0 + Math.pow(r(), 1.25) * 12.6;
        const arm = Math.floor(r() * 3);
        const armAng = arm * 2.0944 + gr * 0.38 + rand(-0.34, 0.34);
        const yWave = Math.sin(armAng * 1.5 + gr * 0.25) * 1.65 + rand(-2.1, 2.1);
        SK.push(gr, armAng, yWave);
        GL.push(1);
      } else {
        SK.push(...skyPt());
        GL.push(0);
      }
      DL.push(clamp((1 - hNorm) * 0.56 + r() * 0.38));
    };

    const isMob = isHandheldDevice();
    const N = isMob ? 5200 : 9600;
    const TIERS = 7;
    for (let i = 0; i < N; i++) {
      const h = 1 - Math.sqrt(r()) * 0.985;
      const a = r() * Math.PI * 2;
      const rad = this.treeRadiusAt(h) * (r() < 0.8 ? rand(0.9, 1.03) : rand(0.28, 0.86));
      addPt(Math.sin(a) * rad, this.treeYAt(h), Math.cos(a) * rad, pick(pal), rand(0.09, 0.19), clamp(rand(0, 0.44) + h * 0.22), h);
    }
    for (let k = 0; k < TIERS; k++) {
      const h = k / TIERS + 0.01;
      const rr = this.treeRadiusAt(h);
      const cnt = Math.round(280 * (1 - (k / TIERS) * 0.52));
      for (let i = 0; i < cnt; i++) {
        const a = r() * Math.PI * 2;
        const rad = rr * rand(0.97, 1.04);
        addPt(Math.sin(a) * rad, this.treeYAt(h) - 0.08, Math.cos(a) * rad, pick(['#fff1c4', '#ffe08a', '#ffffff']), rand(0.11, 0.21), clamp(rand(0.05, 0.46)), h);
      }
    }
    for (let i = 0; i < 650; i++) {
      const h = r() * 0.96;
      const y = this.treeYAt(h);
      const a = r() * Math.PI * 2;
      const rad = lerp(0.65, 0.10, h) * rand(0.6, 1.0);
      addPt(Math.sin(a) * rad, y, Math.cos(a) * rad, pick(['#ffd27a', '#ffb45a', '#fff4dc']), rand(0.12, 0.22), rand(0.22, 0.62), h);
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
    geo.setAttribute('aColor', new THREE.Float32BufferAttribute(C, 3));
    geo.setAttribute('aSize', new THREE.Float32BufferAttribute(S, 1));
    geo.setAttribute('aRnd', new THREE.Float32BufferAttribute(Rn, 1));
    geo.setAttribute('aTh', new THREE.Float32BufferAttribute(Th, 1));
    geo.setAttribute('aSky', new THREE.Float32BufferAttribute(SK, 3));
    geo.setAttribute('aGal', new THREE.Float32BufferAttribute(GL, 1));
    geo.setAttribute('aDl', new THREE.Float32BufferAttribute(DL, 1));

    const pts = new THREE.Points(
      geo,
      new THREE.ShaderMaterial({
        uniforms: {
          uE: { value: 0 },
          uTime: { value: 0 },
          uScale: this.SC.pointsScale,
        },
        vertexShader: /* glsl */ `
          attribute vec3 aColor, aSky;
          attribute float aSize, aRnd, aTh, aDl, aGal;
          uniform float uE, uTime, uScale;
          varying vec3 vC;
          varying float vA;
          void main() {
            float show = smoothstep(aTh * 0.28, aTh * 0.28 + 0.14, uE);
            float k = smoothstep(0.16 + aDl * 0.52, 0.16 + aDl * 0.52 + 0.28, uE);
            float f = k * k * (3.0 - 2.0 * k);
            vec3 p = position;
            float r = length(p.xz);
            float baseAng = r > 1e-4 ? atan(p.z, p.x) : 0.0;
            float a = baseAng + uTime * 0.10 * show;
            p.x = cos(a) * r;
            p.z = sin(a) * r;
            p.y += sin(uTime * (0.9 + aRnd) + aRnd * 40.0) * 0.12 * show;

            vec3 sk = aSky;
            float sa = uTime * 0.032;
            sk.xz = mat2(cos(sa), -sin(sa), sin(sa), cos(sa)) * sk.xz;
            if (aGal > 0.5) {
              float ang = aSky.y + uTime * (0.20 - aSky.x * 0.006);
              float yo = aSky.z;
              vec3 g = vec3(cos(ang) * aSky.x, yo, sin(ang) * aSky.x);
              float tl = 0.44;
              sk = vec3(g.x, g.y * cos(tl) - g.z * sin(tl), g.y * sin(tl) + g.z * cos(tl)) + vec3(0.0, 7.6, 0.0);
            }
            vec3 ctrl = mix(p, sk, 0.46) + vec3(0.0, 3.6 + aRnd * 5.8, 0.0);
            vec3 q = mix(mix(p, ctrl, f), mix(ctrl, sk, f), f);
            vec4 mv = modelViewMatrix * vec4(q, 1.0);
            float dist = -mv.z;
            if (show <= 0.001 || dist <= 1.8) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vC = vec3(0.0);
              vA = 0.0;
              return;
            }
            gl_Position = projectionMatrix * mv;
            float tw = clamp(0.5 + 0.5 * sin(uTime * (1.8 + aRnd * 4.2) + aRnd * 80.0), 0.0, 1.0);
            float flash = sin(clamp((uE - aTh * 0.24) / 0.44, 0.0, 1.0) * 3.14159265);
            float sz = aSize * (1.0 + f * (aGal > 0.5 ? 0.42 : 1.9 + 2.0 * aRnd) + flash * 0.28);
            float camFade = smoothstep(1.8, 5.5, dist);
            gl_PointSize = clamp(sz * uScale * (0.82 + 0.46 * tw) / dist, 1.0, 18.0);
            vC = aColor * (0.64 + tw * 0.78 + flash * 0.48) * (aGal > 0.5 ? 0.96 : 0.88);
            vA = show * camFade * mix(0.42 + 0.44 * tw, 0.26 + 0.42 * tw * tw, f);
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vC;
          varying float vA;
          void main() {
            float d = length(gl_PointCoord - 0.5);
            if (d > 0.5 || vA <= 0.001) discard;
            float a = smoothstep(0.5, 0.10, d);
            float core = smoothstep(0.22, 0.0, d);
            gl_FragColor = vec4(vC * (a * 0.48 + core * 0.96), (a * 0.52 + core * 0.88) * vA);
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    pts.frustumCulled = false;
    pts.visible = false;
    this.treeSpinGroup.add(pts);
    this.SC.sparkPoints = pts;

    // B2) 流金缎带与珍珠串由下至上抽丝化作漫天金粉星尘 (SC.ribbonDust)
    if (this.FIR.ribbon) {
      const DP = [];
      const DC = [];
      const DT = [];
      const DR = [];
      const rp = this.FIR.ribbon.geometry.attributes.position;
      const nseg = rp.count / 2;
      const perSeg = isMob ? 2 : 4;
      const pushDustCol = (hex) => {
        col.set(hex);
        DC.push(col.r, col.g, col.b);
      };
      for (let i = 0; i < nseg; i++) {
        for (let k = 0; k < perSeg; k++) {
          const u = r();
          DP.push(
            lerp(rp.getX(i * 2), rp.getX(i * 2 + 1), u),
            lerp(rp.getY(i * 2), rp.getY(i * 2 + 1), u),
            lerp(rp.getZ(i * 2), rp.getZ(i * 2 + 1), u)
          );
          pushDustCol(pick(['#f1d98a', '#ffd27a', '#fff4dc', '#e8bd55']));
          DT.push(0.06 + (i / nseg) * 0.38);
          DR.push(r());
        }
      }
      const perPearl = isMob ? 1 : 2;
      this.FIR.pdata.forEach((q, idx) => {
        for (let k = 0; k < perPearl; k++) {
          DP.push(q.x + rand(-0.05, 0.05), q.y + rand(-0.05, 0.05), q.z + rand(-0.05, 0.05));
          pushDustCol(pick(['#fbf6ec', '#f3ede0', '#ffffff']));
          DT.push(0.10 + (1 - idx / Math.max(1, this.FIR.pdata.length)) * 0.38);
          DR.push(r());
        }
      });
      const dGeo = new THREE.BufferGeometry();
      dGeo.setAttribute('position', new THREE.Float32BufferAttribute(DP, 3));
      dGeo.setAttribute('aColor', new THREE.Float32BufferAttribute(DC, 3));
      dGeo.setAttribute('aT', new THREE.Float32BufferAttribute(DT, 1));
      dGeo.setAttribute('aRnd', new THREE.Float32BufferAttribute(DR, 1));
      const ribDust = new THREE.Points(
        dGeo,
        new THREE.ShaderMaterial({
          uniforms: {
            uE: { value: 0 },
            uTime: { value: 0 },
            uScale: this.SC.pointsScale,
          },
          vertexShader: /* glsl */ `
            attribute vec3 aColor;
            attribute float aT, aRnd;
            uniform float uE, uTime, uScale;
            varying vec3 vC;
            varying float vA;
            void main() {
              float k = clamp((uE - aT) / 0.48, 0.0, 1.0);
              float f = k * k * (3.0 - 2.0 * k);
              float vis = step(0.0005, k) * (1.0 - smoothstep(0.32, 1.0, k));
              vec3 p = position;
              vec2 xzDir = length(p.xz) > 1e-4 ? normalize(p.xz) : vec2(1.0, 0.0);
              float sw = f * (0.65 + 1.25 * aRnd) * (aRnd > 0.5 ? 1.0 : -1.0);
              p.xz = mat2(cos(sw), -sin(sw), sin(sw), cos(sw)) * p.xz;
              p.xz += xzDir * f * (1.2 + 3.0 * aRnd);
              p.y += f * f * (1.8 + 4.2 * aRnd) + sin(uTime * 2.0 + aRnd * 30.0) * 0.08 * f;
              vec4 mv = modelViewMatrix * vec4(p, 1.0);
              float dist = -mv.z;
              if (vis <= 0.001 || dist <= 1.2) {
                gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
                gl_PointSize = 0.0;
                vC = vec3(0.0);
                vA = 0.0;
                return;
              }
              gl_Position = projectionMatrix * mv;
              float tw = 0.55 + 0.45 * sin(uTime * (3.0 + aRnd * 4.0) + aRnd * 60.0);
              gl_PointSize = clamp((0.09 + 0.08 * aRnd) * uScale * (0.72 + 0.48 * tw) / dist, 1.0, 18.0);
              vC = aColor * (0.72 + 0.85 * tw) * (1.0 + (1.0 - k) * 0.75);
              vA = vis * (0.52 + 0.48 * tw);
            }
          `,
          fragmentShader: /* glsl */ `
            varying vec3 vC;
            varying float vA;
            void main() {
              float d = length(gl_PointCoord - 0.5);
              if (d > 0.5 || vA <= 0.001) discard;
              float a = smoothstep(0.5, 0.1, d);
              float core = smoothstep(0.2, 0.0, d);
              gl_FragColor = vec4(vC * (a * 0.5 + core * 1.15), clamp((a * 0.6 + core) * vA, 0.0, 1.0));
            }
          `,
          transparent: true,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
        })
      );
      ribDust.frustumCulled = false;
      ribDust.visible = false;
      this.treeSpinGroup.add(ribDust);
      this.SC.ribbonDust = ribDust;
    }

    // C) 460 颗悬浮翻滚的八面棱钻星晶与圣诞琉璃彩球（100% GPU 顶点着色器驱动，散开星河时 0 CPU 循环、0 缓冲区上传！）
    const NP = isMob ? 240 : 460;
    const nc = Math.round(NP * 0.46);
    const nb = NP - nc;
    const cubeGeo = new THREE.OctahedronGeometry(0.52, 0);
    const ballGeo = new THREE.SphereGeometry(0.5, 14, 10);

    const makePieceMat = (cacheKey) => {
      const m = new THREE.MeshStandardMaterial({
        color: 0xffffff,
        emissive: new THREE.Color(0xffdfa8),
        emissiveIntensity: 0.18,
        metalness: 0.82,
        roughness: 0.18,
        envMapIntensity: 1.25,
      });
      const cyCenter = this.TREE.cloudCenter.y.toFixed(2);
      m.customProgramCacheKey = () => cacheKey;
      m.onBeforeCompile = (shader) => {
        shader.uniforms.uScatter = this.FIR.uScatter;
        shader.uniforms.uTime = this.FIR.uTime;
        shader.vertexShader = shader.vertexShader
          .replace(
            '#include <common>',
            /* glsl */ `
            #include <common>
            attribute vec3 aFrom;
            attribute vec4 aTo;
            attribute vec4 aPieceMeta;
            uniform float uScatter;
            uniform float uTime;
            mat3 _pieceRotMat(float rx, float ry) {
              float cx = cos(rx), sx = sin(rx);
              float cy = cos(ry), sy = sin(ry);
              return mat3(
                cy, sy * sx, sy * cx,
                0.0, cx, -sx,
                -sy, cy * sx, cy * cx
              );
            }
          `
          )
          .replace(
            '#include <beginnormal_vertex>',
            /* glsl */ `
            #include <beginnormal_vertex>
            mat3 _pRot = _pieceRotMat(uTime * aPieceMeta.z + aPieceMeta.y, uTime * aPieceMeta.w);
            objectNormal = _pRot * objectNormal;
          `
          )
          .replace(
            '#include <begin_vertex>',
            /* glsl */ `
            #include <begin_vertex>
            float _pk = clamp((uScatter - aPieceMeta.x) / 0.42, 0.0, 1.0);
            float _pke = _pk * _pk * (3.0 - 2.0 * _pk);
            float _pscVis = smoothstep(aPieceMeta.x - 0.06, aPieceMeta.x + 0.06, uScatter);
            float _psc = max(0.001, aTo.w * _pscVis);
            vec3 _pPos = mix(aFrom, aTo.xyz, _pke);
            _pPos.y += sin(_pk * 3.14159265) * 1.8;
            float _orbA = uTime * 0.15;
            float _oca = cos(_orbA), _osa = sin(_orbA);
            float _pdx = _pPos.x;
            float _pdz = _pPos.z;
            _pPos.x = mix(_pdx, _pdx * _oca - _pdz * _osa, _pke);
            _pPos.z = mix(_pdz, _pdx * _osa + _pdz * _oca, _pke);
            _pPos.y += sin(uTime * 1.05 + aPieceMeta.y) * 0.26 * _pke + (${cyCenter} * 0.0);
            transformed = (_pieceRotMat(uTime * aPieceMeta.z + aPieceMeta.y, uTime * aPieceMeta.w) * transformed) * _psc + _pPos;
          `
          )
          .replace(
            '#include <project_vertex>',
            /* glsl */ `
            #include <project_vertex>
            if (_pscVis <= 0.004) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
            }
          `
          );
      };
      return m;
    };

    const cubesIM = new THREE.InstancedMesh(cubeGeo, makePieceMat('sc_cube_gpu_v262'), nc);
    const ballsIM = new THREE.InstancedMesh(ballGeo, makePieceMat('sc_ball_gpu_v262'), nb);
    const cc = new THREE.Color();
    const idM4 = new THREE.Matrix4();

    const cloudPt = () => {
      const ang = r() * Math.PI * 2;
      const rad = 5.0 + Math.pow(r(), 0.65) * 8.8;
      const yOff = rand(-3.1, 4.2) * (1 - (rad - 5.0) * 0.028);
      return new THREE.Vector3(Math.sin(ang) * rad, this.TREE.cloudCenter.y + 0.3 + yOff, Math.cos(ang) * rad);
    };

    const populatePieces = (mesh, geoRef, count, isCube) => {
      const fromArr = new Float32Array(count * 3);
      const toArr = new Float32Array(count * 4);
      const metaArr = new Float32Array(count * 4);
      for (let idx = 0; idx < count; idx++) {
        const h = 1 - Math.sqrt(r()) * 0.95;
        const a = r() * Math.PI * 2;
        const rad = this.treeRadiusAt(h) * rand(0.65, 1.0);
        const fx = Math.sin(a) * rad;
        const fy = this.treeYAt(h);
        const fz = Math.cos(a) * rad;
        const to = cloudPt();
        const s = isCube ? rand(0.09, 0.19) : rand(0.11, 0.23);
        fromArr[idx * 3] = fx;
        fromArr[idx * 3 + 1] = fy;
        fromArr[idx * 3 + 2] = fz;
        toArr[idx * 4] = to.x;
        toArr[idx * 4 + 1] = to.y;
        toArr[idx * 4 + 2] = to.z;
        toArr[idx * 4 + 3] = s;
        metaArr[idx * 4] = 0.08 + (1 - h) * 0.28 + rand(0, 0.14);
        metaArr[idx * 4 + 1] = r() * 6.28;
        metaArr[idx * 4 + 2] = rand(0.45, 1.65);
        metaArr[idx * 4 + 3] = rand(0.35, 1.25);
        mesh.setMatrixAt(idx, idM4);
        mesh.setColorAt(
          idx,
          cc.set(
            isCube
              ? pick(['#d9aa45', '#f1d98a', '#1d6b38', '#248046', '#e8c873'])
              : pick(['#e8c873', '#b3121f', '#d9aa45', '#9e101c', '#fff0c8', '#c9952f'])
          )
        );
      }
      geoRef.setAttribute('aFrom', new THREE.InstancedBufferAttribute(fromArr, 3));
      geoRef.setAttribute('aTo', new THREE.InstancedBufferAttribute(toArr, 4));
      geoRef.setAttribute('aPieceMeta', new THREE.InstancedBufferAttribute(metaArr, 4));
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      mesh.visible = false;
      mesh.frustumCulled = false;
      this.treeSpinGroup.add(mesh);
    };
    populatePieces(cubesIM, cubeGeo, nc, true);
    populatePieces(ballsIM, ballGeo, nb, false);
    this.SC.cubesIM = cubesIM;
    this.SC.ballsIM = ballsIM;
  }

  prewarmShaders(renderer, camera) {
    const SC = this.SC;
    const hiddenNodes = [];
    for (const node of [SC.nebulaGroup, SC.sparkPoints, SC.ribbonDust, SC.cubesIM, SC.ballsIM]) {
      if (node && !node.visible) {
        hiddenNodes.push(node);
        node.visible = true;
      }
    }
    for (const p of this.photos) {
      if (p.halo && !p.halo.visible) {
        hiddenNodes.push(p.halo);
        p.halo.visible = true;
      }
    }
    this.treeSpinGroup.updateMatrixWorld(true);
    renderer.compile(this.treeSpinGroup, camera);
    for (const node of hiddenNodes) {
      node.visible = false;
    }
  }

  /**
   * 供 CosmicGenesisDirector 开场创世动画调用：驱动 7 层棱镜星钻圣树自下而上生长展开 + 树巅星云水晶球冠凝结绽放！
   */
  setIntroGrowProgress(grow01, crown01 = 1.0) {
    const g = clamp(grow01, 0, 1);
    const c = clamp(crown01, 0, 1);
    this.FIR.uIntroGrow.value = g;
    this.FIR.uCrownIgnite.value = c;
    this._introDirty = true;
  }

  toggleScatter(forceState, silentToast = false) {
    const next = typeof forceState === 'boolean' ? (forceState ? 1 : 0) : this.SC.target > 0.5 ? 0 : 1;
    this.SC.target = next;
    this._syncScatterButtonUI();
    if (!silentToast) {
      this.onToast(
        next > 0.5
          ? '✨ 璀璨松针圣树化作三旋臂流金星河与 360° 悬浮拍立得环廊！（左右挥手或按 [ ] 键可旋转星河）'
          : '🎄 漫天星河与拍立得记忆正在重新凝聚回七层精雕冷杉圣诞树！'
      );
    }
    return next > 0.5;
  }

  isScattered() {
    return this.SC.target > 0.5;
  }

  isScatterTransitioning() {
    return Math.abs(this.SC.target - this.SC.e) > 0.002;
  }

  isBlessingActivelyAnimating() {
    return Boolean(this.msgFX && this.msgFX.writing && !this.msgFX.settledStatic);
  }

  isHandActivelyControlling() {
    const H = this.HAND;
    if (!H) return false;
    if (H.starting || H.ptr.on) return true;
    if (Math.abs(this.treeSpinVel) > 0.025) return true;
    if (H.lastActiveMs && performance.now() - H.lastActiveMs < 1600) return true;
    return false;
  }

  _getHandDom() {
    if (!this._handDom) {
      this._handDom = {
        video: document.getElementById('gesture-video'),
        cur: document.getElementById('gesture-cursor'),
        box: document.getElementById('gesture-box'),
        btnLbl: document.getElementById('gesture-btn-label'),
        lightbox: document.getElementById('photo-lightbox'),
        blessing: document.getElementById('blessing-overlay'),
      };
    }
    return this._handDom;
  }

  getScatterBlend() {
    return eio(this.SC.e);
  }

  waveTreeBy(deltaYaw, dt = 0.016) {
    if (!Number.isFinite(deltaYaw) || Math.abs(deltaYaw) < 1e-5) return;
    this.treeYaw += deltaYaw * 0.55;
    const instVel = (deltaYaw * 0.92) / Math.max(0.012, dt);
    this.treeSpinVel = clamp(lerp(this.treeSpinVel, instVel, 0.46), -4.5, 4.5);
  }

  _syncScatterButtonUI() {
    const btn = document.getElementById('btn-tree-scatter');
    const on = this.SC.target > 0.5;
    if (btn) {
      btn.classList.toggle('active', on);
      btn.textContent = on ? '🎄 合拢圣树' : '✨ 散开圣树';
    }
    const gsBtn = document.getElementById('gs-btn-scatter');
    if (gsBtn) {
      gsBtn.classList.toggle('active', on);
      gsBtn.textContent = on ? '🎄 合拢回圣诞树' : '✨ 散开星河看照片';
    }
  }

  _updateScatterAndPhotos(t, dt) {
    const SC = this.SC;
    const FIR = this.FIR;
    const speed = SC.target > SC.e ? 0.34 : 0.46;
    SC.e = clamp(SC.e + Math.sign(SC.target - SC.e) * Math.min(Math.abs(SC.target - SC.e), dt * speed));
    const E = SC.e;
    const e = eio(E);
    const grow = FIR.uIntroGrow.value;
    const crown = FIR.uCrownIgnite.value;
    const moving = Math.abs(E - SC.last) > 1e-4 || Boolean(this._introDirty);
    this._introDirty = false;

    // 暖金呼吸微灯 + 棱镜星钻裙边 + 基座星轨波纹 + 彩球星晶 + 树顶星云水晶球统一同步 GPU 时间！
    FIR.uTime.value = t;
    if (FIR.lightsPts) {
      FIR.lightsPts.material.uniforms.uTime.value = t;
    }
    if (FIR.prismStardustPts) {
      FIR.prismStardustPts.material.uniforms.uTime.value = t;
    }
    if (FIR.baseRipplePts) {
      FIR.baseRipplePts.material.uniforms.uTime.value = t;
    }
    if (FIR.starCrystalOrb) {
      FIR.starCrystalOrb.material.uniforms.uTime.value = t;
      FIR.starCrystalOrb.rotation.y = -t * 0.38;
    }

    if (SC.sparkPoints) {
      SC.sparkPoints.visible = E > 0.001;
      if (E > 0.001) {
        SC.sparkPoints.material.uniforms.uE.value = E;
        SC.sparkPoints.material.uniforms.uTime.value = t;
      }
    }

    if (SC.ribbonDust) {
      SC.ribbonDust.visible = E > 0.001 && E < 0.999;
      if (SC.ribbonDust.visible) {
        SC.ribbonDust.material.uniforms.uE.value = E;
        SC.ribbonDust.material.uniforms.uTime.value = t;
      }
    }

    // 星云柔光核随散开进度呼吸亮起
    if (SC.nebulaGroup) {
      SC.nebulaGroup.visible = E > 0.003;
      if (SC.nebulaGroup.visible) {
        const nebFade = smooth(E, 0.12, 0.72);
        for (const nb of SC.nebulaSprites) {
          const pulse = 0.90 + 0.10 * Math.sin(t * 1.35 + nb.ph);
          nb.sp.material.opacity = nb.baseOp * nebFade * pulse;
          nb.sp.scale.setScalar(nb.baseSc * (0.72 + 0.28 * nebFade) * pulse);
        }
      }
    }

    if (moving) {
      this.onScatterBlend(e);
      if (this.auraPoints && this.auraPoints.material && this.auraPoints.material.uniforms && this.auraPoints.material.uniforms.uOpacity) {
        this.auraPoints.material.uniforms.uOpacity.value = 0.48 * (1 - smooth(E, 0.04, 0.32)) * smooth(grow, 0.15, 0.85);
      } else if (this.auraPoints) {
        this.auraPoints.visible = E < 0.20 && grow > 0.2;
      }

      // 1) 3,100 簇六棱松针枝叶、木质枝干、丝绒蝴蝶结、鎏金铜铃与烛光球通过单一 GPU uScatter + uIntroGrow 丝滑消融/生长！
      FIR.uScatter.value = E;
      const keepSolid = E < 0.72 && grow > 0.005;
      if (FIR.branchesIM) FIR.branchesIM.visible = keepSolid;
      if (FIR.limbsIM) FIR.limbsIM.visible = keepSolid;
      if (FIR.bowsIM) FIR.bowsIM.visible = keepSolid;
      if (FIR.bellsIM) FIR.bellsIM.visible = keepSolid;
      if (FIR.candlesIM) FIR.candlesIM.visible = keepSolid;
      if (FIR.innerTiers) {
        FIR.innerTiers.visible = E < 0.11 && grow > 0.04;
        if (FIR.innerTiers.visible) {
          FIR.innerTiers.scale.set(1, Math.max(0.02, grow), 1);
        }
      }
      if (FIR.trunk) {
        const ts = Math.max(0.01, (1 - smooth(E, 0.20, 0.42)) * smooth(grow, 0.0, 0.65));
        FIR.trunk.scale.set(ts, Math.max(0.01, grow * (1 - smooth(E, 0.20, 0.42))), ts);
        FIR.trunk.visible = ts > 0.02;
      }
      if (FIR.starFinial) {
        FIR.starFinial.visible = E < 0.25 && crown > 0.12;
      }

      // 2) 流金缎带、冰晶珠光副丝带与悬垂双圈珍珠串自下而上生长 / 散开时抽丝化粉
      if (FIR.ribbon) {
        const rc = smooth(E, 0.06, 0.46);
        const cut = Math.floor((rc * FIR.ribIdx) / 6) * 6;
        const growCap = Math.floor((grow * FIR.ribIdx) / 6) * 6;
        const remain = Math.max(0, growCap - cut);
        if (remain > 0) {
          FIR.ribbon.geometry.setDrawRange(cut, remain);
          FIR.ribbon.visible = true;
        } else {
          FIR.ribbon.visible = false;
        }
      }
      if (FIR.silkRibbon) {
        const rc2 = smooth(E, 0.04, 0.42);
        const cut2 = Math.floor((rc2 * FIR.silkRibIdx) / 6) * 6;
        const growCap2 = Math.floor((grow * FIR.silkRibIdx) / 6) * 6;
        const remain2 = Math.max(0, growCap2 - cut2);
        if (remain2 > 0) {
          FIR.silkRibbon.geometry.setDrawRange(cut2, remain2);
          FIR.silkRibbon.visible = true;
        } else {
          FIR.silkRibbon.visible = false;
        }
      }
      if (FIR.pearlsIM) {
        const pCnt = Math.floor((1 - smooth(E, 0.10, 0.50)) * grow * FIR.pearlN);
        if (pCnt > 0) {
          FIR.pearlsIM.count = pCnt;
          FIR.pearlsIM.visible = true;
        } else {
          FIR.pearlsIM.visible = false;
        }
      }
      if (FIR.lightsPts) {
        FIR.lightsPts.material.uniforms.uOpacity.value = 1 - smooth(E, 0.08, 0.42);
        FIR.lightsPts.visible = E < 0.44 && grow > 0.005;
      }
    }

    // 2B & 3) 168 颗琉璃彩球与 460 颗八面星晶已 100% 移交 GPU 顶点着色器驱动（0 CPU 循环、0 缓冲区上传！）
    if (FIR.ornamentsIM) {
      FIR.ornamentsIM.visible = grow > 0.005;
    }
    const showPieces = E > 0.002;
    if (SC.cubesIM && SC.ballsIM) {
      SC.cubesIM.visible = showPieces;
      SC.ballsIM.visible = showPieces;
    }

    // 将相机世界位置转换至 treeSpinGroup 局部空间，供五角顶星与悬浮拍立得精准朝向镜头！
    this._camLocal.copy(this.camera.position);
    this.treeSpinGroup.worldToLocal(this._camLocal);

    // 4) 树巅幻彩星云水晶球冠 + 伯利恒五角金星核 + 十二芒光学衍射星辉：随 crown 凝结绽放并优雅朝向镜头！
    const se = eio(smooth(E, 0.22, 0.88));
    const bobY = Math.sin(t * 1.4) * 0.16 * se;
    if (SC.starNode) {
      SC.starNode.visible = crown > 0.005;
      SC.starNode.position.y = lerp(SC.starBasePos.y, 14.2, se) + bobY;
      const crownPop = crown < 0.999 ? (0.15 + 0.85 * crown + Math.sin(crown * Math.PI) * 0.22) : 1.0;
      SC.starNode.scale.setScalar(crownPop);
    }
    if (FIR.starMesh) {
      const starCamYaw = Math.atan2(this._camLocal.x, this._camLocal.z);
      FIR.starMesh.rotation.y = starCamYaw + Math.sin(t * 0.85) * 0.32 + e * t * 1.1;
      FIR.starMesh.material.emissiveIntensity = (0.95 + 0.22 * Math.sin(t * 2.3)) * crown;
    }
    if (FIR.starHalo) {
      const igniteFlash = Math.sin(clamp(crown, 0, 1) * Math.PI) * 0.45;
      FIR.starHalo.material.opacity = (0.72 + 0.14 * Math.sin(t * 2.1) + igniteFlash) * crown;
      FIR.starHalo.scale.setScalar(5.4 * (0.85 + 0.15 * crown + igniteFlash * 0.55));
    }

    // 5) 拍立得照片：随创世生长由下至上挂满枝头；合拢时随风轻摆；散开时放大 1.58x 组成双层 360° 悬浮记忆环廊！
    const posLerpK = 1 - Math.exp(-10.5 * dt);
    const scaleLerpK = 1 - Math.exp(-15.0 * dt);
    for (let i = 0; i < this.photos.length; i++) {
      const p = this.photos[i];
      const pGrow = smooth(grow, (p.hNorm || 0.3) * 0.82 + 0.08, (p.hNorm || 0.3) * 0.82 + 0.24);
      if (pGrow <= 0.005) {
        p.pivot.visible = false;
        continue;
      }
      p.pivot.visible = true;
      let pe = 0;
      if (E > 0.001) {
        pe = eio(smooth(E, p.d0, p.d0 + 0.34));
        this._v3.lerpVectors(p.home, p.scatterPos, pe);
        // 在星河环廊中整体缓慢公转
        const ang = t * 0.085 * pe;
        const ca = Math.cos(ang);
        const sa = Math.sin(ang);
        const rx = this._v3.x * ca - this._v3.z * sa;
        const rz = this._v3.x * sa + this._v3.z * ca;
        this._v3.x = rx;
        this._v3.z = rz;
        this._v3.y += Math.sin(t * 1.15 + p.ph) * 0.24 * pe;
        p.pivot.position.lerp(this._v3, posLerpK);
        const outYaw = Math.atan2(p.pivot.position.x, p.pivot.position.z);
        const camYaw = Math.atan2(this._camLocal.x - p.pivot.position.x, this._camLocal.z - p.pivot.position.z);
        let dYaw = camYaw - outYaw;
        dYaw = Math.atan2(Math.sin(dYaw), Math.cos(dYaw));
        p.pivot.rotation.y = outYaw + dYaw * pe;
        p.swing.rotation.z = Math.sin(t * 1.2 + p.ph) * (0.05 + 0.08 * pe);
        p.swing.rotation.x = Math.sin(t * 0.9 + p.ph * 2) * 0.035 - this.PHOTO_LEAN * (1 - pe);
        p.swing.rotation.y = Math.sin(t * 0.7 + p.ph * 1.7) * 0.14 * pe;
        p.line.visible = pe < 0.35;
      } else {
        p.pivot.position.lerp(p.home, posLerpK);
        p.pivot.rotation.y = Math.atan2(p.home.x, p.home.z);
        p.swing.rotation.z = Math.sin(t * 1.3 + p.ph) * 0.055;
        p.swing.rotation.x = Math.sin(t * 0.9 + p.ph * 2) * 0.03 - this.PHOTO_LEAN;
        p.swing.rotation.y = 0;
        p.line.visible = true;
      }
      p.front.material.emissiveIntensity = 0.16 + 0.14 * pe;
      if (p.halo) {
        p.halo.visible = pe > 0.02;
        if (p.halo.visible) p.halo.material.opacity = 0.18 * pe;
      }
      const baseScale = (1.0 + 0.58 * pe) * pGrow;
      const hoverScale = this.HAND.hover === i ? 1.22 : 1.0;
      p.pivot.scale.setScalar(lerp(p.pivot.scale.x, baseScale * hoverScale, scaleLerpK));
    }

    SC.last = E;
  }

  /* ============================================================================
   * 4. 💌 树顶北极星「火花粒子写字祝福」系统（开场结束后固定只呈现英文「Merry Christmas」，完全展开场景后可自由修改）
   * ========================================================================== */
  loadSavedBlessingText() {
    try {
      const raw = localStorage.getItem(this.CARD_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === 'object') {
          Object.assign(this.cardData, parsed);
        }
      }
    } catch (_e) {}
    if (!String(this.cardData.title || '').trim() && !String(this.cardData.message || '').trim()) {
      this.cardData.title = 'Merry Christmas';
    }
  }

  saveBlessingText(nextData) {
    Object.assign(this.cardData, nextData);
    if (!String(this.cardData.title || '').trim()) {
      const firstBody = String(this.cardData.message || '').split('\n').map((s) => s.trim()).filter(Boolean)[0];
      this.cardData.title = firstBody || 'Merry Christmas';
      if (firstBody && String(this.cardData.message || '').trim() === firstBody) {
        this.cardData.message = '';
      }
    }
    try {
      localStorage.setItem(this.CARD_KEY, JSON.stringify(this.cardData));
    } catch (_e) {}
    this._syncBlessingHudBadge();
  }

  _syncBlessingHudBadge() {
    const btn = document.getElementById('btn-tree-blessing');
    const lbl = document.getElementById('blessing-hud-label');
    const mainTxt = (this.cardData.title || 'Merry Christmas').trim();
    const isAscii = /^[\x20-\x7E]+$/.test(mainTxt);
    const maxChars = isAscii ? 16 : 8;
    const shortPreview = [...mainTxt].length > maxChars ? `${[...mainTxt].slice(0, maxChars - 1).join('')}…` : mainTxt;
    if (lbl) {
      lbl.textContent = `祝福语：${shortPreview}`;
    }
    if (btn) {
      btn.title = `当前祝福语：「${mainTxt}」· 点击修改祝福语文字并点亮树顶星光粒子书写（快捷键 M）`;
    }
  }

  _msgLines() {
    const C = this.cardData;
    const msg = (C.message || '')
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean);
    const hasTo = Boolean((C.to || '').trim());
    const hasDate = Boolean((C.date || '').trim());
    const subParts = [];
    if (hasTo) subParts.push(`To ${C.to.trim()}`);
    if (hasDate && !msg.length && !C.from) subParts.push(C.date.trim());
    return {
      title: (C.title || '').trim() || 'Merry Christmas',
      sub: subParts.join('  ·  '),
      body: msg,
      sign: (C.from || '').trim() ? `—— ${C.from.trim()}` : '',
      date: hasDate && (msg.length > 0 || Boolean((C.from || '').trim())) ? C.date.trim() : '',
    };
  }

  _msgLayout(W, H, dpr, stageGreeting = false) {
    if (!this._measureCanvas) {
      this._measureCanvas = mkCanvas(16, 16);
      this._measureCtx = this._measureCanvas.getContext('2d');
    }
    const mx = this._measureCtx;

    const L = this._msgLines();
    const shortH = H < 520;
    const narrow = W < 620 || W < H * 0.85;
    const hasAsciiOnlyTitle = /^[\x20-\x7E]+$/.test(L.title);

    const SCRIPT = '"Segoe Script", "Brush Script MT", "Snell Roundhand", "Lucida Handwriting", Georgia, cursive';
    const FESTIVE_CN = '"Kaiti SC", "STKaiti", "KaiTi", "FZShuTi", "PingFang SC", "Microsoft YaHei", serif';
    const SERIF = 'Georgia, "Times New Roman", "PingFang SC", serif';
    const titleFamily = hasAsciiOnlyTitle ? SCRIPT : FESTIVE_CN;

    const bakeCompactMask = (lines, panelBounds) => {
      const roiX = Math.max(0, Math.floor((panelBounds.x - 16) * dpr));
      const roiY = Math.max(0, Math.floor((panelBounds.y - 16) * dpr));
      const fullW = Math.max(1, Math.round(W * dpr));
      const fullH = Math.max(1, Math.round(H * dpr));
      const roiW = Math.max(1, Math.min(fullW - roiX, Math.ceil((panelBounds.w + 32) * dpr)));
      const roiH = Math.max(1, Math.min(fullH - roiY, Math.ceil((panelBounds.h + 32) * dpr)));
      const c = mkCanvas(roiW, roiH);
      const x = c.getContext('2d', { willReadFrequently: true });
      x.translate(-roiX, -roiY);
      x.scale(dpr, dpr);
      x.textBaseline = 'alphabetic';
      x.fillStyle = '#ffffff';
      for (const it of lines) {
        if (it.crisp) continue;
        x.font = it.font;
        x.textAlign = it.align || 'left';
        x.fillText(it.text, it.x, it.y);
      }
      return { c, roiX, roiY, roiW, roiH };
    };

    // 模式 A：开场聚树动画刚结束进入赏照片阶段 (stageGreeting = true) —— 严格固定只显示纯英文「Merry Christmas」单行鎏金手写星光，绝不读取历史自定义文案或附带副标题，并避开树顶水晶星球！
    if (stageGreeting) {
      const stageTitle = 'Merry Christmas';
      const tSize = shortH
        ? Math.max(30, Math.min(H * 0.092, 42))
        : narrow
          ? Math.max(34, Math.min(W * 0.088, 50))
          : Math.max(44, Math.min(W * 0.045, 62));
      const cx = Math.round(W * 0.5);
      const y = shortH ? Math.max(46, Math.round(H * 0.115)) : Math.max(66, Math.round(H * 0.115));

      const titleFont = `italic 700 ${tSize}px ${SCRIPT}`;
      mx.font = titleFont;
      const measured = mx.measureText(stageTitle);
      const w = Math.max(
        measured.width,
        (measured.actualBoundingBoxLeft || 0) + (measured.actualBoundingBoxRight || 0)
      );
      const x0 = cx - w * 0.5;
      const tt = 0.28;
      const dur = 1.24;
      const lines = [
        {
          kind: 'title',
          text: stageTitle,
          font: titleFont,
          x: cx,
          y,
          align: 'center',
          size: tSize,
          crisp: false,
          x0,
          x1: x0 + w,
          t0: tt,
          t1: tt + dur,
        },
      ];
      const padX = 48;
      const cardW = Math.min(W - 24, Math.max(180, w) + padX * 2);
      const cardX = Math.round(cx - cardW * 0.5);
      const cardY = Math.max(12, Math.round(y - tSize * 1.12));
      const cardH = Math.round(y - cardY + tSize * 0.62);
      const panelBounds = { x: cardX, y: cardY, w: cardW, h: cardH };
      const mask = bakeCompactMask(lines, panelBounds);
      return { ...mask, lines, end: tt + dur + 0.10, stageGreeting: true, panelBounds };
    }

    // 模式 B：完全展开场景后的星光祝福展示与自定义编辑模式
    const isSingleHeadline = !L.sub && L.body.length === 0 && !L.sign && !L.date;
    const maxW = shortH ? Math.min(W * 0.46, 360) : narrow ? Math.min(W - 56, 390) : Math.min(W * 0.36, 460);
    const left = narrow ? Math.max(24, Math.round((W - maxW) * 0.5)) : Math.max(32, Math.round(W * 0.052));
    const tSize = isSingleHeadline
      ? shortH
        ? 34
        : narrow
          ? 40
          : 52
      : shortH
        ? Math.max(22, Math.min(H * 0.072, 30))
        : narrow
          ? Math.max(26, Math.min(W * 0.078, 38))
          : Math.max(34, Math.min(W * 0.035, 48));
    const bSize = shortH
      ? Math.max(13, Math.min(H * 0.038, 15.5))
      : narrow
        ? Math.max(15, Math.min(W * 0.041, 18.5))
        : Math.max(17.5, Math.min(W * 0.0155, 22));

    const items = [];
    let y = shortH ? Math.max(H * 0.25, 92) : narrow ? Math.max(H * 0.20, 138) : Math.max(H * 0.28, 212);
    const titleFont = `${hasAsciiOnlyTitle ? 'italic ' : ''}700 ${tSize}px ${titleFamily}`;

    if (isSingleHeadline) {
      mx.font = titleFont;
      const singleW = Math.min(maxW, Math.max(200, mx.measureText(L.title).width + 16));
      const centerInCard = left + singleW * 0.5;
      items.push({ kind: 'title', text: L.title, font: titleFont, x: centerInCard, y: y + 10, align: 'center', size: tSize, customCardW: singleW + 48 });
    } else {
      items.push({ kind: 'title', text: L.title, font: titleFont, x: left, y, size: tSize });
      y += L.sub ? tSize * 0.56 : tSize * 0.72;
      if (L.sub) {
        items.push({ kind: 'sub', text: L.sub, font: `600 ${Math.round(bSize * 0.80)}px ${SERIF}`, x: left + 2, y, size: bSize * 0.80 });
        y += bSize * (shortH ? 1.50 : 1.75);
      }

      const lineStep = shortH ? 1.48 : 1.68;
      mx.font = `600 ${bSize}px ${FESTIVE_CN}`;
      for (const para of L.body) {
        let line = '';
        for (const ch of [...para]) {
          if (mx.measureText(line + ch).width > maxW && line && !'，。、；：！？）》”’,.;:!?)'.includes(ch)) {
            items.push({ kind: 'body', text: line, font: `600 ${bSize}px ${FESTIVE_CN}`, x: left, y, size: bSize });
            y += bSize * lineStep;
            line = '';
          }
          line += ch;
        }
        if (line) {
          items.push({ kind: 'body', text: line, font: `600 ${bSize}px ${FESTIVE_CN}`, x: left, y, size: bSize });
          y += bSize * lineStep;
        }
      }
      if (L.sign || L.date) y += bSize * 0.28;
      if (L.sign) {
        items.push({ kind: 'sign', text: L.sign, font: `600 ${Math.round(bSize * 0.92)}px ${FESTIVE_CN}`, x: left + maxW, y, align: 'right', size: bSize * 0.92 });
        y += bSize * 1.32;
      }
      if (L.date) {
        items.push({ kind: 'date', text: L.date, font: `600 ${Math.round(bSize * 0.76)}px ${SERIF}`, x: left + maxW, y, align: 'right', size: bSize * 0.76 });
      }
    }

    const bottom = items[items.length - 1].y + bSize;
    const maxBot = H - (shortH ? 62 : 108);
    const minTop = shortH ? 74 : narrow ? 148 : 186;
    const curTop = items[0].y - tSize * 0.9;
    const lift = Math.min(Math.max(0, bottom - maxBot), Math.max(0, curTop - minTop));
    for (const it of items) it.y -= lift;

    let tt = 0.45;
    const lines = [];
    for (const it of items) {
      mx.font = it.font;
      const w = mx.measureText(it.text).width;
      const x0 = it.align === 'right' ? it.x - w : it.align === 'center' ? it.x - w * 0.5 : it.x;
      it.crisp = it.kind === 'sub' || it.kind === 'date';
      const dur = it.kind === 'title' ? 1.25 : it.kind === 'sub' ? 0.52 : it.kind === 'date' ? 0.48 : Math.max(0.45, [...it.text].length * 0.072);
      lines.push({ ...it, x0, x1: x0 + w, t0: tt, t1: tt + dur });
      tt += dur + (it.kind === 'title' ? 0.14 : 0.08);
    }
    const cardX = Math.max(12, left - 24);
    const cardY = Math.max(92, lines[0].y - tSize * 1.08);
    const targetCardW = isSingleHeadline && items[0].customCardW ? items[0].customCardW : maxW + 48;
    const cardW = Math.min(W - cardX - 12, targetCardW);
    const cardH = lines[lines.length - 1].y - cardY + (isSingleHeadline ? tSize * 0.56 : bSize * 1.38);
    const panelBounds = { x: cardX, y: cardY, w: cardW, h: cardH };
    const mask = bakeCompactMask(lines, panelBounds);
    return { ...mask, lines, end: tt, stageGreeting: false, panelBounds };
  }

  _msgBake(W, H, dpr, lines, bounds, stageGreeting = false) {
    // 仅按祝福语包围盒 + 光晕外扩边距分配紧凑离屏纹理（面积缩减 85%~94%，彻底告别 4K 全屏大画布拷贝与软件模糊卡顿！）
    const pad = stageGreeting ? Math.max(56, Math.round(bounds.w * 0.24)) : 32;
    const ox = Math.max(0, Math.floor(bounds.x - pad));
    const oy = Math.max(0, Math.floor(bounds.y - pad));
    const ow = Math.min(W - ox, Math.ceil(bounds.w + pad * 2));
    const oh = Math.min(H - oy, Math.ceil(bounds.h + pad * 2));

    const bgCv = mkCanvas(Math.max(1, Math.round(ow * dpr)), Math.max(1, Math.round(oh * dpr)));
    const x = bgCv.getContext('2d');
    x.scale(dpr, dpr);
    x.translate(-ox, -oy);

    x.save();
    if (stageGreeting) {
      // 开场结束星空天幕模式：不画沉重方框，改用空灵柔和的椭圆极光金星云光晕衬托，与夜空圣诞树浑然一体！
      const cx = bounds.x + bounds.w * 0.5;
      const cy = bounds.y + bounds.h * 0.52;
      const rx = Math.max(80, bounds.w * 0.62);
      x.translate(cx, cy);
      x.scale(1, Math.max(0.28, (bounds.h * 0.78) / rx));
      const halo = x.createRadialGradient(0, 0, 4, 0, 0, rx);
      halo.addColorStop(0.0, 'rgba(10, 22, 52, 0.56)');
      halo.addColorStop(0.55, 'rgba(12, 24, 56, 0.28)');
      halo.addColorStop(1.0, 'rgba(6, 12, 32, 0.0)');
      x.fillStyle = halo;
      x.beginPath();
      x.arc(0, 0, rx, 0, Math.PI * 2);
      x.fill();
    } else {
      // 漫游阶段半透明深邃极光夜蓝毛玻璃衬卡 + 鎏金细边，确保白雪/亮极光背景下字迹锐利清晰
      const bgGrad = x.createLinearGradient(bounds.x, bounds.y, bounds.x + bounds.w, bounds.y + bounds.h);
      bgGrad.addColorStop(0, 'rgba(6, 15, 36, 0.82)');
      bgGrad.addColorStop(1, 'rgba(14, 20, 46, 0.74)');
      x.fillStyle = bgGrad;
      x.beginPath();
      if (x.roundRect) x.roundRect(bounds.x, bounds.y, bounds.w, bounds.h, 18);
      else x.rect(bounds.x, bounds.y, bounds.w, bounds.h);
      x.fill();

      x.strokeStyle = 'rgba(255, 214, 118, 0.46)';
      x.lineWidth = 1.4;
      x.stroke();
    }
    x.restore();

    for (const it of lines) {
      if (it.crisp) continue;
      x.font = it.font;
      x.textAlign = it.align || 'left';
      x.shadowColor = it.kind === 'title' ? '#ffb84d' : '#ffd27a';
      x.shadowBlur = it.kind === 'title' ? 20 : 10;
      x.fillStyle = it.kind === 'title' ? 'rgba(255, 226, 162, 0.38)' : 'rgba(255, 228, 185, 0.30)';
      x.fillText(it.text, it.x, it.y);
    }

    // 一次性预烘焙带发光描边的清晰鎏金字芯纹理（彻底根除每帧在 rAF 内执行 shadowBlur + strokeText 造成的 CPU 掉帧！）
    const textCv = mkCanvas(bgCv.width, bgCv.height);
    const tx = textCv.getContext('2d');
    tx.scale(dpr, dpr);
    tx.translate(-ox, -oy);
    tx.textBaseline = 'alphabetic';
    for (const it of lines) {
      tx.save();
      tx.font = it.font;
      tx.textAlign = it.align || 'left';
      tx.lineJoin = 'round';
      tx.lineWidth = it.kind === 'title' ? 3.8 : 2.6;
      tx.strokeStyle = 'rgba(5, 12, 28, 0.88)';
      tx.strokeText(it.text, it.x, it.y);
      tx.shadowColor = it.kind === 'title' ? '#ffb848' : '#ffbe64';
      tx.shadowBlur = it.kind === 'title' ? 16 : 8;
      tx.fillStyle = it.kind === 'date' || it.kind === 'sub' ? '#ffe59e' : it.kind === 'title' ? '#fff3cf' : '#fffcf5';
      tx.fillText(it.text, it.x, it.y);
      tx.restore();
    }

    return { bgCv, textCv, ox, oy, ow, oh };
  }

  openBlessingOverlay(opts = {}) {
    const stageGreeting = Boolean(opts && opts.stageGreeting);
    const wrap = document.getElementById('blessing-overlay');
    const cv = document.getElementById('blessing-canvas');
    const closeBtn = document.getElementById('blessing-close');
    if (!wrap || !cv) return;

    wrap.classList.add('show');
    wrap.classList.toggle('stage-greeting', stageGreeting);
    if (closeBtn) closeBtn.classList.toggle('show', !stageGreeting);
    this.msgFX.stageGreeting = stageGreeting;

    const { width: W, height: H } = getAppSize();
    // 1.35x 超采样已令柔光书法与星尘粒子极度细腻，同时较 2.0x 降低 54% 像素填充与显存带宽
    const dpr = Math.min(window.devicePixelRatio || 1, 1.35);
    cv.width = Math.max(1, Math.round(W * dpr));
    cv.height = Math.max(1, Math.round(H * dpr));
    const g2 = cv.getContext('2d');
    const lay = this._msgLayout(W, H, dpr, stageGreeting);
    const actBar = wrap.querySelector('.blessing-actions');
    const editOpenBtn = document.getElementById('blessing-edit-open');
    if (editOpenBtn) {
      editOpenBtn.style.display = this.isShareViewer || stageGreeting ? 'none' : '';
    }
    if (actBar && !stageGreeting) {
      const narrow = W < 620;
      actBar.style.left = narrow ? '50%' : `${Math.round(lay.panelBounds.x)}px`;
      actBar.style.transform = narrow ? 'translateX(-50%)' : 'none';
      actBar.style.top = `${Math.min(H - (H < 520 ? 52 : 112), Math.round(lay.panelBounds.y + lay.panelBounds.h + 8))}px`;
    }

    // 直接从紧凑掩膜画布 lay.c 读取（0 全屏 33MB 画布分配，初始化耗时 < 0.4ms！）
    const { roiX, roiY, roiW, roiH } = lay;
    const id = lay.c.getContext('2d', { willReadFrequently: true }).getImageData(0, 0, roiW, roiH).data;

    let lit = 0;
    for (let i = 3; i < id.length; i += 16) if (id[i] > 128) lit++;
    const targetSparkCount = stageGreeting ? 1550 : 2600;
    const step = Math.max(2, Math.round(Math.sqrt((lit * 4) / targetSparkCount)));

    // 计算 22.3 米树顶北极星在当前横屏应用坐标系下的像素位置，让星尘火花直接从树顶星冠飞出书写祝福！
    let SX = W * 0.50 * dpr;
    let SY = H * (stageGreeting ? 0.30 : 0.16) * dpr;
    if (this.SC.starNode) {
      this.SC.starNode.getWorldPosition(this._v3);
      this._v3.project(this.camera);
      if (this._v3.z < 1.0) {
        SX = clamp(((this._v3.x + 1) / 2) * W, W * 0.1, W * 0.9) * dpr;
        SY = clamp(((1 - this._v3.y) / 2) * H, H * 0.08, H * 0.65) * dpr;
      }
    }

    const maxBurstR = (stageGreeting ? 205 : 270) * dpr;
    const P = [];
    for (let ly = 0; ly < roiH; ly += step) {
      const py = roiY + ly;
      for (let lx = 0; lx < roiW; lx += step) {
        if (id[(ly * roiW + lx) * 4 + 3] < 128) continue;
        const px = roiX + lx;
        const ln = lay.lines.find((l) => py / dpr <= l.y + l.size * 0.42 && py / dpr >= l.y - l.size * 1.08) || lay.lines[0];
        const f = clamp((px / dpr - ln.x0) / Math.max(1, ln.x1 - ln.x0));
        const t = lerp(ln.t0, ln.t1, f) + Math.random() * 0.08;
        const a = Math.random() * 6.283;
        const r = (36 + Math.pow(Math.random(), 0.6) * (stageGreeting ? 185 : 250)) * dpr;
        P.push({
          x: px,
          y: py,
          bx: SX + Math.cos(a) * r,
          by: SY + Math.sin(a) * r * 0.72,
          t,
          s: (0.56 + Math.random() * 0.80) * dpr,
          tw: Math.random() * 6.283,
          title: ln.kind === 'title',
          dl: Math.random() * 0.22,
          ev: Math.random() * 1.4,
        });
      }
    }

    if (!this.msgFX.sprite) {
      const sp = mkCanvas(32, 32);
      const sx = sp.getContext('2d');
      const gr = sx.createRadialGradient(16, 16, 0, 16, 16, 16);
      gr.addColorStop(0, 'rgba(255,255,255,1)');
      gr.addColorStop(0.28, 'rgba(255,236,178,0.92)');
      gr.addColorStop(0.65, 'rgba(255,168,96,0.46)');
      gr.addColorStop(1, 'rgba(255,140,80,0)');
      sx.fillStyle = gr;
      sx.fillRect(0, 0, 32, 32);
      this.msgFX.sprite = sp;
    }

    const baked = this._msgBake(W, H, dpr, lay.lines, lay.panelBounds, stageGreeting);
    const dirtyX = Math.max(0, Math.floor(Math.min(baked.ox * dpr - 20, SX - maxBurstR - 24)));
    const dirtyY = Math.max(0, Math.floor(Math.min(baked.oy * dpr - 120 * dpr, SY - maxBurstR - 48)));
    const dirtyMaxX = Math.min(cv.width, Math.ceil(Math.max((baked.ox + baked.ow) * dpr + 20, SX + maxBurstR + 24)));
    const dirtyMaxY = Math.min(cv.height, Math.ceil(Math.max((baked.oy + baked.oh) * dpr + 36, SY + maxBurstR + 72)));
    const dirtyW = Math.max(1, dirtyMaxX - dirtyX);
    const dirtyH = Math.max(1, dirtyMaxY - dirtyY);

    g2.setTransform(1, 0, 0, 1, 0, 0);
    g2.clearRect(0, 0, cv.width, cv.height);
    cv.classList.remove('blessing-static-breathe');

    const t0 = performance.now() / 1000;
    this.msgFX.writing = true;
    this.msgFX.settledStatic = false;
    cancelAnimationFrame(this.msgFX.raf);

    const frame = () => {
      if (!wrap.classList.contains('show')) {
        this.msgFX.tickFn = null;
        return;
      }
      const now = performance.now() / 1000 - t0;
      const fin = clamp((now - lay.end) / 0.92);
      const EV0 = stageGreeting ? 1e9 : lay.end + 9.5;
      const fade = stageGreeting ? 0 : clamp((now - EV0 - 0.3) / 1.8);
      if (!stageGreeting && now > EV0 + 3.2) {
        this.closeBlessingOverlay();
        return;
      }

      g2.setTransform(1, 0, 0, 1, 0, 0);
      g2.clearRect(dirtyX, dirtyY, dirtyW, dirtyH);

      const bgAlpha = clamp(now / 0.65) * (1 - fade);
      if (bgAlpha > 0) {
        g2.globalAlpha = bgAlpha * (0.55 + 0.45 * fin);
        g2.globalCompositeOperation = 'source-over';
        g2.drawImage(baked.bgCv, Math.round(baked.ox * dpr), Math.round(baked.oy * dpr));
      }

      g2.setTransform(dpr, 0, 0, dpr, 0, 0);
      g2.globalCompositeOperation = 'source-over';
      const leadDelay = stageGreeting ? 0.32 : 0.55;
      for (const it of lay.lines) {
        const f = it.crisp ? 1 : clamp((now - leadDelay - it.t0) / Math.max(0.1, it.t1 - it.t0));
        const a = it.crisp ? clamp((now - it.t0) / 0.55) : clamp((now - leadDelay - it.t0) / 0.35);
        if (a <= 0 || f <= 0) continue;
        g2.save();
        g2.beginPath();
        g2.rect(it.x0 - 24, it.y - it.size * 1.42, (it.x1 - it.x0) * f + 48, it.size * 2.08);
        g2.clip();
        g2.globalAlpha = a * (it.kind === 'title' ? 0.95 : 0.98) * (1 - fade);
        g2.drawImage(baked.textCv, baked.ox, baked.oy, baked.ow, baked.oh);
        g2.restore();
      }

      g2.setTransform(1, 0, 0, 1, 0, 0);
      g2.globalCompositeOperation = 'lighter';
      const sp = this.msgFX.sprite;

      // 关键零卡顿优化：看照片阶段「圣诞快乐！」书写定格后立即固化为单张高精鎏金星尘纹理 + 纯 GPU CSS 呼吸光效，主线程每帧 0.00ms 开销！
      if (stageGreeting && fin >= 1 && now >= lay.end + 1.35) {
        for (let i = 0; i < P.length; i += 10) {
          const p = P[i];
          const sz = p.s * (p.title ? 1.15 : 0.95);
          g2.globalAlpha = p.title ? 0.46 : 0.28;
          g2.drawImage(sp, p.x - sz * 2, p.y - sz * 2, sz * 4, sz * 4);
        }
        g2.globalAlpha = 1;
        g2.globalCompositeOperation = 'source-over';
        this.msgFX.settledStatic = true;
        this.msgFX.tickFn = null;
        cv.classList.add('blessing-static-breathe');
        return;
      }

      const settledStride = fin >= 1 ? 4 : 1;
      for (let i = 0; i < P.length; i += settledStride) {
        const p = P[i];
        const kb = clamp((now - p.dl) / 0.58);
        const k = (now - p.t) / 0.75;
        if (kb <= 0) continue;
        let px;
        let py;
        let sz;
        let a;
        const tw = 0.5 + 0.5 * Math.sin(now * 2.8 + p.tw);
        if (k <= 0) {
          const eb = 1 - Math.pow(1 - kb, 3);
          const dr = Math.max(0, now - p.dl - 0.58);
          px = SX + (p.bx - SX) * eb + Math.sin(now * 1.4 + p.tw) * 4 * dpr;
          py = SY + (p.by - SY) * eb + dr * dr * 5.0 * dpr;
          sz = p.s * (2.4 - kb);
          a = (0.55 + 0.45 * tw) * (kb < 1 ? 1 : 0.75);
        } else {
          const e = k >= 1 ? 1 : 1 - Math.pow(1 - k, 3);
          const fx = SX + (p.bx - SX);
          const fy = SY + (p.by - SY) + Math.pow(Math.max(0, p.t - p.dl - 0.58), 2) * 5.0 * dpr;
          px = fx + (p.x - fx) * e;
          py = fy + (p.y - fy) * e - Math.sin(e * Math.PI) * 26 * dpr;
          sz = p.s * (k < 1 ? 2.1 - 0.9 * e : 0.95 + 0.35 * tw);
          a = k < 1 ? 0.72 + 0.28 * e : p.title ? 0.36 + 0.44 * tw : 0.20 + 0.30 * tw * tw;
        }
        const ke = clamp((now - EV0 - p.ev) / 1.6);
        if (ke > 0) {
          py -= (ke * ke * 88 + ke * 24) * dpr;
          px += Math.sin(p.tw + now * 2.1) * ke * 14 * dpr;
          a *= 1 - ke;
          sz *= 1 + ke * 0.8;
          if (a <= 0) continue;
        }
        a *= 0.88;
        sz *= p.title ? 1.15 : 1.0;
        g2.globalAlpha = Math.min(1, a);
        g2.drawImage(sp, px - sz * 2, py - sz * 2, sz * 4, sz * 4);
      }

      const ln = lay.lines.find((l) => now >= l.t0 && now < l.t1);
      if (ln) {
        const f = (now - ln.t0) / Math.max(0.1, ln.t1 - ln.t0);
        const hx = lerp(ln.x0, ln.x1, f) * dpr;
        const hy = (ln.y - ln.size * 0.35) * dpr + Math.sin(now * 20) * 2 * dpr;
        for (let k = 0; k < 6; k++) {
          const r = (4 + k * 3) * dpr;
          g2.globalAlpha = 0.52 - k * 0.07;
          g2.drawImage(sp, hx - r - k * 5 * dpr * Math.random(), hy - r + (Math.random() - 0.5) * 10 * dpr, r * 2, r * 2);
        }
      }
      g2.globalAlpha = 1;
      g2.globalCompositeOperation = 'source-over';
    };
    this.msgFX.tickFn = frame;
    frame();
  }

  closeBlessingOverlay() {
    const wrap = document.getElementById('blessing-overlay');
    const cv = document.getElementById('blessing-canvas');
    const closeBtn = document.getElementById('blessing-close');
    if (!wrap || !wrap.classList.contains('show')) return;
    this.msgFX.writing = false;
    this.msgFX.settledStatic = false;
    this.msgFX.stageGreeting = false;
    this.msgFX.tickFn = null;
    if (cv) cv.classList.remove('blessing-static-breathe');
    wrap.classList.remove('show', 'stage-greeting');
    if (closeBtn) closeBtn.classList.remove('show');
    cancelAnimationFrame(this.msgFX.raf);
    if (this.msgFX.afterClose) {
      const cb = this.msgFX.afterClose;
      this.msgFX.afterClose = null;
      cb();
    }
  }

  /* ============================================================================
   * 5. 🧸 树前广场 3D 充气照片吉祥物剧场 + 双人社交互动 + 虚线模板对齐工坊
   * ========================================================================== */
  _mascotHomeForSlot(slot, out = new THREE.Vector3()) {
    // 部署在中央圣树南侧迎宾广场弧带 (R = 13.4m ~ 15.2m)，位于环树小火车轨道 (R=10.4m) 外侧，玩家一出生就在眼前！
    const presets = [
      { x: -3.4, z: 13.8 },
      { x: 3.4, z: 13.8 },
      { x: -5.2, z: 12.6 },
      { x: 5.2, z: 12.6 },
      { x: 0.0, z: 14.9 },
      { x: -7.0, z: 11.4 },
      { x: 7.0, z: 11.4 },
    ];
    if (slot < presets.length) {
      const p = presets[slot];
      out.set(p.x, this.sampleGroundHeight(p.x, p.z), p.z);
    } else {
      const j = slot - presets.length;
      const az = ((j % 14) / 14 - 0.5) * 2.1;
      const rad = 14.2 + Math.floor(j / 14) * 1.6;
      const x = Math.sin(az) * rad;
      const z = Math.cos(az) * rad;
      out.set(x, this.sampleGroundHeight(x, z), z);
    }
    return this._sanitizeMascotPos(out);
  }

  _sanitizeMascotPos(v) {
    // 避开小火车铁轨环带 (9.4m ~ 11.5m) 与圣树树冠内部 (< 12.0m 统一推到迎宾外环 >= 12.2m)
    const r = Math.hypot(v.x, v.z);
    if (r < 12.2) {
      const k = 12.2 / Math.max(0.01, r);
      v.x *= k;
      v.z *= k;
    }
    for (const c of this.obstacleCircles) {
      const dx = v.x - c.x;
      const dz = v.z - c.z;
      const d = Math.hypot(dx, dz);
      const minD = c.r + 0.65;
      if (d < minD) {
        const ux = d > 1e-3 ? dx / d : 1;
        const uz = d > 1e-3 ? dz / d : 0;
        v.x = c.x + ux * minD;
        v.z = c.z + uz * minD;
      }
    }
    v.y = this.sampleGroundHeight(v.x, v.z);
    return v;
  }

  async spawnMascot(src, { template = false, id = null, key = null, dropFromSky = true } = {}) {
    if (this.mascots.length >= 24) {
      this.onToast('广场上的吉祥物已经很热闹啦（最多 24 个）');
      return null;
    }
    try {
      let slot = 0;
      while (this.mascots.some((x) => x.slot === slot)) slot++;
      const home = this._mascotHomeForSlot(slot, new THREE.Vector3());
      const m = await createPhotoMascot({
        src,
        template,
        height: 1.72,
        position: home.clone(),
        camera: this.camera,
        dom: this.renderer.domElement,
        groundAt: (x, z) => this.sampleGroundHeight(x, z),
        canInteract: () => this.canMascotInteract() && !document.querySelector('.tm-modal.show'),
        onSound: (k) => this.mascotSnd(k),
      });
      m.id = id;
      m.key = key || id || `mini_${Date.now()}`;
      m.slot = slot;
      m.home = home;
      m.thumb = typeof src === 'string' ? src : src.toDataURL ? src.toDataURL('image/jpeg', 0.78) : '';
      m.setDance(true);
      this.mascotGroup.add(m.group);
      this.mascots.push(m);
      if (dropFromSky) {
        m.launch(
          home.clone().setY(home.y + 11.5 + Math.random() * 2.5),
          new THREE.Vector3((Math.random() - 0.5) * 0.8, -1.2, (Math.random() - 0.5) * 0.8)
        );
      }
      return m;
    } catch (err) {
      console.warn('生成吉祥物失败:', err);
      return null;
    }
  }

  _updateMascotMindsAndPairs(t, dt) {
    const MIND_TABLE = [
      ['dance', 34, 10, 16],
      ['clap', 12, 4.0, 6.5],
      ['plane', 10, 5, 8],
      ['wander', 10, 5, 8],
      ['tantrum', 2, 2.8, 4.0],
      ['scratch', 6, 2.5, 4.0],
      ['angry', 4, 2.8, 4.2],
      ['spread', 10, 4, 6.5],
      ['sit', 6, 5, 8],
      ['idle', 6, 3, 5],
    ];
    const pickMind = (prev) => {
      let tot = 0;
      for (const [k, w] of MIND_TABLE) if (k !== prev) tot += w;
      let r = Math.random() * tot;
      for (const [k, w, a, b] of MIND_TABLE) {
        if (k === prev) continue;
        r -= w;
        if (r <= 0) return [k, a + Math.random() * (b - a)];
      }
      return ['dance', 8];
    };
    const setMind = (m, mode, dur) => {
      m.mind = { mode, until: t + dur };
      m.wander = null;
      if (mode === 'wander') {
        const a = Math.atan2(m.home.x, m.home.z) + (Math.random() < 0.5 ? -1 : 1) * (0.18 + Math.random() * 0.35);
        const rad = 12.6 + Math.random() * 2.8;
        m.wander = this._sanitizeMascotPos(new THREE.Vector3(Math.sin(a) * rad, 0.45, Math.cos(a) * rad));
        m.setMode('idle');
        return;
      }
      const face =
        mode === 'tantrum' ? Math.atan2(-m.pos.x, -m.pos.z) : mode === 'sit' ? Math.atan2(m.pos.x, m.pos.z) : null;
      m.setMode(mode, { face });
    };
    const faceTo = (a, b) => Math.atan2(b.pos.x - a.pos.x, b.pos.z - a.pos.z);

    // 1) 更新双人互动组 (击掌 / 对跳刀马舞 / 你追我跑 / 打滚戳一戳)
    for (const P of [...this.pairs]) {
      const { a, b } = P;
      const el = t - P.t0;
      if (!this.mascots.includes(a) || !this.mascots.includes(b) || a.busy || b.busy) {
        this.pairs.splice(this.pairs.indexOf(P), 1);
        for (const x of [a, b]) {
          if (!x) continue;
          x.pair = null;
          x.wander = null;
          x.speed = 1;
          x.mind = { mode: 'idle', until: t + 1.5 };
          x.setMode('idle');
        }
        continue;
      }
      const near = (x) => !x.wander || Math.hypot(x.pos.x - x.wander.x, x.pos.z - x.wander.z) < 0.35;
      if (P.type === 'chase') {
        b.wander = a.pos.clone();
        if (P.phase === 'run' && (a.pos.distanceTo(b.pos) < 0.85 || el > 6.5)) {
          P.phase = 'caught';
          P.t1 = t;
          a.speed = b.speed = 1;
          a.wander = b.wander = null;
          a.setMode('highfive', { face: faceTo(a, b) });
          b.setMode('highfive', { face: faceTo(b, a) });
        } else if (P.phase === 'run' && near(a)) {
          P.runAng += (Math.random() < 0.5 ? 1 : -1) * 0.45;
          a.wander = this._sanitizeMascotPos(new THREE.Vector3(Math.sin(P.runAng) * 13.8, 0.45, Math.cos(P.runAng) * 13.8));
        }
        if (P.phase === 'caught' && t - P.t1 > 2.6) {
          this.pairs.splice(this.pairs.indexOf(P), 1);
          a.pair = b.pair = null;
          a.mind = { mode: 'dance', until: t + 5 };
          b.mind = { mode: 'dance', until: t + 5 };
          a.setMode('dance');
          b.setMode('dance');
        }
        continue;
      }
      if (P.type === 'poke') {
        if (P.phase === 'walk' && (near(b) || el > 5.5)) {
          P.phase = 'act';
          P.t1 = t;
          b.wander = null;
          b.setMode('poke', { face: faceTo(b, a) });
        }
        if (P.phase === 'act' && t - P.t1 > 4.2) {
          P.phase = 'up';
          P.t2 = t;
          a.setMode('scratch');
          b.setMode('scratch', { face: faceTo(b, a) });
        }
        if (P.phase === 'up' && t - P.t2 > 2.0) {
          this.pairs.splice(this.pairs.indexOf(P), 1);
          a.pair = b.pair = null;
          a.speed = b.speed = 1;
          a.mind = { mode: 'idle', until: t + 2 };
          b.mind = { mode: 'idle', until: t + 2 };
        }
        continue;
      }
      if (P.phase === 'walk' && ((near(a) && near(b)) || el > 6.5)) {
        P.phase = 'act';
        P.t1 = t;
        const fa = faceTo(a, b);
        const fb = faceTo(b, a);
        const mid = a.pos.clone().add(b.pos).multiplyScalar(0.5);
        const dir = b.pos.clone().sub(a.pos).setY(0);
        if (dir.lengthSq() < 1e-4) dir.set(1, 0, 0);
        dir.normalize();
        const gap = P.type === 'highfive' ? 0.48 : 0.78;
        a.wander = mid.clone().addScaledVector(dir, -gap);
        b.wander = mid.clone().addScaledVector(dir, gap);
        a.speed = b.speed = 1.5;
        if (P.type === 'highfive') {
          a.setMode('highfive', { face: fa });
          b.setMode('highfive', { face: fb });
        } else {
          const dt0 = Math.random() * 4;
          a.setMode('dance', { face: fa, danceT: dt0 });
          b.setMode('dance', { face: fb, danceT: dt0 });
        }
      }
      if (P.phase === 'act' && t - P.t1 > (P.type === 'highfive' ? 2.8 : 8.5)) {
        this.pairs.splice(this.pairs.indexOf(P), 1);
        a.pair = b.pair = null;
        a.wander = b.wander = null;
        a.speed = b.speed = 1;
        a.mind = { mode: 'idle', until: t + 2 };
        b.mind = { mode: 'idle', until: t + 2 };
      }
    }

    // 2) 更新每个吉祥物的自主状态与移动避障
    for (const m of this.mascots) {
      if (!m.busy && !m.airborne && !m.pair) {
        const M = (m.mind ||= { until: t + 14 + Math.random() * 8, mode: 'dance' });
        if (t >= M.until) {
          let paired = false;
          if (this.mascots.length > 1 && Math.random() < 0.36) {
            const partner = this.mascots.find(
              (x) => x !== m && !x.pair && !x.busy && !x.airborne && x.pos.distanceTo(m.pos) < 9.5
            );
            if (partner) {
              const pType = ['highfive', 'dance', 'chase', 'poke'][Math.floor(Math.random() * 4)];
              const P = { type: pType, a: m, b: partner, phase: 'walk', t0: t, runAng: Math.atan2(m.pos.x, m.pos.z) };
              m.pair = partner.pair = P;
              m.speed = partner.speed = 1.35;
              m.mind = { mode: 'pair', until: 1e9 };
              partner.mind = { mode: 'pair', until: 1e9 };
              const mid = m.pos.clone().add(partner.pos).multiplyScalar(0.5);
              this._sanitizeMascotPos(mid);
              if (pType === 'chase') {
                m.speed = 2.1;
                partner.speed = 2.35;
                P.phase = 'run';
                P.runAng += 0.55;
                m.wander = this._sanitizeMascotPos(new THREE.Vector3(Math.sin(P.runAng) * 13.8, 0.45, Math.cos(P.runAng) * 13.8));
              } else if (pType === 'poke') {
                setMind(m, 'tantrum', 99);
                m.mind.mode = 'pair';
                m.pair = P;
                partner.wander = m.pos.clone().add(new THREE.Vector3(0.9, 0, 0.3));
              } else {
                m.wander = mid.clone().add(new THREE.Vector3(-0.65, 0, 0));
                partner.wander = mid.clone().add(new THREE.Vector3(0.65, 0, 0));
                m.setMode('idle');
                partner.setMode('idle');
              }
              this.pairs.push(P);
              paired = true;
            }
          }
          if (!paired) {
            const [nextMode, dur] = pickMind(M.mode);
            setMind(m, nextMode, dur);
          }
        } else if (M.mode === 'wander' && m.wander && Math.hypot(m.pos.x - m.wander.x, m.pos.z - m.wander.z) < 0.3 && m.mode !== 'idle') {
          m.setMode('idle');
        }
      }
      if (!m.airborne) {
        m.setHome(m.wander || m.home);
      }
      m.update(t, dt);
      if (!m.airborne && !m.busy) {
        const r = Math.hypot(m.pos.x, m.pos.z);
        if (r < 11.8) {
          const k = 11.8 / Math.max(0.01, r);
          m.pos.x *= k;
          m.pos.z *= k;
        }
      }
    }
  }

  /* ---------- 虚线小人对齐工坊 ---------- */
  openAlignWorkshop(fileOrUrl) {
    const url = typeof fileOrUrl === 'string' ? fileOrUrl : URL.createObjectURL(fileOrUrl);
    const isBlob = typeof fileOrUrl !== 'string';
    const tryLoad = (useCors) => {
      const im = new Image();
      if (!isBlob && useCors) im.crossOrigin = 'anonymous';
      im.onload = () => {
        if (this.AL.revokeOnClose && this.AL.srcUrl) URL.revokeObjectURL(this.AL.srcUrl);
        this.AL.img = im;
        this.AL.srcUrl = url;
        this.AL.revokeOnClose = isBlob;
        this.AL.headOnly = false;
        const headBtn = document.getElementById('al-head-btn');
        if (headBtn) headBtn.classList.remove('active');

        const appSz = getAppSize();
        const maxStageW = Math.max(180, appSz.width - 52);
        this.AL.H = Math.min(appSz.height * 0.46, maxStageW / MASCOT_TEMPLATE.aspect, 410);
        this.AL.W = Math.round(this.AL.H * MASCOT_TEMPLATE.aspect);
        const stage = document.getElementById('al-stage');
        const alImg = document.getElementById('al-img');
        if (stage) {
          stage.style.width = `${this.AL.W}px`;
          stage.style.height = `${this.AL.H}px`;
        }
        this.AL.base = this.AL.H / Math.max(1, im.naturalHeight);
        if (alImg) alImg.src = url;
        this._alDrawTemplate();
        this._alAutoFit();
        // 若上传的是非白底实拍人像/自拍（背景铺满画框），自动开启「只有头像：放进圆圈穿红毛衣」并精准聚焦人脸与头发！
        if (this.AL.isFullPhotoBg) {
          this.AL.headOnly = true;
          if (headBtn) headBtn.classList.add('active');
          this._alHeadFit();
        }
        this._alApply();
        const modal = document.getElementById('mascot-align-modal');
        if (modal) modal.classList.add('show');
      };
      im.onerror = () => {
        if (!isBlob && useCors) tryLoad(false);
        else this.onToast('该图片无法读取，请换一张 JPG/PNG 照片试试');
      };
      im.src = url;
    };
    tryLoad(true);
  }

  _alDrawTemplate() {
    const cv = document.getElementById('al-tpl');
    if (!cv) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    cv.width = this.AL.W * dpr;
    cv.height = this.AL.H * dpr;
    const x = cv.getContext('2d');
    x.scale(dpr, dpr);
    MASCOT_TEMPLATE.path(x, this.AL.W, this.AL.H);
    x.fillStyle = 'rgba(225, 175, 68, 0.14)';
    x.fill();
    x.setLineDash([7, 6]);
    x.lineWidth = 2.2;
    x.strokeStyle = 'rgba(240, 190, 82, 0.95)';
    x.stroke();
    x.setLineDash([]);
    const J = MASCOT_TEMPLATE.joints;
    x.fillStyle = '#f0be52';
    for (const q of [J.shL, J.shR, J.handL, J.handR, J.footL, J.footR]) {
      x.beginPath();
      x.arc(q.x * this.AL.W, q.y * this.AL.H, 4, 0, Math.PI * 2);
      x.fill();
    }
    x.font = 'bold 12px "Microsoft YaHei", sans-serif';
    x.textAlign = 'center';
    x.fillStyle = 'rgba(140, 92, 18, 0.92)';
    x.fillText('大头区', this.AL.W * 0.5, this.AL.H * 0.29);
    x.fillText('左手', this.AL.W * 0.09, this.AL.H * 0.53);
    x.fillText('右手', this.AL.W * 0.91, this.AL.H * 0.53);
    x.fillText('双脚', this.AL.W * 0.5, this.AL.H * 0.965);
  }

  _alAutoFit() {
    const im = this.AL.img;
    if (!im) return;
    const k = 160 / Math.max(im.naturalWidth, im.naturalHeight);
    const w = Math.max(1, Math.round(im.naturalWidth * k));
    const h = Math.max(1, Math.round(im.naturalHeight * k));
    const c = mkCanvas(w, h);
    const x = c.getContext('2d', { willReadFrequently: true });
    x.drawImage(im, 0, 0, w, h);
    const d = x.getImageData(0, 0, w, h).data;
    let x0 = w;
    let x1 = 0;
    let y0 = h;
    let y1 = 0;
    for (let j = 0; j < h; j++) {
      for (let i = 0; i < w; i++) {
        const o = (j * w + i) * 4;
        const mn = Math.min(d[o], d[o + 1], d[o + 2]);
        const mx = Math.max(d[o], d[o + 1], d[o + 2]);
        if (d[o + 3] > 128 && !(mn > 236 && mx - mn < 16)) {
          x0 = Math.min(x0, i);
          x1 = Math.max(x1, i);
          y0 = Math.min(y0, j);
          y1 = Math.max(y1, j);
        }
      }
    }
    const fullBg = x1 <= x0 || (x1 - x0) * (y1 - y0) > w * h * 0.88;
    this.AL.isFullPhotoBg = fullBg;
    if (fullBg) {
      x0 = 0;
      y0 = 0;
      x1 = w;
      y1 = h;
    }
    const fh = (y1 - y0) / k;
    const fcx = (x0 + x1) / 2 / k;
    const fcy = (y0 + y1) / 2 / k;
    this.AL.fb = { fw: (x1 - x0) / k, fh, fcx, fcy };
    this.AL.headBox = detectPortraitHeadBox(im);
    this.AL.s = (this.AL.H * 0.94) / Math.max(1, fh * this.AL.base);
    this.AL.r = 0;
    this.AL.x = (im.naturalWidth / 2 - fcx) * this.AL.base * this.AL.s;
    this.AL.y = (im.naturalHeight / 2 - fcy) * this.AL.base * this.AL.s + this.AL.H * 0.01;
  }

  _alHeadFit() {
    const im = this.AL.img;
    if (!im) return;
    const f = this.AL.headBox || detectPortraitHeadBox(im);
    // 让检测出的【人脸+头发】饱满填满 0.60W × 0.51H 大头椭圆（排除头顶树冠/天空）
    this.AL.s = Math.max(
      (this.AL.H * 0.52) / Math.max(1, f.fh * this.AL.base),
      (this.AL.W * 0.61) / Math.max(1, f.fw * this.AL.base)
    );
    this.AL.r = 0;
    this.AL.x = (im.naturalWidth / 2 - f.fcx) * this.AL.base * this.AL.s;
    this.AL.y = (im.naturalHeight / 2 - f.fcy) * this.AL.base * this.AL.s + this.AL.H * (0.29 - 0.5);
  }

  _alCompose(W, H) {
    const k = W / this.AL.W;
    const c = mkCanvas(W, H);
    const x = c.getContext('2d', { willReadFrequently: true });
    x.fillStyle = '#ffffff';
    x.fillRect(0, 0, W, H);
    x.save();
    if (this.AL.headOnly) {
      x.beginPath();
      x.ellipse(0.5 * W, 0.29 * H, 0.3 * W * 1.03, 0.255 * H * 1.03, 0, 0, Math.PI * 2);
      x.clip();
    }
    x.translate(W / 2 + this.AL.x * k, H / 2 + this.AL.y * k);
    x.rotate((this.AL.r * Math.PI) / 180);
    const sc = this.AL.s * this.AL.base * k;
    x.scale(sc, sc);
    x.drawImage(this.AL.img, -this.AL.img.naturalWidth / 2, -this.AL.img.naturalHeight / 2);
    x.restore();
    return c;
  }

  _alApply() {
    const imEl = document.getElementById('al-img');
    const scEl = document.getElementById('al-scale');
    const rtEl = document.getElementById('al-rot');
    if (!imEl || !this.AL.img) return;
    imEl.style.width = `${this.AL.img.naturalWidth * this.AL.base}px`;
    imEl.style.height = `${this.AL.img.naturalHeight * this.AL.base}px`;
    imEl.style.transform = `translate(-50%, -50%) translate(${this.AL.x}px, ${this.AL.y}px) rotate(${this.AL.r}deg) scale(${this.AL.s})`;
    if (scEl) scEl.value = String(this.AL.s);
    if (rtEl) rtEl.value = String(this.AL.r);

    if (!this.AL.raf) {
      this.AL.raf = requestAnimationFrame(() => {
        this.AL.raf = 0;
        if (!this.AL.img) return;
        const fillCv = document.getElementById('al-fill');
        if (!fillCv) return;
        const W = Math.round(this.AL.W);
        const H = Math.round(this.AL.H);
        fillCv.width = W;
        fillCv.height = H;
        imEl.style.opacity = this.AL.headOnly ? '0' : '1';
        const res = this.AL.headOnly ? fillMascotBody(this._alCompose(W, H), false) : fillMascotBody(this._alCompose(W, H), true);
        if (res) fillCv.getContext('2d').drawImage(res, 0, 0);
      });
    }
  }

  /* ============================================================================
   * 6. ✋ 本机摄像头 AI 手势控制 (MediaPipe Hands 0.10.14)
   * ========================================================================== */
  /* ============================================================================
   * 6. ✋ 零镜头框离线 AI 手势控制（内置本地 MediaPipe 模型 + 支持 PC 与手机 HTTPS 摄像头）
   * ========================================================================== */
  async openGestureGuideOrStart() {
    if (this.HAND.on) {
      this.stopHandGesture();
      return;
    }
    const guide = document.getElementById('gesture-guide-modal');
    const tipEl = document.getElementById('gg-https-tip');
    const httpsBtn = document.getElementById('gg-switch-https');
    const startBtn = document.getElementById('gg-start');

    const secureOk = Boolean(window.isSecureContext && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    if (!secureOk) {
      // 局域网非安全 HTTP 访问时，主动探测内置 :8443 HTTPS 端口并提供一键安全跳转开启手机前置摄像头！
      let targetHttpsUrl = '';
      try {
        const r = await fetch('/__card/ping', { cache: 'no-store' });
        if (r.ok) {
          const j = await r.json();
          if (j && j.httpsPort > 0) {
            const u = new URL(window.location.href);
            u.protocol = 'https:';
            u.port = String(j.httpsPort);
            u.searchParams.set('autoGesture', '1');
            targetHttpsUrl = u.toString();
          }
        }
      } catch (_e) {}
      if (!targetHttpsUrl && window.location.protocol === 'http:') {
        const u = new URL(window.location.href);
        u.protocol = 'https:';
        if (u.port === '8096') u.port = '8443';
        u.searchParams.set('autoGesture', '1');
        targetHttpsUrl = u.toString();
      }
      this._pendingHttpsCameraUrl = targetHttpsUrl;
      if (tipEl) tipEl.style.display = 'block';
      if (httpsBtn) httpsBtn.style.display = targetHttpsUrl ? '' : 'none';
      if (startBtn) startBtn.style.display = 'none';
    } else {
      if (tipEl) tipEl.style.display = 'none';
      if (httpsBtn) httpsBtn.style.display = 'none';
      if (startBtn) startBtn.style.display = '';
    }
    if (guide) guide.classList.add('show');
  }

  async _requestCameraStreamWithFallback() {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      const err = new Error('InsecureContext');
      err.name = 'InsecureContextError';
      throw err;
    }
    const candidates = [
      {
        video: {
          facingMode: { ideal: 'user' },
          width: { ideal: 320 },
          height: { ideal: 240 },
          frameRate: { ideal: 20, max: 24 },
        },
        audio: false,
      },
      { video: { facingMode: 'user' }, audio: false },
      { video: true, audio: false },
    ];
    let lastErr = null;
    for (const c of candidates) {
      try {
        return await navigator.mediaDevices.getUserMedia(c);
      } catch (err) {
        lastErr = err;
        if (err && (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError')) {
          throw err;
        }
      }
    }
    throw lastErr || new Error('CameraUnavailable');
  }

  preloadHandLandmarker() {
    if (this.HAND.workerReady || this.HAND.lmk) return Promise.resolve(true);
    if (this.HAND.lmkPromise) return this.HAND.lmkPromise;
    this.HAND.lmkPromise = (async () => {
      const bundleUrl = new URL('../vendor/mediapipe/vision_bundle.mjs', import.meta.url).href;
      const wasmRoot = new URL('../vendor/mediapipe/wasm', import.meta.url).href;
      const modelPath = new URL('../vendor/mediapipe/hand_landmarker.task', import.meta.url).href;

      // 优先启动独立后台 Web Worker 执行手势 AI 推理，彻底实现主渲染线程 0.0ms 阻塞、零 WebGL 上下文争抢！
      if (
        typeof Worker !== 'undefined' &&
        typeof OffscreenCanvas !== 'undefined' &&
        typeof createImageBitmap === 'function'
      ) {
        const workerOk = await new Promise((resolve) => {
          let settled = false;
          const finish = (ok) => {
            if (settled) return;
            settled = true;
            resolve(ok);
          };
          try {
            const w = new Worker(new URL('./gesture_worker.js?v=38.1', import.meta.url).href);
            const timer = setTimeout(() => {
              try {
                w.terminate();
              } catch (_e) {}
              finish(false);
            }, 6000);

            w.onmessage = (ev) => {
              const d = ev.data;
              if (!d) return;
              if (d.type === 'ready') {
                clearTimeout(timer);
                this.HAND.worker = w;
                this.HAND.workerReady = true;
                this.HAND.workerBusy = false;
                finish(true);
              } else if (d.type === 'init_error') {
                clearTimeout(timer);
                try {
                  w.terminate();
                } catch (_e) {}
                finish(false);
              } else if (d.type === 'landmarks') {
                this.HAND.workerBusy = false;
                if (this.HAND.on) {
                  this._applyHandLandmarks(d.landmarks);
                }
              }
            };
            w.onerror = () => {
              clearTimeout(timer);
              this.HAND.workerBusy = false;
              if (!this.HAND.workerReady) {
                try {
                  w.terminate();
                } catch (_e) {}
                finish(false);
              }
            };
            w.postMessage({
              type: 'init',
              urls: { bundleUrl, wasmRoot, modelPath },
            });
          } catch (_wErr) {
            finish(false);
          }
        });

        if (workerOk) return true;
      }

      // 兼容兜底：若极个别旧版内嵌 WebView 不支持 OffscreenCanvas Worker，则回退至主线程 CPU 模式（避免争抢 WebGL GPU）
      let mp;
      let fbWasm = wasmRoot;
      let fbModel = modelPath;
      try {
        mp = await import('../vendor/mediapipe/vision_bundle.mjs');
      } catch (_localErr) {
        const ver = '0.10.14';
        mp = await import(`https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${ver}/vision_bundle.mjs`);
        fbWasm = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${ver}/wasm`;
        fbModel = 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task';
      }
      const fs = await mp.FilesetResolver.forVisionTasks(fbWasm);
      const mkOpt = (delegate) => ({
        baseOptions: {
          modelAssetPath: fbModel,
          delegate,
        },
        runningMode: 'VIDEO',
        numHands: 1,
      });
      try {
        this.HAND.lmk = await mp.HandLandmarker.createFromOptions(fs, mkOpt('CPU'));
      } catch (_e) {
        this.HAND.lmk = await mp.HandLandmarker.createFromOptions(fs, mkOpt('GPU'));
      }
      return true;
    })().catch((err) => {
      this.HAND.lmkPromise = null;
      throw err;
    });
    return this.HAND.lmkPromise;
  }

  _scheduleSilentGestureRetryOnInteraction() {
    if (this.HAND._retryBound || this.HAND.permissionDenied) return;
    this.HAND._retryBound = true;
    const retryOnce = () => {
      this.HAND._retryBound = false;
      window.removeEventListener('click', retryOnce, false);
      window.removeEventListener('keydown', retryOnce, false);
      setTimeout(() => {
        if (!this.HAND.on && !this.HAND.starting && !this.HAND.permissionDenied) {
          this.startHandGesture({ silentAuto: true });
        }
      }, 80);
    };
    window.addEventListener('click', retryOnce, { once: true, passive: true });
    window.addEventListener('keydown', retryOnce, { once: true });
  }

  async startHandGesture(opts = {}) {
    const silentAuto = Boolean(opts && opts.silentAuto);
    if (this.HAND.on || this.HAND.starting) return this.HAND.on;
    if (!silentAuto) this.HAND.permissionDenied = false;

    const guide = document.getElementById('gesture-guide-modal');
    if (guide && !silentAuto) guide.classList.remove('show');
    const btn = document.getElementById('btn-hand-gesture');
    const btnLbl = document.getElementById('gesture-btn-label');

    if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      if (!silentAuto) {
        await this.openGestureGuideOrStart();
      } else if (this.onGestureStatusChange) {
        this.onGestureStatusChange(false, '✋ 开启隔空手势');
      }
      return false;
    }

    this.HAND.starting = true;
    if (btn) btn.classList.add('active');
    if (btnLbl) btnLbl.textContent = '启动手势…';
    if (this.onGestureStatusChange) this.onGestureStatusChange(false, '✋ 正在连接手势…');

    try {
      // 先轻量获取摄像头流；仅当设备确实拥有可用摄像头且用户已授权时才加载 17MB MediaPipe WASM/模型 Worker（无摄像头设备立省 ~120MB 内存！）
      const stream = await this._requestCameraStreamWithFallback();
      const lmkTask = this.preloadHandLandmarker();
      const video = document.getElementById('gesture-video');
      video.setAttribute('playsinline', '');
      video.setAttribute('webkit-playsinline', 'true');
      video.muted = true;
      video.srcObject = stream;
      try {
        await video.play();
      } catch (_playErr) {
        // 若浏览器在首次交互前暂缓 video.play()，保留 stream 并在首次交互/下一帧自动唤醒播放
        this._scheduleSilentGestureRetryOnInteraction();
      }
      if (!video.videoWidth) {
        await new Promise((res) => {
          const done = () => res();
          video.addEventListener('loadeddata', done, { once: true });
          setTimeout(done, 550);
        });
      }
      this.HAND.stream = stream;
      if (btnLbl) btnLbl.textContent = '加载模型…';

      await lmkTask;

      this.HAND.starting = false;
      this.HAND.permissionDenied = false;
      this.HAND.on = true;
      if (btn) btn.classList.add('active');
      if (btnLbl) btnLbl.textContent = '手势开启中';
      if (this.onGestureStatusChange) this.onGestureStatusChange(true, '✋ 隔空手势已开启');
      if (!silentAuto) {
        this.onToast('✋ 隔空手势已开启（零镜头框）：左右挥手旋转圣树，张掌散开星河，捏合查看照片！');
      }
      return true;
    } catch (err) {
      this.HAND.starting = false;
      const isDenied = Boolean(err && (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError'));
      if (isDenied) {
        this.HAND.permissionDenied = true;
      } else if (silentAuto) {
        this._scheduleSilentGestureRetryOnInteraction();
      }
      console.warn('摄像头手势启动提示:', err);
      this.stopHandGesture(true);
      if (this.onGestureStatusChange) this.onGestureStatusChange(false, '✋ 开启隔空手势');
      if (!silentAuto) {
        if (isDenied) {
          this.onToast('⚠️ 未授予摄像头权限，请在浏览器地址栏允许摄像头访问后再试');
        } else if (!window.isSecureContext) {
          this.onToast('📱 手机浏览器需在 HTTPS 安全连接下开启摄像头，请点击「切换 HTTPS 开启手机摄像头」');
        } else {
          this.onToast('⚠️ 当前设备未检测到可用摄像头，可直接拖拽屏幕或按 [ / ] 键旋转圣树看照片');
        }
      }
      return false;
    }
  }

  stopHandGesture(silent = false) {
    const wasOn = this.HAND.on;
    this.HAND.on = false;
    this.HAND.starting = false;
    this.HAND.stream?.getTracks().forEach((t) => t.stop());
    this.HAND.stream = null;
    const video = document.getElementById('gesture-video');
    if (video) video.srcObject = null;
    this.HAND.ptr.on = false;
    this.HAND.hover = -1;
    this.HAND.palmX = null;
    const btn = document.getElementById('btn-hand-gesture');
    const btnLbl = document.getElementById('gesture-btn-label');
    if (btn) btn.classList.remove('active');
    if (btnLbl) btnLbl.textContent = '手势';
    if (this.onGestureStatusChange) this.onGestureStatusChange(false, '✋ 开启隔空手势');
    document.getElementById('gesture-cursor')?.classList.remove('show');
    document.getElementById('gesture-box')?.classList.remove('show');
    if (wasOn && !silent) this.onToast('✋ 已关闭隔空手势识别');
  }

  _classifyHand(lm) {
    const d = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, (a.z - b.z) * 0.6);
    const w = lm[0];
    const palm = d(w, lm[9]) || 1e-3;
    const ext = [8, 12, 16, 20].map((i) => d(w, lm[i]) > d(w, lm[i - 2]) * 1.1);
    const n = ext.filter(Boolean).length;
    const pinch = d(lm[4], lm[8]) / palm;
    const idxReach = d(w, lm[8]) / palm;
    if (n === 0 && idxReach < 1.35) return 'fist';
    if (pinch < 0.33 && idxReach > 1.05) return 'pinch';
    if (n >= 4 && pinch > 0.5) return 'open';
    if (n === 0) return 'fist';
    if (ext[0] && !ext[1] && !ext[2] && !ext[3]) return 'point';
    return 'none';
  }

  _photoIndexNearScreen(sx, sy, maxDist = 110) {
    const { width, height } = getAppSize();
    this._ndc.set((sx / Math.max(1, width)) * 2 - 1, -(sy / Math.max(1, height)) * 2 + 1);
    this._ray.setFromCamera(this._ndc, this.camera);
    const hit = this._ray.intersectObjects(this.photoClickMeshes, false)[0];
    if (hit && hit.object.userData.treePhotoIndex !== undefined) return hit.object.userData.treePhotoIndex;

    let best = -1;
    let bestD = maxDist;
    this.photos.forEach((p, i) => {
      if (!p.pivot.visible) return;
      p.pivot.getWorldPosition(this._v3);
      if (this.SC.e < 0.5) {
        const dot = this._v3.x * (this.camera.position.x - this._v3.x) + this._v3.z * (this.camera.position.z - this._v3.z);
        if (dot <= 0) return;
      }
      this._v3.project(this.camera);
      if (this._v3.z > 1 || this._v3.z < -1) return;
      const px = ((this._v3.x + 1) / 2) * width;
      const py = ((1 - this._v3.y) / 2) * height;
      const dist = Math.hypot(px - sx, py - sy);
      if (dist < bestD) {
        bestD = dist;
        best = i;
      }
    });
    return best;
  }

  _mapLandmarkUV(pt, video) {
    // 当手机开启自动 90° 横屏 (force-mobile-landscape) 且前置镜头为竖屏帧时，将镜头坐标精确映射至横握视野！
    if (isForcedLandscape() && video && video.videoHeight > video.videoWidth) {
      return { u: pt.y, v: pt.x };
    }
    return { u: 1 - pt.x, v: pt.y };
  }

  _updateHandGesture(dt = 0.016) {
    if (!this.HAND.on) return;

    // 在主循环每帧仅做纯数值指数平滑 + GPU translate3d 变换，0 布局重排、0 阻塞！
    if (this.HAND.ptr.on && Number.isFinite(this.HAND.targetX) && Number.isFinite(this.HAND.targetY)) {
      const kCur = 1 - Math.exp(-22 * dt);
      this.HAND.cur.x = lerp(this.HAND.cur.x, this.HAND.targetX, kCur);
      this.HAND.cur.y = lerp(this.HAND.cur.y, this.HAND.targetY, kCur);
      this.HAND.ptr.x = this.HAND.cur.x;
      this.HAND.ptr.y = this.HAND.cur.y;
      this._updateGazeCursorUI(false);
    }

    const nowMs = performance.now();
    // 开场星核聚树 (tree_genesis) 与万粒星尘展开全园 (world_unfold) 期间不抢占视频帧拷贝与 AI 推理，确保粒子动画 100% 满帧丝滑！
    const gd = window.__genesisDirector;
    if (gd && gd.active && (gd.phase === 'tree_genesis' || gd.phase === 'world_unfold')) {
      if (this.HAND.ptr.on) {
        this.HAND.ptr.on = false;
        this._updateGazeCursorUI(false);
      }
      return;
    }

    const dom = this._getHandDom();
    const inGenesisStage = document.body.classList.contains('genesis-intro-playing');
    const lbOpen = Boolean(dom.lightbox?.classList.contains('show'));
    const camDistSq = this.camera.position.x * this.camera.position.x + this.camera.position.z * this.camera.position.z;
    // 智能场景感知节流：散开/合拢高负载过渡期平滑降频至 11Hz 保 60FPS 粒子丝滑；赏树控手 17Hz 配合 60fps 指数平滑光标；远离圣树 4Hz 超低功耗待机！
    const activeTreeFocus = inGenesisStage || lbOpen || this.SC.e > 0.02 || this.HAND.ptr.on || camDistSq < 34 * 34;
    const minIntervalMs = this.isScatterTransitioning() ? 90 : activeTreeFocus ? 58 : 240;
    if (nowMs - (this.HAND.lastInferMs || 0) < minIntervalMs) return;

    const video = dom.video;
    if (!video) return;
    if (video.paused && this.HAND.stream) {
      video.play().catch(() => {});
    }
    if (video.readyState < 2 || video.currentTime === this.HAND.lastVideoT) return;

    // 路径 A：独立后台 Web Worker 异步零拷贝 192×144 ImageBitmap 推理（像素量比 256×192 直降 44%，单帧推理提速 1.7x！）
    if (this.HAND.workerReady && this.HAND.worker) {
      if (this.HAND.workerBusy) return;
      this.HAND.workerBusy = true;
      this.HAND.lastInferMs = nowMs;
      this.HAND.lastVideoT = video.currentTime;
      const portraitSrc = video.videoHeight > video.videoWidth;
      const bmpW = portraitSrc ? 144 : 192;
      const bmpH = portraitSrc ? 192 : 144;
      createImageBitmap(video, { resizeWidth: bmpW, resizeHeight: bmpH, resizeQuality: 'low' })
        .then((bmp) => {
          if (!this.HAND.on || !this.HAND.worker) {
            bmp.close();
            this.HAND.workerBusy = false;
            return;
          }
          this.HAND.worker.postMessage({ type: 'frame', bitmap: bmp, timestamp: Math.round(nowMs) }, [bmp]);
        })
        .catch(() => {
          this.HAND.workerBusy = false;
        });
      return;
    }

    // 路径 B：降级兜底主线程推理
    if (!this.HAND.lmk) return;
    this.HAND.lastInferMs = nowMs;
    this.HAND.lastVideoT = video.currentTime;
    try {
      const res = this.HAND.lmk.detectForVideo(video, nowMs);
      this._applyHandLandmarks(res && res.landmarks ? res.landmarks[0] : null);
    } catch (_e) {}
  }

  _applyHandLandmarks(lm) {
    const nowMs = performance.now();
    const inferDt = clamp((nowMs - (this.HAND.lastApplyMs || nowMs - 58)) * 0.001, 0.02, 0.12);
    this.HAND.lastApplyMs = nowMs;

    const dom = this._getHandDom();
    const video = dom.video;
    const lbOpen = Boolean(dom.lightbox?.classList.contains('show'));
    const blessingEl = dom.blessing;
    const msgOpen = Boolean(blessingEl?.classList.contains('show') && !blessingEl?.classList.contains('stage-greeting'));
    const inGenesisStage = document.body.classList.contains('genesis-intro-playing');

    const btnLbl = dom.btnLbl;
    if (!lm) {
      this.HAND.cand = '';
      this.HAND.stable = 0;
      this.HAND.palmX = null;
      this.HAND.palmSmoothX = null;
      this.HAND.ptr.on = false;
      if (btnLbl) btnLbl.textContent = '手势开启中';
      this._updateGazeCursorUI(true);
      return;
    }
    this.HAND.lastActiveMs = nowMs;

    const pr =
      Math.hypot(lm[4].x - lm[8].x, lm[4].y - lm[8].y) /
      (Math.hypot(lm[0].x - lm[9].x, lm[0].y - lm[9].y) || 1e-3);
    const tipRaw = pr < 0.6 ? { x: (lm[4].x + lm[8].x) * 0.5, y: (lm[4].y + lm[8].y) * 0.5 } : lm[8];
    const tipUV = this._mapLandmarkUV(tipRaw, video);
    const { width: appW, height: appH } = getAppSize();
    const cx = tipUV.u * appW;
    const cy = tipUV.v * appH;
    if (!this.HAND.ptr.on) {
      this.HAND.cur.x = cx;
      this.HAND.cur.y = cy;
    }
    this.HAND.targetX = cx;
    this.HAND.targetY = cy;
    this.HAND.ptr.x = this.HAND.cur.x;
    this.HAND.ptr.y = this.HAND.cur.y;
    this.HAND.ptr.on = !lbOpen;
    this.HAND.pinchP = clamp((1 - pr) / (1 - 0.33));

    const cls = this._classifyHand(lm);
    if (cls === this.HAND.cand) this.HAND.stable++;
    else {
      this.HAND.cand = cls;
      this.HAND.stable = 1;
    }

    if (this.HAND.stable >= 3 && cls !== this.HAND.label) {
      this.HAND.label = cls;
      if (cls === 'open') {
        if (!lbOpen) this.toggleScatter(true, inGenesisStage);
      } else if (cls === 'fist') {
        if (lbOpen) this.closeLightbox();
        else if (msgOpen) this.closeBlessingOverlay();
        else this.toggleScatter(false, inGenesisStage);
      } else if (cls === 'pinch' && nowMs - this.HAND.pinchAt > 850) {
        if (lbOpen) {
          this.HAND.pinchAt = nowMs;
          this.closeLightbox();
        } else {
          // 防误触保护：仅当用户正在面向/靠近圣诞树（或处于开场相册/星河散开态），且手指光标确实悬停对准树上某张照片时才捏合放大，彻底杜绝背景噪点或游玩其他设施时自发弹出照片灯箱！
          const otherModalOpen = Boolean(document.querySelector('.tm-modal.show')) || msgOpen;
          const camDistSq = this.camera.position.x * this.camera.position.x + this.camera.position.z * this.camera.position.z;
          const canPinchPhotos = !otherModalOpen && (inGenesisStage || this.SC.e > 0.15 || camDistSq < 34 * 34);
          if (canPinchPhotos) {
            const hi = this._photoIndexNearScreen(this.HAND.cur.x, this.HAND.cur.y, 128);
            if (hi >= 0) {
              this.HAND.pinchAt = nowMs;
              this.openLightbox(hi, true);
            }
          }
        }
      }
    }

    // 👋 向左/向右挥手：未打开大图时丝滑旋转圣树与悬浮拍立得星河；打开大图时直接隔空左右翻看上/下一张照片！
    const palmRaw = { x: lm[0].x * 0.35 + lm[9].x * 0.65, y: lm[0].y * 0.35 + lm[9].y * 0.65 };
    const hxRaw = this._mapLandmarkUV(palmRaw, video).u;
    const hx = this.HAND.palmSmoothX === null || this.HAND.palmSmoothX === undefined ? hxRaw : lerp(this.HAND.palmSmoothX, hxRaw, 0.45);
    this.HAND.palmSmoothX = hx;
    if (cls !== 'fist' && (lbOpen || this.HAND.pinchP < 0.62)) {
      if (this.HAND.palmX !== null) {
        const dx = hx - this.HAND.palmX;
        if (lbOpen) {
          if (Math.abs(dx) > 0.028 && nowMs - (this.HAND.lastLbSwipeMs || 0) > 460 && this.photos.length > 1) {
            this.HAND.lastLbSwipeMs = nowMs;
            this.showLightboxPhoto(this.lbIndex + (dx < 0 ? 1 : -1));
          }
        } else if (Math.abs(dx) > 0.0028 && Math.abs(dx) < 0.18) {
          this.waveTreeBy(dx * 5.6, inferDt);
          if (Math.abs(dx) > 0.0055) {
            this.HAND.waveLabelUntil = nowMs + 420;
            this.HAND.waveDir = dx > 0 ? 1 : -1;
          }
        }
      }
      this.HAND.palmX = hx;
    } else {
      this.HAND.palmX = null;
      this.HAND.palmSmoothX = null;
    }

    if (btnLbl) {
      if (nowMs < (this.HAND.waveLabelUntil || 0)) {
        btnLbl.textContent = this.HAND.waveDir > 0 ? '挥手转树 →' : '← 挥手转树';
      } else if (this.HAND.label === 'open') {
        btnLbl.textContent = '星河已散开';
      } else if (this.HAND.label === 'fist') {
        btnLbl.textContent = '圣树已合拢';
      } else {
        btnLbl.textContent = '手势开启中';
      }
    }

    this._updateGazeCursorUI(true);
  }

  _updateGazeCursorUI(forceRaycast = false) {
    const dom = this._getHandDom();
    const cur = dom.cur;
    const box = dom.box;
    if (!cur || !box) return;
    const on = this.HAND.ptr.on;
    cur.classList.toggle('show', on);
    if (!on) {
      box.classList.remove('show');
      this.HAND.hover = -1;
      return;
    }

    const nowMs = performance.now();
    const moved =
      Math.abs(this.HAND.ptr.x - this.HAND.lastHoverX) > 2.5 ||
      Math.abs(this.HAND.ptr.y - this.HAND.lastHoverY) > 2.5;
    if (forceRaycast || (moved && nowMs - this.HAND.lastHoverMs > 55)) {
      this.HAND.lastHoverMs = nowMs;
      this.HAND.lastHoverX = this.HAND.ptr.x;
      this.HAND.lastHoverY = this.HAND.ptr.y;
      this.HAND.hover = this._photoIndexNearScreen(this.HAND.ptr.x, this.HAND.ptr.y);
      cur.classList.toggle('hot', this.HAND.hover >= 0);

      if (this.HAND.hover < 0 || !this.photos[this.HAND.hover]) {
        box.classList.remove('show');
      } else {
        const { width, height } = getAppSize();
        const fr = this.photos[this.HAND.hover].front;
        const gp = fr.geometry.parameters;
        let x0 = 1e9;
        let y0 = 1e9;
        let x1 = -1e9;
        let y1 = -1e9;
        for (let k = 0; k < 4; k++) {
          this._v3.set((k & 1 ? 0.5 : -0.5) * gp.width, (k & 2 ? 0.5 : -0.5) * gp.height, 0);
          fr.localToWorld(this._v3).project(this.camera);
          const sx = ((this._v3.x + 1) / 2) * width;
          const sy = ((1 - this._v3.y) / 2) * height;
          x0 = Math.min(x0, sx);
          x1 = Math.max(x1, sx);
          y0 = Math.min(y0, sy);
          y1 = Math.max(y1, sy);
        }
        const pad = 6;
        const bw = Math.max(24, x1 - x0 + pad * 2);
        const bh = Math.max(24, y1 - y0 + pad * 2);
        // 100% GPU 合成层缩放平移，零 width/height 写入、零浏览器 Layout Reflow！
        box.style.transform = `translate3d(${(x0 - pad).toFixed(1)}px, ${(y0 - pad).toFixed(1)}px, 0) scale(${(bw * 0.01).toFixed(3)}, ${(bh * 0.01).toFixed(3)})`;
        box.classList.add('show');
      }
    }

    const curScale = this.HAND.hover >= 0 ? 1.25 : 1.0;
    cur.style.transform = `translate3d(${this.HAND.ptr.x.toFixed(1)}px, ${this.HAND.ptr.y.toFixed(1)}px, 0) scale(${curScale})`;
  }

  /* ============================================================================
   * 7. 鼠标射线查询（供 main.js 悬停提示与点击调用）
   * ========================================================================== */
  intersectInteractive(raycaster) {
    // 1) 优先检测树上或星云中的拍立得照片
    const pHit = raycaster.intersectObjects(this.photoClickMeshes, false)[0];
    if (pHit && pHit.object.userData.treePhotoIndex !== undefined) {
      return { kind: 'tree_photo', index: pHit.object.userData.treePhotoIndex, distance: pHit.distance };
    }
    // 2) 检测树下礼盒（触发星光写字祝福）
    if (this.SC.e < 0.65) {
      const gHit = raycaster.intersectObjects(this.giftClickMeshes, false)[0];
      if (gHit) {
        return { kind: 'blessing_gift', distance: gHit.distance };
      }
    }
    return null;
  }

  hasBusyMascot() {
    return this.mascots.some((m) => m.busy);
  }

  /* ============================================================================
   * 8. 照片与吉祥物管理面板 + UI 事件绑定
   * ========================================================================== */
  openManageModal(defaultTab = 'photos') {
    this._mgTab = defaultTab;
    this._renderManageLists();
    this._switchManageTab(this._mgTab);
    document.getElementById('tree-manage-modal')?.classList.add('show');
  }

  _switchManageTab(tab) {
    this._mgTab = tab;
    document.querySelectorAll('.tm-tab-btn').forEach((b) => b.classList.toggle('active', b.dataset.tab === tab));
    const pGrid = document.getElementById('mg-photos-grid');
    const mGrid = document.getElementById('mg-mascots-grid');
    if (pGrid) pGrid.hidden = tab !== 'photos';
    if (mGrid) mGrid.hidden = tab !== 'mascots';
  }

  _renderManageLists() {
    const pGrid = document.getElementById('mg-photos-grid');
    const mGrid = document.getElementById('mg-mascots-grid');
    if (!pGrid || !mGrid) return;
    pGrid.textContent = '';
    mGrid.textContent = '';

    const mkTile = (src, tag, onClickImg, onDelete) => {
      const d = document.createElement('div');
      d.className = 'tm-grid-item';
      if (onClickImg) d.onclick = onClickImg;
      const im = document.createElement('img');
      im.src = src;
      im.alt = '';
      d.appendChild(im);
      if (tag) {
        const sp = document.createElement('span');
        sp.className = 'tm-grid-tag';
        sp.textContent = tag;
        d.appendChild(sp);
      }
      const del = document.createElement('button');
      del.className = 'tm-grid-del';
      del.textContent = '×';
      del.title = '删除';
      del.onclick = (e) => {
        e.stopPropagation();
        onDelete();
      };
      d.appendChild(del);
      return d;
    };

    const mkAddBtn = (label, onClick) => {
      const b = document.createElement('button');
      b.className = 'tm-grid-add';
      b.innerHTML = `<span>＋</span><small>${label}</small>`;
      b.onclick = onClick;
      return b;
    };

    this.photoItems.forEach((it, idx) => {
      pGrid.appendChild(
        mkTile(
          this._resolveItemSrc(it),
          it.user ? '我的照片' : it.demo ? '节日示例' : '默认留影',
          () => {
            document.getElementById('tree-manage-modal')?.classList.remove('show');
            this.openLightbox(idx);
          },
          async () => {
            this.photoItems.splice(idx, 1);
            it.tex?.dispose();
            this.layoutPhotos();
            if (it.user && it.id) await treeDB.del(it.id);
            else await treeDB.put({ id: `hide:${it.key}`, kind: 'hide', key: it.key });
            this._renderManageLists();
            this.onToast('已从圣诞树取下该照片');
          }
        )
      );
    });
    pGrid.appendChild(mkAddBtn('上传挂树照片', () => document.getElementById('tree-photo-input')?.click()));

    this.mascots.forEach((m) => {
      mGrid.appendChild(
        mkTile(
          m.thumb || `./assets/santa_mini.jpg${this.assetVer}`,
          m.id ? '自制吉祥物' : '乐园吉祥物',
          () => {
            document.getElementById('tree-manage-modal')?.classList.remove('show');
            m.tap();
          },
          async () => {
            const idx = this.mascots.indexOf(m);
            if (idx >= 0) this.mascots.splice(idx, 1);
            m.destroy();
            if (m.id) await treeDB.del(m.id);
            else await treeDB.put({ id: `hide:${m.key}`, kind: 'hide', key: m.key });
            this._renderManageLists();
            this.onToast('已移除该 3D 吉祥物');
          }
        )
      );
    });
    mGrid.appendChild(
      mkAddBtn('新做 3D 吉祥物', () => {
        document.getElementById('tree-manage-modal')?.classList.remove('show');
        document.getElementById('mascot-file-input')?.click();
      })
    );

    const phCnt = document.getElementById('mg-photo-cnt');
    const miCnt = document.getElementById('mg-mascot-cnt');
    if (phCnt) phCnt.textContent = `${this.photoItems.length}`;
    if (miCnt) miCnt.textContent = `${this.mascots.length}`;
  }

  _bindDomUI() {
    // 1) 顶部栏与圣诞树工坊按钮
    const btnTreePhoto = document.getElementById('btn-tree-photos');
    const btnScatter = document.getElementById('btn-tree-scatter');
    const btnAddMascot = document.getElementById('btn-add-mascot');
    const btnBlessing = document.getElementById('btn-tree-blessing');
    const btnGesture = document.getElementById('btn-hand-gesture');

    const treePhotoInput = document.getElementById('tree-photo-input');
    const mascotFileInput = document.getElementById('mascot-file-input');

    btnTreePhoto?.addEventListener('click', () => this.openManageModal('photos'));
    btnScatter?.addEventListener('click', () => this.toggleScatter());
    btnAddMascot?.addEventListener('click', () => mascotFileInput?.click());
    btnBlessing?.addEventListener('click', () => {
      if (document.body.classList.contains('genesis-intro-playing')) return;
      this.closeBlessingOverlay();
      this.openBlessingEditor();
    });
    btnGesture?.addEventListener('click', () => {
      this.openGestureGuideOrStart();
    });
    this._syncBlessingHudBadge();

    treePhotoInput?.addEventListener('change', async (e) => {
      const files = [...(e.target.files || [])];
      e.target.value = '';
      if (!files.length) return;
      await this.addUserPhotosFromFiles(files);
      if (document.getElementById('tree-manage-modal')?.classList.contains('show')) {
        this._renderManageLists();
      }
    });

    mascotFileInput?.addEventListener('change', (e) => {
      const f = e.target.files && e.target.files[0];
      e.target.value = '';
      if (f) this.openAlignWorkshop(f);
    });

    // 2) 拍立得查看器事件（含手机左右滑切图手势）
    if (this.isShareViewer) {
      const mkMascotBtn = document.getElementById('lb-make-mascot');
      if (mkMascotBtn) mkMascotBtn.style.display = 'none';
    }
    document.getElementById('lb-close')?.addEventListener('click', () => this.closeLightbox());
    document.getElementById('lb-prev')?.addEventListener('click', () => this.showLightboxPhoto(this.lbIndex - 1));
    document.getElementById('lb-next')?.addEventListener('click', () => this.showLightboxPhoto(this.lbIndex + 1));
    document.getElementById('lb-make-mascot')?.addEventListener('click', () => {
      const cur = this.photos[this.lbIndex];
      this.closeLightbox();
      if (cur) this.openAlignWorkshop(cur.src || this._resolveItemSrc(cur.item));
    });
    const lbModal = document.getElementById('photo-lightbox');
    if (lbModal) {
      let swipeX0 = null;
      let swipeY0 = null;
      lbModal.addEventListener('pointerdown', (e) => {
        const pt = toAppCoords(e.clientX, e.clientY);
        swipeX0 = pt.x;
        swipeY0 = pt.y;
      });
      lbModal.addEventListener('pointerup', (e) => {
        if (swipeX0 !== null && swipeY0 !== null) {
          const pt = toAppCoords(e.clientX, e.clientY);
          const dx = pt.x - swipeX0;
          const dy = pt.y - swipeY0;
          if (Math.abs(dx) > 42 && Math.abs(dx) > Math.abs(dy) * 1.3 && this.photos.length > 1) {
            this.showLightboxPhoto(this.lbIndex + (dx < 0 ? 1 : -1));
            swipeX0 = null;
            return;
          }
        }
        swipeX0 = null;
        if (e.target.id === 'photo-lightbox') this.closeLightbox();
      });
    }

    // 3) 星光祝福关闭与编辑弹窗（完全展开场景后可随时修改祝福语文字）
    document.getElementById('blessing-close')?.addEventListener('click', () => this.closeBlessingOverlay());
    document.getElementById('blessing-edit-open')?.addEventListener('click', () => {
      if (document.body.classList.contains('genesis-intro-playing')) return;
      this.closeBlessingOverlay();
      this.openBlessingEditor();
    });
    const closeEditModal = () => {
      document.getElementById('blessing-edit-modal')?.classList.remove('show');
    };
    document.getElementById('ed-cancel')?.addEventListener('click', closeEditModal);
    document.getElementById('ed-close-x')?.addEventListener('click', closeEditModal);
    document.getElementById('ed-preview-btn')?.addEventListener('click', () => {
      closeEditModal();
      this.openBlessingOverlay({ stageGreeting: false });
    });
    document.getElementById('blessing-edit-form')?.addEventListener('submit', (e) => {
      e.preventDefault();
      const next = {
        title: document.getElementById('ed-title').value.trim() || '圣诞快乐！',
        to: document.getElementById('ed-to').value.trim(),
        message: document.getElementById('ed-msg').value.replace(/\r/g, '').trim(),
        from: document.getElementById('ed-from').value.trim(),
        date: document.getElementById('ed-date').value.trim(),
      };
      this.saveBlessingText(next);
      closeEditModal();
      this.onToast(`💌 祝福语已更新为「${this.cardData.title}」！正在为你点亮星光粒子书写…`);
      setTimeout(() => this.openBlessingOverlay({ stageGreeting: false }), 120);
    });

    // 4) 管理弹窗标签与上传快捷按钮
    document.querySelectorAll('.tm-tab-btn').forEach((b) => {
      b.addEventListener('click', () => this._switchManageTab(b.dataset.tab));
    });
    document.getElementById('mg-close')?.addEventListener('click', () => {
      document.getElementById('tree-manage-modal')?.classList.remove('show');
    });
    document.getElementById('mg-upload-photo-btn')?.addEventListener('click', () => treePhotoInput?.click());
    document.getElementById('mg-upload-mascot-btn')?.addEventListener('click', () => {
      document.getElementById('tree-manage-modal')?.classList.remove('show');
      mascotFileInput?.click();
    });
    document.getElementById('mg-edit-blessing-btn')?.addEventListener('click', () => {
      document.getElementById('tree-manage-modal')?.classList.remove('show');
      this.openBlessingEditor();
    });

    // 5) 虚线小人对齐工坊拖拽/缩放/旋转/生成
    const stage = document.getElementById('al-stage');
    if (stage) {
      stage.addEventListener('pointerdown', (e) => {
        stage.setPointerCapture(e.pointerId);
        const ap = toAppCoords(e.clientX, e.clientY);
        this.AL.ptrs.set(e.pointerId, { x: ap.x, y: ap.y });
        if (this.AL.ptrs.size === 2) {
          const [a, b] = [...this.AL.ptrs.values()];
          this.AL.pinch = {
            d: Math.hypot(a.x - b.x, a.y - b.y),
            a: Math.atan2(b.y - a.y, b.x - a.x),
            s: this.AL.s,
            r: this.AL.r,
          };
        }
      });
      stage.addEventListener('pointermove', (e) => {
        const p = this.AL.ptrs.get(e.pointerId);
        if (!p) return;
        const ap = toAppCoords(e.clientX, e.clientY);
        if (this.AL.ptrs.size === 1) {
          this.AL.x += ap.x - p.x;
          this.AL.y += ap.y - p.y;
        }
        p.x = ap.x;
        p.y = ap.y;
        if (this.AL.ptrs.size === 2 && this.AL.pinch) {
          const [a, b] = [...this.AL.ptrs.values()];
          this.AL.s = clamp((this.AL.pinch.s * Math.hypot(a.x - b.x, a.y - b.y)) / Math.max(1, this.AL.pinch.d), 0.15, 6);
          this.AL.r = clamp(this.AL.pinch.r + ((Math.atan2(b.y - a.y, b.x - a.x) - this.AL.pinch.a) * 180) / Math.PI, -45, 45);
        }
        this._alApply();
      });
      const up = (e) => {
        this.AL.ptrs.delete(e.pointerId);
        if (this.AL.ptrs.size < 2) this.AL.pinch = null;
      };
      stage.addEventListener('pointerup', up);
      stage.addEventListener('pointercancel', up);
      stage.addEventListener(
        'wheel',
        (e) => {
          e.preventDefault();
          this.AL.s = clamp(this.AL.s * Math.exp(-e.deltaY * 0.0015), 0.15, 6);
          this._alApply();
        },
        { passive: false }
      );
    }
    document.getElementById('al-scale')?.addEventListener('input', (e) => {
      this.AL.s = +e.target.value;
      this._alApply();
    });
    document.getElementById('al-rot')?.addEventListener('input', (e) => {
      this.AL.r = +e.target.value;
      this._alApply();
    });
    document.getElementById('al-head-btn')?.addEventListener('click', (e) => {
      this.AL.headOnly = !this.AL.headOnly;
      e.currentTarget.classList.toggle('active', this.AL.headOnly);
      if (this.AL.headOnly) this._alHeadFit();
      else this._alAutoFit();
      this._alApply();
    });
    document.getElementById('al-cancel')?.addEventListener('click', () => {
      document.getElementById('mascot-align-modal')?.classList.remove('show');
    });
    document.getElementById('al-ok')?.addEventListener('click', async () => {
      if (!this.AL.img) return;
      if (!this.AL.headOnly && isTorsoMostlyEmpty(this._alCompose(150, 200))) {
        this.AL.headOnly = true;
      }
      const composed = this._alCompose(480, 640);
      fillMascotBody(composed, false);
      document.getElementById('mascot-align-modal')?.classList.remove('show');
      const id = `mini_${Date.now()}`;
      const m = await this.spawnMascot(composed, { template: true, id, key: id, dropFromSky: true });
      if (m) {
        const fullJpg = composed.toDataURL('image/jpeg', 0.88);
        m.fullDataUrl = fullJpg;
        await treeDB.put({ id, kind: 'mini', src: fullJpg });
        this.onToast('🧸 3D 吉祥物从天而降啦！点它会空翻蹦跳，按住能拎到半空！');
      }
    });

    // 6) 手势说明弹窗 & 局域网手机一键切换 HTTPS 安全连接
    document.getElementById('gg-start')?.addEventListener('click', () => this.startHandGesture());
    document.getElementById('gg-switch-https')?.addEventListener('click', () => {
      if (this._pendingHttpsCameraUrl) {
        window.location.href = this._pendingHttpsCameraUrl;
      }
    });
    document.getElementById('gg-cancel')?.addEventListener('click', () => {
      document.getElementById('gesture-guide-modal')?.classList.remove('show');
    });

    // 7) 键盘支持 (Lightbox 左右切换、[ ] 旋转圣树 & Esc 关闭)
    window.addEventListener('keydown', (e) => {
      const tag = (e.target && e.target.tagName) || '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      const lbOpen = document.getElementById('photo-lightbox')?.classList.contains('show');
      if (lbOpen) {
        if (e.key === 'ArrowLeft') this.showLightboxPhoto(this.lbIndex - 1);
        else if (e.key === 'ArrowRight') this.showLightboxPhoto(this.lbIndex + 1);
        else if (e.key === 'Escape') this.closeLightbox();
        return;
      }
      if (e.key === '[' || e.key === ']') {
        if (!document.querySelector('.tm-modal.show')) {
          this.waveTreeBy(e.key === ']' ? 0.45 : -0.45, 0.05);
        }
        return;
      }
      if (e.key === 'Escape') {
        if (!this.msgFX.stageGreeting) {
          this.closeBlessingOverlay();
        }
        document.querySelectorAll('.tm-modal.show').forEach((el) => el.classList.remove('show'));
      }
    });
  }

  openBlessingEditor() {
    if (document.body.classList.contains('genesis-intro-playing')) return;
    const C = this.cardData;
    const modal = document.getElementById('blessing-edit-modal');
    if (!modal) return;
    const titleInput = document.getElementById('ed-title');
    if (titleInput) titleInput.value = C.title || 'Merry Christmas';
    document.getElementById('ed-to').value = C.to || '';
    document.getElementById('ed-msg').value = C.message || '';
    document.getElementById('ed-from').value = C.from || '';
    document.getElementById('ed-date').value = C.date || '';
    modal.classList.add('show');
    setTimeout(() => {
      try {
        titleInput?.focus();
        titleInput?.select();
      } catch (_e) {}
    }, 40);
  }

  /* ============================================================================
   * 9. 每帧主更新入口
   * ========================================================================== */
  update(dt, elapsed) {
    if (Math.abs(this.treeSpinVel) > 1e-4) {
      this.treeYaw += this.treeSpinVel * dt;
      this.treeSpinVel *= Math.exp(-3.0 * dt);
    } else {
      this.treeSpinVel = 0;
    }
    if (this.treeSpinGroup) {
      this.treeSpinGroup.rotation.y = this.treeYaw;
    }
    this._updateScatterAndPhotos(elapsed, dt);
    if (!this.mascotGroup || this.mascotGroup.visible) {
      this._updateMascotMindsAndPairs(elapsed, dt);
    }
    if (this.msgFX && this.msgFX.writing && this.msgFX.tickFn) {
      this.msgFX.tickFn();
    }
    this._updateHandGesture(dt);
  }
}
