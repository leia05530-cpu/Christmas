/**
 * 极光圣诞奇幻乐园 4.0 · 主引擎 (main.js)
 * 核心特性：
 * 1. 默认沉浸隐藏鼠标箭头 (`cursor: none` + PointerLock)，随鼠标滑动丝滑 360° 旋转视角；按 ESC 才显示鼠标箭头！
 * 2. 照片定制 3D 潮流卡通少年角色（还原蓬松深栗棕微分碎盖、深棕杏眼、左耳白耳机、深藏青圆领卫衣与左肩黑方扣斜挎带，支持上传任意新照片实时变身）
 * 3. 无栅栏 22 米超密装饰圣诞巨树 + 四周 5 座高耸圣诞礼物小山 + 树周 8 座可瞄准/点击燃放的璀璨礼花炮台 (支持左键点击 / F键 / 全园齐射)
 * 4. 三大可实际乘骑游玩的游乐设施：🎢 冰雪极光过山车、🎡 26米极光摩天轮、🎠 皇家流光旋转木马（走近按 E 键、瞄准点击或底部栏一键乘骑，乘骑中可自由滑动鼠标环视！）
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

import {
  AURORA_THEMES,
  createAuroraSkyDome,
  createCrystalSnowMaterial,
  createGlowParticleMaterial,
  createSpiralAuraMaterial,
} from './shaders.js?v=38.1';
import { CelestaMusicBox, getSharedAudioContext } from './audio.js?v=38.1';
import {
  createProceduralPBRTextures,
  ensureMeshWorldUV,
  injectFuzzyFeltShader,
  injectInstancedWaveReveal,
  injectRadialParticleReveal,
  injectWorldCrystallizeGlow,
} from './textures.js?v=38.1';
import { FestiveFireworkManager } from './fireworks.js?v=38.1';
import { PhotoCartoonAvatarController } from './avatar_cartoonizer.js?v=38.1';
import { HeroCharacter } from './hero.js?v=38.1';
import { WonderlandAtmosphereSystem } from './wonderland_fx.js?v=38.1';
import { InteractiveParkGameplay } from './gameplay.js?v=38.1';
import { ChristmasTreeMagicSystem } from './tree_magic.js?v=38.1';
import { CosmicGenesisDirector } from './genesis_intro.js?v=38.1';
import { installFerrisNailongLEDScreen } from './ferris_led_screen.js?v=38.1';
import { CozyChristmasStoryDirector } from './cozy_story.js?v=38.1';
import {
  getAppSize,
  getElementAppCenter,
  isHandheldDevice,
  syncMobileLandscapeViewport,
  toAppCoords,
  toAppNDC,
  tryLockNativeLandscape,
} from './viewport.js?v=38.1';

// ============================================================================
// 1. 渲染器、极光场景与电影级辉光后处理（桌面 4x MSAA + 手机自动横屏高帧率管线）
// ============================================================================
syncMobileLandscapeViewport();
const IS_MOBILE = isHandheldDevice();
if (IS_MOBILE) {
  document.body.classList.add('touch-device-active');
  document.body.classList.add('mobile-landscape-hud');
}
// 若混合触屏设备首次产生 touch 指针，同样即时唤醒虚拟摇杆与横屏锁定
window.addEventListener(
  'pointerdown',
  (e) => {
    if (e.pointerType === 'touch') {
      document.body.classList.add('touch-device-active');
      tryLockNativeLandscape();
    }
    try {
      const ac = getSharedAudioContext();
      if (ac && ac.state === 'suspended') ac.resume().catch(() => {});
    } catch (_err) {}
  },
  { passive: true }
);

const container = document.getElementById('canvas-container');
const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: 'high-performance' });
let _gpuRendererName = '';
let _isSoftwareWebGL = false;
{
  try {
    const gl = renderer.getContext();
    const dbg = gl && gl.getExtension('WEBGL_debug_renderer_info');
    _gpuRendererName = dbg
      ? String(gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) || '')
      : String((gl && gl.getParameter(gl.RENDERER)) || '');
    _isSoftwareWebGL = /swiftshader|llvmpipe|lavapipe|software|basic render driver/i.test(_gpuRendererName);
  } catch (_e) {}
}
const RAW_DPR = window.devicePixelRatio || 1;
const MAX_DPR = IS_MOBILE ? 1.22 : RAW_DPR >= 1.5 ? 1.55 : 1.45;
let dynamicDprScale = 1.0;
function computeTargetPixelRatio() {
  const raw = window.devicePixelRatio || 1;
  const appSz = getAppSize();
  const h = Math.max(2, (container && container.clientHeight) || appSz.height || 800);
  // 桌面端放宽超清内部渲染高度封顶至 1440px，搭配 4x MSAA + 5-tap 线性自适应微锐化，彻底告别模糊灰雾感，画面晶莹锐利！
  const base = Math.min(raw, MAX_DPR) * dynamicDprScale;
  const hiResCap = Math.min(base, 1440 / h);
  return Math.max(0.85, hiResCap);
}
let currentPixelRatio = computeTargetPixelRatio();
const MAX_ANISOTROPY = Math.min(8, renderer.capabilities.getMaxAnisotropy());
const initAppSz = getAppSize();
const initW = Math.max(2, container.clientWidth || initAppSz.width);
const initH = Math.max(2, container.clientHeight || initAppSz.height);
renderer.setPixelRatio(currentPixelRatio);
renderer.setSize(initW, initH);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.02;
renderer.shadowMap.enabled = true;
// 采用硬件双线性加速 PCFShadowMap 替代 9 次纹理采样的 PCFSoftShadowMap，全屏片元阴影采样带宽直降 66%！
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.shadowMap.autoUpdate = false;
renderer.shadowMap.needsUpdate = true;
// 关闭每次内部 Pass 自动清空统计，以便精准统计主场景 + Bloom + CAS 整帧真实总 DrawCalls 与总三角面数！
renderer.info.autoReset = false;
container.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x040b1d, 0.00142);

const camera = new THREE.PerspectiveCamera(52, initW / initH, 0.2, 1450);
camera.position.set(0.0, 3.0, 24.0);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.065;
controls.enablePan = false;
controls.enabled = false;
controls.target.set(0, 2.0, 17.5);
controls.minDistance = 2.5;
controls.maxDistance = 175.0;
controls.maxPolarAngle = Math.PI * 0.495;

// 极速丝绒电影级后处理管线：1.5x DPR + 4x MSAA 线性 HDR 缓冲 + 半分辨率(0.5x)纯净星芒 Bloom + 极速 5-tap CAS 锐化输出！
// 相比旧版 2.0x DPR 全分辨率 Bloom + 13 次 ACES 采样，片元带宽与矩阵开销直降 72%，集显/高分屏笔记本锁满丝滑高帧率！
const composerTarget = new THREE.WebGLRenderTarget(
  Math.max(2, Math.floor(initW * currentPixelRatio)),
  Math.max(2, Math.floor(initH * currentPixelRatio)),
  { type: THREE.HalfFloatType, samples: IS_MOBILE || _isSoftwareWebGL ? 0 : 4 }
);
const composer = new EffectComposer(renderer, composerTarget);
if (composer.renderTarget1) {
  composer.renderTarget1.samples = 0;
}
const renderPass = new RenderPass(scene, camera);
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(
    Math.max(2, Math.floor(initW * currentPixelRatio * 0.5)),
    Math.max(2, Math.floor(initH * currentPixelRatio * 0.5))
  ),
  0.38,
  0.46,
  0.86
);
bloomPass.setSize = (function (origSetSize) {
  return function (w, h) {
    origSetSize.call(this, Math.max(2, Math.floor(w * 0.5)), Math.max(2, Math.floor(h * 0.5)));
  };
})(bloomPass.setSize);
// 关键硬件兼容防护：在 UnrealBloomPass 高亮提取入口净化任何 MSAA 边缘外推导致的 NaN / HalfFloat 溢出像素！
if (bloomPass.materialHighPassFilter) {
  bloomPass.materialHighPassFilter.fragmentShader = bloomPass.materialHighPassFilter.fragmentShader.replace(
    'vec4 texel = texture2D( tDiffuse, vUv );',
    /* glsl */ `
    vec4 texel = texture2D( tDiffuse, vUv );
    if ( !( texel.r >= 0.0 && texel.r <= 60000.0 ) ) texel.r = 0.0;
    if ( !( texel.g >= 0.0 && texel.g <= 60000.0 ) ) texel.g = 0.0;
    if ( !( texel.b >= 0.0 && texel.b <= 60000.0 ) ) texel.b = 0.0;
    texel.rgb = min( texel.rgb, vec3( 12.0 ) );`
  );
  bloomPass.materialHighPassFilter.needsUpdate = true;
}

const masterOutputPass = new ShaderPass({
  uniforms: {
    tDiffuse: { value: null },
    uTexelSize: {
      value: new THREE.Vector2(
        1.0 / Math.max(2, Math.floor(initW * currentPixelRatio)),
        1.0 / Math.max(2, Math.floor(initH * currentPixelRatio))
      ),
    },
    uExposure: { value: 1.07 },
    uSharpness: { value: 0.24 },
    uVignette: { value: 0.17 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform vec2 uTexelSize;
    uniform float uExposure;
    uniform float uSharpness;
    uniform float uVignette;
    varying vec2 vUv;

    vec3 acesFilmicSafe(vec3 color, float exposure) {
      vec3 v = color * (exposure / 0.6);
      v = vec3(
        0.59719 * v.r + 0.35458 * v.g + 0.04823 * v.b,
        0.07600 * v.r + 0.90834 * v.g + 0.01566 * v.b,
        0.02840 * v.r + 0.13383 * v.g + 0.83777 * v.b
      );
      v = max(v, vec3(0.0));
      vec3 a = v * (v + 0.0245786) - 0.000090537;
      vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081;
      v = a / b;
      vec3 outCol = vec3(
         1.60475 * v.r - 0.53108 * v.g - 0.07367 * v.b,
        -0.10208 * v.r + 1.10813 * v.g - 0.00605 * v.b,
        -0.00327 * v.r - 0.07276 * v.g + 1.07602 * v.b
      );
      return clamp(outCol, vec3(0.0), vec3(1.0));
    }

    vec3 linearToSrgbSafe(vec3 c) {
      c = clamp(c, vec3(0.0), vec3(1.0));
      vec3 hi = 1.055 * pow(max(c, vec3(0.0031308)), vec3(1.0 / 2.4)) - 0.055;
      vec3 lo = c * 12.92;
      return vec3(
        c.r <= 0.0031308 ? lo.r : hi.r,
        c.g <= 0.0031308 ? lo.g : hi.g,
        c.b <= 0.0031308 ? lo.b : hi.b
      );
    }

    vec3 fetchLinearSafe(vec2 uv) {
      vec4 t = texture2D(tDiffuse, uv);
      if (!(t.r >= 0.0 && t.r <= 60000.0)) t.r = 0.0;
      if (!(t.g >= 0.0 && t.g <= 60000.0)) t.g = 0.0;
      if (!(t.b >= 0.0 && t.b <= 60000.0)) t.b = 0.0;
      return min(t.rgb, vec3(16.0));
    }

    void main() {
      // 极速 5-Tap 线性空间自适应微锐化 + 单次 ACESFilmic 影调映射（由 13 次 ACES 矩阵精简至 1 次，快如闪电且画质锐利通透！）
      vec2 px = uTexelSize;
      vec3 linM = fetchLinearSafe(vUv);
      vec3 linN = fetchLinearSafe(vUv + vec2(0.0, px.y));
      vec3 linS = fetchLinearSafe(vUv - vec2(0.0, px.y));
      vec3 linE = fetchLinearSafe(vUv + vec2(px.x, 0.0));
      vec3 linW = fetchLinearSafe(vUv - vec2(px.x, 0.0));

      vec3 mnL = min(linM, min(min(linN, linS), min(linE, linW)));
      vec3 mxL = max(linM, max(max(linN, linS), max(linE, linW)));
      vec3 avgCross = 0.25 * (linN + linS + linE + linW);
      vec3 sharpLin = clamp(linM + (linM - avgCross) * (uSharpness * 1.65), mnL, mxL);

      vec3 outCol = linearToSrgbSafe(acesFilmicSafe(sharpLin, uExposure));

      // 高对比度丝绒冬夜电影调色（深邃冰蓝暗部 + 温润香槟暖光，彻底告别灰白塑料感！）
      outCol = mix(outCol, outCol * outCol * (3.0 - 2.0 * outCol), 0.19);
      float lum = dot(outCol, vec3(0.2126, 0.7152, 0.0722));
      vec3 shadowTint = vec3(0.80, 0.89, 1.10);
      vec3 midWarmTint = vec3(1.01, 0.995, 0.98);
      vec3 highTint = vec3(1.06, 1.005, 0.92);
      vec3 tone = mix(shadowTint, midWarmTint, smoothstep(0.02, 0.34, lum));
      tone = mix(tone, highTint, smoothstep(0.34, 0.84, lum));
      outCol *= tone;
      outCol = mix(vec3(lum), outCol, 1.18);
      vec2 vd = vUv - 0.5;
      outCol *= 1.0 - uVignette * smoothstep(0.28, 0.98, dot(vd, vd) * 2.0);
      gl_FragColor = vec4(clamp(outCol, vec3(0.0), vec3(1.0)), 1.0);
    }
  `,
});
masterOutputPass.setSize = (ew, eh) => {
  masterOutputPass.uniforms.uTexelSize.value.set(1.0 / Math.max(2, ew), 1.0 / Math.max(2, eh));
};

composer.addPass(renderPass);
composer.addPass(bloomPass);
composer.addPass(masterOutputPass);
composer._pixelRatio = currentPixelRatio;
composer.setSize(initW, initH);

const pbrTextures = createProceduralPBRTextures();
const fireworkManager = new FestiveFireworkManager(scene);
fireworkManager.setViewportHeight(initH * currentPixelRatio);

// ============================================================================
// 2. 极光天穹与多层影棚级场景/角色柔光补光（彻底消除夜间角色暗沉粗糙感！）
// ============================================================================
const { mesh: auroraDome, uniforms: auroraUniforms } = createAuroraSkyDome();
auroraDome.scale.setScalar(5.2);
scene.add(auroraDome);

{
  const pmremGen = new THREE.PMREMGenerator(renderer);
  pmremGen.compileEquirectangularShader();
  const envScene = new THREE.Scene();
  const { mesh: envSky } = createAuroraSkyDome();
  envScene.add(envSky);
  const envWarm = new THREE.PointLight(0xffd478, 28, 110);
  envWarm.position.set(16, 20, 16);
  envScene.add(envWarm);
  const envCool = new THREE.PointLight(0x36f8e2, 24, 110);
  envCool.position.set(-18, 24, -14);
  envScene.add(envCool);
  const envRim = new THREE.PointLight(0x88b4ff, 18, 110);
  envRim.position.set(0, 32, -26);
  envScene.add(envRim);
  scene.environment = pmremGen.fromScene(envScene, 0.032).texture;
  scene.environmentIntensity = 0.54;
  pmremGen.dispose();
}

// 电影级深邃丝绒圣诞夜显色布光（清冽冰蓝暗部 vs 温润蜂蜜琥珀核心暖光，严控全局 PointLight 恒定 6 盏！）
const hemiLight = new THREE.HemisphereLight(0xd4e6ff, 0x0b1024, 0.40);
scene.add(hemiLight);

const keyDirLight = new THREE.DirectionalLight(0xffe6c7, 1.32);
const KEY_LIGHT_OFFSET = new THREE.Vector3(-22, 38, 26);
keyDirLight.target.position.set(0.0, 0.0, 8.0);
keyDirLight.position.copy(keyDirLight.target.position).add(KEY_LIGHT_OFFSET);
keyDirLight.castShadow = true;
keyDirLight.shadow.mapSize.set(IS_MOBILE ? 1024 : 2048, IS_MOBILE ? 1024 : 2048);
keyDirLight.shadow.camera.near = 2;
keyDirLight.shadow.camera.far = 135;
const shadowBound = 40;
const SHADOW_MAP_RES = IS_MOBILE ? 1024 : 2048;
const SHADOW_TEXEL_SNAP = ((shadowBound * 2) / SHADOW_MAP_RES) * 24.0;
keyDirLight.shadow.camera.left = -shadowBound;
keyDirLight.shadow.camera.right = shadowBound;
keyDirLight.shadow.camera.top = shadowBound;
keyDirLight.shadow.camera.bottom = -shadowBound;
keyDirLight.shadow.bias = -0.00045;
keyDirLight.shadow.normalBias = 0.022;
scene.add(keyDirLight);
scene.add(keyDirLight.target);

const rimDirLight = new THREE.DirectionalLight(0x6cd8ff, 0.52);
rimDirLight.position.set(36, 26, -38);
scene.add(rimDirLight);

// 中央圣诞树与迎宾地毯的温暖蜂蜜琥珀核心主灯（全部 6 盏 PointLight 均顶层常驻 visible=true，零动态增删，100% 杜绝 Shader 重编译！）
const treeWarmCoreLight = new THREE.PointLight(0xffc668, 9.6, 42.0, 1.4);
treeWarmCoreLight.position.set(0, 7.6, 7.2);
scene.add(treeWarmCoreLight);

const campfireLight = new THREE.PointLight(0xff7218, 0.0, 34.0, 1.45);
campfireLight.position.set(45.0, 2.5, -15.0);
scene.add(campfireLight);

const sleighLight = new THREE.PointLight(0xffe094, 0.0, 46.0, 1.1);
sleighLight.position.set(0, 25.0, 32.0);
scene.add(sleighLight);

const carouselCanopyWarm = new THREE.PointLight(0xffbd59, 0.0, 38.0, 1.3);
carouselCanopyWarm.position.set(56.0, 6.6, 30.0);
scene.add(carouselCanopyWarm);

// ============================================================================
// 3. 地形高度公式与资产容器初始化（100% 精确对齐 build_expanded_world_v12.py！）
// ============================================================================
const TERRAIN_FLAT_PADS = [
  [-58.0, -32.0, 18.0],
  [56.0, -30.0, 16.0],
  [6.0, -48.0, 14.0],
  [52.0, 22.0, 18.0],
];

function evalBlenderTerrainHeight(bx, by) {
  const r = Math.hypot(bx, by);
  const flatPlaza = 0.45;
  const midBlend = Math.min(1.0, Math.max(0.0, (r - 36.0) / 52.0));
  let gentleHills =
    (0.46 * Math.sin(bx * 0.036 + 0.3) * Math.cos(by * 0.034 - 0.2) +
      0.24 * Math.sin(bx * 0.072 - by * 0.065)) *
    midBlend;

  let padAtten = 1.0;
  for (let i = 0; i < TERRAIN_FLAT_PADS.length; i++) {
    const [px, py, pr] = TERRAIN_FLAT_PADS[i];
    const dPad = Math.hypot(bx - px, by - py);
    if (dPad < pr * 1.6) {
      const tPad = Math.min(1.0, Math.max(0.0, (dPad - pr * 0.75) / (pr * 0.85)));
      padAtten *= tPad * tPad * (3.0 - 2.0 * tPad);
    }
  }
  gentleHills *= padAtten;

  const ridgeT = Math.max(0.0, (r - 126.0) / 119.0);
  const ang = Math.atan2(by, bx);
  const mountainPeaks = 1.0 + 0.34 * Math.sin(ang * 5.0 + 0.7) + 0.24 * Math.cos(ang * 8.0 - 1.2);
  const alpineRise = Math.pow(ridgeT, 1.8) * 38.0 * mountainPeaks;

  const dp = Math.hypot(bx - -56.0, by - 28.0);
  const pondDip = -0.78 * Math.exp(-Math.pow(dp / 18.4, 4.2));
  const islandMound = 0.82 * Math.exp(-Math.pow(dp / 3.4, 3.0));
  return flatPlaza + gentleHills + alpineRise + pondDip + islandMound;
}

const gltfLoader = new GLTFLoader();
const loadingText = document.getElementById('loading-text');
const loadingScreen = document.getElementById('loading-screen');

let islandRoot = null;
let parkRoot = null;
let polarStar = null;
let campfireFlameMesh = null;

const groundWalkableMeshes = [];
const clickableConvoyObjects = [];
const fireworkLauncherHitMap = new Map(); // Mesh -> launcherInfo { id, x, y, z }
const fireworkLauncherList = [];
const rideHitMap = new Map(); // Mesh -> 'coaster' | 'ferris' | 'carousel' | 'train'
const wonderlandFX = new WonderlandAtmosphereSystem(scene, pbrTextures, rideHitMap, { deferBuild: true });

const partySnowmen = [];
const plazaGreeterRefs = []; // 广场迎宾毛毡圣诞老人与呆萌毛毡雪人动态部件
const occluderTrees = new Map();
const obstacleCircles = [{ x: 0.0, z: 0.0, r: 3.85 }];

// 三大可玩游乐设施动态组件
const parkRides = {
  ferrisWheel: null,
  ferrisCabins: [],
  ferrisSharedGlassMat: null,
  ferrisInsideGlassMat: null,
  ferrisSeat: null,
  ferrisEntry: new THREE.Vector3(-58.0, 0.45, 32.0),

  carouselTurntable: null,
  carouselMounts: [],
  carouselSeat: null,
  carouselEntry: new THREE.Vector3(56.0, 0.45, 30.0),

  coasterCurve: null,
  coasterLength: 1033.8,
  coasterDist: 0.0,
  coasterSpeed: 10.0,
  coasterZone: 0,
  coasterPosLUT: null,
  coasterQuatLUT: null,
  coasterZoneLUT: null,
  coasterFrameCount: 0,
  coasterBoosterRings: [],
  coasterTunnelExit: null,
  coasterSparkCooldown: 0,
  coasterCars: [],
  coasterStation: new THREE.Vector3(6.0, 2.3, 48.0),
};

// 当前乘骑状态：'none' | 'coaster' | 'ferris' | 'carousel'
let activeRideMode = 'none';

// 6 驼鹿与皇家雪橇编队（sleighLight 已顶层常驻于 scene，避免 convoySleighAnchor 显隐切换引起 NUM_POINT_LIGHTS 变化）
const convoySleighAnchor = new THREE.Group();
scene.add(convoySleighAnchor);

function findNodeOrBone(root, exactName) {
  const direct = root.getObjectByName(exactName);
  if (direct) return direct;
  let match = null;
  root.traverse((o) => {
    if (!match && o.name && o.name.startsWith(exactName)) {
      match = o;
    }
  });
  return match;
}

const mooseConvoyUnits = [];
let santaArmWave = null;
let santaHeadPivot = null;
let sleighReinHookL = null;
let sleighReinHookR = null;

const REIN_SAMPLES = 36;
const reinLeftCurvePts = Array.from({ length: 4 }, () => new THREE.Vector3());
const reinRightCurvePts = Array.from({ length: 4 }, () => new THREE.Vector3());
const reinLeftGeo = new THREE.BufferGeometry().setFromPoints(
  Array.from({ length: REIN_SAMPLES + 1 }, (_, i) => new THREE.Vector3(0, -999, i * 0.01))
);
const reinRightGeo = new THREE.BufferGeometry().setFromPoints(
  Array.from({ length: REIN_SAMPLES + 1 }, (_, i) => new THREE.Vector3(0, -999, i * 0.01))
);
const reinMat = new THREE.LineBasicMaterial({ color: 0xb5384a, transparent: true, opacity: 0.92 });
const reinLineLeft = new THREE.Line(reinLeftGeo, reinMat);
const reinLineRight = new THREE.Line(reinRightGeo, reinMat);
reinLineLeft.frustumCulled = false;
reinLineRight.frustumCulled = false;
scene.add(reinLineLeft);
scene.add(reinLineRight);

// 圣诞老人皇家雪橇与 6 头北极萌鹿全园七大设施立体巡礼观赏航线：
// 采用 12 锚点无折角逆时针单环 + 1024 槽等弧长 36 遍环形高斯平滑 LUT，最小转弯半径 > 21m，彻底消除任何急弯折返与队形甩尾！
const flightWaypoints = [
  new THREE.Vector3(-48.5, 20.8, -1.5), // 1. 西侧松林滑翔切入摩天轮正面
  new THREE.Vector3(-40.5, 23.8, 17.5), // 2. 【观赏点 E】42m 奶龙全息摩天轮轮心平视观景走廊
  new THREE.Vector3(-23.5, 19.6, 32.5), // 3. 西南柔和下掠飞向中央圣树广场
  new THREE.Vector3(-1.0, 17.4, 36.0), // 4. 【观赏点 A/F】中央 22m 圣诞树南广场与过山车霓虹站台双景同框
  new THREE.Vector3(22.5, 19.0, 33.5), // 5. 掠过广场迎宾圣诞老人、雪人、阔角驼鹿与蒸汽小火车
  new THREE.Vector3(42.0, 23.2, 22.5), // 6. 【观赏点 B】18.6m 皇家巴洛克旋转木马华盖穹顶上空俯赏
  new THREE.Vector3(50.5, 21.2, 2.0), // 7. 东侧大圆弧顺滑转向北欧雪屋村落
  new THREE.Vector3(43.5, 18.4, -19.5), // 8. 【观赏点 C】东北北欧红木雪屋与篝火圣诞市集暖灯低空掠影
  new THREE.Vector3(25.5, 23.6, -38.5), // 9. 东北舒缓攀升飞往北区高空观景走廊
  new THREE.Vector3(0.0, 27.2, -46.5), // 10.【观赏点 D】高空平视远眺极光巨龙号 360° 垂直大回环与盘龙螺旋
  new THREE.Vector3(-26.0, 23.6, -40.5), // 11. 西北轻盈滑翔下降飞向镜面冰湖
  new THREE.Vector3(-44.5, 18.8, -22.5), // 12.【观赏点 G】西北 38m 镜面极光大冰湖与星晶方尖碑岛上空掠影
];
const flightCurve = new THREE.CatmullRomCurve3(flightWaypoints, true, 'centripetal', 0.5);
const FLIGHT_LANDMARK_SPOTS = [
  { name: '🎄 22米星钻圣诞巨树与环树蒸汽小火车', x: 0.0, y: 9.5, z: 16.0, slowR: 27.0 },
  { name: '🎠 18.6米皇家巴洛克旋转木马', x: 52.0, y: 10.5, z: 28.0, slowR: 25.0 },
  { name: '🏡 北欧红木雪屋与篝火圣诞市集', x: 46.0, y: 4.5, z: -21.0, slowR: 25.0 },
  { name: '🎢 极光巨龙号 360° 垂直大回环', x: 6.0, y: 22.0, z: -64.0, slowR: 32.0 },
  { name: '⛸️ 38米镜面极光大冰湖与星晶岛', x: -53.0, y: 3.5, z: -26.0, slowR: 25.0 },
  { name: '🎡 42米「东湖之眼」奶龙全息摩天轮', x: -54.0, y: 23.2, z: 26.0, slowR: 28.0 },
  { name: '🚀 1034米极光巨龙过山车霓虹站台', x: 6.0, y: 6.5, z: 46.0, slowR: 23.0 },
];

const CONVOY_LUT_COUNT = 1024;
const convoyPosLUT = new Float32Array(CONVOY_LUT_COUNT * 3);
const convoyFwdLUT = new Float32Array(CONVOY_LUT_COUNT * 3);
const convoyLatLUT = new Float32Array(CONVOY_LUT_COUNT * 3); // 编队局部 +X 轴（含过弯侧倾，对应右侧驯鹿与 Sleigh_ReinHook_R）
const convoyBankLUT = new Float32Array(CONVOY_LUT_COUNT);
const convoyQuatLUT = new Array(CONVOY_LUT_COUNT);
let convoyTotalLength = 290.0;

{
  const rawPts = new Float32Array(CONVOY_LUT_COUNT * 3);
  const tmpP = new THREE.Vector3();
  for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
    flightCurve.getPointAt(i / CONVOY_LUT_COUNT, tmpP);
    rawPts[i * 3] = tmpP.x;
    rawPts[i * 3 + 1] = tmpP.y;
    rawPts[i * 3 + 2] = tmpP.z;
  }
  // 36 遍环形 [1, 4, 6, 4, 1]/16 卷积滤波：100% 抹平分段样条二阶/三阶导数折点，确保位置、切线、曲率与侧倾角 C^∞ 丝滑连续！
  const scratchPts = new Float32Array(CONVOY_LUT_COUNT * 3);
  for (let pass = 0; pass < 36; pass++) {
    for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
      const im2 = ((i - 2 + CONVOY_LUT_COUNT) % CONVOY_LUT_COUNT) * 3;
      const im1 = ((i - 1 + CONVOY_LUT_COUNT) % CONVOY_LUT_COUNT) * 3;
      const i0 = i * 3;
      const ip1 = ((i + 1) % CONVOY_LUT_COUNT) * 3;
      const ip2 = ((i + 2) % CONVOY_LUT_COUNT) * 3;
      scratchPts[i0] = (rawPts[im2] + 4 * rawPts[im1] + 6 * rawPts[i0] + 4 * rawPts[ip1] + rawPts[ip2]) / 16.0;
      scratchPts[i0 + 1] =
        (rawPts[im2 + 1] + 4 * rawPts[im1 + 1] + 6 * rawPts[i0 + 1] + 4 * rawPts[ip1 + 1] + rawPts[ip2 + 1]) / 16.0;
      scratchPts[i0 + 2] =
        (rawPts[im2 + 2] + 4 * rawPts[im1 + 2] + 6 * rawPts[i0 + 2] + 4 * rawPts[ip1 + 2] + rawPts[ip2 + 2]) / 16.0;
    }
    rawPts.set(scratchPts);
  }

  // 精确重算闭合弧长并重采样为 1024 个严格等米距槽位
  const cumArc = new Float32Array(CONVOY_LUT_COUNT + 1);
  cumArc[0] = 0.0;
  for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
    const i0 = i * 3;
    const i1 = ((i + 1) % CONVOY_LUT_COUNT) * 3;
    const dx = rawPts[i1] - rawPts[i0];
    const dy = rawPts[i1 + 1] - rawPts[i0 + 1];
    const dz = rawPts[i1 + 2] - rawPts[i0 + 2];
    cumArc[i + 1] = cumArc[i] + Math.hypot(dx, dy, dz);
  }
  convoyTotalLength = cumArc[CONVOY_LUT_COUNT];

  let segCursor = 0;
  for (let s = 0; s < CONVOY_LUT_COUNT; s++) {
    const targetArc = (s / CONVOY_LUT_COUNT) * convoyTotalLength;
    while (segCursor < CONVOY_LUT_COUNT - 1 && cumArc[segCursor + 1] < targetArc) {
      segCursor++;
    }
    const segLen = Math.max(1e-6, cumArc[segCursor + 1] - cumArc[segCursor]);
    const alpha = (targetArc - cumArc[segCursor]) / segLen;
    const a0 = segCursor * 3;
    const a1 = ((segCursor + 1) % CONVOY_LUT_COUNT) * 3;
    convoyPosLUT[s * 3] = rawPts[a0] + (rawPts[a1] - rawPts[a0]) * alpha;
    convoyPosLUT[s * 3 + 1] = rawPts[a0 + 1] + (rawPts[a1 + 1] - rawPts[a0 + 1]) * alpha;
    convoyPosLUT[s * 3 + 2] = rawPts[a0 + 2] + (rawPts[a1 + 2] - rawPts[a0 + 2]) * alpha;
  }

  // 计算每槽单位切向量与平滑水平曲率侧倾四元数（局部 +Z 为前进方向，局部 +X 为 WorldUp × Forward，与 Sleigh_ReinHook_L(-0.58)/R(+0.58) 完美同侧！）
  const ds = convoyTotalLength / CONVOY_LUT_COUNT;
  const rawBank = new Float32Array(CONVOY_LUT_COUNT);
  for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
    const im1 = ((i - 1 + CONVOY_LUT_COUNT) % CONVOY_LUT_COUNT) * 3;
    const ip1 = ((i + 1) % CONVOY_LUT_COUNT) * 3;
    let fx = convoyPosLUT[ip1] - convoyPosLUT[im1];
    let fy = convoyPosLUT[ip1 + 1] - convoyPosLUT[im1 + 1];
    let fz = convoyPosLUT[ip1 + 2] - convoyPosLUT[im1 + 2];
    const fl = Math.max(1e-6, Math.hypot(fx, fy, fz));
    convoyFwdLUT[i * 3] = fx / fl;
    convoyFwdLUT[i * 3 + 1] = fy / fl;
    convoyFwdLUT[i * 3 + 2] = fz / fl;
  }
  for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
    const im6 = ((i - 6 + CONVOY_LUT_COUNT) % CONVOY_LUT_COUNT) * 3;
    const ip6 = ((i + 6) % CONVOY_LUT_COUNT) * 3;
    const fAx = convoyFwdLUT[im6];
    const fAz = convoyFwdLUT[im6 + 2];
    const fBx = convoyFwdLUT[ip6];
    const fBz = convoyFwdLUT[ip6 + 2];
    // 水平转向曲率 kappa_y = (fA.z * fB.x - fA.x * fB.z) / (12 * ds)；左转时 kappa_y > 0，向弯心内侧自然倾斜 rotateZ(-bank)
    const crossY = fAz * fBx - fAx * fBz;
    const kappaY = crossY / Math.max(0.5, 12.0 * ds);
    rawBank[i] = THREE.MathUtils.clamp(-kappaY * 7.8, -0.22, 0.22);
  }
  const smoothBank = new Float32Array(CONVOY_LUT_COUNT);
  for (let pass = 0; pass < 12; pass++) {
    const src = pass === 0 ? rawBank : smoothBank;
    for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
      const im2 = (i - 2 + CONVOY_LUT_COUNT) % CONVOY_LUT_COUNT;
      const im1 = (i - 1 + CONVOY_LUT_COUNT) % CONVOY_LUT_COUNT;
      const ip1 = (i + 1) % CONVOY_LUT_COUNT;
      const ip2 = (i + 2) % CONVOY_LUT_COUNT;
      scratchPts[i] = (src[im2] + 4 * src[im1] + 6 * src[i] + 4 * src[ip1] + src[ip2]) / 16.0;
    }
    for (let i = 0; i < CONVOY_LUT_COUNT; i++) smoothBank[i] = scratchPts[i];
  }
  convoyBankLUT.set(smoothBank);

  const vFwd = new THREE.Vector3();
  const vWorldUp = new THREE.Vector3(0, 1, 0);
  const vLat = new THREE.Vector3();
  const vUp = new THREE.Vector3();
  const vBankLat = new THREE.Vector3();
  const vBankUp = new THREE.Vector3();
  const mBasis = new THREE.Matrix4();

  for (let i = 0; i < CONVOY_LUT_COUNT; i++) {
    vFwd.set(convoyFwdLUT[i * 3], convoyFwdLUT[i * 3 + 1], convoyFwdLUT[i * 3 + 2]).normalize();
    vLat.crossVectors(vWorldUp, vFwd).normalize();
    vUp.crossVectors(vFwd, vLat).normalize();
    const cb = Math.cos(smoothBank[i]);
    const sb = Math.sin(smoothBank[i]);
    // 绕前进轴 +Z 旋转 smoothBank[i]：X' = X*cos + Y*sin, Y' = -X*sin + Y*cos
    vBankLat.copy(vLat).multiplyScalar(cb).addScaledVector(vUp, sb).normalize();
    vBankUp.copy(vUp).multiplyScalar(cb).addScaledVector(vLat, -sb).normalize();
    convoyLatLUT[i * 3] = vBankLat.x;
    convoyLatLUT[i * 3 + 1] = vBankLat.y;
    convoyLatLUT[i * 3 + 2] = vBankLat.z;

    mBasis.makeBasis(vBankLat, vBankUp, vFwd);
    const q = new THREE.Quaternion().setFromRotationMatrix(mBasis);
    if (i > 0 && convoyQuatLUT[i - 1].dot(q) < 0) {
      q.set(-q.x, -q.y, -q.z, -q.w);
    }
    convoyQuatLUT[i] = q;
  }
}

function sampleConvoyLUT(distMeters, outPos, outQuat, outFwd, outLat) {
  let d = distMeters % convoyTotalLength;
  if (d < 0) d += convoyTotalLength;
  const fIdx = (d / convoyTotalLength) * CONVOY_LUT_COUNT;
  const i0 = Math.floor(fIdx) % CONVOY_LUT_COUNT;
  const i1 = (i0 + 1) % CONVOY_LUT_COUNT;
  const t = fIdx - Math.floor(fIdx);
  const a0 = i0 * 3;
  const a1 = i1 * 3;

  if (outPos) {
    outPos.set(
      convoyPosLUT[a0] + (convoyPosLUT[a1] - convoyPosLUT[a0]) * t,
      convoyPosLUT[a0 + 1] + (convoyPosLUT[a1 + 1] - convoyPosLUT[a0 + 1]) * t,
      convoyPosLUT[a0 + 2] + (convoyPosLUT[a1 + 2] - convoyPosLUT[a0 + 2]) * t
    );
  }
  if (outFwd) {
    outFwd
      .set(
        convoyFwdLUT[a0] + (convoyFwdLUT[a1] - convoyFwdLUT[a0]) * t,
        convoyFwdLUT[a0 + 1] + (convoyFwdLUT[a1 + 1] - convoyFwdLUT[a0 + 1]) * t,
        convoyFwdLUT[a0 + 2] + (convoyFwdLUT[a1 + 2] - convoyFwdLUT[a0 + 2]) * t
      )
      .normalize();
  }
  if (outLat) {
    outLat
      .set(
        convoyLatLUT[a0] + (convoyLatLUT[a1] - convoyLatLUT[a0]) * t,
        convoyLatLUT[a0 + 1] + (convoyLatLUT[a1 + 1] - convoyLatLUT[a0 + 1]) * t,
        convoyLatLUT[a0 + 2] + (convoyLatLUT[a1 + 2] - convoyLatLUT[a0 + 2]) * t
      )
      .normalize();
  }
  if (outQuat) {
    outQuat.copy(convoyQuatLUT[i0]).slerp(convoyQuatLUT[i1], t);
    if (convoyQuatLUT[i0].dot(convoyQuatLUT[i1]) < 0) {
      // 闭合首尾交界点符号保护
      _convoyTmpQuatNeg.set(
        -convoyQuatLUT[i1].x,
        -convoyQuatLUT[i1].y,
        -convoyQuatLUT[i1].z,
        -convoyQuatLUT[i1].w
      );
      outQuat.copy(convoyQuatLUT[i0]).slerp(_convoyTmpQuatNeg, t);
    }
  }
  return convoyBankLUT[i0] + (convoyBankLUT[i1] - convoyBankLUT[i0]) * t;
}

let _currentConvoySightName = FLIGHT_LANDMARK_SPOTS[0].name;
let _convoyDistMeters = convoyTotalLength * 0.22;
let _convoyBankRoll = 0.0;
let _convoyGallopPhase = 0.0;
let _santaSightLookYaw = 0.0;
let _chaseLookYawOffset = 0.0;
let _chaseLookPitchOffset = 0.0;
let _chaseZoomDist = 1.0;
const _convoySampleQuat = new THREE.Quaternion();
const _convoyTmpQuatNeg = new THREE.Quaternion();
const _convoyLatVec = new THREE.Vector3();
const _convoyPoiDir = new THREE.Vector3();

// 照片定制 3D 卡通主角（重要：绝不在 playerGroup 内挂载任何 Light，确保显隐角色时 NUM_POINT_LIGHTS 恒定不变，0 Shader 重编译！）
const playerGroup = new THREE.Group();
playerGroup.position.set(0.0, 0.45, 18.5);
playerGroup.rotation.y = Math.PI;
scene.add(playerGroup);

let hero = null; // HeroCharacter 实例（默认圣诞红绒圣诞帽 + 北欧雪花毛衣 + 冬青绿铃铛围巾盛装角色）
let treeMagic = null; // 圣诞树拍立得挂片、星系散开、星光粒子写字祝福、3D 吉祥物与常驻无画面手势系统
let genesisDirector = null; // 星核创世聚树 · 常驻静默手势看照片 · 万粒星尘全园展开引擎
const uWorldRevealRadius = { value: 9999.0 };
const distantForestIMs = [];
const islandForestIMs = [];
const cottageIMs = [];
let cottageWarmGlowIM = null;
const cottageNodes = [];
let currentAuroraThemeKey = 'emerald';
let _loadingFinishedAt = 0;
let _unfoldFinishedAtMs = 0;
let _smoothEffSb = 0.0;
let _smoothCamFloorY = null;

// Game Feel (Juice) trauma² 微幅柔和相机呼吸冲击模型（参考 game-feel skill，使用不可公度双正弦替代随机白噪抖动）
let _cameraTrauma = 0.0;
let _cameraTraumaTime = 0.0;
let _cameraShakeStrength = 0.72; // 支持无障碍减弱晃动 (0..1)
function addCameraTrauma(amount) {
  _cameraTrauma = Math.min(1.0, Math.max(0.0, _cameraTrauma + amount));
}
window.__setCameraShakeStrength = (s) => {
  _cameraShakeStrength = Math.min(1.0, Math.max(0.0, Number(s) || 0));
};

function easeOutBackMain(k) {
  const c1 = 1.70158;
  const m = Math.min(1.0, Math.max(0.0, k)) - 1.0;
  return 1.0 + (c1 + 1.0) * m * m * m + c1 * m * m;
}
const avatarController = new PhotoCartoonAvatarController(playerGroup);

function setHeroVisible(vis) {
  const v = Boolean(vis);
  if (hero && hero.root) {
    hero.root.visible = v;
  }
}

const playerRig = { footHalo: null };
{
  const shCv = document.createElement('canvas');
  shCv.width = 128;
  shCv.height = 128;
  const sCtx = shCv.getContext('2d');
  const sGrad = sCtx.createRadialGradient(64, 64, 6, 64, 64, 62);
  sGrad.addColorStop(0.0, 'rgba(6, 14, 34, 0.52)');
  sGrad.addColorStop(0.45, 'rgba(8, 18, 42, 0.28)');
  sGrad.addColorStop(1.0, 'rgba(8, 18, 42, 0.0)');
  sCtx.fillStyle = sGrad;
  sCtx.fillRect(0, 0, 128, 128);
  const shTex = new THREE.CanvasTexture(shCv);
  const shGeo = new THREE.PlaneGeometry(0.92, 0.92);
  shGeo.rotateX(-Math.PI * 0.5);
  const shMesh = new THREE.Mesh(
    shGeo,
    new THREE.MeshBasicMaterial({
      map: shTex,
      transparent: true,
      depthWrite: false,
      opacity: 0.92,
    })
  );
  shMesh.position.y = 0.025;
  shMesh.renderOrder = 1;
  playerGroup.add(shMesh);
  playerRig.footHalo = shMesh;
}

const playerState = {
  velY: 0,
  jumpOffset: 0,
  onGround: true,
  airJumpsUsed: 0,
  walkCycle: 0,
  currentSpeed: 0,
  skateVx: 0,
  skateVz: 0,
  skateBankRoll: 0,
  onSkatingPond: false,
};

function applyPBRDetailToMaterial(mat, mesh) {
  if (!mat) return;
  for (const tk of ['map', 'normalMap', 'roughnessMap', 'emissiveMap']) {
    const tx = mat[tk];
    if (tx && tx.anisotropy !== undefined && tx.anisotropy < MAX_ANISOTROPY) {
      tx.anisotropy = MAX_ANISOTROPY;
    }
  }
  const mName = mat.name || '';

  // 三大标志性游乐设施专属工业/宫廷材质精准还原（高透球舱玻璃、镀铬压杠、金丝雀黄跑车漆、纯白钢桁架、巴洛克暖金灯泡）
  if (mName.startsWith('Mat_Ride_')) {
    if (!mat.userData.polished) {
      mat.userData.polished = true;
      if (mName === 'Mat_Ride_ClearGlass') {
        mat.color.setHex(0xdcf4ff);
        mat.transparent = true;
        mat.opacity = 0.24;
        mat.roughness = 0.05;
        mat.metalness = 0.08;
        mat.depthWrite = false;
        mat.side = THREE.DoubleSide;
        mat.envMapIntensity = 1.65;
      } else if (mName === 'Mat_Ride_Chrome') {
        mat.color.setHex(0xe8eef5);
        mat.roughness = 0.14;
        mat.metalness = 0.92;
        mat.envMapIntensity = 1.35;
      } else if (mName === 'Mat_Ride_CanaryYellow') {
        mat.color.setHex(0xffc914);
        mat.roughness = 0.22;
        mat.metalness = 0.06;
        mat.envMapIntensity = 0.95;
      } else if (mName === 'Mat_Ride_FerrisWhite' || mName === 'Mat_Ride_WhiteTruss') {
        mat.color.setHex(mName === 'Mat_Ride_FerrisWhite' ? 0xf4f7fb : 0xf5f2eb);
        mat.roughness = 0.30;
        mat.metalness = 0.14;
        mat.envMapIntensity = 0.85;
      } else if (mName === 'Mat_Ride_CoasterRedRail') {
        mat.color.setHex(0xe6352b);
        mat.roughness = 0.26;
        mat.metalness = 0.24;
        mat.envMapIntensity = 0.85;
      } else if (mName === 'Mat_Ride_CarouselGold') {
        mat.color.setHex(0xeab954);
        mat.roughness = 0.24;
        mat.metalness = 0.78;
        mat.envMapIntensity = 1.05;
      } else if (mName === 'Mat_Ride_CarouselBulb' || mName === 'Mat_Ride_WarmBulb') {
        mat.color.setHex(0xfff3d1);
        mat.emissive.setHex(0xffb84d);
        mat.emissiveIntensity = 1.75;
        mat.roughness = 0.15;
      } else if (mName === 'Mat_Ride_FerrisSoftLED') {
        mat.color.setHex(0xeaf6ff);
        mat.emissive.setHex(0x8cd8ff);
        mat.emissiveIntensity = 0.65;
      } else if (mName === 'Mat_Ride_FerrisHollyGreen') {
        mat.color.setHex(0x136e3a);
        mat.roughness = 0.72;
        injectFuzzyFeltShader(mat, 0.28);
      } else if (mName === 'Mat_Ride_FerrisFestiveRed') {
        mat.color.setHex(0xdc1e2e);
        mat.roughness = 0.34;
        injectFuzzyFeltShader(mat, 0.22);
      } else if (mName === 'Mat_Ride_FerrisGold') {
        mat.color.setHex(0xf6c948);
        mat.emissive.setHex(0xffb42c);
        mat.emissiveIntensity = 0.42;
        mat.roughness = 0.22;
        mat.metalness = 0.82;
      } else if (mName === 'Mat_Ride_FerrisNeonGold') {
        mat.color.setHex(0xfff4c2);
        mat.emissive.setHex(0xffc238);
        mat.emissiveIntensity = 2.05;
        mat.roughness = 0.14;
      } else if (mName === 'Mat_Ride_FerrisNeonRose') {
        mat.color.setHex(0xffbfd0);
        mat.emissive.setHex(0xff3b72);
        mat.emissiveIntensity = 1.95;
        mat.roughness = 0.14;
      } else if (mName === 'Mat_Ride_FerrisNeonCyan') {
        mat.color.setHex(0xc8fff9);
        mat.emissive.setHex(0x2af7e4);
        mat.emissiveIntensity = 1.95;
        mat.roughness = 0.14;
      } else if (mName === 'Mat_Ride_AuroraCrystalCyan') {
        mat.color.setHex(0xb8fff9);
        mat.emissive.setHex(0x1ef6e8);
        mat.emissiveIntensity = 2.15;
        mat.roughness = 0.10;
      } else if (mName === 'Mat_Ride_AuroraCrystalViolet') {
        mat.color.setHex(0xe8c4ff);
        mat.emissive.setHex(0xa848ff);
        mat.emissiveIntensity = 1.95;
        mat.roughness = 0.12;
      } else if (mName === 'Mat_Ride_AuroraCavernShell') {
        mat.color.setHex(0x1b4e7a);
        mat.emissive.setHex(0x0b365c);
        mat.emissiveIntensity = 0.55;
        mat.roughness = 0.18;
        mat.metalness = 0.22;
      } else if (mName === 'Mat_Ride_CarouselTurquoise') {
        mat.emissiveIntensity = 0.95;
        mat.roughness = 0.25;
      } else if (mName === 'Mat_Ride_CarouselHoneyWood') {
        if (mesh) ensureMeshWorldUV(mesh, 0.55);
        mat.normalMap = pbrTextures.woodNormalMap;
        mat.normalScale = new THREE.Vector2(0.22, 0.22);
        mat.roughness = 0.45;
        mat.envMapIntensity = 0.65;
      } else {
        mat.envMapIntensity = 0.75;
      }
      if (mName !== 'Mat_Ride_ClearGlass') {
        injectWorldCrystallizeGlow(mat, uWorldRevealRadius, auroraUniforms.uTime);
      }
      mat.needsUpdate = true;
    }
    return;
  }

  // 提灯雪橇暖光灯笼、驯鹿鎏金铜铃与领头驯鹿鲁道夫红鼻专属材质
  if (mName === 'Mat_Sleigh_LanternGlow') {
    mat.color.setHex(0xfff3c8);
    mat.emissive.setHex(0xffb848);
    mat.emissiveIntensity = 2.35;
    mat.roughness = 0.18;
    mat.needsUpdate = true;
    return;
  }
  if (mName === 'Mat_Rudolph_GlowNose') {
    mat.color.setHex(0xff2828);
    mat.emissive.setHex(0xff2218);
    mat.emissiveIntensity = 1.75;
    mat.roughness = 0.22;
    mat.needsUpdate = true;
    return;
  }
  if (mName.includes('SleighBells')) {
    mat.color.setHex(0xffd658);
    mat.emissive.setHex(0x8a5208);
    mat.emissiveIntensity = 0.32;
    mat.roughness = 0.15;
    mat.metalness = 0.88;
    mat.envMapIntensity = 1.55;
    mat.needsUpdate = true;
    return;
  }
  if (mName.includes('VelvetCollar')) {
    mat.color.setHex(0xd41c2c);
    mat.emissive.setHex(0x3a050b);
    mat.emissiveIntensity = 0.20;
    mat.roughness = 0.62;
    mat.envMapIntensity = 0.85;
    injectFuzzyFeltShader(mat, 0.26);
    mat.needsUpdate = true;
    return;
  }

  // 冰湖极光水晶簇、中央圣树礼盒珠宝缎带、鎏金装饰与复古铸铁街灯专属高质感 PBR 材质（严控自发光强度，完整保留宝石折面与立体棱线，绝不过曝泛白！）
  if (mName === 'Mat_Crystal_Cyan' || mName === 'Mat_Crystal_Violet') {
    const isCyan = mName === 'Mat_Crystal_Cyan';
    mat.color.setHex(isCyan ? 0x1ee0d6 : 0x9848ff);
    mat.emissive.setHex(isCyan ? 0x0a9e96 : 0x6222cc);
    mat.emissiveIntensity = 0.56;
    mat.roughness = 0.08;
    mat.metalness = 0.36;
    mat.envMapIntensity = 1.82;
    injectWorldCrystallizeGlow(mat, uWorldRevealRadius, auroraUniforms.uTime);
    mat.needsUpdate = true;
    return;
  }
  if (mName === 'Mat_Dark_Iron') {
    mat.color.setHex(0x283345);
    mat.roughness = 0.34;
    mat.metalness = 0.78;
    mat.envMapIntensity = 1.32;
    injectWorldCrystallizeGlow(mat, uWorldRevealRadius, auroraUniforms.uTime);
    mat.needsUpdate = true;
    return;
  }
  if (
    mName.startsWith('Mat_GrandTree_') ||
    mName === 'Mat_Royal_BrightGold' ||
    mName === 'Mat_Candy_GlossRed' ||
    mName === 'Mat_Holly_BerryRed'
  ) {
    if (mName.includes('Gold')) {
      mat.roughness = mName.includes('Mirror') ? 0.12 : 0.20;
      mat.metalness = 0.86;
      mat.envMapIntensity = 1.58;
      if (mat.emissive && mat.color) {
        mat.emissive.copy(mat.color);
        mat.emissiveIntensity = 0.22;
      }
    } else if (mName.includes('Sapphire') || mName.includes('Emerald')) {
      mat.roughness = 0.16;
      mat.metalness = 0.72;
      mat.envMapIntensity = 1.52;
      if (mat.emissive && mat.color) {
        mat.emissive.copy(mat.color);
        mat.emissiveIntensity = 0.24;
      }
    } else if (mName.includes('PearlWhite') || mName === 'Mat_Candy_GlossRed' || mName === 'Mat_Holly_BerryRed') {
      mat.roughness = 0.16;
      mat.metalness = 0.12;
      mat.envMapIntensity = 1.42;
      if (mat.emissive && mat.color) {
        mat.emissive.copy(mat.color);
        mat.emissiveIntensity = 0.18;
      }
    } else {
      // VelvetRed 等丝绒礼盒表面
      if (mesh) ensureMeshWorldUV(mesh, 1.4, true);
      mat.normalMap = pbrTextures.feltNormalMap;
      mat.normalScale = new THREE.Vector2(0.36, 0.36);
      mat.roughness = 0.56;
      mat.metalness = 0.08;
      mat.envMapIntensity = 0.92;
      injectFuzzyFeltShader(mat, 0.26);
    }
    injectWorldCrystallizeGlow(mat, uWorldRevealRadius, auroraUniforms.uTime);
    mat.needsUpdate = true;
    return;
  }

  // 外部高精烘焙贴图模型（同源 5.8 头身精雕连帽少年、柔光圣诞老人、提灯礼盒雪橇、北极白胸驯鹿、巨角驼鹿）：严禁重写 UV 或覆盖原有法线贴图！
  if (mat.map) {
    if (!mat.userData.polished) {
      mat.userData.polished = true;
      mat.envMapIntensity = 0.95;
      // 适度温润补光（0.13 保留丰富明暗立体体积感，不再发灰发平！）
      mat.emissiveMap = mat.map;
      mat.emissive.setHex(0xfff2de);
      mat.emissiveIntensity = 0.13;
      if (mat.roughness !== undefined) {
        mat.roughness = Math.min(Math.max(mat.roughness, 0.36), 0.84);
      }
      mat.needsUpdate = true;
    }
    return;
  }

  if (mat.emissive && mat.emissive.r + mat.emissive.g + mat.emissive.b > 0.05) {
    const curIntensity = mat.emissiveIntensity !== undefined ? mat.emissiveIntensity : 1.0;
    if (mName.includes('WarmWindow')) {
      mat.color.setHex(0xfff6dc);
      mat.emissive.setHex(0xffae3c);
      mat.emissiveIntensity = 1.82;
      mat.roughness = 0.14;
    } else {
      mat.emissiveIntensity = Math.min(1.6, curIntensity * 0.62);
    }
  }

  // 全场景统一定格动画羊毛毡 / 北欧原木 / 冰晶雪原复合高质感 PBR
  const isBeadOrGlass = /Bead_Gloss|Eye|Mirror|Ice|Glass|WarmWindow|RudolphNose|Lamp|Crystal/i.test(mName);
  const isWarmGold = /Gold|Brass/i.test(mName);
  const isChibiBright = /ChibiSkin|FestiveRed|SnowWhite|WarmBeard|Reindeer|Moose/i.test(mName);
  if (!mat.userData.polished) {
    mat.userData.polished = true;
    if (isBeadOrGlass) {
      if (mat.roughness !== undefined) mat.roughness = Math.min(mat.roughness, 0.18);
      mat.envMapIntensity = 1.25;
    } else if (isWarmGold) {
      if (mat.roughness !== undefined) mat.roughness = 0.24;
      if (mat.metalness !== undefined) mat.metalness = 0.72;
      mat.envMapIntensity = 1.28;
    } else if (isChibiBright) {
      if (mat.roughness !== undefined) mat.roughness = 0.78;
      if (mat.metalness !== undefined) mat.metalness = 0.0;
      if (mat.clearcoat !== undefined) mat.clearcoat = 0.0;
      mat.envMapIntensity = 0.75;
      if (mat.emissive && mat.color) {
        mat.emissive.copy(mat.color);
        mat.emissiveIntensity = 0.12;
      }
      injectFuzzyFeltShader(mat, 0.24);
    } else {
      if (mat.roughness !== undefined) mat.roughness = Math.max(mat.roughness, 0.80);
      if (mat.metalness !== undefined) mat.metalness = 0.0;
      if (mat.clearcoat !== undefined) mat.clearcoat = 0.0;
      if (mat.specularIntensity !== undefined) mat.specularIntensity = 0.36;
      mat.envMapIntensity = 0.48;
      injectFuzzyFeltShader(mat, mName.startsWith('Mat_Felt_') ? 0.26 : 0.18);
    }
  }

  // 北欧红木雪屋墙板、木门窗框与原木长椅（优先赋予真实世界尺度木纹法线与温润清漆木光泽，不再被通用毛毡提前截断！）
  if (mName === 'Mat_Felt_CabinRed' || mName === 'Mat_Felt_CabinCream') {
    const isRedWall = mName === 'Mat_Felt_CabinRed';
    if (mesh) ensureMeshWorldUV(mesh, 0.72, true);
    if (isRedWall) {
      mat.color.setHex(0xa82626);
      mat.emissive.setHex(0x280705);
      mat.emissiveIntensity = 0.14;
    } else {
      mat.color.setHex(0xf4ead8);
      mat.emissive.setHex(0x2a1c10);
      mat.emissiveIntensity = 0.10;
    }
    mat.normalMap = pbrTextures.woodNormalMap;
    mat.normalScale = new THREE.Vector2(0.48, 0.48);
    mat.roughness = 0.54;
    mat.metalness = 0.04;
    mat.envMapIntensity = 0.88;
    mat.needsUpdate = true;
    return;
  }

  if (
    mName.startsWith('Mat_Felt_') &&
    !isBeadOrGlass &&
    !mName.includes('Snow') &&
    !mName.includes('Wood')
  ) {
    if (mesh) ensureMeshWorldUV(mesh, 1.35, true);
    mat.normalMap = pbrTextures.feltNormalMap;
    mat.normalScale = new THREE.Vector2(0.42, 0.42);
    mat.roughnessMap = pbrTextures.feltRoughnessMap;
    mat.roughness = 0.86;
    mat.metalness = 0.0;
    mat.envMapIntensity = 0.52;
    mat.needsUpdate = true;
    return;
  }

  if (mName.includes('MerrySign')) {
    mat.emissiveIntensity = 0.48;
    mat.roughness = 0.45;
    mat.needsUpdate = true;
  } else if (mName.includes('Path_Stone')) {
    if (mesh) ensureMeshWorldUV(mesh, 0.85, true);
    mat.color.setHex(0x5c6a82);
    mat.normalMap = pbrTextures.snowNormalMap;
    mat.normalScale = new THREE.Vector2(0.44, 0.44);
    mat.roughness = 0.68;
    mat.metalness = 0.08;
    mat.envMapIntensity = 0.76;
    injectRadialParticleReveal(mat, uWorldRevealRadius, auroraUniforms.uTime);
    mat.needsUpdate = true;
  } else if (mName.includes('Snow')) {
    const isGroundCap = Boolean(
      mesh && (mesh.name.includes('Island_SnowCap') || mesh.name.includes('Terrain') || mesh.name.includes('Ground'))
    );
    const uvScale = isGroundCap ? 0.24 : 0.65;
    if (mesh) ensureMeshWorldUV(mesh, uvScale, !isGroundCap);
    // 深邃月影冰蓝丝绒积雪 (#4d6389) + 屋顶/雪人蓬松亮白微晶星闪
    if (isGroundCap) {
      mat.color.setHex(0x4d6389);
      injectRadialParticleReveal(mat, uWorldRevealRadius, auroraUniforms.uTime, true);
    } else if (mat.color) {
      mat.color.lerp(new THREE.Color(0xdcebff), 0.52);
      if (mat.emissive) {
        mat.emissive.setHex(0x182b49);
        mat.emissiveIntensity = 0.14;
      }
    }
    mat.normalMap = pbrTextures.snowNormalMap;
    mat.normalScale = new THREE.Vector2(0.56, 0.56);
    mat.roughnessMap = pbrTextures.snowRoughnessMap;
    mat.roughness = isGroundCap ? 0.82 : 0.72;
    mat.metalness = 0.03;
    mat.envMapIntensity = isGroundCap ? 0.46 : 0.72;
    mat.needsUpdate = true;
  } else if (mName.includes('Pine') || mName.includes('Fir') || mName.includes('Spruce') || mName.includes('Holly_Bush')) {
    if (mesh) ensureMeshWorldUV(mesh, 0.58);
    mat.normalMap = pbrTextures.feltNormalMap;
    mat.normalScale = new THREE.Vector2(0.40, 0.40);
    mat.roughness = 0.78;
    mat.metalness = 0.02;
    mat.envMapIntensity = 0.55;
    mat.needsUpdate = true;
  } else if (mName.includes('Log') || mName.includes('Wood') || mName.includes('Cedar') || mName.includes('Trunk')) {
    if (mesh) ensureMeshWorldUV(mesh, 0.76, true);
    if (mName === 'Mat_Cabin_CedarTrim') {
      mat.color.setHex(0x8c542c);
      mat.emissive.setHex(0x240f04);
      mat.emissiveIntensity = 0.10;
    }
    mat.normalMap = pbrTextures.woodNormalMap;
    mat.normalScale = new THREE.Vector2(0.50, 0.50);
    mat.roughness = 0.56;
    mat.metalness = 0.04;
    mat.envMapIntensity = 0.86;
    mat.needsUpdate = true;
  } else if (mName.includes('Skating_MirrorIce')) {
    if (mesh) ensureMeshWorldUV(mesh, 0.18, true);
    mat.color.setHex(0x94d6f7);
    mat.emissive.setHex(0x0d3654);
    mat.emissiveIntensity = 0.24;
    mat.normalMap = pbrTextures.snowNormalMap;
    mat.normalScale = new THREE.Vector2(0.042, 0.042);
    mat.roughness = 0.045;
    mat.metalness = 0.36;
    mat.envMapIntensity = 1.74;
    injectRadialParticleReveal(mat, uWorldRevealRadius, auroraUniforms.uTime);
    mat.needsUpdate = true;
  } else if (!isBeadOrGlass && !isWarmGold) {
    if (mesh) ensureMeshWorldUV(mesh, 0.85);
    mat.normalMap = pbrTextures.feltNormalMap;
    mat.normalScale = new THREE.Vector2(0.32, 0.32);
    mat.envMapIntensity = Math.max(mat.envMapIntensity || 0, 0.52);
    mat.needsUpdate = true;
  }
}

async function enhanceGLTFSceneAsync(rootObj, role = 'island', yieldSlice = null) {
  const meshes = [];
  rootObj.traverse((child) => {
    if (child.isMesh) meshes.push(child);
  });
  for (let i = 0; i < meshes.length; i++) {
    const child = meshes[i];
    // 性能优化：高空镂空桁架、装饰灯泡、玻璃球壳、高空飞行车队与圣诞树密集挂球无需投射实时阴影，阴影顶点开销直降 92%！
    if (role === 'park') {
      const heavyNoShadow = /WhiteLattice|TrackTies|Bulb|LED|Lights|GlassShell|DeckRailings|Handrail|Marquee|CenterStar|TopHat|TopAntler|TopCane|TopCrown|MiniXmasTree|LoopRing|CavernCrystals|HelixCrystal|HelixCrown/i.test(child.name);
      child.castShadow = !heavyNoShadow;
      child.receiveShadow = !child.name.includes('GlassShell');
      if (child.name.includes('GlassShell')) {
        child.renderOrder = 4;
      }
    } else if (role === 'moose') {
      child.castShadow = false;
      child.receiveShadow = false;
    } else if (role === 'island') {
      const noTreeOrnamentShadow = /Baubles|Ornaments|FairyLights|PolarStar|Island_Snow|Pond|Path_Stone|AuroraCrystals|Hedge/i.test(child.name);
      child.castShadow = !noTreeOrnamentShadow;
      child.receiveShadow = true;
      if (child.name.includes('Campfire_GlowingFlame')) {
        campfireFlameMesh = child;
        // 彻底隐藏 GLB 原始单色低模大黄三角圆锥，交由 CozyStory 4 片交叉 GPU 体积流焰与呼吸红炭床原位接管！
        child.visible = false;
      }
    } else {
      child.castShadow = true;
      child.receiveShadow = true;
    }

    const mats = Array.isArray(child.material) ? child.material : [child.material];
    for (const mat of mats) {
      applyPBRDetailToMaterial(mat, child);
    }
    if (yieldSlice && (i & 3) === 3) {
      await yieldSlice();
    }
  }
}

function cloneMaterialForInstancedWave(srcMat) {
  if (!srcMat) return srcMat;
  const instMat = srcMat.clone();
  instMat.userData = {};
  applyPBRDetailToMaterial(instMat, null);
  injectInstancedWaveReveal(instMat, uWorldRevealRadius, auroraUniforms.uTime);
  return instMat;
}

function buildDistantGiantForest(unitGLTF) {
  const parts = [];
  unitGLTF.scene.traverse((c) => {
    if (c.isMesh) {
      ensureMeshWorldUV(c, 0.45);
      applyPBRDetailToMaterial(c.material, c);
      parts.push({ geo: c.geometry, mat: cloneMaterialForInstancedWave(c.material) });
    }
  });
  if (parts.length === 0) return;

  const COUNT = 620;
  const instMeshes = parts.map((p) => {
    const im = new THREE.InstancedMesh(p.geo, p.mat, COUNT);
    im.castShadow = false;
    im.receiveShadow = true;
    scene.add(im);
    distantForestIMs.push(im);
    return im;
  });

  const dummy = new THREE.Object3D();
  for (let i = 0; i < COUNT; i++) {
    const t = i / COUNT;
    const angle = i * 2.3999632 + Math.sin(i * 12.7) * 0.08;
    const radius = 128.0 + Math.pow(t, 0.86) * 108.0 + Math.cos(i * 31.3) * 3.5;
    const x = radius * Math.cos(angle);
    const z = radius * Math.sin(angle);
    const y = evalBlenderTerrainHeight(x, -z) - 0.35;

    const scaleH = 0.98 + ((i * 37) % 100) / 120.0;
    const scaleW = scaleH * (0.88 + ((i * 19) % 30) / 120.0);

    dummy.position.set(x, y, z);
    dummy.rotation.set(0, (i * 1.73) % (Math.PI * 2), 0);
    dummy.scale.set(scaleW, scaleH, scaleW);
    dummy.updateMatrix();

    for (const im of instMeshes) {
      im.setMatrixAt(i, dummy.matrix);
    }
  }
  for (const im of instMeshes) {
    im.instanceMatrix.needsUpdate = true;
  }
}

// O(1) 纯解析数学地面高度计算（与 Blender v12.0 地形生成公式 100% 吻合，含西北 38m 镜面大冰湖与湖心星晶岛！）
function sampleGroundHeight(x, z, fallbackY = 0.45, updatePondFlag = false) {
  const dp = Math.hypot(x - -56.0, z - -28.0);
  // 环形镜面冰面：外径 18.2m，中心 3.2m 为隆起的湖心星晶方尖碑岛！
  if (dp > 3.2 && dp < 18.2) {
    if (updatePondFlag) playerState.onSkatingPond = true;
    return 0.12;
  }
  if (updatePondFlag) playerState.onSkatingPond = false;
  const h = evalBlenderTerrainHeight(x, -z);
  return Number.isFinite(h) ? Math.max(0.08, h) : fallbackY;
}

// ============================================================================
// 4. 加载全部 V4 奇幻乐园、高耸礼物山、烟花台与默认圣诞节盛装主角资产
// ============================================================================
const hudAvatarCanvas = document.getElementById('hud-avatar-canvas');

const ASSET_VER = '?v=38.1';
const convoyHitMetaMap = new Map();

function batchIslandForestToInstancedMeshes(root) {
  if (!root) return [];
  const buckets = new Map();
  const toRemove = [];
  for (const ch of root.children) {
    const nm = ch.name || '';
    let kind = null;
    if (nm.startsWith('ForestTree_Foliage_')) kind = 'foliage';
    else if (nm.startsWith('ForestTree_Snow_')) kind = 'snow';
    else if (nm.startsWith('ForestTree_Trunk_')) kind = 'trunk';
    if (!kind || !ch.isMesh || !ch.geometry) continue;
    ch.updateMatrix();
    let b = buckets.get(kind);
    if (!b) {
      b = { geo: ch.geometry, mat: ch.material, castShadow: ch.castShadow, matrices: [] };
      buckets.set(kind, b);
    }
    b.matrices.push(ch.matrix.clone());
    toRemove.push(ch);
  }
  for (const node of toRemove) {
    node.removeFromParent();
  }
  const created = [];
  for (const [kind, b] of buckets.entries()) {
    if (b.matrices.length === 0) continue;
    const im = new THREE.InstancedMesh(b.geo, cloneMaterialForInstancedWave(b.mat), b.matrices.length);
    im.name = `IslandForest_Batched_${kind}`;
    im.castShadow = b.castShadow;
    im.receiveShadow = true;
    for (let i = 0; i < b.matrices.length; i++) {
      im.setMatrixAt(i, b.matrices[i]);
    }
    im.instanceMatrix.needsUpdate = true;
    im.computeBoundingSphere();
    scene.add(im);
    islandForestIMs.push(im);
    created.push(im);
  }
  return created;
}

function buildInstancedNordicCottages(cottageTpl, placements, glowTex) {
  if (!cottageTpl || !placements || placements.length === 0) return [];
  cottageTpl.updateMatrixWorld(true);
  const rootInv = new THREE.Matrix4().copy(cottageTpl.matrixWorld).invert();
  const parts = [];
  cottageTpl.traverse((m) => {
    if (m.isMesh && m.geometry && m.material) {
      const relMat = new THREE.Matrix4().multiplyMatrices(rootInv, m.matrixWorld);
      parts.push({
        name: m.name || 'part',
        geo: m.geometry,
        mat: m.material,
        relMat,
        castShadow: m.castShadow,
        receiveShadow: m.receiveShadow,
      });
    }
  });
  if (parts.length === 0) return [];

  const count = placements.length;
  const placeMats = [];
  const dummy = new THREE.Object3D();
  for (const cp of placements) {
    const gy = evalBlenderTerrainHeight(cp.x, -cp.z);
    dummy.position.set(cp.x, gy - 0.04, cp.z);
    dummy.rotation.set(0, cp.yaw, 0);
    dummy.scale.setScalar(cp.scale);
    dummy.updateMatrix();
    placeMats.push(dummy.matrix.clone());
  }

  const created = [];
  for (const p of parts) {
    // 将子部件相对变换烘焙进共享模板几何体，使每栋雪屋的所有部件统一以地面中心 placeMats[i] 为原点同步由星尘破雪生长！
    const bakedGeo = p.geo.clone();
    bakedGeo.applyMatrix4(p.relMat);
    const im = new THREE.InstancedMesh(bakedGeo, cloneMaterialForInstancedWave(p.mat), count);
    im.name = `NordicCottage_Batched_${p.name}`;
    im.castShadow = p.castShadow;
    im.receiveShadow = p.receiveShadow;
    for (let i = 0; i < count; i++) {
      im.setMatrixAt(i, placeMats[i]);
    }
    im.instanceMatrix.needsUpdate = true;
    im.computeBoundingSphere();
    scene.add(im);
    cottageIMs.push(im);
    created.push(im);
  }

  const cotGlowGeo = new THREE.PlaneGeometry(6.8, 6.8);
  cotGlowGeo.rotateX(-Math.PI / 2);
  cotGlowGeo.translate(0, 0.09, 1.8);
  const cotGlowMat = new THREE.MeshBasicMaterial({
    map: glowTex,
    transparent: true,
    opacity: 0.42,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  injectInstancedWaveReveal(cotGlowMat, uWorldRevealRadius, auroraUniforms.uTime);
  const glowIM = new THREE.InstancedMesh(cotGlowGeo, cotGlowMat, count);
  glowIM.name = 'NordicCottage_Batched_WarmPools';
  for (let i = 0; i < count; i++) {
    glowIM.setMatrixAt(i, placeMats[i]);
  }
  glowIM.instanceMatrix.needsUpdate = true;
  glowIM.computeBoundingSphere();
  scene.add(glowIM);
  cottageWarmGlowIM = glowIM;
  created.push(glowIM);
  return created;
}

const waitFrameBounded = (maxWaitMs = 45) =>
  new Promise((resolve) => {
    let settled = false;
    const done = () => {
      if (!settled) {
        settled = true;
        resolve();
      }
    };
    requestAnimationFrame(done);
    setTimeout(done, maxWaitMs);
  });
const yieldMacro = () => new Promise((resolve) => setTimeout(resolve, 0));
const sleepMs = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// 离屏 16x16 同格式 (HalfFloat + 4x MSAA) 极速 GPU 预热缓冲：
// 在后台流式加载期间按微切片真实触发 VBO/IBO/VAO/纹理/骨骼贴图上传与 D3D11 图形管线状态 (PSO) 绑定，彻底根除点击「展开场景」瞬间的首次绘制卡顿！
const _gpuWarmupTarget = new THREE.WebGLRenderTarget(16, 16, {
  type: THREE.HalfFloatType,
  samples: IS_MOBILE || _isSoftwareWebGL ? 0 : 4,
});
const _gpuWarmupCam = new THREE.PerspectiveCamera(162, 1, 0.5, 1200);
_gpuWarmupCam.position.set(0, 185, 0.01);
_gpuWarmupCam.lookAt(0, 0, 0);
_gpuWarmupCam.updateMatrixWorld(true);
_gpuWarmupCam.updateProjectionMatrix();

let _worldShadowPrebaked = false;

function warmupNodesOnGPU(nodes, opts = {}) {
  if (!nodes || nodes.length === 0) return;
  const savedVis = new Map();
  const setTempVis = (obj, vis) => {
    if (!obj) return;
    if (!savedVis.has(obj)) savedVis.set(obj, obj.visible);
    obj.visible = vis;
  };
  // 离屏预热园区新网格时临时隐去高顶点圣诞树与万粒创世特效，使每次 16x16 切片仅绘制当前 4 个新网格（耗时 < 0.35ms）！
  if (!opts.keepHeroTree && treeMagic && treeMagic.treeSpinGroup) {
    setTempVis(treeMagic.treeSpinGroup, false);
  }
  if (!opts.isGenesisUnfoldFx && !opts.keepGenesisFx && genesisDirector && genesisDirector.fxGroup) {
    setTempVis(genesisDirector.fxGroup, false);
  }

  const forceVisibleChain = (obj) => {
    let cur = obj;
    while (cur) {
      setTempVis(cur, true);
      if (cur === scene) break;
      cur = cur.parent;
    }
  };
  let anyTarget = false;
  for (const n of nodes) {
    if (!n) continue;
    anyTarget = true;
    forceVisibleChain(n);
    n.updateMatrixWorld(true);
  }
  if (!anyTarget) {
    for (const [obj, vis] of savedVis.entries()) obj.visible = vis;
    return;
  }

  const prevTarget = renderer.getRenderTarget();
  const prevShadowNeeds = renderer.shadowMap.needsUpdate;
  const prevReveal = uWorldRevealRadius.value;
  const prevUnfoldProg = genesisDirector ? genesisDirector.uUnfoldProg.value : 0;
  const prevWaveRad = genesisDirector ? genesisDirector.uWaveRadius.value : 0;

  uWorldRevealRadius.value = 9999.0;
  renderer.shadowMap.needsUpdate = false;
  if (opts.isGenesisUnfoldFx && genesisDirector) {
    genesisDirector.uUnfoldProg.value = 0.35;
    genesisDirector.uWaveRadius.value = 45.0;
  }

  try {
    renderer.setRenderTarget(_gpuWarmupTarget);
    renderer.clear();
    renderer.render(scene, _gpuWarmupCam);
  } catch (e) {
    console.warn('GPU 缓冲预热提示:', e);
  } finally {
    renderer.setRenderTarget(prevTarget);
    renderer.shadowMap.needsUpdate = prevShadowNeeds;
    uWorldRevealRadius.value = prevReveal;
    if (opts.isGenesisUnfoldFx && genesisDirector) {
      genesisDirector.uUnfoldProg.value = prevUnfoldProg;
      genesisDirector.uWaveRadius.value = prevWaveRad;
    }
    for (const [obj, vis] of savedVis.entries()) {
      obj.visible = vis;
    }
  }
}

function isParkStreamUrgentUnfold() {
  return (
    !genesisDirector ||
    !genesisDirector.active ||
    genesisDirector.phase === 'world_unfold' ||
    Boolean(genesisDirector._unfoldPending)
  );
}

async function waitQuietForParkStream() {
  while (
    !isParkStreamUrgentUnfold() &&
    treeMagic &&
    (treeMagic.isBlessingActivelyAnimating() ||
      treeMagic.isScatterTransitioning() ||
      treeMagic.isHandActivelyControlling())
  ) {
    await sleepMs(85);
  }
}

async function warmupNodesSlicedAsync(nodes, batchSize = 4) {
  if (!nodes || nodes.length === 0) return;
  const valid = nodes.filter(Boolean);
  for (let i = 0; i < valid.length; i += batchSize) {
    await waitQuietForParkStream();
    warmupNodesOnGPU(valid.slice(i, i + batchSize));
    await waitFrameBounded(32);
  }
}

function prebakeWorldShadowMapOnce() {
  if (_worldShadowPrebaked || !parkStreamReady || !genesisDirector) return;
  _worldShadowPrebaked = true;

  const savedStates = [];
  for (const it of genesisDirector.worldItems) {
    if (!it || !it.obj) continue;
    savedStates.push({
      obj: it.obj,
      vis: it.obj.visible,
      y: it.obj.position.y,
      sx: it.obj.scale.x,
      sy: it.obj.scale.y,
      sz: it.obj.scale.z,
    });
    it.obj.visible = true;
    it.obj.position.y = it.baseY;
    it.obj.scale.copy(it.baseScale);
  }

  const prevTarget = renderer.getRenderTarget();
  const prevReveal = uWorldRevealRadius.value;
  const prevKeyInt = keyDirLight.intensity;

  uWorldRevealRadius.value = 9999.0;
  keyDirLight.intensity = 1.32;
  keyDirLight.target.position.set(0.0, 0.0, 8.0);
  keyDirLight.position.copy(keyDirLight.target.position).add(KEY_LIGHT_OFFSET);
  keyDirLight.target.updateMatrixWorld(true);
  keyDirLight.updateMatrixWorld(true);
  scene.updateMatrixWorld(true);
  renderer.shadowMap.needsUpdate = true;

  try {
    renderer.setRenderTarget(_gpuWarmupTarget);
    renderer.clear();
    renderer.render(scene, _gpuWarmupCam);
  } catch (e) {
    console.warn('全园阴影预烘焙提示:', e);
  } finally {
    renderer.setRenderTarget(prevTarget);
    uWorldRevealRadius.value = prevReveal;
    keyDirLight.intensity = prevKeyInt;
    for (const st of savedStates) {
      st.obj.visible = st.vis;
      st.obj.position.y = st.y;
      st.obj.scale.set(st.sx, st.sy, st.sz);
    }
  }
}

async function compileChunkAsync(target) {
  if (!target) return;
  await waitQuietForParkStream();
  try {
    target.updateMatrixWorld(true);
    if (typeof renderer.compileAsync === 'function') {
      await renderer.compileAsync(target, camera, scene);
    } else {
      renderer.compile(target, camera, scene);
    }
  } catch (e) {
    console.warn('异步着色器预编译提示:', e);
  }
}

let parkStreamReady = false;
let parkStreamPromise = null;
async function ensureParkStreamReady() {
  if (parkStreamReady) return;
  if (parkStreamPromise) {
    await parkStreamPromise;
  }
}

const _bsCenter = new THREE.Vector3();
function measureNodeWorldMetrics(node) {
  let sumX = 0;
  let sumZ = 0;
  let count = 0;
  let maxSpan = 0;
  node.traverse((m) => {
    if (m.isMesh && m.geometry) {
      if (!m.geometry.boundingSphere) m.geometry.computeBoundingSphere();
      const bs = m.geometry.boundingSphere;
      if (bs) {
        _bsCenter.copy(bs.center).applyMatrix4(m.matrixWorld);
        sumX += _bsCenter.x;
        sumZ += _bsCenter.z;
        count++;
        maxSpan = Math.max(maxSpan, bs.radius);
      }
    }
  });
  if (count === 0) {
    node.getWorldPosition(_bsCenter);
    return { r: Math.hypot(_bsCenter.x, _bsCenter.z), span: 1.0 };
  }
  return { r: Math.hypot(sumX / count, sumZ / count), span: maxSpan };
}

async function loadAllModels() {
  try {
    const cacheBust = ASSET_VER;
    loadingText.textContent = '正在唤醒星核圣诞树...';
    await waitFrameBounded(32);

    // ========================================================================
    // Stage A：瞬时秒开「星核创世聚树」与圣诞树星河相册（0 个外部大体积 GLB 阻塞！）
    // ========================================================================
    treeMagic = new ChristmasTreeMagicSystem({
      scene,
      camera,
      renderer,
      islandRoot: null,
      wonderlandFX,
      auraPoints,
      sampleGroundHeight: (x, z) => sampleGroundHeight(x, z, 0.45, false),
      obstacleCircles,
      getAudioContext: getSharedAudioContext,
      isMuted: () => false,
      canMascotInteract: () => activeRideMode === 'none' && !freeLookLocked,
      onOrbitDelta: (deltaYaw) => {
        if (activeCamMode === 'player' && activeRideMode === 'none') {
          playerCam.targetYaw += deltaYaw;
        } else if (controls.enabled) {
          const off = camera.position.clone().sub(controls.target);
          off.applyAxisAngle(_WORLD_UP, deltaYaw);
          camera.position.copy(controls.target).add(off);
          controls.update();
        }
      },
      onScatterBlend: (e) => {
        const inGenesis = Boolean(genesisDirector && genesisDirector.active);
        if (!inGenesis) {
          keyDirLight.intensity = 1.32 * (1.0 - 0.40 * e);
          hemiLight.intensity = 0.40 * (1.0 - 0.34 * e);
        }
        treeWarmCoreLight.intensity = 9.6 * (1.0 - 0.22 * e);
        bloomPass.strength = 0.48 - 0.06 * e;
        if (auraMat && auraMat.uniforms && auraMat.uniforms.uOpacity) {
          auraMat.uniforms.uOpacity.value = 0.48 * (1.0 - e);
        }
        if (!inGenesis && activeCamMode === 'tree' && activeRideMode === 'none') {
          desiredCamPos.set(0.0, 5.25 + 1.4 * e, 24.8 + 4.2 * e);
          desiredCamTarget.set(0.0, 8.95 - 0.6 * e, 0.0);
          camTransitionAlpha = Math.max(camTransitionAlpha, 0.45);
        }
      },
      onToast: showWishToast,
      assetVer: ASSET_VER,
    });
    window.__treeMagic = treeMagic;
    await treeMagic.init();

    // 构建「星核创世聚树 -> 常驻静默手势看照片 -> 万粒星河粒子向外展开全园」三幕导演系统
    genesisDirector = new CosmicGenesisDirector({
      scene,
      camera,
      controls,
      treeMagic,
      auroraUniforms,
      musicBox,
      fireworkManager,
      uWorldRevealRadius,
      onToast: showWishToast,
      getAudioContext: getSharedAudioContext,
      isMobile: IS_MOBILE,
      onEnterPhotoStage: () => {},
      onBeforeUnfold: async () => {
        await ensureParkStreamReady();
        if (!_worldShadowPrebaked) {
          prebakeWorldShadowMapOnce();
        }
        await waitFrameBounded(32);
        clock.getDelta();
        _fpsAccFrames = 0;
        _fpsLastSampleMs = performance.now();
        window.__unfoldTelemetry = {
          active: true,
          frames: 0,
          maxMs: 0,
          sumMs: 0,
          msList: [],
          radiiSamples: [],
        };
      },
      onComplete: () => {
        _unfoldFinishedAtMs = performance.now();
        if (!_worldShadowPrebaked) {
          renderer.shadowMap.needsUpdate = true;
        }
        if (cozyStory) {
          cozyStory.onWorldUnfoldFinished();
        }
        if (window.__unfoldTelemetry) {
          const t = window.__unfoldTelemetry;
          t.active = false;
          const sorted = [...t.msList].sort((a, b) => a - b);
          t.avgMs = sorted.length ? Number((t.sumMs / sorted.length).toFixed(2)) : 0;
          t.p95Ms = sorted.length ? Number(sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))].toFixed(2)) : 0;
          t.p99Ms = sorted.length ? Number(sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.99))].toFixed(2)) : 0;
          t.maxMs = Number(t.maxMs.toFixed(2));
        }
      },
    });

    const startY = sampleGroundHeight(playerGroup.position.x, playerGroup.position.z, 0.45, true);
    playerGroup.position.y = startY;

    // 预设主角初始跟拍机位，作为创世终幕无缝落位目标
    {
      const endDist = playerCam.targetDistance;
      const endHoriz = endDist * Math.cos(playerCam.targetPitch);
      const endCam = new THREE.Vector3(
        playerGroup.position.x + endHoriz * Math.sin(playerCam.targetYaw),
        Math.max(1.2, playerGroup.position.y + 1.3 + endDist * Math.sin(playerCam.targetPitch)),
        playerGroup.position.z + endHoriz * Math.cos(playerCam.targetYaw)
      );
      const lookLift = playerCam.targetPitch < 0 ? -playerCam.targetPitch * 3.8 : 0.0;
      const endLook = new THREE.Vector3(
        playerGroup.position.x,
        playerGroup.position.y + 1.3 + lookLift,
        playerGroup.position.z
      );
      genesisDirector.setFinalCameraPose(endCam, endLook);
    }

    const regWorld = (obj, r, opts) => genesisDirector.registerWorldNode(obj, r, opts);
    if (treeMagic.mascotGroup) regWorld(treeMagic.mascotGroup, 11.8, { liftY: 0.65, scalePop: false });
    regWorld(playerGroup, 18.5, { liftY: 0.65 });
    regWorld(convoySleighAnchor, 68.0, { liftY: 0.0, scalePop: false });
    regWorld(reinLineLeft, 68.0, { liftY: 0.0, scalePop: false });
    regWorld(reinLineRight, 68.0, { liftY: 0.0, scalePop: false });
    regWorld(snowPoints, 95.0, { liftY: 0.0, scalePop: false });

    genesisDirector.setEnvironmentHooks({
      onProgress: (treeGrow, worldLightReveal) => {
        keyDirLight.intensity = 1.32 * worldLightReveal;
        hemiLight.intensity = 0.06 + 0.34 * worldLightReveal;
        rimDirLight.intensity = 0.08 + 0.44 * worldLightReveal;
        treeWarmCoreLight.intensity = 9.6 * (0.25 + 0.75 * treeGrow);
        campfireLight.intensity = 8.2 * worldLightReveal;
        sleighLight.intensity = 7.2 * worldLightReveal;
        carouselCanopyWarm.intensity = 13.5 * worldLightReveal;
      },
    });
    genesisDirector.buildLandmarkFountainParticles();
    window.__genesisDirector = genesisDirector;

    // 幕后全量 GPU 预热：在揭开加载遮罩前，把开场 7 层松针圣诞树、9 张 768px 拍立得贴图、树巅星云水晶球冠与星核创世粒子全部真实绘制进 4x MSAA HalfFloat 管线！
    // 彻底消除 t=0.65s 星盘爆燃、t=3.55s 圣树升起、t=7.35s 顶星点亮三个时刻的首次 VBO/贴图上传与 PSO 绑定顿挫！
    if (treeMagic && typeof treeMagic.prewarmShaders === 'function') {
      treeMagic.prewarmShaders(renderer, camera);
    }
    genesisDirector.prewarmShaders(renderer, camera);
    await compileChunkAsync(scene);

    genesisDirector.fxGroup.visible = true;
    if (genesisDirector.seedBurstSprite) {
      genesisDirector.seedBurstSprite.visible = true;
      genesisDirector.seedBurstSprite.material.opacity = 0.25;
    }
    if (genesisDirector.cosmicShockPlane) genesisDirector.cosmicShockPlane.visible = true;
    if (genesisDirector.genesisStreamPts) genesisDirector.genesisStreamPts.visible = true;
    genesisDirector.uIntroTime.value = 2.0;
    if (treeMagic) {
      // 关键预热：同时激活 7 层圣树实体与半散开星河/拍立得光晕 (SC.e = 0.45)，让散开圣树与礼花/拖尾的 VBO 和 4x MSAA PSO 在幕后一次性驻留显存！
      treeMagic.setIntroGrowProgress(1.0, 1.0);
      treeMagic.SC.target = 0.45;
      treeMagic.SC.e = 0.45;
      treeMagic._introDirty = true;
      treeMagic.update(0.016, 0.5);
    }
    fireworkManager.beginWarmupDraw();
    trailSizes[0] = 0;
    trailGeo.setDrawRange(0, 1);
    camera.position.set(0, 5.2, 22.0);
    camera.lookAt(0, 6.5, 0);
    renderer.shadowMap.needsUpdate = true;
    composer.render();
    renderer.shadowMap.needsUpdate = false;
    fireworkManager.endWarmupDraw();
    trailGeo.setDrawRange(0, 0);
    if (treeMagic) {
      treeMagic.SC.target = 0;
      treeMagic.SC.e = 0;
      treeMagic.SC.last = -1;
      treeMagic._introDirty = true;
    }

    warmupNodesOnGPU(
      [genesisDirector.unfoldRingMesh, genesisDirector.unfoldWavePts, genesisDirector.landmarkFountainPts],
      { isGenesisUnfoldFx: true }
    );

    // 恢复 t = 0.000s 丝绒深空初始态并渲染首帧，保证揭幕瞬间 100% 零跳变满帧起播！
    genesisDirector.start();
    if (treeMagic) {
      treeMagic.update(0.001, 0.0);
    }
    composer.render();
    await waitFrameBounded(32);

    genesisDirector._genesisStartMs = performance.now();
    genesisDirector.elapsed = 0;
    window.__introTelemetry = {
      active: true,
      frames: 0,
      maxMs: 0,
      sumMs: 0,
      msList: [],
    };

    loadingScreen.classList.add('hidden');
    _loadingFinishedAt = performance.now();
    _fpsAccFrames = 0;
    _fpsLastSampleMs = _loadingFinishedAt;
    if (hudFpsPill) hudFpsPill.textContent = '120 FPS';
    clock.getDelta();

    // 开场动画期间仅利用浏览器后台 IO 线程静默预取二进制缓冲（0 主线程解析、0 GPU 抢占），待开场动画结束后再分片解析预热！
    parkStreamPromise = streamParkInBackground(cacheBust);
  } catch (err) {
    console.error('开场初始化异常:', err);
    loadingText.textContent = '资源加载失败，请按 Ctrl+F5 刷新重试。';
  }
}

function fetchGlbBufferSilent(url) {
  return fetch(url).then((resp) => {
    if (!resp.ok) throw new Error(`HTTP ${resp.status} for ${url}`);
    return resp.arrayBuffer();
  });
}

async function parseGlbBufferAsync(bufPromise, optional = false) {
  try {
    const buf = await bufPromise;
    if (!buf) return null;
    return await new Promise((resolve, reject) => {
      gltfLoader.parse(buf, './assets/', resolve, reject);
    });
  } catch (e) {
    if (optional) {
      console.warn('可选资产解析提示:', e);
      return null;
    }
    throw e;
  }
}

async function streamParkInBackground(cacheBust) {
  try {
    // 1) 立即在浏览器后台网络 IO 线程并发预取全部 JSON 与 GLB 原始 ArrayBuffer（不触发任何主线程 GLTFLoader.parse 或贴图解码！）
    const colFetchP = fetch(`./assets/map_colliders.json${cacheBust}`).catch(() => null);
    const parkCfgFetchP = fetch(`./assets/park_rides.json${cacheBust}`).catch(() => null);
    const islandBufP = fetchGlbBufferSilent(`./assets/island_scene.glb${cacheBust}`);
    const villageBufP = fetchGlbBufferSilent(`./assets/felted_village_pack.glb${cacheBust}`);
    const parkBufP = fetchGlbBufferSilent(`./assets/amusement_park.glb${cacheBust}`);
    const horseBufP = fetchGlbBufferSilent(`./assets/carousel_horse.glb${cacheBust}`).catch(() => null);
    const pineBufP = fetchGlbBufferSilent(`./assets/tall_pine_unit.glb${cacheBust}`);
    const convoyBufP = fetchGlbBufferSilent(`./assets/felted_santa_convoy.glb${cacheBust}`);
    const playerBufP = fetchGlbBufferSilent(`./assets/player_hero.glb${cacheBust}`);

    // 关键性能优化：在 8.85s「星核创世聚树」开场动画播放期间，主线程与 GPU 100% 独占服务开场粒子与运镜（0 网格构建、0 着色器编译、0 离屏预热）！
    // 进入静态赏照片阶段 (photo_stage) 后，自动礼让「圣诞快乐！」星光粒子落笔与玩家散开/合拢圣树过渡动画，确保所有可见动画 100% 满帧零抢占！
    const isUrgentUnfold = isParkStreamUrgentUnfold;
    const waitQuietAnimationWindow = waitQuietForParkStream;

    while (genesisDirector && genesisDirector.active && genesisDirector.phase === 'tree_genesis') {
      await sleepMs(85);
    }
    if (genesisDirector && genesisDirector.isPhotoStage() && !isUrgentUnfold()) {
      // 给刚进入 photo_stage 的祝福语落笔 + 摄像头/Worker 初始化留出充裕的 100% 独占窗口，彻底避免手势启动期与后台 GLB 撞车！
      await sleepMs(480);
      await waitQuietAnimationWindow();
    }

    let sliceStartMs = performance.now();
    const yieldBudget = async (budgetMs = 2.0) => {
      if (performance.now() - sliceStartMs >= budgetMs) {
        await yieldMacro();
        await waitQuietAnimationWindow();
        sliceStartMs = performance.now();
      }
    };

    const regWorld = (obj, r, opts) => {
      if (genesisDirector) {
        genesisDirector.registerWorldNode(obj, r, opts);
      }
    };
    const isHiddenBeforeUnfold = () =>
      Boolean(genesisDirector && genesisDirector.active && !genesisDirector.isUnfoldingWorld());

    // 2) 分帧构建氛围奇观系统 (小火车/巨型泡泡机/孔明灯/针织圆毯) + 趣味互动池
    await wonderlandFX.buildAllAsync(yieldMacro, isHiddenBeforeUnfold());
    if (wonderlandFX.treeRugMesh) regWorld(wonderlandFX.treeRugMesh, 4.5, { liftY: 0.08 });
    if (wonderlandFX.snowGlitterPts) regWorld(wonderlandFX.snowGlitterPts, 24.0, { liftY: 0.0, scalePop: false });
    if (wonderlandFX.trainTrackGroup) regWorld(wonderlandFX.trainTrackGroup, 10.4, { liftY: 0.35 });
    for (const tc of wonderlandFX.trainCars) regWorld(tc.obj, 10.4, { liftY: 0.55 });
    if (wonderlandFX.steamIM) regWorld(wonderlandFX.steamIM, 11.5, { liftY: 0.0, scalePop: false });
    for (const bm of wonderlandFX.bubbleMachines) regWorld(bm.root, Math.hypot(bm.x, bm.z), { liftY: 1.1 });
    for (const ts of wonderlandFX.teleportSigns || []) {
      regWorld(ts.grp, Math.hypot(ts.grp.position.x, ts.grp.position.z), { liftY: 1.1 });
    }
    if (wonderlandFX.festoonGroup) regWorld(wonderlandFX.festoonGroup, 34.0, { liftY: 1.2, scalePop: false });
    if (wonderlandFX.lanternGroup) regWorld(wonderlandFX.lanternGroup, 55.0, { liftY: 0.0, scalePop: false });
    if (wonderlandFX.iceAuroraMesh) regWorld(wonderlandFX.iceAuroraMesh, 62.0, { liftY: 0.05 });

    for (const wNode of [
      wonderlandFX.treeRugMesh,
      wonderlandFX.trainTrackGroup,
      wonderlandFX.bubbleMachines[0]?.root,
      wonderlandFX.teleportSigns?.[0]?.grp,
      wonderlandFX.festoonGroup,
      wonderlandFX.lanternGroup,
      wonderlandFX.iceAuroraMesh,
      wonderlandFX.bubbleIM,
      wonderlandFX.footprintIM,
    ]) {
      if (wNode) await compileChunkAsync(wNode);
    }
    if (wonderlandFX.bubbleIM) wonderlandFX.bubbleIM.visible = true;
    if (wonderlandFX.footprintIM) wonderlandFX.footprintIM.visible = true;
    await warmupNodesSlicedAsync(
      [
        wonderlandFX.treeRugMesh,
        wonderlandFX.snowGlitterPts,
        wonderlandFX.trainTrackGroup,
        ...(wonderlandFX.trainCars || []).map((c) => c.obj),
        wonderlandFX.steamIM,
        ...(wonderlandFX.bubbleMachines || []).map((b) => b.root),
        ...(wonderlandFX.teleportSigns || []).map((t) => t.grp),
        wonderlandFX.festoonGroup,
        wonderlandFX.lanternGroup,
        wonderlandFX.iceAuroraMesh,
        wonderlandFX.bubbleIM,
        wonderlandFX.footprintIM,
      ],
      6
    );
    sliceStartMs = performance.now();

    await gameplay.buildAllAsync(yieldMacro, isHiddenBeforeUnfold());
    for (const sb of gameplay.skyBells) {
      regWorld(sb.grp, Math.hypot(sb.basePos.x, sb.basePos.z), { liftY: 0.9 });
    }
    for (const mg of gameplay.mysteryGifts) {
      regWorld(mg.grp, Math.hypot(mg.x, mg.z), { liftY: 0.75 });
    }
    for (const gNode of [
      gameplay.snowballIM,
      gameplay.sparkPoints,
      gameplay.iceRibbonIM,
      gameplay.wishShadeIM,
      gameplay.wishCoreIM,
      gameplay.skyBells[0]?.grp,
      gameplay.mysteryGifts[0]?.grp,
    ]) {
      if (gNode) await compileChunkAsync(gNode);
    }
    for (const poolObj of [
      gameplay.snowballIM,
      gameplay.sparkPoints,
      gameplay.iceRibbonIM,
      gameplay.wishShadeIM,
      gameplay.wishCoreIM,
    ]) {
      if (poolObj) poolObj.visible = true;
    }
    await warmupNodesSlicedAsync(
      [
        gameplay.snowballIM,
        gameplay.sparkPoints,
        gameplay.iceRibbonIM,
        gameplay.wishShadeIM,
        gameplay.wishCoreIM,
        ...(gameplay.skyBells || []).map((s) => s.grp),
        ...(gameplay.mysteryGifts || []).map((g) => g.grp),
      ],
      8
    );
    sliceStartMs = performance.now();

    if (cozyStory) {
      await cozyStory.buildAllAsync(yieldMacro, isHiddenBeforeUnfold());
      for (const wn of cozyStory.worldRegNodes) {
        regWorld(wn.obj, wn.r, { liftY: wn.liftY });
      }
      obstacleCircles.push(
        { x: cozyStory.cocoaTablePos.x, z: cozyStory.cocoaTablePos.z, r: 0.92 },
        { x: cozyStory.postboxPos.x, z: cozyStory.postboxPos.z, r: 0.62 },
        { x: cozyStory.prayerBellPos.x, z: cozyStory.prayerBellPos.z, r: 0.60 }
      );
      const storyWarmNodes = cozyStory.getWarmupNodes();
      for (const sn of storyWarmNodes) {
        await compileChunkAsync(sn);
      }
      await warmupNodesSlicedAsync(storyWarmNodes, 4);
      sliceStartMs = performance.now();
    }

    // 3) 解析碰撞体与过山车四元数 LUT 配置
    try {
      const [colResp, parkResp] = await Promise.all([colFetchP, parkCfgFetchP]);
      if (colResp && colResp.ok) {
        const colData = await colResp.json();
        obstacleCircles.length = 1; // 保留中心圣诞树碰撞圆 { x: 0, z: 0, r: 3.85 }
        if (colData.buildings) {
          for (const b of colData.buildings) {
            if (
              b.name &&
              (b.name.startsWith('GiftMountain_') ||
                b.name === 'CarouselBase' ||
                b.name === 'FerrisPlatform' ||
                b.name === 'CabinMain' ||
                b.name === 'CabinNorth' ||
                b.name === 'CabinWestLodge')
            ) {
              continue;
            }
            obstacleCircles.push({ x: b.x, z: b.z, r: b.r });
          }
        }
        if (colData.trees) {
          for (const t of colData.trees) {
            obstacleCircles.push({ x: t.x, z: t.z, r: t.r });
            occluderTrees.set(t.id, { x: t.x, z: t.z, r: t.r * 2.0, materials: [], currentOpacity: 1.0 });
          }
        }
      }
      if (parkResp && parkResp.ok) {
        const pData = await parkResp.json();
        if (pData.fireworkLaunchers) {
          for (const fw of pData.fireworkLaunchers) {
            fireworkLauncherList.push({
              id: fw.id,
              x: fw.x,
              y: fw.y,
              z: fw.z,
              vec: new THREE.Vector3(fw.x, fw.y, fw.z),
            });
          }
        }
        if (pData.coaster) {
          if (pData.coaster.totalLength) {
            parkRides.coasterLength = pData.coaster.totalLength;
          }
          if (pData.coaster.station) {
            parkRides.coasterStation.set(
              pData.coaster.station.x,
              pData.coaster.station.y,
              pData.coaster.station.z
            );
          }
          if (pData.coaster.boosterRings) {
            parkRides.coasterBoosterRings = pData.coaster.boosterRings.map(
              (r) => new THREE.Vector3(r[0], r[1], r[2])
            );
          }
          if (pData.coaster.tunnelExit) {
            const te = pData.coaster.tunnelExit;
            parkRides.coasterTunnelExit = new THREE.Vector3(te[0], te[1], te[2]);
          }
          if (pData.coaster.frames && pData.coaster.frames.length >= 16) {
            const frames = pData.coaster.frames;
            const N = frames.length;
            parkRides.coasterFrameCount = N;
            parkRides.coasterPosLUT = new Float32Array(N * 3);
            parkRides.coasterQuatLUT = new Array(N);
            parkRides.coasterZoneLUT = new Uint8Array(N);

            const vPrev = new THREE.Vector3();
            const vNext = new THREE.Vector3();
            const vFwd = new THREE.Vector3();
            const vUpRef = new THREE.Vector3();
            const vLeft = new THREE.Vector3();
            const vOrthoUp = new THREE.Vector3();
            const mBasis = new THREE.Matrix4();

            for (let i = 0; i < N; i++) {
              const f = frames[i];
              const fPrev = frames[(i - 1 + N) % N];
              const fNext = frames[(i + 1) % N];
              parkRides.coasterPosLUT[i * 3] = f[0];
              parkRides.coasterPosLUT[i * 3 + 1] = f[1];
              parkRides.coasterPosLUT[i * 3 + 2] = f[2];
              parkRides.coasterZoneLUT[i] = f[6] || 0;

              vPrev.set(fPrev[0], fPrev[1], fPrev[2]);
              vNext.set(fNext[0], fNext[1], fNext[2]);
              vFwd.subVectors(vNext, vPrev).normalize();
              vUpRef.set(f[3], f[4], f[5]).normalize();

              vLeft.crossVectors(vUpRef, vFwd);
              if (vLeft.lengthSq() < 1e-6) {
                vLeft.set(1, 0, 0);
              } else {
                vLeft.normalize();
              }
              vOrthoUp.crossVectors(vFwd, vLeft).normalize();
              mBasis.makeBasis(vLeft, vOrthoUp, vFwd);
              const q = new THREE.Quaternion().setFromRotationMatrix(mBasis);
              if (i > 0 && parkRides.coasterQuatLUT[i - 1].dot(q) < 0) {
                q.set(-q.x, -q.y, -q.z, -q.w);
              }
              parkRides.coasterQuatLUT[i] = q;
            }
          } else if (pData.coaster.controlPoints) {
            const cPts = pData.coaster.controlPoints.map((p) => new THREE.Vector3(p[0], p[1], p[2]));
            parkRides.coasterCurve = new THREE.CatmullRomCurve3(cPts, true, 'catmullrom', 0.5);
            parkRides.coasterLength = parkRides.coasterCurve.getLength();
          }
        }
        if (pData.ferrisWheel) {
          parkRides.ferrisEntry.set(pData.ferrisWheel.x, pData.ferrisWheel.y, pData.ferrisWheel.z);
        }
        if (pData.carousel) {
          parkRides.carouselEntry.set(pData.carousel.x, pData.carousel.y, pData.carousel.z);
        }
      }
    } catch (e) {
      console.warn('场景配置读取提示:', e);
    }
    fireworkManager.setLaunchSites(fireworkLauncherList);
    await yieldBudget();

    // 4) 逐个分片解析已预取的雪岛地形 ArrayBuffer (island_scene.glb)
    await waitQuietAnimationWindow();
    const islandGLTF = await parseGlbBufferAsync(islandBufP);
    await yieldMacro();
    sliceStartMs = performance.now();
    islandRoot = islandGLTF.scene;

    const oldSnowmanSpots = [];
    for (let i = 0; i < 10; i++) {
      const sm = islandRoot.getObjectByName(`PartySnowman_${i}`);
      if (sm) {
        oldSnowmanSpots.push({
          pos: sm.position.clone(),
          yaw: sm.rotation.y,
        });
        sm.removeFromParent();
      }
    }
    const deadIslandNodes = [];
    islandRoot.traverse((o) => {
      if (!o.name) return;
      const nm = o.name;
      if (
        nm === 'Tree_Top_PolarStar' ||
        nm === 'Cabin_Main_Group' ||
        nm === 'Cabin_North_Group' ||
        nm === 'Cabin_WestLodge_Group' ||
        (nm.startsWith('GrandTree_') &&
          nm !== 'GrandTree_NordicKnittedRug' &&
          !nm.startsWith('GrandTree_Gift'))
      ) {
        deadIslandNodes.push(o);
      }
    });
    for (const dn of deadIslandNodes) dn.removeFromParent();

    const stonePath = islandRoot.getObjectByName('Island_StonePathways');
    if (stonePath) stonePath.position.y -= 0.11;
    polarStar = null;

    await enhanceGLTFSceneAsync(islandRoot, 'island', yieldBudget);
    if (treeMagic) {
      treeMagic.bindIslandGifts(islandRoot);
    }
    // 将全岛 78 棵森林覆雪松树的 234 个零散 Mesh 归并为 3 个 GPU InstancedMesh，单次削减 231 个静态 Draw Call！
    const batchedForest = batchIslandForestToInstancedMeshes(islandRoot);
    for (const fim of batchedForest) {
      regWorld(fim, 18.0, { liftY: 0.0, scalePop: false });
    }
    islandRoot.updateMatrixWorld(true);
    scene.add(islandRoot);
    for (const ch of islandRoot.children) {
      if (!ch.visible) continue;
      const nm = ch.name || '';
      const { r: realR, span } = measureNodeWorldMetrics(ch);
      if (nm.startsWith('GrandTree_Gift')) {
        regWorld(ch, Math.max(4.0, realR), { liftY: 0.55 });
      } else if (/Island_Snow|Terrain|Ground|Path_Stone|MirrorIce/i.test(nm) || span > 70.0) {
        regWorld(ch, 1.5, { liftY: 0.0, scalePop: false });
      } else {
        regWorld(ch, Math.max(12.0, realR), { liftY: 1.4, scalePop: span < 18.0 });
      }
    }
    await compileChunkAsync(islandRoot);
    if (batchedForest[0]) await compileChunkAsync(batchedForest[0]);
    await warmupNodesSlicedAsync([...islandRoot.children, ...batchedForest], 8);
    sliceStartMs = performance.now();

    // 5) 逐个分片解析北欧红木雪屋、呆萌毛毡雪人与广场迎宾圣诞老人 (felted_village_pack.glb)
    await waitQuietAnimationWindow();
    const villageGLTF = await parseGlbBufferAsync(villageBufP);
    await yieldMacro();
    sliceStartMs = performance.now();
    await enhanceGLTFSceneAsync(villageGLTF.scene, 'village', yieldBudget);

    const cottageTpl = villageGLTF.scene.getObjectByName('FeltedNordicCottage_Root');
    const snowmanTpl = villageGLTF.scene.getObjectByName('FeltedSnowman_Root');
    const plazaSantaTpl = villageGLTF.scene.getObjectByName('PlazaSanta_Group');
    const invisibleHitMat = new THREE.MeshBasicMaterial({ visible: false });

    if (cottageTpl) {
      const cottagePlacements = [
        { x: -18.5, z: 6.5, yaw: 0.45, scale: 0.90 },
        { x: 18.5, z: 6.5, yaw: -0.45, scale: 0.90 },
        { x: 58.0, z: -12.5, yaw: -1.85, scale: 1.16 },
        { x: 64.5, z: -26.5, yaw: -2.35, scale: 1.14 },
        { x: 46.5, z: -34.0, yaw: -2.85, scale: 1.12 },
        { x: 35.5, z: -26.5, yaw: 2.65, scale: 1.06 },
        { x: -34.0, z: -42.5, yaw: 0.55, scale: 1.12 },
        { x: -30.5, z: 30.0, yaw: 2.35, scale: 1.10 },
      ];
      for (const cp of cottagePlacements) {
        obstacleCircles.push({ x: cp.x, z: cp.z, r: 3.35 * cp.scale });
      }
      // 将 8 座北欧红木雪屋 + 地面暖光贴花合批为 5 个 GPU InstancedMesh，配合实例级粒子晶化着色器逐栋破雪生长！
      const batchedCottages = buildInstancedNordicCottages(cottageTpl, cottagePlacements, wonderlandFX.glowTex);
      for (const cim of batchedCottages) {
        regWorld(cim, 16.5, { liftY: 0.0, scalePop: false });
        await compileChunkAsync(cim);
      }
      await warmupNodesSlicedAsync(batchedCottages, 5);
    }

    if (plazaSantaTpl) {
      const pSanta = SkeletonUtils.clone(plazaSantaTpl);
      pSanta.position.set(-1.65, 0.45, 12.6);
      pSanta.rotation.y = 0.22;
      pSanta.scale.setScalar(1.0);
      pSanta.traverse((o) => {
        if (o.isMesh || o.isSkinnedMesh) {
          o.frustumCulled = false;
        }
      });
      const santaHit = new THREE.Mesh(new THREE.BoxGeometry(1.4, 2.0, 1.4), invisibleHitMat);
      santaHit.position.set(0, 1.0, 0);
      pSanta.add(santaHit);
      clickableConvoyObjects.push(santaHit);
      scene.add(pSanta);
      regWorld(pSanta, Math.hypot(-1.65, 12.6), { liftY: 0.75 });
      const santaGreeterRef = {
        kind: 'santa',
        root: pSanta,
        baseY: 0.45,
        baseYaw: 0.22,
        armL: findNodeOrBone(pSanta, 'PlazaSanta_Arm_L'),
        armR: findNodeOrBone(pSanta, 'PlazaSanta_Arm_R'),
        foreArmR: findNodeOrBone(pSanta, 'PlazaSanta_ForeArm_R'),
        head: findNodeOrBone(pSanta, 'PlazaSanta_Head_Pivot'),
      };
      plazaGreeterRefs.push(santaGreeterRef);
      convoyHitMetaMap.set(santaHit, { kind: 'santa', ref: santaGreeterRef });
      obstacleCircles.push({ x: -1.65, z: 12.6, r: 0.92 });
      await compileChunkAsync(pSanta);
    }

    if (snowmanTpl) {
      const snowmanHitGeo = new THREE.CylinderGeometry(0.68, 0.74, 1.95, 10);
      const attachSnowmanHit = (smNode, smRecord) => {
        const smHit = new THREE.Mesh(snowmanHitGeo, invisibleHitMat);
        smHit.position.set(0, 0.96, 0);
        smNode.add(smHit);
        clickableConvoyObjects.push(smHit);
        convoyHitMetaMap.set(smHit, { kind: 'snowman', ref: smRecord });
      };

      const heroSnowman = snowmanTpl.clone(true);
      heroSnowman.position.set(1.65, 0.45, 12.6);
      heroSnowman.rotation.y = -0.22;
      heroSnowman.scale.setScalar(0.98);
      scene.add(heroSnowman);
      regWorld(heroSnowman, Math.hypot(1.65, 12.6), { liftY: 0.75 });
      const heroSmRec = {
        obj: heroSnowman,
        baseY: 0.45,
        baseYaw: -0.22,
        baseScale: 0.98,
        phase: 0.4,
        speed: 1.6,
      };
      partySnowmen.push(heroSmRec);
      attachSnowmanHit(heroSnowman, heroSmRec);
      obstacleCircles.push({ x: 1.65, z: 12.6, r: 0.95 });

      oldSnowmanSpots.forEach((sp, idx) => {
        const rCenter = Math.hypot(sp.pos.x, sp.pos.z);
        if (
          Math.hypot(sp.pos.x - -1.65, sp.pos.z - 12.6) < 6.5 ||
          Math.hypot(sp.pos.x - 1.65, sp.pos.z - 12.6) < 6.5 ||
          Math.abs(rCenter - 10.4) < 3.0
        ) {
          return;
        }
        const smClone = snowmanTpl.clone(true);
        const smScale = 0.92 + (idx % 3) * 0.06;
        smClone.position.copy(sp.pos);
        smClone.rotation.y = sp.yaw;
        smClone.scale.setScalar(smScale);
        scene.add(smClone);
        regWorld(smClone, rCenter, { liftY: 0.75 });
        const smRec = {
          obj: smClone,
          baseY: sp.pos.y,
          baseYaw: sp.yaw,
          baseScale: smScale,
          phase: idx * 1.15,
          speed: 1.35 + (idx % 3) * 0.22,
        };
        partySnowmen.push(smRec);
        attachSnowmanHit(smClone, smRec);
      });
      await compileChunkAsync(heroSnowman);
    }
    await yieldMacro();
    sliceStartMs = performance.now();

    // 6) 逐个分片解析三大游乐设施 (amusement_park.glb + carousel_horse.glb)
    await waitQuietAnimationWindow();
    const parkGLTF = await parseGlbBufferAsync(parkBufP);
    await yieldMacro();
    sliceStartMs = performance.now();
    parkRoot = parkGLTF.scene;
    await enhanceGLTFSceneAsync(parkRoot, 'park', yieldBudget);

    carouselCanopyWarm.position.set(parkRides.carouselEntry.x, 6.6, parkRides.carouselEntry.z);

    obstacleCircles.push({ x: parkRides.carouselEntry.x, z: parkRides.carouselEntry.z, r: 9.2 });
    obstacleCircles.push({ x: parkRides.ferrisEntry.x, z: parkRides.ferrisEntry.z, r: 8.2 });
    obstacleCircles.push({ x: parkRides.coasterStation.x, z: parkRides.coasterStation.z, r: 5.2 });
    obstacleCircles.push({ x: -68.0, z: -70.0, r: 2.6 });
    obstacleCircles.push({ x: -5.6, z: 16.5, r: 1.15 });
    obstacleCircles.push({ x: 5.6, z: 16.5, r: 1.15 });
    obstacleCircles.push({ x: -40.0, z: 24.0, r: 1.15 });
    obstacleCircles.push({ x: 39.0, z: 22.5, r: 1.15 });
    obstacleCircles.push({ x: 2.8, z: 19.8, r: 0.72 });
    obstacleCircles.push({ x: -14.2, z: 10.6, r: 0.72 });
    obstacleCircles.push({ x: 14.2, z: 10.6, r: 0.72 });
    obstacleCircles.push({ x: -13.6, z: -8.6, r: 0.72 });
    obstacleCircles.push({ x: 13.6, z: -8.6, r: 0.72 });

    parkRides.ferrisWheel = parkRoot.getObjectByName('FerrisWheel_Wheel');
    parkRides.ferrisCenterStar = parkRoot.getObjectByName('FerrisWheel_CenterStar');
    parkRides.ferrisSeat = parkRoot.getObjectByName('FerrisWheel_RideSeat');
    parkRides.ferrisMarqueeMats = [];
    for (const mqName of ['FerrisWheel_MarqueeGold', 'FerrisWheel_MarqueeRose', 'FerrisWheel_MarqueeCyan']) {
      const mqObj = parkRoot.getObjectByName(mqName);
      if (mqObj && mqObj.material) parkRides.ferrisMarqueeMats.push(mqObj.material);
    }
    parkRides.ferrisGlassMaterials = [];
    for (let ci = 0; ci < 16; ci++) {
      const cab = parkRoot.getObjectByName(`FerrisCabin_${ci}`);
      if (cab) {
        cab.traverse((ch) => {
          if (ch.isMesh && ch.name.includes('GlassShell') && ch.material) {
            if (!parkRides.ferrisSharedGlassMat) {
              parkRides.ferrisSharedGlassMat = ch.material;
              parkRides.ferrisInsideGlassMat = ch.material.clone();
              parkRides.ferrisInsideGlassMat.opacity = 0.06;
            }
            ch.material = parkRides.ferrisSharedGlassMat;
            cab.userData.glassMesh = ch;
          }
        });
        parkRides.ferrisCabins.push(cab);
      }
    }

    const ferrisRootNode = parkRoot.getObjectByName('FerrisWheel_Root');
    if (ferrisRootNode) {
      parkRides.ferrisLedScreen = installFerrisNailongLEDScreen(ferrisRootNode, parkRides.ferrisWheel, ASSET_VER);
      const fwProxy = new THREE.Mesh(new THREE.CylinderGeometry(20.2, 20.2, 5.2, 20), invisibleHitMat);
      fwProxy.rotation.x = Math.PI / 2;
      fwProxy.position.set(0, 23.2, 0);
      ferrisRootNode.add(fwProxy);
      rideHitMap.set(fwProxy, 'ferris');
      const fwBaseProxy = new THREE.Mesh(new THREE.BoxGeometry(20.5, 4.5, 9.0), invisibleHitMat);
      fwBaseProxy.position.set(0, 2.2, 0);
      ferrisRootNode.add(fwBaseProxy);
      rideHitMap.set(fwBaseProxy, 'ferris');
    }

    parkRides.carouselTurntable = parkRoot.getObjectByName('Carousel_Turntable');
    if (parkRides.ferrisWheel) {
      parkRides.ferrisWheel.traverse((o) => {
        if (o.isMesh) o.castShadow = false;
      });
    }
    if (parkRides.carouselTurntable) {
      parkRides.carouselTurntable.traverse((o) => {
        if (o.isMesh) o.castShadow = false;
      });
    }
    for (let mi = 0; mi < 10; mi++) {
      const mnt = parkRoot.getObjectByName(`CarouselMount_${mi}`);
      if (mnt) parkRides.carouselMounts.push({ obj: mnt, baseY: mnt.position.y, idx: mi });
    }
    const carouselRootNode = parkRoot.getObjectByName('Carousel_Root');
    if (carouselRootNode) {
      const crProxy = new THREE.Mesh(new THREE.CylinderGeometry(9.2, 9.4, 11.5, 18), invisibleHitMat);
      crProxy.position.set(0, 5.8, 0);
      carouselRootNode.add(crProxy);
      rideHitMap.set(crProxy, 'carousel');
    }

    const goldTackMat = new THREE.MeshStandardMaterial({
      color: 0xf4c452,
      emissive: 0x5c3608,
      emissiveIntensity: 0.22,
      metalness: 0.84,
      roughness: 0.18,
      envMapIntensity: 1.52,
    });
    const leatherStrapMat = new THREE.MeshStandardMaterial({ color: 0x4a2518, roughness: 0.56, envMapIntensity: 0.85 });
    const rosetteCoralMat = new THREE.MeshStandardMaterial({ color: 0xd9362b, roughness: 0.28, envMapIntensity: 1.15 });
    const rosetteLeafMat = new THREE.MeshStandardMaterial({ color: 0x246442, roughness: 0.34, envMapIntensity: 1.10 });
    const sharedSaddleClothMats = new Map();
    const getSaddleClothMat = (hex) => {
      let m = sharedSaddleClothMats.get(hex);
      if (!m) {
        m = new THREE.MeshStandardMaterial({ color: hex, roughness: 0.30, metalness: 0.08, envMapIntensity: 1.18 });
        sharedSaddleClothMats.set(hex, m);
      }
      return m;
    };

    // 按材质将原本每匹马 22 个独立鞍具小 Mesh 预烘焙合并为 4~5 个共享几何体模板，单次消除 280+ 个零散 Draw Call！
    const regaliaTemplateCache = new Map();
    const getMergedRegaliaTemplate = (backY, withStirrups) => {
      const cacheKey = `${backY.toFixed(4)}_${withStirrups ? 1 : 0}`;
      if (regaliaTemplateCache.has(cacheKey)) return regaliaTemplateCache.get(cacheKey);

      const bakePart = (geo, pos, rotX = 0, rotY = 0, rotZ = 0, sx = 1, sy = 1, sz = 1) => {
        const g = geo.index ? geo.toNonIndexed() : geo.clone();
        if (g.attributes.uv) g.deleteAttribute('uv');
        const m4 = new THREE.Matrix4();
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rotX, rotY, rotZ));
        m4.compose(pos, q, new THREE.Vector3(sx, sy, sz));
        g.applyMatrix4(m4);
        return g;
      };

      const clothParts = [
        bakePart(
          new THREE.CylinderGeometry(0.185, 0.202, 0.46, 16, 1, false, -Math.PI * 0.80, Math.PI * 1.60),
          new THREE.Vector3(0, backY - 0.14, -0.18),
          0,
          Math.PI / 2,
          Math.PI / 2,
          1.0,
          1.0,
          0.94
        ),
        bakePart(
          new THREE.CapsuleGeometry(0.145, 0.26, 6, 12),
          new THREE.Vector3(0, backY + 0.028, -0.18),
          Math.PI / 2,
          0,
          0,
          1.08,
          1.0,
          0.36
        ),
      ];

      const goldParts = [
        bakePart(
          new THREE.TorusGeometry(0.145, 0.028, 8, 16, Math.PI),
          new THREE.Vector3(0, backY + 0.055, -0.35),
          -0.35,
          0,
          0
        ),
        bakePart(new THREE.SphereGeometry(0.044, 8, 6), new THREE.Vector3(0, backY + 0.072, -0.02)),
      ];
      for (const side of [-1, 1]) {
        for (let fi = 0; fi < 5; fi++) {
          const zOff = -0.35 + fi * 0.085;
          goldParts.push(
            bakePart(
              new THREE.SphereGeometry(0.026, 8, 6),
              new THREE.Vector3(side * 0.198, backY - 0.22 + Math.abs(fi - 2) * 0.012, zOff)
            )
          );
        }
      }

      const leatherParts = [];
      if (withStirrups) {
        for (const side of [-1, 1]) {
          leatherParts.push(
            bakePart(
              new THREE.BoxGeometry(0.014, 0.44, 0.030),
              new THREE.Vector3(side * 0.198, backY - 0.22, -0.12),
              0,
              0,
              side * 0.04
            )
          );
          goldParts.push(
            bakePart(
              new THREE.TorusGeometry(0.052, 0.011, 6, 14, Math.PI * 1.15),
              new THREE.Vector3(side * 0.212, backY - 0.44, -0.12),
              0,
              Math.PI / 2,
              -Math.PI * 0.075
            ),
            bakePart(
              new THREE.BoxGeometry(0.075, 0.014, 0.095),
              new THREE.Vector3(side * 0.212, backY - 0.485, -0.12)
            )
          );
        }
      }

      const leafGeo = bakePart(
        new THREE.TorusGeometry(0.195, 0.022, 6, 18, Math.PI * 1.15),
        new THREE.Vector3(0, backY - 0.06, 0.14),
        Math.PI * 0.46,
        0,
        -Math.PI * 0.08
      );

      const coralParts = [];
      for (const ang of [-1.20, -0.60, 0.0, 0.60, 1.20]) {
        const rx = Math.sin(ang) * 0.198;
        const rz = 0.14 + Math.cos(ang) * 0.205;
        const ry = backY - 0.06 + Math.cos(ang) * 0.035;
        coralParts.push(
          bakePart(new THREE.SphereGeometry(0.038, 8, 6), new THREE.Vector3(rx, ry, rz), 0, 0, 0, 1.0, 0.85, 1.0)
        );
        goldParts.push(
          bakePart(new THREE.SphereGeometry(0.020, 6, 5), new THREE.Vector3(rx * 1.08, ry + 0.01, rz + 0.012))
        );
      }

      const tpl = {
        clothGeo: mergeGeometries(clothParts, false),
        goldGeo: mergeGeometries(goldParts, false),
        leatherGeo: leatherParts.length > 0 ? mergeGeometries(leatherParts, false) : null,
        leafGeo,
        coralGeo: mergeGeometries(coralParts, false),
      };
      regaliaTemplateCache.set(cacheKey, tpl);
      return tpl;
    };

    const buildBaroqueHorseRegalia = (clothHex, backY, withStirrups = true) => {
      const regalia = new THREE.Group();
      const tpl = getMergedRegaliaTemplate(backY, withStirrups);
      const clothMat = getSaddleClothMat(clothHex);

      const mCloth = new THREE.Mesh(tpl.clothGeo, clothMat);
      const mGold = new THREE.Mesh(tpl.goldGeo, goldTackMat);
      const mLeaf = new THREE.Mesh(tpl.leafGeo, rosetteLeafMat);
      const mCoral = new THREE.Mesh(tpl.coralGeo, rosetteCoralMat);
      mCloth.castShadow = false;
      mGold.castShadow = false;
      mLeaf.castShadow = false;
      mCoral.castShadow = false;
      regalia.add(mCloth, mGold, mLeaf, mCoral);
      if (tpl.leatherGeo) {
        const mLeather = new THREE.Mesh(tpl.leatherGeo, leatherStrapMat);
        mLeather.castShadow = false;
        regalia.add(mLeather);
      }
      return regalia;
    };

    const horseGLTF = await parseGlbBufferAsync(horseBufP, true);
    await yieldMacro();
    sliceStartMs = performance.now();
    if (horseGLTF) {
      const deadHorseIco = [];
      horseGLTF.scene.traverse((o) => {
        if (o.name && o.name.toLowerCase().includes('icosphere')) {
          deadHorseIco.push(o);
        }
      });
      for (const ico of deadHorseIco) ico.removeFromParent();

      const rawGallop = horseGLTF.animations.find((a) => a.name === 'Gallop') || horseGLTF.animations[0];
      const gallop = rawGallop.clone();
      gallop.tracks = gallop.tracks.filter((tr) => !/^(Body|Back|Torso)\./.test(tr.name));
      parkRides.carouselMixers = [];
      const coatHexList = [0xfaf4e8, 0xf7eee0, 0xfcf6ec, 0xf5ead8];
      const sharedCoatMats = coatHexList.map(
        (hex) =>
          new THREE.MeshStandardMaterial({
            color: hex,
            emissive: 0x241a10,
            emissiveIntensity: 0.08,
            roughness: 0.19,
            metalness: 0.06,
            envMapIntensity: 1.38,
          })
      );
      const sharedGoldManeMat = new THREE.MeshStandardMaterial({
        color: 0xf4c44e,
        emissive: 0x683c06,
        emissiveIntensity: 0.22,
        metalness: 0.82,
        roughness: 0.18,
        envMapIntensity: 1.56,
      });
      const sharedHorseTrimMat = new THREE.MeshStandardMaterial({
        color: 0xa42820,
        roughness: 0.26,
        metalness: 0.12,
        envMapIntensity: 1.22,
      });
      const saddleCols = [0xb8221e, 0x1b5e3c, 0xc43024, 0x1f5668, 0xb8221e, 0x9e5c14, 0x1b5e3c, 0xc43024, 0x1f5668, 0x9e5c14];

      let cachedOuterBackY = null;
      for (const m of parkRides.carouselMounts) {
        const rockPiv = new THREE.Group();
        m.obj.add(rockPiv);
        m.rockPiv = rockPiv;

        const horse = SkeletonUtils.clone(horseGLTF.scene);
        horse.scale.set(0.32, 0.50, 0.50);
        horse.position.set(0, -1.30, -0.07);
        const coatMat = sharedCoatMats[m.idx % sharedCoatMats.length];
        horse.traverse((o) => {
          if (!o.isMesh) return;
          o.castShadow = false;
          o.receiveShadow = true;
          o.frustumCulled = false;
          const n = o.material ? o.material.name : '';
          if (n === 'Main') {
            o.material = coatMat;
          } else if (n === 'Hair' || n === 'Hooves') {
            o.material = sharedGoldManeMat;
          } else {
            o.material = sharedHorseTrimMat;
          }
        });
        const mixer = new THREE.AnimationMixer(horse);
        const act = mixer.clipAction(gallop);
        act.timeScale = 0.88;
        act.play();
        mixer.setTime((((m.idx + 0.22) / 10) % 1.0) * gallop.duration);
        mixer.update(0.0001);
        parkRides.carouselMixers.push(mixer);
        rockPiv.add(horse);

        if (cachedOuterBackY === null) {
          m.obj.updateMatrixWorld(true);
          cachedOuterBackY = 0.12;
          const rc = new THREE.Raycaster(
            m.obj.localToWorld(new THREE.Vector3(0, 3, -0.25)),
            new THREE.Vector3(0, -1, 0),
            0,
            6
          );
          const meshes = [];
          horse.traverse((o) => o.isMesh && o.visible && meshes.push(o));
          const hit = rc.intersectObjects(meshes, false)[0];
          if (hit) cachedOuterBackY = m.obj.worldToLocal(hit.point.clone()).y;
        }
        m.backY = cachedOuterBackY;
        const reg = buildBaroqueHorseRegalia(saddleCols[m.idx % saddleCols.length], m.backY, true);
        reg.position.z = -0.07;
        rockPiv.add(reg);
      }

      if (parkRides.carouselTurntable) {
        for (let ii = 0; ii < 6; ii++) {
          const ia = (2 * Math.PI * (ii + 0.3)) / 6.0;
          const innerPiv = new THREE.Group();
          innerPiv.position.set(4.25 * Math.cos(ia), 1.58, -4.25 * Math.sin(ia));
          innerPiv.rotation.y = ia + Math.PI;
          parkRides.carouselTurntable.add(innerPiv);
          const innerRock = new THREE.Group();
          innerPiv.add(innerRock);

          const pony = SkeletonUtils.clone(horseGLTF.scene);
          pony.scale.set(0.31, 0.42, 0.42);
          pony.position.set(0, -1.08, 0);
          const ponyCoat = sharedCoatMats[ii % sharedCoatMats.length];
          pony.traverse((o) => {
            if (!o.isMesh) return;
            o.castShadow = false;
            const n = o.material ? o.material.name : '';
            if (n === 'Main') {
              o.material = ponyCoat;
            } else if (n === 'Hair' || n === 'Hooves') {
              o.material = sharedGoldManeMat;
            } else {
              o.material = sharedHorseTrimMat;
            }
          });
          const pMixer = new THREE.AnimationMixer(pony);
          const pAct = pMixer.clipAction(gallop);
          pAct.timeScale = 0.92;
          pAct.play();
          pMixer.setTime(((ii + 0.5) / 6) * gallop.duration);
          pMixer.update(0.0001);
          parkRides.carouselMixers.push(pMixer);
          innerRock.add(pony);
          const pReg = buildBaroqueHorseRegalia(ii % 2 === 0 ? 0x1b5e3c : 0xb8221e, 0.12, false);
          pReg.scale.setScalar(0.86);
          innerRock.add(pReg);
          parkRides.carouselMounts.push({ obj: innerPiv, rockPiv: innerRock, baseY: 1.58, idx: ii + 10 });
        }
      }
    }

    const mount0 = parkRides.carouselMounts.find((m) => m.idx === 0);
    if (mount0) {
      const seat = new THREE.Object3D();
      seat.name = 'Carousel_PlayerSeat';
      seat.position.set(0, (mount0.backY ?? 0.12) + 0.068, -0.25);
      (mount0.rockPiv || mount0.obj).add(seat);
      parkRides.carouselSeat = seat;
    }

    scene.add(parkRoot);
    parkRoot.updateMatrixWorld(true);

    const carProxyGeo = new THREE.BoxGeometry(1.6, 1.5, 2.5);
    for (let k = 0; k < 4; k++) {
      const carObj = parkRoot.getObjectByName(`CoasterCar_${k}`);
      if (carObj) {
        carObj.traverse((o) => {
          if (o.isMesh) o.castShadow = false;
        });
        scene.attach(carObj);
        const cProxy = new THREE.Mesh(carProxyGeo, invisibleHitMat);
        cProxy.position.set(0, 0.75, 0);
        carObj.add(cProxy);
        rideHitMap.set(cProxy, 'coaster');
        parkRides.coasterCars.push(carObj);
        regWorld(carObj, 52.0, { liftY: 1.4 });
      }
    }
    const coasterStationProxy = new THREE.Mesh(new THREE.BoxGeometry(15.6, 6.8, 7.2), invisibleHitMat);
    coasterStationProxy.position.set(parkRides.coasterStation.x, parkRides.coasterStation.y + 2.2, parkRides.coasterStation.z);
    scene.add(coasterStationProxy);
    rideHitMap.set(coasterStationProxy, 'coaster');

    for (const ch of parkRoot.children) {
      if (!ch.visible) continue;
      const { r: realPR, span: pSpan } = measureNodeWorldMetrics(ch);
      let pr = realPR;
      if (pr < 8.0) {
        if (/Ferris/i.test(ch.name)) pr = 66.0;
        else if (/Carousel/i.test(ch.name)) pr = 63.5;
        else if (/Coaster/i.test(ch.name)) pr = 56.0;
        else pr = 54.0;
      }
      regWorld(ch, pr, { liftY: 3.2, scalePop: pSpan < 45.0 && !/Track|Coaster/i.test(ch.name) });
    }
    await compileChunkAsync(parkRoot);
    if (parkRides.coasterCars[0]) await compileChunkAsync(parkRides.coasterCars[0]);
    await warmupNodesSlicedAsync([...parkRoot.children, ...parkRides.coasterCars], 5);
    sliceStartMs = performance.now();

    // 7) 远景 620 棵覆雪巨杉林海 (tall_pine_unit.glb)
    await waitQuietAnimationWindow();
    const unitPineGLTF = await parseGlbBufferAsync(pineBufP);
    await yieldMacro();
    sliceStartMs = performance.now();
    buildDistantGiantForest(unitPineGLTF);
    for (const fim of distantForestIMs) {
      regWorld(fim, 122.0, { liftY: 0.0, scalePop: false });
    }
    if (distantForestIMs[0]) await compileChunkAsync(distantForestIMs[0]);
    await warmupNodesSlicedAsync(distantForestIMs, 4);
    sliceStartMs = performance.now();

    // 8) 皇家飞天雪橇、6 头铃铛萌鹿与广场驯鹿/阔角驼鹿 (felted_santa_convoy.glb)
    await waitQuietAnimationWindow();
    const convoyGLTF = await parseGlbBufferAsync(convoyBufP);
    await yieldMacro();
    sliceStartMs = performance.now();
    const convoyRoot = convoyGLTF.scene;
    await enhanceGLTFSceneAsync(convoyRoot, 'moose', yieldBudget);

    const sleighObj = convoyRoot.getObjectByName('RoyalSleigh_Group');
    if (sleighObj) {
      sleighObj.traverse((o) => {
        if (o.isMesh || o.isSkinnedMesh) {
          o.frustumCulled = false;
        }
      });
      const sleighHit = new THREE.Mesh(new THREE.BoxGeometry(2.6, 2.6, 3.8), invisibleHitMat);
      sleighHit.position.set(0, 1.2, 0);
      convoySleighAnchor.add(sleighHit);
      clickableConvoyObjects.push(sleighHit);
      convoyHitMetaMap.set(sleighHit, { kind: 'sleigh', ref: null });
      sleighObj.position.set(0, 0, 0);
      sleighObj.rotation.set(0, 0, 0);
      sleighObj.scale.setScalar(1.16);
      convoySleighAnchor.add(sleighObj);
      santaArmWave = findNodeOrBone(sleighObj, 'Santa_Arm_Wave');
      santaHeadPivot = findNodeOrBone(sleighObj, 'Santa_Head_Pivot');
      sleighReinHookL = findNodeOrBone(sleighObj, 'Sleigh_ReinHook_L');
      sleighReinHookR = findNodeOrBone(sleighObj, 'Sleigh_ReinHook_R');
      await compileChunkAsync(convoySleighAnchor);
    }

    const plushDeerTpl = convoyRoot.getObjectByName('PlushReindeer_Root');
    const nordicMooseTpl = convoyRoot.getObjectByName('NordicMoose_Root');

    if (plushDeerTpl) {
      const deerHitGeo = new THREE.SphereGeometry(1.15, 8, 6);
      for (let idx = 0; idx < 6; idx++) {
        const anchor = new THREE.Group();
        scene.add(anchor);
        const visual = SkeletonUtils.clone(plushDeerTpl);
        visual.position.set(0, 0, 0);
        visual.rotation.set(0, 0, 0);
        visual.scale.setScalar(0.98);
        if (idx >= 2) {
          const rNose = findNodeOrBone(visual, 'Reindeer_RudolphNose');
          if (rNose) rNose.visible = false;
        }
        visual.traverse((o) => {
          if (o.isMesh || o.isSkinnedMesh) {
            o.castShadow = false;
            o.receiveShadow = false;
            o.frustumCulled = false;
          }
        });
        anchor.add(visual);
        const dHit = new THREE.Mesh(deerHitGeo, invisibleHitMat);
        dHit.position.set(0, 1.0, 0);
        anchor.add(dHit);
        clickableConvoyObjects.push(dHit);
        convoyHitMetaMap.set(dHit, { kind: 'flying_reindeer', ref: null });
        regWorld(anchor, 68.0, { liftY: 0.0, scalePop: false });

        const row = Math.floor(idx / 2);
        const sideOffset = idx % 2 === 0 ? -0.92 : 0.92;
        mooseConvoyUnits.push({
          idx,
          row,
          sideOffset,
          anchor,
          visual,
          headPiv: findNodeOrBone(visual, 'Reindeer_HeadPivot'),
          legs: {
            FL: findNodeOrBone(visual, 'Reindeer_Leg_FL'),
            FR: findNodeOrBone(visual, 'Reindeer_Leg_FR'),
            BL: findNodeOrBone(visual, 'Reindeer_Leg_BL'),
            BR: findNodeOrBone(visual, 'Reindeer_Leg_BR'),
          },
          shins: {
            FL: findNodeOrBone(visual, 'Reindeer_Shin_FL'),
            FR: findNodeOrBone(visual, 'Reindeer_Shin_FR'),
            BL: findNodeOrBone(visual, 'Reindeer_Shin_BL'),
            BR: findNodeOrBone(visual, 'Reindeer_Shin_BR'),
          },
        });
      }
      if (mooseConvoyUnits[0]) await compileChunkAsync(mooseConvoyUnits[0].anchor);

      for (const [gx, gz, gyaw, phOff, keepRudolph] of [
        [-7.6, 13.5, 0.45, 0.0, true],
        [7.6, 13.5, -0.45, 1.8, false],
      ]) {
        const guardDeer = SkeletonUtils.clone(plushDeerTpl);
        if (!keepRudolph) {
          const rNose = findNodeOrBone(guardDeer, 'Reindeer_RudolphNose');
          if (rNose) rNose.visible = false;
        }
        guardDeer.traverse((o) => {
          if (o.isMesh || o.isSkinnedMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            o.frustumCulled = false;
          }
        });
        guardDeer.position.set(gx, 0.45, gz);
        guardDeer.rotation.y = gyaw;
        guardDeer.scale.setScalar(0.98);
        const gdHit = new THREE.Mesh(deerHitGeo, invisibleHitMat);
        gdHit.position.set(0, 1.0, 0);
        guardDeer.add(gdHit);
        clickableConvoyObjects.push(gdHit);
        scene.add(guardDeer);
        regWorld(guardDeer, Math.hypot(gx, gz), { liftY: 0.75 });
        const deerObs = { x: gx, z: gz, r: 1.0 };
        const deerGreeterRef = {
          kind: 'reindeer',
          root: guardDeer,
          baseY: 0.45,
          baseYaw: gyaw,
          head: findNodeOrBone(guardDeer, 'Reindeer_HeadPivot'),
          legFL: findNodeOrBone(guardDeer, 'Reindeer_Leg_FL'),
          legFR: findNodeOrBone(guardDeer, 'Reindeer_Leg_FR'),
          legBL: findNodeOrBone(guardDeer, 'Reindeer_Leg_BL'),
          legBR: findNodeOrBone(guardDeer, 'Reindeer_Leg_BR'),
          shinFL: findNodeOrBone(guardDeer, 'Reindeer_Shin_FL'),
          shinFR: findNodeOrBone(guardDeer, 'Reindeer_Shin_FR'),
          shinBL: findNodeOrBone(guardDeer, 'Reindeer_Shin_BL'),
          shinBR: findNodeOrBone(guardDeer, 'Reindeer_Shin_BR'),
          obsRef: deerObs,
          phase: phOff,
          isDeer: true,
        };
        plazaGreeterRefs.push(deerGreeterRef);
        convoyHitMetaMap.set(gdHit, { kind: 'reindeer', ref: deerGreeterRef });
        obstacleCircles.push(deerObs);
      }
    }

    if (nordicMooseTpl) {
      const mooseHitGeo = new THREE.SphereGeometry(1.25, 8, 6);
      let firstMoose = null;
      for (const [mx, mz, myaw, mph] of [
        [-11.8, 14.8, 0.52, 0.9],
        [11.8, 14.8, -0.52, 2.5],
      ]) {
        const guardMoose = SkeletonUtils.clone(nordicMooseTpl);
        guardMoose.traverse((o) => {
          if (o.isMesh || o.isSkinnedMesh) {
            o.castShadow = true;
            o.receiveShadow = true;
            o.frustumCulled = false;
          }
        });
        const mgy = evalBlenderTerrainHeight(mx, -mz);
        guardMoose.position.set(mx, mgy, mz);
        guardMoose.rotation.y = myaw;
        guardMoose.scale.setScalar(1.0);
        const mHit = new THREE.Mesh(mooseHitGeo, invisibleHitMat);
        mHit.position.set(0, 1.15, 0);
        guardMoose.add(mHit);
        clickableConvoyObjects.push(mHit);
        scene.add(guardMoose);
        regWorld(guardMoose, Math.hypot(mx, mz), { liftY: 0.75 });
        if (!firstMoose) firstMoose = guardMoose;
        const mooseObs = { x: mx, z: mz, r: 1.12 };
        const mooseGreeterRef = {
          kind: 'moose',
          root: guardMoose,
          baseY: mgy,
          baseYaw: myaw,
          head: findNodeOrBone(guardMoose, 'Moose_HeadPivot'),
          legFL: findNodeOrBone(guardMoose, 'Moose_Leg_FL'),
          legFR: findNodeOrBone(guardMoose, 'Moose_Leg_FR'),
          legBL: findNodeOrBone(guardMoose, 'Moose_Leg_BL'),
          legBR: findNodeOrBone(guardMoose, 'Moose_Leg_BR'),
          shinFL: findNodeOrBone(guardMoose, 'Moose_Shin_FL'),
          shinFR: findNodeOrBone(guardMoose, 'Moose_Shin_FR'),
          shinBL: findNodeOrBone(guardMoose, 'Moose_Shin_BL'),
          shinBR: findNodeOrBone(guardMoose, 'Moose_Shin_BR'),
          obsRef: mooseObs,
          phase: mph,
          isDeer: true,
        };
        plazaGreeterRefs.push(mooseGreeterRef);
        convoyHitMetaMap.set(mHit, { kind: 'moose', ref: mooseGreeterRef });
        obstacleCircles.push(mooseObs);
      }
      if (firstMoose) await compileChunkAsync(firstMoose);
    }
    await yieldMacro();
    sliceStartMs = performance.now();

    // 9) 默认圣诞盛装主角 (player_hero.glb) 与圣诞树 3D 吉祥物
    await waitQuietAnimationWindow();
    const playerGLTF = await parseGlbBufferAsync(playerBufP);
    await yieldMacro();
    sliceStartMs = performance.now();
    hero = new HeroCharacter(playerGLTF, playerGroup, 1.55, pbrTextures);
    avatarController.bindHero(hero, hudAvatarCanvas);
    await compileChunkAsync(playerGroup);
    await yieldMacro();

    if (treeMagic) {
      await waitQuietAnimationWindow();
      await treeMagic.initBackgroundMascots();
      if (treeMagic.mascotGroup) await compileChunkAsync(treeMagic.mascotGroup);
    }

    await warmupNodesSlicedAsync(
      [
        convoySleighAnchor,
        reinLineLeft,
        reinLineRight,
        ...mooseConvoyUnits.map((m) => m.anchor),
        ...plazaGreeterRefs.map((g) => g.root),
        ...partySnowmen.map((s) => s.obj),
        playerGroup,
        treeMagic ? treeMagic.mascotGroup : null,
        snowPoints,
      ],
      6
    );

    rebuildInteractionTargetCache();
    await compileChunkAsync(scene);
    parkStreamReady = true;
    // 仅在开场已彻底结束（例如用户已跳过全流程）时立即补烘焙阴影；赏照片阶段绝不突然发起 2048 阴影渲染，统一留到点击「✨ 展开场景」的 onBeforeUnfold 零干扰执行！
    if (!genesisDirector || !genesisDirector.active) {
      setTimeout(() => {
        if (!_worldShadowPrebaked) prebakeWorldShadowMapOnce();
      }, 32);
    }
  } catch (err) {
    console.error('后台流式加载异常:', err);
    parkStreamReady = true;
  }
}

// ============================================================================
// 5. 六角冰晶大雪花 + 圣树星尘 + 步尘尾迹粒子
// ============================================================================
const SNOW_MAX_COUNT = IS_MOBILE ? 1500 : 2800;
const snowGeo = new THREE.BufferGeometry();
const snowPositions = new Float32Array(SNOW_MAX_COUNT * 3);
const snowBaseSizes = new Float32Array(SNOW_MAX_COUNT);
const snowPhases = new Float32Array(SNOW_MAX_COUNT);
const snowColors = new Float32Array(SNOW_MAX_COUNT * 3);
const snowVel = new Float32Array(SNOW_MAX_COUNT * 2);
const snowNormIdx = new Float32Array(SNOW_MAX_COUNT);

for (let i = 0; i < SNOW_MAX_COUNT; i++) {
  snowPositions[i * 3] = (Math.random() - 0.5) * 116;
  snowPositions[i * 3 + 1] = Math.random() * 46;
  snowPositions[i * 3 + 2] = (Math.random() - 0.5) * 116;
  const isHeroFlake = i % 6 === 0;
  snowBaseSizes[i] = isHeroFlake ? 0.42 + Math.random() * 0.28 : 0.18 + Math.random() * 0.22;
  snowPhases[i] = Math.random() * Math.PI * 2;
  snowColors[i * 3] = 0.88;
  snowColors[i * 3 + 1] = 0.96;
  snowColors[i * 3 + 2] = 1.0;
  snowVel[i * 2] = 0.92 + Math.random() * 1.15;
  snowVel[i * 2 + 1] = 0.55 + Math.random() * 0.95;
  snowNormIdx[i] = i / SNOW_MAX_COUNT;
}
snowGeo.setAttribute('position', new THREE.BufferAttribute(snowPositions, 3));
snowGeo.setAttribute('aSize', new THREE.BufferAttribute(snowBaseSizes, 1));
snowGeo.setAttribute('aPhase', new THREE.BufferAttribute(snowPhases, 1));
snowGeo.setAttribute('aColor', new THREE.BufferAttribute(snowColors, 3));
snowGeo.setAttribute('aVel', new THREE.BufferAttribute(snowVel, 2));
snowGeo.setAttribute('aNormIdx', new THREE.BufferAttribute(snowNormIdx, 1));
const snowMat = createCrystalSnowMaterial(0.86);
const snowPoints = new THREE.Points(snowGeo, snowMat);
snowPoints.frustumCulled = false;
snowPoints.visible = false;
scene.add(snowPoints);

let snowMode = 'normal';
let snowActiveRatio = 0.54;
let snowSpeedFactor = 1.0;
let targetSnowOpacity = 0.86;

const AURA_COUNT = 480;
const auraGeo = new THREE.BufferGeometry();
const auraPos = new Float32Array(AURA_COUNT * 3);
const auraSizes = new Float32Array(AURA_COUNT);
const auraPhases = new Float32Array(AURA_COUNT);
const auraColors = new Float32Array(AURA_COUNT * 3);
const auraMeta = new Float32Array(AURA_COUNT * 2);

for (let i = 0; i < AURA_COUNT; i++) {
  auraMeta[i * 2] = Math.random();
  auraMeta[i * 2 + 1] = Math.random() * Math.PI * 2;
  auraSizes[i] = 0.08 + Math.random() * 0.12;
  auraPhases[i] = Math.random() * Math.PI * 2;
  const isWarmGold = i % 3 !== 0;
  auraColors[i * 3] = 1.0;
  auraColors[i * 3 + 1] = isWarmGold ? 0.86 : 0.95;
  auraColors[i * 3 + 2] = isWarmGold ? 0.46 : 0.82;
}
auraGeo.setAttribute('position', new THREE.BufferAttribute(auraPos, 3));
auraGeo.setAttribute('aSize', new THREE.BufferAttribute(auraSizes, 1));
auraGeo.setAttribute('aPhase', new THREE.BufferAttribute(auraPhases, 1));
auraGeo.setAttribute('aColor', new THREE.BufferAttribute(auraColors, 3));
auraGeo.setAttribute('aMeta', new THREE.BufferAttribute(auraMeta, 2));
const auraMat = createSpiralAuraMaterial(0.48);
const auraPoints = new THREE.Points(auraGeo, auraMat);
auraPoints.frustumCulled = false;
scene.add(auraPoints);

const TRAIL_COUNT = 640;
const trailGeo = new THREE.BufferGeometry();
const trailPos = new Float32Array(TRAIL_COUNT * 3);
const trailSizes = new Float32Array(TRAIL_COUNT);
const trailPhases = new Float32Array(TRAIL_COUNT);
const trailColors = new Float32Array(TRAIL_COUNT * 3);
const trailState = Array.from({ length: TRAIL_COUNT }, () => ({
  life: 0,
  maxLife: 1,
  vx: 0,
  vy: 0,
  vz: 0,
  baseSize: 0.22,
}));
for (let i = 0; i < TRAIL_COUNT; i++) {
  trailPos[i * 3 + 1] = -999;
  trailPhases[i] = Math.random() * Math.PI * 2;
}
trailGeo.setAttribute('position', new THREE.BufferAttribute(trailPos, 3));
trailGeo.setAttribute('aSize', new THREE.BufferAttribute(trailSizes, 1));
trailGeo.setAttribute('aPhase', new THREE.BufferAttribute(trailPhases, 1));
trailGeo.setAttribute('aColor', new THREE.BufferAttribute(trailColors, 3));
const trailMat = createGlowParticleMaterial(0.92);
snowMat.uniforms.uPixelRatio.value = currentPixelRatio;
auraMat.uniforms.uPixelRatio.value = currentPixelRatio;
trailMat.uniforms.uPixelRatio.value = currentPixelRatio;
const trailPoints = new THREE.Points(trailGeo, trailMat);
trailPoints.frustumCulled = false;
trailGeo.setDrawRange(0, 0);
scene.add(trailPoints);

let trailCursor = 0;
let _trailHasActive = false;
let _trailColorDirty = false;
const _rainbowCol = new THREE.Color();
function spawnParticle(origin, mode = 'trail') {
  if (trailGeo.drawRange.count === 0) {
    trailGeo.setDrawRange(0, TRAIL_COUNT);
  }
  const idx = trailCursor;
  trailCursor = (trailCursor + 1) % TRAIL_COUNT;
  const st = trailState[idx];
  if (mode === 'footstep') {
    const isRainbow = Boolean(gameplay && gameplay.unlockedRainbowTrail);
    trailPos[idx * 3] = origin.x + (Math.random() - 0.5) * (isRainbow ? 0.52 : 0.35);
    trailPos[idx * 3 + 1] = origin.y + (isRainbow ? 0.14 : 0.08);
    trailPos[idx * 3 + 2] = origin.z + (Math.random() - 0.5) * (isRainbow ? 0.52 : 0.35);
    st.vx = (Math.random() - 0.5) * 0.9;
    st.vy = 0.45 + Math.random() * 0.75;
    st.vz = (Math.random() - 0.5) * 0.9;
    st.maxLife = isRainbow ? 0.85 + Math.random() * 0.45 : 0.55 + Math.random() * 0.35;
    st.baseSize = isRainbow ? 0.22 + Math.random() * 0.14 : 0.14 + Math.random() * 0.10;
    if (isRainbow) {
      _rainbowCol.setHSL((idx * 0.07 + performance.now() * 0.0004) % 1.0, 0.95, 0.66);
      trailColors[idx * 3] = _rainbowCol.r;
      trailColors[idx * 3 + 1] = _rainbowCol.g;
      trailColors[idx * 3 + 2] = _rainbowCol.b;
    } else {
      trailColors[idx * 3] = 0.82;
      trailColors[idx * 3 + 1] = 0.96;
      trailColors[idx * 3 + 2] = 1.0;
    }
  } else {
    trailPos[idx * 3] = origin.x + (Math.random() - 0.5) * 1.4;
    trailPos[idx * 3 + 1] = origin.y + (Math.random() - 0.5) * 0.6;
    trailPos[idx * 3 + 2] = origin.z + (Math.random() - 0.5) * 0.6;
    st.vx = (Math.random() - 0.5) * 0.6;
    st.vy = -0.2 - Math.random() * 0.4;
    st.vz = (Math.random() - 0.5) * 0.6;
    st.maxLife = 1.5 + Math.random() * 1.0;
    st.baseSize = 0.22 + Math.random() * 0.20;
    const pick = Math.random();
    trailColors[idx * 3] = pick < 0.65 ? 1.0 : 0.25;
    trailColors[idx * 3 + 1] = pick < 0.65 ? 0.84 : 0.98;
    trailColors[idx * 3 + 2] = pick < 0.65 ? 0.32 : 0.88;
  }
  st.life = st.maxLife;
  _trailHasActive = true;
  _trailColorDirty = true;
}

// ============================================================================
// 6. 丝滑自然的可见鼠标拖拽环视 + 一键直点按钮 + 可选自由视角(V键)
// ============================================================================
const hoverTipEl = document.getElementById('hover-tip');
const ridePromptEl = document.getElementById('ride-prompt');

let freeLookLocked = false; // 默认直接显示鼠标指针，任何按钮无需按 ESC 即可一键点击！按 V 键可切换锁定自由视角
let isDraggingOrbit = false;
let lastPointerX = 0;
let lastPointerY = 0;

const playerCam = {
  yaw: 0.0,
  targetYaw: 0.0,
  pitch: -0.068,
  targetPitch: -0.068,
  distance: 6.2,
  targetDistance: 6.2,
};

renderer.domElement.style.cursor = 'grab';
renderer.domElement.addEventListener('contextmenu', (e) => e.preventDefault());

document.addEventListener('pointerlockchange', () => {
  freeLookLocked = document.pointerLockElement === renderer.domElement;
});

const canvasPointers = new Map();
let pinchPrevDist = 0;

function applyCameraLookDelta(dx, dy, sensYaw = 0.0042, sensPitch = 0.0030) {
  if (Math.abs(dx) >= 180 || Math.abs(dy) >= 180) return;
  if (activeRideMode === 'coaster') {
    coasterLookYawOffset = THREE.MathUtils.clamp(coasterLookYawOffset - dx * sensYaw, -Math.PI, Math.PI);
    coasterLookPitchOffset = THREE.MathUtils.clamp(coasterLookPitchOffset + dy * sensPitch, -0.90, 0.75);
  } else if (activeRideMode === 'ferris' && ferrisInteriorView) {
    ferrisLookYawOffset -= dx * sensYaw;
    ferrisLookPitchOffset = THREE.MathUtils.clamp(ferrisLookPitchOffset + dy * sensPitch, -0.95, 0.85);
  } else if (activeRideMode === 'none' && activeCamMode === 'chase') {
    _chaseLookYawOffset -= dx * sensYaw;
    _chaseLookPitchOffset = THREE.MathUtils.clamp(_chaseLookPitchOffset + dy * sensPitch, -0.68, 0.72);
  } else {
    playerCam.targetYaw -= dx * sensYaw;
    playerCam.targetPitch = THREE.MathUtils.clamp(playerCam.targetPitch + dy * sensPitch, -0.52, 0.72);
  }
}

function applyPinchOrWheelZoom(deltaDist) {
  if (activeRideMode === 'none' && activeCamMode === 'chase') {
    _chaseZoomDist = THREE.MathUtils.clamp(_chaseZoomDist + deltaDist * 0.09, 0.55, 2.15);
    return;
  }
  if (activeCamMode !== 'player' && activeRideMode === 'none') return;
  if (activeRideMode === 'ferris') {
    if (ferrisInteriorView && deltaDist > 0) {
      ferrisInteriorView = false;
      syncActiveFerrisCabinGlassOpacity(false);
      playerCam.distance = 3.6;
      playerCam.targetDistance = 6.2;
      return;
    }
    if (!ferrisInteriorView && playerCam.targetDistance + deltaDist < 2.2) {
      ferrisInteriorView = true;
      syncActiveFerrisCabinGlassOpacity(true);
      return;
    }
  }
  const minD = activeRideMode !== 'none' ? 0.65 : 1.85;
  playerCam.targetDistance = THREE.MathUtils.clamp(playerCam.targetDistance + deltaDist, minD, 18.5);
}

renderer.domElement.addEventListener('pointerdown', (e) => {
  if (document.querySelector('.tm-modal.show')) return;
  if (cozyStory && cozyStory.handleStagePointerDown(e.clientX, e.clientY, e.button)) {
    const ap = toAppCoords(e.clientX, e.clientY);
    pointerDownXY = { x: ap.x, y: ap.y };
    return;
  }
  if (e.pointerType === 'touch' || e.button === 0 || e.button === 2) {
    const ap = toAppCoords(e.clientX, e.clientY);
    canvasPointers.set(e.pointerId, { x: ap.x, y: ap.y });
    isDraggingOrbit = true;
    if (e.pointerType !== 'touch') {
      lastPointerX = ap.x;
      lastPointerY = ap.y;
      renderer.domElement.style.cursor = 'grabbing';
    }
    pointerDownXY = { x: ap.x, y: ap.y };
    if (canvasPointers.size === 2) {
      const [p1, p2] = [...canvasPointers.values()];
      pinchPrevDist = Math.hypot(p1.x - p2.x, p1.y - p2.y);
    }
  }
});

const onCanvasPointerEnd = (e) => {
  if (cozyStory && cozyStory.stage && cozyStory.stage.bellDragging) {
    cozyStory.handleStagePointerUp(e.button ?? 0);
  }
  canvasPointers.delete(e.pointerId);
  if (canvasPointers.size < 2) pinchPrevDist = 0;
  if (canvasPointers.size === 0 && isDraggingOrbit) {
    isDraggingOrbit = false;
    if (e.pointerType !== 'touch') {
      renderer.domElement.style.cursor = hoveredInteraction ? 'pointer' : 'grab';
    }
  }
};
window.addEventListener('pointerup', onCanvasPointerEnd);
window.addEventListener('pointercancel', onCanvasPointerEnd);

window.addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'touch') {
    if (!freeLookLocked && e.target !== renderer.domElement) {
      hoveredInteraction = null;
      if (hoverTipEl) hoverTipEl.classList.remove('visible');
      lastHoverCheckX = -999;
      lastHoverCheckY = -999;
    } else {
      const ap = toAppCoords(e.clientX, e.clientY);
      lastPointerX = ap.x;
      lastPointerY = ap.y;
    }
  }
  if (document.querySelector('.tm-modal.show')) return;
  if (treeMagic && treeMagic.hasBusyMascot()) return;
  const isPtrLocked = Boolean(freeLookLocked && document.pointerLockElement === renderer.domElement);
  if (
    cozyStory &&
    cozyStory.isStageActive() &&
    cozyStory.handleStagePointerMove(
      e.clientX,
      e.clientY,
      e.movementX || 0,
      e.movementY || 0,
      isPtrLocked,
      e.buttons || 0
    )
  ) {
    return;
  }

  if (isPtrLocked) {
    if (activeCamMode === 'player' || activeCamMode === 'chase' || activeRideMode !== 'none') {
      applyCameraLookDelta(e.movementX || 0, e.movementY || 0, 0.0032, 0.0024);
    }
    return;
  }

  const pt = canvasPointers.get(e.pointerId);
  if (!pt) return;
  const ap = toAppCoords(e.clientX, e.clientY);
  const dx = ap.x - pt.x;
  const dy = ap.y - pt.y;
  pt.x = ap.x;
  pt.y = ap.y;

  // 开场星河相册阶段交由 OrbitControls 360° 丝滑环绕与缩放圣诞树，不叠加漫游相机增量
  if (genesisDirector && genesisDirector.active) {
    return;
  }

  if (canvasPointers.size >= 2) {
    const [p1, p2] = [...canvasPointers.values()];
    const curDist = Math.hypot(p1.x - p2.x, p1.y - p2.y);
    if (pinchPrevDist > 8) {
      applyPinchOrWheelZoom((pinchPrevDist - curDist) * 0.032);
    }
    pinchPrevDist = curDist;
    return;
  }

  if (activeCamMode === 'player' || activeCamMode === 'chase' || activeRideMode !== 'none') {
    const sensK = e.pointerType === 'touch' ? 1.28 : 1.0;
    applyCameraLookDelta(dx, dy, 0.0042 * sensK, 0.0030 * sensK);
    if (hoverTipEl) hoverTipEl.classList.remove('visible');
  }
});

renderer.domElement.addEventListener(
  'wheel',
  (e) => {
    if (genesisDirector && genesisDirector.active) return;
    if (activeCamMode === 'player' || activeCamMode === 'chase' || activeRideMode !== 'none') {
      e.preventDefault();
      applyPinchOrWheelZoom(e.deltaY * 0.0052);
    }
  },
  { passive: false }
);

// ============================================================================
// 7. 三大游乐设施乘骑逻辑 (过山车 / 摩天轮 / 旋转木马) 与烟花发射交互
// ============================================================================
const toastEl = document.getElementById('toast-wish');
let toastTimeout = null;
function showWishToast(text) {
  toastEl.textContent = text;
  toastEl.classList.add('visible');
  if (toastTimeout) clearTimeout(toastTimeout);
  toastTimeout = setTimeout(() => toastEl.classList.remove('visible'), 3200);
}

let activeCamMode = 'player';
let ferrisInteriorView = true;
let activeFerrisCabinIdx = 0;
let coasterLookYawOffset = 0.0;
let coasterLookPitchOffset = 0.06;
let ferrisLookYawOffset = 0.0;
let ferrisLookPitchOffset = 0.0;
let rideLookYawOffset = 0.0;
let rideLookPitchOffset = -0.02;
let camTransitionAlpha = 0.0;
const desiredCamPos = new THREE.Vector3();
const desiredCamTarget = new THREE.Vector3();
const fpvLookTarget = new THREE.Vector3();
const ferrisLocalPt = new THREE.Vector3();
const _tmpCoasterFwd = new THREE.Vector3();
const _chaseCamPos = new THREE.Vector3();
const _chaseLook = new THREE.Vector3();
const _cPrevPt = new THREE.Vector3();
const _cNextPt = new THREE.Vector3();
const _cT1 = new THREE.Vector3();
const _cT2 = new THREE.Vector3();
const _cTang = new THREE.Vector3();
const _cFlatSide = new THREE.Vector3();
const _cFlatUp = new THREE.Vector3();
const _cSideV = new THREE.Vector3();
const _WORLD_UP = new THREE.Vector3(0, 1, 0);

function syncCameraFov(targetFov) {
  if (Math.abs(camera.fov - targetFov) > 0.05) {
    camera.fov = targetFov;
    camera.updateProjectionMatrix();
  }
}

function syncActiveFerrisCabinGlassOpacity(insideActive) {
  if (!parkRides.ferrisCabins || !parkRides.ferrisSharedGlassMat) return;
  for (let i = 0; i < parkRides.ferrisCabins.length; i++) {
    const gm = parkRides.ferrisCabins[i].userData.glassMesh;
    if (gm) {
      gm.material =
        insideActive && i === activeFerrisCabinIdx && parkRides.ferrisInsideGlassMat
          ? parkRides.ferrisInsideGlassMat
          : parkRides.ferrisSharedGlassMat;
    }
  }
}

function selectBestFerrisCabinIndex() {
  if (!parkRides.ferrisCabins || parkRides.ferrisCabins.length === 0) return 0;
  if (parkRides.ferrisWheel) parkRides.ferrisWheel.updateMatrixWorld(true);
  const ferrisRoot = parkRides.ferrisWheel ? parkRides.ferrisWheel.parent : null;
  let bestIdx = 0;
  let bestScore = -Infinity;
  for (let i = 0; i < parkRides.ferrisCabins.length; i++) {
    const cab = parkRides.ferrisCabins[i];
    cab.getWorldPosition(tmpWorldPt);
    ferrisLocalPt.copy(tmpWorldPt);
    if (ferrisRoot) ferrisRoot.worldToLocal(ferrisLocalPt);
    const rx = ferrisLocalPt.x; // 旋转后真实的水平偏移 (-18.2m .. +18.2m)
    const ry = ferrisLocalPt.y; // 旋转后真实的距底座高度 (5.0m .. 41.4m，轮心在 23.2m)

    // 摩天轮已升级为伦敦眼式【后置双A字塔架 + 前置3.15米天鹅颈悬挑球舱】，全圈 360° 均 100% 零铁架遮挡！
    // 选择中高层黄金观景高度 (ry=18m~32m) 且靠近广场一侧的球舱，入座即享高空无遮挡全景！
    let score = -Math.abs(ry - 24.5) * 1.1;
    if (rx < -4.0 && ry >= 15.0 && ry <= 34.0) score += 40.0;
    if (score > bestScore) {
      bestScore = score;
      bestIdx = i;
    }
  }
  return bestIdx;
}

const CAMERA_PRESETS = {
  tree: {
    pos: new THREE.Vector3(0.0, 5.25, 24.8),
    target: new THREE.Vector3(0.0, 8.95, 0.0),
  },
  santa: {
    pos: new THREE.Vector3(0.0, 1.76, 17.2),
    target: new THREE.Vector3(0.0, 1.58, 12.2),
  },
  ferris_front: {
    pos: new THREE.Vector3(-21.5, 16.5, 11.2),
    target: new THREE.Vector3(-58.0, 23.2, 32.0),
  },
};

function updateDockActiveButton(modeKey) {
  document.querySelectorAll('.cam-btn').forEach((b) => {
    const isAct = b.dataset.cam === modeKey;
    b.classList.toggle('active', isAct);
    if (!isAct && document.activeElement === b) b.blur();
  });
}

function boardRide(rideType) {
  if (cozyStory) cozyStory.closeStage();
  syncActiveFerrisCabinGlassOpacity(false);
  activeRideMode = rideType;
  activeCamMode = 'player';
  hoveredInteraction = null;
  if (hoverTipEl) hoverTipEl.classList.remove('visible');
  lastHoverCheckX = -999;
  lastHoverCheckY = -999;
  setHeroVisible(rideType !== 'ferris');
  playerGroup.scale.setScalar(rideType === 'ferris' ? 0.85 : 1.0);
  controls.enabled = false;
  if (playerRig.footHalo) playerRig.footHalo.visible = false;

  if (rideType === 'train') {
    rideLookYawOffset = 0.0;
    rideLookPitchOffset = -0.02;
    playerCam.targetDistance = 3.45;
    playerCam.targetPitch = -0.05;
    playerCam.targetYaw = -wonderlandFX.trainAngle + 0.85;
    updateDockActiveButton('ride-train');
    showWishToast('🚂 已登上【极光特快·羊毛毡蒸汽小火车】环绕圣树观光！按 E 或空格随时下车！');
  } else if (rideType === 'coaster') {
    coasterLookYawOffset = 0.0;
    coasterLookPitchOffset = 0.04;
    playerCam.targetDistance = 3.45;
    playerCam.targetPitch = 0.22;
    if (parkRides.coasterCars[0]) {
      _tmpCoasterFwd.set(0, 0, 1).applyQuaternion(parkRides.coasterCars[0].quaternion);
      const baseYaw = Math.atan2(_tmpCoasterFwd.x, _tmpCoasterFwd.z) + 0.18;
      playerCam.targetYaw = baseYaw;
      playerCam.yaw = baseYaw;
    }
    updateDockActiveButton('ride-coaster');
    showWishToast(
      '🎢 已坐进【1034米极光巨龙号】！即将挑战 53.5m 摩天俯冲、360° 垂直大回环、盘龙螺旋与极光冰洞（按 E 随时下车）！'
    );
  } else if (rideType === 'ferris') {
    activeFerrisCabinIdx = selectBestFerrisCabinIndex();
    ferrisInteriorView = true;
    ferrisLookYawOffset = 0.0;
    ferrisLookPitchOffset = 0.0;
    syncActiveFerrisCabinGlassOpacity(true);
    const activeCab = parkRides.ferrisCabins[activeFerrisCabinIdx];
    if (activeCab) {
      tmpPos.set(-0.22, -1.52, 2.86);
      activeCab.localToWorld(tmpPos);
      const faceTreeYaw = Math.atan2(tmpPos.x, tmpPos.z);
      const distToTree = Math.max(10.0, Math.hypot(tmpPos.x, tmpPos.z));
      const faceTreePitch = THREE.MathUtils.clamp(Math.atan2(tmpPos.y - 11.8, distToTree), -0.18, 0.34);
      playerCam.yaw = faceTreeYaw;
      playerCam.targetYaw = faceTreeYaw;
      playerCam.pitch = faceTreePitch;
      playerCam.targetPitch = faceTreePitch;
    } else {
      playerCam.yaw = -1.15;
      playerCam.targetYaw = -1.15;
      playerCam.pitch = 0.08;
      playerCam.targetPitch = 0.08;
    }
    playerCam.targetDistance = 5.4;
    updateDockActiveButton('ride-ferris');
    showWishToast('🎡 已坐进【42米奶龙全息电子屏摩天轮·零遮挡球舱】！按 R 可在窗外放飞专属心愿孔明灯！');
  } else if (rideType === 'carousel') {
    rideLookYawOffset = 0.0;
    rideLookPitchOffset = -0.04;
    playerCam.targetDistance = 5.6;
    playerCam.targetPitch = -0.10;
    playerCam.targetYaw = 0.72;
    updateDockActiveButton('ride-carousel');
    showWishToast('🎠 已骑上【18.6米巴洛克宫殿旋转木马】高头白驹！仰望暖金灯带穹顶，按 E 下马！');
  }
}

const mountedDeer = {
  ref: null,
  speed: 0,
  velY: 0,
  flyHeight: 0,
  gallopPhase: 0,
  bankRoll: 0,
  spaceHeld: false,
  savedObsR: 1.0,
};

function mountPlazaReindeer(deerRef) {
  if (!deerRef || !deerRef.root) return;
  if (cozyStory) cozyStory.closeStage();
  if (activeRideMode !== 'none') disembarkRide(true);

  activeRideMode = 'reindeer';
  activeCamMode = 'player';
  controls.enabled = false;
  setHeroVisible(true);
  playerGroup.scale.setScalar(0.95);
  if (playerRig.footHalo) playerRig.footHalo.visible = false;

  mountedDeer.ref = deerRef;
  mountedDeer.speed = 0;
  mountedDeer.velY = 2.6; // 上鹿瞬间轻快一跃
  mountedDeer.flyHeight = 0.05;
  mountedDeer.bankRoll = 0;
  mountedDeer.spaceHeld = false;
  deerRef.isMounted = true;
  if (deerRef.obsRef) {
    mountedDeer.savedObsR = deerRef.obsRef.r || 1.0;
    deerRef.obsRef.r = 0.0;
  }

  const faceYaw = deerRef.root.rotation.y;
  playerCam.targetYaw = faceYaw + Math.PI;
  playerCam.targetPitch = -0.08;
  playerCam.targetDistance = 5.6;
  updateDockActiveButton('player');
  const label = deerRef.kind === 'moose' ? '北欧阔角巨驼鹿' : '红鼻领航小驯鹿鲁道夫';
  showWishToast(`🦌 已骑上【${label}】！WASD 全园狂飙 · 长按【空格】踏空飞上 40 米极光夜空 · 按 E 下鹿！`);
}

function disembarkRide(silent = false) {
  if (activeRideMode === 'none') return;
  const prev = activeRideMode;
  syncActiveFerrisCabinGlassOpacity(false);
  activeRideMode = 'none';
  if (musicBox) musicBox.updateCoasterRideAudio(false, 0, 0, 0);
  camera.up.copy(_WORLD_UP);
  playerGroup.scale.setScalar(1.0);
  setHeroVisible(true);
  if (playerRig.footHalo) playerRig.footHalo.visible = true;
  setRidePromptHtml('', false);

  if (prev === 'reindeer' && mountedDeer.ref && mountedDeer.ref.root) {
    const dr = mountedDeer.ref;
    const dx = dr.root.position.x;
    const dz = dr.root.position.z;
    const dgy = sampleGroundHeight(dx, dz, 0.45, false);
    dr.root.position.y = dgy;
    dr.root.rotation.x = 0;
    dr.root.rotation.z = 0;
    dr.baseY = dgy;
    dr.baseYaw = dr.root.rotation.y;
    dr.isMounted = false;
    if (dr.obsRef) {
      dr.obsRef.x = dx;
      dr.obsRef.z = dz;
      dr.obsRef.r = mountedDeer.savedObsR;
    }
    const sideYaw = dr.root.rotation.y + Math.PI * 0.5;
    playerGroup.position.set(dx + Math.sin(sideYaw) * 1.35, dgy, dz + Math.cos(sideYaw) * 1.35);
    mountedDeer.ref = null;
    mountedDeer.spaceHeld = false;
  } else if (prev === 'train') {
    const ex = wonderlandFX.trainEntry.x;
    const ez = wonderlandFX.trainEntry.z;
    const er = Math.max(0.1, Math.hypot(ex, ez));
    playerGroup.position.set((ex / er) * (er + 2.4), 0.45, (ez / er) * (er + 2.4));
  } else if (prev === 'coaster') {
    playerGroup.position.set(parkRides.coasterStation.x - 2.0, 0.45, parkRides.coasterStation.z - 5.2);
  } else if (prev === 'ferris') {
    playerGroup.position.set(-45.5, 0.45, 25.5);
  } else if (prev === 'carousel') {
    playerGroup.position.set(44.5, 0.45, 24.0);
  }
  const facePlazaYaw = Math.atan2(playerGroup.position.x, playerGroup.position.z);
  playerGroup.rotation.set(0, facePlazaYaw + Math.PI, 0);
  const landY = sampleGroundHeight(playerGroup.position.x, playerGroup.position.z, 0.45, true);
  playerGroup.position.y = landY;
  playerState.smoothGroundY = landY;
  if (!silent) {
    playerCam.targetDistance = 5.8;
    playerCam.targetPitch = -0.06;
    if (prev !== 'reindeer') {
      playerCam.targetYaw = facePlazaYaw;
      playerCam.yaw = facePlazaYaw;
    }
    updateDockActiveButton('player');
    showWishToast(prev === 'reindeer' ? '🦌 摸了摸小鹿的脑袋轻盈落地，随时按 E 还能继续骑它飞翔！' : '🏃 已离开游乐设施，回到雪原自由漫步！');
  }
}

function switchCamMode(mode) {
  if (cozyStory) cozyStory.closeStage();
  if (mode.startsWith('ride-')) {
    const rType = mode.replace('ride-', '');
    if (activeRideMode === rType) {
      disembarkRide(false);
    } else {
      boardRide(rType);
    }
    return;
  }

  if (activeRideMode !== 'none') {
    disembarkRide(mode !== 'player');
    if (mode === 'player') return;
  }
  activeCamMode = mode;
  updateDockActiveButton(mode);

  if (mode === 'player') {
    setHeroVisible(true);
    controls.enabled = false;
    camTransitionAlpha = 0.0;
  } else if (mode === 'chase') {
    syncCameraFov(52);
    setHeroVisible(true);
    controls.enabled = false;
    camTransitionAlpha = 0.0;
    _chaseLookYawOffset = 0.0;
    _chaseLookPitchOffset = 0.06;
    _chaseZoomDist = 1.0;
    sampleConvoyLUT(_convoyDistMeters + 6.4, tmpPos, null, tmpTangent, tmpSide);
    camera.position
      .copy(tmpPos)
      .addScaledVector(tmpTangent, -7.2)
      .addScaledVector(tmpSide, -8.2);
    camera.position.y += 3.4;
    showWishToast('🦌 已开启【圣诞老人全园七大设施巡游伴飞】！拖拽鼠标可 360° 环视下方游乐设施！');
  } else {
    setRidePromptHtml('', false);
    // 纯景物/圣诞老人雪人特写鉴赏镜头下仅隐藏角色网格（保持 playerGroup 与全部光源恒定），100% 零重编译卡顿！
    syncCameraFov(52);
    setHeroVisible(false);
    controls.enabled = true;
    if (CAMERA_PRESETS[mode]) {
      desiredCamPos.copy(CAMERA_PRESETS[mode].pos);
      desiredCamTarget.copy(CAMERA_PRESETS[mode].target);
      camera.position.set(desiredCamPos.x, desiredCamPos.y + 0.45, desiredCamPos.z + 1.8);
      controls.target.copy(desiredCamTarget);
      camera.lookAt(desiredCamTarget);
      camTransitionAlpha = 1.0;
    }
  }
}

const NEAR_RIDE_ITEMS = [
  { type: 'train', name: '🚂 环树蒸汽小火车', range: 4.8 },
  { type: 'coaster', name: '🎢 1034米「极光巨龙号」回环过山车', range: 13.5 },
  { type: 'ferris', name: '🎡 42米奶龙全息摩天轮', range: 19.5 },
  { type: 'carousel', name: '🎠 18.6米巴洛克旋转木马', range: 15.5 },
];

const TELEPORT_DESTINATIONS = {
  teleport_coaster: {
    x: 4.0,
    z: 41.5,
    lookX: 6.0,
    lookZ: 48.0,
    msg: '⚡ 星光传送抵达【南区 · 1034米极光巨龙过山车站台】！按 E 立即登车挑战 360° 大回环！',
  },
  teleport_ferris: {
    x: -44.5,
    z: 25.0,
    lookX: -58.0,
    lookZ: 32.0,
    msg: '⚡ 星光传送抵达【西南 · 42米奶龙全息电子屏摩天轮观景湾】！按 E 坐进零遮挡球舱！',
  },
  teleport_carousel: {
    x: 44.0,
    z: 23.5,
    lookX: 56.0,
    lookZ: 30.0,
    msg: '⚡ 星光传送抵达【东南 · 皇家巴洛克旋转木马冬青花园】！按 E 骑上高头白马！',
  },
  teleport_lake: {
    x: -35.5,
    z: -28.0,
    lookX: -56.0,
    lookZ: -28.0,
    msg: '⚡ 星光传送抵达【西北 · 38米镜面极光大冰湖栈桥】！滑上冰面按 C 施展花滑旋转！',
  },
  teleport_village: {
    x: 43.0,
    z: -19.5,
    lookX: 52.0,
    lookZ: -23.0,
    msg: '⚡ 星光传送抵达【东北 · 北欧雪屋篝火圣诞市集】！探索热可可木亭与星愿盲盒！',
  },
};

function teleportPlayerToZone(teleportKey) {
  const dest = TELEPORT_DESTINATIONS[teleportKey];
  if (!dest) return;
  if (activeRideMode !== 'none') disembarkRide(true);
  if (activeCamMode !== 'player') switchCamMode('player');

  const gy = sampleGroundHeight(dest.x, dest.z, 0.45, true);
  playerGroup.position.set(dest.x, gy, dest.z);
  playerState.smoothGroundY = gy;
  playerState.jumpOffset = 0;
  playerState.velY = 0;
  playerState.onGround = true;

  const faceYaw = Math.atan2(dest.lookX - dest.x, dest.lookZ - dest.z);
  playerGroup.rotation.y = faceYaw;
  // 相机位于角色身后，正对目标地标 (camPos = focus + sin(yaw), cos(yaw) => yaw = faceYaw + PI)
  playerCam.targetYaw = faceYaw + Math.PI;
  playerCam.yaw = playerCam.targetYaw;
  playerCam.targetPitch = -0.10;

  musicBox.playLanternWishChime();
  if (gameplay) {
    gameplay.spawnRainbowBurst(new THREE.Vector3(dest.x, gy + 1.1, dest.z), 28, 'rainbow', 1.25);
  }
  showWishToast(dest.msg);
}

function findNearestRideToPlayer() {
  const px = playerGroup.position.x;
  const pz = playerGroup.position.z;
  let best = null;
  let bestDist = Infinity;
  for (let i = 0; i < NEAR_RIDE_ITEMS.length; i++) {
    const item = NEAR_RIDE_ITEMS[i];
    let rx = 0;
    let rz = 0;
    if (item.type === 'train') {
      rx = wonderlandFX.trainEntry.x;
      rz = wonderlandFX.trainEntry.z;
    } else if (item.type === 'coaster') {
      rx = parkRides.coasterStation.x;
      rz = parkRides.coasterStation.z;
    } else if (item.type === 'ferris') {
      rx = parkRides.ferrisEntry.x;
      rz = parkRides.ferrisEntry.z;
    } else {
      rx = parkRides.carouselEntry.x;
      rz = parkRides.carouselEntry.z;
    }
    const d = Math.hypot(px - rx, pz - rz);
    if (d <= item.range && d < bestDist) {
      bestDist = d;
      best = { ...item, dist: d };
    }
  }
  return best;
}

function findNearestBubbleMachineToPlayer(maxRange = 4.6) {
  if (!wonderlandFX || !wonderlandFX.bubbleMachines) return null;
  const px = playerGroup.position.x;
  const pz = playerGroup.position.z;
  let best = null;
  let bestDist = Infinity;
  for (let i = 0; i < wonderlandFX.bubbleMachines.length; i++) {
    const bm = wonderlandFX.bubbleMachines[i];
    const d = Math.hypot(px - bm.x, pz - bm.z);
    if (d <= maxRange && d < bestDist) {
      bestDist = d;
      best = { machine: bm, dist: d };
    }
  }
  return best;
}

// 预缓存超轻量隐形代理数组（共约 15 个低模包围体，彻底告别扫描数万三角面造成的鼠标移动卡顿！）
let interactionTargetCache = [];
const convoyTargetSet = new Set();
const cozyStoryTargetSet = new Set();
function rebuildInteractionTargetCache() {
  convoyTargetSet.clear();
  for (const o of clickableConvoyObjects) convoyTargetSet.add(o);
  cozyStoryTargetSet.clear();
  const cozyMeshes = cozyStory ? cozyStory.clickableMeshes : [];
  for (const o of cozyMeshes) cozyStoryTargetSet.add(o);
  interactionTargetCache = [...rideHitMap.keys(), ...clickableConvoyObjects, ...cozyMeshes];
}

const interactRaycaster = new THREE.Raycaster();
interactRaycaster.far = 88;
const ndcTmp = new THREE.Vector2();
let hoveredInteraction = null;
let lastHoverCheckX = -999;
let lastHoverCheckY = -999;

function evaluateInteractionAtNDC(nx, ny) {
  ndcTmp.set(nx, ny);
  interactRaycaster.setFromCamera(ndcTmp, camera);

  // 优先检测 22m 圣树拍立得照片与树下星光祝福礼盒
  if (treeMagic) {
    const tmHit = treeMagic.intersectInteractive(interactRaycaster);
    if (tmHit && tmHit.distance < 82) {
      return tmHit;
    }
  }

  // 开场星河相册或粒子展开阶段，周边园区尚未展开，仅响应圣诞树照片互动！
  if (genesisDirector && genesisDirector.active) return null;

  if (interactionTargetCache.length === 0) return null;
  const hits = interactRaycaster.intersectObjects(interactionTargetCache, false);
  if (hits.length > 0) {
    const obj = hits[0].object;
    if (cozyStoryTargetSet.has(obj) && hits[0].distance < 72) {
      return {
        kind: 'cozy_story',
        mesh: obj,
        label: cozyStory ? cozyStory.getHoverLabel(obj) : '✨ 点击温馨互动',
      };
    }
    if (rideHitMap.has(obj) && hits[0].distance < 78) {
      return { kind: 'ride', ride: rideHitMap.get(obj) };
    }
    if (convoyTargetSet.has(obj) && hits[0].distance < 85) {
      const meta = convoyHitMetaMap.get(obj);
      return {
        kind: 'convoy',
        point: hits[0].point,
        convoyKind: meta ? meta.kind : 'santa',
        greeterRef: meta ? meta.ref : null,
      };
    }
  }
  return null;
}

const _convoyLaunchA = new THREE.Vector3();
const _convoyLaunchB = new THREE.Vector3();
let pointerDownXY = { x: 0, y: 0 };

renderer.domElement.addEventListener('pointerup', (e) => {
  if (e.button !== 0) return;
  const clickAp = toAppCoords(e.clientX, e.clientY);
  if (!freeLookLocked && Math.hypot(clickAp.x - pointerDownXY.x, clickAp.y - pointerDownXY.y) > 9) return;

  // 处于篝火直控烤棉花糖或摩天轮穿环飞翼弹射状态时，左键轻点优先抛起品尝 / 发射飞翼心愿箭（避免准星对准摩天轮圆心点击时误触发乘骑摩天轮！）
  if (cozyStory && cozyStory.isStageActive() && cozyStory.handleStagePointerUp(0)) {
    return;
  }

  const clickNDC = freeLookLocked ? { x: 0, y: 0 } : toAppNDC(e.clientX, e.clientY);
  const nx = clickNDC.x;
  const ny = clickNDC.y;
  const target = evaluateInteractionAtNDC(nx, ny);
  if (target) {
    if (target.kind === 'tree_photo' && treeMagic) {
      treeMagic.openLightbox(target.index);
      return;
    }
    if (target.kind === 'blessing_gift' && treeMagic) {
      musicBox.playLanternWishChime();
      treeMagic.openBlessingOverlay({ stageGreeting: false });
      return;
    }
    if (target.kind === 'cozy_story' && cozyStory) {
      cozyStory.tryHandleRayHit(target.mesh, {
        playerPos: playerGroup.position,
        hero,
        plazaGreeterRefs,
        partySnowmen,
      });
      return;
    }
    if (target.kind === 'ride') {
      if (target.ride === 'bubble_machine') {
        toggleBubbleShow();
      } else if (target.ride.startsWith('teleport_')) {
        teleportPlayerToZone(target.ride);
      } else {
        boardRide(target.ride);
      }
    } else if (target.kind === 'convoy') {
      if (cozyStory && target.greeterRef && target.convoyKind === 'snowman') {
        cozyStory.executeCozyInteraction(
          { type: 'dress_snowman', targetSnowman: target.greeterRef },
          { playerPos: playerGroup.position, hero, plazaGreeterRefs, partySnowmen }
        );
        return;
      }
      if (
        cozyStory &&
        target.greeterRef &&
        (target.convoyKind === 'reindeer' || target.convoyKind === 'moose')
      ) {
        cozyStory.executeCozyInteraction(
          { type: 'ride_deer', targetDeer: target.greeterRef },
          { playerPos: playerGroup.position, hero, plazaGreeterRefs, partySnowmen }
        );
        return;
      }
      musicBox.playSleighBellBurst();
      if (target.greeterRef) {
        target.greeterRef.cheerTimer = 2.2;
      }
      if (gameplay && target.point) {
        gameplay.spawnRainbowBurst(target.point, 26, 'gold', 1.2);
      }
      const bx = target.point ? target.point.x : 0;
      const bz = target.point ? target.point.z : 2.0;
      _convoyLaunchA.set(bx - 3.2, 1.2, bz - 2.2);
      _convoyLaunchB.set(bx + 3.2, 1.2, bz - 2.2);
      if (target.convoyKind === 'moose') {
        fireworkManager.launchShell(_convoyLaunchA, 8, true, 46);
        fireworkManager.launchShell(_convoyLaunchB, 3, true, 50);
        showWishToast('🦌 叮咚！北欧阔角驼鹿欢快扬起前蹄，抖响铜铃为你点亮双子极光礼花！');
      } else if (target.convoyKind === 'reindeer' || target.convoyKind === 'flying_reindeer') {
        fireworkManager.launchShell(_convoyLaunchA, 8, true, 46);
        fireworkManager.launchShell(_convoyLaunchB, 7, true, 50);
        showWishToast('🦌 叮铃铃！北极白胸小驯鹿向你欢跳致意，点亮高空璀璨星芒礼花！');
      } else {
        if (cozyStory && target.greeterRef) {
          cozyStory.executeCozyInteraction(
            { type: 'greet_santa', targetSanta: target.greeterRef },
            { playerPos: playerGroup.position, hero, plazaGreeterRefs, partySnowmen }
          );
        } else {
          showWishToast('🎅 Ho Ho Ho！圣诞老人向你挥手祝福，点亮高空浪漫心星礼花！');
        }
        fireworkManager.launchShell(_convoyLaunchA, 7, true, 44);
        fireworkManager.launchShell(_convoyLaunchB, 8, true, 48);
      }
    }
    return;
  }

  // 处于篝火直控烤棉花糖或摩天轮穿环飞翼弹射状态时，左键轻点画面直接抛起品尝 / 发射飞翼心愿箭！
  if (cozyStory && cozyStory.isStageActive() && cozyStory.handleStagePointerUp(0)) {
    return;
  }

  // 左键直接点戳半空中飘浮的七彩大肥皂泡：无需开启雪球模式，指哪戳哪清脆啵啵音阶连击！
  if (wonderlandFX && wonderlandFX.bubbleActiveCount > 0 && !freeLookLocked) {
    const pNdc = toAppNDC(e.clientX, e.clientY);
    ndcTmp.set(pNdc.x, pNdc.y);
    interactRaycaster.setFromCamera(ndcTmp, camera);
    const popped = wonderlandFX.popBubbleAlongRay(
      interactRaycaster.ray.origin,
      interactRaycaster.ray.direction,
      tmpWorldPt
    );
    if (popped > 0 && gameplay) {
      gameplay.notifyManualBubblePop(tmpWorldPt, popped);
      return;
    }
  }

  // 开启【雪球连投模式】时，左键轻点空处/雪人/大泡泡即刻指哪打哪投出雪球！
  if (gameplay && gameplay.snowballAimMode) {
    firePlayerSnowballAtScreen(e.clientX, e.clientY);
  }
});

// ============================================================================
// 8. 键盘操控（ESC 呼出鼠标、E 上下车、F 快捷放烟花、WASD 移动、Space 跳跃）
// ============================================================================
const inputState = {
  forward: false,
  backward: false,
  left: false,
  right: false,
  sprint: false,
};

const KEY_MAP = {
  KeyW: 'forward',
  ArrowUp: 'forward',
  KeyS: 'backward',
  ArrowDown: 'backward',
  KeyA: 'left',
  ArrowLeft: 'left',
  KeyD: 'right',
  ArrowRight: 'right',
  ShiftLeft: 'sprint',
  ShiftRight: 'sprint',
};

window.addEventListener('keydown', (e) => {
  if (cozyStory && cozyStory.isStageActive()) {
    if (cozyStory.handleStageKeyDown(e)) return;
  }
  if (e.code === 'Escape') {
    if (document.pointerLockElement === renderer.domElement) {
      document.exitPointerLock();
    }
    return;
  }

  if (document.querySelector('.tm-modal.show')) return;
  if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;

  if (cozyStory && cozyStory.isStageActive()) {
    if (e.code === 'KeyE') {
      cozyStory.closeStage();
      return;
    }
    if (KEY_MAP[e.code] && KEY_MAP[e.code] !== 'sprint') {
      cozyStory.closeStage();
    }
  }

  if (e.code === 'KeyT') {
    if (treeMagic) treeMagic.toggleScatter(undefined, Boolean(genesisDirector && genesisDirector.active));
    return;
  }

  if (e.code === 'KeyM') {
    if (genesisDirector && genesisDirector.active) return;
    if (treeMagic) {
      musicBox.playLanternWishChime();
      treeMagic.closeBlessingOverlay();
      treeMagic.openBlessingEditor();
    }
    return;
  }

  // 开场相册阶段仅保留圣树散开(T)、祝福(M)与手势/照片操作，待全园展开后再启用游乐设施快捷键
  if (genesisDirector && genesisDirector.active) return;

  if (e.code === 'KeyV') {
    if (document.pointerLockElement === renderer.domElement) {
      document.exitPointerLock();
    } else if (renderer.domElement.requestPointerLock) {
      try {
        const p = renderer.domElement.requestPointerLock();
        if (p && p.catch) p.catch(() => {});
      } catch (_) {}
    }
    return;
  }

  if (e.code === 'KeyE') {
    if (activeRideMode !== 'none') {
      disembarkRide();
    } else {
      const nearCozy = cozyStory
        ? cozyStory.findNearestCozyInteraction(playerGroup.position, plazaGreeterRefs, partySnowmen)
        : null;
      const nearBubble = findNearestBubbleMachineToPlayer();
      const nearRide = findNearestRideToPlayer();

      // 按最近物理距离智能响应温馨剧情互动、泡泡机或游乐设施！
      const dCozy = nearCozy ? nearCozy.dist : Infinity;
      const dBub = nearBubble ? nearBubble.dist : Infinity;
      const dRide = nearRide ? nearRide.dist : Infinity;

      if (nearCozy && dCozy <= dBub + 0.6 && dCozy <= dRide + 0.8) {
        cozyStory.executeCozyInteraction(nearCozy, {
          playerPos: playerGroup.position,
          hero,
          plazaGreeterRefs,
          partySnowmen,
        });
      } else if (nearBubble && dBub <= dRide) {
        if (hero) hero.play('wave');
        toggleBubbleShow();
      } else if (nearRide) {
        boardRide(nearRide.type);
      } else {
        showWishToast('💡 走近小驯鹿/小雪人/篝火热可可/心愿邮筒/泡泡机/游乐设施按 E 即可开启温馨互动！');
      }
    }
    return;
  }

  if (e.code === 'KeyF') {
    toggleFireworkShow();
    return;
  }

  if (e.code === 'KeyL') {
    toggleSkyLanternShow();
    return;
  }

  if (e.code === 'KeyQ') {
    if (activeCamMode !== 'player' && activeRideMode === 'none') switchCamMode('player');
    if (activeRideMode === 'none' && cozyStory && cozyStory.hasKickableSnowball()) {
      camForward.set(-Math.sin(playerCam.yaw), 0, -Math.cos(playerCam.yaw)).normalize();
      cozyStory.kickActiveSnowball(camForward, hero);
      return;
    }
    firePlayerSnowballAtScreen();
    return;
  }

  if (e.code === 'KeyR') {
    gameplay.triggerSpecialAction({
      activeRideMode,
      activeFerrisCabin: parkRides.ferrisCabins[activeFerrisCabinIdx] || parkRides.ferrisCabins[0],
      playerPos: playerGroup.position,
      playerYaw: playerGroup.rotation.y,
      plazaGreeterRefs,
      partySnowmen,
      hero,
    });
    if (cozyStory && activeRideMode !== 'none') {
      cozyStory.notifyExternalWishLanternReleased(camera.position);
    }
    return;
  }

  if (e.code === 'KeyC') {
    if (activeRideMode === 'none' && playerState.onGround) {
      if (
        playerState.onSkatingPond &&
        gameplay.triggerFigureSkatingSpin(true, hero, playerGroup.position)
      ) {
        return;
      }
      if (hero) {
        hero.play('cheer');
        musicBox.playSleighBellBurst();
      }
    }
    return;
  }

  if (e.code === 'Space') {
    e.preventDefault();
    if (activeRideMode === 'reindeer') {
      mountedDeer.spaceHeld = true;
      return;
    }
    if (activeRideMode !== 'none') {
      disembarkRide();
      return;
    }
    if (activeCamMode !== 'player') switchCamMode('player');
    if (playerState.onGround) {
      playerState.velY = playerState.onSkatingPond ? 7.1 : 6.6;
      playerState.onGround = false;
      playerState.airJumpsUsed = 0;
      if (playerState.onSkatingPond && gameplay && playerState.currentSpeed > 1.1) {
        gameplay.triggerFigureSkatingSpin(true, hero, playerGroup.position);
      } else if (hero) {
        hero.play('jump');
      }
      for (let i = 0; i < 10; i++) spawnParticle(playerGroup.position, 'footstep');
    } else if (gameplay && gameplay.unlockedDoubleJump && playerState.airJumpsUsed < 1) {
      playerState.velY = 7.4;
      playerState.airJumpsUsed = 1;
      if (hero) hero.play('jump');
      musicBox.playSleighBellBurst();
      gameplay.spawnRainbowBurst(playerGroup.position, 22, 'rainbow', 1.15);
      showWishToast('🦌 二段凌空飞跃！');
    }
    return;
  }

  const action = KEY_MAP[e.code];
  if (action) {
    if (['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) e.preventDefault();
    inputState[action] = true;
    if (activeRideMode === 'none' && activeCamMode !== 'player' && action !== 'sprint') {
      switchCamMode('player');
    }
  }
});

window.addEventListener('keyup', (e) => {
  if (e.code === 'Space' && mountedDeer.spaceHeld) {
    mountedDeer.spaceHeld = false;
  }
  if (cozyStory && cozyStory.handleStageKeyUp(e)) return;
  const action = KEY_MAP[e.code];
  if (action) inputState[action] = false;
});

window.addEventListener('blur', () => {
  mountedDeer.spaceHeld = false;
  Object.keys(inputState).forEach((k) => {
    inputState[k] = false;
  });
  isDraggingOrbit = false;
});

// ============================================================================
// 9. UI 面板事件绑定（精简版纯净功能栏）
// ============================================================================
const btnFireworks = document.getElementById('btn-fireworks');
const fireworksLabel = document.getElementById('fireworks-label');
function toggleFireworkShow() {
  const on = fireworkManager.toggleShow();
  btnFireworks.classList.toggle('active', on);
  fireworksLabel.textContent = on ? '烟花秀：开启中' : '开启漫天烟花';
  if (on) {
    musicBox.playSleighBellBurst();
    showWishToast('🎆 漫天烟花秀已开启！全园夜空将持续绚丽绽放（再点按钮或按 F 关闭）');
    // pitch < 0 表示镜头微微上仰，自动微抬视角即可把 40~80m 漫天高空烟花、42m摩天轮与圣树同框尽收眼底！
    if (activeCamMode === 'player' && playerCam.targetPitch > -0.17) {
      playerCam.targetPitch = -0.18;
    }
  } else {
    showWishToast('🌙 漫天烟花秀已关闭，夜空恢复静谧极光');
  }
}
btnFireworks.addEventListener('click', toggleFireworkShow);

const btnLanterns = document.getElementById('btn-lanterns');
const lanternsLabel = document.getElementById('lanterns-label');
function toggleSkyLanternShow() {
  const on = wonderlandFX.toggleSkyLanterns();
  if (btnLanterns) btnLanterns.classList.toggle('active', on);
  if (lanternsLabel) lanternsLabel.textContent = on ? '许愿星灯：开启' : '许愿星灯：已关';
  showWishToast(
    on
      ? '🏮 72盏浮空许愿孔明星灯冉冉升入极光夜空！'
      : '🌙 已收起浮空许愿星灯，尽享纯粹北极光天幕'
  );
}
if (btnLanterns) {
  btnLanterns.addEventListener('click', toggleSkyLanternShow);
}

function toggleBubbleShow() {
  const on = wonderlandFX.toggleBubbles();
  addCameraTrauma(0.18);
  if (on) {
    musicBox.playBubblePopBurst();
    showWishToast('🔮 奇幻巨型泡泡机已开启！漫天七彩流光大泡泡随风飘舞（走近机器按 E 或点击机器可关闭）');
  } else {
    showWishToast('🌙 巨型泡泡机已关闭吹泡，漂浮的泡泡将自然轻柔消散');
  }
}

const btnSnow = document.getElementById('btn-snow');
const snowIcon = document.getElementById('snow-icon');
const snowLabel = document.getElementById('snow-label');

function applySnowMode(mode, notify = true) {
  snowMode = mode;
  document.querySelectorAll('#snow-pills .pill-item').forEach((p) => {
    p.classList.toggle('active', p.dataset.snow === mode);
  });
  if (mode === 'off') {
    snowActiveRatio = 0.0;
    targetSnowOpacity = 0.0;
    btnSnow.classList.remove('snow-on');
    snowIcon.textContent = '🌙';
    snowLabel.textContent = '下雪：已停';
    if (notify) showWishToast('🌙 夜空放晴，漫天冰晶飘雪已停歇');
  } else if (mode === 'normal') {
    snowActiveRatio = 0.54;
    snowSpeedFactor = 1.0;
    targetSnowOpacity = 0.86;
    btnSnow.classList.add('snow-on');
    snowIcon.textContent = '❄️';
    snowLabel.textContent = '下雪：开启';
    if (notify) showWishToast('❄️ 六角冰晶雪花轻柔飘落');
  } else if (mode === 'blizzard') {
    snowActiveRatio = 1.0;
    snowSpeedFactor = 1.72;
    targetSnowOpacity = 0.96;
    btnSnow.classList.add('snow-on');
    snowIcon.textContent = '🌨️';
    snowLabel.textContent = '下雪：瑞雪纷飞';
    if (notify) showWishToast('🌨️ 漫天六角鹅毛瑞雪纷飞！');
  }
  snowMat.uniforms.uActiveRatio.value = snowActiveRatio;
  snowMat.uniforms.uSpeedFactor.value = snowSpeedFactor;
}

btnSnow.addEventListener('click', () => applySnowMode(snowMode === 'off' ? 'normal' : 'off', true));
document.getElementById('snow-pills').addEventListener('click', (e) => {
  const pill = e.target.closest('.pill-item');
  if (pill) applySnowMode(pill.dataset.snow, true);
});

const musicBox = new CelestaMusicBox();
let flightProgress = 0.06;
let flightSpeedMultiplier = 1.0;

const giftScoreTextEl = document.getElementById('hud-gift-score');
const comboBadgeEl = document.getElementById('hud-combo-badge');
const btnSnowball = document.getElementById('btn-snowball');
const snowballLabel = document.getElementById('snowball-label');

const gameplay = new InteractiveParkGameplay({
  scene,
  pbrTextures,
  wonderlandFX,
  fireworkManager,
  musicBox,
  sampleGroundHeight,
  showToast: showWishToast,
  deferBuild: true,
  onJuiceImpulse: (amt) => addCameraTrauma(amt),
  onHudUpdate: (st) => {
    if (giftScoreTextEl) {
      giftScoreTextEl.textContent = `${st.gifts}/${st.giftTotal}`;
    }
    if (comboBadgeEl) {
      if (st.combo >= 2) {
        comboBadgeEl.textContent = `🔥 连击 ×${st.combo}`;
        comboBadgeEl.classList.add('visible');
        comboBadgeEl.animate?.(
          [
            { transform: 'scale(1.26)' },
            { transform: 'scale(0.96)' },
            { transform: 'scale(1.0)' },
          ],
          { duration: 210, easing: 'cubic-bezier(0.22, 1.4, 0.36, 1)' }
        );
      } else {
        comboBadgeEl.classList.remove('visible');
      }
    }
    if (btnSnowball) btnSnowball.classList.toggle('active', st.snowballMode);
    if (snowballLabel) snowballLabel.textContent = st.snowballMode ? '雪球连投中' : '扔雪球 (Q)';
  },
});

const cozyStory = new CozyChristmasStoryDirector({
  scene,
  camera,
  pbrTextures,
  sampleGroundHeight,
  gameplay,
  wonderlandFX,
  fireworkManager,
  musicBox,
  showToast: showWishToast,
  onJuiceImpulse: (amt) => addCameraTrauma(amt),
  onTeleportRequest: (tpKey) => teleportPlayerToZone(tpKey),
  onOpenBlessingEditor: () => {
    if (treeMagic) {
      treeMagic.closeBlessingOverlay();
      treeMagic.openBlessingEditor();
    }
  },
  onApplyCustomBlessing: (wishText) => {
    if (treeMagic && wishText) {
      treeMagic.saveBlessingText({ title: wishText });
      treeMagic.closeBlessingOverlay();
      treeMagic.openBlessingOverlay({ stageGreeting: false });
    }
  },
  onCameraGuideTo: (targetVec) => {
    if (activeRideMode !== 'none') disembarkRide(true);
    if (activeCamMode !== 'player') switchCamMode('player');
    const faceYaw = Math.atan2(targetVec.x - playerGroup.position.x, targetVec.z - playerGroup.position.z);
    playerGroup.rotation.y = faceYaw;
    playerCam.targetYaw = faceYaw + Math.PI;
    playerCam.targetPitch = -0.10;
  },
  onFrameThirdPersonPlay: ({ playerX, playerZ, faceX, faceZ, camYaw, camPitch, camDist }) => {
    if (activeRideMode !== 'none') disembarkRide(true);
    if (activeCamMode !== 'player') switchCamMode('player');
    const gy = sampleGroundHeight(playerX, playerZ, 0.45, true);
    playerGroup.position.set(playerX, gy, playerZ);
    playerState.smoothGroundY = gy;
    playerState.currentSpeed = 0;
    const faceYaw = Math.atan2(faceX - playerX, faceZ - playerZ);
    playerGroup.rotation.set(0, faceYaw, 0);
    if (Number.isFinite(camYaw)) playerCam.targetYaw = camYaw;
    if (Number.isFinite(camPitch)) playerCam.targetPitch = camPitch;
    if (Number.isFinite(camDist)) playerCam.targetDistance = camDist;
  },
  onMountReindeer: (deerRef) => mountPlazaReindeer(deerRef),
  onFinaleAuroraCelebration: () => {
    applyAuroraThemeByKey('golden');
    if (!wonderlandFX.lanternsVisible) {
      toggleSkyLanternShow();
    }
    if (treeMagic) {
      treeMagic.openBlessingOverlay({ stageGreeting: false });
    }
    if (activeCamMode === 'player' && playerCam.targetPitch > -0.16) {
      playerCam.targetPitch = -0.18;
    }
  },
});
window.__cozyStory = cozyStory;

const _snowballOrigin = new THREE.Vector3();
const _snowballDir = new THREE.Vector3();

function firePlayerSnowballAtScreen(clientX = null, clientY = null) {
  if (activeRideMode !== 'none' && activeRideMode !== 'ferris') return;
  if (clientX !== null && clientY !== null && !freeLookLocked) {
    const pNdc = toAppNDC(clientX, clientY);
    ndcTmp.set(pNdc.x, pNdc.y);
    interactRaycaster.setFromCamera(ndcTmp, camera);
    _snowballDir.copy(interactRaycaster.ray.direction);
  } else {
    camera.getWorldDirection(_snowballDir);
  }
  if (activeRideMode === 'ferris') {
    _snowballOrigin.copy(camera.position).addScaledVector(_snowballDir, 0.75);
    _snowballOrigin.y -= 0.14;
  } else {
    _snowballOrigin.set(
      playerGroup.position.x,
      playerGroup.position.y + 1.25,
      playerGroup.position.z
    );
    _snowballOrigin.addScaledVector(_snowballDir, 0.55);
  }
  gameplay.throwSnowball(_snowballOrigin, _snowballDir, hero);
}

if (btnSnowball) {
  btnSnowball.addEventListener('click', () => {
    const on = gameplay.toggleSnowballMode();
    firePlayerSnowballAtScreen();
    showWishToast(
      on
        ? '❄️ 已开启【雪球连投模式】！左键点击画面任意目标（雪人/大泡泡/金铃铛/盲盒）或按 Q 键投掷！'
        : '✨ 已关闭左键连投模式（随时按 Q 键仍可快捷投出雪球）'
    );
  });
}

const btnMusic = document.getElementById('btn-music');
const musicLabel = document.getElementById('music-label');
function syncMusicButtonUI(playing) {
  if (btnMusic) btnMusic.classList.toggle('active', Boolean(playing));
  if (musicLabel) musicLabel.textContent = playing ? '圣诞歌：开' : '圣诞歌：关';
}
musicBox.startAutoPlay();
syncMusicButtonUI(musicBox.isPlaying);
btnMusic.addEventListener('click', () => {
  const playing = musicBox.toggle();
  syncMusicButtonUI(playing);
});

const controlPanel = document.getElementById('control-panel');
document.getElementById('btn-toggle-panel').addEventListener('click', () => {
  controlPanel.classList.toggle('collapsed');
});

function applyAuroraThemeByKey(themeKey) {
  const theme = AURORA_THEMES[themeKey];
  if (!theme) return;
  currentAuroraThemeKey = themeKey;
  document.querySelectorAll('#theme-pills .pill-item').forEach((b) => {
    b.classList.toggle('active', b.dataset.theme === themeKey);
  });
  auroraUniforms.uColorA.value.copy(theme.colA);
  auroraUniforms.uColorB.value.copy(theme.colB);
  auroraUniforms.uColorC.value.copy(theme.colC);
  auroraUniforms.uSkyTop.value.copy(theme.skyTop);
  auroraUniforms.uSkyHorizon.value.copy(theme.skyHorizon);
  keyDirLight.color.copy(theme.colA).lerp(new THREE.Color(0xfff4ea), 0.80);
}

document.getElementById('theme-pills').addEventListener('click', (e) => {
  const btn = e.target.closest('.pill-item');
  if (!btn) return;
  applyAuroraThemeByKey(btn.dataset.theme);
});

// 手机端【☰ 更多玩法】折叠抽屉、点击悬浮提示上下车与双拇指虚拟摇杆控制
const btnMobileMore = document.getElementById('btn-mobile-more');
const mobileMoreLabel = document.getElementById('mobile-more-label');
if (btnMobileMore) {
  btnMobileMore.addEventListener('click', () => {
    const exp = document.body.classList.toggle('mobile-actions-expanded');
    btnMobileMore.classList.toggle('active', exp);
    if (mobileMoreLabel) mobileMoreLabel.textContent = exp ? '收起' : '更多玩法';
  });
}

if (ridePromptEl) {
  ridePromptEl.addEventListener('click', () => {
    if (activeRideMode !== 'none') {
      disembarkRide();
    } else {
      const nearCozy = cozyStory
        ? cozyStory.findNearestCozyInteraction(playerGroup.position, plazaGreeterRefs, partySnowmen)
        : null;
      const nearBubble = findNearestBubbleMachineToPlayer();
      const near = findNearestRideToPlayer();
      const dCozy = nearCozy ? nearCozy.dist : Infinity;
      const dBub = nearBubble ? nearBubble.dist : Infinity;
      const dRide = near ? near.dist : Infinity;

      if (nearCozy && dCozy <= dBub + 0.6 && dCozy <= dRide + 0.8) {
        cozyStory.executeCozyInteraction(nearCozy, {
          playerPos: playerGroup.position,
          hero,
          plazaGreeterRefs,
          partySnowmen,
        });
      } else if (nearBubble && dBub <= dRide) {
        if (hero) hero.play('wave');
        toggleBubbleShow();
      } else if (near) {
        boardRide(near.type);
      } else if (playerState.onSkatingPond && gameplay) {
        gameplay.triggerFigureSkatingSpin(true, hero, playerGroup.position);
      } else if (gameplay) {
        gameplay.triggerSpecialAction({
          activeRideMode,
          activeFerrisCabin: parkRides.ferrisCabins[activeFerrisCabinIdx] || parkRides.ferrisCabins[0],
          playerPos: playerGroup.position,
          playerYaw: playerGroup.rotation.y,
          plazaGreeterRefs,
          partySnowmen,
          hero,
        });
      }
    }
  });
}

const touchMoveVec = { x: 0, y: 0, mag: 0, active: false, sprint: false };
const joyZoneEl = document.getElementById('touch-joystick');
const joyKnobEl = document.getElementById('touch-joystick-knob');
if (joyZoneEl && joyKnobEl) {
  let joyPtrId = null;
  const maxR = 34;
  const updateJoy = (clientX, clientY) => {
    const joyCenter = getElementAppCenter(joyZoneEl);
    const ap = toAppCoords(clientX, clientY);
    let dx = ap.x - joyCenter.x;
    let dy = ap.y - joyCenter.y;
    const dist = Math.hypot(dx, dy);
    const clamped = Math.min(maxR, dist);
    if (dist > 0.001) {
      dx = (dx / dist) * clamped;
      dy = (dy / dist) * clamped;
    }
    joyKnobEl.style.transform = `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px)`;
    const norm = clamped / maxR;
    touchMoveVec.x = dx / maxR;
    touchMoveVec.y = -dy / maxR; // 向上推为 +1 前进
    touchMoveVec.mag = norm;
    touchMoveVec.active = norm > 0.08;
    touchMoveVec.sprint = norm > 0.78;
    if (touchMoveVec.active && activeRideMode === 'none' && activeCamMode !== 'player') {
      switchCamMode('player');
    }
  };
  const resetJoy = () => {
    joyPtrId = null;
    joyKnobEl.style.transform = 'translate(0px, 0px)';
    touchMoveVec.x = 0;
    touchMoveVec.y = 0;
    touchMoveVec.mag = 0;
    touchMoveVec.active = false;
    touchMoveVec.sprint = false;
  };
  joyZoneEl.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    joyPtrId = e.pointerId;
    try { joyZoneEl.setPointerCapture(e.pointerId); } catch (_err) {}
    updateJoy(e.clientX, e.clientY);
  });
  joyZoneEl.addEventListener('pointermove', (e) => {
    if (e.pointerId !== joyPtrId) return;
    e.stopPropagation();
    updateJoy(e.clientX, e.clientY);
  });
  joyZoneEl.addEventListener('pointerup', (e) => {
    if (e.pointerId === joyPtrId) resetJoy();
  });
  joyZoneEl.addEventListener('pointercancel', (e) => {
    if (e.pointerId === joyPtrId) resetJoy();
  });
}

const touchJumpBtn = document.getElementById('touch-btn-jump');
if (touchJumpBtn) {
  touchJumpBtn.addEventListener('pointerdown', () => {
    if (activeRideMode === 'reindeer') {
      mountedDeer.spaceHeld = true;
    }
  });
  const releaseTouchFly = () => {
    if (activeRideMode === 'reindeer') mountedDeer.spaceHeld = false;
  };
  touchJumpBtn.addEventListener('pointerup', releaseTouchFly);
  touchJumpBtn.addEventListener('pointercancel', releaseTouchFly);

  touchJumpBtn.addEventListener('click', () => {
    if (activeRideMode === 'reindeer') return;
    if (activeRideMode !== 'none') {
      disembarkRide();
      return;
    }
    if (activeCamMode !== 'player') switchCamMode('player');
    if (playerState.onGround) {
      playerState.velY = playerState.onSkatingPond ? 7.1 : 6.6;
      playerState.onGround = false;
      playerState.airJumpsUsed = 0;
      if (playerState.onSkatingPond && gameplay && playerState.currentSpeed > 1.1) {
        gameplay.triggerFigureSkatingSpin(true, hero, playerGroup.position);
      } else if (hero) {
        hero.play('jump');
      }
      for (let i = 0; i < 10; i++) spawnParticle(playerGroup.position, 'footstep');
    } else if (gameplay && gameplay.unlockedDoubleJump && playerState.airJumpsUsed < 1) {
      playerState.velY = 7.4;
      playerState.airJumpsUsed = 1;
      if (hero) hero.play('jump');
      musicBox.playSleighBellBurst();
      gameplay.spawnRainbowBurst(playerGroup.position, 22, 'rainbow', 1.15);
      showWishToast('🦌 二段凌空飞跃！');
    }
  });
}

const touchSnowballBtn = document.getElementById('touch-btn-snowball');
if (touchSnowballBtn) {
  touchSnowballBtn.addEventListener('click', () => {
    if (activeCamMode !== 'player' && activeRideMode === 'none') switchCamMode('player');
    if (activeRideMode === 'none' && cozyStory && cozyStory.hasKickableSnowball()) {
      camForward.set(-Math.sin(playerCam.yaw), 0, -Math.cos(playerCam.yaw)).normalize();
      cozyStory.kickActiveSnowball(camForward, hero);
      return;
    }
    firePlayerSnowballAtScreen();
  });
}

const sliderSpeed = document.getElementById('slider-speed');
const valSpeed = document.getElementById('val-speed');
sliderSpeed.addEventListener('input', () => {
  flightSpeedMultiplier = parseFloat(sliderSpeed.value);
  valSpeed.textContent = `${flightSpeedMultiplier.toFixed(1)}x`;
});

const sliderBloom = document.getElementById('slider-bloom');
const valBloom = document.getElementById('val-bloom');
if (sliderBloom && valBloom) {
  sliderBloom.value = bloomPass.strength.toFixed(2);
  valBloom.textContent = bloomPass.strength.toFixed(2);
  sliderBloom.addEventListener('input', () => {
    bloomPass.strength = parseFloat(sliderBloom.value);
    valBloom.textContent = bloomPass.strength.toFixed(2);
  });
}

const cameraDockEl = document.getElementById('camera-dock');
let _lastDockSwitchMs = 0;
const handleCameraDockActivate = (e) => {
  const btn = e.target && e.target.closest ? e.target.closest('.cam-btn') : null;
  if (!btn) return;
  const now = performance.now();
  if (now - _lastDockSwitchMs < 140) return;
  _lastDockSwitchMs = now;
  e.stopPropagation();
  switchCamMode(btn.dataset.cam);
};
cameraDockEl.addEventListener('pointerup', handleCameraDockActivate);
cameraDockEl.addEventListener('click', handleCameraDockActivate);

// ============================================================================
// 10. 实时主循环：三大游乐设施物理运转 + 乘骑跟随 + 烟花盛典 + 角色漫游
// ============================================================================
const clock = new THREE.Clock();
const tmpPos = new THREE.Vector3();
const tmpLook = new THREE.Vector3();
const tmpTangent = new THREE.Vector3();
const tmpSide = new THREE.Vector3();
const tmpWorldPt = new THREE.Vector3();
const tmpSeatQuat = new THREE.Quaternion();
const camForward = new THREE.Vector3();
const camRight = new THREE.Vector3();
const moveDir = new THREE.Vector3();
const playerFocusPt = new THREE.Vector3();
let footstepTimer = 0;

function updateAmusementParkRides(dt, elapsed) {
  // 1) 🎡 42米圣诞花环摩天轮匀速旋转 + 轮心双层北极星反向自转 + 三色糖果霓虹跑马灯追逐呼吸 + 16 座前置悬挑球舱水平配平！
  if (parkRides.ferrisWheel) {
    const wheelAng = elapsed * 0.16;
    parkRides.ferrisWheel.rotation.z = wheelAng;
    for (const cab of parkRides.ferrisCabins) {
      cab.rotation.z = -wheelAng;
    }
    if (parkRides.ferrisLedScreen) {
      // 关键零顿挫优化：在 5.8s 粒子展开全园运镜期间保持奶龙 H.264 视频静止海报态，待运镜完全落位 320ms 后再启动硬件视频解码，彻底消除展开中途解码器抢跑顿挫！
      const shouldPlayLed =
        (!genesisDirector || !genesisDirector.active) &&
        (_unfoldFinishedAtMs === 0 || performance.now() - _unfoldFinishedAtMs > 320);
      parkRides.ferrisLedScreen.update(elapsed, shouldPlayLed);
    }
    if (parkRides.ferrisMarqueeMats) {
      for (let mi = 0; mi < parkRides.ferrisMarqueeMats.length; mi++) {
        parkRides.ferrisMarqueeMats[mi].emissiveIntensity =
          1.05 + 0.55 * (0.5 + 0.5 * Math.sin(elapsed * 5.2 - mi * 2.094));
      }
    }
    parkRides.ferrisWheel.updateMatrixWorld(true);
  }

  // 2) 🎠 18.6米大型巴洛克旋转木马转盘旋转 + 16 匹内外圈骏马顺向欢快起伏与优雅前后微仰俯摇摆！
  if (parkRides.carouselTurntable) {
    parkRides.carouselTurntable.rotation.y = elapsed * 0.56;
    for (const m of parkRides.carouselMounts) {
      const phM = elapsed * 2.7 + m.idx * 0.72;
      m.obj.position.y = m.baseY + Math.sin(phM) * 0.34;
      if (m.rockPiv) {
        m.rockPiv.rotation.x = -Math.cos(phM) * 0.032;
      }
    }
    if (parkRides.carouselMixers && parkRides.carouselMixers.length > 0) {
      const dxC = camera.position.x - parkRides.carouselEntry.x;
      const dzC = camera.position.z - parkRides.carouselEntry.z;
      const distSqC = dxC * dxC + dzC * dzC;
      if (activeRideMode === 'carousel' || distSqC < 32 * 32) {
        for (let mi = 0; mi < parkRides.carouselMixers.length; mi++) {
          parkRides.carouselMixers[mi].update(dt);
        }
      } else if (distSqC < 78 * 78 && frameCounter % 2 === 0) {
        // 远景旋转木马采用隔帧双倍步长骨骼插值，16 匹骏马骨骼 CPU 开销直降 50%！
        const dt2 = dt * 2.0;
        for (let mi = 0; mi < parkRides.carouselMixers.length; mi++) {
          parkRides.carouselMixers[mi].update(dt2);
        }
      }
    }
    parkRides.carouselTurntable.updateMatrixWorld(true);
  }

  // 3) 🎢 1034米「极光巨龙号」超刺激回环过山车：4 节流线列车 + 1000 点无万向节死锁四元数插值 + 真实重力/链条/磁刹速度动力学！
  if (parkRides.coasterPosLUT && parkRides.coasterCars.length > 0) {
    const N = parkRides.coasterFrameCount;
    const totalLen = parkRides.coasterLength;
    const posArr = parkRides.coasterPosLUT;
    const quatArr = parkRides.coasterQuatLUT;
    const zoneArr = parkRides.coasterZoneLUT;

    const sampleCoasterPose = (distMeters, outPos, outQuat) => {
      const wrapped = ((distMeters % totalLen) + totalLen) % totalLen;
      const fIdx = (wrapped / totalLen) * N;
      const i0 = Math.floor(fIdx) % N;
      const i1 = (i0 + 1) % N;
      const alpha = fIdx - Math.floor(fIdx);
      const b0 = i0 * 3;
      const b1 = i1 * 3;
      outPos.set(
        posArr[b0] + (posArr[b1] - posArr[b0]) * alpha,
        posArr[b0 + 1] + (posArr[b1 + 1] - posArr[b0 + 1]) * alpha,
        posArr[b0 + 2] + (posArr[b1 + 2] - posArr[b0 + 2]) * alpha
      );
      outQuat.copy(quatArr[i0]).slerp(quatArr[i1], alpha);
      return zoneArr[i0];
    };

    const leadZone = sampleCoasterPose(parkRides.coasterDist, tmpPos, _q1);
    parkRides.coasterZone = leadZone;

    // 真实物理速度曲线：
    // - Zone 0 (站台与磁力刹车区): 9.2 m/s 稳健出站/进站减速
    // - Zone 1 (53.5m 摩天链条爬坡): 7.6 m/s 恒速咬合攀升，越过 52m 峰顶瞬间悬念微顿后坠入深渊！
    // - Zone 2~7 (77°大俯冲 / 360°垂直大回环 / 3.25圈盘龙螺旋 / 52m极光冰洞 / 三连失重驼峰): 机械能守恒极速飙至 35.2 m/s (127 km/h)！
    let targetSpeed = 12.0;
    if (leadZone === 0) {
      targetSpeed = 9.2;
    } else if (leadZone === 1) {
      targetSpeed = tmpPos.y > 51.2 ? 6.6 : 8.2;
    } else {
      const gravitySpeed = Math.sqrt(Math.max(196.0, 2.0 * 9.81 * (59.5 - tmpPos.y)));
      targetSpeed = Math.min(35.2, gravitySpeed + (leadZone === 3 || leadZone === 6 ? 2.6 : 0.0));
    }
    const accelK = leadZone === 0 || leadZone === 1 ? 3.8 : 6.2;
    parkRides.coasterSpeed = THREE.MathUtils.lerp(
      parkRides.coasterSpeed,
      targetSpeed,
      1.0 - Math.exp(-accelK * dt)
    );
    parkRides.coasterDist = (parkRides.coasterDist + parkRides.coasterSpeed * dt) % totalLen;

    for (let k = 0; k < parkRides.coasterCars.length; k++) {
      const car = parkRides.coasterCars[k];
      sampleCoasterPose(parkRides.coasterDist - k * 2.55, car.position, car.quaternion);
      car.updateMatrixWorld(true);
    }

    // 列车穿过垂直大回环 3 道霓虹加速光环 & 冲出 52m 极光冰洞出口时爆发绚丽星芒火花！
    if (parkRides.coasterSparkCooldown > 0) {
      parkRides.coasterSparkCooldown -= dt;
    } else if (gameplay && parkRides.coasterCars[0]) {
      const headPos = parkRides.coasterCars[0].position;
      for (let ri = 0; ri < parkRides.coasterBoosterRings.length; ri++) {
        if (headPos.distanceToSquared(parkRides.coasterBoosterRings[ri]) < 3.2 * 3.2) {
          parkRides.coasterSparkCooldown = 0.42;
          gameplay.spawnRainbowBurst(parkRides.coasterBoosterRings[ri], 22, ri === 1 ? 'gold' : 'rainbow', 1.45);
          if (activeRideMode === 'coaster') {
            musicBox.playBoosterRingWhoosh(ri);
            addCameraTrauma(0.22);
          }
          break;
        }
      }
      if (
        parkRides.coasterSparkCooldown <= 0 &&
        parkRides.coasterTunnelExit &&
        headPos.distanceToSquared(parkRides.coasterTunnelExit) < 3.6 * 3.6
      ) {
        parkRides.coasterSparkCooldown = 0.85;
        gameplay.spawnRainbowBurst(parkRides.coasterTunnelExit, 28, 'snow', 1.55);
        if (activeRideMode === 'coaster') {
          musicBox.playBoosterRingWhoosh(3);
          addCameraTrauma(0.28);
        }
      }
    }

    musicBox.updateCoasterRideAudio(
      activeRideMode === 'coaster',
      parkRides.coasterSpeed,
      leadZone,
      dt
    );
  } else {
    musicBox.updateCoasterRideAudio(false, 0, 0, dt);
  }
}

const RIDE_UP = new THREE.Vector3();
const _q1 = new THREE.Quaternion();
let lastRidePromptHtml = '';
function setRidePromptHtml(html, visible) {
  if (visible) {
    if (lastRidePromptHtml !== html) {
      ridePromptEl.innerHTML = html;
      lastRidePromptHtml = html;
    }
    ridePromptEl.classList.add('visible');
  } else {
    ridePromptEl.classList.remove('visible');
  }
}

function updatePlayerAndCamera(dt, elapsed) {
  const camSmooth = 1.0 - Math.exp(-18.0 * dt);
  playerCam.yaw = THREE.MathUtils.lerp(playerCam.yaw, playerCam.targetYaw, camSmooth);
  playerCam.pitch = THREE.MathUtils.lerp(playerCam.pitch, playerCam.targetPitch, camSmooth);
  playerCam.distance = THREE.MathUtils.lerp(
    playerCam.distance,
    playerCam.targetDistance,
    1.0 - Math.exp(-10.0 * dt)
  );

  // 分支 A0：🦌 亲自骑乘鲁道夫 / 北欧巨驼鹿全园狂飙 & 长按空格踏空自由飞行！
  if (activeRideMode === 'reindeer' && mountedDeer.ref && mountedDeer.ref.root) {
    const dr = mountedDeer.ref;
    const dRoot = dr.root;
    const isMoose = dr.kind === 'moose';

    camForward.set(-Math.sin(playerCam.yaw), 0, -Math.cos(playerCam.yaw)).normalize();
    camRight.set(-camForward.z, 0, camForward.x);
    moveDir.set(0, 0, 0);
    if (inputState.forward) moveDir.add(camForward);
    if (inputState.backward) moveDir.sub(camForward);
    if (inputState.right) moveDir.add(camRight);
    if (inputState.left) moveDir.sub(camRight);
    if (touchMoveVec.active) {
      moveDir.addScaledVector(camForward, touchMoveVec.y);
      moveDir.addScaledVector(camRight, touchMoveVec.x);
    }
    const wantMove = moveDir.lengthSq() > 0.001;
    if (wantMove) moveDir.normalize();

    const sprint = Boolean(inputState.sprint || touchMoveVec.sprint);
    const airborne = mountedDeer.flyHeight > 0.18 || mountedDeer.spaceHeld;
    // 空中踏空飞行时自动保持优雅巡航前进速度，松开 W 也能像滑翔翼一样轻盈掠过摩天轮！
    const targetSpd = wantMove ? (sprint ? 15.6 : 11.4) : airborne ? 6.8 : 0.0;
    mountedDeer.speed = THREE.MathUtils.lerp(mountedDeer.speed, targetSpd, 1.0 - Math.exp(-5.8 * dt));

    let turnRate = 0;
    if (wantMove) {
      const targetYaw = Math.atan2(moveDir.x, moveDir.z);
      let diff = targetYaw - dRoot.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      const stepYaw = diff * (1.0 - Math.exp(-7.5 * dt));
      dRoot.rotation.y += stepYaw;
      turnRate = stepYaw / Math.max(0.001, dt);
      if (!isDraggingOrbit && !freeLookLocked && (inputState.left || inputState.right)) {
        playerCam.targetYaw += stepYaw * 0.65;
      }
    }
    mountedDeer.bankRoll = THREE.MathUtils.lerp(
      mountedDeer.bankRoll,
      THREE.MathUtils.clamp(-turnRate * 0.14, -0.36, 0.36),
      1.0 - Math.exp(-7.0 * dt)
    );

    const stepDist = mountedDeer.speed * dt;
    let nx = dRoot.position.x + Math.sin(dRoot.rotation.y) * stepDist;
    let nz = dRoot.position.z + Math.cos(dRoot.rotation.y) * stepDist;

    // 低空 (<3.0m) 遵守建筑碰撞，一旦飞上 3m 高空即可自由飞越雪屋、松林与 42m 摩天轮！
    if (mountedDeer.flyHeight < 3.0) {
      for (const obs of obstacleCircles) {
        if (obs.r <= 0.01) continue;
        const dx = nx - obs.x;
        const dz = nz - obs.z;
        const dist = Math.hypot(dx, dz);
        const minR = obs.r + 0.45;
        if (dist < minR && dist > 1e-4) {
          nx = obs.x + (dx / dist) * minR;
          nz = obs.z + (dz / dist) * minR;
        }
      }
    }
    const rCenter = Math.hypot(nx, nz);
    if (rCenter > 118.0) {
      nx = (nx / rCenter) * 118.0;
      nz = (nz / rCenter) * 118.0;
    }

    const gY = sampleGroundHeight(nx, nz, 0.45, true);
    if (mountedDeer.spaceHeld) {
      mountedDeer.velY = THREE.MathUtils.lerp(mountedDeer.velY, 7.6, 1.0 - Math.exp(-6.5 * dt));
    } else if (mountedDeer.flyHeight > 0.02) {
      // 柔和星轨滑翔缓降，高空观赏游乐园无比从容！
      mountedDeer.velY = THREE.MathUtils.lerp(mountedDeer.velY, -2.5, 1.0 - Math.exp(-3.5 * dt));
    } else {
      mountedDeer.velY = 0;
    }
    mountedDeer.flyHeight = THREE.MathUtils.clamp(mountedDeer.flyHeight + mountedDeer.velY * dt, 0, 42.0);
    if (mountedDeer.flyHeight <= 0.01 && !mountedDeer.spaceHeld) {
      mountedDeer.flyHeight = 0;
      mountedDeer.velY = 0;
    }

    // 四足飞跃骨骼步态 + 昂首俯冲姿态
    const omega = mountedDeer.speed > 0.4 || airborne ? 5.5 + mountedDeer.speed * 0.62 : 1.8;
    mountedDeer.gallopPhase = (mountedDeer.gallopPhase + dt * omega) % (Math.PI * 100);
    const gp = mountedDeer.gallopPhase;
    const moveAmp = THREE.MathUtils.clamp(mountedDeer.speed / 6.0 + (airborne ? 0.55 : 0), 0.12, 1.15);
    const bobY = Math.sin(gp) * 0.09 * moveAmp;
    const pitchTilt = airborne
      ? THREE.MathUtils.clamp(-mountedDeer.velY * 0.042, -0.34, 0.24)
      : -Math.cos(gp) * 0.05 * moveAmp;

    dRoot.position.set(nx, gY + mountedDeer.flyHeight + Math.max(0, bobY), nz);
    dRoot.rotation.x = pitchTilt;
    dRoot.rotation.z = mountedDeer.bankRoll;

    const sFL = Math.sin(gp);
    const sFR = Math.sin(gp + 0.42);
    const sBL = Math.sin(gp + Math.PI * 0.94);
    const sBR = Math.sin(gp + Math.PI * 0.94 + 0.42);
    if (dr.legFL) dr.legFL.rotation.x = -sFL * 0.38 * moveAmp;
    if (dr.legFR) dr.legFR.rotation.x = -sFR * 0.38 * moveAmp;
    if (dr.legBL) dr.legBL.rotation.x = -sBL * 0.34 * moveAmp;
    if (dr.legBR) dr.legBR.rotation.x = -sBR * 0.34 * moveAmp;
    if (dr.shinFL) dr.shinFL.rotation.x = 0.06 + Math.max(0, Math.cos(gp)) * 0.38 * moveAmp;
    if (dr.shinFR) dr.shinFR.rotation.x = 0.06 + Math.max(0, Math.cos(gp + 0.42)) * 0.38 * moveAmp;
    if (dr.shinBL) dr.shinBL.rotation.x = -0.05 + Math.max(0, -Math.cos(gp + Math.PI * 0.94)) * 0.24 * moveAmp;
    if (dr.shinBR) dr.shinBR.rotation.x = -0.05 + Math.max(0, -Math.cos(gp + Math.PI * 0.94 + 0.42)) * 0.24 * moveAmp;
    if (dr.head) dr.head.rotation.x = Math.cos(gp) * 0.08 * moveAmp;

    dRoot.updateMatrixWorld(true);
    tmpWorldPt.set(0, isMoose ? 1.045 : 0.685, isMoose ? -0.06 : -0.04);
    dRoot.localToWorld(tmpWorldPt);
    playerGroup.position.copy(tmpWorldPt);
    dRoot.getWorldQuaternion(tmpSeatQuat);
    playerGroup.quaternion.copy(tmpSeatQuat);

    if (hero) {
      if (hero.root) hero.root.position.y = 0;
      hero.update(dt, {
        speed: 0,
        onGround: true,
        riding: 'carousel',
        carouselPhase: gp * 0.5,
        turnRate,
      });
    }
    if ((mountedDeer.speed > 1.5 || airborne) && frameCounter % 2 === 0) {
      spawnParticle(dRoot.position, airborne ? 'trail' : 'footstep');
    }

    camera.up.copy(_WORLD_UP);
    setHeroVisible(true);
    syncCameraFov(THREE.MathUtils.lerp(camera.fov, airborne ? 57 : 53, 1.0 - Math.exp(-6 * dt)));
    playerFocusPt.set(playerGroup.position.x, playerGroup.position.y + 0.85, playerGroup.position.z);
    const camDist = playerCam.distance;
    const horizDist = camDist * Math.cos(playerCam.pitch);
    const cx = playerFocusPt.x + horizDist * Math.sin(playerCam.yaw);
    const cz = playerFocusPt.z + horizDist * Math.cos(playerCam.yaw);
    const cy = Math.max(
      sampleGroundHeight(cx, cz, 0.45, false) + 0.65,
      playerFocusPt.y + camDist * Math.sin(playerCam.pitch)
    );
    camera.position.set(cx, cy, cz);
    camera.lookAt(playerFocusPt);
    controls.target.copy(playerFocusPt);

    const altStr = airborne ? ` · 踏空高度 <strong>${mountedDeer.flyHeight.toFixed(1)}m</strong>` : '';
    setRidePromptHtml(
      `🦌 正在骑乘${isMoose ? '阔角巨驼鹿' : '红鼻鲁道夫'}${altStr} · <strong>WASD</strong> 转向飞驰 · 长按 <strong>[空格]</strong> 踏空高飞 · 按 <strong>[E]</strong> 下鹿`,
      true
    );
    return;
  }

  // 分支 A：正在乘骑游乐设施！
  if (activeRideMode !== 'none') {
    const hipH = hero ? hero.sitHipHeight : 0.42;
    const buttH = Math.max(0.24, hipH - 0.13); // 适配 Q版大头潮玩少年坐姿臀高 (~0.29m，厚底小白鞋稳稳平踩小火车 y=0.30m 暖木脚踏阶！)
    const horseButtH = Math.max(0.32, (hero ? hero.horseHipHeight : 0.48) - 0.125); // 旋转木马跨鞍臀高 (~0.35m，双脚轻巧踏在鎏金马镫上！)
    if (activeRideMode === 'coaster' && parkRides.coasterCars[0]) {
      const leadCar = parkRides.coasterCars[0];
      leadCar.getWorldPosition(tmpWorldPt);
      leadCar.getWorldQuaternion(tmpSeatQuat);
      RIDE_UP.set(0, 1, 0).applyQuaternion(tmpSeatQuat);
      tmpTangent.set(0, 0, 1).applyQuaternion(tmpSeatQuat);
      // 精准贴合炭黑桶椅座垫且小白鞋完全落于 y=0.18 车厢底板之上（零穿底板），前方镜面不锈钢 U 形安全压杠横跨腿前！
      playerGroup.position
        .copy(tmpWorldPt)
        .addScaledVector(RIDE_UP, 0.22)
        .addScaledVector(tmpTangent, -0.22);
      playerGroup.quaternion.copy(tmpSeatQuat);
    } else if (activeRideMode === 'ferris' && parkRides.ferrisCabins.length > 0) {
      const activeCab = parkRides.ferrisCabins[activeFerrisCabinIdx] || parkRides.ferrisCabins[0];
      activeCab.getWorldQuaternion(tmpSeatQuat);
      tmpWorldPt.set(0.0, -2.38 - buttH, 2.67);
      activeCab.localToWorld(tmpWorldPt);
      playerGroup.position.copy(tmpWorldPt);
      playerGroup.quaternion.copy(tmpSeatQuat);
    } else if (activeRideMode === 'train' && wonderlandFX.trainSeat) {
      wonderlandFX.trainSeat.getWorldPosition(tmpWorldPt);
      wonderlandFX.trainSeat.getWorldQuaternion(tmpSeatQuat);
      playerGroup.position.copy(tmpWorldPt);
      playerGroup.position.y -= buttH;
      playerGroup.quaternion.copy(tmpSeatQuat);
    } else if (activeRideMode === 'carousel' && parkRides.carouselSeat) {
      parkRides.carouselSeat.getWorldPosition(tmpWorldPt);
      parkRides.carouselSeat.getWorldQuaternion(tmpSeatQuat);
      playerGroup.position.copy(tmpWorldPt);
      playerGroup.position.y -= horseButtH;
      playerGroup.quaternion.copy(tmpSeatQuat);
    }
    if (hero) {
      if (hero.root) hero.root.position.y = 0.0;
      hero.update(dt, {
        speed: 0,
        onGround: true,
        riding: activeRideMode,
        carouselPhase: elapsed * 2.7,
        turnRate: 0,
      });
    }

    // 摩天轮前置悬挑球舱内观景模式：随轮盘 360° 旋转实时动态对准中央圣诞树（叠加鼠标自由偏移），全程 0 铁架遮挡！
    if (activeRideMode === 'ferris' && ferrisInteriorView && parkRides.ferrisCabins.length > 0) {
      setHeroVisible(false);
      syncCameraFov(60);
      camera.up.copy(_WORLD_UP);
      const activeCab = parkRides.ferrisCabins[activeFerrisCabinIdx] || parkRides.ferrisCabins[0];
      tmpPos.set(-0.22, -1.52, 2.86);
      activeCab.localToWorld(tmpPos);
      camera.position.copy(tmpPos);

      const baseTreeYaw = Math.atan2(tmpPos.x, tmpPos.z);
      const distToTree = Math.max(10.0, Math.hypot(tmpPos.x, tmpPos.z));
      const baseTreePitch = THREE.MathUtils.clamp(Math.atan2(tmpPos.y - 11.8, distToTree), -0.22, 0.36);
      const effYaw = baseTreeYaw + ferrisLookYawOffset;
      const effPitch = THREE.MathUtils.clamp(baseTreePitch + ferrisLookPitchOffset, -1.08, 0.92);

      const cosP = Math.cos(effPitch);
      fpvLookTarget.set(
        tmpPos.x - Math.sin(effYaw) * cosP * 20.0,
        tmpPos.y - Math.sin(effPitch) * 20.0,
        tmpPos.z - Math.cos(effYaw) * cosP * 20.0
      );
      camera.lookAt(fpvLookTarget);
      setRidePromptHtml(
        '🎡 悬挑球舱零遮挡赏景中 · 按 <strong>[R]</strong> 在窗外放飞心愿灯 · 按 <strong>[Q]</strong> 高空抛雪球 · 滚轮拉远看奶龙摩天轮全景 · <strong>[E]</strong> 下车',
        true
      );
      return;
    }

    // 过山车第三人称追尾镜头：跟随车厢四元数自动过弯/翻越 360° 大回环，带速度感动态广角！
    if (activeRideMode === 'coaster' && parkRides.coasterCars[0]) {
      setHeroVisible(true);
      const spdRatio = THREE.MathUtils.clamp((parkRides.coasterSpeed - 7.5) / 27.5, 0.0, 1.0);
      syncCameraFov(THREE.MathUtils.lerp(camera.fov, 52.0 + spdRatio * 15.0, 1.0 - Math.exp(-8.0 * dt)));

      const leadCar = parkRides.coasterCars[0];
      // 在大回环倒挂段 (Zone 3) 镜头随车体翻转保持始终从座椅后上方追拍，零穿地、零万向节死锁！
      RIDE_UP.set(0, 1, 0).applyQuaternion(leadCar.quaternion);
      const blendInversion = parkRides.coasterZone === 3 ? 1.0 : 0.38;
      camera.up.copy(_WORLD_UP).lerp(RIDE_UP, blendInversion).normalize();

      tmpTangent.set(0, 0, 1).applyQuaternion(leadCar.quaternion);
      tmpSide.set(1, 0, 0).applyQuaternion(leadCar.quaternion);

      playerFocusPt
        .copy(playerGroup.position)
        .addScaledVector(RIDE_UP, 1.05)
        .addScaledVector(tmpTangent, 1.6);

      const backDist = playerCam.distance * (0.95 + spdRatio * 0.22);
      const yawDelta = coasterLookYawOffset;
      const pitchHeightOffset = coasterLookPitchOffset * 2.1;
      _chaseCamPos
        .copy(playerGroup.position)
        .addScaledVector(tmpTangent, -backDist * Math.cos(yawDelta))
        .addScaledVector(tmpSide, backDist * Math.sin(yawDelta))
        .addScaledVector(RIDE_UP, 1.45 + playerCam.distance * 0.26 + pitchHeightOffset);

      const groundLim = sampleGroundHeight(_chaseCamPos.x, _chaseCamPos.z, 0.45, false) + 0.85;
      if (_chaseCamPos.y < groundLim) _chaseCamPos.y = groundLim;

      camera.position.lerp(_chaseCamPos, 1.0 - Math.exp(-14.0 * dt));
      camera.lookAt(playerFocusPt);
      setRidePromptHtml(
        `🎢 极光巨龙号 (${Math.round(parkRides.coasterSpeed * 3.6)} km/h) · 拖拽鼠标环视 · 滚轮缩放 · 按 <strong>[E]</strong> 下车`,
        true
      );
      return;
    }

    camera.up.copy(_WORLD_UP);
    setHeroVisible(true);
    syncCameraFov(52);
    playerFocusPt.set(
      playerGroup.position.x,
      playerGroup.position.y + 1.1,
      playerGroup.position.z
    );
    const horizDist = playerCam.distance * Math.cos(playerCam.pitch);
    const camX = playerFocusPt.x + horizDist * Math.sin(playerCam.yaw);
    const camZ = playerFocusPt.z + horizDist * Math.cos(playerCam.yaw);
    const camY = playerFocusPt.y + playerCam.distance * Math.sin(playerCam.pitch);
    camera.position.set(camX, Math.max(0.9, camY), camZ);
    camera.lookAt(playerFocusPt);
    setRidePromptHtml(
      activeRideMode === 'ferris'
        ? '🎡 摩天轮外景跟随中 · 滚轮向上推即可回到球舱内看窗户 · 按 <strong>E</strong> 下车'
        : activeRideMode === 'train'
          ? '🚂 极光蒸汽特快观光中 · 按 <strong>[R]</strong> 拉响黄铜蒸汽汽笛喷出星光云团 · 拖拽环视 · 按 <strong>[E / 空格]</strong> 下车'
          : activeRideMode === 'carousel'
            ? '🎠 巴洛克皇家旋转木马 · 按 <strong>[R]</strong> 在马背放飞心愿星灯 · 拖拽环视 · 按 <strong>[E / 空格]</strong> 下马'
            : '✨ 乘坐中 · 滑动鼠标自由环视 · 按 <strong>E</strong> 或 <strong>空格</strong> 下车',
      true
    );
    return;
  }

  // 分支 B：地面自由漫步模式
  camera.up.copy(_WORLD_UP);
  playerGroup.rotation.x = 0;
  playerGroup.rotation.z = 0;

  if (activeCamMode === 'player') {
    camForward.set(-Math.sin(playerCam.yaw), 0, -Math.cos(playerCam.yaw)).normalize();
  } else {
    camera.getWorldDirection(camForward);
    camForward.y = 0;
    if (camForward.lengthSq() < 0.0001) camForward.set(0, 0, -1);
    camForward.normalize();
  }
  camRight.set(-camForward.z, 0, camForward.x);

  moveDir.set(0, 0, 0);
  if (inputState.forward) moveDir.add(camForward);
  if (inputState.backward) moveDir.sub(camForward);
  if (inputState.right) moveDir.add(camRight);
  if (inputState.left) moveDir.sub(camRight);
  if (touchMoveVec.active) {
    moveDir.addScaledVector(camForward, touchMoveVec.y);
    moveDir.addScaledVector(camRight, touchMoveVec.x);
  }

  const isMoving = moveDir.lengthSq() > 0.001;
  const analogFactor = touchMoveVec.active && !(inputState.forward || inputState.backward || inputState.left || inputState.right)
    ? THREE.MathUtils.clamp(touchMoveVec.mag * 1.15, 0.35, 1.0)
    : 1.0;
  if (isMoving) moveDir.normalize();

  const isSprinting = Boolean(inputState.sprint || touchMoveVec.sprint);
  const iceBonus = playerState.onSkatingPond ? 1.38 : 1.0;
  const cozyBonus = cozyStory ? cozyStory.getSpeedMultiplier() : 1.0;
  const maxSpeed = (isSprinting ? 7.8 : 3.65) * analogFactor * iceBonus * cozyBonus;

  // ⛸️ 镜面冰湖真实花样滑冰二维惯性动量物理 vs 雪原灵敏踏雪步态
  let velDirX = moveDir.x;
  let velDirZ = moveDir.z;
  if (playerState.onSkatingPond) {
    if (isMoving) {
      const targetVx = moveDir.x * maxSpeed;
      const targetVz = moveDir.z * maxSpeed;
      const carveBlend = 1.0 - Math.exp(-5.4 * dt);
      playerState.skateVx = THREE.MathUtils.lerp(playerState.skateVx, targetVx, carveBlend);
      playerState.skateVz = THREE.MathUtils.lerp(playerState.skateVz, targetVz, carveBlend);
    } else {
      // 松开按键后冰刀继续丝滑惯性滑行 ~1.3s，不再生硬急停！
      const glideDecay = Math.exp(-1.65 * dt);
      playerState.skateVx *= glideDecay;
      playerState.skateVz *= glideDecay;
    }
    const skateSpd = Math.hypot(playerState.skateVx, playerState.skateVz);
    playerState.currentSpeed = skateSpd;
    if (skateSpd > 0.04) {
      velDirX = playerState.skateVx / skateSpd;
      velDirZ = playerState.skateVz / skateSpd;
    }
  } else {
    const accelRate = isMoving ? 6.8 : 9.2;
    playerState.currentSpeed = THREE.MathUtils.lerp(
      playerState.currentSpeed,
      isMoving ? maxSpeed : 0,
      1.0 - Math.exp(-accelRate * dt)
    );
    playerState.skateVx = moveDir.x * playerState.currentSpeed;
    playerState.skateVz = moveDir.z * playerState.currentSpeed;
  }

  let currentTurnRate = 0;
  if (playerState.currentSpeed > 0.05) {
    const stepDist = playerState.currentSpeed * dt;
    let nx = playerGroup.position.x + velDirX * stepDist;
    let nz = playerGroup.position.z + velDirZ * stepDist;

    for (let iter = 0; iter < 2; iter++) {
      for (const obs of obstacleCircles) {
        const dx = nx - obs.x;
        const dz = nz - obs.z;
        const dist = Math.hypot(dx, dz);
        if (dist < obs.r && dist > 0.0001) {
          nx = obs.x + (dx / dist) * obs.r;
          nz = obs.z + (dz / dist) * obs.r;
        }
      }
    }

    const rFromCenter = Math.hypot(nx, nz);
    const MAX_WALK_RADIUS = 118.0;
    if (rFromCenter > MAX_WALK_RADIUS) {
      nx = (nx / rFromCenter) * MAX_WALK_RADIUS;
      nz = (nz / rFromCenter) * MAX_WALK_RADIUS;
    }

    playerGroup.position.x = nx;
    playerGroup.position.z = nz;

    if (isMoving || (playerState.onSkatingPond && playerState.currentSpeed > 0.35)) {
      const faceDirX = isMoving ? moveDir.x : velDirX;
      const faceDirZ = isMoving ? moveDir.z : velDirZ;
      const targetCharYaw = Math.atan2(faceDirX, faceDirZ);
      let diff = targetCharYaw - playerGroup.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      const yawStep = diff * (1.0 - Math.exp(-(playerState.onSkatingPond ? 8.8 : 10.5) * dt));
      playerGroup.rotation.y += yawStep;
      currentTurnRate = yawStep / Math.max(0.001, dt);

      // 单手按 A/D 转向行走时，若未拖拽鼠标，镜头柔和跟随角色转向，漫游更顺手自然
      if (!isDraggingOrbit && !freeLookLocked && (inputState.left || inputState.right)) {
        const turnSign = (inputState.left ? 1 : 0) - (inputState.right ? 1 : 0);
        playerCam.targetYaw += turnSign * 0.68 * dt;
      }
    }
  }

  const groundY = sampleGroundHeight(playerGroup.position.x, playerGroup.position.z, 0.45, true);
  if (!playerState.onGround) {
    playerState.velY -= 16.0 * dt;
    playerState.jumpOffset += playerState.velY * dt;
    if (playerState.jumpOffset <= 0) {
      playerState.jumpOffset = 0;
      playerState.velY = 0;
      playerState.onGround = true;
      if (hero && playerState.currentSpeed < 1.5) {
        hero.play('land');
      }
      for (let i = 0; i < 8; i++) spawnParticle(playerGroup.position, 'footstep');
    }
  }
  // 地面高度平滑跟随，消除走过台阶/地形接缝时的抖动
  playerState.smoothGroundY =
    playerState.smoothGroundY === undefined
      ? groundY
      : THREE.MathUtils.lerp(playerState.smoothGroundY, groundY, 1.0 - Math.exp(-20.0 * dt));
  playerGroup.position.y = playerState.smoothGroundY + playerState.jumpOffset;
  if (playerRig.footHalo) {
    playerRig.footHalo.position.y = 0.025 - playerState.jumpOffset;
    const hScale = 1.0 / (1.0 + Math.max(0, playerState.jumpOffset) * 0.48);
    playerRig.footHalo.scale.setScalar(hScale);
    playerRig.footHalo.material.opacity = 0.90 * hScale;
  }

  if (hero) {
    if (gameplay && gameplay.spinTrickTimer > 0) {
      playerGroup.rotation.y += dt * 13.5;
    }
    hero.update(dt, {
      speed: playerState.currentSpeed,
      onGround: playerState.onGround,
      riding: false,
      turnRate: currentTurnRate,
      skating: playerState.onSkatingPond,
    });
    if (hero.root) {
      hero.root.position.y = 0.0;
    }
  }
  if (playerState.currentSpeed > 1.0 && playerState.onGround) {
    footstepTimer -= dt;
    if (footstepTimer <= 0) {
      spawnParticle(playerGroup.position, 'footstep');
      footstepTimer = inputState.sprint ? 0.12 : 0.2;
    }
  }

  // 检测附近温馨剧情交互（喂驯鹿/篝火热可可/雪人戴围巾/心愿邮筒/祈愿金钟）、泡泡机与游乐设施提示
  const nearCozy =
    activeCamMode === 'player' && cozyStory
      ? cozyStory.findNearestCozyInteraction(playerGroup.position, plazaGreeterRefs, partySnowmen)
      : null;
  const nearBubble = activeCamMode === 'player' ? findNearestBubbleMachineToPlayer() : null;
  const nearRide = activeCamMode === 'player' ? findNearestRideToPlayer() : null;
  const dCozy = nearCozy ? nearCozy.dist : Infinity;
  const dBub = nearBubble ? nearBubble.dist : Infinity;
  const dRide = nearRide ? nearRide.dist : Infinity;

  if (nearCozy && dCozy <= dBub + 0.6 && dCozy <= dRide + 0.8) {
    setRidePromptHtml(nearCozy.promptHtml, true);
  } else if (nearBubble && dBub <= dRide) {
    const bOn = Boolean(wonderlandFX && wonderlandFX.bubblesActive);
    setRidePromptHtml(
      bOn
        ? '🔮 奇幻巨型泡泡机吹泡中 · 按 <strong>[E]</strong> 键或点击机器关闭吹泡泡'
        : '🔮 奇幻巨型泡泡机就在身旁 · 按 <strong>[E]</strong> 键或点击机器开启漫天七彩泡泡',
      true
    );
  } else if (nearRide) {
    setRidePromptHtml(`${nearRide.name} 就在身旁 · 按 <strong>[E]</strong> 键或点击设施立即体验`, true);
  } else if (activeCamMode === 'player' && playerState.onSkatingPond) {
    setRidePromptHtml('⛸️ 镜面冰湖极光光绘中 · 滑行绘出星芒冰痕 · 按 <strong>[C]</strong> 施展 360° 花滑旋转！', true);
  } else if (
    activeCamMode === 'player' &&
    Math.hypot(playerGroup.position.x, playerGroup.position.z - 12.6) < 6.2
  ) {
    setRidePromptHtml('🎅 圣诞老人与雪人就在面前 · 按 <strong>[R]</strong> 合影放飞心愿灯 · 按 <strong>[Q]</strong> 欢乐扔雪球！', true);
  } else if (activeCamMode === 'chase') {
    setRidePromptHtml(
      `🦌 圣诞老人空中巡礼中：<strong>${_currentConvoySightName}</strong> · 拖拽鼠标 360° 环视 · 滚轮缩放`,
      true
    );
  } else {
    setRidePromptHtml('', false);
  }

  if (cozyStory && cozyStory.isStageActive() && touchMoveVec.active) {
    cozyStory.closeStage();
  }
  if (playerRig.footHalo && activeRideMode === 'none') {
    playerRig.footHalo.visible = activeCamMode === 'player';
  }

  if (activeCamMode === 'player') {
    setHeroVisible(true);
    syncCameraFov(52);
    const lookUpLift = playerCam.pitch < 0 ? -playerCam.pitch * 3.8 : 0.0;
    const rawSb = treeMagic && activeRideMode === 'none' ? treeMagic.getScatterBlend() : 0.0;
    let targetEffSb = 0.0;
    if (rawSb > 0.001) {
      const rPlz = Math.hypot(playerGroup.position.x, playerGroup.position.z);
      const plzW = 1.0 - THREE.MathUtils.smoothstep(rPlz, 18.0, 44.0);
      const moveW = 1.0 - THREE.MathUtils.smoothstep(playerState.currentSpeed, 0.35, 2.8) * 0.56;
      targetEffSb = rawSb * plzW * moveW;
    }
    _smoothEffSb = THREE.MathUtils.lerp(_smoothEffSb, targetEffSb, 1.0 - Math.exp(-4.5 * dt));
    const effSb = _smoothEffSb;
    playerFocusPt.set(
      THREE.MathUtils.lerp(playerGroup.position.x, 0.0, effSb * 0.62),
      THREE.MathUtils.lerp(playerGroup.position.y + 1.3 + lookUpLift, 6.8, effSb * 0.76),
      THREE.MathUtils.lerp(playerGroup.position.z, 0.0, effSb * 0.62)
    );
    const camDist = playerCam.distance + effSb * 4.4;
    const horizDist = camDist * Math.cos(playerCam.pitch);
    const camX = playerGroup.position.x + horizDist * Math.sin(playerCam.yaw);
    const camZ = playerGroup.position.z + horizDist * Math.cos(playerCam.yaw);
    let camY = playerGroup.position.y + 1.3 + camDist * Math.sin(playerCam.pitch) + effSb * 1.35;
    const rawFloorY = sampleGroundHeight(camX, camZ, 0.45, false) + 0.6;
    _smoothCamFloorY =
      _smoothCamFloorY === null
        ? rawFloorY
        : THREE.MathUtils.lerp(_smoothCamFloorY, rawFloorY, 1.0 - Math.exp(-16.0 * dt));
    camY = Math.max(camY, _smoothCamFloorY);

    camera.position.set(camX, camY, camZ);
    camera.lookAt(playerFocusPt);
    controls.target.copy(playerFocusPt);
  }
}

function updateAimReticleFeedback() {
  const { width: appW, height: appH } = getAppSize();
  if (
    activeRideMode !== 'none' ||
    (cozyStory && cozyStory.isStageActive()) ||
    isDraggingOrbit ||
    (lastHoverCheckX === -999 && lastPointerX === 0) ||
    document.querySelector('.tm-modal.show') ||
    (!freeLookLocked && (lastPointerY < 60 || lastPointerY > appH - 64))
  ) {
    if (hoverTipEl) hoverTipEl.classList.remove('visible');
    return;
  }
  if (!freeLookLocked && Math.abs(lastPointerX - lastHoverCheckX) < 2 && Math.abs(lastPointerY - lastHoverCheckY) < 2) {
    return;
  }
  lastHoverCheckX = lastPointerX;
  lastHoverCheckY = lastPointerY;

  const nx = freeLookLocked ? 0 : (lastPointerX / Math.max(1, appW)) * 2 - 1;
  const ny = freeLookLocked ? 0 : -(lastPointerY / Math.max(1, appH)) * 2 + 1;
  hoveredInteraction = evaluateInteractionAtNDC(nx, ny);
  if (!freeLookLocked) {
    renderer.domElement.style.cursor = hoveredInteraction ? 'pointer' : 'grab';
  }
  if (hoverTipEl) {
    if (hoveredInteraction) {
      const names = {
        train: '🚂 点击乘坐：环树蒸汽小火车',
        coaster: '🎢 点击乘坐：1034米「极光巨龙号」回环过山车',
        ferris: '🎡 点击进入球舱赏景：42米奶龙全息摩天轮',
        carousel: '🎠 点击骑乘：18.6米巴洛克旋转木马',
        bubble_machine: '🔮 走近按 [E] 或点击：开启/关闭奇幻巨型泡泡机',
        teleport_coaster: '⚡ 点击闪现：南区·1034米极光巨龙过山车站台',
        teleport_ferris: '⚡ 点击闪现：西南·42米奶龙全息摩天轮观景湾',
        teleport_carousel: '⚡ 点击闪现：东南·皇家巴洛克旋转木马花园',
        teleport_lake: '⚡ 点击闪现：西北·38米镜面极光大冰湖栈桥',
        teleport_village: '⚡ 点击闪现：东北·北欧雪屋篝火圣诞市集',
      };
      const convoyNames = {
        santa: '🎅 点击与圣诞老人打招呼',
        sleigh: '🛷 点击点亮飞天雪橇庆典礼花',
        reindeer: '🦌 点击骑乘：骑上红鼻鲁道夫全园狂飙 & 长按空格踏空高飞',
        flying_reindeer: '🦌 点击与飞天领航驯鹿互动',
        moose: '🦌 点击骑乘：骑上北欧阔角驼鹿全园狂飙 & 长按空格踏空高飞',
        snowman: '⛄ 点击撞击盲盒换装（雪地上还能推真雪球堆雪人 & 踢保龄！）',
      };
      hoverTipEl.textContent =
        hoveredInteraction.kind === 'tree_photo'
          ? genesisDirector && genesisDirector.active
            ? '🖼️ 点击查看照片'
            : '🖼️ 点击放大查看：圣诞树拍立得照片（亦可做成3D吉祥物）'
          : hoveredInteraction.kind === 'cozy_story'
          ? hoveredInteraction.label || '✨ 点击温馨互动'
          : hoveredInteraction.kind === 'blessing_gift'
          ? '🎁 点击拆开礼盒：点亮树顶星光粒子写字祝福'
          : hoveredInteraction.kind === 'ride'
          ? names[hoveredInteraction.ride] || '✨ 点击互动'
          : convoyNames[hoveredInteraction.convoyKind] || '🎅 点击与圣诞老人打招呼';
      const tx = freeLookLocked ? appW * 0.5 : lastPointerX;
      const ty = freeLookLocked ? appH * 0.5 : lastPointerY - 26;
      hoverTipEl.style.left = `${tx}px`;
      hoverTipEl.style.top = `${ty}px`;
      hoverTipEl.classList.add('visible');
    } else {
      hoverTipEl.classList.remove('visible');
    }
  }
}

function updateSmoothReinGeometry(geo, pts4) {
  const posAttr = geo.attributes.position;
  const arr = posAttr.array;
  for (let s = 0; s <= REIN_SAMPLES; s++) {
    const u = s / REIN_SAMPLES;
    const segFloat = u * 3.0;
    const segIdx = Math.min(2, Math.floor(segFloat));
    const localT = segFloat - segIdx;
    const pA = pts4[segIdx];
    const pB = pts4[segIdx + 1];
    const sag = Math.sin(localT * Math.PI) * 0.24;
    arr[s * 3] = THREE.MathUtils.lerp(pA.x, pB.x, localT);
    arr[s * 3 + 1] = THREE.MathUtils.lerp(pA.y, pB.y, localT) - sag;
    arr[s * 3 + 2] = THREE.MathUtils.lerp(pA.z, pB.z, localT);
  }
  posAttr.needsUpdate = true;
}

function updateConvoyAndSnowmen(dt, elapsed) {
  // 广场迎宾精雕圣诞老人小臂自然招手 + 雪球/合影欢呼反馈 + 广场驯鹿/驼鹿双关节折膝踏雪点头
  for (const gr of plazaGreeterRefs) {
    if (gr.isMounted) continue;
    const cheerBoost = gr.cheerTimer && gr.cheerTimer > 0 ? 1.0 : 0.0;
    if (gr.cheerTimer > 0) gr.cheerTimer = Math.max(0, gr.cheerTimer - dt);
    if (gr.isDeer) {
      if (gr.head) {
        gr.head.rotation.x = Math.sin(elapsed * (cheerBoost ? 8.5 : 2.2) + gr.phase) * (cheerBoost ? 0.28 : 0.11);
        gr.head.rotation.y = Math.cos(elapsed * 1.5 + gr.phase) * 0.15;
      }
      // 地面萌鹿/阔角驼鹿双关节轻巧向后折腕踏雪，互动欢呼时双前蹄自然收腕欢跃（绝不反折前膝）！
      const stepPhase = elapsed * (cheerBoost ? 10.0 : 2.5) + gr.phase;
      const swingL = Math.sin(stepPhase);
      const swingR = -swingL;
      const amp = cheerBoost ? 0.36 : 0.10;
      if (gr.legFL) gr.legFL.rotation.x = -swingL * amp;
      if (gr.legFR) gr.legFR.rotation.x = -swingR * amp;
      if (gr.shinFL) gr.shinFL.rotation.x = 0.04 + Math.max(0, swingL) * (cheerBoost ? 0.46 : 0.18);
      if (gr.shinFR) gr.shinFR.rotation.x = 0.04 + Math.max(0, swingR) * (cheerBoost ? 0.46 : 0.18);
      gr.root.position.y = gr.baseY + (cheerBoost ? Math.abs(Math.sin(elapsed * 8.5)) * 0.24 : 0.0);
    } else {
      const waveRate = cheerBoost ? 9.5 : 4.2;
      if (gr.armR) gr.armR.rotation.z = Math.sin(elapsed * waveRate) * (cheerBoost ? 0.22 : 0.10);
      if (gr.foreArmR) gr.foreArmR.rotation.z = Math.sin(elapsed * waveRate * 1.2 + 0.45) * (cheerBoost ? 0.44 : 0.28);
      if (gr.armL) gr.armL.rotation.z = -Math.sin(elapsed * waveRate * 0.65) * (cheerBoost ? 0.20 : 0.06);
      if (gr.head) {
        gr.head.rotation.y = Math.sin(elapsed * 1.6) * 0.16;
        gr.head.rotation.z = Math.cos(elapsed * 2.1) * 0.04;
      }
      gr.root.position.y = gr.baseY + (cheerBoost ? Math.abs(Math.sin(elapsed * 8.5)) * 0.26 : 0.0);
      gr.root.rotation.z = Math.sin(elapsed * 2.1) * 0.03;
    }
  }

  for (const sm of partySnowmen) {
    const ph = elapsed * sm.speed + sm.phase;
    if (sm.hitBounceVel !== undefined && (sm.hitBounceVel > 0 || (sm.hitJumpY || 0) > 0)) {
      sm.hitJumpY = (sm.hitJumpY || 0) + sm.hitBounceVel * dt;
      sm.hitBounceVel -= 16.5 * dt;
      if (sm.hitJumpY <= 0) {
        sm.hitJumpY = 0;
        sm.hitBounceVel = 0;
      }
    }
    if (sm.spinTimer && sm.spinTimer > 0) {
      sm.spinTimer = Math.max(0, sm.spinTimer - dt);
      sm.extraYaw = (sm.extraYaw || 0) + dt * 9.5;
    }
    sm.obj.position.y = sm.baseY + (sm.hitJumpY || 0);
    sm.obj.rotation.z = Math.sin(ph) * (sm.spinTimer > 0 ? 0.18 : 0.042);
    sm.obj.rotation.y = sm.baseYaw + Math.cos(ph * 0.7) * 0.09 + (sm.extraYaw || 0);
    if (sm.squashT !== undefined && sm.squashT > 0) {
      sm.squashT += dt * 4.2;
      const bs = sm.baseScale || 0.98;
      if (sm.squashT >= 1.0) {
        sm.squashT = 0;
        sm.obj.scale.setScalar(bs);
      } else {
        const eb = easeOutBackMain(sm.squashT);
        const sx = bs * THREE.MathUtils.lerp(1.26, 1.0, eb);
        const sy = bs * THREE.MathUtils.lerp(0.74, 1.0, eb);
        sm.obj.scale.set(sx, sy, sx);
      }
    }
  }

  // 圣诞老人与 6 驯鹿全园七大设施动态立体巡游：
  // 1024 槽等弧长 C^∞ 平滑航线 + 精确米距刚体间隔编队 + 每排独立递进侧倾 + 连续积分四足空中飞驰步态！
  sampleConvoyLUT(_convoyDistMeters + 5.8, tmpPos, null, null, null);
  let nearestSpot = FLIGHT_LANDMARK_SPOTS[0];
  let nearestDist = Infinity;
  let sightSlowFactor = 1.0;
  for (let si = 0; si < FLIGHT_LANDMARK_SPOTS.length; si++) {
    const sp = FLIGHT_LANDMARK_SPOTS[si];
    const dHoriz = Math.hypot(tmpPos.x - sp.x, tmpPos.z - sp.z);
    if (dHoriz < nearestDist) {
      nearestDist = dHoriz;
      nearestSpot = sp;
    }
    if (dHoriz < sp.slowR) {
      const proximity = 1.0 - dHoriz / sp.slowR;
      sightSlowFactor = Math.min(sightSlowFactor, 1.0 - 0.28 * proximity * proximity);
    }
  }
  _currentConvoySightName = nearestSpot.name;

  // 恒定物理米速巡航（约 6.2 m/s，飞临景点平缓放慢至 ~4.5 m/s，单圈七景深度巡游约 52 秒，无任何变速突跳）
  const cruiseSpeedMps = 6.2 * sightSlowFactor * flightSpeedMultiplier;
  _convoyDistMeters = (_convoyDistMeters + dt * cruiseSpeedMps) % convoyTotalLength;
  flightProgress = _convoyDistMeters / convoyTotalLength;

  // 连续相位累加器（彻底根除 elapsed * 动态频率 造成的步态瞬移抖动！）
  const gallopOmega = (5.8 + 1.8 * sightSlowFactor) * Math.max(0.35, flightSpeedMultiplier);
  _convoyGallopPhase = (_convoyGallopPhase + dt * gallopOmega) % (Math.PI * 200.0);

  _convoyBankRoll = sampleConvoyLUT(_convoyDistMeters, tmpPos, _convoySampleQuat, tmpTangent, null);
  const floatBobY = Math.sin(elapsed * 1.65) * 0.14;
  convoySleighAnchor.position.set(tmpPos.x, tmpPos.y + floatBobY, tmpPos.z);
  convoySleighAnchor.quaternion.copy(_convoySampleQuat);
  convoySleighAnchor.updateMatrixWorld(true);
  tmpWorldPt.set(0, 3.2, 8.5);
  convoySleighAnchor.localToWorld(tmpWorldPt);
  sleighLight.position.copy(tmpWorldPt);

  // 飞临各游乐设施上空时，圣诞老人自然转头望向该设施并加速热情挥手！
  let targetHeadYaw = Math.sin(elapsed * 1.4) * 0.16;
  let waveBoost = 1.0;
  if (nearestDist < nearestSpot.slowR * 1.18) {
    _convoyPoiDir.set(nearestSpot.x - tmpPos.x, 0, nearestSpot.z - tmpPos.z);
    if (_convoyPoiDir.lengthSq() > 1.0) {
      _convoyPoiDir.normalize();
      const crossLook = tmpTangent.z * _convoyPoiDir.x - tmpTangent.x * _convoyPoiDir.z;
      const dotLook = tmpTangent.x * _convoyPoiDir.x + tmpTangent.z * _convoyPoiDir.z;
      targetHeadYaw = THREE.MathUtils.clamp(Math.atan2(crossLook, Math.max(0.15, dotLook)) * 0.65, -0.62, 0.62);
      waveBoost = 1.42;
    }
  }
  _santaSightLookYaw = THREE.MathUtils.lerp(_santaSightLookYaw, targetHeadYaw, 1.0 - Math.exp(-3.8 * dt));
  if (santaArmWave) santaArmWave.rotation.z = Math.sin(elapsed * 4.6 * waveBoost) * (0.22 * waveBoost);
  if (santaHeadPivot) santaHeadPivot.rotation.y = _santaSightLookYaw;

  if (flightSpeedMultiplier > 0.05 && (!genesisDirector || !genesisDirector.active) && frameCounter % 3 === 0) {
    tmpWorldPt.copy(convoySleighAnchor.position).addScaledVector(tmpTangent, -2.0);
    tmpWorldPt.y += 0.8;
    spawnParticle(tmpWorldPt, 'trail');
  }

  // 精确物理米距三排双列编队：头排鲁道夫 +11.6m、中排 +8.0m、后排 +4.4m（固定 3.6m 排距，过弯逐排自然递进侧倾！）
  const rowMeterOffsets = [11.6, 8.0, 4.4];

  for (const m of mooseConvoyUnits) {
    const dMoose = _convoyDistMeters + rowMeterOffsets[m.row];
    sampleConvoyLUT(dMoose, tmpPos, _convoySampleQuat, null, _convoyLatVec);

    const rowBob = Math.sin(elapsed * 1.65 - (m.row + 1) * 0.38) * 0.11;
    // _convoyLatVec 为当前槽位含侧倾的局部 +X 轴：m.idx%2===0 (sideOffset=-0.92) 严格位于局部 -X 侧并连接 Sleigh_ReinHook_L(-0.58)，100% 零交叉！
    m.anchor.position.copy(tmpPos).addScaledVector(_convoyLatVec, m.sideOffset);
    m.anchor.position.y += rowBob;
    m.anchor.quaternion.copy(_convoySampleQuat);

    // 解剖学精准四足空中飞驰步态（参考四足飞跃动力学：上升时昂首前探、下落时蓄力后蹬；前腕永远 >= 0 向后柔和折叠，绝不反向折断！）
    const gp = _convoyGallopPhase - m.row * 0.68 + (m.idx % 2) * 0.34;
    const surge = Math.sin(gp);
    const surgeVel = Math.cos(gp); // > 0 表示身体正在向上腾跃

    // 局部 +Z 为鼻尖前进方向：rotation.x < 0 表示昂首向上，与向上腾跃速度 surgeVel 完美同相！
    m.visual.position.y = surge * 0.085;
    m.visual.rotation.x = -surgeVel * 0.062;

    // 左右前肢轻微错相 (lead offset = 0.36 rad)：rotation.x < 0 向前伸展，rotation.x > 0 向后划水推进
    const phFL = gp;
    const phFR = gp + 0.36;
    const sFL = Math.sin(phFL);
    const cFL = Math.cos(phFL);
    const sFR = Math.sin(phFR);
    const cFR = Math.cos(phFR);

    // 左右后肢与前肢呈聚拢-伸展反相协调跃动
    const phBL = gp + Math.PI * 0.94;
    const phBR = phBL + 0.36;
    const sBL = Math.sin(phBL);
    const cBL = Math.cos(phBL);
    const sBR = Math.sin(phBR);
    const cBR = Math.cos(phBR);

    if (m.legs.FL) m.legs.FL.rotation.x = -sFL * 0.34 + 0.03;
    if (m.legs.FR) m.legs.FR.rotation.x = -sFR * 0.34 + 0.03;
    if (m.legs.BL) m.legs.BL.rotation.x = -sBL * 0.30 - 0.03;
    if (m.legs.BR) m.legs.BR.rotation.x = -sBR * 0.30 - 0.03;

    if (m.shins) {
      // 前小腿腕关节（Carpus）：严格保持 >= +0.06 rad 向后自然弯折，前摆提蹄时柔和收腕，前伸舒展时自然伸直！
      if (m.shins.FL) m.shins.FL.rotation.x = 0.06 + Math.max(0, cFL) * 0.36;
      if (m.shins.FR) m.shins.FR.rotation.x = 0.06 + Math.max(0, cFR) * 0.36;
      // 后小腿跗关节（Hock）：温和弹性屈伸，保持圆润流畅轮廓
      if (m.shins.BL) m.shins.BL.rotation.x = -0.05 + Math.max(0, -cBL) * 0.22;
      if (m.shins.BR) m.shins.BR.rotation.x = -0.05 + Math.max(0, -cBR) * 0.22;
    }
    // 颈部与头部微幅反向稳像点头，赋予灵动生命感
    if (m.headPiv) m.headPiv.rotation.x = surgeVel * 0.055;

    // 从跟随起伏的 m.visual 胸前红绒铃铛项圈精确采样世界坐标（彻底告别缰绳悬空脱离鹿身！）
    m.anchor.updateMatrixWorld(true);
    tmpWorldPt.set(0, 0.84, 0.56);
    m.visual.localToWorld(tmpWorldPt);

    if (m.idx % 2 === 0) reinLeftCurvePts[m.row].copy(tmpWorldPt);
    else reinRightCurvePts[m.row].copy(tmpWorldPt);
  }

  if (mooseConvoyUnits.length === 6) {
    if (sleighReinHookL && sleighReinHookR) {
      sleighReinHookL.getWorldPosition(reinLeftCurvePts[3]);
      sleighReinHookR.getWorldPosition(reinRightCurvePts[3]);
    }
    updateSmoothReinGeometry(reinLeftGeo, reinLeftCurvePts);
    updateSmoothReinGeometry(reinRightGeo, reinRightCurvePts);
  }
}

let frameCounter = 0;
const hudFpsPill = document.getElementById('hud-fps-pill');
let _fpsAccFrames = 0;
let _fpsLastSampleMs = performance.now();
let _emaDt = 1.0 / 60.0;
let _smoothElapsed = 0.0;
let _lowFpsStrikes = 0;
let _lastRenderW = initW;
let _lastRenderH = initH;
let _lastRenderPR = currentPixelRatio;
const _frameMsRing = new Float32Array(120);
const _frameMsSorted = new Float32Array(120);
let _frameMsIdx = 0;
let _frameMsCount = 0;
let _lastFrameDrawCalls = 0;
let _lastFrameTriangles = 0;
let _softwareWarnShown = false;
const _shakeSavedCamPos = new THREE.Vector3();
const _shakeRightVec = new THREE.Vector3();
const _shakeUpVec = new THREE.Vector3();

document.addEventListener('visibilitychange', () => {
  if (!document.hidden) {
    clock.getDelta();
    _emaDt = 1.0 / 60.0;
    _fpsAccFrames = 0;
    _fpsLastSampleMs = performance.now();
  }
});

function animate() {
  const realFrameDt = clock.getDelta();
  const rawDt = Math.min(realFrameDt, 0.05);
  if (realFrameDt > 0 && realFrameDt < 1.0) {
    _frameMsRing[_frameMsIdx] = realFrameDt * 1000.0;
    _frameMsIdx = (_frameMsIdx + 1) % 120;
    if (_frameMsCount < 120) _frameMsCount++;
  }
  _emaDt = THREE.MathUtils.lerp(_emaDt, Math.min(rawDt, 0.034), 0.22);
  const dt = _emaDt;
  _smoothElapsed += dt;
  const elapsed = _smoothElapsed;
  frameCounter++;
  _fpsAccFrames++;
  const nowSampleMs = performance.now();
  if (_fpsAccFrames >= 20 || nowSampleMs - _fpsLastSampleMs >= 520) {
    const fps = Math.round((_fpsAccFrames * 1000) / Math.max(1, nowSampleMs - _fpsLastSampleMs));
    let avgMs = 1000.0 / Math.max(1, fps);
    let p95Ms = avgMs;
    let p99Ms = avgMs;
    if (_frameMsCount > 0) {
      let sumMs = 0;
      for (let i = 0; i < _frameMsCount; i++) {
        const v = _frameMsRing[i];
        _frameMsSorted[i] = v;
        sumMs += v;
      }
      const sub = _frameMsSorted.subarray(0, _frameMsCount);
      sub.sort();
      avgMs = sumMs / _frameMsCount;
      p95Ms = sub[Math.min(_frameMsCount - 1, Math.floor(_frameMsCount * 0.95))];
      p99Ms = sub[Math.min(_frameMsCount - 1, Math.floor(_frameMsCount * 0.99))];
    }
    const drawCalls = _lastFrameDrawCalls;
    const triangles = _lastFrameTriangles;
    window.__perfStats = {
      fps: Math.min(144, Math.max(1, fps)),
      avgMs: Number(avgMs.toFixed(2)),
      p95Ms: Number(p95Ms.toFixed(2)),
      p99Ms: Number(p99Ms.toFixed(2)),
      drawCalls,
      triangles,
      dpr: Number(currentPixelRatio.toFixed(2)),
      gpu: _gpuRendererName,
      softwareWebGL: _isSoftwareWebGL,
    };
    if (hudFpsPill) {
      const shownFps = Math.min(144, Math.max(1, fps));
      hudFpsPill.textContent = _isSoftwareWebGL ? `${shownFps} FPS · 软渲` : `${shownFps} FPS`;
      const it = window.__introTelemetry;
      const introLine =
        it && !it.active && it.frames > 0
          ? `\n开场实测: ${it.frames}帧 | Avg ${it.avgMs}ms | P95 ${it.p95Ms}ms | P99 ${it.p99Ms}ms | Max ${it.maxMs}ms`
          : '';
      const ut = window.__unfoldTelemetry;
      const unfoldLine =
        ut && !ut.active && ut.frames > 0
          ? `\n展开实测: ${ut.frames}帧 | Avg ${ut.avgMs}ms | P95 ${ut.p95Ms}ms | P99 ${ut.p99Ms}ms | Max ${ut.maxMs}ms | 首8帧:[${ut.msList.slice(0, 8).join(',')}]ms | 半径:[${ut.radiiSamples.slice(0, 9).join('→')}m]`
          : '';
      const convoyLine = `\n空中巡礼: ${_currentConvoySightName} (进度 ${(flightProgress * 100).toFixed(1)}% | 侧倾 ${(_convoyBankRoll * 57.3).toFixed(1)}°) | 圣诞歌: ${musicBox && musicBox.isPlaying ? '开启' : '暂停'}`;
      hudFpsPill.title =
        `帧耗时 Avg ${avgMs.toFixed(1)}ms | P95 ${p95Ms.toFixed(1)}ms | P99 ${p99Ms.toFixed(1)}ms\n` +
        `批次 DrawCalls: ${drawCalls} | 三角面 Tris: ${triangles.toLocaleString()} | DPR: ${currentPixelRatio.toFixed(2)}\n` +
        `GPU: ${_gpuRendererName || 'WebGL2'}${_isSoftwareWebGL ? ' (检测到 CPU 软件光栅化，建议开启浏览器硬件加速)' : ''}` +
        convoyLine +
        introLine +
        unfoldLine;
    }
    // 单向滞回稳帧守护：在开场星核聚树运镜 (tree_genesis) 与粒子展开全园运镜 (isUnfoldingWorld) 期间严禁中途重建 MSAA/Bloom FBO，杜绝 FBO 重分配顿挫！
    const cinematicPlayingNow = Boolean(
      genesisDirector &&
        genesisDirector.active &&
        (genesisDirector.phase === 'tree_genesis' || genesisDirector.isUnfoldingWorld())
    );
    if (
      !cinematicPlayingNow &&
      _loadingFinishedAt > 0 &&
      nowSampleMs - _loadingFinishedAt > 1200 &&
      !document.hidden &&
      dynamicDprScale > 0.68
    ) {
      if (fps < 48) {
        _lowFpsStrikes++;
        if (_lowFpsStrikes >= 2) {
          dynamicDprScale = Math.max(0.66, dynamicDprScale * 0.84);
          _lowFpsStrikes = 0;
          syncRendererSize();
        }
      } else {
        _lowFpsStrikes = 0;
      }
    }
    _fpsAccFrames = 0;
    _fpsLastSampleMs = nowSampleMs;
  }

  auroraUniforms.uTime.value = elapsed;
  snowMat.uniforms.uTime.value = elapsed;
  auraMat.uniforms.uTime.value = elapsed;
  trailMat.uniforms.uTime.value = elapsed;

  snowMat.uniforms.uOpacity.value = THREE.MathUtils.lerp(
    snowMat.uniforms.uOpacity.value,
    targetSnowOpacity,
    1.0 - Math.exp(-4.0 * dt)
  );

  const introRunning = Boolean(genesisDirector && genesisDirector.active);
  const worldVisible = !introRunning || Boolean(genesisDirector && genesisDirector.isUnfoldingWorld());

  if (polarStar) polarStar.scale.setScalar(1.0 + 0.06 * Math.sin(elapsed * 3.2));
  if (worldVisible && campfireFlameMesh) {
    campfireFlameMesh.scale.set(
      1.0 + 0.08 * Math.sin(elapsed * 13.0),
      1.0 + 0.16 * Math.cos(elapsed * 17.0),
      1.0 + 0.08 * Math.cos(elapsed * 11.0)
    );
  }
  if (!introRunning) {
    const fireBoost = cozyStory ? cozyStory.getCampfireLightBoost() : 1.0;
    const flicker = 0.65 * Math.sin(elapsed * 8.4) + 0.42 * Math.cos(elapsed * 15.7) + 0.22 * Math.sin(elapsed * 23.1);
    campfireLight.intensity = (7.4 + flicker) * fireBoost;
    campfireLight.distance = 34.0 + (fireBoost - 1.0) * 14.0;
    sleighLight.intensity = 7.2;
    carouselCanopyWarm.intensity = 13.5;
  }

  // 开场星核聚树与纯净看照片阶段周边全园处于隐藏状态，彻底暂停未展开设施与摩天轮视频解码的后台空转！
  if (worldVisible) {
    updateAmusementParkRides(dt, elapsed);
    wonderlandFX.update(
      dt,
      elapsed,
      !introRunning && activeRideMode === 'none' ? playerGroup.position : null,
      playerGroup.rotation.y,
      playerState.onGround,
      playerState.onSkatingPond
    );
    updateConvoyAndSnowmen(dt, elapsed);
  } else if (parkRides.ferrisLedScreen) {
    parkRides.ferrisLedScreen.setActive(false);
  }
  if (!introRunning) {
    updatePlayerAndCamera(dt, elapsed);
  }
  if (genesisDirector && genesisDirector.active) {
    const wasTreeGenesis = genesisDirector.phase === 'tree_genesis';
    const wasUnfolding = genesisDirector.isUnfoldingWorld();
    genesisDirector.update(dt, elapsed, realFrameDt > 0 && realFrameDt < 1.0 ? realFrameDt : rawDt);
    if (wasTreeGenesis && window.__introTelemetry && window.__introTelemetry.active) {
      const it = window.__introTelemetry;
      const ms = Math.max(0.1, realFrameDt * 1000.0);
      it.frames++;
      it.sumMs += ms;
      if (ms > it.maxMs) it.maxMs = ms;
      it.msList.push(Number(ms.toFixed(2)));
      if (genesisDirector.phase !== 'tree_genesis' || !genesisDirector.active) {
        it.active = false;
        const sorted = [...it.msList].sort((a, b) => a - b);
        it.avgMs = sorted.length ? Number((it.sumMs / sorted.length).toFixed(2)) : 0;
        it.p95Ms = sorted.length ? Number(sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.95))].toFixed(2)) : 0;
        it.p99Ms = sorted.length ? Number(sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * 0.99))].toFixed(2)) : 0;
        it.maxMs = Number(it.maxMs.toFixed(2));
      }
    }
    if (wasUnfolding && window.__unfoldTelemetry && window.__unfoldTelemetry.active) {
      const t = window.__unfoldTelemetry;
      const ms = Math.max(0.1, realFrameDt * 1000.0);
      t.frames++;
      t.sumMs += ms;
      if (ms > t.maxMs) t.maxMs = ms;
      t.msList.push(Number(ms.toFixed(2)));
      if (t.frames === 1 || t.frames % 12 === 0) {
        t.radiiSamples.push(Number(genesisDirector.uWaveRadius.value.toFixed(1)));
      }
    }
  }
  if (treeMagic) {
    treeMagic.update(dt, elapsed);
  }
  if (!introRunning) {
    gameplay.update(dt, elapsed, {
      playerPos: playerGroup.position,
      playerYaw: playerGroup.rotation.y,
      onGround: playerState.onGround,
      onSkatingPond: playerState.onSkatingPond,
      activeRideMode,
      partySnowmen,
      plazaGreeterRefs,
      mascots: treeMagic ? treeMagic.mascots : null,
    });
  }
  if (cozyStory && worldVisible) {
    cozyStory.update(dt, elapsed, {
      playerPos: playerGroup.position,
      playerYaw: playerGroup.rotation.y,
      playerSpeed: playerState.currentSpeed,
      onSkatingPond: playerState.onSkatingPond,
      introRunning,
      activeRideMode,
      plazaGreeterRefs,
      partySnowmen,
      mascots: treeMagic ? treeMagic.mascots : null,
    });
  }
  // ⛄🔔🔥 同帧零延迟主角三大物理玩具双手真实解析 IK 结算（推雪球贴球 / 拉钟绳握绳后仰 / 烤棉花糖双手持签）！
  if (!introRunning && hero) {
    const toyIkTarget =
      activeRideMode === 'none' && cozyStory ? cozyStory.getHeroPhysicalToyIKTarget() : null;
    if (
      toyIkTarget &&
      toyIkTarget.kind === 'snowball' &&
      toyIkTarget.activelyRolling &&
      playerState.currentSpeed > 0.25
    ) {
      const faceBallYaw = Math.atan2(
        toyIkTarget.center.x - playerGroup.position.x,
        toyIkTarget.center.z - playerGroup.position.z
      );
      let yawDiff = faceBallYaw - playerGroup.rotation.y;
      while (yawDiff > Math.PI) yawDiff -= Math.PI * 2;
      while (yawDiff < -Math.PI) yawDiff += Math.PI * 2;
      playerGroup.rotation.y += yawDiff * (1.0 - Math.exp(-9.5 * dt));

      if (frameCounter % 4 === 0) {
        tmpWorldPt.set(
          toyIkTarget.center.x,
          sampleGroundHeight(toyIkTarget.center.x, toyIkTarget.center.z, 0.45, false) + 0.06,
          toyIkTarget.center.z
        );
        spawnParticle(tmpWorldPt, 'footstep');
      }
    }
    const bellGripWorldPt = hero.applySnowballPushIK(dt, {
      pushInfo: toyIkTarget,
      speed: playerState.currentSpeed,
      onGround: playerState.onGround,
      riding: activeRideMode !== 'none',
    });
    if (bellGripWorldPt && cozyStory) {
      cozyStory.setBellRopeHandGrip(bellGripWorldPt);
    }
  }
  fireworkManager.update(dt, elapsed, camera);

  // 静态建筑与林海阴影一次烘焙常驻复用（仅在漫游跨出 24m 区块时按步进刷新），彻底根除隔帧重绘阴影造成的奇偶帧耗时锯齿！
  if (!introRunning) {
    const inCentralPlaza =
      activeRideMode !== 'none' ||
      activeCamMode !== 'player' ||
      Math.hypot(playerGroup.position.x, playerGroup.position.z - 8.0) < 24.0;
    const snapX = inCentralPlaza
      ? 0.0
      : Math.round(playerGroup.position.x / SHADOW_TEXEL_SNAP) * SHADOW_TEXEL_SNAP;
    const snapZ = inCentralPlaza
      ? 8.0
      : Math.round(playerGroup.position.z / SHADOW_TEXEL_SNAP) * SHADOW_TEXEL_SNAP;
    if (keyDirLight.target.position.x !== snapX || keyDirLight.target.position.z !== snapZ) {
      keyDirLight.target.position.set(snapX, 0, snapZ);
      keyDirLight.position.copy(keyDirLight.target.position).add(KEY_LIGHT_OFFSET);
      renderer.shadowMap.needsUpdate = true;
    }
  }

  const handControllingNow = Boolean(
    treeMagic && (treeMagic.HAND.ptr.on || treeMagic.isScatterTransitioning())
  );
  if ((!introRunning || (genesisDirector && genesisDirector.isPhotoStage())) && !handControllingNow && frameCounter % 3 === 0) {
    updateAimReticleFeedback();
  }

  // 100% GPU 飘雪相机锚点同步（零 CPU 粒子循环、零 BufferAttribute 上传！）
  snowMat.uniforms.uCameraPos.value.copy(camera.position);

  if (_trailHasActive) {
    const tArr = trailGeo.attributes.position.array;
    const tSizeArr = trailGeo.attributes.aSize.array;
    let aliveAny = false;
    for (let i = 0; i < TRAIL_COUNT; i++) {
      const st = trailState[i];
      const i3 = i * 3;
      if (st.life > 0) {
        st.life -= dt;
        if (st.life > 0) {
          aliveAny = true;
          tArr[i3] += st.vx * dt;
          tArr[i3 + 1] += st.vy * dt;
          tArr[i3 + 2] += st.vz * dt;
          st.vy -= 0.45 * dt;
          tSizeArr[i] = st.baseSize * Math.max(0, st.life / st.maxLife);
        } else {
          tSizeArr[i] = 0;
        }
      } else {
        tSizeArr[i] = 0;
      }
    }
    trailGeo.attributes.position.needsUpdate = true;
    trailGeo.attributes.aSize.needsUpdate = true;
    if (_trailColorDirty) {
      trailGeo.attributes.aColor.needsUpdate = true;
      _trailColorDirty = false;
    }
    _trailHasActive = aliveAny;
    if (!aliveAny) {
      trailGeo.setDrawRange(0, 0);
    }
  }

  if (!introRunning && activeRideMode === 'none' && activeCamMode === 'chase') {
    sampleConvoyLUT(_convoyDistMeters + 6.2, tmpPos, null, tmpTangent, null);
    const baseFlightYaw = Math.atan2(-tmpTangent.x, -tmpTangent.z) + 0.62 + _chaseLookYawOffset;
    const effPitch = THREE.MathUtils.clamp(0.18 + _chaseLookPitchOffset, -0.45, 0.78);
    const orbitR = 10.8 * _chaseZoomDist;
    const horizR = orbitR * Math.cos(effPitch);

    _chaseCamPos.set(
      tmpPos.x + Math.sin(baseFlightYaw) * horizR,
      Math.max(3.5, tmpPos.y + Math.sin(effPitch) * orbitR + 1.15),
      tmpPos.z + Math.cos(baseFlightYaw) * horizR
    );
    _chaseLook.copy(tmpPos).addScaledVector(tmpTangent, 1.0);
    _chaseLook.y += 0.92;
    camera.position.lerp(_chaseCamPos, 1.0 - Math.exp(-5.6 * dt));
    camera.lookAt(_chaseLook);
    controls.target.copy(_chaseLook);
  } else if (
    !introRunning &&
    activeRideMode === 'none' &&
    activeCamMode !== 'player' &&
    !(cozyStory && cozyStory.isStageActive())
  ) {
    if (camTransitionAlpha > 0.002) {
      const k = 1.0 - Math.exp(-4.8 * dt);
      camera.position.lerp(desiredCamPos, k);
      controls.target.lerp(desiredCamTarget, k);
      camTransitionAlpha *= 1.0 - k * 0.85;
    }
    controls.update();
  }

  // 同步手机端虚拟摇杆显隐与跳跃/下车按钮文案（骑乘驯鹿时保留摇杆自由控向，跳跃键变为长按踏空飞！）
  document.body.classList.toggle(
    'riding-attraction',
    activeRideMode !== 'none' && activeRideMode !== 'reindeer'
  );
  const anyModalOrCover = Boolean(document.querySelector('.tm-modal.show'));
  document.body.classList.toggle('modal-or-cover-open', anyModalOrCover);
  if (touchJumpBtn) {
    const wantTxt =
      activeRideMode === 'reindeer'
        ? '🪽 长按飞'
        : activeRideMode !== 'none'
          ? '🚪 下车'
          : '⬆️ 跳跃';
    if (touchJumpBtn.textContent !== wantTxt) touchJumpBtn.textContent = wantTxt;
  }

  if (_isSoftwareWebGL && !_softwareWarnShown && !introRunning) {
    _softwareWarnShown = true;
    showWishToast('💡 检测到当前处于软件渲染模式（未启用独立/集成显卡硬件加速），在浏览器设置中开启「图形硬件加速」可获 120 FPS 满帧丝滑体验');
  }

  // Game Feel (trauma²) 仅在最终渲染瞬间施加微幅不可公度双正弦视觉呼吸冲量，渲染后立即归还相机精确坐标（绝不污染跟随物理！）
  let appliedShake = false;
  if (_cameraTrauma > 0.001) {
    _cameraTrauma = Math.max(0.0, _cameraTrauma - dt * 1.55);
    _cameraTraumaTime += dt;
    if (!introRunning && _cameraShakeStrength > 0.01) {
      const shakeMag = _cameraTrauma * _cameraTrauma * 0.085 * _cameraShakeStrength;
      if (shakeMag > 0.0002) {
        const ox = (Math.sin(_cameraTraumaTime * 31.7) + 0.5 * Math.sin(_cameraTraumaTime * 53.3)) * 0.667 * shakeMag;
        const oy = (Math.cos(_cameraTraumaTime * 27.1) + 0.5 * Math.cos(_cameraTraumaTime * 47.9)) * 0.667 * shakeMag;
        _shakeSavedCamPos.copy(camera.position);
        camera.updateMatrixWorld();
        _shakeRightVec.setFromMatrixColumn(camera.matrixWorld, 0);
        _shakeUpVec.setFromMatrixColumn(camera.matrixWorld, 1);
        camera.position.addScaledVector(_shakeRightVec, ox).addScaledVector(_shakeUpVec, oy);
        appliedShake = true;
      }
    }
  }

  renderer.info.reset();
  composer.render();
  if (renderer.info && renderer.info.render) {
    _lastFrameDrawCalls = renderer.info.render.calls;
    _lastFrameTriangles = renderer.info.render.triangles;
  }

  if (appliedShake) {
    camera.position.copy(_shakeSavedCamPos);
  }
}

loadAllModels();
renderer.setAnimationLoop(animate);

function syncRendererSize() {
  syncMobileLandscapeViewport();
  const pr = computeTargetPixelRatio();
  const appSz = getAppSize();
  const w = Math.max(2, container.clientWidth || appSz.width);
  const h = Math.max(2, container.clientHeight || appSz.height);
  if (w === _lastRenderW && h === _lastRenderH && Math.abs(pr - _lastRenderPR) < 1e-3) {
    return;
  }
  _lastRenderW = w;
  _lastRenderH = h;
  _lastRenderPR = pr;
  currentPixelRatio = pr;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setPixelRatio(pr);
  renderer.setSize(w, h);
  composer._pixelRatio = pr;
  composer.setSize(w, h);
  fireworkManager.setViewportHeight(h * pr);
  if (treeMagic) treeMagic.onResize();
  if (genesisDirector) genesisDirector.onResize();
  snowMat.uniforms.uPixelRatio.value = pr;
  auraMat.uniforms.uPixelRatio.value = pr;
  trailMat.uniforms.uPixelRatio.value = pr;
}

window.addEventListener('resize', syncRendererSize);
if (typeof ResizeObserver !== 'undefined') {
  new ResizeObserver(() => syncRendererSize()).observe(container);
}
