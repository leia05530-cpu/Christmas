/**
 * 极光圣诞夜 · 暖冬五幕物语与六大真物理 3D 趣味玩具互动系统 (cozy_story.js v36.4)
 * 核心设计原则（彻底摒弃“锁死视角 + 隐藏角色 + 点网页菜单”的人机感）：
 * 1. 全程保留主角可见与 360° 自由鼠标环视！绝不切死监控视角、绝不让主角凭空消失！
 * 2. 六大真物理 / 技巧 / 涌现式 3D 乐园玩具：
 *    - 🦌 【亲自骑乘鲁道夫狂飙 & 踏空自由飞行】：走近小驯鹿/阔角驼鹿按 [E] 投喂金胡萝卜点亮发光红鼻，直接翻身骑上鹿背！WASD 全园狂飙，长按 [Space] 踏空飞上 40 米极光夜空穿越摩天轮、与圣诞老人空中车队并肩伴飞！
 *    - ⛄ 【真·推雪球越滚越大 -> 堆出奇葩/黄金比例真雪人 & 巨型雪球保龄球】：雪地散落 6 颗可推动雪球，角色推着走真实滚动变大（0.3m -> 1.12m）！两球相撞自动合体成【憨憨大头不倒翁雪人 / 相扑胖墩雪人 / 黄金比例皇冠雪人】；推大球时按 [Q] 一脚猛踢出去，把沿途雪人和 3D 吉祥物像保龄球一样撞飞上天蹦跳！
 *    - 🔔 【真·物理弹弓拽钟绳 & 360° 大回环翻顶金钟】：主角站在钟前手握 3D 丝绒钟绳（平视仰望圣树全景，视角绝不憋屈！），鼠标按住往下拽绳蓄力松手弹射（或顺着钟摆节奏按 Space 荡秋千加力），真实单摆角速度震出 35 米金色冲击波震飞周围雪人吉祥物；蓄满共振直接触发金钟 360° 翻顶大回环与极光礼花终章！
 *    - 🔥 【鼠标直控 3D 篝火烤棉花糖签 & 着火摇鼠标吹灭】：主角手持 1.3m 竹签站在篝火旁，移动鼠标直接控制竹签伸入/拉出 3D 火焰并翻转烘烤；烤过头会“噗”地燃起搞笑 3D 小火苗，左右快速摇晃鼠标即可吹灭！左键点击抛起一口吃掉，获得 35 秒暖流冲刺加速！
 *    - 🎵 【镜面冰湖「追光音灵」滑冰连击赛】：无需弹窗！滑上 38m 冰湖即唤醒带翅膀的金色追光音灵，在 8 座巨型极光冰莲踏板间飞跃领航；滑冰追上音灵踩亮 6.5m 冲天极光音柱 + 获得滑行涡轮加速，达成连击绽放全湖八柱彩虹喷泉！
 *    - 📮 【摩天轮「穿环飞翼心愿箭」自由准星弹射】：在皇家邮筒自由瞄准 42m 奶龙摩天轮中心的流金星环，发射高速飞翼心愿信笺！射穿摩天轮星环触发【穿环大满贯】漫天星爆并将你的心愿直接写上夜空！
 * 3. 100% 零卡顿架构：零动态光源增删、全对象池预构建 + GPU 离屏预热、零 backdrop-filter 合成器回读。
 */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createGlowParticleMaterial, createVolumetricCampfireMaterial } from './shaders.js?v=38.1';
import { injectFuzzyFeltShader } from './textures.js?v=38.1';
import { getAppSize, toAppCoords } from './viewport.js?v=38.1';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;

const ICE_SCALE_NOTES = [
  { name: 'Do', freq: 523.25, col: 0x5efce8 },
  { name: 'Re', freq: 587.33, col: 0x74e5ff },
  { name: 'Mi', freq: 659.25, col: 0xa78bfa },
  { name: 'Fa', freq: 698.46, col: 0xff85c0 },
  { name: 'Sol', freq: 783.99, col: 0xffd166 },
  { name: 'La', freq: 880.00, col: 0x6ee7b7 },
  { name: 'Ti', freq: 987.77, col: 0x93c5fd },
  { name: "Do'", freq: 1046.50, col: 0xfff099 },
];

// 铃儿响叮当 + 平安夜追光连击旋律
const JINGLE_MELODY_STEPS = [2, 2, 2, 4, 0, 1, 2, 3, 3, 2, 1, 4, 7, 5, 4, 2];

const POSTCARD_PRESETS = [
  { btn: '❄️ 平安顺遂', wish: '愿岁岁平安，冬日温暖顺遂！' },
  { btn: '❤️ 爱意长存', wish: '愿所爱之人常伴身旁，岁岁年年！' },
  { btn: '🌟 梦想成真', wish: '愿热爱皆有回响，明年闪闪发光！' },
  { btn: '🎄 暴富暴美', wish: '圣诞快乐！好运爆棚，烦恼清零！' },
];

const STORY_CHAPTERS = [
  {
    id: 0,
    badge: '第一章 · 1/5',
    title: '骑上鲁道夫踏空飞驰',
    desc: '走近广场的小驯鹿或阔角驼鹿按 [E]，喂它一颗魔法胡萝卜并直接骑上鹿背！按住 [空格] 还能飞上极光夜空！（雪地上还能推雪球堆雪人哦）',
    target: new THREE.Vector3(-7.6, 1.3, 13.5),
    teleportKey: null,
  },
  {
    id: 1,
    badge: '第二章 · 2/5',
    title: '手持竹签篝火烤棉花糖',
    desc: '骑小鹿或传送到东北篝火雪屋，在篝火桌旁按 [E] 拿起竹签：移动鼠标直接把棉花糖伸进火苗烘烤（小心烤着火要摇鼠标吹灭！）。',
    target: new THREE.Vector3(44.2, 1.3, -17.4),
    teleportKey: 'teleport_village',
  },
  {
    id: 2,
    badge: '第三章 · 3/5',
    title: '冰湖追光音灵滑冰赛',
    desc: '前往西北 38 米镜面大冰湖，滑冰追逐冰面上飞跃的【金色追光音灵】，连续踩亮 3 座冲天极光音柱！',
    target: new THREE.Vector3(-46.5, 1.1, -28.0),
    teleportKey: 'teleport_lake',
  },
  {
    id: 3,
    badge: '第四章 · 4/5',
    title: '飞翼心愿箭射穿摩天轮星环',
    desc: '前往西南 42 米奶龙摩天轮旁的心愿邮筒按 [E]，瞄准摩天轮发光圆心发射【飞翼心愿信】，挑战穿环大满贯点亮星空祝福！',
    target: new THREE.Vector3(-46.8, 1.5, 23.2),
    teleportKey: 'teleport_ferris',
  },
  {
    id: 4,
    badge: '终章 · 5/5',
    title: '弹弓拽钟绳 · 360°翻顶金钟',
    desc: '回到中央圣诞树祈愿金钟旁按 [E] 握住钟绳：鼠标往下猛拽松手弹射（或按空格顺势加力），让金钟蓄满能量 360° 翻顶敲响终章盛典！',
    target: new THREE.Vector3(-2.95, 1.6, 13.4),
    teleportKey: null,
  },
];

function createHeartGeometry() {
  const sh = new THREE.Shape();
  sh.moveTo(0, -0.14);
  sh.bezierCurveTo(-0.02, -0.12, -0.20, 0.02, -0.20, 0.13);
  sh.bezierCurveTo(-0.20, 0.23, -0.07, 0.26, 0, 0.16);
  sh.bezierCurveTo(0.07, 0.26, 0.20, 0.23, 0.20, 0.13);
  sh.bezierCurveTo(0.20, 0.02, 0.02, -0.12, 0, -0.14);
  const geo = new THREE.ExtrudeGeometry(sh, {
    depth: 0.06,
    bevelEnabled: true,
    bevelSegments: 2,
    steps: 1,
    bevelSize: 0.025,
    bevelThickness: 0.025,
  });
  geo.center();
  return geo;
}

export class CozyChristmasStoryDirector {
  constructor({
    scene,
    camera,
    pbrTextures,
    sampleGroundHeight,
    gameplay,
    wonderlandFX,
    fireworkManager,
    musicBox,
    showToast,
    onCameraGuideTo,
    onFrameThirdPersonPlay,
    onMountReindeer,
    onTeleportRequest,
    onFinaleAuroraCelebration,
    onOpenBlessingEditor,
    onApplyCustomBlessing,
    onJuiceImpulse,
  }) {
    this.scene = scene;
    this.camera = camera;
    this.pbr = pbrTextures;
    this.sampleGroundHeight = sampleGroundHeight;
    this.gameplay = gameplay;
    this.wonderlandFX = wonderlandFX;
    this.fireworkManager = fireworkManager;
    this.musicBox = musicBox;
    this.showToast = showToast || (() => {});
    this.onCameraGuideTo = onCameraGuideTo || (() => {});
    this.onFrameThirdPersonPlay = onFrameThirdPersonPlay || (() => {});
    this.onMountReindeer = onMountReindeer || (() => {});
    this.onTeleportRequest = onTeleportRequest || (() => {});
    this.onFinaleAuroraCelebration = onFinaleAuroraCelebration || (() => {});
    this.onOpenBlessingEditor = onOpenBlessingEditor || (() => {});
    this.onApplyCustomBlessing = onApplyCustomBlessing || null;
    this.onJuiceImpulse = onJuiceImpulse || (() => {});

    this.rootGroup = new THREE.Group();
    this.rootGroup.name = 'CozyStory_PropsRoot';
    this.scene.add(this.rootGroup);

    this.hitMap = new Map();
    this.clickableMeshes = [];
    this.worldRegNodes = [];

    // 剧情与增益状态
    this.chapterIdx = 0;
    this.storyCompleted = false;
    this.storyCollapsed = false;
    this.guideHighlightTimer = 6.0;
    this.iceNotesTouched = 0;
    this.iceCombo = 0;
    this.iceComboTimer = 0;
    this.iceBoostTimer = 0;
    this.snowmenBuiltCount = 0;
    this.warmCocoaBuffTimer = 0;
    this._storyRevealedOnce = false;

    // 站点坐标
    this.carrotBasketPos = new THREE.Vector3(-6.35, 0.45, 13.9);
    this.cocoaTablePos = new THREE.Vector3(44.2, 0.45, -17.4);
    this.campfireWorldPos = new THREE.Vector3(45.0, 0.55, -15.0);
    this.postboxPos = new THREE.Vector3(-46.8, 0.45, 23.2);
    this.ferrisCenterPos = new THREE.Vector3(-58.0, 23.2, 32.0);
    this.prayerBellPos = new THREE.Vector3(-2.95, 0.45, 13.4);
    this.lakeCenter = new THREE.Vector3(-56.0, 0.14, -28.0);

    // 轻量第三人称手持玩具状态（绝不锁死相机、绝不隐藏角色！）
    this.stage = {
      active: false,
      mode: '', // 'bell' | 'cocoa' | 'postbox'
      ctxRefs: { plazaGreeterRefs: null, partySnowmen: null, hero: null, mascots: null },

      // 🔔 物理单摆拉绳大金钟状态
      bellDragging: false,
      bellDragStartY: 0,
      bellPullPx: 0,
      bellPullAngle: 0, // 玩家拖拽拉角 0..1.18 rad
      bellTheta: 0, // 实时单摆角
      bellOmega: 0, // 实时单摆角速度
      bellResonance: 0, // 0..100 共振能量
      bellFlipTimer: 0, // >0 时执行 360° 翻顶大回环！
      bellLastRatchetStep: 0,

      // 🔥 鼠标直控篝火烤棉花糖状态
      roastProximity: 0.35, // 0(远离火焰) .. 1(深入火芯)
      roastSpinAngle: 0,
      roastVirtX: 0,
      roastVirtY: 0.35,
      roastHeat: 0, // 0..100
      mallowOnFire: false,
      overheatTimer: 0,
      shakeAccum: 0,
      lastMouseX: 0,
      roastSizzleCooldown: 0,
      cocoaClinkTimer: 0,

      // 📮 摩天轮穿环飞翼心愿弹射状态
      presetIdx: 0,
      customWishText: POSTCARD_PRESETS[0].wish,
      shotsFired: 0,
    };

    // 3D 组件引用
    this.prayerBellStand = null;
    this.prayerBellPendulum = null;
    this.bellWaveRing = null;
    this.bellWaveTimer = 0;
    this.tautBellRopeLine = null;
    this.tautBellRopeGeo = null;
    this.bellRopeTubeMesh = null;
    this.bellRopeKnotMesh = null;

    this.uFireTime = { value: 0 };
    this.uFireStoke = { value: 1.0 };
    this.campfireStokeTimer = 0;
    this.volumetricCampfireMesh = null;
    this.matEmberBed = null;
    this.postboxAimDotsIM = null;
    this.postboxAimMat = null;
    this.postboxLockedOn = false;
    this._ropeDir = new THREE.Vector3();
    this._ropeMid = new THREE.Vector3();
    this._ropeUp = new THREE.Vector3(0, 1, 0);
    this._ropeQuat = new THREE.Quaternion();

    this.cocoaMugHoverGroup = null;
    this.clinkMugL = null;
    this.clinkMugR = null;
    this.handheldSkewerGroup = null;
    this.roastMallowMat = null;
    this.roastMallowMeshes = [];
    this.mallowMiniFlame = null;

    this.postboxHoverEnv = null;
    this.ferrisTargetRing = null;
    this.deerRudolphNoseHalo = null;

    // ⛄ 6 颗真物理可推动滚大雪球 + 8 座玩家自建奇葩/黄金比例雪人池
    this.rollBalls = [];
    this.activePushedBall = null;
    this.customSnowmenPool = [];
    this.customSnowmenCursor = 0;

    // 预生成既有雪人盲盒换装池
    this.snowmanOutfits = [];
    this.snowmanOutfitCursor = 0;
    this._sharedScarfMats = [];

    // 🎵 冰湖 8 座极光冰莲踏板 + 带翅膀的 3D 追光金色音灵
    this.icePads = [];
    this.iceMusicSpirit = {
      group: null,
      wingL: null,
      wingR: null,
      targetPadIdx: JINGLE_MELODY_STEPS[0],
      stepCursor: 0,
      fromPos: new THREE.Vector3(),
      toPos: new THREE.Vector3(),
      hopT: 1.0,
    };
    this.iceLotusRing = null;
    this.iceLotusTimer = 0;

    // 动态投射物池（飞翼穿环心愿箭、胡萝卜投喂、心愿主星、飘升爱心）
    this.heartsPool = [];
    this.heartIM = null;
    this.heartCursor = 0;

    this.flyingTreat = {
      group: null,
      active: false,
      t: 0,
      dur: 0.38,
      from: new THREE.Vector3(),
      to: new THREE.Vector3(),
      onArrive: null,
    };

    this.aimedWingedShot = {
      group: null,
      wingL: null,
      wingR: null,
      active: false,
      age: 0,
      maxAge: 3.4,
      pos: new THREE.Vector3(),
      vel: new THREE.Vector3(),
      bullseyeTriggered: false,
      wishText: '',
    };

    this.risingWishStar = {
      mesh: null,
      active: false,
      t: 0,
      dur: 2.35,
      from: new THREE.Vector3(),
      to: new THREE.Vector3(0, 14.3, 0),
    };

    this.GUIDE_COUNT = 28;
    this.guideGeo = null;
    this.guideMat = null;
    this.guidePts = null;
    this.guidePosArr = null;
    this.guideSizeArr = null;

    this.speechState = {
      active: false,
      timer: 0,
      worldPos: new THREE.Vector3(),
      speaker: '',
      text: '',
      ambientCooldown: 0,
    };

    this._dummy = new THREE.Object3D();
    this._v1 = new THREE.Vector3();
    this._v2 = new THREE.Vector3();
    this._v3 = new THREE.Vector3();
    this._qRoll = new THREE.Quaternion();
    this._rollAxis = new THREE.Vector3();
    this._proj = new THREE.Vector3();
    this._colorA = new THREE.Color();
    this._colorB = new THREE.Color();
    this._ready = false;

    this._bindDomEvents();
  }

  _feltMat(hex, rough = 0.84, emissiveHex = 0x000000, emissiveInt = 0.0, metal = 0.0) {
    const m = new THREE.MeshStandardMaterial({
      color: hex,
      roughness: rough,
      metalness: metal,
      emissive: emissiveHex,
      emissiveIntensity: emissiveInt,
      envMapIntensity: metal >= 0.25 ? 1.52 : 0.72,
      normalMap: metal >= 0.25 ? null : this.pbr ? this.pbr.feltNormalMap : null,
      normalScale: new THREE.Vector2(0.36, 0.36),
    });
    if (metal < 0.25) {
      injectFuzzyFeltShader(m, 0.24);
    }
    return m;
  }

  async buildAllAsync(yieldSlice = () => Promise.resolve(), hideInitially = false) {
    if (this._ready) return;
    if (hideInitially) {
      this.rootGroup.visible = false;
    }

    const invisibleHitMat = new THREE.MeshBasicMaterial({ visible: false });
    const matWood = this._feltMat(0x6b3e24, 0.86, 0x221006, 0.08);
    const matCrimson = this._feltMat(0xc81b2c, 0.72, 0x48060e, 0.22);
    const matPine = this._feltMat(0x16683c, 0.78, 0x072615, 0.18);
    const matIceBlue = this._feltMat(0x38bdf8, 0.68, 0x0d4f78, 0.26);
    const matCream = this._feltMat(0xfbf3e4, 0.80, 0x463928, 0.14);
    const matSnow = this._feltMat(0xeef6ff, 0.82, 0x2a4365, 0.16);
    const matOrange = this._feltMat(0xf97316, 0.60, 0x9a3412, 0.34);
    const matGold = this._feltMat(0xf6c94c, 0.24, 0xd9921e, 0.40, 0.82);
    const matCharcoal = this._feltMat(0x1f2430, 0.76, 0x090b10, 0.08);
    const matGlowRed = new THREE.MeshStandardMaterial({
      color: 0xff2a2a,
      emissive: 0xff2218,
      emissiveIntensity: 2.3,
      roughness: 0.2,
    });
    const matIceCrown = new THREE.MeshStandardMaterial({
      color: 0xb8fff8,
      emissive: 0x36f5e0,
      emissiveIntensity: 1.35,
      roughness: 0.15,
      metalness: 0.35,
    });
    this._sharedScarfMats = [matCrimson, matPine, matIceBlue];

    const mergeCompatibleGeos = (list) => {
      const clean = list.map((g) => {
        const ng = g.index ? g.toNonIndexed() : g.clone();
        if (!ng.attributes.uv) {
          ng.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(ng.attributes.position.count * 2), 2));
        }
        return ng;
      });
      return mergeGeometries(clean, false);
    };

    // 1) 🥕 广场驯鹿胡萝卜骑乘驿站竹篮 (-6.35, gy, 13.9)
    {
      const gy = this.sampleGroundHeight(this.carrotBasketPos.x, this.carrotBasketPos.z, 0.45, false);
      this.carrotBasketPos.y = gy;
      const basketGrp = new THREE.Group();
      basketGrp.position.set(this.carrotBasketPos.x, gy, this.carrotBasketPos.z);

      const tub = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.27, 0.34, 16), matWood);
      tub.position.y = 0.17;
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.38, 0.036, 10, 24), matGold);
      rim.rotation.x = Math.PI / 2;
      rim.position.y = 0.34;
      basketGrp.add(tub, rim);

      const carrotConeGeo = new THREE.ConeGeometry(0.068, 0.30, 10);
      carrotConeGeo.rotateX(Math.PI);
      const leafGeo = new THREE.ConeGeometry(0.055, 0.12, 7);
      for (let i = 0; i < 5; i++) {
        const a = (i / 5) * Math.PI * 2 + 0.3;
        const cg = new THREE.Group();
        cg.position.set(Math.cos(a) * 0.14, 0.34, Math.sin(a) * 0.14);
        cg.rotation.set(Math.sin(a) * 0.32, a, -Math.cos(a) * 0.32);
        const body = new THREE.Mesh(carrotConeGeo, matOrange);
        const leaf = new THREE.Mesh(leafGeo, matPine);
        leaf.position.y = 0.18;
        cg.add(body, leaf);
        basketGrp.add(cg);
      }

      const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.68, 1.15, 10), invisibleHitMat);
      hit.position.y = 0.52;
      basketGrp.add(hit);
      this.hitMap.set(hit, { type: 'ride_deer' });
      this.clickableMeshes.push(hit);

      this.rootGroup.add(basketGrp);
      this.worldRegNodes.push({ obj: basketGrp, r: Math.hypot(this.carrotBasketPos.x, this.carrotBasketPos.z), liftY: 0.45 });
    }

    // 2) 🔥 东北篝火真·GPU体积流焰火塘 + 北欧木纹热可可圆桌 + 主角手持直控 3D 烤棉花糖签
    {
      const gy = this.sampleGroundHeight(this.cocoaTablePos.x, this.cocoaTablePos.z, 0.45, false);
      this.cocoaTablePos.y = gy;
      const fireGy = this.sampleGroundHeight(this.campfireWorldPos.x, this.campfireWorldPos.z, 0.45, false);
      this.campfireWorldPos.y = fireGy;

      // 2A) 原位替换生硬单色大黄圆锥火焰：构建交叉炭烧白桦柴堆 + 呼吸红炭床 + 4 片交叉 FBM 体积舞动流焰 + 石圈覆雪帽！
      const hearthGrp = new THREE.Group();
      hearthGrp.position.set(this.campfireWorldPos.x, fireGy, this.campfireWorldPos.z);

      this.matEmberBed = new THREE.MeshStandardMaterial({
        color: 0x3b1206,
        emissive: 0xff4d0a,
        emissiveIntensity: 1.85,
        roughness: 0.65,
        normalMap: this.pbr ? this.pbr.snowNormalMap : null,
      });
      const emberBed = new THREE.Mesh(
        new THREE.SphereGeometry(0.76, 18, 12, 0, Math.PI * 2, 0, Math.PI * 0.5),
        this.matEmberBed
      );
      emberBed.scale.set(1.0, 0.26, 1.0);
      emberBed.position.y = 0.02;
      hearthGrp.add(emberBed);

      const matCharredWood = new THREE.MeshStandardMaterial({
        color: 0x3c2214,
        emissive: 0xd93808,
        emissiveIntensity: 0.28,
        roughness: 0.86,
        normalMap: this.pbr ? this.pbr.woodNormalMap : null,
      });
      const logParts = [];
      for (let li = 0; li < 6; li++) {
        const la = (li / 6) * Math.PI * 2 + 0.22;
        const lg = new THREE.CylinderGeometry(0.085, 0.105, 1.38, 10);
        lg.rotateZ(Math.PI * 0.36);
        lg.rotateY(la);
        lg.translate(Math.cos(la) * 0.16, 0.26, Math.sin(la) * 0.16);
        logParts.push(lg);
      }
      const mergedLogs = mergeCompatibleGeos(logParts);
      if (mergedLogs) hearthGrp.add(new THREE.Mesh(mergedLogs, matCharredWood));

      // 毫米级精确对齐 Campfire_StoneRing 的 16 颗火塘围石顶点 (r=1.55m, 顶高 worldY=0.93m -> localY=0.36m)，赋予薄薄一层自然覆霜薄雪帽！
      const snowCapParts = [];
      for (let si = 0; si < 16; si++) {
        const sa = (si / 16) * Math.PI * 2;
        const sg = new THREE.SphereGeometry(0.24 + (si % 3) * 0.018, 12, 8);
        sg.scale(1.08, 0.30, 0.96);
        sg.rotateY(-sa);
        sg.translate(Math.cos(sa) * 1.55, 0.355, Math.sin(sa) * 1.55);
        snowCapParts.push(sg);
      }
      const mergedStoneSnow = mergeCompatibleGeos(snowCapParts);
      if (mergedStoneSnow) hearthGrp.add(new THREE.Mesh(mergedStoneSnow, matSnow));

      // 4 片独立相位交叉弯曲体积火焰面片（单次 Draw Call，360° 零死角舞动真火舌！）
      const flameSheets = [];
      const sheetCount = 4;
      for (let fi = 0; fi < sheetCount; fi++) {
        const pg = new THREE.PlaneGeometry(1.72, 2.52, 1, 16);
        pg.translate(0, 1.22, 0);
        pg.rotateY((fi / sheetCount) * Math.PI);
        const nonIdx = pg.toNonIndexed();
        const vCnt = nonIdx.attributes.position.count;
        const seeds = new Float32Array(vCnt).fill(fi * 0.27 + 0.11);
        nonIdx.setAttribute('aFlameSeed', new THREE.BufferAttribute(seeds, 1));
        flameSheets.push(nonIdx);
      }
      const mergedFlameGeo = mergeGeometries(flameSheets, false);
      const fireMat = createVolumetricCampfireMaterial(this.uFireTime, this.uFireStoke);
      this.volumetricCampfireMesh = new THREE.Mesh(mergedFlameGeo, fireMat);
      this.volumetricCampfireMesh.renderOrder = 5;
      hearthGrp.add(this.volumetricCampfireMesh);

      const fireHit = new THREE.Mesh(new THREE.CylinderGeometry(1.35, 1.45, 2.3, 10), invisibleHitMat);
      fireHit.position.y = 1.05;
      hearthGrp.add(fireHit);
      this.hitMap.set(fireHit, { type: 'stoke_campfire' });
      this.clickableMeshes.push(fireHit);

      this.rootGroup.add(hearthGrp);
      this.worldRegNodes.push({ obj: hearthGrp, r: Math.hypot(this.campfireWorldPos.x, this.campfireWorldPos.z), liftY: 0.85 });

      // 2B) 精雕北欧蜂蜜松木热可可圆桌 + 织锦桌旗 + 黄铜小提灯 + 奶油肉桂拐杖糖釉面陶瓷杯
      const matHoneyCedar = new THREE.MeshStandardMaterial({
        color: 0x8b532c,
        emissive: 0x2a1205,
        emissiveIntensity: 0.12,
        roughness: 0.56,
        envMapIntensity: 0.92,
        normalMap: this.pbr ? this.pbr.woodNormalMap : null,
        normalScale: new THREE.Vector2(0.45, 0.45),
      });
      const matCeramicRed = new THREE.MeshStandardMaterial({
        color: 0xd91e32,
        emissive: 0x45060d,
        emissiveIntensity: 0.18,
        roughness: 0.18,
        metalness: 0.06,
        envMapIntensity: 1.42,
      });
      const matCeramicAmber = new THREE.MeshStandardMaterial({
        color: 0xd9771e,
        emissive: 0x451d05,
        emissiveIntensity: 0.18,
        roughness: 0.18,
        metalness: 0.06,
        envMapIntensity: 1.42,
      });

      const cocoaGrp = new THREE.Group();
      cocoaGrp.position.set(this.cocoaTablePos.x, gy, this.cocoaTablePos.z);

      const baseFoot = new THREE.Mesh(new THREE.CylinderGeometry(0.36, 0.44, 0.10, 18), matHoneyCedar);
      baseFoot.position.y = 0.05;
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.22, 0.68, 16), matHoneyCedar);
      post.position.y = 0.40;
      const top = new THREE.Mesh(new THREE.CylinderGeometry(0.80, 0.77, 0.09, 28), matHoneyCedar);
      top.position.y = 0.76;
      const topTrim = new THREE.Mesh(new THREE.TorusGeometry(0.79, 0.024, 10, 32).rotateX(Math.PI / 2), matGold);
      topTrim.position.y = 0.78;
      const runnerBorder = new THREE.Mesh(new THREE.BoxGeometry(1.46, 0.018, 0.48), matCream);
      runnerBorder.position.y = 0.812;
      const runner = new THREE.Mesh(new THREE.BoxGeometry(1.38, 0.024, 0.40), matCrimson);
      runner.position.y = 0.818;

      // 桌面中央复古黄铜暖光小风灯
      const lanternBase = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.10, 0.04, 14), matGold);
      lanternBase.position.set(0, 0.84, -0.18);
      const lanternGlass = new THREE.Mesh(
        new THREE.CylinderGeometry(0.068, 0.062, 0.16, 14),
        new THREE.MeshStandardMaterial({
          color: 0xfff4c2,
          emissive: 0xffae34,
          emissiveIntensity: 2.1,
          roughness: 0.12,
        })
      );
      lanternGlass.position.set(0, 0.94, -0.18);
      const lanternCap = new THREE.Mesh(new THREE.ConeGeometry(0.10, 0.08, 14), matGold);
      lanternCap.position.set(0, 1.05, -0.18);
      cocoaGrp.add(baseFoot, post, top, topTrim, runnerBorder, runner, lanternBase, lanternGlass, lanternCap);

      const mugHover = new THREE.Group();
      mugHover.position.set(0, 0.84, 0.05);
      const buildCocoaMug = (side = 1, cupMat = matCeramicRed) => {
        const mug = new THREE.Group();
        const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.112, 0.092, 0.23, 20), cupMat);
        const goldRim = new THREE.Mesh(new THREE.TorusGeometry(0.111, 0.009, 8, 22).rotateX(Math.PI / 2), matGold);
        goldRim.position.y = 0.112;
        const handle = new THREE.Mesh(new THREE.TorusGeometry(0.064, 0.017, 10, 18), cupMat);
        handle.position.set(side * 0.108, 0, 0);
        const whip1 = new THREE.Mesh(new THREE.SphereGeometry(0.098, 16, 12), matCream);
        whip1.position.y = 0.108;
        whip1.scale.set(1, 0.68, 1);
        const whip2 = new THREE.Mesh(new THREE.ConeGeometry(0.062, 0.085, 14), matCream);
        whip2.position.y = 0.165;
        // 肉桂卷棒与迷你红果点缀
        const cinnamon = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.16, 8), matHoneyCedar);
        cinnamon.position.set(side * 0.038, 0.165, 0.025);
        cinnamon.rotation.set(0.28, 0, -side * 0.36);
        const holly = new THREE.Mesh(new THREE.SphereGeometry(0.018, 10, 8), matGlowRed);
        holly.position.set(-side * 0.025, 0.162, 0.03);
        mug.add(cup, goldRim, handle, whip1, whip2, cinnamon, holly);
        return mug;
      };
      this.clinkMugL = buildCocoaMug(-1, matCeramicAmber);
      this.clinkMugL.position.set(-0.27, 0.115, 0);
      this.clinkMugR = buildCocoaMug(1, matCeramicRed);
      this.clinkMugR.position.set(0.27, 0.115, 0);
      mugHover.add(this.clinkMugL, this.clinkMugR);
      cocoaGrp.add(mugHover);
      this.cocoaMugHoverGroup = mugHover;

      // 主角手持 1.74m 烤棉花糖长竹签（平时斜放在桌盘上，互动时直接握在主角双手中伸向体积篝火！）
      this.roastMallowMat = new THREE.MeshStandardMaterial({
        color: 0xfbf3e4,
        emissive: 0x3b2310,
        emissiveIntensity: 0.18,
        roughness: 0.76,
        envMapIntensity: 1.15,
      });
      const skewerGrp = new THREE.Group();
      const stickGeo = new THREE.CylinderGeometry(0.017, 0.022, 1.74, 10);
      stickGeo.rotateX(Math.PI / 2);
      stickGeo.translate(0, 0, 0.87);
      skewerGrp.add(new THREE.Mesh(stickGeo, matWood));

      this.roastMallowMeshes = [];
      const mallowGeo = new THREE.CylinderGeometry(0.084, 0.084, 0.135, 18);
      mallowGeo.rotateX(Math.PI / 2);
      for (const zOff of [1.44, 1.64]) {
        const mm = new THREE.Mesh(mallowGeo, this.roastMallowMat);
        mm.position.set(0, 0, zOff);
        skewerGrp.add(mm);
        this.roastMallowMeshes.push(mm);
      }

      // 烤过头时噗地冒出的 3D 卡通搞笑小火苗（摇鼠标吹灭！）
      const flameGrp = new THREE.Group();
      flameGrp.position.set(0, 0.09, 1.64);
      const outerFlame = new THREE.Mesh(
        new THREE.ConeGeometry(0.13, 0.34, 10),
        new THREE.MeshBasicMaterial({ color: 0xff6a00 })
      );
      outerFlame.position.y = 0.14;
      const innerFlame = new THREE.Mesh(
        new THREE.ConeGeometry(0.075, 0.22, 8),
        new THREE.MeshBasicMaterial({ color: 0xffee55 })
      );
      innerFlame.position.y = 0.10;
      flameGrp.add(outerFlame, innerFlame);
      flameGrp.visible = false;
      skewerGrp.add(flameGrp);
      this.mallowMiniFlame = flameGrp;

      skewerGrp.position.set(this.cocoaTablePos.x, gy + 0.96, this.cocoaTablePos.z);
      this.rootGroup.add(skewerGrp);
      this.handheldSkewerGroup = skewerGrp;
      this.worldRegNodes.push({ obj: skewerGrp, r: Math.hypot(this.cocoaTablePos.x, this.cocoaTablePos.z), liftY: 0.75 });

      const hit = new THREE.Mesh(new THREE.CylinderGeometry(1.2, 1.2, 1.6, 12), invisibleHitMat);
      hit.position.y = 0.75;
      cocoaGrp.add(hit);
      this.hitMap.set(hit, { type: 'cocoa_campfire' });
      this.clickableMeshes.push(hit);

      this.rootGroup.add(cocoaGrp);
      this.worldRegNodes.push({ obj: cocoaGrp, r: Math.hypot(this.cocoaTablePos.x, this.cocoaTablePos.z), liftY: 0.75 });
    }
    await yieldSlice();

    // 3) 📮 西南摩天轮英伦皇家铸铁鎏金心愿邮筒 + 3D 流光瞄准星轨 + 42m 摩天轮锁定变色星环
    {
      const gy = this.sampleGroundHeight(this.postboxPos.x, this.postboxPos.z, 0.45, false);
      this.postboxPos.y = gy;
      const pbGrp = new THREE.Group();
      pbGrp.position.set(this.postboxPos.x, gy, this.postboxPos.z);
      pbGrp.rotation.y = 0.65;

      const matRoyalEnamel = new THREE.MeshStandardMaterial({
        color: 0xc91629,
        emissive: 0x3b050c,
        emissiveIntensity: 0.22,
        roughness: 0.24,
        metalness: 0.14,
        envMapIntensity: 1.38,
      });

      const snowSkirt = new THREE.Mesh(new THREE.CylinderGeometry(0.45, 0.52, 0.08, 22), matSnow);
      snowSkirt.position.y = 0.04;
      const base = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.43, 0.20, 22), matCharcoal);
      base.position.y = 0.12;
      const baseBrassRing = new THREE.Mesh(new THREE.TorusGeometry(0.36, 0.025, 10, 26).rotateX(Math.PI / 2), matGold);
      baseBrassRing.position.y = 0.22;
      const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.31, 0.33, 1.16, 24), matRoyalEnamel);
      pillar.position.y = 0.78;
      const midBand = new THREE.Mesh(new THREE.TorusGeometry(0.322, 0.020, 10, 26).rotateX(Math.PI / 2), matGold);
      midBand.position.y = 0.88;
      const capRim = new THREE.Mesh(new THREE.CylinderGeometry(0.39, 0.35, 0.09, 24), matGold);
      capRim.position.y = 1.38;
      const dome = new THREE.Mesh(new THREE.SphereGeometry(0.35, 22, 14), matRoyalEnamel);
      dome.position.y = 1.42;
      dome.scale.set(1, 0.64, 1);
      const snowCrown = new THREE.Mesh(
        new THREE.SphereGeometry(0.355, 20, 10, 0, Math.PI * 2, 0, Math.PI * 0.42),
        matSnow
      );
      snowCrown.position.y = 1.44;
      snowCrown.scale.set(1, 0.62, 1);
      const finial = new THREE.Mesh(new THREE.SphereGeometry(0.065, 14, 10), matGold);
      finial.position.y = 1.68;

      const slotFrame = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.12, 0.07), matGold);
      slotFrame.position.set(0, 1.13, 0.30);
      const slotHole = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.036, 0.08), matCharcoal);
      slotHole.position.set(0, 1.13, 0.305);
      const hornEmblem = new THREE.Mesh(new THREE.TorusGeometry(0.085, 0.018, 8, 20), matGold);
      hornEmblem.position.set(0, 0.68, 0.32);
      const pineGarland = new THREE.Mesh(new THREE.TorusGeometry(0.34, 0.045, 10, 24).rotateX(Math.PI / 2 + 0.12), matPine);
      pineGarland.position.y = 1.29;
      pbGrp.add(
        snowSkirt,
        base,
        baseBrassRing,
        pillar,
        midBand,
        capRim,
        dome,
        snowCrown,
        finial,
        slotFrame,
        slotHole,
        hornEmblem,
        pineGarland
      );

      const hoverEnv = new THREE.Group();
      hoverEnv.position.set(0, 1.98, 0);
      hoverEnv.add(
        new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.25, 0.038), matCream),
        new THREE.Mesh(new THREE.BoxGeometry(0.385, 0.036, 0.042), matCrimson),
        new THREE.Mesh(new THREE.CylinderGeometry(0.054, 0.054, 0.05, 14).rotateX(Math.PI / 2), matGold)
      );
      pbGrp.add(hoverEnv);
      this.postboxHoverEnv = hoverEnv;

      const hit = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.85, 2.25, 10), invisibleHitMat);
      hit.position.y = 1.1;
      pbGrp.add(hit);
      this.hitMap.set(hit, { type: 'wish_postbox' });
      this.clickableMeshes.push(hit);

      this.rootGroup.add(pbGrp);
      this.worldRegNodes.push({ obj: pbGrp, r: Math.hypot(this.postboxPos.x, this.postboxPos.z), liftY: 0.95 });

      // 摩天轮圆心高空穿环流金靶环（半径 6.4m 环绕奶龙中心，开启特写时透亮浮现！）+ 14 颗 3D 实时瞄准引导星珠
      this.ferrisTargetRing = new THREE.Mesh(
        new THREE.TorusGeometry(6.35, 0.28, 14, 56),
        new THREE.MeshBasicMaterial({
          color: 0xffe066,
          transparent: true,
          opacity: 0.92,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          depthTest: false,
        })
      );
      this.ferrisTargetRing.renderOrder = 9;
      this.ferrisTargetRing.position.copy(this.ferrisCenterPos);
      this.ferrisTargetRing.lookAt(this.postboxPos.x, this.ferrisCenterPos.y, this.postboxPos.z);
      this.ferrisTargetRing.visible = false;
      this.scene.add(this.ferrisTargetRing);

      this.postboxAimMat = new THREE.MeshBasicMaterial({
        color: 0xffdf72,
        transparent: true,
        opacity: 0.85,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      });
      this.postboxAimDotsIM = new THREE.InstancedMesh(new THREE.SphereGeometry(0.12, 10, 8), this.postboxAimMat, 14);
      this.postboxAimDotsIM.frustumCulled = false;
      this.postboxAimDotsIM.visible = false;
      this.scene.add(this.postboxAimDotsIM);
    }

    // 4) 🔔 中央圣树「精雕欧式弧腹鎏金大摆钟 + 覆雪木拱亭 + 3D 立体丝绒麻花钟绳」(-2.95, gy, 13.4)
    {
      const gy = this.sampleGroundHeight(this.prayerBellPos.x, this.prayerBellPos.z, 0.45, false);
      this.prayerBellPos.y = gy;
      const bellStand = new THREE.Group();
      bellStand.position.set(this.prayerBellPos.x, gy, this.prayerBellPos.z);
      bellStand.rotation.y = 0.0;
      this.prayerBellStand = bellStand;

      const matCarvedCedar = new THREE.MeshStandardMaterial({
        color: 0x6e4023,
        emissive: 0x220e04,
        emissiveIntensity: 0.10,
        roughness: 0.58,
        envMapIntensity: 0.88,
        normalMap: this.pbr ? this.pbr.woodNormalMap : null,
      });
      const matMirrorBellGold = new THREE.MeshStandardMaterial({
        color: 0xffd662,
        emissive: 0xc87d14,
        emissiveIntensity: 0.34,
        roughness: 0.15,
        metalness: 0.88,
        envMapIntensity: 1.65,
      });

      const snowBase = new THREE.Mesh(new THREE.CylinderGeometry(0.64, 0.72, 0.08, 22), matSnow);
      snowBase.position.y = 0.04;
      const plinth = new THREE.Mesh(new THREE.CylinderGeometry(0.54, 0.60, 0.16, 22), matCrimson);
      plinth.position.y = 0.10;
      const plinthRim = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.024, 10, 26).rotateX(Math.PI / 2), matMirrorBellGold);
      plinthRim.position.y = 0.18;

      const colL = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.088, 2.12, 14), matCarvedCedar);
      colL.position.set(-0.52, 1.12, 0);
      const colR = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.088, 2.12, 14), matCarvedCedar);
      colR.position.set(0.52, 1.12, 0);
      const braceL = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.07, 0.09), matCarvedCedar);
      braceL.position.set(-0.37, 1.96, 0);
      braceL.rotation.z = 0.72;
      const braceR = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.07, 0.09), matCarvedCedar);
      braceR.position.set(0.37, 1.96, 0);
      braceR.rotation.z = -0.72;
      const beam = new THREE.Mesh(new THREE.BoxGeometry(1.34, 0.14, 0.18), matCarvedCedar);
      beam.position.y = 2.16;

      // 双坡覆雪小木檐 + 松枝花环与红丝绒蝴蝶结
      const roofL = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.06, 0.44), matCarvedCedar);
      roofL.position.set(-0.33, 2.36, 0);
      roofL.rotation.z = 0.36;
      const roofR = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.06, 0.44), matCarvedCedar);
      roofR.position.set(0.33, 2.36, 0);
      roofR.rotation.z = -0.36;
      const roofSnowL = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.045, 0.46), matSnow);
      roofSnowL.position.set(-0.33, 2.40, 0);
      roofSnowL.rotation.z = 0.36;
      const roofSnowR = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.045, 0.46), matSnow);
      roofSnowR.position.set(0.33, 2.40, 0);
      roofSnowR.rotation.z = -0.36;

      const wreath = new THREE.Mesh(new THREE.TorusGeometry(0.21, 0.056, 12, 26), matPine);
      wreath.position.set(0, 2.34, 0.14);
      const bowKnot = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 10), matCrimson);
      bowKnot.position.set(0, 2.52, 0.17);
      bellStand.add(
        snowBase,
        plinth,
        plinthRim,
        colL,
        colR,
        braceL,
        braceR,
        beam,
        roofL,
        roofR,
        roofSnowL,
        roofSnowR,
        wreath,
        bowKnot
      );

      // 采用 LatheGeometry 车削真实欧式大教堂青铜鎏金弧腹钟体轮廓！
      const pendulum = new THREE.Group();
      pendulum.position.set(0, 2.12, 0);
      const bellLathePts = [
        new THREE.Vector2(0.001, -0.02),
        new THREE.Vector2(0.13, -0.04),
        new THREE.Vector2(0.18, -0.10),
        new THREE.Vector2(0.21, -0.24),
        new THREE.Vector2(0.25, -0.38),
        new THREE.Vector2(0.34, -0.49),
        new THREE.Vector2(0.41, -0.54),
        new THREE.Vector2(0.38, -0.555),
        new THREE.Vector2(0.22, -0.40),
        new THREE.Vector2(0.16, -0.14),
      ];
      const bellBody = new THREE.Mesh(new THREE.LatheGeometry(bellLathePts, 28), matMirrorBellGold);
      const yoke = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.09, 0.11), matCarvedCedar);
      yoke.position.y = -0.01;
      const waistRing = new THREE.Mesh(new THREE.TorusGeometry(0.238, 0.014, 8, 28).rotateX(Math.PI / 2), matMirrorBellGold);
      waistRing.position.y = -0.33;
      const clapper = new THREE.Mesh(
        new THREE.SphereGeometry(0.098, 16, 12),
        new THREE.MeshStandardMaterial({
          color: 0xfff2b2,
          emissive: 0xffb838,
          emissiveIntensity: 1.45,
          roughness: 0.12,
          metalness: 0.55,
        })
      );
      clapper.name = 'Bell_ClapperTip';
      clapper.position.y = -0.56;
      pendulum.add(yoke, bellBody, waistRing, clapper);
      bellStand.add(pendulum);
      this.prayerBellPendulum = pendulum;

      // 保留几何顶点数组兼容测试，同时新增真实立体 3D 红金丝绒粗钟绳圆柱 + 金色流苏握球（彻底告别 1 像素细线！）
      this.tautBellRopeGeo = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(this.prayerBellPos.x, gy + 1.56, this.prayerBellPos.z),
        new THREE.Vector3(this.prayerBellPos.x, gy + 1.02, this.prayerBellPos.z + 0.35),
      ]);
      this.tautBellRopeLine = new THREE.Line(
        this.tautBellRopeGeo,
        new THREE.LineBasicMaterial({ color: 0xffd25a, transparent: true, opacity: 0.0 })
      );
      this.tautBellRopeLine.frustumCulled = false;
      this.rootGroup.add(this.tautBellRopeLine);

      const ropeCylGeo = new THREE.CylinderGeometry(0.022, 0.026, 1.0, 10);
      this.bellRopeTubeMesh = new THREE.Mesh(
        ropeCylGeo,
        new THREE.MeshStandardMaterial({
          color: 0xe62e3d,
          emissive: 0x7a1218,
          emissiveIntensity: 0.32,
          roughness: 0.62,
          normalMap: this.pbr ? this.pbr.feltNormalMap : null,
        })
      );
      this.bellRopeTubeMesh.frustumCulled = false;
      this.bellRopeKnotMesh = new THREE.Mesh(new THREE.SphereGeometry(0.056, 14, 10), matMirrorBellGold);
      this.bellRopeKnotMesh.frustumCulled = false;
      this.rootGroup.add(this.bellRopeTubeMesh, this.bellRopeKnotMesh);

      const waveGeo = new THREE.RingGeometry(0.65, 1.05, 48);
      waveGeo.rotateX(-Math.PI / 2);
      this.bellWaveRing = new THREE.Mesh(
        waveGeo,
        new THREE.MeshBasicMaterial({
          color: 0xffdf7a,
          transparent: true,
          opacity: 0,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          side: THREE.DoubleSide,
        })
      );
      this.bellWaveRing.position.set(this.prayerBellPos.x, gy + 0.09, this.prayerBellPos.z);
      this.bellWaveRing.visible = false;
      this.rootGroup.add(this.bellWaveRing);

      const hit = new THREE.Mesh(new THREE.BoxGeometry(1.42, 2.52, 1.25), invisibleHitMat);
      hit.position.y = 1.25;
      bellStand.add(hit);
      this.hitMap.set(hit, { type: 'prayer_bell' });
      this.clickableMeshes.push(hit);

      this.rootGroup.add(bellStand);
      this.worldRegNodes.push({ obj: bellStand, r: Math.hypot(this.prayerBellPos.x, this.prayerBellPos.z), liftY: 0.9 });
    }
    await yieldSlice();

    // 5) ⛄ 6 颗雪原真物理可推动滚大雪球 + 8 座玩家自建奇葩/黄金比例雪人对象池
    {
      const ballSpots = [
        [-4.8, 20.6],
        [-2.1, 21.8],
        [4.6, 20.4],
        [7.2, 19.0],
        [40.6, -14.8],
        [42.2, -12.0],
      ];
      // 使用带共享顶点索引的 32×24 球体 + 连续手工团雪微起伏法线，彻底消除非索引几何体的三角面棱角感！
      const unitBallGeo = new THREE.SphereGeometry(1.0, 32, 24);
      {
        const pos = unitBallGeo.attributes.position;
        for (let vi = 0; vi < pos.count; vi++) {
          const vx = pos.getX(vi);
          const vy = pos.getY(vi);
          const vz = pos.getZ(vi);
          const lump =
            1.0 +
            0.018 * Math.sin(vx * 4.5 + vy * 3.8) * Math.cos(vz * 4.2 - vx * 2.9) +
            0.010 * Math.cos(vy * 6.2 + vz * 5.1);
          pos.setXYZ(vi, vx * lump, vy * lump, vz * lump);
        }
        unitBallGeo.computeVertexNormals();
      }
      const ringHintGeo = new THREE.RingGeometry(1.12, 1.28, 24);
      ringHintGeo.rotateX(-Math.PI / 2);
      const ringHintMat = new THREE.MeshBasicMaterial({
        color: 0x8cf8ff,
        transparent: true,
        opacity: 0.52,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        side: THREE.DoubleSide,
      });

      for (let i = 0; i < ballSpots.length; i++) {
        const [bx, bz] = ballSpots[i];
        const gy = this.sampleGroundHeight(bx, bz, 0.45, false);
        const mesh = new THREE.Mesh(unitBallGeo, matSnow);
        mesh.scale.setScalar(0.38);
        mesh.position.set(bx, gy + 0.38 * 0.92, bz);
        const halo = new THREE.Mesh(ringHintGeo, ringHintMat);
        halo.position.set(bx, gy + 0.05, bz);
        halo.scale.setScalar(0.52);
        this.rootGroup.add(mesh, halo);
        this.worldRegNodes.push({ obj: mesh, r: Math.hypot(bx, bz), liftY: 0.35 });
        this.worldRegNodes.push({ obj: halo, r: Math.hypot(bx, bz), liftY: 0.1 });

        this.rollBalls.push({
          idx: i,
          mesh,
          halo,
          homeX: bx,
          homeZ: bz,
          x: bx,
          z: bz,
          radius: 0.38,
          vx: 0,
          vz: 0,
          kickedTimer: 0,
          strikeHits: 0,
          respawnTimer: 0,
          _activelyRolling: false,
          active: true,
        });
      }

      // 预烘焙雪人配件几何体
      const scarfRingGeo = new THREE.TorusGeometry(0.41, 0.072, 10, 22);
      scarfRingGeo.rotateX(Math.PI / 2);
      const tailGeo = new THREE.BoxGeometry(0.13, 0.38, 0.055);
      tailGeo.translate(0.16, -0.16, 0.39);
      const mergedScarfGeo = mergeCompatibleGeos([scarfRingGeo, tailGeo]);

      const topHatBrim = new THREE.CylinderGeometry(0.34, 0.34, 0.04, 18);
      const topHatCrown = new THREE.CylinderGeometry(0.22, 0.20, 0.34, 18);
      topHatCrown.translate(0, 0.18, 0);
      const mergedTopHatGeo = mergeCompatibleGeos([topHatBrim, topHatCrown]);

      const crownBase = new THREE.CylinderGeometry(0.24, 0.21, 0.12, 14);
      const crownCenter = new THREE.OctahedronGeometry(0.13, 0);
      crownCenter.translate(0, 0.20, 0);
      const mergedIceCrownGeo = mergeCompatibleGeos([crownBase, crownCenter]);

      const antlerBandGeo = new THREE.TorusGeometry(0.25, 0.028, 8, 16, Math.PI);
      const antlerBranchL = new THREE.CylinderGeometry(0.022, 0.032, 0.34, 8);
      antlerBranchL.rotateZ(0.45);
      antlerBranchL.translate(-0.24, 0.22, 0);
      const antlerBranchR = new THREE.CylinderGeometry(0.022, 0.032, 0.34, 8);
      antlerBranchR.rotateZ(-0.45);
      antlerBranchR.translate(0.24, 0.22, 0);
      const mergedAntlerGeo = mergeCompatibleGeos([antlerBandGeo, antlerBranchL, antlerBranchR]);

      // 8 座玩家亲手滚雪球合体的动态比例雪人对象池！
      for (let i = 0; i < 8; i++) {
        const grp = new THREE.Group();
        grp.position.set(0, -999, 0);
        const bodyBall = new THREE.Mesh(unitBallGeo, matSnow);
        const headPivot = new THREE.Group();
        const headBall = new THREE.Mesh(unitBallGeo, matSnow);
        const eyeGeo = new THREE.SphereGeometry(0.075, 8, 6);
        const eyeL = new THREE.Mesh(eyeGeo, matCharcoal);
        eyeL.position.set(-0.32, 0.14, 0.88);
        const eyeR = new THREE.Mesh(eyeGeo, matCharcoal);
        eyeR.position.set(0.32, 0.14, 0.88);
        const nose = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.45, 10).rotateX(Math.PI * 0.5), matOrange);
        nose.position.set(0, 0.0, 1.08);
        const hatTop = new THREE.Mesh(mergedTopHatGeo, matCharcoal);
        hatTop.position.set(0, 0.92, 0);
        const crownGold = new THREE.Mesh(mergedIceCrownGeo, matGold);
        crownGold.position.set(0, 0.94, 0);
        crownGold.visible = false;
        headBall.add(eyeL, eyeR, nose, hatTop, crownGold);
        headPivot.add(headBall);

        const scarf = new THREE.Mesh(mergedScarfGeo, this._sharedScarfMats[i % 3]);
        const csmHit = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.95, 2.2, 10), invisibleHitMat);
        csmHit.position.y = 1.05;
        grp.add(bodyBall, scarf, headPivot, csmHit);
        this.scene.add(grp);

        const csmRec = {
          active: false,
          grp,
          bodyBall,
          headPivot,
          headBall,
          scarf,
          hatTop,
          crownGold,
          x: 0,
          z: 0,
          baseY: 0,
          baseYaw: 0,
          rBody: 0.6,
          rHead: 0.4,
          style: 'royal', // 'bighead' | 'sumo' | 'royal'
          scarfIdx: i % 3,
          popT: 1.0,
          bounceY: 0,
          bounceVel: 0,
          spinTimer: 0,
          phase: i * 1.3,
        };
        this.hitMap.set(csmHit, { type: 'play_custom_snowman', targetCustomSnowman: csmRec });
        this.clickableMeshes.push(csmHit);
        this.customSnowmenPool.push(csmRec);
      }

      // 预生成既有雪人撞击盲盒换装池
      for (let i = 0; i < 8; i++) {
        const root = new THREE.Group();
        root.position.set(0, -999, 0);
        const scarfMesh = new THREE.Mesh(mergedScarfGeo, matCrimson);
        scarfMesh.position.y = 1.04;
        const hat0 = new THREE.Mesh(mergedTopHatGeo, matCharcoal);
        hat0.position.y = 1.66;
        const hat1 = new THREE.Mesh(mergedAntlerGeo, matGold);
        hat1.position.y = 1.66;
        hat1.visible = false;
        const hat2 = new THREE.Mesh(mergedIceCrownGeo, matIceCrown);
        hat2.position.y = 1.66;
        hat2.visible = false;
        const rudolphNose = new THREE.Mesh(new THREE.SphereGeometry(0.075, 10, 8), matGlowRed);
        rudolphNose.position.set(0, 1.40, 0.36);
        root.add(scarfMesh, hat0, hat1, hat2, rudolphNose);
        this.scene.add(root);
        this.snowmanOutfits.push({
          root,
          scarfMesh,
          hats: [hat0, hat1, hat2],
          hatIdx: 0,
          scarfIdx: 0,
        });
      }
    }
    await yieldSlice();

    // 6) 🎵 西北 38m 镜面冰湖「8 座双层六棱冰晶雪花莲台 + 琉璃双翼追光音灵」
    {
      const outerHex = new THREE.CylinderGeometry(1.24, 1.40, 0.08, 6);
      const innerHex = new THREE.CylinderGeometry(0.76, 0.88, 0.14, 6);
      innerHex.rotateY(Math.PI / 6);
      const crystalCore = new THREE.OctahedronGeometry(0.22, 0);
      crystalCore.scale(1, 0.55, 1);
      crystalCore.translate(0, 0.11, 0);
      const padDiscGeo = mergeCompatibleGeos([outerHex, innerHex, crystalCore]);
      const hexGoldRimGeo = new THREE.TorusGeometry(1.34, 0.042, 8, 6);
      hexGoldRimGeo.rotateX(Math.PI / 2);
      hexGoldRimGeo.rotateY(Math.PI / 6);

      const pillarGeo = new THREE.CylinderGeometry(0.44, 0.98, 6.8, 18, 1, true);
      pillarGeo.translate(0, 3.4, 0);

      const ringR = 10.2;
      for (let i = 0; i < 8; i++) {
        const noteInfo = ICE_SCALE_NOTES[i];
        const ang = (i / 8) * Math.PI * 2;
        const nx = this.lakeCenter.x + Math.cos(ang) * ringR;
        const nz = this.lakeCenter.z + Math.sin(ang) * ringR;

        const grp = new THREE.Group();
        grp.position.set(nx, 0.15, nz);

        const padMat = new THREE.MeshStandardMaterial({
          color: noteInfo.col,
          emissive: noteInfo.col,
          emissiveIntensity: 0.34,
          roughness: 0.08,
          metalness: 0.36,
          envMapIntensity: 1.65,
          transparent: true,
          opacity: 0.90,
        });
        const disc = new THREE.Mesh(padDiscGeo, padMat);
        const goldRim = new THREE.Mesh(hexGoldRimGeo, matGold);
        goldRim.position.y = 0.035;
        const pillarMat = new THREE.MeshBasicMaterial({
          color: noteInfo.col,
          transparent: true,
          opacity: 0.0,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          side: THREE.DoubleSide,
        });
        const pillar = new THREE.Mesh(pillarGeo, pillarMat);
        pillar.visible = false;
        grp.add(disc, goldRim, pillar);

        this.rootGroup.add(grp);
        this.worldRegNodes.push({ obj: grp, r: Math.hypot(nx, nz), liftY: 0.4 });
        this.icePads.push({
          idx: i,
          grp,
          pillar,
          padMat,
          pillarMat,
          x: nx,
          z: nz,
          glowTimer: 0,
          skateCooldown: 0,
        });
      }

      // 3D 琉璃星冕双翼追光音灵（在当前目标冰莲上方扑翅盘旋，滑冰触碰后划出金色星弧飞向下一音符！）
      const spGrp = new THREE.Group();
      const spCore = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.32, 1),
        new THREE.MeshStandardMaterial({
          color: 0xfff5bd,
          emissive: 0xffca48,
          emissiveIntensity: 1.85,
          roughness: 0.1,
          metalness: 0.3,
        })
      );
      const spHalo = new THREE.Mesh(
        new THREE.TorusGeometry(0.58, 0.036, 10, 28).rotateX(Math.PI / 2),
        new THREE.MeshBasicMaterial({
          color: 0x5efce8,
          transparent: true,
          opacity: 0.88,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      const spWingGeo = new THREE.CircleGeometry(0.36, 12, -0.55, 1.25);
      spWingGeo.scale(1.35, 0.82, 1);
      const spWingMat = new THREE.MeshBasicMaterial({
        color: 0xfff3b0,
        transparent: true,
        opacity: 0.88,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
        side: THREE.DoubleSide,
      });
      const swL = new THREE.Mesh(spWingGeo, spWingMat);
      swL.rotation.y = Math.PI;
      swL.position.x = -0.18;
      const swR = new THREE.Mesh(spWingGeo, spWingMat);
      swR.position.x = 0.18;
      // 追光音灵下方柔和垂落星辉导引光柱，在 38m 辽阔冰面上老远即可一眼锁定音灵方位！
      const spBeacon = new THREE.Mesh(
        new THREE.CylinderGeometry(0.16, 0.58, 1.35, 16, 1, true),
        new THREE.MeshBasicMaterial({
          color: 0xffe074,
          transparent: true,
          opacity: 0.36,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          side: THREE.DoubleSide,
        })
      );
      spBeacon.position.y = -0.62;
      spGrp.add(spCore, spHalo, swL, swR, spBeacon);
      spGrp.scale.setScalar(1.36);

      const firstPad = this.icePads[this.iceMusicSpirit.targetPadIdx];
      spGrp.position.set(firstPad.x, 1.15, firstPad.z);
      this.iceMusicSpirit.group = spGrp;
      this.iceMusicSpirit.wingL = swL;
      this.iceMusicSpirit.wingR = swR;
      this.iceMusicSpirit.fromPos.set(firstPad.x, 1.15, firstPad.z);
      this.iceMusicSpirit.toPos.set(firstPad.x, 1.15, firstPad.z);
      this.rootGroup.add(spGrp);
      this.worldRegNodes.push({ obj: spGrp, r: Math.hypot(firstPad.x, firstPad.z), liftY: 0.65 });

      const lotusGeo = new THREE.RingGeometry(0.85, 1.18, 48);
      lotusGeo.rotateX(-Math.PI / 2);
      this.iceLotusRing = new THREE.Mesh(
        lotusGeo,
        new THREE.MeshBasicMaterial({
          color: 0x5efce8,
          transparent: true,
          opacity: 0.0,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
          side: THREE.DoubleSide,
        })
      );
      this.iceLotusRing.position.set(this.lakeCenter.x, 0.19, this.lakeCenter.z);
      this.iceLotusRing.visible = false;
      this.rootGroup.add(this.iceLotusRing);
    }

    // 7) 投射物与粒子池
    {
      const heartGeo = createHeartGeometry();
      const heartMat = new THREE.MeshStandardMaterial({
        color: 0xff6b96,
        emissive: 0xff3b78,
        emissiveIntensity: 0.95,
        roughness: 0.35,
      });
      const MAX_HEARTS = 24;
      this.heartIM = new THREE.InstancedMesh(heartGeo, heartMat, MAX_HEARTS);
      this.heartIM.frustumCulled = false;
      this.heartIM.castShadow = false;
      this.heartIM.count = 0;
      this.scene.add(this.heartIM);
      for (let i = 0; i < MAX_HEARTS; i++) {
        this.heartsPool.push({
          active: false,
          life: 0,
          maxLife: 1.7,
          pos: new THREE.Vector3(0, -999, 0),
          vy: 1.2,
          phase: i * 1.1,
        });
        this._dummy.position.set(0, -999, 0);
        this._dummy.scale.setScalar(0.0001);
        this._dummy.updateMatrix();
        this.heartIM.setMatrixAt(i, this._dummy.matrix);
      }
      this.heartIM.instanceMatrix.needsUpdate = true;

      const ftGrp = new THREE.Group();
      ftGrp.add(
        new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.34, 10).rotateX(Math.PI * 0.5), matOrange),
        new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.14, 7).rotateX(-Math.PI * 0.5).translate(0, 0, -0.2), matPine)
      );
      ftGrp.position.set(0, -999, 0);
      this.scene.add(ftGrp);
      this.flyingTreat.group = ftGrp;

      this.deerRudolphNoseHalo = new THREE.Mesh(new THREE.SphereGeometry(0.082, 12, 10), matGlowRed);
      this.deerRudolphNoseHalo.position.set(0, -999, 0);
      this.scene.add(this.deerRudolphNoseHalo);

      // 高速穿环飞翼心愿信箭
      const shotGrp = new THREE.Group();
      const flEnv = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.06, 0.32), matCream);
      const flSeal = new THREE.Mesh(new THREE.CylinderGeometry(0.065, 0.065, 0.07, 12), matGold);
      const wingGeo = new THREE.PlaneGeometry(0.42, 0.24);
      wingGeo.translate(0.21, 0, 0);
      const wingMat = new THREE.MeshBasicMaterial({
        color: 0xffe885,
        transparent: true,
        opacity: 0.92,
        side: THREE.DoubleSide,
      });
      const wL = new THREE.Mesh(wingGeo, wingMat);
      wL.rotation.y = Math.PI;
      wL.position.x = -0.20;
      const wR = new THREE.Mesh(wingGeo, wingMat);
      wR.position.x = 0.20;
      shotGrp.add(flEnv, flSeal, wL, wR);
      shotGrp.position.set(0, -999, 0);
      this.scene.add(shotGrp);
      this.aimedWingedShot.group = shotGrp;
      this.aimedWingedShot.wingL = wL;
      this.aimedWingedShot.wingR = wR;

      const starMesh = new THREE.Mesh(
        new THREE.OctahedronGeometry(0.36, 0),
        new THREE.MeshBasicMaterial({ color: 0xffe47a })
      );
      starMesh.position.set(0, -999, 0);
      this.scene.add(starMesh);
      this.risingWishStar.mesh = starMesh;

      // 萤火星光引路带
      this.guideGeo = new THREE.BufferGeometry();
      this.guidePosArr = new Float32Array(this.GUIDE_COUNT * 3);
      this.guideSizeArr = new Float32Array(this.GUIDE_COUNT);
      const guidePhase = new Float32Array(this.GUIDE_COUNT);
      const guideCol = new Float32Array(this.GUIDE_COUNT * 3);
      for (let i = 0; i < this.GUIDE_COUNT; i++) {
        this.guidePosArr[i * 3 + 1] = -999;
        this.guideSizeArr[i] = 0;
        guidePhase[i] = (i / this.GUIDE_COUNT) * Math.PI * 2;
        guideCol[i * 3] = i % 3 === 0 ? 0.45 : 1.0;
        guideCol[i * 3 + 1] = i % 3 === 0 ? 0.98 : 0.85;
        guideCol[i * 3 + 2] = i % 3 === 0 ? 0.90 : 0.38;
      }
      this.guideGeo.setAttribute('position', new THREE.BufferAttribute(this.guidePosArr, 3));
      this.guideGeo.setAttribute('aSize', new THREE.BufferAttribute(this.guideSizeArr, 1));
      this.guideGeo.setAttribute('aPhase', new THREE.BufferAttribute(guidePhase, 1));
      this.guideGeo.setAttribute('aColor', new THREE.BufferAttribute(guideCol, 3));
      this.guideMat = createGlowParticleMaterial(0.88);
      this.guidePts = new THREE.Points(this.guideGeo, this.guideMat);
      this.guidePts.frustumCulled = false;
      this.guidePts.renderOrder = 7;
      this.scene.add(this.guidePts);
    }

    this._syncStoryCardDOM();
    this._ready = true;
  }

  getWarmupNodes() {
    return [
      this.rootGroup,
      this.volumetricCampfireMesh,
      this.bellRopeTubeMesh,
      this.bellRopeKnotMesh,
      this.postboxAimDotsIM,
      this.heartIM,
      this.flyingTreat.group,
      this.deerRudolphNoseHalo,
      this.aimedWingedShot.group,
      this.ferrisTargetRing,
      this.risingWishStar.mesh,
      this.bellWaveRing,
      this.iceLotusRing,
      this.icePads[0]?.pillar,
      this.mallowMiniFlame,
      this.customSnowmenPool[0]?.grp,
      this.customSnowmenPool[0]?.crownGold,
      this.snowmanOutfits[0]?.root,
      this.guidePts,
    ].filter(Boolean);
  }

  getCampfireLightBoost() {
    return this.uFireStoke ? this.uFireStoke.value : 1.0;
  }

  stokeCampfire(hero = null) {
    this.campfireStokeTimer = 4.6;
    this.warmCocoaBuffTimer = Math.max(this.warmCocoaBuffTimer, 14.0);
    if (hero) hero.play('cheer');
    this._playSoftCelesta(392.0, 0.38, 0.22, 0);
    this._playSoftCelesta(587.33, 0.48, 0.24, 0.05);
    this._playSoftCelesta(783.99, 0.60, 0.22, 0.11);
    if (this.musicBox) this.musicBox.playSleighBellBurst();
    this._v1.set(this.campfireWorldPos.x, this.campfireWorldPos.y + 0.85, this.campfireWorldPos.z);
    if (this.gameplay) {
      this.gameplay.spawnRainbowBurst(this._v1, 28, 'gold', 1.32);
    }
    this.onJuiceImpulse(0.16);
    this.showToast('🔥 噼啪——！投入松脂果球，篝火体积流焰轰然升腾，周身获得 14 秒暖冬轻盈加速！');
    return true;
  }

  // ============================================================================
  // 开放式第三人称状态与输入接口（绝不锁死相机、绝不隐藏主角！）
  // ============================================================================
  isStageActive() {
    return Boolean(this.stage && this.stage.active);
  }

  shouldShowHeroInStage() {
    return true;
  }

  getSpeedMultiplier() {
    let mult = 1.0;
    if (this.warmCocoaBuffTimer > 0) mult *= 1.24;
    if (this.iceBoostTimer > 0) mult *= 1.28;
    if (this.activePushedBall && this.activePushedBall.active && this.activePushedBall._activelyRolling) {
      const heavyT = clamp((this.activePushedBall.radius - 0.38) / (1.12 - 0.38), 0, 1);
      mult *= lerp(0.95, 0.76, heavyT);
    }
    return mult;
  }

  getSnowballPushStandOff(radius) {
    return radius + lerp(0.315, 0.402, clamp((radius - 0.38) / 0.52, 0, 1));
  }

  getHeroPushSnowballInfo() {
    const b = this.activePushedBall;
    if (!b || !b.active || b.kickedTimer > 0) return null;
    return {
      kind: 'snowball',
      center: b.mesh.position,
      radius: b.radius,
      activelyRolling: Boolean(b._activelyRolling),
    };
  }

  getHeroPhysicalToyIKTarget() {
    const sb = this.getHeroPushSnowballInfo();
    if (sb) return sb;
    if (this.stage.active && this.stage.mode === 'bell') {
      const pull01 = clamp(
        this.stage.bellDragging
          ? this.stage.bellPullAngle / 1.18
          : Math.max(0, this.stage.bellTheta) / 1.18,
        0,
        1
      );
      return {
        kind: 'bell',
        bellX: this.prayerBellPos.x,
        bellZ: this.prayerBellPos.z,
        pull01,
      };
    }
    if (this.stage.active && this.stage.mode === 'cocoa' && this.handheldSkewerGroup) {
      return {
        kind: 'cocoa',
        skewerGroup: this.handheldSkewerGroup,
        prox: this.stage.roastProximity,
      };
    }
    return null;
  }

  _syncBellRope3D(tipX, tipY, tipZ, endX, endY, endZ) {
    if (!this.bellRopeTubeMesh || !this.bellRopeKnotMesh) return;
    this._ropeDir.set(endX - tipX, endY - tipY, endZ - tipZ);
    const len = Math.max(0.08, this._ropeDir.length());
    this._ropeMid.set((tipX + endX) * 0.5, (tipY + endY) * 0.5, (tipZ + endZ) * 0.5);
    this._ropeDir.multiplyScalar(1.0 / len);
    this._ropeQuat.setFromUnitVectors(this._ropeUp, this._ropeDir);
    this.bellRopeTubeMesh.position.copy(this._ropeMid);
    this.bellRopeTubeMesh.quaternion.copy(this._ropeQuat);
    this.bellRopeTubeMesh.scale.set(1.0, len, 1.0);
    this.bellRopeKnotMesh.position.set(endX, endY, endZ);
  }

  setBellRopeHandGrip(worldGripPos) {
    if (!worldGripPos || !this.tautBellRopeGeo || !this.stage.active || this.stage.mode !== 'bell') return;
    const posArr = this.tautBellRopeGeo.attributes.position.array;
    posArr[3] = worldGripPos.x;
    posArr[4] = worldGripPos.y;
    posArr[5] = worldGripPos.z;
    this.tautBellRopeGeo.attributes.position.needsUpdate = true;
    this._syncBellRope3D(posArr[0], posArr[1], posArr[2], worldGripPos.x, worldGripPos.y, worldGripPos.z);
  }

  hasKickableSnowball() {
    return Boolean(this.activePushedBall && this.activePushedBall.radius >= 0.46);
  }

  kickActiveSnowball(forwardDir, hero) {
    const b = this.activePushedBall;
    if (!b || !b.active || b.radius < 0.46) return false;
    b._activelyRolling = false;
    if (hero) hero.play('jump');
    b.vx = forwardDir.x * 15.8;
    b.vz = forwardDir.z * 15.8;
    b.kickedTimer = 2.6;
    b.strikeHits = 0;
    this.activePushedBall = null;
    if (this.musicBox) this.musicBox.playSnowballThrow();
    this.onJuiceImpulse(0.20);
    this.showToast('🎳 蓄力猛踢巨型保龄雪球！快看它把前方的雪人与吉祥物撞飞上天！');
    return true;
  }

  closeStage() {
    if (!this.stage.active) return;
    this.stage.active = false;
    this.stage.bellDragging = false;
    this.stage.bellPullAngle = 0;
    this.stage.mallowOnFire = false;
    this.postboxLockedOn = false;
    if (this.mallowMiniFlame) this.mallowMiniFlame.visible = false;
    if (this.ferrisTargetRing) this.ferrisTargetRing.visible = false;
    if (this.postboxAimDotsIM) this.postboxAimDotsIM.visible = false;
    if (this.handheldSkewerGroup) {
      this.handheldSkewerGroup.position.set(this.cocoaTablePos.x, this.cocoaTablePos.y + 0.96, this.cocoaTablePos.z);
      this.handheldSkewerGroup.rotation.set(0, 0, 0);
    }
    document.body.classList.remove('cozy-stage-open');
  }

  handleStagePointerDown(clientX, clientY, button = 0) {
    if (!this.stage.active || button !== 0) return false;
    const ap = toAppCoords(clientX, clientY);
    if (this.stage.mode === 'bell') {
      this.stage.bellDragging = true;
      this.stage.bellDragStartY = ap.y;
      this.stage.bellPullPx = 0;
      this.stage.bellLastRatchetStep = 0;
      return true;
    }
    return false;
  }

  handleStagePointerMove(
    clientX,
    clientY,
    movementX = 0,
    movementY = 0,
    isPointerLocked = false,
    buttons = 0
  ) {
    if (!this.stage.active) return false;
    const ap = toAppCoords(clientX, clientY);
    const { width: appW, height: appH } = getAppSize();

    // 1) 🔔 物理弹弓往下拽钟绳：同时兼容普通鼠标与 V 键锁定自由光标模式 (movementY)！
    if (this.stage.mode === 'bell' && this.stage.bellDragging) {
      const maxPull = Math.max(120, appH * 0.30);
      if (isPointerLocked) {
        this.stage.bellPullPx = clamp(this.stage.bellPullPx + movementY * 1.45, 0, maxPull);
      } else {
        this.stage.bellPullPx = Math.max(0, ap.y - this.stage.bellDragStartY);
      }
      this.stage.bellPullAngle = clamp(this.stage.bellPullPx / maxPull, 0, 1.0) * 1.18;
      const step = Math.floor((this.stage.bellPullAngle / 1.18) * 6);
      if (step > this.stage.bellLastRatchetStep) {
        this.stage.bellLastRatchetStep = step;
        this._playSoftCelesta(330 + step * 68, 0.16, 0.16);
      }
      this._syncBellHUD();
      return true;
    }

    // 2) 🔥 鼠标直控 3D 烤棉花糖竹签（同时支持可见光标与 V 键锁定光标 movementX/Y；着火时快速左右晃动吹灭！）
    if (this.stage.mode === 'cocoa') {
      if (isPointerLocked) {
        // 锁定光标下若按住右键允许微调相机视角，不按右键时移动鼠标直接精准推拉/翻转手中竹签！
        if ((buttons & 2) !== 0) return false;
        this.stage.roastVirtX = clamp(this.stage.roastVirtX + movementX / Math.max(200, appW * 0.24), -1, 1);
        this.stage.roastVirtY = clamp(this.stage.roastVirtY + movementY / Math.max(165, appH * 0.24), 0, 1);
        this.stage.roastProximity = this.stage.roastVirtY;
        this.stage.roastSpinAngle = this.stage.roastVirtX * 1.85;
        const dx = Math.abs(movementX);
        if (this.stage.mallowOnFire && dx > 3) {
          this.stage.shakeAccum += dx * 1.25;
          if (this.stage.shakeAccum > 185) {
            this._extinguishMarshmallowFlame();
          }
        }
        return true;
      }

      const normX = clamp(ap.x / Math.max(1, appW), 0, 1) * 2 - 1;
      const normY = clamp(ap.y / Math.max(1, appH), 0, 1); // 越往下越伸进篝火中心
      this.stage.roastProximity = clamp((normY - 0.18) / 0.64, 0, 1);
      this.stage.roastSpinAngle = normX * 1.85;

      const dx = Math.abs(ap.x - this.stage.lastMouseX);
      this.stage.lastMouseX = ap.x;
      if (this.stage.mallowOnFire && dx > 4) {
        this.stage.shakeAccum += dx;
        if (this.stage.shakeAccum > 185) {
          this._extinguishMarshmallowFlame();
        }
      }
      return false; // 可见光标下返回 false 让拖拽仍可自由微调视角！
    }

    return false;
  }

  handleStagePointerUp(button = 0) {
    if (!this.stage.active || button !== 0) return false;
    if (this.stage.mode === 'bell' && this.stage.bellDragging) {
      this.stage.bellDragging = false;
      const pulled = this.stage.bellPullAngle;
      this.stage.bellPullAngle = 0;
      if (pulled > 0.14) {
        this._releaseBellSlingshot(pulled);
      }
      return true;
    }
    if (this.stage.mode === 'cocoa') {
      if (this.stage.mallowOnFire) {
        this._extinguishMarshmallowFlame();
      } else {
        this._tossAndEatMarshmallow();
      }
      return true;
    }
    if (this.stage.mode === 'postbox') {
      this._fireAimedWingedWish();
      return true;
    }
    return false;
  }

  handleStageKeyDown(e) {
    if (!this.stage.active) return false;
    if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) {
      if (e.code === 'Escape') {
        e.target.blur();
        this.closeStage();
        return true;
      }
      if (e.code === 'Enter' && this.stage.mode === 'postbox') {
        e.target.blur();
        this._fireAimedWingedWish();
        return true;
      }
      return false;
    }
    if (e.code === 'Escape') {
      this.closeStage();
      return true;
    }
    if (this.stage.mode === 'postbox' && ['Digit1', 'Digit2', 'Digit3', 'Digit4'].includes(e.code)) {
      const idx = parseInt(e.code.slice(-1), 10) - 1;
      if (POSTCARD_PRESETS[idx]) {
        this.stage.presetIdx = idx;
        this.stage.customWishText = POSTCARD_PRESETS[idx].wish;
        this._renderStageDockDOM();
        this._playSoftCelesta(523.25 + idx * 88, 0.25, 0.18);
      }
      return true;
    }
    if (e.code === 'KeyG' && this.stage.mode === 'cocoa') {
      e.preventDefault();
      this.stokeCampfire(this.stage.ctxRefs.hero);
      return true;
    }
    if (e.code === 'Space') {
      e.preventDefault();
      if (this.stage.mode === 'bell') {
        this._pumpBellSwingImpulse();
        return true;
      }
      if (this.stage.mode === 'cocoa') {
        if (this.stage.mallowOnFire) this._extinguishMarshmallowFlame();
        else this._tossAndEatMarshmallow();
        return true;
      }
      if (this.stage.mode === 'postbox') {
        this._fireAimedWingedWish();
        return true;
      }
    }
    return false;
  }

  handleStageKeyUp() {
    return false;
  }

  _playSoftCelesta(freq, dur = 0.65, gain = 0.28, delay = 0) {
    if (this.musicBox && typeof this.musicBox._playCelestaNote === 'function') {
      this.musicBox._ensureContext?.();
      this.musicBox._playCelestaNote(freq, dur, gain, delay);
    } else if (this.musicBox) {
      this.musicBox.playLanternWishChime();
    }
  }

  // ============================================================================
  // 极简物理玩具浮条渲染（零按钮菜单感，95% 画面纯粹通透）
  // ============================================================================
  _bindDomEvents() {
    const toggleBtn = document.getElementById('story-card-toggle');
    const miniPill = document.getElementById('story-mini-pill');
    const guideBtn = document.getElementById('story-btn-guide');
    const goBtn = document.getElementById('story-btn-go');
    const stageCloseBtn = document.getElementById('cozy-stage-close');

    toggleBtn?.addEventListener('click', (e) => {
      e.stopPropagation();
      this.storyCollapsed = true;
      this._syncStoryCardDOM();
    });
    miniPill?.addEventListener('click', (e) => {
      e.stopPropagation();
      this.storyCollapsed = false;
      this._syncStoryCardDOM();
    });
    stageCloseBtn?.addEventListener('click', (e) => {
      e.stopPropagation();
      this.closeStage();
    });

    guideBtn?.addEventListener('click', (e) => {
      e.stopPropagation();
      if (this.storyCompleted) {
        this.onOpenBlessingEditor();
        return;
      }
      const ch = STORY_CHAPTERS[this.chapterIdx];
      if (ch) {
        this.guideHighlightTimer = 8.0;
        this.onCameraGuideTo(ch.target);
        this.showToast(`✨ 金色萤火星路已点亮：前往体验【${ch.title}】！`);
      }
    });
    goBtn?.addEventListener('click', (e) => {
      e.stopPropagation();
      if (this.storyCompleted) {
        this.executeCozyInteraction({ type: 'prayer_bell' }, this.stage.ctxRefs);
        return;
      }
      const ch = STORY_CHAPTERS[this.chapterIdx];
      if (!ch) return;
      if (ch.teleportKey) {
        this.onTeleportRequest(ch.teleportKey);
        this.guideHighlightTimer = 7.0;
      } else {
        this.guideHighlightTimer = 8.0;
        this.onCameraGuideTo(ch.target);
      }
    });
  }

  _openStage(mode, ctx = {}) {
    this.stage.active = true;
    this.stage.mode = mode;
    this.stage.bellDragging = false;
    this.stage.bellPullAngle = 0;
    if (ctx.plazaGreeterRefs) this.stage.ctxRefs.plazaGreeterRefs = ctx.plazaGreeterRefs;
    if (ctx.partySnowmen) this.stage.ctxRefs.partySnowmen = ctx.partySnowmen;
    if (ctx.hero) this.stage.ctxRefs.hero = ctx.hero;
    if (ctx.mascots) this.stage.ctxRefs.mascots = ctx.mascots;
    this.postboxLockedOn = false;
    if (this.ferrisTargetRing) this.ferrisTargetRing.visible = mode === 'postbox';
    if (this.postboxAimDotsIM) this.postboxAimDotsIM.visible = mode === 'postbox';
    document.body.classList.add('cozy-stage-open');
    this._renderStageDockDOM();
  }

  _renderStageDockDOM() {
    const tagEl = document.getElementById('cozy-stage-tag');
    const titleEl = document.getElementById('cozy-stage-title');
    const subEl = document.getElementById('cozy-stage-sub');
    const bodyEl = document.getElementById('cozy-stage-body');
    if (!bodyEl || !titleEl || !subEl || !tagEl) return;

    const st = this.stage;

    if (st.mode === 'bell') {
      tagEl.textContent = '物理拉绳大摆钟';
      titleEl.textContent = '🔔 按住鼠标往下拽绳松手弹射！（或连按空格荡大摆）';
      subEl.textContent = '拉得越满冲击波越强，震飞全场雪人与吉祥物！共振蓄满 100% 触发金钟 360° 翻顶大回环（走动随时松手）';
      bodyEl.innerHTML = `
        <div class="cozy-meter-row" style="margin-bottom:0;">
          <span class="cozy-meter-label" id="cozy-bell-lbl">⚡ 钟摆共振</span>
          <div class="cozy-meter-track">
            <div class="cozy-meter-fill" id="cozy-bell-fill" style="width:${st.bellResonance}%"></div>
          </div>
          <span class="cozy-meter-val" id="cozy-bell-val">${Math.round(st.bellResonance)}%</span>
        </div>
      `;
      return;
    }

    if (st.mode === 'cocoa') {
      tagEl.textContent = '直控篝火烤签';
      titleEl.textContent = '🔥 移动鼠标把竹签伸进体积流焰翻转烘烤 · 左键点击抛起一口吃掉！';
      subEl.textContent = '烤到金色虚线框【完美焦糖金】最香甜！若烤过头着火，快速左右摇晃鼠标吹灭火苗（走动随时离开）';
      bodyEl.innerHTML = `
        <div class="cozy-meter-row" style="margin-bottom:0;">
          <span class="cozy-meter-label">🔥 实时火候</span>
          <div class="cozy-meter-track">
            <div class="cozy-meter-sweet"></div>
            <div class="cozy-meter-fill" id="cozy-roast-fill" style="width:${st.roastHeat}%"></div>
          </div>
          <span class="cozy-meter-val" id="cozy-roast-val">奶霜雪白</span>
          <button type="button" class="cozy-act-btn" id="cozy-btn-stoke-fire" style="margin-left:8px;padding:4px 10px;">🔥 添松果旺火 (G)</button>
        </div>
      `;
      document.getElementById('cozy-btn-stoke-fire')?.addEventListener('click', (ev) => {
        ev.stopPropagation();
        this.stokeCampfire(this.stage.ctxRefs.hero);
      });
      return;
    }

    if (st.mode === 'postbox') {
      tagEl.textContent = '穿环飞翼弹射';
      titleEl.textContent = '🎯 移动视角瞄准 42m 摩天轮发光金环 · 左键/空格发射飞翼心愿信！';
      subEl.textContent = '射穿摩天轮中心金环即触发【穿环大满贯】并将心愿写上夜空！';
      const presetBtns = POSTCARD_PRESETS.map(
        (p, idx) =>
          `<button type="button" class="cozy-act-btn ${idx === st.presetIdx ? 'primary' : ''}" data-wish-preset="${idx}">${p.btn}</button>`
      ).join('');
      bodyEl.innerHTML = `
        <div class="cozy-postcard-row" style="margin-bottom:6px;">
          <input type="text" id="cozy-wish-input" maxlength="28" value="${st.customWishText.replace(/"/g, '&quot;')}" placeholder="输入你的心愿，射穿摩天轮写上夜空..." />
          <button type="button" class="cozy-act-btn primary" id="cozy-btn-wax-send">🚀 发射 (Space)</button>
        </div>
        <div class="cozy-btn-row">${presetBtns}</div>
      `;
      const inputEl = document.getElementById('cozy-wish-input');
      inputEl?.addEventListener('input', () => {
        st.customWishText = inputEl.value;
      });
      bodyEl.querySelectorAll('[data-wish-preset]').forEach((btn) => {
        btn.addEventListener('click', (ev) => {
          ev.stopPropagation();
          const idx = parseInt(btn.dataset.wishPreset, 10) || 0;
          st.presetIdx = idx;
          st.customWishText = POSTCARD_PRESETS[idx].wish;
          this._renderStageDockDOM();
        });
      });
      document.getElementById('cozy-btn-wax-send')?.addEventListener('click', (ev) => {
        ev.stopPropagation();
        if (inputEl && inputEl.value.trim()) st.customWishText = inputEl.value.trim();
        this._fireAimedWingedWish();
      });
    }
  }

  // ============================================================================
  // 1) 🔔 物理弹弓拽钟绳 & 360° 翻顶金钟冲击波物理
  // ============================================================================
  _syncBellHUD() {
    const fillEl = document.getElementById('cozy-bell-fill');
    const valEl = document.getElementById('cozy-bell-val');
    const lblEl = document.getElementById('cozy-bell-lbl');
    if (!fillEl || !valEl) return;
    if (this.stage.bellDragging) {
      const pullPct = Math.round((this.stage.bellPullAngle / 1.18) * 100);
      if (lblEl) lblEl.textContent = '🏹 拉绳张力';
      fillEl.style.width = `${pullPct}%`;
      valEl.textContent = `松手弹射 ${pullPct}%`;
    } else {
      if (lblEl) lblEl.textContent = '⚡ 钟摆共振';
      fillEl.style.width = `${Math.round(this.stage.bellResonance)}%`;
      valEl.textContent = `${Math.round(this.stage.bellResonance)}%`;
    }
  }

  _releaseBellSlingshot(pulledAngle) {
    const power01 = clamp(pulledAngle / 1.18, 0.15, 1.0);
    this.stage.bellTheta = pulledAngle;
    this.stage.bellOmega = -pulledAngle * 8.6;
    if (this.stage.ctxRefs.hero) this.stage.ctxRefs.hero.play('cheer');
    this._triggerBellPhysicalClang(power01);
  }

  _pumpBellSwingImpulse() {
    // 顺着当前钟摆速度方向猛推一把，就像荡秋千越荡越高！
    const dir = Math.abs(this.stage.bellOmega) < 0.2 ? -1 : Math.sign(this.stage.bellOmega);
    this.stage.bellOmega = clamp(this.stage.bellOmega + dir * 4.4, -12.5, 12.5);
    const power01 = clamp(Math.abs(this.stage.bellOmega) / 9.5, 0.28, 1.0);
    if (this.stage.ctxRefs.hero) this.stage.ctxRefs.hero.play('cheer');
    this._triggerBellPhysicalClang(power01);
  }

  _triggerBellPhysicalClang(power01) {
    this.bellWaveTimer = 1.65;
    this.onJuiceImpulse(0.14 + power01 * 0.22);

    // 真实音高与泛音厚度随拉绳力度动态变化！
    const baseFreq = 392.0 + power01 * 131.25;
    this._playSoftCelesta(baseFreq * 0.5, 1.35, 0.26 + power01 * 0.16, 0);
    this._playSoftCelesta(baseFreq, 1.15, 0.28 + power01 * 0.14, 0.02);
    this._playSoftCelesta(baseFreq * 1.5, 0.95, 0.18 * power01, 0.06);
    if (power01 > 0.55 && this.musicBox) this.musicBox.playSleighBellBurst();

    // 物理声波冲击：把半径 26m 内所有雪人与 3D 照片吉祥物震得欢快蹦上天！
    const shockR = 12.0 + power01 * 22.0;
    const { partySnowmen, plazaGreeterRefs, mascots } = this.stage.ctxRefs;
    if (partySnowmen) {
      for (const sm of partySnowmen) {
        if (!sm.obj) continue;
        const d = Math.hypot(sm.obj.position.x - this.prayerBellPos.x, sm.obj.position.z - this.prayerBellPos.z);
        if (d < shockR) {
          sm.hitBounceVel = 4.2 + power01 * 4.5;
          sm.spinTimer = 1.2 + power01 * 1.6;
          sm.squashT = 0.001;
        }
      }
    }
    for (const csm of this.customSnowmenPool) {
      if (csm.active) csm.bounceVel = 4.5 + power01 * 4.0;
    }
    if (plazaGreeterRefs) {
      for (const gr of plazaGreeterRefs) gr.cheerTimer = 2.5 + power01 * 2.0;
    }
    const liveMascots = mascots || (typeof window !== 'undefined' && window.__treeMagic ? window.__treeMagic.mascots : null);
    if (liveMascots) {
      for (const m of liveMascots) {
        if (!m || !m.pos || typeof m.launch !== 'function' || m.busy) continue;
        const d = Math.hypot(m.pos.x - this.prayerBellPos.x, m.pos.z - this.prayerBellPos.z);
        if (d < shockR) {
          this._v1.set(m.pos.x - this.prayerBellPos.x, 0, m.pos.z - this.prayerBellPos.z).normalize();
          m.launch(
            m.pos.clone().setY(m.pos.y + 0.25),
            new THREE.Vector3(this._v1.x * 1.6 * power01, 4.2 + power01 * 4.6, this._v1.z * 1.6 * power01)
          );
        }
      }
    }

    const gain = Math.round(26 + power01 * 52);
    this.stage.bellResonance = clamp(this.stage.bellResonance + gain, 0, 100);
    this._syncBellHUD();

    this._v1.set(this.prayerBellPos.x, this.prayerBellPos.y + 2.1, this.prayerBellPos.z);
    if (this.gameplay) this.gameplay.spawnRainbowBurst(this._v1, Math.round(16 + power01 * 24), 'gold', 0.9 + power01 * 0.6);

    if (this.stage.bellResonance >= 100) {
      // 触发 360° 翻顶大回环金钟终章！
      this.stage.bellFlipTimer = 1.65;
      this.stage.bellResonance = 0;
      this.closeStage();
      this.triggerPrayerBellFinale({
        replay: this.storyCompleted,
        plazaGreeterRefs,
        partySnowmen,
      });
    }
  }

  // ============================================================================
  // 2) 🔥 鼠标直控篝火烤棉花糖 & 过火着火摇鼠标吹灭
  // ============================================================================
  _extinguishMarshmallowFlame() {
    this.stage.mallowOnFire = false;
    this.stage.shakeAccum = 0;
    this.stage.roastHeat = 84; // 吹灭后留下外焦里嫩的微焦焦糖层！
    if (this.mallowMiniFlame) this.mallowMiniFlame.visible = false;
    this._playSoftCelesta(783.99, 0.45, 0.25);
    if (this.gameplay && this.handheldSkewerGroup) {
      this.gameplay.spawnRainbowBurst(this.handheldSkewerGroup.position, 18, 'snow', 0.85);
    }
    this.showToast('💨 呼——！火苗被你摇灭啦！外脆里糯的焦香棉花糖正好可以左键一口吃掉！');
  }

  _tossAndEatMarshmallow() {
    const h = this.stage.roastHeat;
    const hero = this.stage.ctxRefs.hero;
    if (hero) hero.play('cheer');
    this.stage.cocoaClinkTimer = 1.1;

    const isGolden = h >= 58 && h <= 92;
    this.warmCocoaBuffTimer = 35.0;
    this._v1.set(this.cocoaTablePos.x, this.cocoaTablePos.y + 1.35, this.cocoaTablePos.z);
    this.spawnFloatingHearts(this._v1, isGolden ? 9 : 5);
    if (this.gameplay) this.gameplay.spawnRainbowBurst(this._v1, isGolden ? 28 : 16, 'gold', 1.15);
    [523.25, 659.25, 783.99, 1046.5].forEach((f, i) => this._playSoftCelesta(f, 0.55, 0.26, i * 0.07));
    this.onJuiceImpulse(0.16);

    // 重新串上两颗新鲜棉花糖可继续玩，或直接跑开享受加速光环！
    this.stage.roastHeat = 0;
    this._updateRoastMallowVisuals();

    if (!this.storyCompleted && this.chapterIdx === 1) {
      this._launchWishStarToTree(this.cocoaTablePos, 1);
      this.showToast('🌟 咔嚓爆浆！第二颗心愿星飞向树顶 + 获得35秒【暖流冲刺加速】，快去西北冰湖追逐音灵吧！');
      this.closeStage();
    } else {
      this.showToast(
        isGolden
          ? '😋 完美拉丝焦糖金棉花糖！获得 35 秒【热可可暖流冲刺加速】（可继续烤下一串或走开漫游）！'
          : '😋 香甜软糯棉花糖下肚！获得 35 秒【暖流冲刺加速】（烤到金色虚线框口感更绝哦）！'
      );
    }
  }

  _updateRoastMallowVisuals() {
    const h = this.stage.roastHeat;
    const fillEl = document.getElementById('cozy-roast-fill');
    const valEl = document.getElementById('cozy-roast-val');
    if (fillEl) fillEl.style.width = `${h.toFixed(1)}%`;
    if (valEl) {
      valEl.textContent = this.stage.mallowOnFire
        ? '🔥着火啦!摇鼠标!'
        : h < 25
          ? '奶霜雪白'
          : h < 58
            ? '微暖浅麦'
            : h <= 90
              ? '✨完美焦糖金'
              : '炭烤脆皮';
    }
    if (this.roastMallowMat) {
      if (h <= 65) {
        const t = h / 65;
        this._colorA.setHex(0xfbf3e4);
        this._colorB.setHex(0xf5a623);
        this.roastMallowMat.color.copy(this._colorA).lerp(this._colorB, t);
        this.roastMallowMat.roughness = lerp(0.76, 0.22, t);
        this.roastMallowMat.emissive.setHex(0xc85a08);
        this.roastMallowMat.emissiveIntensity = lerp(0.10, 0.46, t);
      } else {
        const t = (h - 65) / 35;
        this._colorA.setHex(0xf5a623);
        this._colorB.setHex(0x36180a);
        this.roastMallowMat.color.copy(this._colorA).lerp(this._colorB, t);
        this.roastMallowMat.roughness = lerp(0.22, 0.88, t);
        this.roastMallowMat.emissive.setHex(0xff4500);
        this.roastMallowMat.emissiveIntensity = this.stage.mallowOnFire ? 0.95 : lerp(0.46, 0.20, t);
      }
      const puff = 1.0 + Math.sin(clamp(h / 92, 0, 1) * Math.PI * 0.65) * 0.36;
      for (const mm of this.roastMallowMeshes) {
        mm.scale.set(puff, puff, 1.0 + (puff - 1.0) * 0.6);
      }
    }
  }

  // ============================================================================
  // 3) 📮 摩天轮穿环飞翼心愿弹射（自带高仰角弹道补偿，14 颗 3D 流光星珠与真实箭矢 100% 同轨所见即所得！）
  // ============================================================================
  _computePostboxAimDir(outVec) {
    if (!this.camera) {
      return outVec.set(-0.44, 0.83, 0.35).normalize();
    }
    this.camera.getWorldDirection(outVec);
    const camHorizYaw = Math.atan2(outVec.x, outVec.z);
    const camElev = Math.asin(clamp(outVec.y, -0.98, 0.98));
    // 将受限于 [-0.52, 0.72] 的第三人称俯仰角平滑映射至 42m 摩天轮 56° 高空圆心仰角区间
    const launchElev = clamp(camElev * 1.55 + 0.37, 0.08, 1.30);
    const cosE = Math.cos(launchElev);
    return outVec
      .set(Math.sin(camHorizYaw) * cosE, Math.sin(launchElev), Math.cos(camHorizYaw) * cosE)
      .normalize();
  }

  _fireAimedWingedWish() {
    if (!this.camera) return;
    const inputEl = document.getElementById('cozy-wish-input');
    if (inputEl && inputEl.value.trim()) {
      this.stage.customWishText = inputEl.value.trim();
    }
    const wish = (this.stage.customWishText || '').trim() || POSTCARD_PRESETS[this.stage.presetIdx].wish;

    const shot = this.aimedWingedShot;
    shot.active = true;
    shot.age = 0;
    shot.bullseyeTriggered = false;
    shot.wishText = wish;

    this._computePostboxAimDir(this._v1);

    shot.pos.set(this.postboxPos.x, this.postboxPos.y + 1.65, this.postboxPos.z);
    shot.vel.copy(this._v1).multiplyScalar(27.5);
    shot.group.position.copy(shot.pos);

    if (this.stage.ctxRefs.hero) this.stage.ctxRefs.hero.play('cheer');
    if (this.gameplay) this.gameplay.spawnRainbowBurst(shot.pos, 18, 'gold', 0.95);
    this._playSoftCelesta(587.33, 0.35, 0.25, 0);
    this._playSoftCelesta(880.0, 0.45, 0.25, 0.06);
    this.onJuiceImpulse(0.14);

    if (!this.storyCompleted && this.chapterIdx === 3) {
      this._launchWishStarToTree(this.postboxPos, 3);
      this.showToast('🚀 飞翼心愿信已射向摩天轮夜空！第四颗心愿星点亮，瞄准圆心金环还能触发穿环星空写字哦！');
    }
  }

  // ============================================================================
  // 4) ⛄ 真·滚雪球合体堆雪人 & 保龄冲撞物理
  // ============================================================================
  _assembleCustomSnowman(ballA, ballB) {
    const big = ballA.radius >= ballB.radius ? ballA : ballB;
    const small = big === ballA ? ballB : ballA;

    const rBody = clamp(big.radius * 1.08, 0.44, 1.12);
    const rHead = clamp(small.radius * 1.02, 0.26, 0.96);
    const ratio = rHead / Math.max(0.2, rBody);

    const slot = this.customSnowmenPool[this.customSnowmenCursor % this.customSnowmenPool.length];
    this.customSnowmenCursor++;

    const sx = (big.x + small.x) * 0.5;
    const sz = (big.z + small.z) * 0.5;
    const gy = this.sampleGroundHeight(sx, sz, 0.45, false);

    slot.active = true;
    slot.x = sx;
    slot.z = sz;
    slot.baseY = gy;
    slot.rBody = rBody;
    slot.rHead = rHead;
    slot.popT = 0.001;
    slot.bounceY = 0;
    slot.bounceVel = 5.4;

    if (ratio > 0.80) {
      slot.style = 'bighead';
      slot.hatTop.visible = true;
      slot.crownGold.visible = false;
    } else if (ratio < 0.52) {
      slot.style = 'sumo';
      slot.hatTop.visible = true;
      slot.crownGold.visible = false;
    } else {
      slot.style = 'royal';
      slot.hatTop.visible = false;
      slot.crownGold.visible = true;
    }

    slot.grp.position.set(sx, gy, sz);
    slot.baseYaw = Math.atan2(-sx, -sz);
    slot.spinTimer = 0;
    slot.grp.rotation.y = slot.baseYaw;
    slot.bodyBall.scale.set(rBody * 1.06, rBody * 0.94, rBody * 1.06);
    slot.bodyBall.position.y = rBody * 0.88;
    slot.scarf.position.y = rBody * 1.66;
    slot.scarf.scale.setScalar(rBody * 1.45);
    slot.headPivot.position.y = rBody * 1.68;
    slot.headBall.scale.setScalar(rHead);
    slot.headBall.position.y = rHead * 0.78;

    // 消耗两颗雪球，5 秒后在出生点刷新新雪球供继续堆雪人军团或踢保龄！
    for (const b of [ballA, ballB]) {
      b.active = false;
      b.kickedTimer = 0;
      b.respawnTimer = 5.0;
      b.mesh.position.set(0, -999, 0);
      b.halo.visible = false;
    }
    if (this.activePushedBall === ballA || this.activePushedBall === ballB) {
      this.activePushedBall = null;
    }

    this.snowmenBuiltCount++;
    this._v1.set(sx, gy + rBody * 1.8 + rHead, sz);
    this.spawnFloatingHearts(this._v1, 8);
    if (this.gameplay) {
      this.gameplay.spawnRainbowBurst(this._v1, 30, slot.style === 'royal' ? 'gold' : 'snow', 1.25);
    }
    if (this.musicBox) this.musicBox.playSleighBellBurst();
    this.onJuiceImpulse(0.22);

    const titles = {
      bighead: ['🤪 巨无霸大头不倒翁雪人', '头好重呀晃得停不下来~ 你堆的不倒翁比例太搞笑啦！'],
      sumo: ['💪 相扑大力士胖墩雪人', '嘿哈！超稳大肚皮配迷你小脑袋，谁也撞不倒我！'],
      royal: ['👑 黄金比例皇家大师雪人', '哇！教科书级完美黄金比例！本雪人自动加冕鎏金皇冠！'],
    };
    const [spName, spLine] = titles[slot.style];
    this.showNPCSpeech(this._v1, spName, spLine, 5.2);
    this.showToast(`⛄ 砰！两颗雪球合体堆出了【${spName}】（累计亲手堆出 ${this.snowmenBuiltCount} 只真雪人）！`);
  }

  _cheerCustomSnowman(csm, hero = null) {
    if (!csm || !csm.active) return false;
    csm.bounceVel = 6.4;
    csm.spinTimer = 1.45;
    csm.scarfIdx = ((csm.scarfIdx || 0) + 1) % this._sharedScarfMats.length;
    csm.scarf.material = this._sharedScarfMats[csm.scarfIdx];
    const toggleCrown = !csm.crownGold.visible;
    csm.crownGold.visible = toggleCrown;
    csm.hatTop.visible = !toggleCrown;
    if (hero) hero.play('wave');

    this._v1.set(csm.x, csm.baseY + csm.rBody * 1.8 + csm.rHead, csm.z);
    this.spawnFloatingHearts(this._v1, 7);
    if (this.gameplay) {
      this.gameplay.spawnRainbowBurst(this._v1, 24, toggleCrown ? 'gold' : 'rainbow', 1.15);
    }
    if (this.musicBox) this.musicBox.playSleighBellBurst();
    this.onJuiceImpulse(0.14);

    const lines = {
      bighead: ['🤪 巨无霸大头雪人', '嘿嘿！换上新帽子转个圈，我的大脑袋是不是超吸睛！'],
      sumo: ['💪 相扑大力士雪人', '咚咚！看本相扑雪人原地腾空 360° 托马斯回旋！'],
      royal: ['👑 皇家黄金雪人', '叮铃！感谢主人的新装扮，愿你今晚收获满满极光好运！'],
    };
    const [spName, spLine] = lines[csm.style] || lines.royal;
    this.showNPCSpeech(this._v1, spName, spLine, 4.6);
    this.showToast(`⛄ ${spName}开心地原地 360° 欢跳换装，洒出漫天星光糖果！`);
    return true;
  }

  _greetPlazaSanta(santaRef, hero = null) {
    if (santaRef) santaRef.cheerTimer = 3.2;
    if (hero) hero.play('wave');
    const sx = santaRef && santaRef.root ? santaRef.root.position.x : -1.65;
    const sy = santaRef && santaRef.root ? santaRef.root.position.y : 0.45;
    const sz = santaRef && santaRef.root ? santaRef.root.position.z : 12.6;

    this._v1.set(sx, sy + 1.85, sz);
    this.spawnFloatingHearts(this._v1, 9);
    if (this.gameplay) {
      this.gameplay.spawnRainbowBurst(this._v1, 26, 'gold', 1.18);
      this.gameplay.spawnPersonalWishLantern(new THREE.Vector3(sx + 0.55, sy + 1.55, sz + 0.45), false);
    }
    if (this.musicBox) this.musicBox.playSleighBellBurst();
    this.onJuiceImpulse(0.12);

    this._santaLineIdx = ((this._santaLineIdx || 0) + 1) % 4;
    const greetings = [
      'Ho Ho Ho！这盏暖金平安星愿灯送给你，愿你新的一年闪闪发光！',
      '圣诞快乐呀！去东北篝火添颗松果烤焦糖棉花糖，浑身都会暖洋洋的！',
      '西北镜面冰湖的琉璃音灵正在跳舞呢，滑着冰刃去追上它试试看！',
      '身旁的大摆钟能拽出 360° 翻顶大回环哦，敲响它会有漫天金极光庆典！',
    ];
    this.showNPCSpeech(new THREE.Vector3(sx, sy + 2.05, sz), '🎅 圣诞老人', greetings[this._santaLineIdx], 5.6);
    this.showToast('🎅 圣诞老人笑眯眯向你挥手祝福，并为你放飞了一盏专属平安孔明灯！');
    return true;
  }

  _bumpDressExistingSnowman(sm) {
    if (!sm || !sm.obj) return;
    let outfit = sm.cozyOutfit;
    if (!outfit) {
      outfit = this.snowmanOutfits[this.snowmanOutfitCursor % this.snowmanOutfits.length];
      this.snowmanOutfitCursor++;
      sm.cozyOutfit = outfit;
      sm.hasCozyScarf = true;
      sm.obj.add(outfit.root);
      outfit.root.position.set(0, 0, 0);
    } else {
      outfit.hatIdx = (outfit.hatIdx + 1) % outfit.hats.length;
      outfit.scarfIdx = (outfit.scarfIdx + 1) % this._sharedScarfMats.length;
    }
    for (let i = 0; i < outfit.hats.length; i++) outfit.hats[i].visible = i === outfit.hatIdx;
    outfit.scarfMesh.material = this._sharedScarfMats[outfit.scarfIdx];

    sm.hitBounceVel = 6.2;
    sm.spinTimer = 1.8;
    sm.squashT = 0.001;
    this._v1.set(sm.obj.position.x, sm.obj.position.y + 1.55, sm.obj.position.z);
    this.spawnFloatingHearts(this._v1, 5);
    if (this.gameplay) this.gameplay.spawnRainbowBurst(this._v1, 20, 'snow', 1.0);
    if (this.musicBox) this.musicBox.playSleighBellBurst();
    this.showToast('⛄ 撞击盲盒换装！小雪人原地弹跳换上了全新圣诞礼帽与针织围巾（旁边雪地上还能推真雪球堆雪人哦）！');
  }

  // ============================================================================
  // 5) 🎵 镜面冰湖追光音灵连击触发
  // ============================================================================
  _collectIceSpiritNote(pad) {
    const note = ICE_SCALE_NOTES[pad.idx];
    pad.glowTimer = 1.45;
    pad.pillar.visible = true;
    pad.pillarMat.opacity = 0.85;
    pad.padMat.emissiveIntensity = 2.5;

    this.iceCombo++;
    this.iceComboTimer = 5.5;
    this.iceBoostTimer = 1.85; // 踩中音灵瞬间获得滑冰涡轮加速！

    this._playSoftCelesta(note.freq, 0.9, 0.36, 0);
    this._playSoftCelesta(note.freq * 2.0, 0.5, 0.16, 0.03);
    if (this.gameplay) {
      this.gameplay.spawnRainbowBurst(new THREE.Vector3(pad.x, 1.0, pad.z), 22, 'rainbow', 1.1);
    }

    this.iceLotusRing.position.set(pad.x, 0.19, pad.z);
    this.iceLotusRing.material.color.setHex(note.col);
    this.iceLotusTimer = 1.3;
    this.onJuiceImpulse(0.12);

    // 音灵划出高挑金色抛物线飞跃向下一枚旋律踏板！
    const sp = this.iceMusicSpirit;
    sp.fromPos.set(pad.x, 1.15, pad.z);
    sp.stepCursor = (sp.stepCursor + 1) % JINGLE_MELODY_STEPS.length;
    sp.targetPadIdx = JINGLE_MELODY_STEPS[sp.stepCursor];
    const nextPad = this.icePads[sp.targetPadIdx];
    sp.toPos.set(nextPad.x, 1.15, nextPad.z);
    sp.hopT = 0.0;

    this.iceNotesTouched++;
    if (!this.storyCompleted && this.chapterIdx === 2) {
      if (this.iceNotesTouched >= 3) {
        this._eruptFullLakeAuroraFountain();
        this._launchWishStarToTree(new THREE.Vector3(pad.x, 1.0, pad.z), 2);
        this.showToast('🌟 追光滑冰 3 连击达成！全湖八道极光音柱齐鸣，第三颗心愿星飞向树顶！');
      } else {
        this._syncStoryCardDOM();
        this.showToast(`🎵 追上金色音灵！滑冰涡轮加速 + 连击 ×${this.iceCombo}（再追 ${3 - this.iceNotesTouched} 枚点亮心愿星）！`);
      }
    } else if (this.iceCombo > 0 && this.iceCombo % 6 === 0) {
      this._eruptFullLakeAuroraFountain();
      this.showToast(`🎶 冰上音律大师 ×${this.iceCombo} 连击！唤醒全湖八道极光彩虹喷泉！`);
    }
  }

  _eruptFullLakeAuroraFountain() {
    this.icePads.forEach((p, idx) => {
      setTimeout(() => {
        p.glowTimer = 1.6;
        p.pillar.visible = true;
        p.pillarMat.opacity = 0.88;
        this._playSoftCelesta(ICE_SCALE_NOTES[idx].freq, 0.7, 0.22, 0);
      }, idx * 65);
    });
  }

  // ============================================================================
  // 故事引导卡与周围最近交互探测
  // ============================================================================
  _syncStoryCardDOM() {
    const card = document.getElementById('story-journal-card');
    const mini = document.getElementById('story-mini-pill');
    const badgeEl = document.getElementById('story-ch-badge');
    const titleEl = document.getElementById('story-ch-title');
    const descEl = document.getElementById('story-ch-desc');
    const starsEl = document.getElementById('story-star-pips');
    const guideBtn = document.getElementById('story-btn-guide');
    const goBtn = document.getElementById('story-btn-go');
    const miniTxt = document.getElementById('story-mini-text');

    if (!card || !mini) return;
    card.classList.toggle('collapsed', this.storyCollapsed);
    mini.classList.toggle('visible', this.storyCollapsed);

    const filledCount = this.storyCompleted ? 5 : this.chapterIdx;
    if (starsEl) {
      let html = '';
      for (let i = 0; i < 5; i++) {
        html += `<span class="story-pip ${i < filledCount ? 'lit' : i === this.chapterIdx && !this.storyCompleted ? 'cur' : ''}">★</span>`;
      }
      starsEl.innerHTML = html;
    }

    if (this.storyCompleted) {
      if (badgeEl) badgeEl.textContent = '🌟 极光守夜人 · 圆满点亮';
      if (titleEl) titleEl.textContent = '平安夜五颗暖冬心愿星已全部唤醒';
      if (descEl) {
        descEl.textContent =
          '全园玩具随时畅玩：骑鲁道夫踏空飞上摩天轮、推大雪球堆不倒翁雪人或踢保龄、拉弹弓大摆钟、射穿环飞翼心愿箭！';
      }
      if (guideBtn) guideBtn.textContent = '✍️ 写下专属祝福';
      if (goBtn) {
        goBtn.style.display = '';
        goBtn.textContent = '🔔 再玩翻顶大金钟';
      }
      if (miniTxt) miniTxt.textContent = '🌟 暖冬物语 5/5';
      return;
    }

    const ch = STORY_CHAPTERS[this.chapterIdx] || STORY_CHAPTERS[0];
    if (badgeEl) badgeEl.textContent = ch.badge;
    if (titleEl) titleEl.textContent = ch.title;
    if (descEl) {
      if (this.chapterIdx === 2 && this.iceNotesTouched > 0) {
        descEl.textContent = `已追上 ${Math.min(3, this.iceNotesTouched)}/3 次金色追光音灵！继续在镜面冰湖滑行追逐带翅膀的金色音符吧~`;
      } else {
        descEl.textContent = ch.desc;
      }
    }
    if (guideBtn) guideBtn.textContent = '✨ 萤火指引';
    if (goBtn) {
      if (ch.teleportKey) {
        goBtn.style.display = '';
        goBtn.textContent = '⚡ 星光前往';
      } else {
        goBtn.style.display = 'none';
      }
    }
    if (miniTxt) miniTxt.textContent = `📖 暖冬物语 ${this.chapterIdx + 1}/5`;
  }

  onWorldUnfoldFinished(plazaSantaPos) {
    if (this._storyRevealedOnce) return;
    this._storyRevealedOnce = true;
    this.rootGroup.visible = true;
    this.guideHighlightTimer = 10.0;
    this._syncStoryCardDOM();
    const sPos = plazaSantaPos || new THREE.Vector3(-1.65, 2.35, 12.6);
    this.showNPCSpeech(
      sPos,
      '🎅 圣诞老人',
      '欢迎来到极光圣诞夜！快去骑上我的鲁道夫飞上夜空，或者在雪地上推大雪球堆雪人玩保龄球吧！',
      6.5
    );
  }

  showNPCSpeech(worldPos, speaker, text, duration = 4.5) {
    this.speechState.active = true;
    this.speechState.timer = duration;
    this.speechState.worldPos.copy(worldPos);
    this.speechState.speaker = speaker;
    this.speechState.text = text;
    const pill = document.getElementById('npc-speech-pill');
    const spEl = document.getElementById('npc-speech-speaker');
    const txEl = document.getElementById('npc-speech-text');
    if (spEl) spEl.textContent = speaker;
    if (txEl) txEl.textContent = text;
    if (pill) pill.classList.add('visible');
  }

  spawnFloatingHearts(origin, count = 6) {
    if (!this.heartIM) return;
    for (let k = 0; k < count; k++) {
      const h = this.heartsPool[this.heartCursor];
      this.heartCursor = (this.heartCursor + 1) % this.heartsPool.length;
      h.active = true;
      h.maxLife = 1.5 + Math.random() * 0.6;
      h.life = h.maxLife;
      h.vy = 1.05 + Math.random() * 0.55;
      h.phase = Math.random() * Math.PI * 2;
      h.pos.set(
        origin.x + (Math.random() - 0.5) * 0.65,
        origin.y + 0.15 + Math.random() * 0.3,
        origin.z + (Math.random() - 0.5) * 0.65
      );
    }
  }

  _launchWishStarToTree(originPos, completedChapterId) {
    if (this.storyCompleted || this.chapterIdx !== completedChapterId) return;
    this.chapterIdx++;
    this.guideHighlightTimer = 8.5;

    const rs = this.risingWishStar;
    rs.active = true;
    rs.t = 0;
    rs.from.copy(originPos);
    rs.from.y += 1.2;

    if (this.musicBox) {
      if (typeof this.musicBox.playGenesisOpeningSFX === 'function') {
        this.musicBox.playGenesisOpeningSFX(`tree_tier_${Math.min(4, this.chapterIdx)}`);
      } else {
        this.musicBox.playLanternWishChime();
      }
    }
    this._syncStoryCardDOM();
  }

  notifyExternalWishLanternReleased(originPos) {
    if (!this.storyCompleted && this.chapterIdx === 3) {
      this._launchWishStarToTree(originPos || new THREE.Vector3(-46, 16, 26), 3);
      this.showToast('🌟 第四颗心愿星已随高空心愿灯飞向圣诞树顶！快回中央圣树拉响弹弓大摆钟吧！');
    }
  }

  findNearestCozyInteraction(playerPos, plazaGreeterRefs, partySnowmen) {
    if (!this._ready || !playerPos || this.stage.active) return null;

    // 0) 正在推动大雪球时实时提示可合体堆雪人或一脚踢出保龄雪球！
    if (this.activePushedBall && this.activePushedBall.active) {
      const rCm = Math.round(this.activePushedBall.radius * 200);
      return {
        type: 'kick_snowball',
        dist: 0.1,
        promptHtml:
          this.activePushedBall.radius >= 0.46
            ? `⛄ 双手滚大雪球 (${rCm}cm) · 撞向另一颗雪球<strong>自动合体堆真雪人</strong>，或按 <strong>[Q / E]</strong> 一脚踢出<strong>雪人保龄球</strong>！`
            : `⛄ 双手滚雪球 (${rCm}cm) · 继续推着走越滚越大，撞上另一颗雪球即可合体堆出真雪人！`,
      };
    }

    let best = null;
    let bestScoreDist = Infinity;
    const consider = (cand, dist, priorityBonus = 0) => {
      const eff = dist - priorityBonus;
      if (eff < bestScoreDist) {
        bestScoreDist = eff;
        best = { ...cand, dist };
      }
    };

    // 1) 中央物理弹弓大摆钟
    const dBell = Math.hypot(playerPos.x - this.prayerBellPos.x, playerPos.z - this.prayerBellPos.z);
    const bellRange = !this.storyCompleted && this.chapterIdx === 4 ? 5.2 : 3.6;
    if (dBell <= bellRange) {
      consider(
        {
          type: 'prayer_bell',
          promptHtml: '🔔 平安夜物理大摆钟 · 按 <strong>[E]</strong> 握住钟绳（鼠标往下猛拽弹射 / 连按空格冲刺 360° 翻顶大回环！）',
        },
        dBell,
        !this.storyCompleted && this.chapterIdx === 4 ? 2.2 : 0.2
      );
    }

    // 2) 广场驯鹿 / 阔角驼鹿 -> 投喂并直接骑上鹿背踏空飞行！
    const dBasket = Math.hypot(playerPos.x - this.carrotBasketPos.x, playerPos.z - this.carrotBasketPos.z);
    let nearestDeer = null;
    let nearestDeerD = Infinity;
    if (plazaGreeterRefs) {
      for (const gr of plazaGreeterRefs) {
        if (!gr.isDeer || !gr.root) continue;
        const d = Math.hypot(playerPos.x - gr.root.position.x, playerPos.z - gr.root.position.z);
        if (d < nearestDeerD) {
          nearestDeerD = d;
          nearestDeer = gr;
        }
      }
    }
    const deerTriggerD = Math.min(dBasket, nearestDeerD);
    if (deerTriggerD <= 4.3 && nearestDeer) {
      const deerLabel = nearestDeer.kind === 'moose' ? '北欧阔角驼鹿' : '领航小驯鹿鲁道夫';
      consider(
        {
          type: 'ride_deer',
          targetDeer: nearestDeer,
          promptHtml: `🦌 ${deerLabel}就在身旁 · 按 <strong>[E]</strong> 喂胡萝卜并<strong>骑上鹿背踏空飞行</strong>（长按空格直冲云霄）！`,
        },
        deerTriggerD,
        !this.storyCompleted && this.chapterIdx === 0 ? 1.6 : 0.45
      );
    }

    // 3) 东北篝火直控烤棉花糖 & 篝火添松果轰燃
    const dCocoa = Math.hypot(playerPos.x - this.cocoaTablePos.x, playerPos.z - this.cocoaTablePos.z);
    if (dCocoa <= 4.9) {
      consider(
        {
          type: 'cocoa_campfire',
          promptHtml: '🔥 篝火烤棉花糖木桌 · 按 <strong>[E]</strong> 拿起长竹签伸进体积流焰烤焦糖棉花糖（按 G 添柴旺火）！',
        },
        dCocoa,
        !this.storyCompleted && this.chapterIdx === 1 ? 1.5 : 0.4
      );
    }
    const dFire = Math.hypot(playerPos.x - this.campfireWorldPos.x, playerPos.z - this.campfireWorldPos.z);
    if (dFire <= 3.1 && dFire + 0.35 < dCocoa) {
      consider(
        {
          type: 'stoke_campfire',
          promptHtml: '🔥 暖冬体积流焰火塘 · 按 <strong>[E]</strong> 或点击火塘投入松果轰燃篝火（获 14s 暖冬加速）！',
        },
        dFire,
        0.25
      );
    }

    // 3B) 广场迎宾圣诞老人面对面祝福放灯
    if (plazaGreeterRefs) {
      for (const gr of plazaGreeterRefs) {
        if (gr.kind !== 'santa' || !gr.root) continue;
        const dSanta = Math.hypot(playerPos.x - gr.root.position.x, playerPos.z - gr.root.position.z);
        if (dSanta <= 2.45) {
          consider(
            {
              type: 'greet_santa',
              targetSanta: gr,
              promptHtml: '🎅 迎宾圣诞老人 · 按 <strong>[E]</strong> 击掌互动收下专属祝福与升空平安星愿灯！',
            },
            dSanta,
            0.32
          );
        }
      }
    }

    // 4) 西南摩天轮穿环飞翼心愿弹射
    const dPost = Math.hypot(playerPos.x - this.postboxPos.x, playerPos.z - this.postboxPos.z);
    if (dPost <= 4.6) {
      consider(
        {
          type: 'wish_postbox',
          promptHtml: '🎯 皇家穿环心愿邮筒 · 按 <strong>[E]</strong> 瞄准 42m 摩天轮发光金环发射飞翼心愿箭！',
        },
        dPost,
        !this.storyCompleted && this.chapterIdx === 3 ? 1.5 : 0.4
      );
    }

    // 5) 附近小雪人撞击盲盒换装
    if (partySnowmen) {
      let nearSm = null;
      let nearSmD = 3.2;
      for (const sm of partySnowmen) {
        if (!sm.obj) continue;
        const d = Math.hypot(playerPos.x - sm.obj.position.x, playerPos.z - sm.obj.position.z);
        if (d < nearSmD) {
          nearSmD = d;
          nearSm = sm;
        }
      }
      if (nearSm) {
        consider(
          {
            type: 'dress_snowman',
            targetSnowman: nearSm,
            promptHtml: '⛄ 呆萌毛毡雪人 · 按 <strong>[E]</strong> 撞击盲盒随机爆出新礼帽围巾（旁边雪地还能推真雪球堆雪人！）',
          },
          nearSmD,
          0.1
        );
      }
    }

    // 6) 玩家亲手滚雪球堆出的自建雪人互动换装欢跳
    let nearCustomSm = null;
    let nearCustomSmD = 2.95;
    for (const csm of this.customSnowmenPool) {
      if (!csm.active) continue;
      const d = Math.hypot(playerPos.x - csm.x, playerPos.z - csm.z);
      if (d < nearCustomSmD) {
        nearCustomSmD = d;
        nearCustomSm = csm;
      }
    }
    if (nearCustomSm) {
      consider(
        {
          type: 'play_custom_snowman',
          targetCustomSnowman: nearCustomSm,
          promptHtml: '👑 亲手堆的雪人伙伴 · 按 <strong>[E]</strong> 逗它 360° 欢跳换装加冕鎏金皇冠！',
        },
        nearCustomSmD,
        0.22
      );
    }

    return best;
  }

  // ============================================================================
  // 触发六大真物理互动
  // ============================================================================
  executeCozyInteraction(action, ctx = {}) {
    if (!action) return false;
    const { playerPos, hero, plazaGreeterRefs, partySnowmen } = ctx;

    if (action.type === 'kick_snowball') {
      const fwd = new THREE.Vector3(0, 0, -1);
      if (this.camera) {
        this.camera.getWorldDirection(fwd);
        fwd.y = 0;
        if (fwd.lengthSq() < 1e-4) fwd.set(0, 0, -1);
        fwd.normalize();
      }
      return this.kickActiveSnowball(fwd, hero);
    }

    // 1) 🦌 投喂胡萝卜点亮发光红鼻 + 直接翻身骑上驯鹿/驼鹿自由飞驰！
    if (action.type === 'ride_deer' || action.type === 'feed_deer') {
      let deer = action.targetDeer;
      if (!deer && plazaGreeterRefs) {
        let bestD = Infinity;
        for (const gr of plazaGreeterRefs) {
          if (!gr.isDeer || !gr.root) continue;
          const refPos = playerPos || this.carrotBasketPos;
          const d = Math.hypot(refPos.x - gr.root.position.x, refPos.z - gr.root.position.z);
          if (d < bestD) {
            bestD = d;
            deer = gr;
          }
        }
      }
      if (!deer || !deer.root) return false;

      if (deer.head && this.deerRudolphNoseHalo) {
        deer.head.add(this.deerRudolphNoseHalo);
        this.deerRudolphNoseHalo.position.set(0, 0.06, deer.kind === 'moose' ? 0.52 : 0.40);
      }
      this._v1.set(deer.root.position.x, deer.root.position.y + 1.45, deer.root.position.z);
      this.spawnFloatingHearts(this._v1, 7);
      if (this.gameplay) this.gameplay.spawnRainbowBurst(this._v1, 24, 'gold', 1.15);
      if (this.musicBox) this.musicBox.playSleighBellBurst();

      if (!this.storyCompleted && this.chapterIdx === 0) {
        this._launchWishStarToTree(deer.root.position, 0);
      }
      this.closeStage();
      this.onMountReindeer(deer);
      return true;
    }

    // 2) 🔔 握住祈愿大摆钟绳：右后侧 3/4 黄金无遮挡机位（彻底避开左侧路灯杆，双手握粗丝绒绳、欧式弧腹金钟、圣诞老人与 22m 圣树完整同框！）
    if (action.type === 'prayer_bell') {
      const standX = this.prayerBellPos.x;
      const standZ = this.prayerBellPos.z + 1.45;
      this.onFrameThirdPersonPlay({
        playerX: standX,
        playerZ: standZ,
        faceX: this.prayerBellPos.x,
        faceZ: this.prayerBellPos.z,
        camYaw: 0.46,
        camPitch: -0.18,
        camDist: 4.55,
      });
      this._openStage('bell', ctx);
      // 刚握住绳子即轻晃一下给足物理反馈
      this.stage.bellOmega = -2.4;
      this._playSoftCelesta(523.25, 0.45, 0.2);
      return true;
    }

    // 3) 🔥 篝火石圈外侧双手持 1.74m 长竹签烤棉花糖（112° 黄金侧向特写视角：主角双手持柄、竹签伸缩翻转与火焰棉花糖变色一览无余！）
    if (action.type === 'cocoa_campfire') {
      const dx = this.campfireWorldPos.x - 1.48;
      const dz = this.campfireWorldPos.z - 1.32;
      const yawToFire = Math.atan2(this.campfireWorldPos.x - dx, this.campfireWorldPos.z - dz);
      this.onFrameThirdPersonPlay({
        playerX: dx,
        playerZ: dz,
        faceX: this.campfireWorldPos.x,
        faceZ: this.campfireWorldPos.z,
        camYaw: yawToFire + Math.PI * 0.62,
        camPitch: 0.15,
        camDist: 3.85,
      });
      this.stage.mallowOnFire = false;
      this.stage.overheatTimer = 0;
      this.stage.roastVirtX = 0;
      this.stage.roastVirtY = 0.38;
      this.stage.roastProximity = 0.38;
      if (this.mallowMiniFlame) this.mallowMiniFlame.visible = false;
      this._openStage('cocoa', ctx);
      this._playSoftCelesta(587.33, 0.45, 0.22);
      return true;
    }

    // 4) 📮 摩天轮穿环飞翼心愿弹射（开阔无街灯遮挡仰视位，初始即对准 42m 摩天轮高空圆心靶环！）
    if (action.type === 'wish_postbox') {
      const px = this.postboxPos.x + 2.05;
      const pz = this.postboxPos.z - 0.55;
      const bullseyeYaw = Math.atan2(
        this.ferrisCenterPos.x - this.postboxPos.x,
        this.ferrisCenterPos.z - this.postboxPos.z
      );
      this.onFrameThirdPersonPlay({
        playerX: px,
        playerZ: pz,
        faceX: this.ferrisCenterPos.x,
        faceZ: this.ferrisCenterPos.z,
        camYaw: bullseyeYaw + Math.PI,
        camPitch: -0.36,
        camDist: 4.65,
      });
      this._openStage('postbox', ctx);
      this._playSoftCelesta(783.99, 0.45, 0.22);
      return true;
    }

    // 5) ⛄ 雪人撞击盲盒换装 & 自建雪人欢跳加冕 & 篝火添松果 & 圣诞老人面对面祝福
    if (action.type === 'dress_snowman') {
      this._bumpDressExistingSnowman(action.targetSnowman || (partySnowmen && partySnowmen[0]));
      return true;
    }
    if (action.type === 'play_custom_snowman') {
      return this._cheerCustomSnowman(action.targetCustomSnowman, hero);
    }
    if (action.type === 'stoke_campfire') {
      return this.stokeCampfire(hero);
    }
    if (action.type === 'greet_santa') {
      const santa =
        action.targetSanta || (plazaGreeterRefs ? plazaGreeterRefs.find((g) => g.kind === 'santa') : null);
      return this._greetPlazaSanta(santa, hero);
    }

    return false;
  }

  triggerPrayerBellFinale({ replay = false, plazaGreeterRefs = null, partySnowmen = null } = {}) {
    this.bellWaveTimer = 1.8;
    if (!replay && !this.storyCompleted) {
      this._launchWishStarToTree(this.prayerBellPos, 4);
      this.storyCompleted = true;
      this._syncStoryCardDOM();
    }

    if (this.musicBox && typeof this.musicBox.playGenesisOpeningSFX === 'function') {
      this.musicBox.playGenesisOpeningSFX('crown_blessing');
      setTimeout(() => {
        if (this.musicBox && typeof this.musicBox.playGenesisOpeningSFX === 'function') {
          this.musicBox.playGenesisOpeningSFX('blessing_appear');
        }
      }, 420);
    }

    if (plazaGreeterRefs) {
      for (const gr of plazaGreeterRefs) gr.cheerTimer = 4.5;
    }
    if (partySnowmen) {
      for (const sm of partySnowmen) {
        sm.hitBounceVel = 6.2;
        sm.spinTimer = 2.6;
      }
    }
    this._v1.set(0, 2.3, 13.0);
    this.spawnFloatingHearts(this._v1, 14);

    if (this.fireworkManager) {
      const ringSpots = [
        [-6.5, 5.5],
        [6.5, 5.5],
        [-9.0, -3.5],
        [9.0, -3.5],
        [0.0, -8.5],
      ];
      ringSpots.forEach(([fx, fz], idx) => {
        setTimeout(() => {
          if (this.fireworkManager) {
            this.fireworkManager.launchShell(new THREE.Vector3(fx, 1.2, fz), idx % 2 === 0 ? 7 : 8, true, 48 + idx * 3);
          }
        }, 80 + idx * 240);
      });
    }
    if (this.gameplay) {
      this.gameplay.spawnPersonalWishLantern(new THREE.Vector3(-2.4, 2.2, 13.2), false);
      this.gameplay.spawnPersonalWishLantern(new THREE.Vector3(2.4, 2.2, 13.2), false);
    }

    this.onFinaleAuroraCelebration();
    this.showNPCSpeech(
      new THREE.Vector3(-1.65, 2.38, 12.6),
      '🎅 圣诞老人',
      '哇哦！！360° 翻顶大金钟太震撼啦！整片流金极光与漫天礼花都在为你喝彩！',
      7.2
    );
    this.showToast('🌟 360° 翻顶金钟敲响平安夜极光大合奏！祝你岁岁平安、心想事成！');
  }

  tryHandleRayHit(hitMesh, ctx = {}) {
    const meta = this.hitMap.get(hitMesh);
    if (!meta) return false;
    return this.executeCozyInteraction(meta, ctx);
  }

  getHoverLabel(hitMesh) {
    const meta = this.hitMap.get(hitMesh);
    if (!meta) return null;
    if (meta.type === 'ride_deer') return '🦌 点击骑乘：喂胡萝卜并骑上鲁道夫踏空飞行';
    if (meta.type === 'cocoa_campfire') return '🔥 点击拿起竹签：鼠标直控篝火烤棉花糖';
    if (meta.type === 'stoke_campfire') return '🔥 点击添松果：轰燃体积流焰并获暖冬轻盈加速';
    if (meta.type === 'wish_postbox') return '🎯 点击瞄准：发射飞翼心愿箭射穿 42m 摩天轮金环';
    if (meta.type === 'prayer_bell') return '🔔 点击握住钟绳：弹弓蓄力敲响 360° 翻顶大摆钟';
    if (meta.type === 'play_custom_snowman') return '👑 点击互动：逗亲手堆的雪人欢跳换装撒糖果';
    return null;
  }

  // ============================================================================
  // 每帧零 GC 真物理更新
  // ============================================================================
  update(dt, elapsed, ctx = {}) {
    if (!this._ready) return;
    const {
      playerPos,
      playerYaw = 0,
      playerSpeed = 0,
      onSkatingPond,
      introRunning,
      activeRideMode,
      plazaGreeterRefs,
      partySnowmen,
      mascots,
    } = ctx;

    if (this.iceBoostTimer > 0) this.iceBoostTimer = Math.max(0, this.iceBoostTimer - dt);
    if (this.iceComboTimer > 0) {
      this.iceComboTimer = Math.max(0, this.iceComboTimer - dt);
      if (this.iceComboTimer <= 0) this.iceCombo = 0;
    }

    // 0) 🔥 纯 GPU 多层体积流焰 + 呼吸红炭床 + 添松果旺火轰燃更新
    this.uFireTime.value = elapsed;
    if (this.campfireStokeTimer > 0) {
      this.campfireStokeTimer = Math.max(0, this.campfireStokeTimer - dt);
    }
    const stokeEase = clamp(this.campfireStokeTimer / 3.2, 0, 1);
    this.uFireStoke.value = 1.0 + stokeEase * 0.68;
    if (this.matEmberBed) {
      this.matEmberBed.emissiveIntensity =
        1.72 + 0.34 * Math.sin(elapsed * 4.8) + 0.18 * Math.cos(elapsed * 11.3) + stokeEase * 1.45;
    }

    // 1) 🔔 真实二阶单摆动力学 + 360° 翻顶大回环 + 动态 3D 绷紧钟绳
    if (this.prayerBellPendulum) {
      if (this.stage.bellFlipTimer > 0) {
        this.stage.bellFlipTimer = Math.max(0, this.stage.bellFlipTimer - dt);
        const u = 1.0 - this.stage.bellFlipTimer / 1.65;
        // 连续两周畅快 360° 翻顶大回环后丝滑减速归位！
        const easeFlip = 1.0 - Math.pow(1.0 - u, 2.2);
        this.prayerBellPendulum.rotation.x = easeFlip * Math.PI * 4.0;
      } else if (this.stage.active && this.stage.mode === 'bell' && this.stage.bellDragging) {
        this.prayerBellPendulum.rotation.x = lerp(
          this.prayerBellPendulum.rotation.x,
          this.stage.bellPullAngle,
          1.0 - Math.exp(-18.0 * dt)
        );
      } else {
        const accel = -22.5 * Math.sin(this.stage.bellTheta) - 1.35 * this.stage.bellOmega;
        this.stage.bellOmega += accel * dt;
        this.stage.bellTheta += this.stage.bellOmega * dt;
        if (Math.abs(this.stage.bellTheta) < 0.005 && Math.abs(this.stage.bellOmega) < 0.02) {
          this.stage.bellTheta = Math.sin(elapsed * 1.6) * 0.025;
          this.stage.bellOmega = 0;
        }
        this.prayerBellPendulum.rotation.x = this.stage.bellTheta;
      }
      if (this.stage.active && this.stage.mode === 'bell' && !this.stage.bellDragging && this.stage.bellResonance > 0) {
        this.stage.bellResonance = Math.max(0, this.stage.bellResonance - dt * 4.2);
        this._syncBellHUD();
      }

      // 实时更新金钟舌球 <-> 玩家双手（或自然垂落端）的 3D 丝绒钟绳顶点
      if (this.tautBellRopeLine && this.tautBellRopeGeo) {
        const ang = this.prayerBellPendulum.rotation.x;
        const tipX = this.prayerBellPos.x;
        const tipY = this.prayerBellPos.y + 2.12 - Math.cos(ang) * 0.54;
        const tipZ = this.prayerBellPos.z + Math.sin(ang) * 0.54;
        const posArr = this.tautBellRopeGeo.attributes.position.array;
        posArr[0] = tipX;
        posArr[1] = tipY;
        posArr[2] = tipZ;
        if (this.stage.active && this.stage.mode === 'bell' && playerPos) {
          posArr[3] = playerPos.x;
          posArr[4] = playerPos.y + 0.98;
          posArr[5] = playerPos.z - 0.18;
        } else {
          posArr[3] = tipX + 0.08 * Math.sin(elapsed * 2.1 + ang);
          posArr[4] = Math.max(this.prayerBellPos.y + 0.62, tipY - 0.82);
          posArr[5] = tipZ + 0.06 * Math.cos(elapsed * 1.8);
          this._syncBellRope3D(tipX, tipY, tipZ, posArr[3], posArr[4], posArr[5]);
        }
        this.tautBellRopeGeo.attributes.position.needsUpdate = true;
      }
    }

    if (this.bellWaveRing) {
      if (this.bellWaveTimer > 0) {
        this.bellWaveTimer = Math.max(0, this.bellWaveTimer - dt);
        const u = 1.0 - this.bellWaveTimer / 1.65;
        this.bellWaveRing.visible = true;
        this.bellWaveRing.scale.setScalar(1.0 + u * 22.0);
        this.bellWaveRing.material.opacity = (1.0 - u) * 0.75;
      } else {
        this.bellWaveRing.visible = false;
      }
    }

    // 2) 🔥 主角手持鼠标直控篝火烤棉花糖竹签 + 过火着火动画
    if (this.handheldSkewerGroup) {
      if (this.stage.active && this.stage.mode === 'cocoa' && playerPos) {
        const prox = this.stage.roastProximity;
        const handX = playerPos.x;
        const handY = playerPos.y + 1.02;
        const handZ = playerPos.z;
        this._v1.set(this.campfireWorldPos.x - handX, 0, this.campfireWorldPos.z - handZ).normalize();

        // 随鼠标前后推拉让 1.74m 长竹签尾柄稳握在石圈外主角双手中 (0.17m..0.35m)，棉花糖尖端 (z=1.64m) 精准伸入/拉出火芯！
        const pushDist = 0.17 + prox * 0.18;
        this.handheldSkewerGroup.position.set(
          handX + this._v1.x * pushDist,
          handY - 0.06 - prox * 0.07,
          handZ + this._v1.z * pushDist
        );
        this.handheldSkewerGroup.lookAt(
          this.campfireWorldPos.x,
          this.campfireWorldPos.y + 0.86 - prox * 0.42,
          this.campfireWorldPos.z
        );
        this.handheldSkewerGroup.rotateZ(this.stage.roastSpinAngle);

        if (this.stage.mallowOnFire) {
          if (this.mallowMiniFlame) {
            this.mallowMiniFlame.visible = true;
            this.mallowMiniFlame.scale.set(
              1.0 + Math.sin(elapsed * 26) * 0.22,
              1.0 + Math.cos(elapsed * 31) * 0.28,
              1.0 + Math.sin(elapsed * 23) * 0.22
            );
          }
        } else if (prox > 0.36) {
          const heatRate = (prox - 0.30) * 58.0;
          this.stage.roastHeat = clamp(this.stage.roastHeat + heatRate * dt, 0, 100);
          this.stage.roastSizzleCooldown -= dt;
          if (this.stage.roastSizzleCooldown <= 0) {
            this.stage.roastSizzleCooldown = 0.24;
            this._playSoftCelesta(520 + this.stage.roastHeat * 3.8, 0.15, 0.11);
          }
          if (this.stage.roastHeat >= 96) {
            this.stage.overheatTimer += dt;
            if (this.stage.overheatTimer > 0.65) {
              this.stage.mallowOnFire = true;
              this.stage.overheatTimer = 0;
              this.stage.shakeAccum = 0;
              if (this.mallowMiniFlame) this.mallowMiniFlame.visible = true;
              this._playSoftCelesta(293.66, 0.4, 0.28);
              this.showToast('🔥 噗！烤太久棉花糖着火啦！快左右摇晃鼠标（或按空格）吹灭火苗！');
            }
          }
        } else {
          this.stage.overheatTimer = 0;
          this.stage.roastHeat = Math.max(0, this.stage.roastHeat - dt * 4.5);
        }
        this._updateRoastMallowVisuals();
      }
    }

    if (this.clinkMugL && this.clinkMugR) {
      if (this.stage.cocoaClinkTimer > 0) {
        this.stage.cocoaClinkTimer = Math.max(0, this.stage.cocoaClinkTimer - dt);
        const p = 1.0 - this.stage.cocoaClinkTimer / 1.1;
        const bump = Math.sin(clamp(p / 0.55, 0, 1) * Math.PI);
        this.clinkMugL.position.set(-0.28 + bump * 0.17, 0.115 + bump * 0.18, 0);
        this.clinkMugR.position.set(0.28 - bump * 0.17, 0.115 + bump * 0.18, 0);
      }
    }
    if (this.postboxHoverEnv) {
      this.postboxHoverEnv.position.y = 1.95 + Math.sin(elapsed * 2.8) * 0.07;
      this.postboxHoverEnv.rotation.y = Math.sin(elapsed * 1.4) * 0.35;
    }
    if (this.ferrisTargetRing && this.ferrisTargetRing.visible) {
      this.ferrisTargetRing.rotation.z = elapsed * 0.9;
      let lockedNow = false;
      if (this.stage.active && this.stage.mode === 'postbox' && this.camera && this.postboxAimDotsIM) {
        this._computePostboxAimDir(this._v1);
        this._v2.set(this.postboxPos.x, this.postboxPos.y + 1.65, this.postboxPos.z);

        // 计算发射射线到 42m 摩天轮圆心的垂距，实时判定是否锁定靶心金环！
        this._v3.subVectors(this.ferrisCenterPos, this._v2);
        const tProj = this._v3.dot(this._v1);
        if (tProj > 8.0) {
          const cx = this._v2.x + this._v1.x * tProj - this.ferrisCenterPos.x;
          const cy = this._v2.y + this._v1.y * tProj - this.ferrisCenterPos.y;
          const cz = this._v2.z + this._v1.z * tProj - this.ferrisCenterPos.z;
          const perpDist = Math.hypot(cx, cy, cz);
          lockedNow = perpDist <= 6.15;
        }

        const streamFrac = (elapsed * 1.65) % 1.0;
        const maxStreamDist = Math.max(26.0, Math.min(54.0, tProj > 8.0 ? tProj : 38.0));
        for (let di = 0; di < 14; di++) {
          const u = (di + streamFrac) / 14.0;
          const dist = 1.4 + u * (maxStreamDist - 1.4);
          this._dummy.position.set(
            this._v2.x + this._v1.x * dist,
            this._v2.y + this._v1.y * dist,
            this._v2.z + this._v1.z * dist
          );
          const pulse = (lockedNow ? 1.32 : 0.95) * Math.sin(u * Math.PI);
          this._dummy.scale.setScalar(Math.max(0.28, pulse));
          this._dummy.rotation.set(0, 0, 0);
          this._dummy.updateMatrix();
          this.postboxAimDotsIM.setMatrixAt(di, this._dummy.matrix);
        }
        this.postboxAimDotsIM.instanceMatrix.needsUpdate = true;

        if (lockedNow !== this.postboxLockedOn) {
          this.postboxLockedOn = lockedNow;
          const aimHex = lockedNow ? 0x4dffb8 : 0xffdf72;
          const ringHex = lockedNow ? 0x4dffb8 : 0xffe066;
          if (this.postboxAimMat) this.postboxAimMat.color.setHex(aimHex);
          this.ferrisTargetRing.material.color.setHex(ringHex);
          const subEl = document.getElementById('cozy-stage-sub');
          if (subEl) {
            subEl.textContent = lockedNow
              ? '🎯 已精准锁定 42m 摩天轮圆心翠金靶环 · 左键或空格立即发射必中【穿环大满贯】！'
              : '移动视角让 3D 流光星珠对准摩天轮中心金环（变翠绿色即锁定必中）！';
          }
          if (lockedNow) {
            this._playSoftCelesta(1046.5, 0.28, 0.16);
          }
        }
      }
      const sc = (this.postboxLockedOn ? 1.10 : 1.0) + Math.sin(elapsed * (this.postboxLockedOn ? 7.5 : 4.0)) * 0.06;
      this.ferrisTargetRing.scale.setScalar(sc);
    }

    // 3) ⛄ 真·滚雪球变大、双球合体堆奇葩/黄金比例真雪人 & 保龄球撞飞全场！
    if (!introRunning) {
      let pushingNow = null;
      const liveMascots = mascots || (typeof window !== 'undefined' && window.__treeMagic ? window.__treeMagic.mascots : null);

      for (let i = 0; i < this.rollBalls.length; i++) {
        const b = this.rollBalls[i];
        if (!b.active) {
          b.respawnTimer -= dt;
          if (b.respawnTimer <= 0) {
            b.active = true;
            b.x = b.homeX;
            b.z = b.homeZ;
            b.radius = 0.38;
            b.vx = 0;
            b.vz = 0;
            b.kickedTimer = 0;
            b._activelyRolling = false;
            const gy = this.sampleGroundHeight(b.x, b.z, 0.45, false);
            b.mesh.scale.setScalar(b.radius);
            b.mesh.position.set(b.x, gy + b.radius * 0.92, b.z);
            b.halo.visible = true;
            b.halo.position.set(b.x, gy + 0.05, b.z);
            b.halo.scale.setScalar(0.52);
          }
          continue;
        }

        // A) 被一脚踢出去的高速保龄巨型雪球！
        if (b.kickedTimer > 0) {
          b.kickedTimer -= dt;
          const stepX = b.vx * dt;
          const stepZ = b.vz * dt;
          b.x += stepX;
          b.z += stepZ;
          const stepLen = Math.hypot(stepX, stepZ);
          if (stepLen > 1e-4) {
            this._rollAxis.set(-stepZ / stepLen, 0, stepX / stepLen);
            this._qRoll.setFromAxisAngle(this._rollAxis, stepLen / Math.max(0.2, b.radius));
            b.mesh.quaternion.premultiply(this._qRoll);
          }
          const gy = this.sampleGroundHeight(b.x, b.z, 0.45, false);
          b.mesh.position.set(b.x, gy + b.radius * 0.92, b.z);
          b.halo.visible = false;

          // 保龄冲撞检测：撞飞既有雪人、自建雪人与广场 3D 照片吉祥物！
          const hitR = b.radius + 0.92;
          if (partySnowmen) {
            for (const sm of partySnowmen) {
              if (!sm.obj || (sm.hitJumpY || 0) > 0.3) continue;
              if (Math.hypot(sm.obj.position.x - b.x, sm.obj.position.z - b.z) < hitR) {
                sm.hitBounceVel = 9.2;
                sm.spinTimer = 2.6;
                sm.squashT = 0.001;
                b.strikeHits++;
                this._playSoftCelesta(659.25 + b.strikeHits * 110, 0.45, 0.3);
                if (this.gameplay) this.gameplay.spawnRainbowBurst(sm.obj.position, 22, 'snow', 1.15);
              }
            }
          }
          if (liveMascots) {
            const nowMs = performance.now();
            for (const m of liveMascots) {
              if (!m || !m.pos || typeof m.launch !== 'function' || m.busy) continue;
              if (m._lastBowlHitMs && nowMs - m._lastBowlHitMs < 950) continue;
              if (Math.hypot(m.pos.x - b.x, m.pos.z - b.z) < hitR) {
                m._lastBowlHitMs = nowMs;
                b.strikeHits++;
                m.launch(
                  m.pos.clone().setY(m.pos.y + 0.35),
                  new THREE.Vector3(b.vx * 0.32 + (Math.random() - 0.5) * 3, 7.8, b.vz * 0.32 + (Math.random() - 0.5) * 3)
                );
                this._playSoftCelesta(783.99 + b.strikeHits * 110, 0.45, 0.3);
                if (this.gameplay) this.gameplay.spawnRainbowBurst(m.pos, 22, 'rainbow', 1.15);
              }
            }
          }

          if (b.kickedTimer <= 0 || Math.hypot(b.x, b.z) > 115) {
            if (b.strikeHits > 0) {
              this.showToast(`🎳 保龄大满贯 STRIKE ×${b.strikeHits}！撞得雪人与吉祥物满天飞！`);
            }
            if (this.gameplay) this.gameplay.spawnRainbowBurst(b.mesh.position, 28, 'snow', 1.3);
            b.active = false;
            b.respawnTimer = 4.0;
            b.mesh.position.set(0, -999, 0);
          }
          continue;
        }

        // B) 玩家双手贴球真实推动雪球越滚越大（严格按人体工学臂展 standOff 外推，杜绝雪球变大反吞角色胸口/圣诞帽！）
        b._activelyRolling = false;
        if (activeRideMode === 'none' && !this.stage.active && playerPos) {
          const dx = b.x - playerPos.x;
          const dz = b.z - playerPos.z;
          const dist = Math.hypot(dx, dz);
          const standOff = this.getSnowballPushStandOff(b.radius);
          if (dist < standOff && dist > 1e-4) {
            pushingNow = b;
            b._activelyRolling = playerSpeed > 0.12;
            const ux = dx / dist;
            const uz = dz / dist;
            const pushLen = standOff - dist + Math.max(0.0, playerSpeed * dt * 0.18);

            // 真实四元数滚动 + 滚雪变大，并按变大后的新半径同步锁定外推距离 newStandOff！
            if (pushLen > 1e-4) {
              this._rollAxis.set(-uz, 0, ux);
              this._qRoll.setFromAxisAngle(this._rollAxis, pushLen / Math.max(0.2, b.radius));
              b.mesh.quaternion.premultiply(this._qRoll);
              b.radius = Math.min(1.12, b.radius + pushLen * 0.062);
              b.mesh.scale.setScalar(b.radius);
            }
            const newStandOff = this.getSnowballPushStandOff(b.radius);
            b.x = playerPos.x + ux * newStandOff;
            b.z = playerPos.z + uz * newStandOff;

            const gy = this.sampleGroundHeight(b.x, b.z, 0.45, false);
            b.mesh.position.set(b.x, gy + b.radius * 0.92, b.z);
            b.halo.visible = true;
            b.halo.position.set(b.x, gy + 0.05, b.z);
            b.halo.scale.setScalar(b.radius * 1.35);
          } else if (dist <= standOff + 0.16 && dist > 1e-4 && Number.isFinite(playerYaw)) {
            // 松开方向键停在雪球正后方时：保持双手自然扶在雪球上，且随时可按 Q/E 一脚踢出保龄雪球！
            const ux = dx / dist;
            const uz = dz / dist;
            const fwdDot = ux * Math.sin(playerYaw) + uz * Math.cos(playerYaw);
            if (fwdDot > 0.45 && (!pushingNow || b === this.activePushedBall)) {
              pushingNow = b;
            }
          }
        }

        // C) 检测两颗雪球相撞 -> 砰！自动合体堆出真雪人！
        for (let j = i + 1; j < this.rollBalls.length; j++) {
          const other = this.rollBalls[j];
          if (!other.active || other.kickedTimer > 0) continue;
          const dBalls = Math.hypot(b.x - other.x, b.z - other.z);
          if (dBalls < b.radius + other.radius + 0.16 && (b.radius > 0.43 || other.radius > 0.43)) {
            this._assembleCustomSnowman(b, other);
            break;
          }
        }
      }
      this.activePushedBall = pushingNow;

      // 更新玩家亲手堆出的大头不倒翁 / 相扑 / 皇家雪人鲜活动态！
      for (const csm of this.customSnowmenPool) {
        if (!csm.active) continue;
        if (csm.popT < 1.0) {
          csm.popT = Math.min(1.0, csm.popT + dt * 3.2);
          const k = csm.popT;
          const m = k - 1.0;
          const easeBack = 1.0 + 2.7 * m * m * m + 1.7 * m * m;
          csm.grp.scale.setScalar(Math.max(0.05, easeBack));
        }
        if (csm.bounceVel !== 0 || csm.bounceY > 0) {
          csm.bounceY += csm.bounceVel * dt;
          csm.bounceVel -= 18.0 * dt;
          if (csm.bounceY <= 0) {
            csm.bounceY = 0;
            csm.bounceVel = 0;
          }
        }
        csm.grp.position.y = csm.baseY + csm.bounceY;
        if (csm.spinTimer > 0) {
          csm.spinTimer = Math.max(0, csm.spinTimer - dt);
          csm.grp.rotation.y += dt * 9.6;
        } else if (Number.isFinite(csm.baseYaw)) {
          csm.grp.rotation.y = lerp(csm.grp.rotation.y, csm.baseYaw, 1.0 - Math.exp(-6.0 * dt));
        }
        const ph = elapsed * 2.8 + csm.phase;
        if (csm.style === 'bighead') {
          // 大头不倒翁夸张摇摆！
          csm.grp.rotation.z = Math.sin(ph * 1.35) * 0.32;
          csm.headPivot.rotation.z = Math.sin(ph * 1.35 + 0.5) * 0.18;
        } else if (csm.style === 'sumo') {
          csm.grp.rotation.z = Math.sin(ph * 0.85) * 0.06;
          csm.headPivot.rotation.z = 0;
        } else {
          csm.grp.rotation.z = Math.sin(ph) * 0.08;
          csm.crownGold.rotation.y = elapsed * 1.6;
        }
      }
    }

    // 4) 🎵 镜面冰湖「追光音灵」飞跃与滑冰连击
    {
      const sp = this.iceMusicSpirit;
      if (sp.group) {
        if (sp.hopT < 1.0) {
          sp.hopT = Math.min(1.0, sp.hopT + dt * 2.1);
          const e = 1.0 - Math.pow(1.0 - sp.hopT, 2.2);
          sp.group.position.lerpVectors(sp.fromPos, sp.toPos, e);
          sp.group.position.y += Math.sin(sp.hopT * Math.PI) * 3.4;
        } else {
          sp.group.position.set(sp.toPos.x, 1.18 + Math.sin(elapsed * 3.6) * 0.18, sp.toPos.z);
        }
        sp.group.rotation.y = elapsed * 2.2;
        const flap = Math.sin(elapsed * 18.0) * 0.58;
        sp.wingL.rotation.z = -flap;
        sp.wingR.rotation.z = flap;
      }

      for (let i = 0; i < this.icePads.length; i++) {
        const p = this.icePads[i];
        if (p.skateCooldown > 0) p.skateCooldown = Math.max(0, p.skateCooldown - dt);
        const isTarget = i === sp.targetPadIdx;
        if (p.glowTimer > 0) {
          p.glowTimer = Math.max(0, p.glowTimer - dt);
          const k = p.glowTimer / 1.45;
          p.pillar.visible = k > 0.02;
          p.pillarMat.opacity = k * 0.82;
          p.padMat.emissiveIntensity = 0.42 + k * 1.45;
        } else {
          p.pillar.visible = false;
          p.padMat.emissiveIntensity = isTarget ? 0.88 + Math.sin(elapsed * 6.0) * 0.28 : 0.28;
        }

        if (!introRunning && playerPos && (onSkatingPond || activeRideMode === 'reindeer')) {
          const hitRadius = this.gameplay && this.gameplay.spinTrickTimer > 0 ? 3.2 : 1.95;
          if (Math.hypot(playerPos.x - p.x, playerPos.z - p.z) < hitRadius && Math.abs(playerPos.y - 0.15) < 2.6) {
            if (isTarget && sp.hopT >= 0.45) {
              this._collectIceSpiritNote(p);
            } else if (p.skateCooldown <= 0) {
              p.skateCooldown = 1.0;
              p.glowTimer = 1.0;
              p.pillar.visible = true;
              this._playSoftCelesta(ICE_SCALE_NOTES[i].freq, 0.65, 0.24, 0);
            }
          }
        }
      }
    }

    if (this.iceLotusRing) {
      if (this.iceLotusTimer > 0) {
        this.iceLotusTimer = Math.max(0, this.iceLotusTimer - dt);
        const p = 1.0 - this.iceLotusTimer / 1.3;
        this.iceLotusRing.visible = true;
        this.iceLotusRing.scale.setScalar(1.0 + p * 12.5);
        this.iceLotusRing.material.opacity = (1.0 - p) * 0.62;
      } else {
        this.iceLotusRing.visible = false;
      }
    }

    // 5) 🎯 高速穿环飞翼心愿箭飞行与 42m 摩天轮穿环大满贯检测！
    if (this.aimedWingedShot.active) {
      const shot = this.aimedWingedShot;
      shot.age += dt;
      if (shot.age >= shot.maxAge) {
        shot.active = false;
        shot.group.position.set(0, -999, 0);
      } else {
        shot.pos.addScaledVector(shot.vel, dt);
        shot.group.position.copy(shot.pos);
        this._v2.copy(shot.pos).add(shot.vel);
        shot.group.lookAt(this._v2);
        const flap = Math.sin(elapsed * 28.0) * 0.65;
        shot.wingL.rotation.z = -flap;
        shot.wingR.rotation.z = flap;
        if (this.gameplay && Math.random() < 0.6) {
          this.gameplay.spawnRainbowBurst(shot.pos, 2, 'gold', 0.35);
        }

        // 摩天轮圆心穿环判定（中心半径 < 17.5m 的大圆盘或金色中心环 < 7.8m 皆算穿环命中！）
        if (!shot.bullseyeTriggered) {
          const dCenter = shot.pos.distanceTo(this.ferrisCenterPos);
          if (dCenter < 14.5) {
            shot.bullseyeTriggered = true;
            this.onJuiceImpulse(0.28);
            if (this.gameplay) this.gameplay.spawnRainbowBurst(shot.pos, 42, 'rainbow', 2.2);
            if (this.fireworkManager) {
              this.fireworkManager.launchShell(new THREE.Vector3(-54, 4, 28), 7, true, 52);
              this.fireworkManager.launchShell(new THREE.Vector3(-62, 4, 35), 8, true, 55);
            }
            if (this.musicBox) this.musicBox.playSleighBellBurst();
            if (typeof this.onApplyCustomBlessing === 'function') {
              this.onApplyCustomBlessing(shot.wishText);
            }
            this.showToast(`🎯 穿环大满贯 BULLSEYE！你的心愿「${shot.wishText}」已化作漫天星光写上夜空！`);
            this.closeStage();
          }
        }
      }
    }

    // 6) 心愿主星与飘升爱心池更新
    if (this.risingWishStar.active) {
      const rs = this.risingWishStar;
      rs.t += dt / rs.dur;
      if (rs.t >= 1.0) {
        rs.active = false;
        rs.mesh.position.set(0, -999, 0);
        if (this.gameplay) this.gameplay.spawnRainbowBurst(rs.to, 32, 'gold', 1.4);
      } else {
        const e = 1.0 - Math.pow(1.0 - rs.t, 2.4);
        rs.mesh.position.lerpVectors(rs.from, rs.to, e);
        rs.mesh.position.y += Math.sin(rs.t * Math.PI) * 5.2;
        rs.mesh.rotation.y += dt * 7.5;
        rs.mesh.scale.setScalar(0.65 + Math.sin(rs.t * Math.PI) * 0.85);
      }
    }

    if (this.heartIM) {
      let aliveHearts = 0;
      for (let i = 0; i < this.heartsPool.length; i++) {
        const h = this.heartsPool[i];
        if (!h.active) continue;
        h.life -= dt;
        if (h.life <= 0) {
          h.active = false;
          continue;
        }
        const u = 1.0 - h.life / h.maxLife;
        h.pos.y += h.vy * dt;
        this._dummy.position.set(
          h.pos.x + Math.sin(elapsed * 3.5 + h.phase) * 0.14,
          h.pos.y,
          h.pos.z + Math.cos(elapsed * 3.2 + h.phase) * 0.14
        );
        this._dummy.rotation.set(0, elapsed * 2.2 + h.phase, 0);
        const pop = u < 0.18 ? u / 0.18 : 1.0 - Math.max(0, (u - 0.68) / 0.32);
        this._dummy.scale.setScalar(Math.max(0.001, pop * 0.82));
        this._dummy.updateMatrix();
        this.heartIM.setMatrixAt(aliveHearts, this._dummy.matrix);
        aliveHearts++;
      }
      if (this.heartIM.count !== aliveHearts || aliveHearts > 0) {
        this.heartIM.count = aliveHearts;
        if (aliveHearts > 0) this.heartIM.instanceMatrix.needsUpdate = true;
      }
    }

    // 7) 萤火星光引路带 + 热可可暖身冲刺光环
    if (this.guidePts && this.guideMat) {
      this.guideMat.uniforms.uTime.value = elapsed;
      if (this.guideHighlightTimer > 0) this.guideHighlightTimer = Math.max(0, this.guideHighlightTimer - dt);
      if (this.warmCocoaBuffTimer > 0) this.warmCocoaBuffTimer = Math.max(0, this.warmCocoaBuffTimer - dt);

      const showGuide =
        !introRunning &&
        !this.stage.active &&
        playerPos &&
        (!this.storyCompleted || this.warmCocoaBuffTimer > 0);
      if (showGuide) {
        const ch = STORY_CHAPTERS[this.chapterIdx] || STORY_CHAPTERS[0];
        const boost = this.guideHighlightTimer > 0 ? 1.38 : 0.88;
        const cocoaActive = this.warmCocoaBuffTimer > 0;
        const ribbonCount = cocoaActive ? 18 : this.GUIDE_COUNT;

        if (!this.storyCompleted && ch) {
          this._v1.set(ch.target.x - playerPos.x, 0, ch.target.z - playerPos.z);
          const totalD = Math.max(0.01, this._v1.length());
          this._v1.divideScalar(totalD);
          const reach = Math.min(totalD, 22.0);
          for (let i = 0; i < ribbonCount; i++) {
            const flow = (i / ribbonCount + elapsed * 0.24) % 1.0;
            const dAlong = 1.4 + flow * Math.max(1.2, reach - 1.6);
            const wx = playerPos.x + this._v1.x * dAlong - this._v1.z * Math.sin(flow * 9.0 + elapsed * 2.2) * 0.42;
            const wz = playerPos.z + this._v1.z * dAlong + this._v1.x * Math.sin(flow * 9.0 + elapsed * 2.2) * 0.42;
            const wy = this.sampleGroundHeight(wx, wz, 0.45, false) + 0.55 + Math.sin(flow * Math.PI) * 0.65;
            this.guidePosArr[i * 3] = wx;
            this.guidePosArr[i * 3 + 1] = wy;
            this.guidePosArr[i * 3 + 2] = wz;
            this.guideSizeArr[i] = (0.24 + 0.22 * Math.sin(flow * Math.PI)) * boost;
          }
        } else {
          for (let i = 0; i < ribbonCount; i++) this.guideSizeArr[i] = 0;
        }

        for (let i = ribbonCount; i < this.GUIDE_COUNT; i++) {
          const k = i - ribbonCount;
          const a = (k / 10) * Math.PI * 2 + elapsed * 2.8;
          const r = 0.75 + Math.sin(elapsed * 3.0 + k) * 0.12;
          this.guidePosArr[i * 3] = playerPos.x + Math.cos(a) * r;
          this.guidePosArr[i * 3 + 1] = playerPos.y + 0.55 + ((k / 10 + elapsed * 0.4) % 1.0) * 1.1;
          this.guidePosArr[i * 3 + 2] = playerPos.z + Math.sin(a) * r;
          this.guideSizeArr[i] = 0.32;
        }
        this.guideGeo.attributes.position.needsUpdate = true;
        this.guideGeo.attributes.aSize.needsUpdate = true;
      } else if (this.guideSizeArr[0] !== 0 || this.guideSizeArr[this.GUIDE_COUNT - 1] !== 0) {
        this.guideSizeArr.fill(0);
        this.guideGeo.attributes.aSize.needsUpdate = true;
      }
    }

    // 8) 3D 对话气泡投影
    const pill = document.getElementById('npc-speech-pill');
    if (pill && this.speechState.active) {
      this.speechState.timer -= dt;
      if (this.speechState.timer <= 0 || introRunning) {
        this.speechState.active = false;
        pill.classList.remove('visible');
      } else {
        this._proj.copy(this.speechState.worldPos).project(this.camera);
        if (this._proj.z > 1.0 || this._proj.z < -1.0) {
          pill.style.opacity = '0';
        } else {
          const { width, height } = getAppSize();
          const sx = clamp((this._proj.x + 1) * 0.5 * width, 130, width - 130);
          const sy = clamp((1 - this._proj.y) * 0.5 * height, 68, height - 135);
          pill.style.opacity = '';
          pill.style.transform = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0) translate(-50%, -100%)`;
        }
      }
    }
  }
}
