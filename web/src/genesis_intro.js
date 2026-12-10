/**
 * 星核创世 · 圣树纯净手势赏照片 · 万粒星尘全园展开引擎 v26.1 (genesis_intro.js)
 * 完整三幕交互式史诗序章：
 *  1. 【Stage 1: 星核创世聚树 (tree_genesis, 0.0s ~ 8.85s)】
 *     纯邃丝绒银河暗夜中星钻点火 -> 五旋臂星盘汇聚 -> 螺旋粒子攀升凝结成 7 层棱镜星钻圣诞树 + 树巅幻彩星云水晶球冠；
 *     同时后台静默预载 MediaPipe 离线模型并自动请求开启零镜头框摄像头手势权限！
 *  2. 【Stage 2: 纯净单按钮圣树相册鉴赏 (photo_stage, 零杂项功能按钮)】
 *     开场聚树完成后，界面不展示任何多余功能按钮或顶部横幅，仅保留底部正中央唯一一个「✨ 展开场景」按钮；
 *     相机权限自动开启，用户可直接隔空手势控制圣树展开查看照片（✋张掌散开 360° 拍立得星河、👋左右挥手旋转圣树/切图、☝️+🤏捏合放大查看照片、✊握拳合拢/关图），亦支持鼠标/触屏直点浏览；
 *  3. 【Stage 3: 万粒星河粒子向外展开全园 (world_unfold, 4.85s 纯 GPU 粒子创世特效)】
 *     点击「✨ 展开场景」后，22,600+ 颗纯 GPU 螺旋星河粒子光潮 + 全园地标星尘喷泉由圣树中心向四周扩散，
 *     逐圈凝结唤醒地毯礼盒、圣诞老人雪人、蒸汽火车、红木雪屋、摩天轮、旋转木马、巨龙过山车与极光天幕！
 */
import * as THREE from 'three';

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (x, a, b) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const easeOutCubic = (t) => 1 - Math.pow(1 - clamp(t), 3);
const easeInOutCubic = (t) => {
  const x = clamp(t);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};

function makeRng(seed = 20261225) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function createAnamorphicBurstTexture() {
  const W = 512;
  const H = 256;
  const cv = document.createElement('canvas');
  cv.width = W;
  cv.height = H;
  const ctx = cv.getContext('2d');
  const cx = W * 0.5;
  const cy = H * 0.5;

  const coreG = ctx.createRadialGradient(cx, cy, 0, cx, cy, H * 0.46);
  coreG.addColorStop(0.0, 'rgba(255, 255, 255, 1.0)');
  coreG.addColorStop(0.10, 'rgba(255, 244, 212, 0.92)');
  coreG.addColorStop(0.28, 'rgba(148, 224, 255, 0.36)');
  coreG.addColorStop(0.62, 'rgba(130, 108, 255, 0.08)');
  coreG.addColorStop(1.0, 'rgba(0, 0, 0, 0.0)');
  ctx.fillStyle = coreG;
  ctx.fillRect(0, 0, W, H);

  const hStreak = ctx.createLinearGradient(0, cy, W, cy);
  hStreak.addColorStop(0.0, 'rgba(110, 210, 255, 0.0)');
  hStreak.addColorStop(0.22, 'rgba(135, 225, 255, 0.42)');
  hStreak.addColorStop(0.44, 'rgba(255, 246, 220, 0.95)');
  hStreak.addColorStop(0.50, 'rgba(255, 255, 255, 1.0)');
  hStreak.addColorStop(0.56, 'rgba(255, 246, 220, 0.95)');
  hStreak.addColorStop(0.78, 'rgba(255, 185, 235, 0.42)');
  hStreak.addColorStop(1.0, 'rgba(180, 140, 255, 0.0)');
  ctx.fillStyle = hStreak;
  ctx.beginPath();
  ctx.ellipse(cx, cy, W * 0.49, 4.8, 0, 0, Math.PI * 2);
  ctx.fill();

  for (const [ang, rx, ry, alpha] of [
    [Math.PI * 0.5, H * 0.45, 2.8, 0.82],
    [Math.PI * 0.25, H * 0.32, 1.8, 0.44],
    [-Math.PI * 0.25, H * 0.32, 1.8, 0.44],
  ]) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(ang);
    const rg = ctx.createLinearGradient(-rx, 0, rx, 0);
    rg.addColorStop(0.0, 'rgba(255, 245, 220, 0.0)');
    rg.addColorStop(0.5, `rgba(255, 252, 240, ${alpha})`);
    rg.addColorStop(1.0, 'rgba(255, 245, 220, 0.0)');
    ctx.fillStyle = rg;
    ctx.beginPath();
    ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export class CosmicGenesisDirector {
  constructor(options) {
    this.scene = options.scene;
    this.camera = options.camera;
    this.controls = options.controls;
    this.treeMagic = options.treeMagic;
    this.auroraUniforms = options.auroraUniforms;
    this.musicBox = options.musicBox;
    this.fireworkManager = options.fireworkManager || null;
    this.getAudioContext = options.getAudioContext || (() => null);
    this.onToast = options.onToast || (() => {});
    this.uWorldRevealRadius = options.uWorldRevealRadius || { value: 9999.0 };
    this.onEnterPhotoStage = options.onEnterPhotoStage || null;
    this.onBeforeUnfold = options.onBeforeUnfold || null;
    this.onComplete = options.onComplete || (() => {});
    this.isMobile = Boolean(options.isMobile);

    this.TREE_GENESIS_DURATION = 8.85;
    this.WORLD_UNFOLD_DURATION = 6.20;

    // 'idle' | 'tree_genesis' | 'photo_stage' | 'world_unfold'
    this.phase = 'idle';
    this.active = false;
    this.finished = false;
    this.elapsed = 0;
    this.unfoldElapsed = 0;
    this._genesisStartMs = 0;
    this._unfoldStartMs = 0;
    this._unfoldFirstFrame = false;
    this._baseCameraFov = this.camera ? this.camera.fov || 52 : 52;

    this._burstChimePlayed = false;
    this._crownChimePlayed = false;
    this._autoGestureTriggered = false;
    this._modelPreloaded = false;

    this.worldItems = [];
    this.landmarkAnchors = [];
    this.environmentHooks = null;

    this.fxGroup = new THREE.Group();
    this.fxGroup.name = 'CosmicGenesis_FXRoot';
    this.fxGroup.visible = false;
    this.scene.add(this.fxGroup);

    this.uTime = { value: 0 };
    this.uIntroTime = { value: 0 };
    this.uPointsScale = { value: 600 };
    this.uUnfoldProg = { value: 0 };
    this.uWaveRadius = { value: 0 };

    this._lookTarget = new THREE.Vector3();
    this._photoCamPos = new THREE.Vector3(0, 5.15, 23.6);
    this._photoLookPos = new THREE.Vector3(0, 7.55, 0);
    this._unfoldStartCamPos = new THREE.Vector3(0, 5.15, 23.6);
    this._unfoldStartLookPos = new THREE.Vector3(0, 7.55, 0);
    this._endCamPos = new THREE.Vector3(0, 3.0, 24.0);
    this._endLookPos = new THREE.Vector3(0, 2.2, 12.0);
    this._savedOrbitMin = 2.5;
    this._savedOrbitMax = 175.0;

    this._skipBtn = null;
    this._stageHud = null;
    this.unfoldRingMesh = null;
    this.landmarkFountainPts = null;

    this._buildGenesisTreeFX();
    this._buildUnfoldStarlightWave();
    this._buildStageUI();
    this.onResize();
  }

  isPhotoStage() {
    return this.active && this.phase === 'photo_stage';
  }

  isUnfoldingWorld() {
    return this.active && this.phase === 'world_unfold';
  }

  onResize() {
    const h = document.documentElement.classList.contains('force-mobile-landscape')
      ? window.innerWidth || 390
      : window.innerHeight || 720;
    const pr = Math.min(window.devicePixelRatio || 1, 1.5);
    this.uPointsScale.value = (h * pr) / (2 * Math.tan(THREE.MathUtils.degToRad((this.camera.fov || 52) * 0.5)));
  }

  /* ============================================================================
   * 1. 第一幕：星核点火 + 五旋臂星河汇聚成树粒子系统
   * ========================================================================== */
  _buildGenesisTreeFX() {
    const r = makeRng(20261206);
    const rand = (a, b) => a + (b - a) * r();
    const col = new THREE.Color();

    const burstTex = createAnamorphicBurstTexture();
    this.seedBurstSprite = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: burstTex,
        transparent: true,
        opacity: 0,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    this.seedBurstSprite.position.set(0, 1.15, 0);
    this.seedBurstSprite.scale.set(12, 6, 1);
    this.fxGroup.add(this.seedBurstSprite);

    const shockGeo = new THREE.PlaneGeometry(58, 58, 1, 1);
    shockGeo.rotateX(-Math.PI * 0.5);
    this.cosmicShockPlane = new THREE.Mesh(
      shockGeo,
      new THREE.ShaderMaterial({
        uniforms: {
          uIntroTime: this.uIntroTime,
        },
        vertexShader: /* glsl */ `
          varying vec2 vP;
          void main() {
            vP = position.xz;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }
        `,
        fragmentShader: /* glsl */ `
          uniform float uIntroTime;
          varying vec2 vP;
          void main() {
            float t = uIntroTime;
            if (t < 0.55 || t > 9.4) discard;
            float rad = length(vP);
            if (rad > 28.5) discard;

            float p1 = clamp((t - 0.62) / 3.8, 0.0, 1.5);
            float rFront = p1 * 24.0;
            if (t < 2.02 && rad > rFront + 2.4) discard;

            float ang = atan(vP.y, vP.x);
            float ring1 = exp(-pow((rad - rFront) / (0.42 + p1 * 0.85), 2.0)) * (1.0 - smoothstep(0.75, 1.35, p1));

            float p2 = clamp((t - 1.15) / 4.2, 0.0, 1.5);
            float rFront2 = p2 * 18.5;
            float ring2 = exp(-pow((rad - rFront2) / 0.35, 2.0)) * (1.0 - smoothstep(0.70, 1.30, p2)) * 0.72;

            float baseAppear = smoothstep(2.0, 3.6, t) * (1.0 - smoothstep(8.0, 9.3, t));
            float swirl = 0.5 + 0.5 * sin(rad * 3.4 - t * 2.8 + sin(ang * 5.0 - t * 1.6) * 0.8);
            float baseDisc = exp(-rad * 0.22) * swirl * baseAppear * 0.42;

            float total = ring1 + ring2 + baseDisc;
            if (total <= 0.004) discard;

            vec3 cCyan = vec3(0.52, 0.88, 1.0);
            vec3 cGold = vec3(1.0, 0.86, 0.52);
            vec3 cViolet = vec3(0.84, 0.58, 1.0);
            vec3 c = mix(cGold, cCyan, smoothstep(2.0, 14.0, rad));
            c = mix(c, cViolet, 0.35 * (0.5 + 0.5 * sin(ang * 3.0 + t)));
            gl_FragColor = vec4(c * (1.15 + ring1 * 0.8), clamp(total * 0.85, 0.0, 1.0));
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    this.cosmicShockPlane.position.set(0, 0.52, 0);
    this.fxGroup.add(this.cosmicShockPlane);

    const N = this.isMobile ? 3600 : 6400;
    const gStart = new Float32Array(N * 3);
    const gTarget = new Float32Array(N * 3);
    const gCol = new Float32Array(N * 3);
    const gMeta = new Float32Array(N * 4);

    const palette = ['#fff6e0', '#ffd97d', '#9ee8ff', '#ffd1f0', '#7af5e2', '#c8a6ff', '#ffffff', '#ffbe5c'];
    const treeH = 13.15;
    const treeY0 = 0.68;
    const treeRb = 4.88;

    for (let i = 0; i < N; i++) {
      const h = 1 - Math.sqrt(r()) * 0.992;
      const tierF = (h * 7) % 1;
      const flare = Math.pow(1 - tierF, 1.38);
      const rTree = (treeRb * Math.pow(Math.max(0, 1 - h), 1.02) * (0.64 + 0.36 * flare) + 0.08) * rand(0.88, 1.05);
      const aTree = i * 2.39996 + rand(-0.2, 0.2);

      gTarget[i * 3] = Math.sin(aTree) * rTree;
      gTarget[i * 3 + 1] = treeY0 + h * treeH;
      gTarget[i * 3 + 2] = Math.cos(aTree) * rTree;

      const arm = i % 5;
      const diskR = 2.6 + Math.pow(r(), 0.78) * 25.5;
      const armAng = (arm / 5) * Math.PI * 2 + diskR * 0.26 + rand(-0.32, 0.32);
      gStart[i * 3] = Math.cos(armAng) * diskR;
      gStart[i * 3 + 1] = 0.55 + rand(-0.45, 0.85) * (diskR / 18.0);
      gStart[i * 3 + 2] = Math.sin(armAng) * diskR;

      const hex = palette[Math.floor(r() * palette.length)];
      col.set(hex);
      gCol[i * 3] = col.r;
      gCol[i * 3 + 1] = col.g;
      gCol[i * 3 + 2] = col.b;

      const sz = rand(0.08, 0.21) * (tierF < 0.16 ? 1.3 : 1.0);
      const delay = h * 0.68 + rand(0.0, 0.22);
      gMeta[i * 4] = sz;
      gMeta[i * 4 + 1] = delay;
      gMeta[i * 4 + 2] = r() * Math.PI * 2;
      gMeta[i * 4 + 3] = h;
    }

    const genGeo = new THREE.BufferGeometry();
    genGeo.setAttribute('position', new THREE.BufferAttribute(gStart, 3));
    genGeo.setAttribute('aTarget', new THREE.BufferAttribute(gTarget, 3));
    genGeo.setAttribute('aColor', new THREE.BufferAttribute(gCol, 3));
    genGeo.setAttribute('aMeta', new THREE.BufferAttribute(gMeta, 4));

    this.genesisStreamPts = new THREE.Points(
      genGeo,
      new THREE.ShaderMaterial({
        uniforms: {
          uIntroTime: this.uIntroTime,
          uScale: this.uPointsScale,
        },
        vertexShader: /* glsl */ `
          attribute vec3 aTarget;
          attribute vec3 aColor;
          attribute vec4 aMeta;
          uniform float uIntroTime;
          uniform float uScale;
          varying vec3 vColor;
          varying float vAlpha;

          void main() {
            float t = uIntroTime;
            float sz = aMeta.x;
            float delay = aMeta.y;
            float rnd = aMeta.z;
            float hNorm = aMeta.w;

            float burstOut = smoothstep(0.65, 2.45 + fract(rnd) * 0.6, t);
            burstOut = 1.0 - pow(1.0 - burstOut, 3.0);

            float diskSpin = (t - 0.8) * (0.52 + 0.35 / (1.0 + length(position.xz) * 0.12));
            float cs = cos(diskSpin);
            float ss = sin(diskSpin);
            vec3 diskPos = vec3(
              (position.x * cs - position.z * ss) * burstOut,
              mix(1.15, position.y, burstOut),
              (position.x * ss + position.z * cs) * burstOut
            );

            float climbStart = 3.45 + delay * 2.85;
            float climbProg = clamp((t - climbStart) / 1.85, 0.0, 1.0);
            float f = climbProg * climbProg * (3.0 - 2.0 * climbProg);

            float vortexSpin = (1.0 - f) * (8.5 - hNorm * 3.0);
            float cv = cos(vortexSpin);
            float sv = sin(vortexSpin);
            vec3 spiraledTarget = vec3(
              aTarget.x * cv - aTarget.z * sv,
              aTarget.y,
              aTarget.x * sv + aTarget.z * cv
            );

            vec3 curPos = mix(diskPos, spiraledTarget, f);
            curPos.y += sin(climbProg * 3.14159265) * (0.8 + 1.4 * (1.0 - hNorm));

            float fadeIn = smoothstep(0.62, 1.35, t);
            float handoffFade = 1.0 - smoothstep(7.6 + hNorm * 0.7, 8.8, t);
            float alpha = fadeIn * handoffFade;

            vec4 mv = modelViewMatrix * vec4(curPos, 1.0);
            float dist = -mv.z;
            if (alpha <= 0.002 || dist <= 0.8) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vColor = vec3(0.0);
              vAlpha = 0.0;
              return;
            }
            float tw = 0.55 + 0.45 * sin(t * 5.2 + rnd * 12.0);
            float climbFlash = sin(climbProg * 3.14159265);
            float coreSpreadCalm = 0.40 + 0.60 * burstOut;
            gl_Position = projectionMatrix * mv;
            gl_PointSize = clamp(sz * coreSpreadCalm * (1.0 + climbFlash * 0.58) * uScale * (0.78 + 0.40 * tw) / dist, 1.2, 16.5);
            vColor = aColor * (0.92 + climbFlash * 0.88 + tw * 0.42);
            vAlpha = alpha * (0.28 + 0.72 * burstOut) * (0.65 + 0.35 * tw);
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vColor;
          varying float vAlpha;
          void main() {
            if (vAlpha <= 0.002) discard;
            vec2 uv = gl_PointCoord - 0.5;
            float d = length(uv);
            if (d > 0.5) discard;
            float core = exp(-d * d * 24.0);
            float crossSpike = (exp(-abs(uv.x) * 28.0) * exp(-abs(uv.y) * 6.0) + exp(-abs(uv.y) * 28.0) * exp(-abs(uv.x) * 6.0)) * 0.45;
            float a = clamp((core + crossSpike) * vAlpha, 0.0, 1.0);
            gl_FragColor = vec4(vColor * (core * 1.25 + crossSpike + 0.25), a);
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    this.genesisStreamPts.frustumCulled = false;
    this.fxGroup.add(this.genesisStreamPts);
  }

  /* ============================================================================
   * 2. 第三幕：三层纯 GPU 粒子创世特效（贴地星环光潮 + 14,000 粒十二旋臂星尘浪锋 + 12,000 粒全园 3D 轮廓聚形粒子茧）
   * ========================================================================== */
  _buildUnfoldStarlightWave() {
    const r = makeRng(88251225);
    const rand = (a, b) => a + (b - a) * r();
    const col = new THREE.Color();

    // A0) 贴合起伏雪原地形的「星尘创世冲击波光环带」(unfoldRingMesh)：清晰勾勒向四周推进的流金极光粒子锋面！
    const ringGeo = new THREE.RingGeometry(1.2, 252.0, 96, 56);
    ringGeo.rotateX(-Math.PI * 0.5);
    this.unfoldRingMesh = new THREE.Mesh(
      ringGeo,
      new THREE.ShaderMaterial({
        uniforms: {
          uUnfoldProg: this.uUnfoldProg,
          uWaveRadius: this.uWaveRadius,
          uTime: this.uTime,
        },
        vertexShader: /* glsl */ `
          varying vec2 vXZ;
          void main() {
            vec3 p = position;
            float rad = length(p.xz);
            float midBlend = clamp((rad - 36.0) / 52.0, 0.0, 1.0);
            float hills = (0.46 * sin(p.x * 0.036 + 0.3) * cos(-p.z * 0.034 - 0.2)
              + 0.24 * sin(p.x * 0.072 + p.z * 0.065)) * midBlend;
            float ridgeT = max(0.0, (rad - 126.0) / 119.0);
            float ang = atan(-p.z, p.x);
            float peaks = 1.0 + 0.34 * sin(ang * 5.0 + 0.7) + 0.24 * cos(ang * 8.0 - 1.2);
            float alpine = pow(ridgeT, 1.8) * 38.0 * peaks;
            p.y = 0.58 + hills + alpine;
            vXZ = p.xz;
            gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0);
          }
        `,
        fragmentShader: /* glsl */ `
          uniform float uUnfoldProg;
          uniform float uWaveRadius;
          uniform float uTime;
          varying vec2 vXZ;

          void main() {
            if (uUnfoldProg <= 0.001 || uUnfoldProg >= 0.998) discard;
            float rad = length(vXZ);
            if (rad > uWaveRadius + 3.2 || rad < max(1.6, uWaveRadius - 24.0)) discard;

            float ang = atan(vXZ.y, vXZ.x);
            float wobble = sin(ang * 12.0 - uTime * 3.8) * 0.65 + cos(ang * 5.0 + uTime * 2.2) * 0.45;
            float dFront = rad - (uWaveRadius + wobble);

            // 主锋面精致纤薄流金极光星环 + 次级冰青涟漪（严控 HDR 输出防止 Additive 叠加炸白，凸显上方每一颗独立星尘粒子！）
            float crest = exp(-pow(dFront / 0.85, 2.0));
            float subRing = exp(-pow((dFront + 4.8) / 1.4, 2.0)) * 0.45;
            float wakeMask = smoothstep(-15.0, -0.8, dFront) * (1.0 - smoothstep(-0.3, 1.6, dFront));
            float grain = fract(sin(dot(floor(vXZ * 6.5), vec2(127.1, 311.7))) * 43758.5453);
            float sparkle = step(0.84, fract(grain * 17.3 + uTime * 2.2)) * wakeMask * 0.42;

            float fadeEnv = smoothstep(0.0, 0.05, uUnfoldProg) * (1.0 - smoothstep(0.85, 1.0, uUnfoldProg));
            // 近中心小半径时自动压低环带不透明度，避免起手覆盖圣诞树广场造成团白过曝
            float innerCalm = smoothstep(3.5, 20.0, uWaveRadius);
            float alpha = clamp((crest * 0.46 + subRing * 0.24 + wakeMask * 0.05 + sparkle) * fadeEnv * (0.28 + 0.72 * innerCalm), 0.0, 0.56);
            if (alpha <= 0.005) discard;

            vec3 cGold = vec3(0.96, 0.76, 0.28);
            vec3 cCyan = vec3(0.10, 0.82, 0.78);
            vec3 cRose = vec3(0.92, 0.44, 0.78);
            vec3 col = mix(cCyan, cGold, clamp(crest * 0.95 + grain * 0.30, 0.0, 1.0));
            col = mix(col, cRose, 0.22 * (0.5 + 0.5 * sin(ang * 6.0 - uTime * 2.0)));
            gl_FragColor = vec4(col * (0.48 + crest * 0.24), alpha);
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        side: THREE.DoubleSide,
      })
    );
    this.unfoldRingMesh.frustumCulled = false;
    this.unfoldRingMesh.visible = false;
    this.unfoldRingMesh.renderOrder = 2;
    this.fxGroup.add(this.unfoldRingMesh);

    // A) 14,000 颗高清晰度十二旋臂星河粒子光潮（82% 密集锁死扩张波锋面翻涌升腾，远近全景皆璀璨分明！）
    const W_COUNT = this.isMobile ? 7200 : 14000;
    const wPos = new Float32Array(W_COUNT * 3); // x: baseAngle, y: treeOriginY, z: trailBand(0..1)
    const wCol = new Float32Array(W_COUNT * 3);
    const wMeta = new Float32Array(W_COUNT * 4); // x: size, y: curlHeight, z: phase, w: crossStarFlag

    const wavePalette = [
      '#ffe078',
      '#fff8e2',
      '#4efae6',
      '#7ee0ff',
      '#ff94d6',
      '#ffc24c',
      '#ffffff',
      '#c8a4ff',
    ];

    for (let i = 0; i < W_COUNT; i++) {
      const arm = i % 12;
      const isArmCrest = r() < 0.82;
      const baseAng = isArmCrest
        ? (arm / 12) * Math.PI * 2 + rand(-0.24, 0.24)
        : r() * Math.PI * 2;
      const treeOriginY = 0.8 + Math.pow(r(), 1.2) * 12.2;
      const trailLag = isArmCrest ? Math.pow(r(), 2.4) * 0.18 : 0.06 + r() * 0.76;

      wPos[i * 3] = baseAng;
      wPos[i * 3 + 1] = treeOriginY;
      wPos[i * 3 + 2] = trailLag;

      const isCross = r() < 0.30 ? 1.0 : 0.0;
      col.set(wavePalette[Math.floor(r() * wavePalette.length)]).multiplyScalar(isCross > 0.5 ? 0.96 : 0.76);
      wCol[i * 3] = col.r;
      wCol[i * 3 + 1] = col.g;
      wCol[i * 3 + 2] = col.b;

      wMeta[i * 4] = isCross > 0.5 ? rand(0.16, 0.28) : rand(0.08, 0.17);
      wMeta[i * 4 + 1] = isArmCrest ? rand(1.0, 7.2) : rand(0.4, 3.8);
      wMeta[i * 4 + 2] = r() * Math.PI * 2;
      wMeta[i * 4 + 3] = isCross;
    }

    const wGeo = new THREE.BufferGeometry();
    wGeo.setAttribute('position', new THREE.BufferAttribute(wPos, 3));
    wGeo.setAttribute('aColor', new THREE.BufferAttribute(wCol, 3));
    wGeo.setAttribute('aMeta', new THREE.BufferAttribute(wMeta, 4));

    this.unfoldWavePts = new THREE.Points(
      wGeo,
      new THREE.ShaderMaterial({
        uniforms: {
          uUnfoldProg: this.uUnfoldProg,
          uWaveRadius: this.uWaveRadius,
          uTime: this.uTime,
          uScale: this.uPointsScale,
        },
        vertexShader: /* glsl */ `
          attribute vec3 aColor;
          attribute vec4 aMeta;
          uniform float uUnfoldProg;
          uniform float uWaveRadius;
          uniform float uTime;
          uniform float uScale;
          varying vec3 vColor;
          varying float vAlpha;
          varying float vCross;

          void main() {
            float prog = uUnfoldProg;
            if (prog <= 0.001 || prog >= 0.999) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vColor = vec3(0.0);
              vAlpha = 0.0;
              vCross = 0.0;
              return;
            }

            float baseAng = position.x;
            float originY = position.y;
            float lag = position.z;
            float sz = aMeta.x;
            float curlH = aMeta.y;
            float ph = aMeta.z;
            vCross = aMeta.w;

            // 82% 核心粒子紧密咬合扩张波峰面 uWaveRadius，形成极具体量感的环状奔涌粒子潮！
            float curR = max(2.0, uWaveRadius - lag * (7.2 + uWaveRadius * 0.28) + (fract(ph * 5.7) - 0.5) * 2.2);
            float crestDist = abs(curR - uWaveRadius);
            float crestFactor = exp(-crestDist * 0.18);

            // 十二道螺旋星臂随半径舒展旋转
            float spiralTwist = curR * 0.046 - prog * 2.8 + sin(ph * 5.0 + uTime * 2.8) * 0.08;
            float ang = baseAng + spiralTwist;

            // 精确贴合雪岛与外围高山地形抬升 + 波峰处翻腾起三维璀璨粒子浪冠
            float ridgeT = max(0.0, (curR - 124.0) / 116.0);
            float terrainY = 0.58 + ridgeT * ridgeT * 34.0;
            float swoopFromTree = pow(1.0 - smoothstep(0.0, 0.13, prog), 2.0);
            float floatUp = smoothstep(0.08, 0.96, prog) * (2.2 + fract(ph * 7.3) * 7.8) * lag;

            float curY = mix(terrainY, originY, swoopFromTree)
              + crestFactor * curlH * (0.42 + 0.58 * abs(sin(ang * 6.0 + uTime * 5.0 + ph * 3.0)))
              + floatUp;

            vec3 worldP = vec3(cos(ang) * curR, curY, sin(ang) * curR);
            vec4 mv = modelViewMatrix * vec4(worldP, 1.0);
            float dist = -mv.z;

            float envFade = smoothstep(0.0, 0.035, prog) * (1.0 - smoothstep(0.86, 1.0, prog));
            if (dist <= 0.8 || envFade <= 0.002) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vAlpha = 0.0;
              return;
            }

            float tw = 0.58 + 0.42 * sin(uTime * 7.5 + ph * 13.0);
            // 小半径起始阶段自动降低单颗粒子不透明度上限，防止上万颗粒子在近距离圆周堆叠过曝成白光墙，让圣诞树与地毯小火车始终清晰通透！
            float densityCalm = 0.24 + 0.76 * smoothstep(3.0, 26.0, uWaveRadius);
            gl_Position = projectionMatrix * mv;
            float ptSz = sz * (1.0 + crestFactor * 0.45) * uScale * (0.82 + 0.30 * tw) / dist;
            gl_PointSize = clamp(ptSz, 1.5, 11.5);
            vColor = aColor * (0.68 + crestFactor * 0.48 + tw * 0.24);
            vAlpha = envFade * densityCalm * (0.34 + 0.38 * crestFactor) * (0.68 + 0.32 * tw);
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
            float core = exp(-d * d * 20.0);
            float spike = 0.0;
            if (vCross > 0.5) {
              spike = (exp(-abs(uv.x) * 28.0) * exp(-abs(uv.y) * 5.0) + exp(-abs(uv.y) * 28.0) * exp(-abs(uv.x) * 5.0)) * 0.90;
            }
            float a = clamp((core + spike) * vAlpha, 0.0, 1.0);
            gl_FragColor = vec4(vColor * (core * 1.18 + spike), a);
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    this.unfoldWavePts.frustumCulled = false;
    this.unfoldWavePts.visible = false;
    this.fxGroup.add(this.unfoldWavePts);
  }

  /**
   * 围绕全园全部核心景物、8 座红木雪屋、环树火车、奶龙摩天轮垂直巨环、旋转木马、过山车回环与松林构建 12,000 粒「三维轮廓向内聚形粒子茧」！
   * 粒子先于实体建筑在浪潮锋面腾空凝结成建筑轮廓并向中心收拢，随后实体建筑从粒子云核心晶化浮现！
   */
  buildLandmarkFountainParticles() {
    if (this.landmarkFountainPts) return;
    const r = makeRng(20269988);
    const rand = (a, b) => a + (b - a) * r();
    const col = new THREE.Color();

    // mode: 0 = 柱状/锥状螺旋聚形建筑茧, 1 = 环形轨道粒子茧(小火车/冰湖), 2 = 42m 摩天轮垂直立面巨型星环茧！
    const anchors = [
      { x: 0, y: 0.5, z: 0, rad: 7.6, h: 2.2, dist: 4.8, weight: 8, mode: 1 }, // 针织圆毯与树下礼盒圈
      { x: 0, y: 0.5, z: 0, rad: 10.4, h: 3.0, dist: 10.4, weight: 12, mode: 1 }, // 环树蒸汽小火车环形铜轨与列车
      { x: -1.65, y: 0.45, z: 12.6, rad: 1.9, h: 3.4, dist: 12.7, weight: 5, mode: 0 }, // 迎宾圣诞老人
      { x: 1.65, y: 0.45, z: 12.6, rad: 1.9, h: 3.4, dist: 12.7, weight: 5, mode: 0 }, // 呆萌雪人
      { x: -7.6, y: 0.45, z: 13.5, rad: 1.8, h: 3.0, dist: 15.5, weight: 4, mode: 0 }, // 左白胸驯鹿
      { x: 7.6, y: 0.45, z: 13.5, rad: 1.8, h: 3.0, dist: 15.5, weight: 4, mode: 0 }, // 右白胸驯鹿
      { x: -5.6, y: 0.45, z: 16.5, rad: 2.1, h: 3.8, dist: 17.4, weight: 5, mode: 0 }, // 左巨型泡泡机
      { x: 5.6, y: 0.45, z: 16.5, rad: 2.1, h: 3.8, dist: 17.4, weight: 5, mode: 0 }, // 右巨型泡泡机
      { x: 0.0, y: 0.45, z: 18.5, rad: 1.8, h: 3.2, dist: 18.5, weight: 5, mode: 0 }, // 圣诞盛装主角诞生茧
      { x: -11.8, y: 0.45, z: 14.8, rad: 2.0, h: 3.4, dist: 18.9, weight: 4, mode: 0 }, // 左阔角驼鹿
      { x: 11.8, y: 0.45, z: 14.8, rad: 2.0, h: 3.4, dist: 18.9, weight: 4, mode: 0 }, // 右阔角驼鹿
      { x: -18.5, y: 0.5, z: 6.5, rad: 4.5, h: 7.2, dist: 19.6, weight: 8, mode: 0 }, // 近景左北欧红木雪屋
      { x: 18.5, y: 0.5, z: 6.5, rad: 4.5, h: 7.2, dist: 19.6, weight: 8, mode: 0 }, // 近景右北欧红木雪屋
      { x: -30.5, y: 0.5, z: 30.0, rad: 5.0, h: 7.6, dist: 42.8, weight: 6, mode: 0 }, // 西南红木雪屋
      { x: 6.0, y: 1.0, z: 48.0, rad: 10.5, h: 17.0, dist: 48.4, weight: 10, mode: 0 }, // 过山车站台
      { x: 35.5, y: 0.5, z: -26.5, rad: 4.8, h: 7.4, dist: 44.3, weight: 5, mode: 0 }, // 市集红木雪屋1
      { x: 46.5, y: 0.5, z: -34.0, rad: 5.2, h: 7.8, dist: 57.6, weight: 5, mode: 0 }, // 市集红木雪屋2
      { x: 58.0, y: 0.5, z: -12.5, rad: 5.4, h: 8.0, dist: 59.3, weight: 5, mode: 0 }, // 市集红木雪屋3
      { x: 64.5, y: 0.5, z: -26.5, rad: 5.2, h: 7.8, dist: 69.7, weight: 5, mode: 0 }, // 市集红木雪屋4
      { x: -34.0, y: 0.5, z: -42.5, rad: 5.0, h: 7.6, dist: 54.4, weight: 5, mode: 0 }, // 西北红木雪屋
      { x: -56.0, y: 0.2, z: -28.0, rad: 17.5, h: 10.5, dist: 62.6, weight: 12, mode: 1 }, // 38m 镜面极光大冰湖与星晶岛
      { x: 56.0, y: 0.5, z: 30.0, rad: 10.6, h: 16.5, dist: 63.5, weight: 16, mode: 0 }, // 18.6m 皇家巴洛克旋转木马
      { x: -58.0, y: 23.2, z: 32.0, rad: 18.4, h: 42.0, dist: 66.2, weight: 22, mode: 2 }, // 42m 奶龙全息摩天轮立面星环
      { x: 18.0, y: 2.0, z: 64.0, rad: 14.5, h: 36.5, dist: 66.5, weight: 14, mode: 0 }, // 过山车 360° 垂直大回环
    ];

    const weightedPool = [];
    for (let ai = 0; ai < anchors.length; ai++) {
      const w = anchors[ai].weight || 4;
      for (let k = 0; k < w; k++) weightedPool.push(anchors[ai]);
    }

    const F_COUNT = this.isMobile ? 6400 : 12000;
    const fBase = new Float32Array(F_COUNT * 3); // anchor center (x, y, z)
    const fShape = new Float32Array(F_COUNT * 4); // x: localRad, y: targetH (or wheelZ), z: angle, w: triggerDist
    const fCol = new Float32Array(F_COUNT * 3);
    const fMeta = new Float32Array(F_COUNT * 3); // x: size, y: phase, z: shapeMode (0/1/2)

    const pal = ['#ffe28a', '#ffffff', '#52fae6', '#ff9ed2', '#8ce0ff', '#ffc65c'];

    for (let i = 0; i < F_COUNT; i++) {
      // 82% 分配给核心地标三维轮廓茧，18% 分配给岛内与高山 698 棵松林星尘树冠层
      if (i < F_COUNT * 0.82) {
        const a = weightedPool[i % weightedPool.length];
        const ang = r() * Math.PI * 2;
        if (a.mode === 2) {
          // 42m 摩天轮专属立面圆环 + 辐条粒子群（面朝中央圣诞树法线方向展开！）
          const isRim = r() < 0.72;
          const wheelR = isRim ? a.rad * rand(0.88, 1.04) : Math.pow(r(), 0.65) * a.rad;
          fBase[i * 3] = a.x;
          fBase[i * 3 + 1] = a.y;
          fBase[i * 3 + 2] = a.z;
          fShape[i * 4] = wheelR;
          fShape[i * 4 + 1] = rand(-2.2, 2.2);
          fShape[i * 4 + 2] = ang;
          fShape[i * 4 + 3] = a.dist;
          fMeta[i * 3 + 2] = 2.0;
        } else {
          const isRingShell = a.mode === 1;
          const hFrac = r();
          // 锥形建筑/松树轮廓随高度自然收窄，凝聚感更强
          const taper = isRingShell ? 1.0 : 1.0 - hFrac * 0.36;
          const localR = (isRingShell ? a.rad + rand(-0.75, 0.75) : Math.pow(r(), 0.52) * a.rad) * taper;
          const hTarget = (0.08 + hFrac * 0.96) * a.h;
          fBase[i * 3] = a.x;
          fBase[i * 3 + 1] = a.y;
          fBase[i * 3 + 2] = a.z;
          fShape[i * 4] = localR;
          fShape[i * 4 + 1] = hTarget;
          fShape[i * 4 + 2] = ang;
          fShape[i * 4 + 3] = a.dist;
          fMeta[i * 3 + 2] = isRingShell ? 1.0 : 0.0;
        }
      } else {
        const fAng = r() * Math.PI * 2;
        const fDist = 26.0 + Math.pow(r(), 0.92) * 142.0;
        const ridgeT = Math.max(0, (fDist - 126.0) / 119.0);
        const baseGroundY = 0.6 + ridgeT * ridgeT * 28.0;
        fBase[i * 3] = Math.cos(fAng) * fDist;
        fBase[i * 3 + 1] = baseGroundY;
        fBase[i * 3 + 2] = Math.sin(fAng) * fDist;
        fShape[i * 4] = rand(0.6, 3.2);
        fShape[i * 4 + 1] = rand(3.5, 16.0);
        fShape[i * 4 + 2] = r() * Math.PI * 2;
        fShape[i * 4 + 3] = fDist;
        fMeta[i * 3 + 2] = 0.0;
      }

      col.set(pal[Math.floor(r() * pal.length)]).multiplyScalar(0.92);
      fCol[i * 3] = col.r;
      fCol[i * 3 + 1] = col.g;
      fCol[i * 3 + 2] = col.b;
      fMeta[i * 3] = rand(0.12, 0.25);
      fMeta[i * 3 + 1] = r() * Math.PI * 2;
    }

    const fGeo = new THREE.BufferGeometry();
    fGeo.setAttribute('position', new THREE.BufferAttribute(fBase, 3));
    fGeo.setAttribute('aShape', new THREE.BufferAttribute(fShape, 4));
    fGeo.setAttribute('aColor', new THREE.BufferAttribute(fCol, 3));
    fGeo.setAttribute('aMeta', new THREE.BufferAttribute(fMeta, 3));

    this.landmarkFountainPts = new THREE.Points(
      fGeo,
      new THREE.ShaderMaterial({
        uniforms: {
          uWaveRadius: this.uWaveRadius,
          uUnfoldProg: this.uUnfoldProg,
          uTime: this.uTime,
          uScale: this.uPointsScale,
        },
        vertexShader: /* glsl */ `
          attribute vec4 aShape;
          attribute vec3 aColor;
          attribute vec3 aMeta;
          uniform float uWaveRadius;
          uniform float uUnfoldProg;
          uniform float uTime;
          uniform float uScale;
          varying vec3 vColor;
          varying float vAlpha;

          void main() {
            float localR = aShape.x;
            float targetH = aShape.y;
            float baseAng = aShape.z;
            float trigDist = aShape.w;
            float sz = aMeta.x;
            float ph = aMeta.y;
            float shapeMode = aMeta.z;

            // 先于实体建筑 10.5m 腾起星尘轮廓并向内螺旋收拢聚形，让肉眼清晰看到「粒子先凝成建筑轮廓 -> 建筑从粒子中诞生」！
            float localP = clamp((uWaveRadius - trigDist + 10.5) / 34.0, 0.0, 1.0);
            if (uUnfoldProg <= 0.001 || localP <= 0.002 || localP >= 0.998) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vColor = vec3(0.0);
              vAlpha = 0.0;
              return;
            }

            float rise = 1.0 - pow(1.0 - localP, 2.4);
            vec3 p;
            if (shapeMode > 1.5) {
              // 42m 奶龙摩天轮专属立面星环聚形（绕轮心旋转收拢成 36m 巨轮！）
              float expand = mix(1.48, 1.0, rise);
              float wAng = baseAng + (1.0 - rise) * 2.6 + uTime * 0.45;
              float rx = cos(wAng) * localR * expand;
              float ry = sin(wAng) * localR * expand * rise;
              // 摩天轮面朝中央圣树偏转角 (~118.9°)
              p = position + vec3(rx * 0.48 + targetH * 0.88, ry - (1.0 - rise) * 14.0, -rx * 0.88 + targetH * 0.48);
            } else {
              float tighten = mix(1.72, 0.96, rise);
              float spin = baseAng + (1.0 - rise) * 4.6 + uTime * 0.85;
              p = position + vec3(
                cos(spin) * localR * tighten,
                rise * targetH + sin(localP * 3.14159265) * 1.6,
                sin(spin) * localR * tighten
              );
            }

            vec4 mv = modelViewMatrix * vec4(p, 1.0);
            float dist = -mv.z;
            if (dist <= 0.8) {
              gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
              gl_PointSize = 0.0;
              vAlpha = 0.0;
              return;
            }

            float bellEnv = sin(localP * 3.14159265);
            float tw = 0.58 + 0.42 * sin(uTime * 7.2 + ph * 11.0);
            float nearCalm = 0.38 + 0.62 * smoothstep(6.0, 24.0, trigDist);
            gl_Position = projectionMatrix * mv;
            gl_PointSize = clamp(sz * (0.88 + bellEnv * 0.55) * uScale * tw / dist, 1.5, 14.5);
            vColor = aColor * (0.72 + bellEnv * 0.58);
            vAlpha = bellEnv * nearCalm * (0.56 + 0.26 * tw) * (1.0 - smoothstep(0.88, 1.0, uUnfoldProg));
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vColor;
          varying float vAlpha;
          void main() {
            if (vAlpha <= 0.002) discard;
            vec2 uv = gl_PointCoord - 0.5;
            float d = length(uv);
            if (d > 0.5) discard;
            float core = exp(-d * d * 19.0);
            float crossSpike = (exp(-abs(uv.x) * 25.0) * exp(-abs(uv.y) * 5.2) + exp(-abs(uv.y) * 25.0) * exp(-abs(uv.x) * 5.2)) * 0.70;
            float a = clamp((core + crossSpike) * vAlpha, 0.0, 1.0);
            gl_FragColor = vec4(vColor * (core * 1.2 + crossSpike), a);
          }
        `,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    this.landmarkFountainPts.frustumCulled = false;
    this.landmarkFountainPts.visible = false;
    this.fxGroup.add(this.landmarkFountainPts);
  }

  prewarmShaders(renderer, camera) {
    if (!this.landmarkFountainPts) {
      this.buildLandmarkFountainParticles();
    }
    const prevFx = this.fxGroup.visible;
    const prevRing = this.unfoldRingMesh ? this.unfoldRingMesh.visible : false;
    const prevWave = this.unfoldWavePts ? this.unfoldWavePts.visible : false;
    const prevFountain = this.landmarkFountainPts ? this.landmarkFountainPts.visible : false;
    this.fxGroup.visible = true;
    if (this.unfoldRingMesh) this.unfoldRingMesh.visible = true;
    if (this.unfoldWavePts) this.unfoldWavePts.visible = true;
    if (this.landmarkFountainPts) this.landmarkFountainPts.visible = true;
    this.fxGroup.updateMatrixWorld(true);
    renderer.compile(this.fxGroup, camera);
    this.fxGroup.visible = prevFx;
    if (this.unfoldRingMesh) this.unfoldRingMesh.visible = prevRing;
    if (this.unfoldWavePts) this.unfoldWavePts.visible = prevWave;
    if (this.landmarkFountainPts) this.landmarkFountainPts.visible = prevFountain;
  }

  /* ============================================================================
   * 3. 纯净单按钮开场阶段 UI（开场聚树完成后不展示功能按钮，仅保留唯一「✨ 展开场景」按钮）
   * ========================================================================== */
  _buildStageUI() {
    // A) 第一幕右下角「跳过开场」按钮
    let skipBtn = document.getElementById('genesis-skip-btn');
    if (!skipBtn) {
      skipBtn = document.createElement('button');
      skipBtn.id = 'genesis-skip-btn';
      skipBtn.type = 'button';
      skipBtn.innerHTML = '跳过开场 <span style="opacity:0.72;font-size:11px;margin-left:4px;">[Space]</span>';
      Object.assign(skipBtn.style, {
        position: 'fixed',
        right: 'max(20px, env(safe-area-inset-right, 0px))',
        bottom: 'max(20px, env(safe-area-inset-bottom, 0px))',
        zIndex: '60',
        padding: '7px 16px',
        borderRadius: '999px',
        border: '1px solid rgba(255, 222, 148, 0.48)',
        background: 'rgba(6, 12, 28, 0.74)',
        backdropFilter: 'blur(8px)',
        color: '#fff4d6',
        fontSize: '12.5px',
        fontWeight: '600',
        letterSpacing: '0.5px',
        cursor: 'pointer',
        boxShadow: '0 6px 20px rgba(0,0,0,0.45)',
        display: 'none',
      });
      document.body.appendChild(skipBtn);
    }
    skipBtn.onclick = (e) => {
      e.stopPropagation();
      if (this.phase === 'tree_genesis') {
        this._enterPhotoStage();
      } else if (this.phase === 'world_unfold') {
        this._finishCleanly();
      }
    };
    this._skipBtn = skipBtn;

    // B) 第二幕：不展示任何多余功能按钮或顶部横幅，全屏仅保留底部正中央唯一一个「✨ 展开场景」按钮！
    let hud = document.getElementById('genesis-photo-stage-hud');
    if (!hud) {
      hud = document.createElement('div');
      hud.id = 'genesis-photo-stage-hud';
      hud.innerHTML = `
        <button type="button" id="gs-btn-unfold" style="
          position: fixed;
          bottom: max(26px, env(safe-area-inset-bottom, 0px));
          left: 50%;
          transform: translateX(-50%);
          z-index: 65;
          pointer-events: auto;
          touch-action: manipulation;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 8px;
          padding: 11px 28px;
          border-radius: 999px;
          border: 1.5px solid rgba(255, 236, 168, 0.92);
          background: linear-gradient(135deg, rgba(14, 165, 164, 0.92) 0%, rgba(109, 74, 255, 0.92) 52%, rgba(217, 155, 38, 0.94) 100%);
          backdrop-filter: blur(12px);
          color: #ffffff;
          font-size: 14px;
          font-weight: 800;
          letter-spacing: 1px;
          white-space: nowrap;
          cursor: pointer;
          box-shadow: 0 0 28px rgba(94, 245, 223, 0.42), 0 10px 28px rgba(0, 0, 0, 0.55);
          transition: transform 0.2s ease, box-shadow 0.2s ease;
        ">
          ✨ 展开场景
        </button>
      `;
      hud.style.display = 'none';
      document.body.appendChild(hud);

      const unfoldBtn = document.getElementById('gs-btn-unfold');
      if (unfoldBtn) {
        unfoldBtn.addEventListener('pointerenter', () => {
          unfoldBtn.style.transform = 'translateX(-50%) scale(1.05)';
          unfoldBtn.style.boxShadow = '0 0 34px rgba(134, 255, 236, 0.68), 0 12px 32px rgba(0, 0, 0, 0.62)';
        });
        unfoldBtn.addEventListener('pointerleave', () => {
          unfoldBtn.style.transform = 'translateX(-50%) scale(1)';
          unfoldBtn.style.boxShadow = '0 0 28px rgba(94, 245, 223, 0.42), 0 10px 28px rgba(0, 0, 0, 0.55)';
        });
        const onActivateUnfold = (e) => {
          e.stopPropagation();
          this.triggerWorldUnfold();
        };
        unfoldBtn.addEventListener('click', onActivateUnfold);
      }
    }
    this._stageHud = hud;

    window.addEventListener('keydown', (e) => {
      if (!this.active) return;
      const tag = (e.target && e.target.tagName) || '';
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

      if (this.phase === 'tree_genesis') {
        if (e.code === 'Space' || e.code === 'Enter') {
          e.preventDefault();
          this._enterPhotoStage();
        }
      } else if (this.phase === 'photo_stage') {
        const modalOpen = Boolean(document.querySelector('.tm-modal.show'));
        if (!modalOpen && e.code === 'Enter') {
          e.preventDefault();
          this.triggerWorldUnfold();
        }
      }
    });
  }

  registerWorldNode(obj, radiusMeters, opts = {}) {
    if (!obj) return;
    const baseY = obj.position.y;
    const baseScale = obj.scale.clone();
    if (this.active && this.phase !== 'world_unfold') {
      obj.visible = false;
    }
    this.worldItems.push({
      obj,
      r: Math.max(0, radiusMeters),
      baseScale,
      baseY,
      liftY: opts.liftY !== undefined ? opts.liftY : Math.min(3.4, 0.55 + radiusMeters * 0.028),
      scalePop: opts.scalePop !== false,
    });
  }

  setEnvironmentHooks(hooks) {
    this.environmentHooks = hooks;
  }

  setFinalCameraPose(camPos, lookPos) {
    this._endCamPos.copy(camPos);
    this._endLookPos.copy(lookPos);
  }

  _playEtherealSparkle(freqBase = 523.25, notes = [1, 1.25, 1.5, 2.0], gainVal = 0.05) {
    try {
      const ctx = this.getAudioContext();
      if (!ctx || ctx.state !== 'running') return;
      const now = ctx.currentTime;
      notes.forEach((mult, idx) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freqBase * mult, now + idx * 0.065);
        gain.gain.setValueAtTime(0.0001, now + idx * 0.065);
        gain.gain.exponentialRampToValueAtTime(gainVal, now + idx * 0.065 + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.065 + 0.95);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + idx * 0.065);
        osc.stop(now + idx * 0.065 + 1.0);
      });
    } catch (_e) {}
  }

  /* ============================================================================
   * 4. 状态流转：start() -> _enterPhotoStage() -> triggerWorldUnfold() -> _finishCleanly()
   * ========================================================================== */
  start() {
    if (!this.landmarkFountainPts) {
      this.buildLandmarkFountainParticles();
    }
    this.active = true;
    this.finished = false;
    this.phase = 'tree_genesis';
    this.elapsed = 0;
    this.unfoldElapsed = 0;
    this._genesisStartMs = performance.now();
    this._genesisFirstFrame = true;
    this._smoothGenesisDt = 1.0 / 60.0;
    this._unfoldStartMs = 0;
    this._seedChimePlayed = false;
    this._burstChimePlayed = false;
    this._swirlChimePlayed = false;
    this._tierChimesMask = 0;
    this._crownChimePlayed = false;
    this._unfoldMidChime1 = false;
    this._unfoldMidChime2 = false;
    this._autoGestureTriggered = false;
    this._modelPreloaded = false;

    // 默认自动开启圣诞歌联奏，并在开场星核聚树期间适度柔化伴奏音量，让五幕开场粒子音效清澈闪耀！
    if (this.musicBox) {
      if (typeof this.musicBox.setIntroDuck === 'function') this.musicBox.setIntroDuck(true);
      if (typeof this.musicBox.startAutoPlay === 'function') this.musicBox.startAutoPlay();
    }

    document.body.classList.add('genesis-intro-playing');
    if (this._stageHud) this._stageHud.style.display = 'none';
    if (this._skipBtn) {
      this._skipBtn.innerHTML = '跳过开场 <span style="opacity:0.72;font-size:11px;margin-left:4px;">[Space]</span>';
      this._skipBtn.style.display = 'inline-flex';
      this._skipBtn.style.opacity = '1';
    }

    if (this.controls) {
      this._savedOrbitMin = this.controls.minDistance;
      this._savedOrbitMax = this.controls.maxDistance;
      this.controls.enabled = false;
    }

    this.fxGroup.visible = true;
    if (this.seedBurstSprite) this.seedBurstSprite.visible = true;
    if (this.cosmicShockPlane) this.cosmicShockPlane.visible = true;
    if (this.genesisStreamPts) this.genesisStreamPts.visible = true;
    if (this.unfoldRingMesh) this.unfoldRingMesh.visible = false;
    if (this.unfoldWavePts) this.unfoldWavePts.visible = false;
    if (this.landmarkFountainPts) this.landmarkFountainPts.visible = false;

    this.uIntroTime.value = 0;
    this.uUnfoldProg.value = 0;
    this.uWaveRadius.value = 0;
    this.uWorldRevealRadius.value = 0.0;

    for (const item of this.worldItems) {
      item.obj.visible = false;
    }

    if (this.treeMagic && typeof this.treeMagic.setIntroGrowProgress === 'function') {
      this.treeMagic.setIntroGrowProgress(0.0, 0.0);
    }
    if (this.auroraUniforms && this.auroraUniforms.uSkyReveal) {
      this.auroraUniforms.uSkyReveal.value = 0.0;
    }
    if (this.environmentHooks && this.environmentHooks.onProgress) {
      this.environmentHooks.onProgress(0.0, 0.0);
    }

    this.camera.position.set(0, 2.2, 16.5);
    this._lookTarget.set(0, 1.15, 0);
    this.camera.lookAt(this._lookTarget);
  }

  _enterPhotoStage() {
    if (!this.active || this.phase === 'photo_stage') return;
    this.phase = 'photo_stage';

    // 确保圣树 100% 完整绽放，创世辅助光面收起，保持纯净璀璨星海背景
    if (this.seedBurstSprite) this.seedBurstSprite.visible = false;
    if (this.cosmicShockPlane) this.cosmicShockPlane.visible = false;
    if (this.genesisStreamPts) this.genesisStreamPts.visible = false;

    if (this.treeMagic) {
      if (typeof this.treeMagic.setIntroGrowProgress === 'function') {
        this.treeMagic.setIntroGrowProgress(1.0, 1.0);
      }
      this.treeMagic.treeYaw = 0;
      // 开场聚树动画完整落定后再延时静默开启无镜头框摄像头手势，彻底避免开场运镜中途被摄像头驱动枚举与 MediaPipe Worker 编译抢占！
      setTimeout(() => {
        if (
          this.treeMagic &&
          !this.treeMagic.HAND.on &&
          !this.treeMagic.HAND.starting &&
          !this.treeMagic.HAND.permissionDenied
        ) {
          this._autoGestureTriggered = true;
          this.treeMagic.startHandGesture({ silentAuto: true });
        }
      }, 180);
    }

    if (this.auroraUniforms && this.auroraUniforms.uSkyReveal) {
      this.auroraUniforms.uSkyReveal.value = 0.22;
    }
    this.uWorldRevealRadius.value = 0.0;
    if (this.environmentHooks && this.environmentHooks.onProgress) {
      this.environmentHooks.onProgress(1.0, 0.06);
    }

    // 激活围绕圣诞树的 360° 丝滑相机旋转与缩放，方便手势或点击自由欣赏树上每张照片
    this.camera.position.copy(this._photoCamPos);
    this.camera.lookAt(this._photoLookPos);
    if (this.controls) {
      this.controls.target.copy(this._photoLookPos);
      this.controls.minDistance = 7.2;
      this.controls.maxDistance = 36.0;
      this.controls.enabled = true;
      this.controls.update();
    }

    if (this._skipBtn) this._skipBtn.style.display = 'none';
    if (this._stageHud) this._stageHud.style.display = 'block';

    // 开场动画结束：恢复圣诞歌联奏饱满音量，并由树顶北极星飞出璀璨星尘在圣树上方夜空固定书写纯英文「Merry Christmas」（零多余按钮）！
    if (this.musicBox) {
      if (typeof this.musicBox.setIntroDuck === 'function') this.musicBox.setIntroDuck(false);
      if (typeof this.musicBox.playGenesisOpeningSFX === 'function') {
        this.musicBox.playGenesisOpeningSFX('blessing_appear');
      }
    }
    if (this.treeMagic && typeof this.treeMagic.openBlessingOverlay === 'function') {
      this.treeMagic.openBlessingOverlay({ stageGreeting: true });
    }

    if (typeof this.onEnterPhotoStage === 'function') {
      try {
        this.onEnterPhotoStage();
      } catch (_e) {}
    }
  }

  /**
   * 点击「✨ 展开场景」后触发：启动 22,600 颗纯 GPU 粒子光潮与地标粒子喷泉，向四周展开整座极光奇幻乐园！
   */
  async triggerWorldUnfold() {
    if (!this.active || this.phase === 'world_unfold' || this._unfoldPending) return;
    if (typeof this.onBeforeUnfold === 'function') {
      this._unfoldPending = true;
      const unfoldBtn = document.getElementById('gs-btn-unfold');
      if (unfoldBtn) {
        unfoldBtn.textContent = '✨ 正在凝聚极光乐园...';
        unfoldBtn.style.pointerEvents = 'none';
      }
      await new Promise((r) => requestAnimationFrame(r));
      try {
        await this.onBeforeUnfold();
      } catch (_e) {}
      this._unfoldPending = false;
      if (unfoldBtn) {
        unfoldBtn.textContent = '✨ 展开场景';
        unfoldBtn.style.pointerEvents = '';
      }
      if (!this.active || this.phase === 'world_unfold') return;
    }
    this.phase = 'world_unfold';
    this.unfoldElapsed = 0;
    this._unfoldStartMs = performance.now();
    this._unfoldFirstFrame = true;
    this._baseCameraFov = this.camera ? this.camera.fov || 52 : 52;

    // 若正处于星河散开态，先静默发起合拢，并移除圣诞树本体粒子层的重度光柱重叠，专注呈现向外扩散的万粒星河粒子光潮！
    if (this.treeMagic) {
      this.treeMagic.closeLightbox();
      this.treeMagic.closeBlessingOverlay();
      if (this.treeMagic.isScattered()) {
        this.treeMagic.toggleScatter(false, true);
      }
    }
    document.querySelectorAll('.tm-modal.show').forEach((el) => el.classList.remove('show'));

    if (this._stageHud) this._stageHud.style.display = 'none';
    if (this._skipBtn) {
      this._skipBtn.innerHTML = '跳过展开动画';
      this._skipBtn.style.display = 'inline-flex';
    }

    // 从当前赏树视角零跳变平滑衔接升空俯瞰全园粒子展开，再落位至主角跟拍机位！
    this._unfoldStartCamPos.copy(this.camera.position);
    if (this.controls) {
      this._unfoldStartLookPos.copy(this.controls.target);
      this.controls.enabled = false;
      this.controls.minDistance = this._savedOrbitMin;
      this.controls.maxDistance = this._savedOrbitMax;
    } else {
      this._unfoldStartLookPos.copy(this._photoLookPos);
    }

    this.fxGroup.visible = true;
    if (this.seedBurstSprite) this.seedBurstSprite.visible = false;
    if (this.cosmicShockPlane) this.cosmicShockPlane.visible = false;
    if (this.genesisStreamPts) this.genesisStreamPts.visible = false;
    if (this.unfoldRingMesh) this.unfoldRingMesh.visible = true;
    if (this.unfoldWavePts) this.unfoldWavePts.visible = true;
    if (this.landmarkFountainPts) this.landmarkFountainPts.visible = true;

    this.uUnfoldProg.value = 0.002;
    this.uWaveRadius.value = 2.0;
    this.uWorldRevealRadius.value = 2.0;
    this._unfoldMidChime1 = false;
    this._unfoldMidChime2 = false;

    if (this.musicBox) {
      if (typeof this.musicBox.setIntroDuck === 'function') this.musicBox.setIntroDuck(false);
      if (typeof this.musicBox.playGenesisOpeningSFX === 'function') {
        this.musicBox.playGenesisOpeningSFX('world_unfold_wave');
      } else if (typeof this.musicBox.playLanternWishChime === 'function') {
        this.musicBox.playLanternWishChime();
      }
    }
    this._playEtherealSparkle(523.25, [1, 1.25, 1.5, 2.0, 3.0], 0.055);
  }

  skip() {
    if (!this.active) return;
    if (this.phase === 'tree_genesis') {
      this._enterPhotoStage();
    } else {
      this._finishCleanly();
    }
  }

  _finishCleanly() {
    this.active = false;
    this.finished = true;
    this.phase = 'idle';
    this.fxGroup.visible = false;
    if (this.unfoldRingMesh) this.unfoldRingMesh.visible = false;
    if (this.unfoldWavePts) this.unfoldWavePts.visible = false;
    if (this.landmarkFountainPts) this.landmarkFountainPts.visible = false;

    if (this.camera && Math.abs(this.camera.fov - this._baseCameraFov) > 0.02) {
      this.camera.fov = this._baseCameraFov;
      this.camera.updateProjectionMatrix();
      this.onResize();
    }

    document.body.classList.remove('genesis-intro-playing');
    if (this._skipBtn) this._skipBtn.style.display = 'none';
    if (this._stageHud) this._stageHud.style.display = 'none';

    if (this.controls) {
      this.controls.enabled = false;
      this.controls.minDistance = this._savedOrbitMin;
      this.controls.maxDistance = this._savedOrbitMax;
      this.controls.target.copy(this._endLookPos);
    }

    for (const item of this.worldItems) {
      item.obj.visible = true;
      item.obj.position.y = item.baseY;
      item.obj.scale.copy(item.baseScale);
    }

    if (this.treeMagic) {
      this.treeMagic.closeBlessingOverlay();
      if (typeof this.treeMagic.setIntroGrowProgress === 'function') {
        this.treeMagic.setIntroGrowProgress(1.0, 1.0);
      }
    }
    if (this.musicBox && typeof this.musicBox.setIntroDuck === 'function') {
      this.musicBox.setIntroDuck(false);
    }
    if (this.auroraUniforms && this.auroraUniforms.uSkyReveal) {
      this.auroraUniforms.uSkyReveal.value = 1.0;
    }
    if (this.environmentHooks && this.environmentHooks.onProgress) {
      this.environmentHooks.onProgress(1.0, 1.0);
    }
    this.uWorldRevealRadius.value = 9999.0;

    this.camera.position.copy(this._endCamPos);
    this.camera.lookAt(this._endLookPos);

    // 园区粒子展开定格后错峰燃放双子庆典礼花，避免与 HUD 淡入同帧争抢带宽！
    if (this.fireworkManager && typeof this.fireworkManager.launchShell === 'function') {
      setTimeout(() => {
        this.fireworkManager.launchShell(new THREE.Vector3(-5.2, 1.2, 5.5), 7, true, 46);
      }, 65);
      setTimeout(() => {
        this.fireworkManager.launchShell(new THREE.Vector3(5.2, 1.2, 5.5), 8, true, 50);
      }, 185);
    }

    this.onComplete();
  }

  /* ============================================================================
   * 5. 每帧驱动
   * ========================================================================== */
  update(dt, globalElapsed, rawFrameDt = dt) {
    if (!this.active) return false;

    const clampedDt = Math.min(dt, 0.05);
    this.uTime.value = globalElapsed;

    // ---------------- Stage 1: 星核创世 · 银河粒子聚树 ----------------
    if (this.phase === 'tree_genesis') {
      // 采用平滑有界帧步进积分（彻底摒弃 Math.max(elapsed, wallClock) 与 VSync/120Hz 追赶振荡造成的镜头跳帧抖动！）
      const boundedRaw = Math.min(Math.max(0.002, rawFrameDt), 0.036);
      this._smoothGenesisDt = this._genesisFirstFrame
        ? Math.min(boundedRaw, 0.0167)
        : lerp(this._smoothGenesisDt || 0.0167, boundedRaw, 0.28);
      this._genesisFirstFrame = false;
      this.elapsed += this._smoothGenesisDt;
      const t = this.elapsed;
      this.uIntroTime.value = t;

      // 开场星核创世五幕交响音效：星核觉醒 -> 星钻点火竖琴滑音 -> 五旋臂星盘银铃 -> 七层圣树攀升琶音 -> 树巅星冠圣咏和弦
      const playCue = (cue) => {
        if (this.musicBox && typeof this.musicBox.playGenesisOpeningSFX === 'function') {
          this.musicBox.playGenesisOpeningSFX(cue);
        }
      };
      if (!this._seedChimePlayed && t >= 0.06) {
        this._seedChimePlayed = true;
        playCue('seed_awaken');
      }
      if (!this._burstChimePlayed && t >= 0.65) {
        this._burstChimePlayed = true;
        playCue('star_burst');
      }
      if (!this._swirlChimePlayed && t >= 2.15) {
        this._swirlChimePlayed = true;
        playCue('galaxy_swirl');
      }
      const tierTimes = [3.65, 4.55, 5.45, 6.35];
      for (let ti = 0; ti < 4; ti++) {
        const bit = 1 << ti;
        if (!(this._tierChimesMask & bit) && t >= tierTimes[ti]) {
          this._tierChimesMask |= bit;
          playCue(`tree_tier_${ti + 1}`);
        }
      }
      if (!this._crownChimePlayed && t >= 7.55) {
        this._crownChimePlayed = true;
        playCue('crown_blessing');
      }

      if (this.seedBurstSprite) {
        const ignite = smooth(t, 0.05, 0.68);
        const flarePeak = Math.exp(-Math.pow((t - 0.88) / 0.42, 2.0));
        const fadeOut = 1.0 - smooth(t, 1.65, 3.6);
        const op = clamp((ignite * 0.64 + flarePeak * 0.80) * fadeOut, 0, 1);
        this.seedBurstSprite.visible = op > 0.005;
        this.seedBurstSprite.material.opacity = op;
        const sx = (3.6 + flarePeak * 14.5 + smooth(t, 0.6, 2.2) * 5.2) * (0.88 + 0.12 * Math.sin(t * 18.0));
        const sy = 2.2 + flarePeak * 5.6;
        this.seedBurstSprite.scale.set(sx, sy, 1);
      }

      const treeGrow = clamp((t - 3.55) / 4.15, 0, 1);
      const crownIgnite = clamp((t - 7.35) / 1.25, 0, 1);
      if (this.treeMagic && typeof this.treeMagic.setIntroGrowProgress === 'function') {
        this.treeMagic.setIntroGrowProgress(easeInOutCubic(treeGrow), easeOutCubic(crownIgnite));
        const introSpin = (1.0 - smooth(t, 3.9, 8.75)) * 0.55;
        this.treeMagic.treeYaw = introSpin;
      }

      if (this.auroraUniforms && this.auroraUniforms.uSkyReveal) {
        this.auroraUniforms.uSkyReveal.value = smooth(t, 6.8, 8.85) * 0.22;
      }
      if (this.environmentHooks && this.environmentHooks.onProgress) {
        this.environmentHooks.onProgress(treeGrow, smooth(t, 7.2, 8.85) * 0.06);
      }

      let camX = 0;
      let camY = 2.2;
      let camZ = 16.5;
      let lookY = 1.15;

      if (t < 1.60) {
        const u = easeInOutCubic(t / 1.60);
        camX = Math.sin(u * 0.25) * 1.2;
        camY = lerp(2.0, 4.8, u);
        camZ = lerp(15.5, 19.5, u);
        lookY = lerp(1.15, 1.0, u);
      } else if (t < 4.25) {
        const u = easeInOutCubic((t - 1.60) / 2.65);
        const orbitAng = lerp(0.08, 0.82, u);
        const dist = lerp(19.5, 22.8, Math.sin(u * Math.PI * 0.5));
        camX = Math.sin(orbitAng) * dist;
        camZ = Math.cos(orbitAng) * dist;
        camY = lerp(4.8, 12.6, Math.sin(u * Math.PI * 0.82));
        lookY = lerp(1.0, 3.6, u);
      } else {
        const u = easeInOutCubic((t - 4.25) / (this.TREE_GENESIS_DURATION - 4.25));
        const orbitAng = lerp(0.82, 0.0, u);
        const dist = lerp(22.8, this._photoCamPos.z, u);
        camX = Math.sin(orbitAng) * dist;
        camZ = Math.cos(orbitAng) * dist;
        camY = lerp(10.8, this._photoCamPos.y, u);
        lookY = lerp(3.6, this._photoLookPos.y, u);
      }

      this.camera.position.set(camX, camY, camZ);
      this._lookTarget.set(0, lookY, 0);
      this.camera.lookAt(this._lookTarget);

      if (t >= this.TREE_GENESIS_DURATION) {
        this._enterPhotoStage();
      }
      return true;
    }

    // ---------------- Stage 2: 星河圣树相册（自动手势 + 自由赏片） ----------------
    if (this.phase === 'photo_stage') {
      if (this.controls && this.controls.enabled) {
        // 散开成 360° 拍立得环廊时自动柔和放宽视野，方便一眼饱览双层悬浮照片
        const sb = this.treeMagic ? this.treeMagic.getScatterBlend() : 0;
        this.controls.target.y = lerp(this._photoLookPos.y, 6.8, sb);
        this.controls.update();
      }
      return true;
    }

    // ---------------- Stage 3: 三层纯 GPU 粒子光潮 + 地标聚形粒子茧逐圈展开全园 ----------------
    if (this.phase === 'world_unfold') {
      // 严禁使用 wallClock 跳帧追赶！首帧固定微步进 8ms，后续每帧严格封顶 42ms，100% 保证每一圈粒子推进与每一栋建筑结晶过程都细腻完整呈现！
      const stepDt = this._unfoldFirstFrame ? 0.008 : Math.min(Math.max(0.001, rawFrameDt), 0.042);
      this._unfoldFirstFrame = false;
      this.unfoldElapsed += stepDt;

      const uRaw = clamp(this.unfoldElapsed / this.WORLD_UNFOLD_DURATION, 0, 1);
      if (uRaw >= 1.0) {
        this._finishCleanly();
        return false;
      }

      this.uUnfoldProg.value = uRaw;
      if (!this._unfoldMidChime1 && uRaw >= 0.28) {
        this._unfoldMidChime1 = true;
        if (this.musicBox && typeof this.musicBox.playLanternWishChime === 'function') {
          this.musicBox.playLanternWishChime();
        }
      }
      if (!this._unfoldMidChime2 && uRaw >= 0.60) {
        this._unfoldMidChime2 = true;
        if (this.musicBox && typeof this.musicBox.playSleighBellBurst === 'function') {
          this.musicBox.playSleighBellBurst();
        }
      }
      // 透视感知匀速曲线 (2m -> 248m)：前 1.9s 细腻铺开近景中央广场(地毯/小火车/圣诞老人/雪人/泡泡机/雪屋)，中段 1.9s 壮观凝聚摩天轮/木马/过山车/冰湖，后段席卷 698 棵高山松林！
      const waveR = 2.0 + 52.0 * uRaw + 194.0 * (uRaw * uRaw * uRaw);
      this.uWaveRadius.value = waveR;
      this.uWorldRevealRadius.value = waveR;

      // 实体景物在先行的星尘聚形粒子茧包裹中由内而外逐圈破土生长浮现！
      for (let i = 0; i < this.worldItems.length; i++) {
        const it = this.worldItems[i];
        const localP = clamp((waveR - it.r + 0.6) / 16.5, 0, 1);
        if (localP <= 0.002) {
          it.obj.visible = false;
        } else {
          it.obj.visible = true;
          const e = easeOutCubic(localP);
          it.obj.position.y = it.baseY - (1.0 - e) * it.liftY;
          if (it.scalePop) {
            const s = Math.max(0.02, e);
            it.obj.scale.set(it.baseScale.x * s, it.baseScale.y * s, it.baseScale.z * s);
          }
        }
      }

      // 前半程保持深邃星夜高对比度凸显流金/冰青粒子浪潮，中后程柔和点亮全园月光与极光天幕
      const skyReveal = lerp(0.22, 1.0, smooth(uRaw, 0.24, 0.94));
      if (this.auroraUniforms && this.auroraUniforms.uSkyReveal) {
        this.auroraUniforms.uSkyReveal.value = skyReveal;
      }
      if (this.environmentHooks && this.environmentHooks.onProgress) {
        this.environmentHooks.onProgress(1.0, smooth(uRaw, 0.20, 0.94));
      }

      // 史诗级升空俯瞰全景运镜：平滑拉升至 25m 高空广角俯瞰 360° 粒子环潮同时唤醒广场、小火车、雪屋、左翼奶龙摩天轮与右翼旋转木马，最终 C1 零顿挫落位至主角跟拍视角！
      const camEase = easeInOutCubic(uRaw);
      const panoramaArc = Math.pow(Math.sin(uRaw * Math.PI), 1.35);
      const targetFov = this._baseCameraFov + 8.0 * panoramaArc;
      if (Math.abs(this.camera.fov - targetFov) > 0.04) {
        this.camera.fov = targetFov;
        this.camera.updateProjectionMatrix();
      }

      const cx = lerp(this._unfoldStartCamPos.x, this._endCamPos.x, camEase);
      const cy = lerp(this._unfoldStartCamPos.y, this._endCamPos.y, camEase) + panoramaArc * 21.5;
      const cz = lerp(this._unfoldStartCamPos.z, this._endCamPos.z, camEase) + panoramaArc * 46.0;

      const baseLx = lerp(this._unfoldStartLookPos.x, this._endLookPos.x, camEase);
      const baseLy = lerp(this._unfoldStartLookPos.y, this._endLookPos.y, camEase);
      const baseLz = lerp(this._unfoldStartLookPos.z, this._endLookPos.z, camEase);
      const lx = lerp(baseLx, 0.0, panoramaArc * 0.85);
      const ly = lerp(baseLy, 5.2, panoramaArc * 0.78);
      const lz = lerp(baseLz, 3.5, panoramaArc * 0.82);

      this.camera.position.set(cx, cy, cz);
      this._lookTarget.set(lx, ly, lz);
      this.camera.lookAt(this._lookTarget);

      return true;
    }

    return false;
  }
}
