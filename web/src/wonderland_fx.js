/**
 * 极光圣诞奇幻乐园 · 电影级氛围与互动奇观系统 (wonderland_fx.js v7.0)
 * 包含：
 * 1. 🚂 环树羊毛毡蒸汽小火车「极光特快号」(可点击/按E/底部栏一键乘骑，含圆木黄铜铁轨、体积车头暖灯束、羊羔绒蒸汽云团、3节童话车厢)
 * 2. ✨ 欧式圣诞市集悬空星光串灯长廊 + 复古路灯丁达尔暖雾光锥 & 雪地暖金光斑
 * 3. 🏮 漫天浮空许愿孔明星灯 (72 盏柔和暖琥珀星灯冉冉升空，支持顶部按钮一键开关)
 * 4. 🎄 22米圣树双螺旋流光魔法星带 + 树顶北极星芒双光冕 + 极光冰湖水下流光波纹
 * 5. 👣 真实踏雪脚印与飞天雪橇流金彗尾
 */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { injectFuzzyFeltShader } from './textures.js?v=38.1';

const BUBBLE_MAX_COUNT = 380;

function createIridescentBubbleMaterial(uTimeUniform) {
  return new THREE.ShaderMaterial({
    uniforms: {
      uTime: uTimeUniform,
    },
    vertexShader: /* glsl */ `
      attribute float aSeed;
      uniform float uTime;
      varying vec3 vNormalView;
      varying vec3 vViewPos;
      varying float vSeed;
      void main() {
        vSeed = aSeed;
        // 真实大肥皂泡飘浮时的轻柔Q弹微形变
        float wob = sin(uTime * 3.6 + aSeed * 19.0 + position.y * 2.6) * 0.055;
        vec3 displaced = position * vec3(1.0 + wob, 1.0 - wob * 0.85, 1.0 + wob * 0.6);
        #ifdef USE_INSTANCING
          vec4 mvPosition = modelViewMatrix * instanceMatrix * vec4(displaced, 1.0);
          vNormalView = normalize(normalMatrix * mat3(instanceMatrix) * normal);
        #else
          vec4 mvPosition = modelViewMatrix * vec4(displaced, 1.0);
          vNormalView = normalize(normalMatrix * normal);
        #endif
        vViewPos = -mvPosition.xyz;
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      varying vec3 vNormalView;
      varying vec3 vViewPos;
      varying float vSeed;
      void main() {
        vec3 N = dot(vNormalView, vNormalView) > 1e-6 ? normalize(vNormalView) : vec3(0.0, 0.0, 1.0);
        vec3 V = dot(vViewPos, vViewPos) > 1e-6 ? normalize(vViewPos) : vec3(0.0, 0.0, 1.0);
        float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
        float fBase = clamp(1.0 - ndv, 0.0, 1.0);
        float fresnel = fBase * fBase;

        // 薄壁肥皂膜七彩光学干涉流光（随观察角与时间流转呈现青蓝、樱粉、琥珀金、星云紫！）
        float filmPhase = (1.0 - ndv) * 2.4 + vSeed * 6.0 + uTime * 0.38 + N.y * 0.45 + N.x * 0.35;
        vec3 rainbow = 0.55 + 0.45 * cos(6.28318 * (filmPhase + vec3(0.00, 0.33, 0.67)));
        vec3 auroraTint = mix(vec3(0.42, 0.96, 1.0), vec3(1.0, 0.58, 0.88), 0.5 + 0.5 * sin(vSeed * 12.0 + N.x * 2.0));
        vec3 rimCol = mix(rainbow, auroraTint, 0.35);

        // 双重晶莹镜面高光点（模拟上方极光月影与下方圣诞树暖灯反射）
        vec3 L1 = normalize(vec3(-0.42, 0.72, 0.55));
        vec3 L2 = normalize(vec3(0.48, -0.52, 0.70));
        float spec1 = pow(max(1e-4, dot(reflect(-L1, N), V)), 42.0);
        float spec2 = pow(max(1e-4, dot(reflect(-L2, N), V)), 22.0) * 0.55;

        vec3 col = rimCol * (0.28 + fresnel * 1.45) + vec3(1.0, 0.98, 0.95) * (spec1 * 1.35 + spec2 * 0.75);
        float alpha = clamp(0.06 + fresnel * 0.72 + spec1 * 0.85 + spec2 * 0.35, 0.0, 0.94);
        gl_FragColor = vec4(col, alpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    side: THREE.FrontSide,
  });
}

function createSoftRadialGlowTexture(innerHex = '#ffe4a0', midHex = '#ff9838') {
  const S = 128;
  const cv = document.createElement('canvas');
  cv.width = S;
  cv.height = S;
  const ctx = cv.getContext('2d');
  const g = ctx.createRadialGradient(S / 2, S / 2, 1, S / 2, S / 2, S / 2);
  g.addColorStop(0.0, innerHex);
  g.addColorStop(0.28, midHex);
  g.addColorStop(0.65, 'rgba(255, 140, 50, 0.14)');
  g.addColorStop(1.0, 'rgba(255, 120, 40, 0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, S, S);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export class WonderlandAtmosphereSystem {
  constructor(scene, pbrTextures, rideHitMap, opts = {}) {
    this.scene = scene;
    this.pbr = pbrTextures;
    this.rideHitMap = rideHitMap;
    this.glowTex = createSoftRadialGlowTexture();
    this._ready = false;

    // 小火车乘骑与站台参数（扩建至 r=10.4m，环绕恢弘圣树大广场且避开 R=12.6m 圆石环道）
    this.trainRadius = 10.4;
    this.trainBaseY = 0.46;
    this.trainAngle = 0.35;
    this.trainSpeed = 0.31; // rad/s (~3.2 m/s 悠闲童话观光速度)
    this.trainSeat = new THREE.Object3D();
    this.trainEntry = new THREE.Vector3(0, 0.46, 10.4);
    this.trainCars = [];
    this.trainWheels = [];
    this.steamPuffs = [];
    this.smokeOriginObj = null;

    // 浮空许愿星灯状态（常驻可见并通过缩放矩阵开关，避免切换 Group.visible 引发渲染列表重排卡顿）
    this.lanternsVisible = true;
    this.lanternDirty = true;
    this.lanternGroup = new THREE.Group();
    this.scene.add(this.lanternGroup);
    this.lanternMeta = [];
    this.lanternShadeIM = null;
    this.lanternCoreIM = null;

    // 🔮 奇幻巨型泡泡机与漫天七彩肥皂泡状态
    this.bubblesActive = false;
    this.bubbleMachines = [];
    this.bubbleNozzles = [];
    this.bubbleIM = null;
    this.bubblePool = [];
    this.bubbleCursor = 0;
    this.bubbleSpawnAcc = 0;
    this.bubbleActiveCount = 0;
    this.bubbleDirty = false;

    // 圣树流光与冰湖波纹着色器 Uniforms
    this.fxUniforms = {
      uTime: { value: 0 },
    };
    this.treeSpiralMeshes = [];

    // 踏雪脚印环形池
    this.footprintIM = null;
    this.footprintCount = 72;
    this.footprintCursor = 0;
    this.footprintSide = 1;
    this.lastFootPos = new THREE.Vector3(999, 0, 999);
    this.footprints = [];

    this._dummy = new THREE.Object3D();
    this._v1 = new THREE.Vector3();
    this._v2 = new THREE.Vector3();
    this.teleportSigns = [];

    if (!opts.deferBuild) {
      this.buildAllSync();
    }
  }

  buildAllSync() {
    if (this._ready) return;
    this._buildPolarExpressTrain();
    this._buildFestoonGarlandsAndLampCones();
    this._buildFloatingSkyLanterns();
    this._buildTreeSpiralMagicAndIceAurora();
    this._buildNordicTreeRugAndSnowGlitter();
    this._buildGiantBubbleMachines();
    this._buildTeleportSignposts();
    this._buildSnowFootprints();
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
    if (hideInitially && this.lanternGroup) this.lanternGroup.visible = false;
    hideAdded(() => this._buildPolarExpressTrain());
    await yieldSlice();
    hideAdded(() => {
      this._buildFestoonGarlandsAndLampCones();
      this._buildFloatingSkyLanterns();
    });
    await yieldSlice();
    hideAdded(() => {
      this._buildTreeSpiralMagicAndIceAurora();
      this._buildNordicTreeRugAndSnowGlitter();
    });
    await yieldSlice();
    hideAdded(() => {
      this._buildGiantBubbleMachines();
      this._buildTeleportSignposts();
      this._buildSnowFootprints();
    });
    this._ready = true;
  }

  // ============================================================================
  // 1. 🚂 环树羊毛毡蒸汽小火车「极光特快号」(含圆形枕木铜轨 + 车头 + 观光座舱 + 礼物车厢)
  // ============================================================================
  _feltMat(hexColor, rough = 0.88, fuzzy = 0.28) {
    const m = new THREE.MeshStandardMaterial({
      color: hexColor,
      roughness: rough,
      metalness: 0.0,
      normalMap: this.pbr ? this.pbr.feltNormalMap : null,
      normalScale: new THREE.Vector2(0.38, 0.38),
    });
    injectFuzzyFeltShader(m, fuzzy);
    return m;
  }

  _buildPolarExpressTrain() {
    const R = this.trainRadius;
    const Y = this.trainBaseY;
    const trackGroup = new THREE.Group();
    trackGroup.name = 'PolarTrain_TrackGroup';
    this.scene.add(trackGroup);
    this.trainTrackGroup = trackGroup;

    const brassMat = new THREE.MeshStandardMaterial({
      color: 0xe6b44c,
      roughness: 0.32,
      metalness: 0.65,
    });
    const woodMat = this._feltMat(0x5a3822, 0.86, 0.18);

    // 内外双环黄铜钢轨
    for (const dr of [-0.28, 0.28]) {
      const railPts = [];
      const segs = 96;
      for (let i = 0; i < segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        railPts.push(new THREE.Vector3(Math.cos(a) * (R + dr), Y + 0.055, Math.sin(a) * (R + dr)));
      }
      const railCurve = new THREE.CatmullRomCurve3(railPts, true);
      const railMesh = new THREE.Mesh(new THREE.TubeGeometry(railCurve, 128, 0.032, 8, true), brassMat);
      railMesh.receiveShadow = true;
      trackGroup.add(railMesh);
    }

    // 96 根圆润木质枕木 (InstancedMesh)
    const sleeperCount = 96;
    const sleeperGeo = new THREE.BoxGeometry(0.82, 0.045, 0.16);
    const sleeperIM = new THREE.InstancedMesh(sleeperGeo, woodMat, sleeperCount);
    sleeperIM.receiveShadow = true;
    for (let i = 0; i < sleeperCount; i++) {
      const a = (i / sleeperCount) * Math.PI * 2;
      this._dummy.position.set(Math.cos(a) * R, Y + 0.022, Math.sin(a) * R);
      this._dummy.rotation.set(0, -a, 0);
      this._dummy.scale.set(1, 1, 1);
      this._dummy.updateMatrix();
      sleeperIM.setMatrixAt(i, this._dummy.matrix);
    }
    sleeperIM.instanceMatrix.needsUpdate = true;
    trackGroup.add(sleeperIM);

    // 高级胡桃木复古搪瓷玩具小火车材质集（温润钢琴烤漆 + 拉丝黄铜 + 铸铁暗光）
    const matCrimson = new THREE.MeshStandardMaterial({
      color: 0xcc182c,
      emissive: 0x38050b,
      emissiveIntensity: 0.16,
      roughness: 0.28,
      metalness: 0.16,
      envMapIntensity: 1.32,
    });
    const matEmerald = new THREE.MeshStandardMaterial({
      color: 0x166e3d,
      emissive: 0x052212,
      emissiveIntensity: 0.14,
      roughness: 0.30,
      metalness: 0.14,
      envMapIntensity: 1.28,
    });
    const matRoyalBlue = new THREE.MeshStandardMaterial({
      color: 0x1e488a,
      emissive: 0x061632,
      emissiveIntensity: 0.14,
      roughness: 0.30,
      metalness: 0.14,
      envMapIntensity: 1.28,
    });
    const matCream = this._feltMat(0xf6f4ee, 0.76, 0.22);
    const matCoal = new THREE.MeshStandardMaterial({
      color: 0x252a34,
      roughness: 0.38,
      metalness: 0.68,
      envMapIntensity: 1.18,
    });
    const matLamp = new THREE.MeshStandardMaterial({
      color: 0xfff5cf,
      emissive: 0xffb844,
      emissiveIntensity: 2.2,
      roughness: 0.16,
    });

    const addWheelSet = (parent, zOffsets, radius = 0.19) => {
      const wGeo = new THREE.CylinderGeometry(radius, radius, 0.07, 18);
      wGeo.rotateZ(Math.PI / 2);
      const hubGeo = new THREE.CylinderGeometry(radius * 0.42, radius * 0.42, 0.09, 12);
      hubGeo.rotateZ(Math.PI / 2);
      for (const wz of zOffsets) {
        for (const side of [-1, 1]) {
          const wGrp = new THREE.Group();
          wGrp.position.set(side * 0.31, radius + 0.04, wz);
          const tire = new THREE.Mesh(wGeo, matCrimson);
          const hub = new THREE.Mesh(hubGeo, brassMat);
          wGrp.add(tire, hub);
          parent.add(wGrp);
          this.trainWheels.push(wGrp);
        }
      }
    };

    // ---------- 第 0 节：圆润羊毛毡蒸汽火车头 (Locomotive) ----------
    const loco = new THREE.Group();
    loco.name = 'PolarTrain_Locomotive';
    this.scene.add(loco);

    const chassis = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.14, 1.78), matCoal);
    chassis.position.set(0, 0.24, 0);
    loco.add(chassis);

    // 圆滚滚毛毡锅炉 (+Z 为前进方向)
    const boiler = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 1.02, 24), matCrimson);
    boiler.rotation.x = Math.PI / 2;
    boiler.position.set(0, 0.58, 0.26);
    loco.add(boiler);

    const boilerNose = new THREE.Mesh(new THREE.SphereGeometry(0.32, 22, 16), matCoal);
    boilerNose.scale.set(1, 1, 0.45);
    boilerNose.position.set(0, 0.58, 0.77);
    loco.add(boilerNose);

    for (const bz of [-0.12, 0.28, 0.65]) {
      const band = new THREE.Mesh(new THREE.TorusGeometry(0.325, 0.022, 10, 26), brassMat);
      band.position.set(0, 0.58, bz);
      loco.add(band);
    }

    // 胖烟囱 + 蒸汽发射口
    const chimney = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.095, 0.42, 18), matCoal);
    chimney.position.set(0, 0.98, 0.56);
    loco.add(chimney);
    const chimneyCrown = new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.032, 10, 20), brassMat);
    chimneyCrown.rotation.x = Math.PI / 2;
    chimneyCrown.position.set(0, 1.18, 0.56);
    loco.add(chimneyCrown);

    this.smokeOriginObj = new THREE.Object3D();
    this.smokeOriginObj.position.set(0, 1.32, 0.56);
    loco.add(this.smokeOriginObj);

    // 蒸汽室圆顶铜铃 + 黄铜汽笛管
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.14, 16, 12), brassMat);
    dome.position.set(0, 0.90, 0.14);
    const whistlePipe = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.036, 0.16, 12), brassMat);
    whistlePipe.position.set(0.08, 1.02, -0.06);
    loco.add(dome, whistlePipe);

    // 驾驶室 (森林绿烤漆 + 厚白积雪圆屋顶 + 两侧/正面透亮暖金黄铜车窗)
    const cab = new THREE.Mesh(new THREE.BoxGeometry(0.74, 0.68, 0.66), matEmerald);
    cab.position.set(0, 0.65, -0.52);
    const cabWinSide = new THREE.Mesh(new THREE.BoxGeometry(0.765, 0.26, 0.36), matLamp);
    cabWinSide.position.set(0, 0.74, -0.52);
    const cabWinFrame = new THREE.Mesh(new THREE.BoxGeometry(0.758, 0.30, 0.40), brassMat);
    cabWinFrame.position.set(0, 0.74, -0.52);
    const cabSnowRoof = new THREE.Mesh(new THREE.CapsuleGeometry(0.40, 0.52, 8, 16), matCream);
    cabSnowRoof.rotation.x = Math.PI / 2;
    cabSnowRoof.scale.set(1.05, 0.36, 1.0);
    cabSnowRoof.position.set(0, 1.03, -0.52);
    loco.add(cab, cabWinFrame, cabWinSide, cabSnowRoof);

    // 前排雪铲 (Cowcatcher)
    const catcher = new THREE.Mesh(new THREE.ConeGeometry(0.38, 0.36, 4), brassMat);
    catcher.rotation.x = Math.PI / 2;
    catcher.rotation.y = Math.PI / 4;
    catcher.scale.set(1.0, 1.0, 0.55);
    catcher.position.set(0, 0.20, 0.98);
    loco.add(catcher);

    // 车头暖金探照大灯 + 柔和丁达尔体积光锥！
    const headLamp = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.09, 0.12, 16), matLamp);
    headLamp.rotation.x = Math.PI / 2;
    headLamp.position.set(0, 0.66, 0.92);
    loco.add(headLamp);

    const beamGeo = new THREE.ConeGeometry(0.82, 3.5, 20, 1, true);
    beamGeo.translate(0, -1.75, 0);
    {
      const bPos = beamGeo.attributes.position;
      const bCols = new Float32Array(bPos.count * 3);
      for (let vi = 0; vi < bPos.count; vi++) {
        const fade = Math.pow(Math.max(0, (bPos.getY(vi) + 3.5) / 3.5), 1.7);
        bCols[vi * 3] = fade;
        bCols[vi * 3 + 1] = fade * 0.84;
        bCols[vi * 3 + 2] = fade * 0.52;
      }
      beamGeo.setAttribute('color', new THREE.BufferAttribute(bCols, 3));
    }
    beamGeo.rotateX(-Math.PI / 2);
    const beamMat = new THREE.MeshBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.14,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.DoubleSide,
    });
    const beamCone = new THREE.Mesh(beamGeo, beamMat);
    beamCone.position.set(0, 0.64, 0.96);
    loco.add(beamCone);

    addWheelSet(loco, [-0.52, 0.08, 0.62], 0.20);
    loco.scale.set(1.16, 1.14, 1.14);

    // ---------- 第 1 节：欧式半开放雕花栏杆观光车厢 (人体工学高座垫 + 宽敞脚踏木地板，全身坐姿清晰舒展零穿底！) ----------
    const coach = new THREE.Group();
    coach.name = 'PolarTrain_PassengerCoach';
    this.scene.add(coach);

    // 沉稳底盘梁 (y=0.10..0.18) + 深胡桃木观光踏板地板 (顶面 y=0.20m，厚底小白鞋稳稳平踩其上，绝不穿出车底！)
    const coachFrame = new THREE.Mesh(new THREE.BoxGeometry(0.92, 0.08, 1.72), matCoal);
    coachFrame.position.set(0, 0.14, 0);
    coach.add(coachFrame);

    const coachOakDeck = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.05, 1.76), woodMat);
    coachOakDeck.position.set(0, 0.185, 0);
    coach.add(coachOakDeck);

    // 两侧低矮皇家蓝迎宾裙板 (y=0.21..0.35m) + 开放式观景拱门黄铜立柱与扶手（侧面一眼看清自然屈膝与小白鞋！）
    for (const side of [-1, 1]) {
      const sill = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.14, 1.72), matRoyalBlue);
      sill.position.set(side * 0.46, 0.28, 0);
      coach.add(sill);

      const rearPanel = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.42, 0.54), matRoyalBlue);
      rearPanel.position.set(side * 0.46, 0.54, -0.58);
      coach.add(rearPanel);

      const frontCowling = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.34, 0.36), matRoyalBlue);
      frontCowling.position.set(side * 0.46, 0.50, 0.68);
      coach.add(frontCowling);

      for (const pz of [-0.82, -0.32, 0.52, 0.82]) {
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.56, 10), brassMat);
        post.position.set(side * 0.46, 0.49, pz);
        coach.add(post);
      }

      const topRail = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.024, 1.68, 10), brassMat);
      topRail.rotation.x = Math.PI / 2;
      topRail.position.set(side * 0.46, 0.77, 0);
      coach.add(topRail);
    }

    // 车尾弧形靠背围挡与车头皇家蓝观景前挡 + 乘客身前黄铜安全扶手杆
    const rearWall = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.68, 0.08), matRoyalBlue);
    rearWall.position.set(0, 0.54, -0.84);
    coach.add(rearWall);

    const frontWall = new THREE.Mesh(new THREE.BoxGeometry(0.98, 0.46, 0.08), matRoyalBlue);
    frontWall.position.set(0, 0.43, 0.84);
    coach.add(frontWall);

    const frontGrabBar = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.88, 12), brassMat);
    frontGrabBar.rotation.z = Math.PI / 2;
    frontGrabBar.position.set(0, 0.78, 0.32);
    coach.add(frontGrabBar);

    // 人体工学高弹红丝绒双人沙发座垫 (顶面 y=0.68m，距 y=0.20m 木地板整整 0.48m 真实椅高！) + 软包靠背
    const benchBase = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.34, 0.50), woodMat);
    benchBase.position.set(0, 0.38, -0.30);
    coach.add(benchBase);

    const benchCushion = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.13, 0.54), matCrimson);
    benchCushion.position.set(0, 0.615, -0.28);
    coach.add(benchCushion);

    const benchBackrest = new THREE.Mesh(new THREE.BoxGeometry(0.84, 0.38, 0.12), matCrimson);
    benchBackrest.position.set(0, 0.84, -0.52);
    benchBackrest.rotation.x = -0.10;
    coach.add(benchBackrest);

    this.trainSeat.name = 'PolarTrain_RideSeat';
    this.trainSeat.position.set(0, 0.68, -0.24);
    coach.add(this.trainSeat);

    // 专属暖胡桃木黄铜包边脚踏阶 (顶面 y=0.30m，适配 Q版角色可爱短腿小白鞋稳稳平踩！)
    const footStep = new THREE.Mesh(new THREE.BoxGeometry(0.76, 0.09, 0.30), woodMat);
    footStep.position.set(0, 0.255, 0.12);
    coach.add(footStep);
    const footTrim = new THREE.Mesh(new THREE.BoxGeometry(0.78, 0.022, 0.32), brassMat);
    footTrim.position.set(0, 0.302, 0.12);
    coach.add(footTrim);

    addWheelSet(coach, [-0.56, 0.56], 0.14);

    // ---------- 第 2 节：满载发光礼盒与迷你雪人尾车 ----------
    const caboose = new THREE.Group();
    caboose.name = 'PolarTrain_GiftCar';
    this.scene.add(caboose);

    const cabBase = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.14, 1.32), matCoal);
    cabBase.position.y = 0.24;
    caboose.add(cabBase);
    const cabTub = new THREE.Mesh(new THREE.BoxGeometry(0.70, 0.32, 1.26), matCrimson);
    cabTub.position.y = 0.44;
    caboose.add(cabTub);

    const giftColors = [0x1ea858, 0xe8384f, 0x2b76e8];
    giftColors.forEach((gc, idx) => {
      const gm = new THREE.MeshStandardMaterial({
        color: gc,
        roughness: 0.26,
        metalness: 0.14,
        envMapIntensity: 1.32,
      });
      const gGrp = new THREE.Group();
      gGrp.position.set((idx - 1) * 0.16, 0.68 + (idx % 2) * 0.1, (idx - 1) * 0.32);
      gGrp.rotation.y = idx * 0.4;
      const bx = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.32, 0.32), gm);
      const ribA = new THREE.Mesh(new THREE.BoxGeometry(0.332, 0.332, 0.06), brassMat);
      const ribB = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.332, 0.332), brassMat);
      gGrp.add(bx, ribA, ribB);
      caboose.add(gGrp);
    });
    addWheelSet(caboose, [-0.40, 0.40], 0.17);
    caboose.scale.set(1.14, 1.12, 1.12);

    // 注册全部网格支持鼠标悬停与点击一键上车！
    this.trainCars = [
      { obj: loco, arcOffset: 0.0 },
      { obj: coach, arcOffset: 2.06 },
      { obj: caboose, arcOffset: 3.88 },
    ];
    const carShadowGeo = new THREE.CircleGeometry(0.95, 16);
    carShadowGeo.rotateX(-Math.PI / 2);
    carShadowGeo.scale(0.68, 1.0, 1.28);
    const carShadowMat = new THREE.MeshBasicMaterial({
      color: 0x091326,
      transparent: true,
      opacity: 0.34,
      depthWrite: false,
    });
    for (const c of this.trainCars) {
      c.obj.traverse((o) => {
        if (o.isMesh) {
          o.castShadow = false;
          o.receiveShadow = true;
        }
      });
      const cs = new THREE.Mesh(carShadowGeo, carShadowMat);
      cs.position.set(0, 0.03, 0);
      c.obj.add(cs);
    }
    // 使用单个轻量隐形包围盒代理整节车厢点击检测（替代几十个小零件Mesh逐面求交，消除鼠标划过卡顿！）
    if (this.rideHitMap) {
      const proxyGeo = new THREE.BoxGeometry(0.95, 1.15, 1.85);
      const proxyMat = new THREE.MeshBasicMaterial({ visible: false });
      for (const c of this.trainCars) {
        const hitBox = new THREE.Mesh(proxyGeo, proxyMat);
        hitBox.position.set(0, 0.62, 0);
        c.obj.add(hitBox);
        this.rideHitMap.set(hitBox, 'train');
      }
    }

    // 羊羔绒团状白色蒸汽云粒子池 (32 朵柔和半透明蓬松白棉团，向上外飘升不遮脸)
    const puffGeo = new THREE.SphereGeometry(0.12, 12, 10);
    const puffMat = new THREE.MeshStandardMaterial({
      color: 0xfafcff,
      roughness: 0.95,
      transparent: true,
      opacity: 0.54,
      depthWrite: false,
    });
    this.steamIM = new THREE.InstancedMesh(puffGeo, puffMat, 32);
    this.steamIM.frustumCulled = false;
    this.scene.add(this.steamIM);
    this.steamCursor = 0;
    this.steamTimer = 0;
    for (let i = 0; i < 32; i++) {
      this.steamPuffs.push({ life: 0, maxLife: 1.6, x: 0, y: -999, z: 0, vx: 0, vy: 0, vz: 0, s: 0.001 });
      this._dummy.position.set(0, -999, 0);
      this._dummy.scale.setScalar(0.001);
      this._dummy.updateMatrix();
      this.steamIM.setMatrixAt(i, this._dummy.matrix);
    }
  }

  // ============================================================================
  // 2. ✨ 欧式圣诞市集悬空暖金串灯长廊 + 复古路灯丁达尔暖雾光锥 & 雪地暖光池
  // ============================================================================
  _buildFestoonGarlandsAndLampCones() {
    // 对齐 v12.0 五大放射庆典大道的 20 盏维多利亚高挑路灯灯泡世界坐标
    const lamps = [
      new THREE.Vector3(-4.64, 4.37, 15.5),
      new THREE.Vector3(4.64, 4.37, 15.5),
      new THREE.Vector3(-5.04, 4.37, 28.0),
      new THREE.Vector3(5.04, 4.37, 28.0),
      new THREE.Vector3(-5.34, 4.37, 40.5),
      new THREE.Vector3(5.34, 4.37, 40.5),
      new THREE.Vector3(-21.5, 4.37, 15.2),
      new THREE.Vector3(-35.5, 4.37, 23.2),
      new THREE.Vector3(-45.8, 4.37, 24.5),
      new THREE.Vector3(21.5, 4.37, 15.2),
      new THREE.Vector3(35.5, 4.37, 23.2),
      new THREE.Vector3(43.8, 4.37, 21.5),
      new THREE.Vector3(-19.9, 4.37, -11.9),
      new THREE.Vector3(-31.9, 4.37, -22.9),
      new THREE.Vector3(-37.7, 4.37, -34.5),
      new THREE.Vector3(21.5, 4.37, -9.8),
      new THREE.Vector3(35.0, 4.37, -14.8),
      new THREE.Vector3(48.0, 4.37, -22.0),
      new THREE.Vector3(-12.5, 4.37, -13.7),
      new THREE.Vector3(12.5, 4.37, -13.7),
    ];

    // A) 路灯柔和体积暖雾光束（采用视角法线菲涅尔平滑衰减着色器，彻底根除生硬三角纸片边缘！）与雪地暖光晕贴花
    const coneGeo = new THREE.ConeGeometry(2.35, 4.05, 28, 1, true);
    coneGeo.translate(0, -2.025, 0);
    const coneMat = new THREE.ShaderMaterial({
      uniforms: {
        uColorTop: { value: new THREE.Color(0xffe6a3) },
        uColorBot: { value: new THREE.Color(0xff9e3d) },
      },
      vertexShader: /* glsl */ `
        varying vec3 vNormalView;
        varying vec3 vViewPos;
        varying float vH;
        void main() {
          vH = clamp((position.y + 4.05) / 4.05, 0.0, 1.0);
          #ifdef USE_INSTANCING
            vec4 mvPos = modelViewMatrix * instanceMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * mat3(instanceMatrix) * normal);
          #else
            vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
            vNormalView = normalize(normalMatrix * normal);
          #endif
          vViewPos = -mvPos.xyz;
          gl_Position = projectionMatrix * mvPos;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform vec3 uColorTop;
        uniform vec3 uColorBot;
        varying vec3 vNormalView;
        varying vec3 vViewPos;
        varying float vH;
        void main() {
          vec3 N = dot(vNormalView, vNormalView) > 1e-6 ? normalize(vNormalView) : vec3(0.0, 0.0, 1.0);
          vec3 V = dot(vViewPos, vViewPos) > 1e-6 ? normalize(vViewPos) : vec3(0.0, 0.0, 1.0);
          // 重要：必须在片元着色器内二次 clamp（防止 4x MSAA 三角形边缘采样外推 vH < 0 导致 pow 产生 NaN！）
          float hSafe = clamp(vH, 0.0, 1.0);
          float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
          float edgeSoft = ndv * ndv * ndv;
          float vertFade = hSafe * hSafe * smoothstep(1.0, 0.86, hSafe);
          float distFade = smoothstep(1.2, 5.5, length(vViewPos));
          float alpha = edgeSoft * vertFade * distFade * 0.095;
          vec3 col = mix(uColorBot, uColorTop, hSafe);
          gl_FragColor = vec4(col, alpha);
        }
      `,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      side: THREE.FrontSide,
    });
    const poolGeo = new THREE.PlaneGeometry(6.8, 6.8);
    poolGeo.rotateX(-Math.PI / 2);
    const poolMat = new THREE.MeshBasicMaterial({
      map: this.glowTex,
      transparent: true,
      opacity: 0.24,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });

    this.festoonGroup = new THREE.Group();
    this.festoonGroup.name = 'FestoonGarland_Group';
    this.scene.add(this.festoonGroup);

    const coneIM = new THREE.InstancedMesh(coneGeo, coneMat, lamps.length);
    const poolIM = new THREE.InstancedMesh(poolGeo, poolMat, lamps.length);
    coneIM.frustumCulled = false;
    poolIM.frustumCulled = false;
    for (let i = 0; i < lamps.length; i++) {
      const lp = lamps[i];
      this._dummy.position.copy(lp);
      this._dummy.rotation.set(0, 0, 0);
      this._dummy.scale.set(1, 1, 1);
      this._dummy.updateMatrix();
      coneIM.setMatrixAt(i, this._dummy.matrix);

      this._dummy.position.set(lp.x, 0.48, lp.z);
      this._dummy.updateMatrix();
      poolIM.setMatrixAt(i, this._dummy.matrix);
    }
    coneIM.instanceMatrix.needsUpdate = true;
    poolIM.instanceMatrix.needsUpdate = true;
    this.festoonGroup.add(coneIM, poolIM);

    // B) 悬空交错垂挂暖金星光串灯长廊 (Festoon Fairy Garlands) — 合并为单次 LineSegments 绘制，24 次 DrawCall 直降为 1 次！
    const spans = [
      // 南向嘉年华与过山车站台主天幕灯廊
      [lamps[4], lamps[2], 0.62],
      [lamps[2], lamps[0], 0.62],
      [lamps[5], lamps[3], 0.62],
      [lamps[3], lamps[1], 0.62],
      [lamps[4], lamps[5], 0.68],
      [lamps[2], lamps[3], 0.68],
      [lamps[0], lamps[1], 0.68],
      [lamps[4], lamps[3], 0.78],
      [lamps[5], lamps[2], 0.78],
      [lamps[2], lamps[1], 0.78],
      [lamps[3], lamps[0], 0.78],
      // 西南摩天轮星光大道灯串
      [lamps[0], lamps[6], 0.72],
      [lamps[6], lamps[7], 0.68],
      [lamps[7], lamps[8], 0.58],
      // 东南旋转木马皇家大道灯串
      [lamps[1], lamps[9], 0.72],
      [lamps[9], lamps[10], 0.68],
      [lamps[10], lamps[11], 0.58],
      // 西北 38m 镜面大冰湖灯串
      [lamps[18], lamps[12], 0.62],
      [lamps[12], lamps[13], 0.68],
      [lamps[13], lamps[14], 0.62],
      // 东北北欧雪屋篝火市集灯串
      [lamps[19], lamps[15], 0.62],
      [lamps[15], lamps[16], 0.68],
      [lamps[16], lamps[17], 0.68],
      [lamps[18], lamps[19], 0.85],
    ];

    const wireMat = new THREE.LineBasicMaterial({ color: 0x222c3c, transparent: true, opacity: 0.7 });
    const wireSegVerts = [];
    const bulbPositions = [];
    const bulbColors = [];
    const palette = [
      new THREE.Color(0xffe08a),
      new THREE.Color(0xffb85c),
      new THREE.Color(0xfff4d2),
      new THREE.Color(0xff7a8a),
      new THREE.Color(0x64f5d8),
    ];

    for (const [pA, pB, sag] of spans) {
      let prevX = pA.x;
      let prevY = pA.y;
      let prevZ = pA.z;
      const steps = 20;
      for (let s = 1; s <= steps; s++) {
        const t = s / steps;
        const x = THREE.MathUtils.lerp(pA.x, pB.x, t);
        const z = THREE.MathUtils.lerp(pA.z, pB.z, t);
        const y = THREE.MathUtils.lerp(pA.y, pB.y, t) - Math.sin(t * Math.PI) * sag;
        wireSegVerts.push(prevX, prevY, prevZ, x, y, z);
        prevX = x;
        prevY = y;
        prevZ = z;
        if (s < steps) {
          bulbPositions.push(new THREE.Vector3(x, y - 0.05, z));
          const c = s % 5 === 0 ? palette[(s * 3) % palette.length] : palette[s % 3];
          bulbColors.push(c);
        }
      }
    }
    const mergedWireGeo = new THREE.BufferGeometry();
    mergedWireGeo.setAttribute('position', new THREE.Float32BufferAttribute(wireSegVerts, 3));
    this.festoonGroup.add(new THREE.LineSegments(mergedWireGeo, wireMat));

    const bulbGeo = new THREE.SphereGeometry(0.068, 10, 8);
    const bulbMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const bulbIM = new THREE.InstancedMesh(bulbGeo, bulbMat, bulbPositions.length);
    for (let i = 0; i < bulbPositions.length; i++) {
      this._dummy.position.copy(bulbPositions[i]);
      this._dummy.rotation.set(0, 0, 0);
      this._dummy.scale.set(0.85, 1.2, 0.85);
      this._dummy.updateMatrix();
      bulbIM.setMatrixAt(i, this._dummy.matrix);
      bulbIM.setColorAt(i, bulbColors[i].clone().multiplyScalar(1.38));
    }
    bulbIM.instanceMatrix.needsUpdate = true;
    if (bulbIM.instanceColor) bulbIM.instanceColor.needsUpdate = true;
    this.festoonGroup.add(bulbIM);
  }

  // ============================================================================
  // 3. 🏮 漫天浮空许愿星灯 (72 盏柔和暖金孔明灯 100% GPU 顶点着色器驱动，0 CPU 循环！)
  // ============================================================================
  _buildFloatingSkyLanterns() {
    const COUNT = 72;
    const shadeGeo = new THREE.CylinderGeometry(0.26, 0.19, 0.58, 12, 1, false);
    const coreGeo = new THREE.SphereGeometry(0.11, 8, 8);

    const orbitArr = new Float32Array(COUNT * 4); // baseAng, rad, y0, riseSpeed
    const metaArr = new Float32Array(COUNT * 3); // orbitSpeed, phase, scale

    for (let i = 0; i < COUNT; i++) {
      const baseAng = (i / COUNT) * Math.PI * 2 + Math.random() * 0.35;
      const rad = 28 + Math.random() * 78;
      const y0 = 3.5 + Math.random() * 52;
      const riseSpeed = 0.48 + Math.random() * 0.52;
      const orbitSpeed = (Math.random() - 0.5) * 0.024;
      const phase = Math.random() * Math.PI * 2;
      const scale = 0.85 + Math.random() * 0.62;
      orbitArr[i * 4] = baseAng;
      orbitArr[i * 4 + 1] = rad;
      orbitArr[i * 4 + 2] = y0;
      orbitArr[i * 4 + 3] = riseSpeed;
      metaArr[i * 3] = orbitSpeed;
      metaArr[i * 3 + 1] = phase;
      metaArr[i * 3 + 2] = scale;
      this.lanternMeta.push({ baseAng, rad, y: y0, riseSpeed, orbitSpeed, phase, scale });
    }

    for (const g of [shadeGeo, coreGeo]) {
      g.setAttribute('aLanternOrbit', new THREE.InstancedBufferAttribute(orbitArr, 4));
      g.setAttribute('aLanternMeta', new THREE.InstancedBufferAttribute(metaArr, 3));
    }

    const injectLanternShader = (mat, isCore, cacheKey) => {
      const uTime = this.fxUniforms.uTime;
      mat.customProgramCacheKey = () => cacheKey;
      mat.onBeforeCompile = (shader) => {
        shader.uniforms.uTime = uTime;
        shader.vertexShader = shader.vertexShader
          .replace(
            '#include <common>',
            /* glsl */ `
            #include <common>
            attribute vec4 aLanternOrbit;
            attribute vec3 aLanternMeta;
            uniform float uTime;
          `
          )
          .replace(
            '#include <begin_vertex>',
            /* glsl */ `
            #include <begin_vertex>
            float _ly = 2.8 + mod(aLanternOrbit.z - 2.8 + uTime * aLanternOrbit.w, 55.2);
            float _lang = aLanternOrbit.x + uTime * aLanternMeta.x;
            float _lph = aLanternMeta.y;
            float _lfade = clamp((_ly - 2.5) * 0.35, 0.0, 1.0) * clamp((58.0 - _ly) * 0.16, 0.0, 1.0);
            float _lx = cos(_lang) * aLanternOrbit.y + sin(uTime * 0.7 + _lph) * 0.65;
            float _lz = sin(_lang) * aLanternOrbit.y + cos(uTime * 0.6 + _lph) * 0.65;
            float _lsc = max(0.001, aLanternMeta.z * _lfade);
            ${
              isCore
                ? 'transformed = transformed * (_lsc * (0.85 + 0.22 * sin(uTime * 9.0 + _lph))) + vec3(_lx, _ly - 0.12 * _lsc, _lz);'
                : `
            float _ry = uTime * 0.25 + _lph;
            float _cy = cos(_ry), _sy = sin(_ry);
            vec3 _rotP = vec3(transformed.x * _cy + transformed.z * _sy, transformed.y, -transformed.x * _sy + transformed.z * _cy);
            transformed = _rotP * _lsc + vec3(_lx, _ly, _lz);`
            }
          `
          );
      };
      return mat;
    };

    const shadeMat = injectLanternShader(
      new THREE.MeshStandardMaterial({
        color: 0xffb35c,
        emissive: 0xff7b29,
        emissiveIntensity: 1.35,
        roughness: 0.78,
        transparent: true,
        opacity: 0.92,
      }),
      false,
      'sky_lantern_shade_gpu_v262'
    );
    const coreMat = injectLanternShader(
      new THREE.MeshBasicMaterial({ color: 0xfff8d6 }),
      true,
      'sky_lantern_core_gpu_v262'
    );

    this.lanternShadeIM = new THREE.InstancedMesh(shadeGeo, shadeMat, COUNT);
    this.lanternCoreIM = new THREE.InstancedMesh(coreGeo, coreMat, COUNT);
    this.lanternShadeIM.frustumCulled = false;
    this.lanternCoreIM.frustumCulled = false;
    this._dummy.position.set(0, 0, 0);
    this._dummy.rotation.set(0, 0, 0);
    this._dummy.scale.setScalar(1);
    this._dummy.updateMatrix();
    for (let i = 0; i < COUNT; i++) {
      this.lanternShadeIM.setMatrixAt(i, this._dummy.matrix);
      this.lanternCoreIM.setMatrixAt(i, this._dummy.matrix);
    }
    this.lanternShadeIM.instanceMatrix.needsUpdate = true;
    this.lanternCoreIM.instanceMatrix.needsUpdate = true;
    this.lanternGroup.add(this.lanternShadeIM, this.lanternCoreIM);
  }

  toggleSkyLanterns() {
    this.lanternsVisible = !this.lanternsVisible;
    if (this.lanternShadeIM) this.lanternShadeIM.visible = this.lanternsVisible;
    if (this.lanternCoreIM) this.lanternCoreIM.visible = this.lanternsVisible;
    return this.lanternsVisible;
  }

  // ============================================================================
  // 3B. 🔮 四座童话巨型泡泡机 + 380 颗七彩干涉流光大肥皂泡系统
  // ============================================================================
  _buildGiantBubbleMachines() {
    const placements = [
      // 主步道左右对称迎宾双巨型泡泡机（一进场景即可在画面左右直观看到并点击开启！）
      { x: -5.6, y: 0.45, z: 16.5, yaw: 0.52 },
      { x: 5.6, y: 0.45, z: 16.5, yaw: -0.52 },
      // 西南摩天轮星光大道与东南旋转木马花园巨型泡泡机
      { x: -40.0, y: 0.45, z: 24.0, yaw: 0.68 },
      { x: 39.0, y: 0.45, z: 22.5, yaw: -0.72 },
    ];

    const matRose = this._feltMat(0xd93b68, 0.84, 0.28);
    const matMint = this._feltMat(0x28a89e, 0.84, 0.26);
    const matCream = this._feltMat(0xf8f3e8, 0.90, 0.30);
    const matBrass = new THREE.MeshStandardMaterial({
      color: 0xf6c958,
      emissive: 0x6b440a,
      emissiveIntensity: 0.24,
      roughness: 0.19,
      metalness: 0.80,
      envMapIntensity: 1.48,
    });
    const matGlassTank = new THREE.MeshStandardMaterial({
      color: 0xeaffff,
      emissive: 0x3ad8f5,
      emissiveIntensity: 0.28,
      roughness: 0.06,
      metalness: 0.12,
      envMapIntensity: 1.55,
      transparent: true,
      opacity: 0.36,
      depthWrite: false,
    });
    const matSoapLiquid = new THREE.MeshStandardMaterial({
      color: 0x62f8ec,
      emissive: 0x26b8d8,
      emissiveIntensity: 0.46,
      roughness: 0.12,
      metalness: 0.08,
      envMapIntensity: 1.35,
      transparent: true,
      opacity: 0.74,
      depthWrite: false,
    });
    const matFilm = createIridescentBubbleMaterial(this.fxUniforms.uTime);
    const proxyGeo = new THREE.BoxGeometry(2.0, 3.3, 2.0);
    const proxyMat = new THREE.MeshBasicMaterial({ visible: false });

    for (let mi = 0; mi < placements.length; mi++) {
      const p = placements[mi];
      const root = new THREE.Group();
      root.name = `GiantBubbleMachine_${mi}`;
      root.position.set(p.x, p.y, p.z);
      root.rotation.y = p.yaw;
      this.scene.add(root);

      // 1) 圆润双层马卡龙羊毛毡底座 + 黄铜包边
      const base1 = new THREE.Mesh(new THREE.CylinderGeometry(0.92, 1.02, 0.30, 24), mi % 2 === 0 ? matRose : matMint);
      base1.position.y = 0.15;
      const base2 = new THREE.Mesh(new THREE.CylinderGeometry(0.74, 0.84, 0.28, 24), matCream);
      base2.position.y = 0.42;
      const trimRing = new THREE.Mesh(new THREE.TorusGeometry(0.86, 0.04, 10, 28), matBrass);
      trimRing.rotation.x = Math.PI / 2;
      trimRing.position.y = 0.30;
      root.add(base1, base2, trimRing);

      // 2) 透明水晶泡泡液储液仓 + 内部发光七彩泡泡液 + 复古黄铜立柱与压力表
      const tankGlass = new THREE.Mesh(new THREE.CylinderGeometry(0.58, 0.58, 0.92, 22), matGlassTank);
      tankGlass.position.y = 1.02;
      tankGlass.renderOrder = 3;
      const tankLiquid = new THREE.Mesh(new THREE.CylinderGeometry(0.51, 0.51, 0.64, 20), matSoapLiquid);
      tankLiquid.position.y = 0.90;
      const tankCapTop = new THREE.Mesh(new THREE.CylinderGeometry(0.62, 0.62, 0.12, 24), matBrass);
      tankCapTop.position.y = 1.52;
      root.add(tankGlass, tankLiquid, tankCapTop);

      for (let k = 0; k < 4; k++) {
        const ka = (k * Math.PI) / 2 + Math.PI / 4;
        const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.96, 8), matBrass);
        rod.position.set(Math.cos(ka) * 0.60, 1.02, Math.sin(ka) * 0.60);
        root.add(rod);
      }

      // 3) 巨型喇叭状黄铜吹风喷筒 (+Z 为喷射前方)
      const bodyPod = new THREE.Mesh(new THREE.SphereGeometry(0.52, 20, 16), mi % 2 === 0 ? matMint : matRose);
      bodyPod.scale.set(1.0, 0.92, 1.25);
      bodyPod.position.set(0, 2.02, -0.08);
      root.add(bodyPod);

      const horn = new THREE.Mesh(new THREE.ConeGeometry(0.62, 0.78, 24, 1, true), matBrass);
      horn.rotation.x = Math.PI / 2 - 0.16;
      horn.position.set(0, 2.08, 0.42);
      const hornRim = new THREE.Mesh(new THREE.TorusGeometry(0.62, 0.045, 10, 28), matBrass);
      hornRim.rotation.x = -0.16;
      hornRim.position.set(0, 2.14, 0.80);
      root.add(horn, hornRim);

      // 后置黄铜螺旋风扇叶轮（合并 4 片扇叶为单网格，4 台泡泡机立省 12 次 DrawCall！）
      const fanWheel = new THREE.Group();
      fanWheel.position.set(0, 2.02, -0.74);
      if (!this._mergedFanBladesGeo) {
        const bladeParts = [];
        for (let bi = 0; bi < 4; bi++) {
          const bg = new THREE.BoxGeometry(0.14, 0.68, 0.025).toNonIndexed();
          bg.deleteAttribute('uv');
          const m4 = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(0, 0.35, (bi * Math.PI) / 4));
          bg.applyMatrix4(m4);
          bladeParts.push(bg);
        }
        this._mergedFanBladesGeo = mergeGeometries(bladeParts, false);
      }
      fanWheel.add(new THREE.Mesh(this._mergedFanBladesGeo, matBrass));
      root.add(fanWheel);

      // 4) 直径 1.48 米旋转八环吹泡大风车（将 1+8+8=17 个黄铜辐条与圆环合并为 1 个 Mesh，8 片皂膜合并为 1 个 Mesh，4 台机器立省 92 次 DrawCall！）
      const wandWheel = new THREE.Group();
      wandWheel.position.set(0, 2.16, 0.88);
      wandWheel.rotation.x = -0.16;
      if (!this._mergedWandBrassGeo) {
        const prep = (g, pos, rotZ = 0) => {
          const c = g.index ? g.toNonIndexed() : g.clone();
          if (c.attributes.uv) c.deleteAttribute('uv');
          if (rotZ !== 0) c.rotateZ(rotZ);
          if (pos) c.translate(pos.x, pos.y, pos.z);
          return c;
        };
        const brassParts = [prep(new THREE.SphereGeometry(0.11, 12, 10), null)];
        const filmParts = [];
        for (let wi = 0; wi < 8; wi++) {
          const wa = (wi / 8) * Math.PI * 2;
          brassParts.push(
            prep(
              new THREE.CylinderGeometry(0.016, 0.016, 0.52, 6),
              new THREE.Vector3(Math.cos(wa) * 0.28, Math.sin(wa) * 0.28, 0),
              wa - Math.PI / 2
            ),
            prep(
              new THREE.TorusGeometry(0.20, 0.022, 8, 20),
              new THREE.Vector3(Math.cos(wa) * 0.56, Math.sin(wa) * 0.56, 0)
            )
          );
          const fg = new THREE.CircleGeometry(0.19, 16).toNonIndexed();
          fg.translate(Math.cos(wa) * 0.56, Math.sin(wa) * 0.56, 0);
          filmParts.push(fg);
        }
        this._mergedWandBrassGeo = mergeGeometries(brassParts, false);
        this._mergedWandFilmGeo = mergeGeometries(filmParts, false);
      }
      wandWheel.add(
        new THREE.Mesh(this._mergedWandBrassGeo, matBrass),
        new THREE.Mesh(this._mergedWandFilmGeo, matFilm)
      );
      root.add(wandWheel);

      // 5) 顶部状态星灯圆球 + 泡泡发射锚点 + 轻量点击包围盒
      const beaconMat = new THREE.MeshStandardMaterial({
        color: 0xaef6ff,
        emissive: 0x38d8ff,
        emissiveIntensity: 0.65,
        roughness: 0.2,
      });
      const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.15, 14, 10), beaconMat);
      beacon.position.set(0, 2.74, -0.05);
      root.add(beacon);

      const nozzle = new THREE.Object3D();
      nozzle.position.set(0, 2.38, 1.02);
      root.add(nozzle);
      this.bubbleNozzles.push({ nozzle, yaw: p.yaw });

      wandWheel.traverse((o) => {
        if (o.isMesh) o.userData.noDynShadow = true;
      });
      fanWheel.traverse((o) => {
        if (o.isMesh) o.userData.noDynShadow = true;
      });
      root.traverse((o) => {
        if (o.isMesh && o !== tankGlass) {
          o.castShadow = !o.userData.noDynShadow;
          o.receiveShadow = true;
        }
      });

      const hitProxy = new THREE.Mesh(proxyGeo, proxyMat);
      hitProxy.position.set(0, 1.6, 0.1);
      root.add(hitProxy);
      if (this.rideHitMap) {
        this.rideHitMap.set(hitProxy, 'bubble_machine');
      }

      this.bubbleMachines.push({ root, wandWheel, fanWheel, beaconMat, x: p.x, z: p.z });
    }

    // 6) 单批次七彩流光肥皂泡 InstancedMesh（16×12 丝滑球面 + 活跃实例紧致打包绘制，消除死实例空转与近距过绘掉帧！）
    const bubGeo = new THREE.SphereGeometry(1.0, 16, 12);
    const seeds = new Float32Array(BUBBLE_MAX_COUNT);
    for (let i = 0; i < BUBBLE_MAX_COUNT; i++) seeds[i] = (i * 0.6180339887) % 1.0;
    this.bubbleSeedAttr = new THREE.InstancedBufferAttribute(seeds, 1);
    bubGeo.setAttribute('aSeed', this.bubbleSeedAttr);

    const bubMat = createIridescentBubbleMaterial(this.fxUniforms.uTime);
    this.bubbleIM = new THREE.InstancedMesh(bubGeo, bubMat, BUBBLE_MAX_COUNT);
    this.bubbleIM.frustumCulled = false;
    this.bubbleIM.renderOrder = 6;
    this.bubbleIM.count = 0;
    this.scene.add(this.bubbleIM);

    for (let i = 0; i < BUBBLE_MAX_COUNT; i++) {
      this.bubblePool.push({
        life: 0,
        maxLife: 8.0,
        x: 0,
        y: -999,
        z: 0,
        vx: 0,
        vy: 0,
        vz: 0,
        radius: 0.35,
        seed: (i * 0.6180339887) % 1.0,
        phase: Math.random() * Math.PI * 2,
      });
      this._dummy.position.set(0, -999, 0);
      this._dummy.scale.setScalar(0.0001);
      this._dummy.updateMatrix();
      this.bubbleIM.setMatrixAt(i, this._dummy.matrix);
    }
    this.bubbleIM.instanceMatrix.needsUpdate = true;
  }

  _spawnBubbleFromMachine(machineIdx, initialSpread = 0) {
    const nz = this.bubbleNozzles[machineIdx % this.bubbleNozzles.length];
    if (!nz) return;
    nz.nozzle.getWorldPosition(this._v2);

    const b = this.bubblePool[this.bubbleCursor];
    this.bubbleCursor = (this.bubbleCursor + 1) % BUBBLE_MAX_COUNT;
    if (b.life <= 0) this.bubbleActiveCount++;
    this.bubbleDirty = true;

    const fwdX = Math.sin(nz.yaw);
    const fwdZ = Math.cos(nz.yaw);
    const sideX = fwdZ;
    const sideZ = -fwdX;

    // 混合超梦幻巨型大泡泡 (半径 0.40~0.62m) 与灵动中小泡泡群
    const roll = Math.random();
    if (roll < 0.24) {
      b.radius = 0.40 + Math.random() * 0.22;
      b.maxLife = 9.0 + Math.random() * 4.0;
    } else if (roll < 0.68) {
      b.radius = 0.21 + Math.random() * 0.17;
      b.maxLife = 7.2 + Math.random() * 3.2;
    } else {
      b.radius = 0.10 + Math.random() * 0.10;
      b.maxLife = 5.2 + Math.random() * 2.4;
    }
    b.life = b.maxLife;

    const speed = (2.2 + Math.random() * 2.7) * (0.72 / (0.35 + b.radius));
    const spread = (Math.random() - 0.5) * 1.55;
    b.vx = fwdX * speed + sideX * spread;
    b.vz = fwdZ * speed + sideZ * spread;
    b.vy = 0.92 + Math.random() * 1.45;

    const adv = initialSpread * (0.45 + Math.random() * 2.6);
    b.x = this._v2.x + b.vx * adv + (Math.random() - 0.5) * 0.35;
    b.y = this._v2.y + b.vy * adv * 0.72 + initialSpread * 0.35 + (Math.random() - 0.5) * 0.25;
    b.z = this._v2.z + b.vz * adv + (Math.random() - 0.5) * 0.35;
    b.phase = Math.random() * Math.PI * 2;
  }

  setBubblesActive(on) {
    this.bubblesActive = Boolean(on);
    for (const m of this.bubbleMachines) {
      m.beaconMat.emissive.setHex(this.bubblesActive ? 0xff4ad8 : 0x38d8ff);
      m.beaconMat.emissiveIntensity = this.bubblesActive ? 2.1 : 0.65;
      if (m.root) {
        m.root.userData.popJuiceT = 0.001;
      }
    }
    if (this.bubblesActive) {
      // 开启瞬间均匀扇形错位喷出 24 颗七彩大泡泡（每台 6 颗向高空错开，既第 1 帧梦幻盈满视野，又彻底根除贴脸 14 层透明叠绘掉帧！）
      for (let k = 0; k < 24; k++) {
        this._spawnBubbleFromMachine(k % this.bubbleMachines.length, 1.45);
      }
    }
    return this.bubblesActive;
  }

  toggleBubbles() {
    return this.setBubblesActive(!this.bubblesActive);
  }

  popBubblesNear(worldPos, hitRadius = 0.75, outHitPos = null) {
    if (this.bubbleActiveCount <= 0) return 0;
    let popped = 0;
    for (let i = 0; i < BUBBLE_MAX_COUNT; i++) {
      const b = this.bubblePool[i];
      if (b.life <= 0.08) continue;
      const dx = b.x - worldPos.x;
      const dy = b.y - worldPos.y;
      const dz = b.z - worldPos.z;
      const rSum = b.radius + hitRadius;
      if (dx * dx + dy * dy + dz * dz <= rSum * rSum) {
        if (outHitPos && popped === 0) {
          outHitPos.set(b.x, b.y, b.z);
        }
        b.life = 0.001;
        this.bubbleDirty = true;
        popped++;
      }
    }
    return popped;
  }

  popBubbleAlongRay(rayOrigin, rayDir, outHitPos = null) {
    if (this.bubbleActiveCount <= 0) return 0;
    let bestIdx = -1;
    let bestT = 42.0;
    for (let i = 0; i < BUBBLE_MAX_COUNT; i++) {
      const b = this.bubblePool[i];
      if (b.life <= 0.1) continue;
      const ox = b.x - rayOrigin.x;
      const oy = b.y - rayOrigin.y;
      const oz = b.z - rayOrigin.z;
      const tProj = ox * rayDir.x + oy * rayDir.y + oz * rayDir.z;
      if (tProj < 0.4 || tProj >= bestT) continue;
      const px = ox - rayDir.x * tProj;
      const py = oy - rayDir.y * tProj;
      const pz = oz - rayDir.z * tProj;
      const hitR = b.radius * 1.38 + 0.14;
      if (px * px + py * py + pz * pz <= hitR * hitR) {
        bestT = tProj;
        bestIdx = i;
      }
    }
    if (bestIdx < 0) return 0;
    const hitB = this.bubblePool[bestIdx];
    if (outHitPos) outHitPos.set(hitB.x, hitB.y, hitB.z);
    // 戳破主泡泡的同时顺带引爆紧挨着的簇拥小泡泡，手感超爽快！
    const extra = this.popBubblesNear(new THREE.Vector3(hitB.x, hitB.y, hitB.z), hitB.radius * 0.65, null);
    return Math.max(1, extra);
  }

  // ============================================================================
  // 4. ❄️ 西北 38m 镜面极光大冰湖水下北极光波纹（圣树本体与顶星光晕由 tree_magic.js 精雕松针圣树统一承载）
  // ============================================================================
  _buildTreeSpiralMagicAndIceAurora() {
    this.starHaloGroup = null;

    // 西北 38m 直径镜面极光大冰湖 (-56.0, -28.0) 冰面下流动北极光波纹光环
    const iceDiscGeo = new THREE.CircleGeometry(17.8, 56);
    iceDiscGeo.rotateX(-Math.PI / 2);
    const iceAuroraMat = new THREE.ShaderMaterial({
      uniforms: { uTime: this.fxUniforms.uTime },
      vertexShader: /* glsl */ `
        varying vec2 vUv;
        void main() { vUv = uv - 0.5; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }
      `,
      fragmentShader: /* glsl */ `
        uniform float uTime;
        varying vec2 vUv;
        void main() {
          float r = length(vUv) * 2.0;
          if (r > 1.0 || r < 0.16) discard;
          float a = atan(vUv.y, vUv.x);
          float ripple = sin(r * 16.0 - uTime * 1.9 + sin(a * 5.0 + uTime) * 1.6) * 0.5 + 0.5;
          vec3 col = mix(vec3(0.10, 0.92, 0.84), vec3(0.58, 0.36, 0.98), r);
          float alpha = (1.0 - r) * (0.12 + 0.18 * ripple * ripple);
          gl_FragColor = vec4(col, alpha);
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const iceAuroraMesh = new THREE.Mesh(iceDiscGeo, iceAuroraMat);
    iceAuroraMesh.position.set(-56.0, 0.13, -28.0);
    this.scene.add(iceAuroraMesh);
    this.iceAuroraMesh = iceAuroraMesh;
  }

  // ============================================================================
  // 4A. 🧶 22米圣树下北欧费尔岛针织圆毯 + 全广场星钻微闪雪粒（温暖治愈童话质感！）
  // ============================================================================
  _buildNordicTreeRugAndSnowGlitter() {
    const S = 1024;
    const cv = document.createElement('canvas');
    cv.width = S;
    cv.height = S;
    const x = cv.getContext('2d');
    const C = S / 2;
    const RR = S / 2 - 6;

    let seed = 882026;
    const r = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    const ring = (r0, r1, fill) => {
      x.beginPath();
      if (r0 <= 0) {
        x.arc(C, C, RR * r1, 0, Math.PI * 2);
        x.fillStyle = fill;
        x.fill();
        return;
      }
      x.arc(C, C, RR * ((r0 + r1) * 0.5), 0, Math.PI * 2);
      x.lineWidth = RR * (r1 - r0);
      x.strokeStyle = fill;
      x.stroke();
    };
    const drawFlake = (cx, cy, rad, lw) => {
      x.save();
      x.translate(cx, cy);
      x.lineWidth = lw;
      x.lineCap = 'round';
      for (let i = 0; i < 6; i++) {
        x.rotate(Math.PI / 3);
        x.beginPath();
        x.moveTo(0, 0);
        x.lineTo(0, -rad);
        x.moveTo(0, -rad * 0.55);
        x.lineTo(-rad * 0.24, -rad * 0.76);
        x.moveTo(0, -rad * 0.55);
        x.lineTo(rad * 0.24, -rad * 0.76);
        x.stroke();
      }
      x.restore();
    };

    const RED = '#941a22';
    const RED2 = '#741118';
    const GRN = '#1b4a33';
    const GOLD = '#dab052';
    const CRM = '#f2e7d2';

    // 外圈奶油毛线流苏穗
    for (let i = 0; i < 560; i++) {
      const a = (i / 560) * Math.PI * 2;
      x.strokeStyle = i % 2 ? '#eadcc2' : '#d6c5a4';
      x.lineWidth = 3.2;
      x.beginPath();
      x.moveTo(C + Math.cos(a) * RR * 0.952, C + Math.sin(a) * RR * 0.952);
      x.lineTo(C + Math.cos(a) * RR * (0.996 - r() * 0.016), C + Math.sin(a) * RR * (0.996 - r() * 0.016));
      x.stroke();
    }

    ring(0, 0.958, RED);
    ring(0.86, 0.958, GRN);
    ring(0.952, 0.958, GOLD);
    ring(0.858, 0.865, GOLD);

    // 森林绿外环上的鎏金菱形花纹
    for (let i = 0; i < 64; i++) {
      const a = (i / 64) * Math.PI * 2;
      const rm = RR * 0.909;
      x.save();
      x.translate(C + Math.cos(a) * rm, C + Math.sin(a) * rm);
      x.rotate(a);
      x.fillStyle = GOLD;
      x.beginPath();
      x.moveTo(-14, 0);
      x.lineTo(0, -9);
      x.lineTo(14, 0);
      x.lineTo(0, 9);
      x.fill();
      x.fillStyle = RED;
      x.beginPath();
      x.moveTo(-5.5, 0);
      x.lineTo(0, -3.5);
      x.lineTo(5.5, 0);
      x.lineTo(0, 3.5);
      x.fill();
      x.restore();
    }

    // 奶油白北欧六角雪花圈
    x.strokeStyle = CRM;
    for (let i = 0; i < 18; i++) {
      const a = (i / 18) * Math.PI * 2;
      const rm = RR * 0.765;
      drawFlake(C + Math.cos(a) * rm, C + Math.sin(a) * rm, 23, 3.2);
      const a2 = ((i + 0.5) / 18) * Math.PI * 2;
      x.fillStyle = GOLD;
      x.beginPath();
      x.arc(C + Math.cos(a2) * rm, C + Math.sin(a2) * rm, 4.5, 0, Math.PI * 2);
      x.fill();
    }

    // 费尔岛红绿几何锯齿锦带
    ring(0.60, 0.672, CRM);
    ring(0.668, 0.674, GOLD);
    ring(0.596, 0.602, GOLD);
    for (let i = 0; i < 88; i++) {
      const a0 = (i / 88) * Math.PI * 2;
      const a1 = ((i + 1) / 88) * Math.PI * 2;
      const am = (a0 + a1) * 0.5;
      x.fillStyle = i % 2 ? RED : GRN;
      x.beginPath();
      x.moveTo(C + Math.cos(a0) * RR * 0.608, C + Math.sin(a0) * RR * 0.608);
      x.lineTo(C + Math.cos(am) * RR * 0.662, C + Math.sin(am) * RR * 0.662);
      x.lineTo(C + Math.cos(a1) * RR * 0.608, C + Math.sin(a1) * RR * 0.608);
      x.fill();
    }

    ring(0, 0.596, RED2);
    // 羊毛针织细密肌理噪点
    for (let i = 0; i < 14000; i++) {
      const px = r() * S;
      const py = r() * S;
      if (Math.hypot(px - C, py - C) > RR * 0.955) continue;
      x.fillStyle = r() < 0.5 ? `rgba(255,248,235,${0.03 + r() * 0.04})` : `rgba(18,8,6,${0.04 + r() * 0.05})`;
      x.fillRect(px, py, 1.8 + r() * 2.2, 1.4);
    }

    const rugTex = new THREE.CanvasTexture(cv);
    rugTex.colorSpace = THREE.SRGBColorSpace;
    rugTex.anisotropy = 8;
    const rugGeo = new THREE.CircleGeometry(9.85, 96);
    rugGeo.rotateX(-Math.PI / 2);
    const rugMat = new THREE.MeshStandardMaterial({
      map: rugTex,
      color: 0xefe5d8,
      roughness: 0.90,
      metalness: 0.0,
      envMapIntensity: 0.28,
      alphaTest: 0.24,
      alphaToCoverage: true,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2,
      normalMap: this.pbr ? this.pbr.feltNormalMap : null,
      normalScale: new THREE.Vector2(0.30, 0.30),
    });
    const rugMesh = new THREE.Mesh(rugGeo, rugMat);
    rugMesh.name = 'GrandTree_NordicKnittedRug';
    rugMesh.position.set(0, 0.482, 0);
    rugMesh.receiveShadow = true;
    this.scene.add(rugMesh);
    this.treeRugMesh = rugMesh;

    // 迎宾雪原微闪星钻雪晶点（月光与暖灯照射下雪面细碎晶莹闪烁，大幅提升雪地高级层次感！）
    const GLITTER_N = 680;
    const gPos = new Float32Array(GLITTER_N * 3);
    const gPhase = new Float32Array(GLITTER_N);
    const gSize = new Float32Array(GLITTER_N);
    for (let i = 0; i < GLITTER_N; i++) {
      const rad = 8.9 + Math.pow(r(), 0.78) * 34.0;
      const ang = r() * Math.PI * 2;
      gPos[i * 3] = Math.cos(ang) * rad;
      gPos[i * 3 + 1] = 0.485;
      gPos[i * 3 + 2] = Math.sin(ang) * rad;
      gPhase[i] = r() * Math.PI * 2;
      gSize[i] = 0.045 + r() * 0.075;
    }
    const glitGeo = new THREE.BufferGeometry();
    glitGeo.setAttribute('position', new THREE.BufferAttribute(gPos, 3));
    glitGeo.setAttribute('aPhase', new THREE.BufferAttribute(gPhase, 1));
    glitGeo.setAttribute('aSize', new THREE.BufferAttribute(gSize, 1));
    const glitMat = new THREE.ShaderMaterial({
      uniforms: { uTime: this.fxUniforms.uTime },
      vertexShader: /* glsl */ `
        attribute float aPhase;
        attribute float aSize;
        uniform float uTime;
        varying float vTwinkle;
        void main() {
          float s01 = clamp(0.5 + 0.5 * sin(uTime * (2.2 + fract(aPhase) * 2.8) + aPhase * 11.0), 0.0, 1.0);
          float tw = s01 * s01 * s01 * s01;
          vTwinkle = tw;
          vec4 mv = modelViewMatrix * vec4(position, 1.0);
          if (-mv.z <= 0.5) {
            gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
            gl_PointSize = 0.0;
            return;
          }
          gl_Position = projectionMatrix * mv;
          gl_PointSize = clamp(aSize * 540.0 * (0.55 + 0.75 * tw) / (-mv.z), 0.0, 14.0);
        }
      `,
      fragmentShader: /* glsl */ `
        varying float vTwinkle;
        void main() {
          float d = length(gl_PointCoord - 0.5);
          if (d > 0.5) discard;
          float core = smoothstep(0.48, 0.0, d);
          vec3 col = mix(vec3(0.82, 0.92, 1.0), vec3(1.0, 0.94, 0.78), vTwinkle);
          gl_FragColor = vec4(col * (0.85 + vTwinkle * 1.45), core * core * (0.25 + 0.75 * vTwinkle));
        }
      `,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const glitterPts = new THREE.Points(glitGeo, glitMat);
    glitterPts.frustumCulled = false;
    this.scene.add(glitterPts);
    this.snowGlitterPts = glitterPts;
  }

  // ============================================================================
  // 4B. 🍬 五大主题区发光拐杖糖传送路牌 (点击即刻闪现抵达各大景区！)
  // ============================================================================
  _makeSignpostLabelTexture(titleText, subText, accentHex = '#ffd66b') {
    const cv = document.createElement('canvas');
    cv.width = 512;
    cv.height = 192;
    const ctx = cv.getContext('2d');

    const grad = ctx.createLinearGradient(0, 0, 512, 192);
    grad.addColorStop(0, '#13243d');
    grad.addColorStop(1, '#1e1638');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.roundRect(8, 8, 496, 176, 26);
    ctx.fill();

    ctx.lineWidth = 6;
    ctx.strokeStyle = accentHex;
    ctx.stroke();

    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 42px "Microsoft YaHei", "PingFang SC", sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(titleText, 256, 76);

    ctx.fillStyle = accentHex;
    ctx.font = 'bold 26px "Microsoft YaHei", "PingFang SC", sans-serif';
    ctx.fillText(subText, 256, 134);

    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 8;
    return tex;
  }

  _buildTeleportSignposts() {
    const signConfigs = [
      {
        hitId: 'teleport_coaster',
        x: 2.8,
        z: 19.8,
        yaw: Math.PI,
        title: '🎢 极光巨龙过山车',
        sub: '点击闪现 · 53m深渊回环',
        accent: '#ff6b6b',
      },
      {
        hitId: 'teleport_ferris',
        x: -14.2,
        z: 10.6,
        yaw: 2.22,
        title: '🎡 奶龙全息摩天轮',
        sub: '点击闪现 · 西南观景湾',
        accent: '#64f5e8',
      },
      {
        hitId: 'teleport_carousel',
        x: 14.2,
        z: 10.6,
        yaw: -2.22,
        title: '🎠 皇家巴洛克木马',
        sub: '点击闪现 · 东南树篱苑',
        accent: '#ffd66b',
      },
      {
        hitId: 'teleport_lake',
        x: -13.6,
        z: -8.6,
        yaw: 0.78,
        title: '⛸️ 38米镜面大冰湖',
        sub: '点击闪现 · 湖心星晶岛',
        accent: '#70e4ff',
      },
      {
        hitId: 'teleport_village',
        x: 13.6,
        z: -8.6,
        yaw: -0.78,
        title: '🏡 北欧篝火圣诞市集',
        sub: '点击闪现 · 热可可木亭',
        accent: '#ffaa5c',
      },
    ];

    const poleRedMat = new THREE.MeshStandardMaterial({
      color: 0xe31c34,
      emissive: 0x3d050c,
      emissiveIntensity: 0.20,
      roughness: 0.15,
      metalness: 0.08,
      envMapIntensity: 1.48,
    });
    const poleWhiteMat = new THREE.MeshStandardMaterial({
      color: 0xf8fbff,
      emissive: 0x18263d,
      emissiveIntensity: 0.14,
      roughness: 0.16,
      metalness: 0.06,
      envMapIntensity: 1.42,
    });
    const frameWoodMat = new THREE.MeshStandardMaterial({
      color: 0x61381e,
      emissive: 0x1e0c03,
      emissiveIntensity: 0.12,
      roughness: 0.56,
      envMapIntensity: 0.88,
      normalMap: this.pbrTextures ? this.pbrTextures.woodNormalMap : null,
    });
    const signSnowMat = new THREE.MeshStandardMaterial({
      color: 0xe2eeff,
      emissive: 0x1a2d4c,
      emissiveIntensity: 0.14,
      roughness: 0.72,
      envMapIntensity: 0.72,
      normalMap: this.pbrTextures ? this.pbrTextures.snowNormalMap : null,
    });
    const finialGoldMat = new THREE.MeshStandardMaterial({
      color: 0xffd65c,
      emissive: 0xffa228,
      emissiveIntensity: 0.78,
      roughness: 0.16,
      metalness: 0.86,
      envMapIntensity: 1.56,
    });
    const proxyGeo = new THREE.BoxGeometry(2.4, 3.6, 1.3);
    const proxyMat = new THREE.MeshBasicMaterial({ visible: false });

    const redSegParts = [];
    const whiteSegParts = [];
    for (let seg = 0; seg < 7; seg++) {
      const sg = new THREE.CylinderGeometry(0.088, 0.088, 0.36, 16).toNonIndexed();
      sg.deleteAttribute('uv');
      sg.translate(0, 0.18 + seg * 0.36, 0);
      if (seg % 2 === 0) redSegParts.push(sg);
      else whiteSegParts.push(sg);
    }
    const mergedPoleRedGeo = mergeGeometries(redSegParts, false);
    const mergedPoleWhiteGeo = mergeGeometries(whiteSegParts, false);
    const finialGeo = new THREE.SphereGeometry(0.165, 16, 12);
    const boardBackGeo = new THREE.BoxGeometry(1.78, 0.70, 0.11);
    const boardSnowGeo = new THREE.BoxGeometry(1.84, 0.06, 0.15);
    const faceGeo = new THREE.PlaneGeometry(1.68, 0.62);

    this.teleportSigns = [];
    for (const cfg of signConfigs) {
      const grp = new THREE.Group();
      grp.position.set(cfg.x, 0.45, cfg.z);
      grp.rotation.y = cfg.yaw;
      this.scene.add(grp);

      // 糖釉亮面红白拐杖糖分段立柱
      grp.add(
        new THREE.Mesh(mergedPoleRedGeo, poleRedMat),
        new THREE.Mesh(mergedPoleWhiteGeo, poleWhiteMat)
      );
      const finial = new THREE.Mesh(finialGeo, finialGoldMat);
      finial.position.y = 3.38;
      grp.add(finial);

      // 双面发光指示原木牌 + 牌顶圆润积雪帽
      const boardBack = new THREE.Mesh(boardBackGeo, frameWoodMat);
      boardBack.position.set(0, 2.86, 0);
      const boardSnow = new THREE.Mesh(boardSnowGeo, signSnowMat);
      boardSnow.position.set(0, 3.23, 0);
      grp.add(boardBack, boardSnow);

      const labelTex = this._makeSignpostLabelTexture(cfg.title, cfg.sub, cfg.accent);
      const faceMat = new THREE.MeshBasicMaterial({ map: labelTex });
      const faceFront = new THREE.Mesh(faceGeo, faceMat);
      faceFront.position.set(0, 2.86, 0.056);
      const faceRear = new THREE.Mesh(faceGeo, faceMat);
      faceRear.position.set(0, 2.86, -0.056);
      faceRear.rotation.y = Math.PI;
      grp.add(faceFront, faceRear);

      const hitProxy = new THREE.Mesh(proxyGeo, proxyMat);
      hitProxy.position.set(0, 1.95, 0);
      grp.add(hitProxy);
      if (this.rideHitMap) {
        this.rideHitMap.set(hitProxy, cfg.hitId);
      }
      this.teleportSigns.push({ grp, finial });
    }
  }

  // ============================================================================
  // 5. 👣 真实踏雪脚印环形缓冲池
  // ============================================================================
  _buildSnowFootprints() {
    const fpGeo = new THREE.CircleGeometry(0.11, 12);
    fpGeo.rotateX(-Math.PI / 2);
    fpGeo.scale(0.82, 1.0, 1.35);
    const fpMat = new THREE.MeshBasicMaterial({
      color: 0x3b5070,
      transparent: true,
      opacity: 0.32,
      depthWrite: false,
    });
    this.footprintIM = new THREE.InstancedMesh(fpGeo, fpMat, this.footprintCount);
    this.footprintIM.frustumCulled = false;
    this.footprintIM.count = 0;
    this.scene.add(this.footprintIM);

    for (let i = 0; i < this.footprintCount; i++) {
      this.footprints.push({ active: false, age: 0, maxAge: 9.0, x: 0, y: -999, z: 0, yaw: 0 });
      this._dummy.position.set(0, -999, 0);
      this._dummy.scale.setScalar(0.001);
      this._dummy.updateMatrix();
      this.footprintIM.setMatrixAt(i, this._dummy.matrix);
    }
  }

  puffTrainWhistleSteam(outChimneyPos = null) {
    if (!this.smokeOriginObj) return false;
    this.smokeOriginObj.getWorldPosition(this._v1);
    if (outChimneyPos) outChimneyPos.copy(this._v1);
    const outLen = Math.max(0.1, Math.hypot(this._v1.x, this._v1.z));
    for (let k = 0; k < 10; k++) {
      const p = this.steamPuffs[this.steamCursor];
      this.steamCursor = (this.steamCursor + 1) % this.steamPuffs.length;
      p.life = p.maxLife;
      p.x = this._v1.x + (Math.random() - 0.5) * 0.16;
      p.y = this._v1.y + 0.06 + k * 0.04;
      p.z = this._v1.z + (Math.random() - 0.5) * 0.16;
      p.vx = (this._v1.x / outLen) * 0.55 + (Math.random() - 0.5) * 0.72;
      p.vy = 2.15 + Math.random() * 1.15;
      p.vz = (this._v1.z / outLen) * 0.55 + (Math.random() - 0.5) * 0.72;
    }
    return true;
  }

  recordPlayerStep(playerPos, playerYaw, onGround, onIce) {
    if (!onGround || onIce) return;
    const d = Math.hypot(playerPos.x - this.lastFootPos.x, playerPos.z - this.lastFootPos.z);
    if (d < 0.62) return;
    this.lastFootPos.copy(playerPos);

    const idx = this.footprintCursor;
    this.footprintCursor = (this.footprintCursor + 1) % this.footprintCount;
    this.footprintSide *= -1;
    const fp = this.footprints[idx];
    fp.active = true;
    fp.age = 0;
    const sideOff = this.footprintSide * 0.14;
    fp.x = playerPos.x + Math.cos(playerYaw) * sideOff;
    fp.z = playerPos.z - Math.sin(playerYaw) * sideOff;
    fp.y = playerPos.y + 0.02;
    fp.yaw = playerYaw;
  }

  // ============================================================================
  // 主循环每帧驱动
  // ============================================================================
  update(dt, elapsed, playerPos, playerYaw, onGround, onIce) {
    if (!this._ready) return;
    this.fxUniforms.uTime.value = elapsed;

    // 1) 更新环树蒸汽小火车运转 + 乘骑迎宾点位置 + 车轮转动 + 羊羔绒蒸汽云团
    this.trainAngle = (this.trainAngle + this.trainSpeed * dt) % (Math.PI * 2);
    const R = this.trainRadius;

    for (let k = 0; k < this.trainCars.length; k++) {
      const car = this.trainCars[k];
      const ang = this.trainAngle - car.arcOffset / R;
      const cx = Math.cos(ang) * R;
      const cz = Math.sin(ang) * R;
      const lookAng = ang + 0.04;
      car.obj.position.set(cx, this.trainBaseY, cz);
      car.obj.lookAt(Math.cos(lookAng) * R, this.trainBaseY, Math.sin(lookAng) * R);
      car.obj.updateMatrixWorld(true);
      if (k === 1) {
        this.trainEntry.set(cx, this.trainBaseY, cz);
      }
    }

    for (const w of this.trainWheels) {
      w.rotation.x += dt * 7.5;
    }

    // 喷出蓬松白色蒸汽棉团
    this.steamTimer -= dt;
    if (this.steamTimer <= 0 && this.smokeOriginObj) {
      this.steamTimer = 0.085;
      this.smokeOriginObj.getWorldPosition(this._v1);
      const p = this.steamPuffs[this.steamCursor];
      this.steamCursor = (this.steamCursor + 1) % this.steamPuffs.length;
      const outLen = Math.max(0.1, Math.hypot(this._v1.x, this._v1.z));
      p.life = p.maxLife;
      p.x = this._v1.x + (Math.random() - 0.5) * 0.05;
      p.y = this._v1.y + 0.06;
      p.z = this._v1.z + (Math.random() - 0.5) * 0.05;
      p.vx = (this._v1.x / outLen) * 0.42 + (Math.random() - 0.5) * 0.28;
      p.vy = 1.55 + Math.random() * 0.52;
      p.vz = (this._v1.z / outLen) * 0.42 + (Math.random() - 0.5) * 0.28;
    }

    let aliveSteam = 0;
    for (let i = 0; i < this.steamPuffs.length; i++) {
      const p = this.steamPuffs[i];
      if (p.life > 0) {
        p.life -= dt;
        if (p.life <= 0) continue;
        p.x += p.vx * dt;
        p.y += p.vy * dt;
        p.z += p.vz * dt;
        p.vy *= 0.985;
        const prog = 1.0 - Math.max(0, p.life / p.maxLife);
        const sc = (0.55 + prog * 1.65) * Math.sin(Math.min(1, (1 - prog) * 2.2) * Math.PI * 0.5);
        this._dummy.position.set(p.x, p.y, p.z);
        this._dummy.rotation.set(0, 0, 0);
        this._dummy.scale.setScalar(Math.max(0.001, sc));
        this._dummy.updateMatrix();
        this.steamIM.setMatrixAt(aliveSteam, this._dummy.matrix);
        aliveSteam++;
      }
    }
    this.steamIM.count = aliveSteam;
    if (aliveSteam > 0) {
      this.steamIM.instanceMatrix.needsUpdate = true;
    }

    // 2) 72 盏浮空许愿星灯已 100% 移交 GPU 顶点着色器驱动（0 CPU 矩阵循环与上传！）

    // 3) 树顶北极星双光冕自转
    if (this.starHaloGroup) {
      this.starHaloGroup.rotation.y = elapsed * 0.55;
      this.starHaloGroup.rotation.z = Math.sin(elapsed * 0.8) * 0.12;
    }

    // 3B) 巨型泡泡机风车旋转、Game Feel Q弹挤压回弹与七彩肥皂泡飘浮动力学
    for (let mi = 0; mi < this.bubbleMachines.length; mi++) {
      const bm = this.bubbleMachines[mi];
      const spinRate = this.bubblesActive ? 2.8 : 0.32;
      bm.wandWheel.rotation.z -= dt * spinRate;
      bm.fanWheel.rotation.z += dt * (this.bubblesActive ? 11.5 : 0.8);
      if (bm.root && bm.root.userData.popJuiceT > 0) {
        let jt = bm.root.userData.popJuiceT + dt * 4.4;
        if (jt >= 1.0) {
          bm.root.userData.popJuiceT = 0;
          bm.root.scale.setScalar(1.0);
        } else {
          bm.root.userData.popJuiceT = jt;
          const c1 = 1.70158;
          const m1 = jt - 1.0;
          const easeBack = 1.0 + (c1 + 1.0) * m1 * m1 * m1 + c1 * m1 * m1;
          const sxz = THREE.MathUtils.lerp(1.22, 1.0, easeBack);
          const sy = THREE.MathUtils.lerp(0.76, 1.0, easeBack);
          bm.root.scale.set(sxz, sy, sxz);
        }
      }
    }

    if (this.bubblesActive) {
      this.bubbleSpawnAcc += dt * 24.0;
      while (this.bubbleSpawnAcc >= 1.0) {
        this.bubbleSpawnAcc -= 1.0;
        const mIdx = (Math.random() * this.bubbleMachines.length) | 0;
        this._spawnBubbleFromMachine(mIdx, 0);
      }
    }

    if (this.bubbleActiveCount > 0 || this.bubbleDirty) {
      let aliveBubbles = 0;
      const airDrag = Math.pow(0.56, dt);
      const seedArr = this.bubbleSeedAttr ? this.bubbleSeedAttr.array : null;
      for (let i = 0; i < BUBBLE_MAX_COUNT; i++) {
        const b = this.bubblePool[i];
        if (b.life <= 0) continue;
        b.life -= dt;
        if (b.life <= 0) continue;

        b.vx *= airDrag;
        b.vz *= airDrag;
        // 轻盈热气流浮力与微风摇曳游走
        const targetVy = 0.68 + 0.25 * Math.sin(elapsed * 1.6 + b.phase);
        b.vy += (targetVy - b.vy) * Math.min(1.0, dt * 2.4);
        b.x += (b.vx + Math.sin(elapsed * 1.4 + b.phase) * 0.58) * dt;
        b.y += b.vy * dt;
        b.z += (b.vz + Math.cos(elapsed * 1.2 + b.phase * 1.3) * 0.58) * dt;

        const ageRatio = 1.0 - b.life / b.maxLife;
        const grow = Math.min(1.0, ageRatio * 7.5);
        const popScale = b.life < 0.22 ? (b.life / 0.22) * 1.18 : 1.0;
        const sc = Math.max(0.0001, b.radius * grow * popScale);

        this._dummy.position.set(b.x, b.y, b.z);
        this._dummy.rotation.set(0, 0, 0);
        this._dummy.scale.setScalar(sc);
        this._dummy.updateMatrix();
        this.bubbleIM.setMatrixAt(aliveBubbles, this._dummy.matrix);
        if (seedArr) seedArr[aliveBubbles] = b.seed;
        aliveBubbles++;
      }
      this.bubbleActiveCount = aliveBubbles;
      this.bubbleIM.count = aliveBubbles;
      if (aliveBubbles > 0) {
        this.bubbleIM.instanceMatrix.needsUpdate = true;
        if (this.bubbleSeedAttr) this.bubbleSeedAttr.needsUpdate = true;
      }
      this.bubbleDirty = false;
    }

    // 4) 踏雪脚印记录与紧致打包渐隐（静止未踏雪时 count=0 零 GPU 顶点开销）
    if (playerPos) {
      this.recordPlayerStep(playerPos, playerYaw, onGround, onIce);
    }
    let fpAlive = 0;
    for (let i = 0; i < this.footprintCount; i++) {
      const fp = this.footprints[i];
      if (!fp.active) continue;
      fp.age += dt;
      if (fp.age >= fp.maxAge) {
        fp.active = false;
        continue;
      }
      const s = 1.0 - Math.pow(fp.age / fp.maxAge, 1.6);
      this._dummy.position.set(fp.x, fp.y, fp.z);
      this._dummy.rotation.set(0, fp.yaw, 0);
      this._dummy.scale.setScalar(Math.max(0.001, s));
      this._dummy.updateMatrix();
      this.footprintIM.setMatrixAt(fpAlive, this._dummy.matrix);
      fpAlive++;
    }
    if (this.footprintIM.count !== fpAlive || fpAlive > 0) {
      this.footprintIM.count = fpAlive;
      if (fpAlive > 0) this.footprintIM.instanceMatrix.needsUpdate = true;
    }
  }
}
