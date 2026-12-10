/**
 * 自定义 GLSL 着色器与高精六角冰晶大雪花图集模块：
 * 1. 动态北极光星空天穹 (AuroraSkyDome)
 * 2. 512x512 抗锯齿真实六角分枝冰晶大雪花 2x2 精灵图集 + 自转飘落着色器 (CrystalSnowMaterial)
 * 3. 星尘尾迹光晕粒子着色器 (GlowParticleMaterial)
 */
import * as THREE from 'three';

export const AURORA_THEMES = {
  emerald: {
    name: '翡翠北极光',
    colA: new THREE.Color(0x1ef2a4),
    colB: new THREE.Color(0x00a8f5),
    colC: new THREE.Color(0x8b46d8),
    skyTop: new THREE.Color(0x01030a),
    skyHorizon: new THREE.Color(0x061226),
  },
  violet: {
    name: '星云紫罗兰',
    colA: new THREE.Color(0xf456d8),
    colB: new THREE.Color(0x7c4ef2),
    colC: new THREE.Color(0x24d8ff),
    skyTop: new THREE.Color(0x03010d),
    skyHorizon: new THREE.Color(0x110a2c),
  },
  golden: {
    name: '流金幻彩夜',
    colA: new THREE.Color(0xffcc52),
    colB: new THREE.Color(0x1ee6b8),
    colC: new THREE.Color(0xff5c96),
    skyTop: new THREE.Color(0x02040d),
    skyHorizon: new THREE.Color(0x0d152b),
  },
};

export function createAuroraSkyDome() {
  const uniforms = {
    uTime: { value: 0 },
    uAuroraIntensity: { value: 1.04 },
    uSkyReveal: { value: 1.0 },
    uColorA: { value: AURORA_THEMES.emerald.colA.clone() },
    uColorB: { value: AURORA_THEMES.emerald.colB.clone() },
    uColorC: { value: AURORA_THEMES.emerald.colC.clone() },
    uSkyTop: { value: AURORA_THEMES.emerald.skyTop.clone() },
    uSkyHorizon: { value: AURORA_THEMES.emerald.skyHorizon.clone() },
  };

  const vertexShader = /* glsl */ `
    varying vec3 vWorldDir;
    void main() {
      vec4 worldPos = modelMatrix * vec4(position, 1.0);
      vWorldDir = normalize(position);
      gl_Position = projectionMatrix * viewMatrix * worldPos;
    }
  `;

  const fragmentShader = /* glsl */ `
    uniform float uTime;
    uniform float uAuroraIntensity;
    uniform float uSkyReveal;
    uniform vec3 uColorA;
    uniform vec3 uColorB;
    uniform vec3 uColorC;
    uniform vec3 uSkyTop;
    uniform vec3 uSkyHorizon;
    varying vec3 vWorldDir;

    float hash21(vec2 p) {
      p = fract(p * vec2(234.34, 435.345));
      p += dot(p, p + 34.23);
      return fract(p.x * p.y);
    }

    float noise2(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      f = f * f * (3.0 - 2.0 * f);
      float a = hash21(i);
      float b = hash21(i + vec2(1.0, 0.0));
      float c = hash21(i + vec2(0.0, 1.0));
      float d = hash21(i + vec2(1.0, 1.0));
      return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
    }

    float fbm(vec2 p) {
      float v = 0.0;
      float amp = 0.5;
      mat2 rot = mat2(0.80, -0.60, 0.60, 0.80);
      for (int i = 0; i < 4; i++) {
        v += amp * noise2(p);
        p = rot * p * 2.03 + vec2(13.1, 7.7);
        amp *= 0.5;
      }
      return v;
    }

    // 真实北极圈竖向丝绸褶皱光幕（底部明亮翠绿锋线 + 向上拉丝渐变至青蓝紫罗兰！）
    vec3 renderAuroraCurtains(vec3 dir, float t) {
      if (dir.y < -0.04) return vec3(0.0);
      float az = atan(dir.z, dir.x);
      vec3 acc = vec3(0.0);

      for (int i = 0; i < 3; i++) {
        float fi = float(i);
        float drift = t * (0.045 + fi * 0.018);
        // 蜿蜒舞动的极光丝带主轨迹高度
        float baseAlt = 0.14 + fi * 0.09
          + 0.09 * sin(az * 2.0 + drift * 2.2 + fi * 1.9)
          + 0.05 * cos(az * 5.0 - drift * 3.1 + fi)
          + 0.04 * (fbm(vec2(az * 1.8 + drift, fi * 3.7)) - 0.5);

        float hRel = (dir.y - baseAlt) / (0.28 + fi * 0.05);
        // 下缘锐利明亮，向上柔和拖尾消散（完美复刻参考图2竖条极光！）
        float vertProfile = smoothstep(-0.08, 0.05, hRel) * exp(-max(0.0, hRel) * 2.55);

        // 密集竖向磁力线光柱褶皱 (Vertical Ray Pleats)
        float rayCoord = az * (26.0 + fi * 9.0) + sin(az * 3.0 + drift * 3.0) * 3.5;
        float rays = 0.35 + 0.65 * pow(max(1e-4, noise2(vec2(rayCoord, dir.y * 2.4 - drift * 2.5))), 1.45);
        float curtainMask = smoothstep(0.26, 0.78, fbm(vec2(az * 1.9 + fi * 2.3 + drift * 0.6, fi * 4.1)));

        vec3 colRibbon = mix(uColorA, uColorB, smoothstep(0.02, 0.48, max(0.0, hRel)));
        colRibbon = mix(colRibbon, uColorC, smoothstep(0.35, 0.92, max(0.0, hRel)));

        // 下沿翠绿亮边增强立体感
        float be = (hRel - 0.03) * 11.0;
        float bottomEdge = exp(-(be * be)) * 0.55;
        float horizonFade = smoothstep(-0.02, 0.09, dir.y);
        acc += (colRibbon * (vertProfile * rays + bottomEdge * rays)) * curtainMask * horizonFade * (0.95 - fi * 0.20);
      }
      return acc * uAuroraIntensity;
    }

    // 银霜弯月与冰晶月晕 + 周期性许愿流星划过夜空！
    vec3 renderMoonAndMeteors(vec3 dir, float t) {
      vec3 res = vec3(0.0);
      vec3 moonDir = normalize(vec3(-0.36, 0.27, -0.89));
      float md = acos(clamp(dot(dir, moonDir), -1.0, 1.0));
      // 柔和双层冰月光晕
      res += vec3(0.55, 0.78, 1.0) * exp(-md * 9.5) * 0.28;
      res += vec3(0.85, 0.94, 1.0) * exp(-md * 34.0) * 0.35;
      // 精致峨眉弯月圆盘
      if (md < 0.042) {
        vec3 shadowCenter = normalize(moonDir + vec3(0.024, 0.012, -0.01));
        float sd = acos(clamp(dot(dir, shadowCenter), -1.0, 1.0));
        float disc = smoothstep(0.036, 0.033, md);
        float cut = smoothstep(0.028, 0.032, sd);
        res += vec3(1.0, 0.97, 0.88) * disc * cut * 1.65;
      }

      // 两道交替划过天际的许愿流星
      if (dir.y > 0.08) {
        vec2 skyP = dir.xz / (dir.y + 0.35);
        for (int m = 0; m < 2; m++) {
          float fm = float(m);
          float period = 7.5 + fm * 4.3;
          float cycle = floor((t + fm * 3.7) / period);
          float localT = fract((t + fm * 3.7) / period);
          if (localT < 0.22) {
            float prog = localT / 0.22;
            float seed = hash21(vec2(cycle, fm * 19.3));
            vec2 startP = vec2((seed - 0.5) * 2.2, -0.9 - fract(seed * 7.7) * 0.8);
            vec2 velDir = normalize(vec2(0.75 - fm * 1.35, 0.48));
            vec2 head = startP + velDir * (prog * 2.4);
            vec2 rel = skyP - head;
            float along = dot(rel, -velDir);
            float perp = length(rel + velDir * clamp(along, 0.0, 0.55));
            if (along >= -0.01 && along < 0.55) {
              float tail = clamp(1.0 - along / 0.55, 0.0, 1.0);
              float fade = sin(prog * 3.14159);
              float streak = smoothstep(0.014, 0.001, perp) * (tail * tail) * fade;
              res += mix(vec3(0.5, 0.95, 1.0), vec3(1.0, 0.96, 0.82), tail) * streak * 2.2;
            }
          }
        }
      }
      return res;
    }

    void main() {
      vec3 dir = dot(vWorldDir, vWorldDir) > 1e-6 ? normalize(vWorldDir) : vec3(0.0, 1.0, 0.0);
      float hmBase = clamp(1.0 - abs(dir.y), 0.0, 1.0);
      float horizonMask = hmBase * hmBase * hmBase * sqrt(hmBase);
      vec3 col = mix(uSkyTop, uSkyHorizon, horizonMask * (0.25 + 0.75 * uSkyReveal));

      // 斜贯天幕的深邃璀璨银河星带 + 三层钻芒繁星（完美复刻 frame_015 丝绒宇宙银河质感！）
      if (dir.y > -0.12) {
        vec3 mwAxis = normalize(vec3(0.46, 0.72, 0.52));
        float mwPlane = abs(dot(dir, mwAxis));
        float mwBand = exp(-mwPlane * mwPlane * 16.0);
        float mwDust = fbm(vec2(atan(dir.z, dir.x) * 3.1 + 0.8, dir.y * 4.2 - mwPlane * 2.0));
        float mwDarkRift = smoothstep(0.32, 0.68, fbm(vec2(atan(dir.z, dir.x) * 6.4 - 1.7, mwPlane * 9.0)));
        vec3 mwCol = mix(vec3(0.05, 0.11, 0.25), vec3(0.18, 0.14, 0.30), smoothstep(0.3, 0.8, mwDust));
        col += mwCol * mwBand * (0.42 + 0.78 * mwDust) * (0.55 + 0.45 * mwDarkRift) * smoothstep(-0.04, 0.26, dir.y) * (0.58 + 0.42 * uSkyReveal);

        for (int sLayer = 0; sLayer < 3; sLayer++) {
          float sc = sLayer == 0 ? 44.0 : (sLayer == 1 ? 82.0 : 128.0);
          vec2 starUV = vec2(atan(dir.z, dir.x) * sc, dir.y * sc * 1.65 + float(sLayer) * 23.0);
          vec2 cell = floor(starUV);
          vec2 gv = fract(starUV) - 0.5;
          float rnd = hash21(cell);
          float mwBoost = sLayer == 2 ? mwBand * 0.055 : mwBand * 0.022;
          float thresh = (sLayer == 0 ? 0.946 : (sLayer == 1 ? 0.966 : 0.952)) - mwBoost;
          if (rnd > thresh) {
            float dist = length(gv - (vec2(fract(rnd * 31.7), fract(rnd * 73.1)) - 0.5) * 0.52);
            float twinkle = 0.52 + 0.48 * sin(uTime * (2.0 + rnd * 5.2) + rnd * 60.0);
            float star = smoothstep(0.145, 0.006, dist) * twinkle * smoothstep(-0.08, 0.14, dir.y);
            vec3 starCol = mix(vec3(0.76, 0.90, 1.0), vec3(1.0, 0.89, 0.70), fract(rnd * 17.3));
            if (fract(rnd * 43.1) > 0.82) starCol = vec3(0.95, 0.78, 1.0);
            float layerGain = sLayer == 0 ? 1.65 : (sLayer == 1 ? 1.05 : 0.68);
            col += starCol * star * layerGain * (0.45 + 0.55 * uSkyReveal);
          }
        }
      }

      col += renderAuroraCurtains(dir, uTime) * uSkyReveal;
      col += renderMoonAndMeteors(dir, uTime) * uSkyReveal;

      if (dir.y < 0.0) {
        float abyss = smoothstep(0.0, -0.65, dir.y);
        col = mix(col, uSkyTop * 0.60 + uColorB * 0.03 * uSkyReveal, abyss);
      }

      gl_FragColor = vec4(col, 1.0);
    }
  `;

  const geo = new THREE.SphereGeometry(95, 64, 48);
  const mat = new THREE.ShaderMaterial({
    uniforms,
    vertexShader,
    fragmentShader,
    side: THREE.BackSide,
    depthWrite: false,
  });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.name = 'AuroraSkyDome';
  return { mesh, uniforms };
}

/**
 * 使用 Canvas 2D 绘制 512x512 超清晰 2x2 六角树枝分叉冰晶大雪花图集 (4种高辨识度六角雪花造型)
 */
function createCrystalSnowflakeAtlas() {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 512;
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, 512, 512);

  const cellCenters = [
    [128, 128, 0], // 款式0：经典羽状三层侧枝六角雪花
    [384, 128, 1], // 款式1：星盘双六角皇冠冰晶雪花
    [128, 384, 2], // 款式2：蕨叶繁复分叉冰花
    [384, 384, 3], // 款式3：棱钻尖刺晶莹雪花
  ];

  for (const [cx, cy, style] of cellCenters) {
    ctx.save();
    ctx.translate(cx, cy);

    // 柔和冰蓝衬底轮廓（让大雪花即使飘过亮白色雪原上方也依然轮廓清晰分明！）
    const grad = ctx.createRadialGradient(0, 0, 6, 0, 0, 112);
    grad.addColorStop(0.0, 'rgba(225, 246, 255, 0.34)');
    grad.addColorStop(0.55, 'rgba(125, 211, 252, 0.14)');
    grad.addColorStop(1.0, 'rgba(56, 189, 248, 0.0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(0, 0, 112, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = '#ffffff';
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.shadowColor = 'rgba(56, 189, 248, 0.92)';
    ctx.shadowBlur = 6;

    const R = 98;

    // 中心双六边形冰核
    for (const hexR of style === 1 ? [20, 38] : [19]) {
      ctx.lineWidth = 6.0;
      ctx.beginPath();
      for (let k = 0; k < 6; k++) {
        const a = (Math.PI / 3) * k;
        const hx = Math.cos(a) * hexR;
        const hy = Math.sin(a) * hexR;
        if (k === 0) ctx.moveTo(hx, hy);
        else ctx.lineTo(hx, hy);
      }
      ctx.closePath();
      ctx.stroke();
    }

    // 6 根对称主晶轴与多层 60° 树枝侧羽
    for (let arm = 0; arm < 6; arm++) {
      ctx.save();
      ctx.rotate((Math.PI / 3) * arm);

      ctx.lineWidth = 7.4;
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(0, -R);
      ctx.stroke();

      // 晶尖菱形冰芒
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.moveTo(0, -R - 9);
      ctx.lineTo(6.5, -R + 3);
      ctx.lineTo(0, -R + 12);
      ctx.lineTo(-6.5, -R + 3);
      ctx.closePath();
      ctx.fill();

      ctx.lineWidth = 5.4;
      const branches =
        style === 0
          ? [[0.34, 30], [0.58, 38], [0.80, 24]]
          : style === 1
          ? [[0.46, 34], [0.74, 26]]
          : style === 2
          ? [[0.28, 24], [0.48, 38], [0.68, 30], [0.85, 18]]
          : [[0.40, 40], [0.70, 26]];

      for (const [frac, bLen] of branches) {
        const y0 = -R * frac;
        for (const side of [-1, 1]) {
          ctx.beginPath();
          ctx.moveTo(0, y0);
          const bx = side * bLen * Math.sin(Math.PI / 3);
          const by = y0 - bLen * Math.cos(Math.PI / 3);
          ctx.lineTo(bx, by);
          ctx.stroke();

          if (bLen >= 26) {
            ctx.lineWidth = 3.6;
            ctx.beginPath();
            ctx.moveTo(bx * 0.55, y0 + (by - y0) * 0.55);
            ctx.lineTo(bx * 0.55 + side * 11, y0 + (by - y0) * 0.55 - 12);
            ctx.stroke();
            ctx.lineWidth = 5.4;
          }
        }
      }
      ctx.restore();
    }

    ctx.restore();
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

/**
 * 专用六角冰晶大雪花粒子材质：大片雪花清晰呈现完整六角分叉轮廓与自转动态
 */
export function createCrystalSnowMaterial(baseOpacity = 0.88) {
  const atlasTex = createCrystalSnowflakeAtlas();
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: Math.min(window.devicePixelRatio, 1.5) },
      uOpacity: { value: baseOpacity },
      uAtlas: { value: atlasTex },
      uCameraPos: { value: new THREE.Vector3() },
      uSpeedFactor: { value: 1.0 },
      uActiveRatio: { value: 0.54 },
    },
    vertexShader: /* glsl */ `
      attribute float aSize;
      attribute float aPhase;
      attribute vec3 aColor;
      attribute vec2 aVel;
      attribute float aNormIdx;
      uniform float uTime;
      uniform float uPixelRatio;
      uniform vec3 uCameraPos;
      uniform float uSpeedFactor;
      uniform float uActiveRatio;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vAngle;
      varying vec2 vCellOffset;

      void main() {
        if (aNormIdx > uActiveRatio) {
          gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
          gl_PointSize = 0.0;
          vColor = vec3(0.0);
          vAlpha = 0.0;
          vAngle = 0.0;
          vCellOffset = vec2(0.0);
          return;
        }
        vColor = aColor;
        vAlpha = 0.80 + 0.20 * sin(uTime * 1.9 + aPhase);
        vAngle = aPhase * 2.0 + uTime * (0.40 + 0.36 * fract(aPhase * 3.17));

        int variant = int(mod(floor(aPhase * 10.0), 4.0));
        vCellOffset = vec2(float(variant - (variant / 2) * 2) * 0.5, float(variant / 2) * 0.5);

        // 100% GPU 环绕相机空间无限飘雪，零 CPU 顶点遍历与零 PCIe 上传！
        float boxXZ = 116.0;
        float boxY = 46.0;
        float tSnow = uTime * uSpeedFactor;
        vec3 wPos = position;
        wPos.y -= aVel.x * tSnow;
        wPos.x += sin(tSnow * 0.72 + aPhase) * aVel.y * 1.25;
        wPos.z += cos(tSnow * 0.61 + aPhase * 1.3) * aVel.y * 1.25;

        wPos.x = uCameraPos.x + mod(wPos.x - uCameraPos.x + boxXZ * 0.5, boxXZ) - boxXZ * 0.5;
        wPos.z = uCameraPos.z + mod(wPos.z - uCameraPos.z + boxXZ * 0.5, boxXZ) - boxXZ * 0.5;
        float minY = max(-1.5, uCameraPos.y - 22.0);
        wPos.y = minY + mod(wPos.y - minY, boxY);

        vec4 mvPosition = viewMatrix * vec4(wPos, 1.0);
        float dist = -mvPosition.z;
        if (dist <= 1.2) {
          gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
          gl_PointSize = 0.0;
          vAlpha = 0.0;
          return;
        }
        float pSize = aSize * uPixelRatio * (310.0 / max(2.6, dist));
        gl_PointSize = clamp(pSize, 3.5, 42.0);
        vAlpha *= smoothstep(1.2, 3.8, dist) * smoothstep(58.0, 32.0, dist);
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform sampler2D uAtlas;
      uniform float uOpacity;
      varying vec3 vColor;
      varying float vAlpha;
      varying float vAngle;
      varying vec2 vCellOffset;

      void main() {
        if (uOpacity <= 0.005 || vAlpha <= 0.005) discard;
        vec2 centered = gl_PointCoord - vec2(0.5);
        float c = cos(vAngle);
        float s = sin(vAngle);
        vec2 rotated = vec2(centered.x * c - centered.y * s, centered.x * s + centered.y * c) + vec2(0.5);
        if (rotated.x < 0.02 || rotated.x > 0.98 || rotated.y < 0.02 || rotated.y > 0.98) discard;

        vec2 atlasUV = vCellOffset + rotated * 0.5;
        vec4 texel = texture2D(uAtlas, atlasUV);
        float alpha = texel.a * vAlpha * uOpacity;
        if (alpha < 0.03) discard;

        gl_FragColor = vec4(vColor * texel.rgb * 1.04, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.NormalBlending,
  });
}

export function createSpiralAuraMaterial(baseOpacity = 0.48) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: Math.min(window.devicePixelRatio, 1.5) },
      uOpacity: { value: baseOpacity },
    },
    vertexShader: /* glsl */ `
      attribute float aSize;
      attribute float aPhase;
      attribute vec3 aColor;
      attribute vec2 aMeta;
      uniform float uTime;
      uniform float uPixelRatio;
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        float t = fract(aMeta.x + uTime * 0.052);
        float ang = aMeta.y + t * 14.137167 + uTime * 0.24;
        float rad = (1.0 - t * 0.88) * 5.05 + 0.28 * sin(t * 10.0 + aPhase);
        vec3 p = vec3(cos(ang) * rad, 0.82 + t * 14.4, sin(ang) * rad);
        vColor = aColor;
        float fadeEnds = smoothstep(0.0, 0.12, t) * smoothstep(1.0, 0.85, t);
        vAlpha = (0.62 + 0.38 * sin(uTime * 3.2 + aPhase)) * fadeEnds;
        vec4 mvPosition = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = clamp(aSize * uPixelRatio * (165.0 / max(1.2, -mvPosition.z)), 1.5, 22.0);
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uOpacity;
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        if (uOpacity <= 0.004) discard;
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;
        float core = exp(-d * d * 20.0);
        float halo = smoothstep(0.5, 0.0, d) * 0.48;
        float alpha = (core + halo) * vAlpha * uOpacity;
        gl_FragColor = vec4(vColor * (1.0 + core * 0.75), alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
}

export function createGlowParticleMaterial(baseOpacity = 0.9) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: { value: 0 },
      uPixelRatio: { value: Math.min(window.devicePixelRatio, 2) },
      uOpacity: { value: baseOpacity },
    },
    vertexShader: /* glsl */ `
      attribute float aSize;
      attribute float aPhase;
      attribute vec3 aColor;
      uniform float uTime;
      uniform float uPixelRatio;
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        vColor = aColor;
        vAlpha = 0.65 + 0.35 * sin(uTime * 3.2 + aPhase);
        vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = aSize * uPixelRatio * (180.0 / max(1.0, -mvPosition.z));
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uOpacity;
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        float d = length(gl_PointCoord - vec2(0.5));
        if (d > 0.5) discard;
        float core = exp(-d * d * 18.0);
        float halo = smoothstep(0.5, 0.0, d) * 0.55;
        float alpha = (core + halo) * vAlpha * uOpacity;
        gl_FragColor = vec4(vColor * (1.0 + core * 0.8), alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
}

/**
 * 🔥 纯 GPU 多层体积流焰着色器 (Volumetric FBM Dancing Campfire Shader)
 * - 4 片交叉火焰曲面携带各自独立相位 aFlameSeed，配合视线掠射角柔化消隐，360° 环视零纸片穿帮感！
 * - 内置外焰绯红橙 -> 中焰琥珀金 -> 焰心炽白三层黑体辐射色温，支持 uStokeBoost 添柴轰燃暴涨互动！
 */
export function createVolumetricCampfireMaterial(uTimeUniform, uStokeBoostUniform = { value: 1.0 }) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: uTimeUniform || { value: 0 },
      uStokeBoost: uStokeBoostUniform,
    },
    vertexShader: /* glsl */ `
      attribute float aFlameSeed;
      uniform float uTime;
      uniform float uStokeBoost;
      varying vec2 vUv;
      varying float vSeed;
      varying vec3 vNormalView;
      varying vec3 vViewPos;

      void main() {
        vUv = uv;
        vSeed = aFlameSeed;
        float h = clamp(uv.y, 0.0, 1.0);
        float swayX = sin(uTime * 5.2 + aFlameSeed * 6.28 + h * 4.2) * (0.09 * h * h) * uStokeBoost;
        float swayZ = cos(uTime * 4.4 + aFlameSeed * 4.17 + h * 3.6) * (0.09 * h * h) * uStokeBoost;
        vec3 p = position;
        p.y *= mix(1.0, 1.32, clamp(uStokeBoost - 1.0, 0.0, 1.0));
        p.x += swayX;
        p.z += swayZ;

        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        vNormalView = normalize(normalMatrix * normal);
        vViewPos = -mv.xyz;
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uStokeBoost;
      varying vec2 vUv;
      varying float vSeed;
      varying vec3 vNormalView;
      varying vec3 vViewPos;

      float hash21(vec2 p) {
        p = fract(p * vec2(127.1, 311.7));
        p += dot(p, p + 34.23);
        return fract(p.x * p.y);
      }

      float vnoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        return mix(
          mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
          mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
          f.y
        );
      }

      float fbm3(vec2 p) {
        float v = 0.0;
        v += 0.55 * vnoise(p);
        v += 0.30 * vnoise(p * 2.13 + vec2(5.2, 1.3));
        v += 0.15 * vnoise(p * 4.27 + vec2(2.8, 7.1));
        return v;
      }

      void main() {
        float y = clamp(vUv.y, 0.0, 1.0);
        float x = (vUv.x - 0.5) * 2.0;

        // 掠射角柔化消隐，彻底消除交叉面片的硬边接缝
        vec3 N = dot(vNormalView, vNormalView) > 1e-6 ? normalize(vNormalView) : vec3(0.0, 0.0, 1.0);
        vec3 V = dot(vViewPos, vViewPos) > 1e-6 ? normalize(vViewPos) : vec3(0.0, 0.0, 1.0);
        float faceFade = smoothstep(0.06, 0.42, abs(dot(N, V)));

        // 随高度收窄的分叉舞动火舌轮廓 + FBM 升腾湍流 + 边界柔化防裁切
        float edgeGuard = smoothstep(0.97, 0.58, abs(x));
        float widthCurve = mix(0.84, 0.05, pow(y, 1.12)) * (0.86 + 0.26 * sin(y * 3.14159));
        float scroll = uTime * (3.3 + 0.85 * uStokeBoost);
        float n1 = fbm3(vec2(x * 2.5 + vSeed * 7.3, y * 3.2 - scroll));
        float n2 = vnoise(vec2(x * 5.6 - vSeed * 3.9, y * 6.8 - scroll * 1.48));
        // 三股分叉跳动火苗舌尖，消除单一垂直柱状感
        float tongues = sin(x * 7.8 + vSeed * 12.0 + sin(y * 5.2 - scroll * 1.2) * 1.6) * 0.14 * y;
        float turb = (n1 * 0.70 + n2 * 0.30) + tongues;

        float dist = abs(x) / max(0.04, widthCurve);
        float shape = (1.0 - dist + (turb - 0.48) * (0.58 + 0.68 * y)) * edgeGuard;
        float bottomSoft = smoothstep(0.0, 0.12, y);
        float topSoft = 1.0 - smoothstep(0.68, 0.99, y);
        float flame = clamp(shape * bottomSoft * topSoft, 0.0, 1.0);

        float outerMask = smoothstep(0.09, 0.44, flame);
        if (outerMask <= 0.004) discard;

        float midMask = smoothstep(0.36, 0.70, flame);
        float coreMask = smoothstep(0.66, 0.94, flame) * (1.0 - smoothstep(0.12, 0.62, y));

        vec3 colOuter = vec3(0.95, 0.17, 0.02);
        vec3 colMid = vec3(1.00, 0.58, 0.09);
        vec3 colCore = vec3(1.00, 0.95, 0.74);

        vec3 col = mix(colOuter, colMid, midMask);
        col = mix(col, colCore, coreMask);
        float intensity = (0.40 + 0.38 * midMask + 0.32 * coreMask) * (0.86 + 0.18 * uStokeBoost);
        float alpha = outerMask * faceFade * 0.64;

        gl_FragColor = vec4(col * intensity, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
  });
}
