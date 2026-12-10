/**
 * 极光圣诞奇幻乐园 · 四大趣味角色交互玩法引擎 (gameplay.js v11.0)
 * 严格遵守 0 新增实时光源、0 运行时材质/几何体创建、全对象池 InstancedMesh 批处理：
 * 1. ❄️ 欢乐掷雪球大战 & 戳七彩大泡泡连击 & 8 枚悬浮金色圣诞铃铛靶环 (按 Q 键或开启雪球连投左键点击)
 * 2. 🎁 12 枚极光星愿盲盒全园寻宝 -> 三阶段奖励解锁 (4个:彩虹步尘 / 8个:二段跳飞跃靴 / 12个:流金涡轮雪橇+盛典礼花)
 * 3. 🛷 地面极光魔法小雪橇自由冲刺漂移 (按 X 键或点击顶部按钮一键骑乘/收起)
 * 4. ⛸️ 镜面冰湖极光光绘轨迹 & 360° 花样滑冰旋转特技 + 🏮 摩天轮球舱窗边放飞专属心愿孔明灯 & 圣诞老人合拍 (按 R 键)
 */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createGlowParticleMaterial } from './shaders.js?v=38.1';
import { injectFuzzyFeltShader } from './textures.js?v=38.1';

function easeOutBack(k) {
  const c1 = 1.70158;
  const c3 = c1 + 1.0;
  const m = Math.min(1.0, Math.max(0.0, k)) - 1.0;
  return 1.0 + c3 * m * m * m + c1 * m * m;
}

const MAX_SNOWBALLS = 24;
const MAX_BURST_SPARKS = 260;
const MAX_ICE_RIBBONS = 220;
const MAX_WISH_LANTERNS = 18;
const GIFT_TOTAL = 12;

export class InteractiveParkGameplay {
  constructor({
    scene,
    pbrTextures,
    wonderlandFX,
    fireworkManager,
    musicBox,
    sampleGroundHeight,
    showToast,
    onHudUpdate,
    onJuiceImpulse,
  }) {
    this.scene = scene;
    this.pbrTextures = pbrTextures;
    this.wonderlandFX = wonderlandFX;
    this.fireworkManager = fireworkManager;
    this.musicBox = musicBox;
    this.sampleGroundHeight = sampleGroundHeight;
    this.showToast = showToast;
    this.onHudUpdate = onHudUpdate || (() => {});
    this.onJuiceImpulse = onJuiceImpulse || (() => {});

    this._dummy = new THREE.Object3D();
    this._v1 = new THREE.Vector3();
    this._v2 = new THREE.Vector3();
    this._v3 = new THREE.Vector3();

    // 交互成长状态
    this.snowballAimMode = false;
    this.giftsCollected = 0;
    this.unlockedRainbowTrail = false;
    this.unlockedDoubleJump = false;

    this.comboCount = 0;
    this.comboTimer = 0;
    this.bubblesPoppedTotal = 0;
    this.spinTrickTimer = 0;
    this.throwCooldown = 0;

    this.snowballs = [];
    this.snowballCursor = 0;

    this.sparks = [];
    this.sparkCursor = 0;

    this.skyBells = [];
    this.mysteryGifts = [];

    this.iceRibbons = [];
    this.iceRibbonCursor = 0;
    this.lastSkatePos = new THREE.Vector3(999, 0, 999);

    this.wishLanterns = [];
    this.wishLanternCursor = 0;
    this._ready = false;

    if (!arguments[0]?.deferBuild) {
      this.buildAllSync();
    }
  }

  buildAllSync() {
    if (this._ready) return;
    this._buildSnowballPool();
    this._buildBurstSparks();
    this._buildSkyBellTargets();
    this._buildMysteryGiftBoxes();
    this._buildIceAuroraPainter();
    this._buildPersonalWishLanterns();
    this._ready = true;
  }

  async buildAllAsync(yieldSlice = () => Promise.resolve(), hideInitially = false) {
    if (this._ready) return;
    const hideAdded = (fn) => {
      const beforeLen = this.scene.children.length;
      fn();
      if (hideInitially) {
        for (let i = beforeLen; i < this.scene.children.length; i++) {
          this.scene.children[i].visible = false;
        }
      }
    };
    hideAdded(() => {
      this._buildSnowballPool();
      this._buildBurstSparks();
      this._buildSkyBellTargets();
    });
    await yieldSlice();
    hideAdded(() => {
      this._buildMysteryGiftBoxes();
      this._buildIceAuroraPainter();
      this._buildPersonalWishLanterns();
    });
    this._ready = true;
  }

  // ============================================================================
  // 1. ❄️ 羊毛毡雪球抛射池 & 绚丽彩虹受击星花粒子池
  // ============================================================================
  _buildSnowballPool() {
    const geo = new THREE.IcosahedronGeometry(0.19, 2);
    const mat = new THREE.MeshStandardMaterial({
      color: 0xf6fbff,
      emissive: 0x62d8ff,
      emissiveIntensity: 0.25,
      roughness: 0.85,
      normalMap: this.pbrTextures ? this.pbrTextures.snowNormalMap : null,
    });
    injectFuzzyFeltShader(mat, 0.30);

    this.snowballIM = new THREE.InstancedMesh(geo, mat, MAX_SNOWBALLS);
    this.snowballIM.frustumCulled = false;
    this.snowballIM.castShadow = false;
    this.snowballIM.count = 0;
    this.scene.add(this.snowballIM);

    for (let i = 0; i < MAX_SNOWBALLS; i++) {
      this.snowballs.push({
        active: false,
        life: 0,
        pos: new THREE.Vector3(0, -999, 0),
        vel: new THREE.Vector3(),
      });
      this._dummy.position.set(0, -999, 0);
      this._dummy.scale.setScalar(0.0001);
      this._dummy.updateMatrix();
      this.snowballIM.setMatrixAt(i, this._dummy.matrix);
    }
    this.snowballIM.instanceMatrix.needsUpdate = true;
  }

  _buildBurstSparks() {
    this.sparkGeo = new THREE.BufferGeometry();
    this.sparkPos = new Float32Array(MAX_BURST_SPARKS * 3);
    this.sparkSize = new Float32Array(MAX_BURST_SPARKS);
    this.sparkPhase = new Float32Array(MAX_BURST_SPARKS);
    this.sparkCol = new Float32Array(MAX_BURST_SPARKS * 3);

    for (let i = 0; i < MAX_BURST_SPARKS; i++) {
      this.sparkPos[i * 3 + 1] = -999;
      this.sparkPhase[i] = Math.random() * Math.PI * 2;
      this.sparks.push({
        life: 0,
        maxLife: 1,
        vx: 0,
        vy: 0,
        vz: 0,
        baseSize: 0.32,
      });
    }
    this.sparkGeo.setAttribute('position', new THREE.BufferAttribute(this.sparkPos, 3));
    this.sparkGeo.setAttribute('aSize', new THREE.BufferAttribute(this.sparkSize, 1));
    this.sparkGeo.setAttribute('aPhase', new THREE.BufferAttribute(this.sparkPhase, 1));
    this.sparkGeo.setAttribute('aColor', new THREE.BufferAttribute(this.sparkCol, 3));

    this.sparkMat = createGlowParticleMaterial(0.96);
    this.sparkPoints = new THREE.Points(this.sparkGeo, this.sparkMat);
    this.sparkPoints.frustumCulled = false;
    this.sparkPoints.renderOrder = 8;
    this.sparkGeo.setDrawRange(0, 0);
    this.scene.add(this.sparkPoints);
    this._hasActiveSparks = false;
  }

  spawnRainbowBurst(origin, count = 18, palette = 'rainbow', speedScale = 1.0) {
    this._hasActiveSparks = true;
    if (this.sparkGeo.drawRange.count === 0) {
      this.sparkGeo.setDrawRange(0, MAX_BURST_SPARKS);
    }
    for (let k = 0; k < count; k++) {
      const idx = this.sparkCursor;
      this.sparkCursor = (this.sparkCursor + 1) % MAX_BURST_SPARKS;
      const st = this.sparks[idx];
      const i3 = idx * 3;

      const th = Math.random() * Math.PI * 2;
      const ph = Math.acos(2 * Math.random() - 1);
      const spd = (1.6 + Math.random() * 3.8) * speedScale;

      this.sparkPos[i3] = origin.x + (Math.random() - 0.5) * 0.25;
      this.sparkPos[i3 + 1] = origin.y + (Math.random() - 0.5) * 0.25;
      this.sparkPos[i3 + 2] = origin.z + (Math.random() - 0.5) * 0.25;

      st.vx = Math.sin(ph) * Math.cos(th) * spd;
      st.vy = Math.abs(Math.cos(ph)) * spd * 0.85 + 1.1;
      st.vz = Math.sin(ph) * Math.sin(th) * spd;
      st.maxLife = 0.65 + Math.random() * 0.55;
      st.life = st.maxLife;
      st.baseSize = 0.26 + Math.random() * 0.26;

      if (palette === 'gold') {
        this.sparkCol[i3] = 1.0;
        this.sparkCol[i3 + 1] = 0.82 + Math.random() * 0.15;
        this.sparkCol[i3 + 2] = 0.30 + Math.random() * 0.25;
      } else if (palette === 'snow') {
        this.sparkCol[i3] = 0.78;
        this.sparkCol[i3 + 1] = 0.96;
        this.sparkCol[i3 + 2] = 1.0;
      } else {
        const hue = (k / count + Math.random() * 0.15) % 1.0;
        const c = this._tmpColor || (this._tmpColor = new THREE.Color());
        c.setHSL(hue, 0.92, 0.66);
        this.sparkCol[i3] = c.r;
        this.sparkCol[i3 + 1] = c.g;
        this.sparkCol[i3 + 2] = c.b;
      }
    }
  }

  // ============================================================================
  // 2. 🔔 8 枚悬浮金色圣诞铃铛连击靶环
  // ============================================================================
  _buildSkyBellTargets() {
    const bellSpots = [
      { x: -3.2, y: 3.6, z: 16.5 },
      { x: 3.2, y: 3.8, z: 16.5 },
      { x: -7.8, y: 4.3, z: 11.8 },
      { x: 7.8, y: 4.3, z: 11.8 },
      { x: -11.5, y: 4.6, z: 16.2 },
      { x: 11.5, y: 4.6, z: 17.2 },
      { x: -4.8, y: 4.8, z: 6.2 },
      { x: 4.8, y: 4.8, z: 6.2 },
    ];

    const goldMat = new THREE.MeshStandardMaterial({
      color: 0xffd65c,
      emissive: 0xb86e10,
      emissiveIntensity: 0.36,
      roughness: 0.14,
      metalness: 0.88,
      envMapIntensity: 1.62,
    });
    const bowMat = new THREE.MeshStandardMaterial({
      color: 0xd91c32,
      emissive: 0x480610,
      emissiveIntensity: 0.24,
      roughness: 0.32,
      metalness: 0.08,
      envMapIntensity: 1.18,
    });
    const ringMat = new THREE.MeshBasicMaterial({
      color: 0x64f8e8,
      transparent: true,
      opacity: 0.72,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });

    const bakeGeo = (g, tx = 0, ty = 0, tz = 0, sx = 1, sy = 1, sz = 1, rx = 0) => {
      const c = g.index ? g.toNonIndexed() : g.clone();
      if (c.attributes.uv) c.deleteAttribute('uv');
      if (rx !== 0) c.rotateX(rx);
      c.scale(sx, sy, sz);
      c.translate(tx, ty, tz);
      return c;
    };

    // 采用 LatheGeometry 车削优雅弧腹欧式圣诞金铃铛轮廓（带钟肩弧线、外翻钟唇、腰线凸环与亮金钟舌珠）！
    const bellLathePts = [
      new THREE.Vector2(0.001, 0.24),
      new THREE.Vector2(0.11, 0.22),
      new THREE.Vector2(0.17, 0.15),
      new THREE.Vector2(0.20, 0.02),
      new THREE.Vector2(0.24, -0.10),
      new THREE.Vector2(0.33, -0.19),
      new THREE.Vector2(0.38, -0.23),
      new THREE.Vector2(0.35, -0.24),
      new THREE.Vector2(0.20, -0.11),
    ];
    const mergedGoldGeo = mergeGeometries(
      [
        bakeGeo(new THREE.LatheGeometry(bellLathePts, 24)),
        bakeGeo(new THREE.TorusGeometry(0.22, 0.015, 8, 24), 0, -0.06, 0, 1, 1, 1, Math.PI / 2),
        bakeGeo(new THREE.TorusGeometry(0.055, 0.016, 8, 16), 0, 0.26, 0),
        bakeGeo(new THREE.SphereGeometry(0.086, 12, 10), 0, -0.25, 0),
      ],
      false
    );
    const haloRingGeo = new THREE.TorusGeometry(0.56, 0.028, 10, 32);
    const mergedBowGeo = mergeGeometries(
      [
        bakeGeo(new THREE.SphereGeometry(0.15, 12, 10), -0.14, 0.26, 0.02, 1.25, 0.68, 0.48),
        bakeGeo(new THREE.SphereGeometry(0.15, 12, 10), 0.14, 0.26, 0.02, 1.25, 0.68, 0.48),
        bakeGeo(new THREE.SphereGeometry(0.058, 10, 8), 0, 0.26, 0.04),
      ],
      false
    );

    for (let i = 0; i < bellSpots.length; i++) {
      const sp = bellSpots[i];
      const grp = new THREE.Group();
      grp.position.set(sp.x, sp.y, sp.z);

      const bellGold = new THREE.Mesh(mergedGoldGeo, goldMat);
      const halo = new THREE.Mesh(haloRingGeo, ringMat);
      const bows = new THREE.Mesh(mergedBowGeo, bowMat);

      grp.add(bellGold, halo, bows);
      this.scene.add(grp);

      this.skyBells.push({
        grp,
        basePos: new THREE.Vector3(sp.x, sp.y, sp.z),
        phase: i * 0.85,
        ringTimer: 0,
      });
    }
  }

  // ============================================================================
  // 3. 🎁 12 枚全园【极光星愿盲盒】与柔和光柱信标
  // ============================================================================
  _buildMysteryGiftBoxes() {
    // 调整近处盲盒至步道两侧舒适开阔位，不挡圣诞老人与吉祥物正面构图！
    const coords = [
      [-6.8, 17.6],   // 1. 中央迎宾广场左前侧
      [-5.6, 11.2],   // 2. 迎宾圣诞老人左翼外侧
      [5.6, 11.8],    // 3. 呆萌毛毡雪人右翼外侧
      [-11.8, 13.5],  // 4. 西南传送牌旁（集齐4个解锁彩虹星虹步尘！）
      [-45.0, 26.5],  // 5. 西南42米圣诞花环摩天轮拐杖糖拱门前广场
      [-36.5, -28.0], // 6. 西北38米镜面大冰湖木栈桥头
      [-56.0, -25.4], // 7. 西北镜面大冰湖中心【星晶方尖碑岛】岸边
      [0.0, -13.6],   // 8. 22米圣树北侧观景台（集齐8个解锁凌空二段跳魔法靴！）
      [44.5, 24.5],   // 9. 东南皇家巴洛克旋转木马冬青花园入口
      [3.6, 40.2],    // 10. 南侧1034米「极光巨龙号」过山车嘉年华站台正前入口（安全避开站台碰撞圆）
      [42.5, -15.0],  // 11. 东北大型篝火晚会原木长椅旁
      [47.8, -20.5],  // 12. 东北八角热可可圣诞市集木亭前（安全避开木亭碰撞圆，集齐12个解锁流金氮气雪橇！）
    ];

    const boxGeo = new THREE.BoxGeometry(0.62, 0.56, 0.62);
    const prepGoldPart = (g, ty = 0) => {
      const c = g.index ? g.toNonIndexed() : g.clone();
      if (c.attributes.uv) c.deleteAttribute('uv');
      if (ty !== 0) c.translate(0, ty, 0);
      return c;
    };
    const ringRaw = new THREE.TorusGeometry(0.58, 0.028, 8, 24);
    ringRaw.rotateX(Math.PI / 2);
    const mergedGoldTrimGeo = mergeGeometries(
      [
        prepGoldPart(new THREE.BoxGeometry(0.65, 0.59, 0.14)),
        prepGoldPart(new THREE.BoxGeometry(0.14, 0.59, 0.65)),
        prepGoldPart(ringRaw, -0.32),
      ],
      false
    );

    const beamGeo = new THREE.CylinderGeometry(0.28, 0.40, 1.75, 24, 1, true);
    beamGeo.translate(0, 0.875, 0);

    const redFelt = new THREE.MeshStandardMaterial({
      color: 0xd91e36,
      emissive: 0x550814,
      emissiveIntensity: 0.18,
      roughness: 0.72,
    });
    const tealFelt = new THREE.MeshStandardMaterial({
      color: 0x169c8e,
      emissive: 0x09423c,
      emissiveIntensity: 0.18,
      roughness: 0.72,
    });
    const goldMat = new THREE.MeshStandardMaterial({
      color: 0xffd65c,
      emissive: 0xffaa22,
      emissiveIntensity: 0.26,
      roughness: 0.24,
      metalness: 0.78,
    });
    const beamMat = new THREE.ShaderMaterial({
      uniforms: {
        uColor: { value: new THREE.Color(0xffe291) },
      },
      vertexShader: /* glsl */ `
        varying vec3 vNormalView;
        varying vec3 vViewPos;
        varying float vH;
        void main() {
          vH = clamp(position.y / 1.75, 0.0, 1.0);
          vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
          vNormalView = normalize(normalMatrix * normal);
          vViewPos = -mvPos.xyz;
          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform vec3 uColor;
        varying vec3 vNormalView;
        varying vec3 vViewPos;
        varying float vH;
        void main() {
          vec3 N = dot(vNormalView, vNormalView) > 1e-6 ? normalize(vNormalView) : vec3(0.0, 0.0, 1.0);
          vec3 V = dot(vViewPos, vViewPos) > 1e-6 ? normalize(vViewPos) : vec3(0.0, 0.0, 1.0);
          float hSafe = clamp(vH, 0.0, 1.0);
          float invH = 1.0 - hSafe;
          float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
          float edgeSoft = ndv * ndv * sqrt(ndv);
          float vertFade = invH * invH * smoothstep(0.0, 0.18, hSafe);
          float alpha = edgeSoft * vertFade * 0.13;
          gl_FragColor = vec4(uColor, alpha);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.FrontSide,
    });

    for (let i = 0; i < coords.length; i++) {
      const [gx, gz] = coords[i];
      const gy = this.sampleGroundHeight(gx, gz, 0.45, false);
      const grp = new THREE.Group();
      grp.position.set(gx, gy + 0.55, gz);

      const bMesh = new THREE.Mesh(boxGeo, i % 2 === 0 ? redFelt : tealFelt);
      const goldTrim = new THREE.Mesh(mergedGoldTrimGeo, goldMat);
      const beam = new THREE.Mesh(beamGeo, beamMat);
      beam.position.y = -0.35;

      grp.add(bMesh, goldTrim, beam);
      this.scene.add(grp);

      this.mysteryGifts.push({
        id: i,
        grp,
        baseY: gy + 0.58,
        x: gx,
        z: gz,
        collected: false,
        collectAnim: 0,
      });
    }
  }

  // ============================================================================
  // 4. ⛸️ 镜面冰湖极光光绘冰痕 + 🏮 高空专属心愿孔明灯 + 🛷 个人冲刺小雪橇
  // ============================================================================
  _buildIceAuroraPainter() {
    const segGeo = new THREE.PlaneGeometry(0.36, 0.78);
    segGeo.rotateX(-Math.PI / 2);
    const segMat = new THREE.MeshBasicMaterial({
      color: 0x4efce8,
      transparent: true,
      opacity: 0.68,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.iceRibbonIM = new THREE.InstancedMesh(segGeo, segMat, MAX_ICE_RIBBONS);
    this.iceRibbonIM.frustumCulled = false;
    this.iceRibbonIM.renderOrder = 3;
    this.iceRibbonIM.count = 0;
    this.scene.add(this.iceRibbonIM);

    const cCyan = new THREE.Color(0x36f9e4);
    const cGold = new THREE.Color(0xffd668);
    const cTmp = new THREE.Color();

    for (let i = 0; i < MAX_ICE_RIBBONS; i++) {
      this.iceRibbons.push({ active: false, life: 0, maxLife: 9.0, x: 0, z: 0, yaw: 0, scaleLen: 1 });
      this._dummy.position.set(0, -999, 0);
      this._dummy.scale.setScalar(0.0001);
      this._dummy.updateMatrix();
      this.iceRibbonIM.setMatrixAt(i, this._dummy.matrix);
      cTmp.copy(cCyan).lerp(cGold, (i % 12) / 11);
      this.iceRibbonIM.setColorAt(i, cTmp);
    }
    this.iceRibbonIM.instanceMatrix.needsUpdate = true;
    if (this.iceRibbonIM.instanceColor) this.iceRibbonIM.instanceColor.needsUpdate = true;
  }

  _buildPersonalWishLanterns() {
    const shadeGeo = new THREE.CylinderGeometry(0.42, 0.28, 0.92, 16, 1, true);
    const shadeMat = new THREE.MeshStandardMaterial({
      color: 0xffd27a,
      emissive: 0xff8c2b,
      emissiveIntensity: 2.1,
      roughness: 0.5,
      side: THREE.DoubleSide,
    });
    const coreGeo = new THREE.SphereGeometry(0.16, 10, 8);
    const coreMat = new THREE.MeshBasicMaterial({ color: 0xfff8d6 });

    this.wishShadeIM = new THREE.InstancedMesh(shadeGeo, shadeMat, MAX_WISH_LANTERNS);
    this.wishCoreIM = new THREE.InstancedMesh(coreGeo, coreMat, MAX_WISH_LANTERNS);
    this.wishShadeIM.frustumCulled = false;
    this.wishCoreIM.frustumCulled = false;
    this.wishShadeIM.count = 0;
    this.wishCoreIM.count = 0;
    this.scene.add(this.wishShadeIM, this.wishCoreIM);

    for (let i = 0; i < MAX_WISH_LANTERNS; i++) {
      this.wishLanterns.push({
        active: false,
        life: 0,
        maxLife: 24.0,
        pos: new THREE.Vector3(0, -999, 0),
        vel: new THREE.Vector3(),
        phase: Math.random() * Math.PI * 2,
      });
      this._dummy.position.set(0, -999, 0);
      this._dummy.scale.setScalar(0.0001);
      this._dummy.updateMatrix();
      this.wishShadeIM.setMatrixAt(i, this._dummy.matrix);
      this.wishCoreIM.setMatrixAt(i, this._dummy.matrix);
    }
    this.wishShadeIM.instanceMatrix.needsUpdate = true;
    this.wishCoreIM.instanceMatrix.needsUpdate = true;
  }

  // ============================================================================
  // 5. 主动交互触发器：扔雪球 / 摩天轮放飞心愿灯 / 圣诞老人合拍
  // ============================================================================
  toggleSnowballMode() {
    this.snowballAimMode = !this.snowballAimMode;
    this._emitHud();
    return this.snowballAimMode;
  }

  throwSnowball(originWorldPos, dirWorld, hero) {
    if (this.throwCooldown > 0) return false;
    this.throwCooldown = 0.16;

    if (this.snowballIM && this.snowballIM.count === 0) {
      this.snowballIM.count = MAX_SNOWBALLS;
    }
    const sb = this.snowballs[this.snowballCursor];
    this.snowballCursor = (this.snowballCursor + 1) % MAX_SNOWBALLS;
    sb.active = true;
    sb.life = 2.4;
    sb.pos.copy(originWorldPos);
    sb.vel.copy(dirWorld).normalize().multiplyScalar(23.5);
    sb.vel.y += 2.6;

    if (hero) {
      hero.play('wave');
    }
    this.musicBox.playSnowballThrow();
    return true;
  }

  triggerFigureSkatingSpin(onSkatingPond, hero, playerPos) {
    if (!onSkatingPond) return false;
    this.spinTrickTimer = 1.05;
    if (hero) hero.play('cheer');
    this.musicBox.playSleighBellBurst();
    this._v1.copy(playerPos);
    this._v1.y += 1.0;
    this.spawnRainbowBurst(this._v1, 28, 'rainbow', 1.25);
    this.showToast('⛸️ 冰湖 360° 极光花样滑冰旋转！滑行轨迹正在冰面绘出星芒光带！');
    return true;
  }

  spawnPersonalWishLantern(spawnPos, driftTowardTree = true) {
    if (this.wishShadeIM && this.wishShadeIM.count === 0) {
      this.wishShadeIM.count = MAX_WISH_LANTERNS;
      this.wishCoreIM.count = MAX_WISH_LANTERNS;
    }
    const wl = this.wishLanterns[this.wishLanternCursor];
    this.wishLanternCursor = (this.wishLanternCursor + 1) % MAX_WISH_LANTERNS;
    wl.active = true;
    wl.maxLife = 24.0;
    wl.life = wl.maxLife;
    wl.pos.copy(spawnPos);

    if (driftTowardTree) {
      const dx = -spawnPos.x;
      const dz = -spawnPos.z;
      const len = Math.max(1.0, Math.hypot(dx, dz));
      wl.vel.set((dx / len) * 1.45, 1.35 + Math.random() * 0.35, (dz / len) * 1.45);
    } else {
      wl.vel.set((Math.random() - 0.5) * 0.6, 1.55 + Math.random() * 0.35, (Math.random() - 0.5) * 0.6);
    }
    this.spawnRainbowBurst(spawnPos, 16, 'gold', 0.85);
    this.musicBox.playLanternWishChime();
  }

  triggerSpecialAction({
    activeRideMode,
    activeFerrisCabin,
    playerPos,
    playerYaw,
    plazaGreeterRefs,
    partySnowmen,
    hero,
  }) {
    // 场景 A：坐在 42 米摩天轮球舱内 -> 从正前窗外放飞专属鎏金心愿孔明灯缓缓升向圣诞树！
    if (activeRideMode === 'ferris' && activeFerrisCabin) {
      this._v1.set((Math.random() - 0.5) * 1.1, -2.35, 7.8);
      activeFerrisCabin.localToWorld(this._v1);
      const wl = this.wishLanterns[this.wishLanternCursor];
      this.spawnPersonalWishLantern(this._v1, true);
      wl.vel.y = 0.78 + Math.random() * 0.22;
      this._v3.set(0, 1.2, 0);
      this.fireworkManager.launchShell(this._v3, 7, true, 54);
      this.showToast('🏮 已在摩天轮球舱窗外放飞【专属鎏金心愿灯】！正带着星光飘向22米圣诞树！');
      return;
    }

    // 场景 A2：乘坐环树蒸汽小火车 -> 拉响双音黄铜蒸汽汽笛并喷涌星光白烟云团！
    if (activeRideMode === 'train') {
      if (this.musicBox && typeof this.musicBox.playTrainWhistle === 'function') {
        this.musicBox.playTrainWhistle();
      }
      if (this.wonderlandFX && typeof this.wonderlandFX.puffTrainWhistleSteam === 'function') {
        if (this.wonderlandFX.puffTrainWhistleSteam(this._v1)) {
          this.spawnRainbowBurst(this._v1, 24, 'gold', 1.15);
        }
      }
      if (plazaGreeterRefs) {
        for (const gr of plazaGreeterRefs) gr.cheerTimer = 2.2;
      }
      this.onJuiceImpulse(0.14);
      this.showToast('🚂 呜——呜——！拉响极光特快黄铜蒸汽汽笛，烟囱喷出星光云团，圣诞老人向你挥手致意！');
      return;
    }

    // 场景 A3：骑乘巴洛克宫殿旋转木马 -> 从骏马鞍旁放飞皇家鎏金心愿星灯！
    if (activeRideMode === 'carousel') {
      this._v1.set(playerPos.x, playerPos.y + 1.55, playerPos.z);
      this.spawnPersonalWishLantern(this._v1, true);
      if (this.musicBox) this.musicBox.playSleighBellBurst();
      this.showToast('🎠 已在旋转木马白驹背上放飞【皇家鎏金心愿灯】，伴着八音盒旋律升向夜空！');
      return;
    }

    // 场景 B：走近广场迎宾圣诞老人与呆萌雪人 -> 三人欢快合影互动！
    const distSanta = Math.hypot(playerPos.x - -1.65, playerPos.z - 12.6);
    const distSnowman = Math.hypot(playerPos.x - 1.65, playerPos.z - 12.6);
    if (activeRideMode === 'none' && (distSanta < 6.8 || distSnowman < 6.8)) {
      if (hero) hero.play('cheer');
      for (const gr of plazaGreeterRefs) {
        gr.cheerTimer = 2.4;
      }
      for (const sm of partySnowmen) {
        if (Math.hypot(sm.obj.position.x - 1.65, sm.obj.position.z - 12.6) < 3.0) {
          sm.hitBounceVel = 5.6;
          sm.spinTimer = 1.6;
        }
      }
      this._v1.set(0, 2.4, 12.6);
      this.spawnRainbowBurst(this._v1, 32, 'gold', 1.3);
      this._v3.set(-1.8, 2.5, 12.2);
      this.spawnPersonalWishLantern(this._v3, false);
      this._v3.set(1.8, 2.5, 12.2);
      this.spawnPersonalWishLantern(this._v3, false);
      this._v3.set(-3.5, 1.0, 4.0);
      this.fireworkManager.launchShell(this._v3, 7, true, 46);
      this._v3.set(3.5, 1.0, 4.0);
      this.fireworkManager.launchShell(this._v3, 8, true, 48);
      this.showToast('📸 咔嚓！圣诞老人与呆萌雪人向你开心招手欢跳，并点亮双子心愿星灯！');
      return;
    }

    // 场景 C：任意位置放飞一盏手捧心愿孔明灯
    this._v1.set(
      playerPos.x + Math.sin(playerYaw) * 1.4,
      playerPos.y + 1.5,
      playerPos.z + Math.cos(playerYaw) * 1.4
    );
    this.spawnPersonalWishLantern(this._v1, true);
    this.showToast('🏮 你亲手放飞了一盏【极光心愿孔明灯】，愿冬日心想事成！');
  }

  _bumpCombo(points = 1) {
    this.comboCount += points;
    this.comboTimer = 4.5;
    this._emitHud();
  }

  _collectGiftBox(g) {
    if (g.collected) return;
    g.collected = true;
    g.collectAnim = 0.001;
    this.giftsCollected++;
    this._bumpCombo(2);

    this._v2.set(g.x, g.baseY + 0.3, g.z);
    this.spawnRainbowBurst(this._v2, 34, 'gold', 1.35);
    this.musicBox.playGiftCollect(this.giftsCollected);
    this.onJuiceImpulse(this.giftsCollected >= GIFT_TOTAL ? 0.42 : 0.24);

    if (this.giftsCollected === 4) {
      this.unlockedRainbowTrail = true;
      this._v3.set(g.x, 1.0, g.z);
      this.fireworkManager.launchShell(this._v3, 8, true, 48);
      this.showToast('🎉 已集齐 4/12 星愿盲盒！解锁被动特效【🌈 极光七彩星虹步尘】！');
    } else if (this.giftsCollected === 8) {
      this.unlockedDoubleJump = true;
      this._v3.set(g.x, 1.0, g.z);
      this.fireworkManager.launchShell(this._v3, 7, true, 52);
      this.showToast('🦌 已集齐 8/12 星愿盲盒！解锁神技【凌空二段跳魔法靴】（空中再按空格）！');
    } else if (this.giftsCollected >= GIFT_TOTAL) {
      for (let k = 0; k < 5; k++) {
        const a = (k / 5) * Math.PI * 2;
        this._v3.set(Math.cos(a) * 8, 1.2, Math.sin(a) * 8);
        this.fireworkManager.launchShell(this._v3, k % 2 === 0 ? 7 : 8, true, 58 + k * 3);
      }
      this.showToast('👑 恭喜集齐全部 12/12 星愿盲盒！为您鸣放皇家极光庆典礼花！');
    } else {
      this.showToast(
        `🎁 拾取极光星愿盲盒 (${this.giftsCollected}/${GIFT_TOTAL})！满4个解锁彩虹步尘，满8个解锁二段跳！`
      );
    }
    this._emitHud();
  }

  _emitHud() {
    this.onHudUpdate({
      gifts: this.giftsCollected,
      giftTotal: GIFT_TOTAL,
      combo: this.comboCount,
      popped: this.bubblesPoppedTotal,
      snowballMode: this.snowballAimMode,
      doubleJump: this.unlockedDoubleJump,
    });
  }

  // ============================================================================
  // 6. 每帧高性能物理与动画更新（0 GC / 单次矩阵提交）
  // ============================================================================
  notifyManualBubblePop(hitPos, count = 1) {
    if (!hitPos) return;
    this.bubblesPoppedTotal += count;
    this._bumpCombo(count);
    this.musicBox.playComboBubblePop(this.comboCount);
    this.spawnRainbowBurst(hitPos, 18, 'rainbow', 1.08);
    this.onJuiceImpulse(0.10);
  }

  update(dt, elapsed, ctx) {
    if (!this._ready) return;
    const {
      playerPos,
      playerYaw,
      onGround,
      onSkatingPond,
      activeRideMode,
      partySnowmen,
      plazaGreeterRefs,
      mascots,
    } = ctx;

    if (this.throwCooldown > 0) this.throwCooldown -= dt;
    if (this.comboTimer > 0) {
      this.comboTimer -= dt;
      if (this.comboTimer <= 0 && this.comboCount > 0) {
        this.comboCount = 0;
        this._emitHud();
      }
    }

    this.sparkMat.uniforms.uTime.value = elapsed;

    // 1) 玩家跳跃/飞驰时身体直接撞破半空中的七彩大泡泡！
    if (activeRideMode === 'none' && playerPos && this.wonderlandFX.bubbleActiveCount > 0) {
      this._v1.set(playerPos.x, playerPos.y + 1.15, playerPos.z);
      const bodyPopped = this.wonderlandFX.popBubblesNear(this._v1, 0.78, this._v2);
      if (bodyPopped > 0) {
        this.bubblesPoppedTotal += bodyPopped;
        this._bumpCombo(bodyPopped);
        this.musicBox.playComboBubblePop(this.comboCount);
        this.spawnRainbowBurst(this._v2, 16, 'rainbow', 0.95);
      }
    }

    // 1B) 玩家漫游走近 3D 充气照片吉祥物时：吉祥物主动转身向你 360° 空翻欢呼撒星光！
    if (activeRideMode === 'none' && playerPos && mascots) {
      const nowMs = performance.now();
      for (const m of mascots) {
        if (!m || !m.pos || m.busy || m.airborne) continue;
        if (m._playerGreetMs && nowMs - m._playerGreetMs < 4200) continue;
        const d = Math.hypot(playerPos.x - m.pos.x, playerPos.z - m.pos.z);
        if (d < 1.12) {
          m._playerGreetMs = nowMs;
          if (typeof m.tap === 'function') m.tap();
          this._v1.set(m.pos.x, m.pos.y + 0.95, m.pos.z);
          this.spawnRainbowBurst(this._v1, 14, 'gold', 0.85);
        }
      }
    }

    // 2) 更新雪球抛物线飞行与多目标趣味碰撞检测
    let sbDirty = false;
    let sbAlive = 0;
    for (let i = 0; i < MAX_SNOWBALLS; i++) {
      const sb = this.snowballs[i];
      if (!sb.active) continue;
      sbDirty = true;
      sbAlive++;
      sb.life -= dt;
      sb.vel.y -= 13.5 * dt;
      sb.pos.addScaledVector(sb.vel, dt);

      let hitSomething = false;

      // 2A) 命中七彩大泡泡 -> 彩虹爆裂 + 音阶递增啵啵音！
      const popped = this.wonderlandFX.popBubblesNear(sb.pos, 0.55, this._v2);
      if (popped > 0) {
        this.bubblesPoppedTotal += popped;
        this._bumpCombo(popped);
        this.musicBox.playComboBubblePop(this.comboCount);
        this.spawnRainbowBurst(this._v2, 20, 'rainbow', 1.1);
        this.onJuiceImpulse(0.16);
        hitSomething = true;
      }

      // 2B) 命中巨型泡泡机本体 -> 若未开启吹泡泡则直接一球打开，已开启则从被击中的该台机器喷出泡泡簇！
      if (!hitSomething && this.wonderlandFX.bubbleMachines) {
        for (let bmIdx = 0; bmIdx < this.wonderlandFX.bubbleMachines.length; bmIdx++) {
          const bm = this.wonderlandFX.bubbleMachines[bmIdx];
          if (Math.hypot(sb.pos.x - bm.x, sb.pos.z - bm.z) < 1.35 && sb.pos.y < 3.4) {
            if (!this.wonderlandFX.bubblesActive) {
              this.wonderlandFX.setBubblesActive(true);
              this.showToast('🔮 好球！雪球精准击中巨型泡泡机开关，漫天七彩大泡泡喷涌而出！');
            } else {
              for (let k = 0; k < 10; k++) this.wonderlandFX._spawnBubbleFromMachine(bmIdx, 0.5);
            }
            if (bm.root) {
              bm.root.userData.popJuiceT = 0.001;
            }
            this._bumpCombo(2);
            this.musicBox.playBubblePopBurst();
            this.spawnRainbowBurst(sb.pos, 22, 'rainbow', 1.15);
            this.onJuiceImpulse(0.24);
            hitSomething = true;
            break;
          }
        }
      }

      // 2C) 命中半空 8 枚金色圣诞铃铛靶环 -> 清脆和弦 + 连击 +2！
      if (!hitSomething) {
        for (const bell of this.skyBells) {
          if (sb.pos.distanceToSquared(bell.grp.position) < 0.88 * 0.88) {
            bell.ringTimer = 1.25;
            this._bumpCombo(2);
            this.musicBox.playSnowballHit(this.comboCount, true);
            this.spawnRainbowBurst(bell.grp.position, 26, 'gold', 1.25);
            this.onJuiceImpulse(0.26);
            if (this.comboCount >= 4 && this.comboCount % 4 === 0) {
              this._v3.set(bell.basePos.x, 1.2, bell.basePos.z);
              this.fireworkManager.launchShell(this._v3, 8, true, 46);
              this.showToast(`🔔 神准连击 ×${this.comboCount}！敲响极光金铃铛触发庆典礼花！`);
            }
            hitSomething = true;
            break;
          }
        }
      }

      // 2D) 命中全园任意呆萌雪人 -> Q弹挤压回弹 + 360° 翻滚转圈！
      if (!hitSomething && partySnowmen) {
        for (const sm of partySnowmen) {
          const dx = sb.pos.x - sm.obj.position.x;
          const dz = sb.pos.z - sm.obj.position.z;
          const dy = sb.pos.y - (sm.obj.position.y + 1.15);
          if (dx * dx + dz * dz < 1.15 * 1.15 && Math.abs(dy) < 1.35) {
            sm.hitBounceVel = 5.8;
            sm.spinTimer = 1.35;
            sm.squashT = 0.001;
            this._bumpCombo(1);
            this.musicBox.playSnowballHit(this.comboCount, false);
            this.spawnRainbowBurst(sb.pos, 22, 'snow', 1.1);
            this.onJuiceImpulse(0.22);
            this.showToast(`⛄ 噗叽！呆萌雪人被雪球逗得原地欢跳转圈！(连击 ×${this.comboCount})`);
            hitSomething = true;
            break;
          }
        }
      }

      // 2E) 命中迎宾圣诞老人、小驯鹿或北欧驼鹿 -> 开心挥手/扬蹄跳跃并回赠庆典礼花！
      if (!hitSomething && plazaGreeterRefs) {
        for (const gr of plazaGreeterRefs) {
          const dx = sb.pos.x - gr.root.position.x;
          const dz = sb.pos.z - gr.root.position.z;
          const dy = sb.pos.y - (gr.root.position.y + 1.2);
          if (dx * dx + dz * dz < 1.15 * 1.15 && Math.abs(dy) < 1.35) {
            gr.cheerTimer = 2.0;
            this._bumpCombo(2);
            this.musicBox.playSleighBellBurst();
            this.spawnRainbowBurst(sb.pos, 26, 'gold', 1.2);
            this._v3.set(gr.root.position.x, 1.2, gr.root.position.z - 2.0);
            this.fireworkManager.launchShell(this._v3, gr.isDeer ? 8 : 7, true, 46);
            if (gr.kind === 'moose') {
              this.showToast('🦌 叮咚！阔角驼鹿欢快扬起双蹄，抖响铜铃为你点亮极光星芒礼花！');
            } else if (gr.isDeer) {
              this.showToast('🦌 叮铃铃！北极白胸小驯鹿开心地踏雪欢跳，为你点亮璀璨五角星礼花！');
            } else {
              this.showToast('🎅 Ho Ho Ho！圣诞老人接住你的雪球，笑眯眯为你放了一朵高空心形礼花！');
            }
            hitSomething = true;
            break;
          }
        }
      }

      // 2F) 雪球命中广场 3D 充气吉祥物 -> 搞笑抛物线弹飞翻滚 + 连击！
      if (!hitSomething && mascots) {
        for (const m of mascots) {
          if (!m || !m.pos || m.busy) continue;
          const dx = sb.pos.x - m.pos.x;
          const dz = sb.pos.z - m.pos.z;
          const dy = sb.pos.y - (m.pos.y + 0.68);
          if (dx * dx + dz * dz < 0.78 * 0.78 && Math.abs(dy) < 0.95) {
            if (typeof m.launch === 'function') {
              m.launch(
                m.pos.clone().setY(m.pos.y + 0.24),
                new THREE.Vector3(sb.vel.x * 0.22, 6.2, sb.vel.z * 0.22)
              );
            }
            this._bumpCombo(2);
            this.musicBox.playSnowballHit(this.comboCount, false);
            this.spawnRainbowBurst(sb.pos, 22, 'rainbow', 1.12);
            this.onJuiceImpulse(0.20);
            this.showToast(`🧸 噗通！雪球精准击中 3D 吉祥物，逗得它原地腾空翻跟头！(连击 ×${this.comboCount})`);
            hitSomething = true;
            break;
          }
        }
      }

      // 2G) 雪球击中环树蒸汽小火车 -> 触发黄铜汽笛欢快鸣笛与星光蒸汽喷发！
      if (!hitSomething && this.wonderlandFX && this.wonderlandFX.trainCars) {
        for (const tc of this.wonderlandFX.trainCars) {
          if (!tc.obj) continue;
          const dx = sb.pos.x - tc.obj.position.x;
          const dz = sb.pos.z - tc.obj.position.z;
          if (dx * dx + dz * dz < 1.25 * 1.25 && sb.pos.y < 2.2) {
            if (this.musicBox && typeof this.musicBox.playTrainWhistle === 'function') {
              this.musicBox.playTrainWhistle();
            }
            if (this.wonderlandFX.puffTrainWhistleSteam(this._v2)) {
              this.spawnRainbowBurst(this._v2, 20, 'gold', 1.1);
            }
            this._bumpCombo(2);
            this.onJuiceImpulse(0.18);
            this.showToast(`🚂 呜——呜——！雪球击中极光蒸汽小火车，火车头欢快拉响汽笛回应你！(连击 ×${this.comboCount})`);
            hitSomething = true;
            break;
          }
        }
      }

      // 2H) 雪球远程精准砸中极光星愿盲盒 -> 直接远程开盒拾取！
      if (!hitSomething) {
        for (const g of this.mysteryGifts) {
          if (g.collected) continue;
          if (sb.pos.distanceToSquared(g.grp.position) < 0.85 * 0.85) {
            this._collectGiftBox(g);
            hitSomething = true;
            break;
          }
        }
      }

      // 2G) 落地雪花溅射
      const gy = this.sampleGroundHeight(sb.pos.x, sb.pos.z, 0.45, false);
      if (!hitSomething && (sb.pos.y <= gy + 0.12 || sb.life <= 0)) {
        sb.pos.y = gy + 0.12;
        this.spawnRainbowBurst(sb.pos, 10, 'snow', 0.65);
        hitSomething = true;
      }

      if (hitSomething) {
        sb.active = false;
        sbAlive--;
        this._dummy.position.set(0, -999, 0);
        this._dummy.scale.setScalar(0.0001);
      } else {
        this._dummy.position.copy(sb.pos);
        this._dummy.rotation.set(elapsed * 8, elapsed * 6, 0);
        this._dummy.scale.setScalar(1.0);
      }
      this._dummy.updateMatrix();
      this.snowballIM.setMatrixAt(i, this._dummy.matrix);
    }
    if (sbDirty) {
      this.snowballIM.instanceMatrix.needsUpdate = true;
      if (sbAlive <= 0) this.snowballIM.count = 0;
    }

    // 3) 更新 8 枚悬浮金铃铛靶环浮动与受击摇摆（同时支持玩家二段跳直接头顶撞响铃铛！）
    for (let i = 0; i < this.skyBells.length; i++) {
      const bell = this.skyBells[i];
      bell.grp.position.y = bell.basePos.y + Math.sin(elapsed * 2.1 + bell.phase) * 0.24;
      bell.grp.rotation.y = elapsed * 0.85 + bell.phase;
      if (activeRideMode === 'none' && playerPos && bell.ringTimer <= 0.2) {
        const dx = playerPos.x - bell.grp.position.x;
        const dz = playerPos.z - bell.grp.position.z;
        const dy = playerPos.y + 1.4 - bell.grp.position.y;
        if (dx * dx + dz * dz + dy * dy < 1.15 * 1.15) {
          bell.ringTimer = 1.25;
          this._bumpCombo(2);
          this.musicBox.playSnowballHit(this.comboCount, true);
          this.spawnRainbowBurst(bell.grp.position, 24, 'gold', 1.2);
        }
      }
      if (bell.ringTimer > 0) {
        bell.ringTimer = Math.max(0, bell.ringTimer - dt);
        bell.grp.rotation.z = Math.sin(bell.ringTimer * 28.0) * 0.45 * bell.ringTimer;
        bell.grp.scale.setScalar(1.0 + 0.28 * bell.ringTimer);
      } else {
        bell.grp.rotation.z = Math.sin(elapsed * 1.8 + bell.phase) * 0.06;
        bell.grp.scale.setScalar(1.0);
      }
    }

    // 4) 更新 12 枚极光星愿盲盒旋转浮动与玩家跑近拾取
    for (let i = 0; i < this.mysteryGifts.length; i++) {
      const g = this.mysteryGifts[i];
      if (!g.collected) {
        g.grp.position.y = g.baseY + Math.sin(elapsed * 2.6 + i * 0.7) * 0.16;
        g.grp.rotation.y = elapsed * 1.35 + i;
        if (activeRideMode === 'none' && playerPos) {
          const dx = playerPos.x - g.x;
          const dz = playerPos.z - g.z;
          if (dx * dx + dz * dz < 1.85 * 1.85 && Math.abs(playerPos.y - g.baseY) < 2.2) {
            this._collectGiftBox(g);
          }
        }
      } else if (g.collectAnim > 0 && g.collectAnim < 1.0) {
        g.collectAnim += dt * 3.0;
        if (g.collectAnim >= 1.0) {
          g.grp.position.set(0, -999, 0);
          g.grp.scale.setScalar(0.0001);
        } else {
          g.grp.position.y += dt * 3.6;
          g.grp.rotation.y += dt * 14.0;
          // Game Feel: 先以 EaseOutBack 弹胀至 ~1.22x，再丝滑收缩升空消散
          const popPhase = g.collectAnim < 0.28
            ? 1.0 + 0.22 * easeOutBack(g.collectAnim / 0.28)
            : 1.22 * (1.0 - (g.collectAnim - 0.28) / 0.72);
          g.grp.scale.setScalar(Math.max(0.001, popPhase));
        }
      }
    }

    // 5) 更新镜面冰湖极光光绘轨迹
    if (activeRideMode === 'none' && onSkatingPond && onGround && playerPos) {
      const distMoved = Math.hypot(playerPos.x - this.lastSkatePos.x, playerPos.z - this.lastSkatePos.z);
      if (distMoved > 0.34) {
        if (distMoved < 4.0) {
          if (this.iceRibbonIM.count === 0) this.iceRibbonIM.count = MAX_ICE_RIBBONS;
          const seg = this.iceRibbons[this.iceRibbonCursor];
          this.iceRibbonCursor = (this.iceRibbonCursor + 1) % MAX_ICE_RIBBONS;
          seg.active = true;
          seg.maxLife = 9.5;
          seg.life = seg.maxLife;
          seg.x = 0.5 * (playerPos.x + this.lastSkatePos.x);
          seg.z = 0.5 * (playerPos.z + this.lastSkatePos.z);
          seg.yaw = Math.atan2(playerPos.x - this.lastSkatePos.x, playerPos.z - this.lastSkatePos.z);
          seg.scaleLen = Math.min(2.2, distMoved / 0.55);
        }
        this.lastSkatePos.copy(playerPos);
      }
    } else if (playerPos) {
      this.lastSkatePos.set(999, 0, 999);
    }

    if (this.iceRibbonIM.count > 0) {
      let iceDirty = false;
      let iceAlive = 0;
      for (let i = 0; i < MAX_ICE_RIBBONS; i++) {
        const seg = this.iceRibbons[i];
        if (!seg.active) continue;
        iceDirty = true;
        seg.life -= dt;
        if (seg.life <= 0) {
          seg.active = false;
          this._dummy.position.set(0, -999, 0);
          this._dummy.scale.setScalar(0.0001);
        } else {
          iceAlive++;
          const fade = Math.min(1.0, seg.life / 2.2);
          this._dummy.position.set(seg.x, 0.085, seg.z);
          this._dummy.rotation.set(0, seg.yaw, 0);
          this._dummy.scale.set(fade, 1.0, seg.scaleLen);
        }
        this._dummy.updateMatrix();
        this.iceRibbonIM.setMatrixAt(i, this._dummy.matrix);
      }
      if (iceDirty) {
        this.iceRibbonIM.instanceMatrix.needsUpdate = true;
        if (iceAlive === 0) this.iceRibbonIM.count = 0;
      }
    }

    // 6) 更新花样滑冰 360° 旋转计时
    if (this.spinTrickTimer > 0) {
      this.spinTrickTimer = Math.max(0, this.spinTrickTimer - dt);
    }

    // 7) 更新玩家亲手放飞的高空专属鎏金心愿孔明灯
    if (this.wishShadeIM.count > 0) {
      let wlDirty = false;
      let wlAlive = 0;
      for (let i = 0; i < MAX_WISH_LANTERNS; i++) {
        const wl = this.wishLanterns[i];
        if (!wl.active) continue;
        wlDirty = true;
        wl.life -= dt;
        if (wl.life <= 0) {
          wl.active = false;
          this._dummy.position.set(0, -999, 0);
          this._dummy.scale.setScalar(0.0001);
          this._dummy.updateMatrix();
          this.wishShadeIM.setMatrixAt(i, this._dummy.matrix);
          this.wishCoreIM.setMatrixAt(i, this._dummy.matrix);
          continue;
        }
        wlAlive++;
        wl.pos.x += (wl.vel.x + Math.sin(elapsed * 1.1 + wl.phase) * 0.45) * dt;
        wl.pos.y += wl.vel.y * dt;
        wl.pos.z += (wl.vel.z + Math.cos(elapsed * 0.9 + wl.phase) * 0.45) * dt;

        const grow = Math.min(1.0, (wl.maxLife - wl.life) * 2.5);
        const fadeOut = Math.min(1.0, wl.life * 0.4);
        const sc = Math.max(0.001, 1.18 * grow * fadeOut);

        this._dummy.position.copy(wl.pos);
        this._dummy.rotation.set(
          Math.sin(elapsed * 1.5 + wl.phase) * 0.08,
          elapsed * 0.5 + wl.phase,
          Math.cos(elapsed * 1.3 + wl.phase) * 0.08
        );
        this._dummy.scale.setScalar(sc);
        this._dummy.updateMatrix();
        this.wishShadeIM.setMatrixAt(i, this._dummy.matrix);

        this._dummy.position.set(wl.pos.x, wl.pos.y - 0.15 * sc, wl.pos.z);
        this._dummy.scale.setScalar(sc * (0.9 + 0.2 * Math.sin(elapsed * 10 + wl.phase)));
        this._dummy.updateMatrix();
        this.wishCoreIM.setMatrixAt(i, this._dummy.matrix);
      }
      if (wlDirty) {
        this.wishShadeIM.instanceMatrix.needsUpdate = true;
        this.wishCoreIM.instanceMatrix.needsUpdate = true;
        if (wlAlive === 0) {
          this.wishShadeIM.count = 0;
          this.wishCoreIM.count = 0;
        }
      }
    }

    // 8) 更新彩虹受击星花粒子（闲置时 0 CPU 循环 & 0 GPU drawRange）
    if (this._hasActiveSparks) {
      let activeSparks = 0;
      for (let i = 0; i < MAX_BURST_SPARKS; i++) {
        const st = this.sparks[i];
        if (st.life > 0) {
          activeSparks++;
          st.life -= dt;
          const i3 = i * 3;
          this.sparkPos[i3] += st.vx * dt;
          this.sparkPos[i3 + 1] += st.vy * dt;
          this.sparkPos[i3 + 2] += st.vz * dt;
          st.vy -= 5.6 * dt;
          this.sparkSize[i] = st.baseSize * Math.max(0, st.life / st.maxLife);
        } else {
          this.sparkSize[i] = 0;
        }
      }
      this.sparkGeo.attributes.position.needsUpdate = true;
      this.sparkGeo.attributes.aSize.needsUpdate = true;
      this.sparkGeo.attributes.aColor.needsUpdate = true;
      if (activeSparks === 0) {
        this._hasActiveSparks = false;
        this.sparkGeo.setDrawRange(0, 0);
      }
    }
  }
}
