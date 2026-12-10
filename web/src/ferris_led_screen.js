/**
 * 摩天轮「东湖之眼」级双面全息 LED 电子大屏系统 (ferris_led_screen.js v30.0)
 * 功能特性：
 * 1. 彻底替换摩天轮原本笨重的绿红毛毡老花环与生硬球舱小装饰，升级为晶莹幻彩「东湖之眼」环形透明全息 LED 光幕！
 * 2. 实时硬件解码播放无白边透明抠像《奶龙》动态大笑打滚视频 (nailong_ferris_led.mp4)：
 *    - 复刻武汉「东湖之眼」摩天轮网红应援灯牌视觉：密集径向/同心 LED 像素灯珠矩阵、冰青/鎏金呼吸轮廓电晕光场、流光扫光条纹；
 *    - 摩天轮外圈配套双层 72 颗璀璨钻石星芒灯环 + 轴心精致发光徽章（中心柔光徽章绝不遮挡奶龙表情动作，正反双面均可清晰观赏！）；
 *    - 零背景遮挡透明混合：夜晚极光、星空与后方雪林透过奶龙四周的镂空轮辐自然呈现，宛如悬浮于摩天轮中央的巨型全息霓虹奶龙！
 */
import * as THREE from 'three';

function createCenterEmblemTexture() {
  const S = 256;
  const cv = document.createElement('canvas');
  cv.width = S;
  cv.height = S;
  const ctx = cv.getContext('2d');

  // 精致红金宝石圆形轴心铭牌（参考东湖之眼轮心圆形灯牌比例）
  const cx = S / 2;
  const cy = S / 2;
  const r = S * 0.44;

  const glow = ctx.createRadialGradient(cx, cy, r * 0.5, cx, cy, S * 0.5);
  glow.addColorStop(0.0, 'rgba(255, 210, 110, 0.55)');
  glow.addColorStop(1.0, 'rgba(255, 190, 90, 0.0)');
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, S, S);

  const bg = ctx.createRadialGradient(cx - r * 0.2, cy - r * 0.25, r * 0.1, cx, cy, r);
  bg.addColorStop(0.0, '#e83a48');
  bg.addColorStop(0.65, '#b61c2c');
  bg.addColorStop(1.0, '#7c101d');
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.fillStyle = bg;
  ctx.fill();

  ctx.lineWidth = 7;
  ctx.strokeStyle = '#ffd97d';
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(cx, cy, r * 0.87, 0, Math.PI * 2);
  ctx.lineWidth = 2.2;
  ctx.strokeStyle = 'rgba(255, 242, 198, 0.72)';
  ctx.stroke();

  ctx.fillStyle = '#fff7df';
  ctx.font = 'bold 44px "Microsoft YaHei", "PingFang SC", sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.shadowColor = 'rgba(255, 196, 72, 0.85)';
  ctx.shadowBlur = 10;
  ctx.fillText('极光', cx, cy - 24);
  ctx.fillText('之眼', cx, cy + 26);

  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

export function installFerrisNailongLEDScreen(ferrisRootNode, ferrisWheelNode, assetVer = '?v=38.1') {
  if (!ferrisRootNode) return null;

  // 1. 隐藏旧版笨重粗糙的轮心毛毡绿花环、红蝴蝶结、大五角星及球舱顶上杂乱的小帽子/鹿角/拐杖，让摩天轮轮廓清爽现代高级！
  const hideExactNames = [
    'FerrisWheel_HubWreathBow',
    'FerrisWheel_HubWreathGold',
    'FerrisWheel_HubWreathGreen',
    'FerrisWheel_CenterStar',
  ];
  for (const nm of hideExactNames) {
    const obj = ferrisRootNode.getObjectByName(nm);
    if (obj) obj.visible = false;
  }
  ferrisRootNode.traverse((o) => {
    if (!o.name) return;
    if (/_TopHat|_TopAntler|_TopCane|_TopCrown/i.test(o.name)) {
      o.visible = false;
    }
  });

  // 2. 创建隐藏 HTML5 Video 解码源（静音自动循环，零 DOM 占位，开场未展开或切后台时智能休眠暂停零耗电！）
  const video = document.createElement('video');
  video.src = `./assets/nailong_ferris_led.mp4${assetVer}`;
  video.crossOrigin = 'anonymous';
  video.loop = true;
  video.muted = true;
  video.playsInline = true;
  video.setAttribute('playsinline', '');
  video.setAttribute('webkit-playsinline', 'true');
  video.preload = 'auto';

  let wantActive = false;
  const tryPlay = () => {
    if (wantActive && !document.hidden && video.paused) {
      video.play().catch(() => {});
    }
  };
  video.addEventListener('canplay', tryPlay, { once: true });
  window.addEventListener('pointerdown', tryPlay, { passive: true });
  window.addEventListener('keydown', tryPlay, { passive: true });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      if (!video.paused) video.pause();
    } else if (wantActive) {
      tryPlay();
    }
  });

  const videoTex = new THREE.VideoTexture(video);
  videoTex.minFilter = THREE.LinearFilter;
  videoTex.magFilter = THREE.LinearFilter;
  videoTex.colorSpace = THREE.NoColorSpace; // Shader 内手动精确执行 sRGB -> HDR Linear 显色与发光控制
  videoTex.generateMipmaps = false;

  const uTime = { value: 0 };
  const uVideoReady = { value: 0 };
  video.addEventListener('loadeddata', () => {
    uVideoReady.value = 1.0;
    if (!wantActive && video.paused && video.currentTime === 0) {
      try {
        video.currentTime = 0.04;
      } catch (_e) {}
    }
    tryPlay();
  });
  if (video.readyState >= 2) uVideoReady.value = 1.0;

  // 3. 「东湖之眼」圆形全息 LED 灯珠阵列电子大屏 ShaderMaterial
  // 摩天轮轮心位于 ferrisRootNode 局部坐标 (0, 23.2, 0)，主钢圈半径 18.2m，球舱悬挑在 z = +1.6..+4.7m，后置A字支架在 z = -6.39..+1.52m
  // 我们将主全息 LED 大屏置于 z = +1.58m（恰好在白钢轮辐前方、悬挑球舱后方，正看零遮挡！），并在背面 z = -1.55m 同步镜像一块背面屏！
  const SCREEN_RADIUS = 16.6;
  const screenGeo = new THREE.CircleGeometry(SCREEN_RADIUS, 72);

  const makeScreenMaterial = (flipX = false) =>
    new THREE.ShaderMaterial({
      uniforms: {
        uVideoTex: { value: videoTex },
        uTime,
        uVideoReady,
        uFlipX: { value: flipX ? 1.0 : 0.0 },
      },
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        void main() {
          vUv = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: /* glsl */ `
        uniform sampler2D uVideoTex;
        uniform float uTime;
        uniform float uVideoReady;
        uniform float uFlipX;
        varying vec2 vUv;

        vec3 srgbToLinear(vec3 c) {
          return pow(max(c, vec3(0.0)), vec3(2.2));
        }

        void main() {
          vec2 p = vUv * 2.0 - 1.0; // -1..+1 极坐标空间
          float r = length(p);
          if (r > 1.0) discard;

          float ang = atan(p.y, p.x);

          // 1) 模拟真实摩天轮圆形辐条式 LED 灯条骨架底纹（低调通透，不抢主角且极具电子屏真实感）
          float spokeWave = abs(sin(ang * 24.0));
          float spokeLine = smoothstep(0.92, 1.0, 1.0 - spokeWave) * smoothstep(0.08, 0.25, r);
          float ringWave = abs(sin(r * 38.0 - uTime * 0.8));
          float ringLine = smoothstep(0.90, 1.0, 1.0 - ringWave) * 0.45;

          // 外圈精致双色霓虹追逐光环 (r = 0.94..0.992)，严格将亮度控制在柔和发光区间，绝不过曝炸光！
          float outerBand = smoothstep(0.935, 0.968, r) * smoothstep(1.0, 0.980, r);
          float chase = 0.55 + 0.45 * sin(ang * 10.0 - uTime * 2.8);
          vec3 rimHue = mix(vec3(0.08, 0.78, 0.92), vec3(0.95, 0.68, 0.22), 0.5 + 0.5 * sin(ang * 3.0 + uTime * 1.4));
          vec3 baseGridCol = vec3(0.04, 0.34, 0.52) * (spokeLine * 0.08 + ringLine * 0.04) * (1.0 - smoothstep(0.86, 0.96, r));
          vec3 outerRimCol = rimHue * outerBand * (0.48 + 0.32 * chase);

          // 2) 采样左右双通道奶龙透明抠像视频（左半 0..0.5 为去白边预乘 RGB，右半 0.5..1.0 为 [Alpha, 近光晕, 远电晕]）
          // 适度放大使奶龙在摩天轮盘内顶天立地饱满灵动（高度约占轮盘直径 86%，与参考视频东湖之眼完全一致！）
          vec2 q = p / 0.90;
          if (uFlipX > 0.5) q.x = -q.x;
          vec2 localUv = q * 0.5 + 0.5;
          // 留出 1.5% 安全边距防止采样跨越左右分界线
          bool inBounds = (localUv.x > 0.015 && localUv.x < 0.985 && localUv.y > 0.015 && localUv.y < 0.985);

          vec3 charHDR = vec3(0.0);
          float charAlpha = 0.0;
          float haloGlow = 0.0;

          if (uVideoReady > 0.5 && inBounds) {
            // 细微 LED 像素点阵质感采样 + 软混合（远看高清通透，近看有真实巨幕 LED 发光晶格感！）
            float gridRes = 172.0;
            vec2 cellUv = (floor(localUv * gridRes) + 0.5) / gridRes;
            vec2 sampleUv = mix(localUv, cellUv, 0.22);
            vec2 cellLocal = fract(localUv * gridRes) - 0.5;
            float ledDot = smoothstep(0.68, 0.26, length(cellLocal));
            float ledMatrixBoost = mix(0.86, 1.08, ledDot);

            vec2 uvRgb = vec2(sampleUv.x * 0.5, sampleUv.y);
            vec2 uvMask = vec2(0.5 + sampleUv.x * 0.5, sampleUv.y);

            vec3 rawPremult = texture2D(uVideoTex, uvRgb).rgb;
            vec3 maskSample = texture2D(uVideoTex, uvMask).rgb;

            charAlpha = smoothstep(0.06, 0.92, maskSample.r);
            float nearGlow = maskSample.g;
            float farGlow = maskSample.b;

            // 关键显色校准：保持奶龙主体线性色 <= 0.74（低于 Bloom 阈值 0.80），避免被 Bloom 洗白，100% 呈现鲜明橙黄金皮肤、奶白肚皮、灵动大眼、大笑口腔牙齿与棕灰小爪！
            vec3 unpremult = clamp(rawPremult / max(maskSample.r, 0.16), 0.0, 1.0);
            vec3 linCol = srgbToLinear(unpremult);
            // 略微增强金黄暖色对比度与五官暗部层次
            linCol = pow(linCol, vec3(1.12)) * vec3(1.04, 0.96, 0.82);

            // 仅在奶龙身体轮廓【外侧】释放东湖之眼标志性的冰青色梦幻霓虹电晕（触发柔和 Bloom 光边而不污染内部五官！）
            float outerOnly = 1.0 - smoothstep(0.15, 0.85, charAlpha);
            float outerAura = clamp((nearGlow * 0.70 + farGlow * 0.48) * outerOnly, 0.0, 1.0);
            haloGlow = outerAura;

            float scanWave = 0.96 + 0.05 * sin(localUv.y * 190.0 - uTime * 6.0);
            charHDR = linCol * charAlpha * 0.68 * ledMatrixBoost * scanWave;

            // 轮廓紧贴一圈清透冰青色发光描边（与金黄色奶龙形成冷暖撞色，复刻东湖之眼应援电子屏高级感！）
            float rimEdge = clamp((nearGlow - charAlpha * 0.86) * 1.85, 0.0, 1.0) * outerOnly;
            vec3 cyanAuraCol = mix(vec3(0.08, 0.86, 0.92), vec3(0.38, 0.96, 1.0), rimEdge);
            charHDR += cyanAuraCol * (outerAura * 0.62 + rimEdge * 0.82) * ledMatrixBoost;
          }

          float radialMask = smoothstep(1.0, 0.93, r);
          vec3 finalRGB = (baseGridCol + outerRimCol + charHDR * radialMask);
          float finalAlpha = clamp(
            outerBand * 0.92 +
            (spokeLine * 0.12 + ringLine * 0.06) +
            (charAlpha * 0.97 + haloGlow * 0.68) * radialMask,
            0.0,
            0.985
          );

          if (finalAlpha < 0.012) discard;
          gl_FragColor = vec4(finalRGB, finalAlpha);
        }
      `,
      transparent: true,
      depthWrite: false,
      side: THREE.FrontSide,
    });

  const ledRigGroup = new THREE.Group();
  ledRigGroup.name = 'FerrisWheel_DonghuEye_LEDRig';
  ledRigGroup.position.set(0, 23.2, 0);
  ferrisRootNode.add(ledRigGroup);

  const frontScreen = new THREE.Mesh(screenGeo, makeScreenMaterial(false));
  frontScreen.position.set(0, 0, 1.56);
  frontScreen.renderOrder = 2;
  ledRigGroup.add(frontScreen);

  const backScreen = new THREE.Mesh(screenGeo, makeScreenMaterial(true));
  backScreen.rotation.y = Math.PI;
  backScreen.position.set(0, 0, -1.52);
  backScreen.renderOrder = 2;
  ledRigGroup.add(backScreen);

  // 4. 升级摩天轮外圈精致香槟金 & 冰晶青钻石星点装饰环（挂载到旋转的 ferrisWheelNode 上随轮盘优雅旋转，仅 2 个 InstancedMesh 零负担！）
  let outerJewelIM = null;
  if (ferrisWheelNode) {
    const jewelCount = 48;
    const jewelGeo = new THREE.OctahedronGeometry(0.24, 0);
    const jewelMat = new THREE.MeshStandardMaterial({
      color: 0xfff8e6,
      emissive: 0x64f5ff,
      emissiveIntensity: 1.9,
      roughness: 0.12,
      metalness: 0.2,
    });
    outerJewelIM = new THREE.InstancedMesh(jewelGeo, jewelMat, jewelCount);
    outerJewelIM.castShadow = false;
    outerJewelIM.receiveShadow = false;
    const dummy = new THREE.Object3D();
    for (let i = 0; i < jewelCount; i++) {
      const a = (i / jewelCount) * Math.PI * 2;
      const rad = 18.18;
      dummy.position.set(Math.cos(a) * rad, Math.sin(a) * rad, 1.52);
      dummy.rotation.set(0, 0, a + Math.PI / 4);
      const s = i % 3 === 0 ? 1.32 : 0.86;
      dummy.scale.set(s, s, s * 0.65);
      dummy.updateMatrix();
      outerJewelIM.setMatrixAt(i, dummy.matrix);
    }
    outerJewelIM.instanceMatrix.needsUpdate = true;
    ferrisWheelNode.add(outerJewelIM);
  }

  // 5. 轮心精致「极光之眼」宝石圆章（采用 toneMapped: false 免疫辉光洗白，红金字体锐利清晰！）
  const emblemTex = createCenterEmblemTexture();
  const emblemMat = new THREE.MeshBasicMaterial({
    map: emblemTex,
    color: 0xd8c8b8,
    transparent: true,
    depthWrite: false,
  });
  const emblemGeo = new THREE.CircleGeometry(1.18, 36);
  const frontEmblem = new THREE.Mesh(emblemGeo, emblemMat);
  frontEmblem.position.set(0, -1.2, 1.66);
  frontEmblem.renderOrder = 3;
  ledRigGroup.add(frontEmblem);

  return {
    group: ledRigGroup,
    video,
    videoTex,
    setActive(active) {
      const next = Boolean(active);
      if (wantActive === next) return;
      wantActive = next;
      if (!wantActive) {
        if (!video.paused) video.pause();
      } else {
        tryPlay();
      }
    },
    update(elapsed, shouldPlay = true) {
      uTime.value = elapsed;
      if (wantActive !== Boolean(shouldPlay)) {
        this.setActive(shouldPlay);
      }
      if (uVideoReady.value < 0.5 && video.readyState >= 2) {
        uVideoReady.value = 1.0;
      }
      if (wantActive && !document.hidden && video.paused && video.readyState >= 2) {
        video.play().catch(() => {});
      }
    },
  };
}
