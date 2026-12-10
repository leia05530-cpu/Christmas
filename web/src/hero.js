/**
 * 影院级自然动捕步态与高精度潮玩少年主角控制器 v20.0 (hero.js)
 * 核心升级：
 * 1. 适配 v20 自然连肩无缝针织模型 (`player_hero.glb`)：
 *    - 完整保留原生圆润斜方肌与连肩曲面，在单环截面平滑桥接针织长袖，彻底告别“断肩台阶”与“水桶耸肩”！
 *    - 舒展灵动的 3.35 头身少年比例 (`height = 1.55m`) + 原生 2048px 抗锯齿柔化贴图 + 左耳珍珠高光蓝牙耳机。
 * 2. 真人动捕步态与灵动骑乘控制：
 *    - 植入 24 帧真人动捕 `Walking_A`（含脚掌滚动蹬地、骨盆重心横移、胸椎反向扭转与松弛摆臂）与 15 帧真人动捕 `Running_A`。
 *    - 新增行走/奔跑转向物理内倾 (`leanBank`)、冲刺微前倾与围巾随风轻摆，彻底消除平移滑步与发条僵硬感！
 *    - 旋转木马 `Ride_Horse_Idle` 实时锁定木马 `2.7 rad/s` 升降相位，双手胸前竖握黄铜立杆、双腿贴鞍缓冲律动！
 */
import * as THREE from 'three';
import { injectFuzzyFeltShader } from './textures.js?v=38.1';

const HIDE_PARTS = ['Spellbook', 'Spellbook_open', '1H_Wand', '2H_Staff', 'Mage_Hat', 'Mage_Cape', 'Icosphere'];

function makeSantaHat(feltNormalMap) {
  const g = new THREE.Group();
  g.name = 'Hero_SantaHat';
  const red = new THREE.MeshStandardMaterial({
    color: 0xd8182e,
    roughness: 0.82,
    emissive: 0xd8182e,
    emissiveIntensity: 0.16,
    normalMap: feltNormalMap || null,
    normalScale: new THREE.Vector2(0.38, 0.38),
  });
  const fur = new THREE.MeshStandardMaterial({
    color: 0xfbf8f3,
    roughness: 0.90,
    emissive: 0xfbf8f3,
    emissiveIntensity: 0.16,
    normalMap: feltNormalMap || null,
    normalScale: new THREE.Vector2(0.46, 0.46),
  });
  injectFuzzyFeltShader(red, 0.28);
  injectFuzzyFeltShader(fur, 0.34);

  const cone = new THREE.ConeGeometry(0.132, 0.27, 28, 12, true);
  cone.translate(0, 0.135, 0);
  const p = cone.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const t = Math.max(0, v.y / 0.27);
    v.z -= Math.pow(t, 2.0) * 0.14;
    v.x += Math.pow(t, 2.1) * 0.045;
    v.y -= Math.pow(t, 2.8) * 0.075;
    p.setXYZ(i, v.x, v.y, v.z);
  }
  cone.computeVertexNormals();
  const body = new THREE.Mesh(cone, red);
  g.add(body);

  const brim = new THREE.Mesh(new THREE.TorusGeometry(0.134, 0.031, 16, 36), fur);
  brim.rotation.x = Math.PI / 2;
  brim.scale.set(1.0, 1.06, 1.0);
  g.add(brim);

  const pom = new THREE.Mesh(new THREE.SphereGeometry(0.037, 16, 12), fur);
  pom.position.set(0.045, 0.19, -0.14);
  g.add(pom);
  return g;
}

function makeWinterScarf(feltNormalMap) {
  const g = new THREE.Group();
  g.name = 'Hero_WinterScarf';
  // 采用圣诞松林深绿搭配奶油白条纹与胸前冬青红果鎏金小铃铛，与圣诞红雪花毛衣形成经典红绿金节日撞色！
  const woolPineGreen = new THREE.MeshStandardMaterial({
    color: 0x16653c,
    roughness: 0.84,
    emissive: 0x0e4428,
    emissiveIntensity: 0.20,
    normalMap: feltNormalMap || null,
    normalScale: new THREE.Vector2(0.42, 0.42),
  });
  const woolCream = new THREE.MeshStandardMaterial({
    color: 0xfbf5ea,
    roughness: 0.88,
    emissive: 0xfaf4ea,
    emissiveIntensity: 0.16,
  });
  const hollyBerryMat = new THREE.MeshStandardMaterial({
    color: 0xe61c2e,
    roughness: 0.28,
    emissive: 0x7a0814,
    emissiveIntensity: 0.25,
  });
  const miniGoldBellMat = new THREE.MeshStandardMaterial({
    color: 0xf7cf65,
    roughness: 0.20,
    metalness: 0.85,
    emissive: 0xd99524,
    emissiveIntensity: 0.32,
  });
  injectFuzzyFeltShader(woolPineGreen, 0.26);
  injectFuzzyFeltShader(woolCream, 0.22);

  // 轻盈修身双圈北欧圣诞绿白针织围巾 + 胸前金色小铃铛冬青结
  const wrapUpper = new THREE.Mesh(new THREE.TorusGeometry(0.108, 0.021, 20, 48), woolPineGreen);
  wrapUpper.rotation.x = Math.PI / 2 + 0.08;
  wrapUpper.scale.set(1.06, 1.05, 1.0);
  wrapUpper.position.set(0, 0.050, -0.012);
  g.add(wrapUpper);

  const creamTrim = new THREE.Mesh(new THREE.TorusGeometry(0.112, 0.008, 14, 48), woolCream);
  creamTrim.rotation.x = Math.PI / 2 + 0.10;
  creamTrim.scale.set(1.07, 1.06, 1.0);
  creamTrim.position.set(0, 0.041, -0.011);
  g.add(creamTrim);

  const wrapLower = new THREE.Mesh(new THREE.TorusGeometry(0.114, 0.019, 18, 48), woolPineGreen);
  wrapLower.rotation.x = Math.PI / 2 + 0.12;
  wrapLower.rotation.z = 0.04;
  wrapLower.scale.set(1.08, 1.06, 1.0);
  wrapLower.position.set(0, 0.029, -0.010);
  g.add(wrapLower);

  // 围巾领结处点缀一枚精致鎏金圣诞小铜铃与两颗红润冬青果
  const chestBell = new THREE.Mesh(new THREE.SphereGeometry(0.015, 14, 12), miniGoldBellMat);
  chestBell.position.set(0.036, 0.028, 0.124);
  const berryL = new THREE.Mesh(new THREE.SphereGeometry(0.009, 10, 8), hollyBerryMat);
  berryL.position.set(0.024, 0.038, 0.123);
  const berryR = new THREE.Mesh(new THREE.SphereGeometry(0.009, 10, 8), hollyBerryMat);
  berryR.position.set(0.048, 0.039, 0.121);
  g.add(chestBell, berryL, berryR);

  // 胸前左侧自然垂落围巾尾（带独立铰接点，行走/骑木马时柔和摆动）
  const frontTailPivot = new THREE.Group();
  frontTailPivot.position.set(0.040, 0.024, 0.116);
  const frontCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.0, 0.0, 0.0),
    new THREE.Vector3(0.006, -0.058, 0.016),
    new THREE.Vector3(0.003, -0.126, 0.020),
  ]);
  const frontTail = new THREE.Mesh(new THREE.TubeGeometry(frontCurve, 20, 0.019, 14, false), woolPineGreen);
  frontTailPivot.add(frontTail);

  const frontStripe = new THREE.Mesh(new THREE.CylinderGeometry(0.021, 0.022, 0.011, 18), woolCream);
  frontStripe.position.set(0.004, -0.108, 0.019);
  frontStripe.rotation.z = -0.04;
  frontTailPivot.add(frontStripe);

  const frontRedBand = new THREE.Mesh(new THREE.CylinderGeometry(0.0205, 0.021, 0.009, 18), hollyBerryMat);
  frontRedBand.position.set(0.005, -0.088, 0.018);
  frontRedBand.rotation.z = -0.04;
  frontTailPivot.add(frontRedBand);

  for (const dx of [-0.011, 0.0, 0.011]) {
    const tassel = new THREE.Mesh(new THREE.CapsuleGeometry(0.004, 0.014, 6, 10), woolCream);
    tassel.position.set(0.003 + dx, -0.134, 0.020);
    frontTailPivot.add(tassel);
  }
  g.add(frontTailPivot);

  // 右后肩俏皮微垂短尾（带独立铰接点，奔跑/转身时随风轻扬！）
  const backTailPivot = new THREE.Group();
  backTailPivot.position.set(-0.038, 0.030, -0.128);
  const backCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0.0, 0.0, 0.0),
    new THREE.Vector3(-0.006, -0.052, -0.014),
    new THREE.Vector3(-0.003, -0.104, -0.013),
  ]);
  const backTail = new THREE.Mesh(new THREE.TubeGeometry(backCurve, 16, 0.018, 14, false), woolPineGreen);
  backTailPivot.add(backTail);

  const backStripe = new THREE.Mesh(new THREE.CylinderGeometry(0.020, 0.021, 0.010, 16), woolCream);
  backStripe.position.set(-0.004, -0.090, -0.013);
  backTailPivot.add(backStripe);
  g.add(backTailPivot);

  g.userData.frontTailPivot = frontTailPivot;
  g.userData.backTailPivot = backTailPivot;
  return g;
}

export class HeroCharacter {
  constructor(gltf, parent, height = 1.55, pbrTextures = null) {
    this.root = gltf.scene;
    this.parent = parent;

    // 先彻底移除 Blender NLA 导出的隐藏辅助节点 (如 Icosphere)，再精确测量角色真实头顶至鞋底净高！
    const toRemove = [];
    this.root.traverse((o) => {
      if (HIDE_PARTS.includes(o.name)) {
        o.visible = false;
        toRemove.push(o);
      }
    });
    for (const rem of toRemove) {
      if (rem.parent) rem.parent.remove(rem);
    }

    this.root.updateMatrixWorld(true);
    const bbox = new THREE.Box3().setFromObject(this.root);
    const rawH = Math.max(0.5, bbox.max.y - bbox.min.y);
    this.baseScale = height / rawH;
    this.root.scale.setScalar(this.baseScale);
    parent.add(this.root);

    const feltNrm = pbrTextures ? pbrTextures.feltNormalMap : null;

    this.texSource = null;
    this.sweaterMats = [];

    this.root.traverse((o) => {
      if (o.isMesh || o.isSkinnedMesh) {
        // 5.2万面蒙皮角色改用脚底丝绒软接触阴影圆盘，避免每帧向全局 1536px 阴影贴图重复提交骨骼蒙皮顶点！
        o.castShadow = false;
        o.receiveShadow = true;
        o.frustumCulled = false;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const mat of mats) {
          if (!mat) continue;
          const mName = mat.name || '';
          if (mat.map) {
            mat.map.anisotropy = 8;
          }
          if (mName.includes('Sweater')) {
            mat.roughness = 0.74;
            mat.metalness = 0.0;
            mat.envMapIntensity = 0.96;
            if (feltNrm) {
              mat.normalMap = feltNrm;
              mat.normalScale = new THREE.Vector2(0.24, 0.24);
            }
            injectFuzzyFeltShader(mat, 0.18);
            this.sweaterMats.push(mat);
          } else if (mName.includes('Earbud')) {
            mat.color = new THREE.Color(0xfafcff);
            mat.roughness = 0.18;
            mat.metalness = 0.04;
            mat.emissive = new THREE.Color(0xffffff);
            mat.emissiveIntensity = 0.28;
          } else if (mName.includes('Lower')) {
            mat.roughness = 0.58;
            mat.metalness = 0.0;
            mat.envMapIntensity = 0.88;
            if (mat.map) {
              mat.emissiveMap = mat.map;
              mat.emissive = new THREE.Color(0xf2f7ff);
              mat.emissiveIntensity = 0.12;
            }
          } else {
            mat.roughness = 0.54;
            mat.metalness = 0.0;
            mat.envMapIntensity = 0.92;
            if (mat.map) {
              mat.emissiveMap = mat.map;
              mat.emissive = new THREE.Color(0xfff4ea);
              mat.emissiveIntensity = 0.13;
              if (mName.includes('Upper') || !this.texSource) {
                this.texSource = mat.map;
              }
            }
          }
          mat.needsUpdate = true;
        }
      }
    });

    // 将独立针织毛衣贴图一次性归一化为纯净白底立体罗纹浮雕图，使 mat.color 实时换色 100% 细腻无瑕！
    this._prepareNeutralKnitSweaterMap();

    this.headBone = this.root.getObjectByName('Head') || this.root.getObjectByName('head');
    this.neckBone = this.root.getObjectByName('neck') || this.root.getObjectByName('Neck');
    this.chestBone = this.root.getObjectByName('Spine') || this.root.getObjectByName('chest');
    this.spine01Bone = this.root.getObjectByName('Spine01');
    this.spine02Bone = this.root.getObjectByName('Spine02');
    this.hipsBone = this.root.getObjectByName('Hips') || this.root.getObjectByName('hips');
    this.leftUpLegBone = this.root.getObjectByName('LeftUpLeg') || this.root.getObjectByName('upperleg.l');
    this.rightUpLegBone = this.root.getObjectByName('RightUpLeg') || this.root.getObjectByName('upperleg.r');

    // 双手真实推雪球两骨解析 IK 骨骼链 (Shoulder -> Arm -> ForeArm -> Hand)
    this.leftArmBone = this.root.getObjectByName('LeftArm');
    this.leftForeArmBone = this.root.getObjectByName('LeftForeArm');
    this.leftHandBone = this.root.getObjectByName('LeftHand');
    this.rightArmBone = this.root.getObjectByName('RightArm');
    this.rightForeArmBone = this.root.getObjectByName('RightForeArm');
    this.rightHandBone = this.root.getObjectByName('RightHand');

    this._ikManagedBones = [
      this.spine02Bone,
      this.spine01Bone,
      this.chestBone,
      this.headBone,
      this.leftArmBone,
      this.leftForeArmBone,
      this.leftHandBone,
      this.rightArmBone,
      this.rightForeArmBone,
      this.rightHandBone,
    ].filter(Boolean);
    this._preIkQuats = this._ikManagedBones.map((b) => b.quaternion.clone());
    this._hasAppliedIkLastFrame = false;

    // 推雪球 / 拉钟绳 / 握竹签 三大物理玩具 IK 状态与零分配临时算子（保持 120+ FPS 零 GC 开销）
    this.pushIkWeight = 0;
    this.pushPhase = 0;
    this._lastIkKind = 'snowball';
    this._lastPushCenter = new THREE.Vector3();
    this._lastPushRadius = 0.5;
    this._lastBellPull01 = 0;
    this._lastBellX = 0;
    this._lastBellZ = 0;
    this._lastSkewerGroup = null;
    this._lastCocoaProx = 0.35;
    this._ikBellGripOut = new THREE.Vector3();
    this._ikTargetL = new THREE.Vector3();
    this._ikTargetR = new THREE.Vector3();
    this._ikPalmIn = new THREE.Vector3();
    this._ikFingerHint = new THREE.Vector3();
    this._ikS = new THREE.Vector3();
    this._ikE = new THREE.Vector3();
    this._ikW = new THREE.Vector3();
    this._ikVecST = new THREE.Vector3();
    this._ikDirST = new THREE.Vector3();
    this._ikPoleOrtho = new THREE.Vector3();
    this._ikDesiredElbow = new THREE.Vector3();
    this._ikClampedTarget = new THREE.Vector3();
    this._ikCurDir = new THREE.Vector3();
    this._ikDesDir = new THREE.Vector3();
    this._ikU = new THREE.Vector3();
    this._ikLeft = new THREE.Vector3();
    this._ikSurfDir = new THREE.Vector3();
    this._ikWristTarget = new THREE.Vector3();
    this._ikPoleDir = new THREE.Vector3();
    this._ikNIn = new THREE.Vector3();
    this._ikFingerDir = new THREE.Vector3();
    this._ikAxisX = new THREE.Vector3();
    this._ikAxisY = new THREE.Vector3();
    this._ikAxisZ = new THREE.Vector3();
    this._ikMat4 = new THREE.Matrix4();
    this._ikQArmAnim = new THREE.Quaternion();
    this._ikQForeAnim = new THREE.Quaternion();
    this._ikQHandAnim = new THREE.Quaternion();
    this._ikQDelta = new THREE.Quaternion();
    this._ikQBoneWorld = new THREE.Quaternion();
    this._ikQParentWorld = new THREE.Quaternion();
    this._ikQHandDesired = new THREE.Quaternion();
    this._ikQSpine = new THREE.Quaternion();
    this._ikQHead = new THREE.Quaternion();
    this._ikXAxis = new THREE.Vector3(1, 0, 0);

    this.root.updateMatrixWorld(true);
    const wScale = new THREE.Vector3();
    if (this.headBone) this.headBone.getWorldScale(wScale);
    // 将配饰局部米制单位精确换算为骨骼厘米空间 (rawBoneScale ≈ 100.0)
    this.rawBoneScale = wScale.y > 1e-4 ? this.baseScale / wScale.y : 100.0;
    const rawS = this.rawBoneScale;

    this.santaHat = makeSantaHat(feltNrm);
    this.scarf = makeWinterScarf(feltNrm);
    for (const acc of [this.santaHat, this.scarf]) {
      acc.traverse((m) => {
        if (m.isMesh) m.castShadow = false;
      });
    }

    if (this.headBone) {
      this.santaHat.scale.setScalar(rawS * 1.28);
      this.santaHat.position.set(0, 0.286 * rawS, -0.016 * rawS);
      this.santaHat.rotation.set(-0.20, 0, -0.05);
      this.headBone.add(this.santaHat);
    }
    const scarfParent = this.chestBone || this.neckBone;
    if (scarfParent) {
      this.scarf.scale.setScalar(rawS);
      const sy = scarfParent === this.chestBone ? 0.0 : -0.043;
      this.scarf.position.set(0, sy * rawS, 0);
      scarfParent.add(this.scarf);
    }

    // ---------- 11 轨全骨骼动画混合器 ----------
    this.mixer = new THREE.AnimationMixer(this.root);
    const clips = {};
    for (const c of gltf.animations) clips[c.name] = c;
    const loopAct = (name) => {
      const clip = clips[name];
      if (!clip) return null;
      const a = this.mixer.clipAction(clip);
      a.setLoop(THREE.LoopRepeat, Infinity);
      a.enabled = true;
      a.setEffectiveWeight(0);
      a.play();
      return a;
    };
    const onceAct = (name) => {
      const clip = clips[name];
      if (!clip) return null;
      const a = this.mixer.clipAction(clip);
      a.setLoop(THREE.LoopOnce, 1);
      a.clampWhenFinished = true;
      a.enabled = true;
      a.setEffectiveWeight(0);
      return a;
    };

    this.loops = {
      idle: loopAct('Idle'),
      walk: loopAct('Walking_A') || loopAct('walk'),
      run: loopAct('Running_A') || loopAct('run'),
      air: loopAct('Jump_Idle'),
      sit: loopAct('Sit_Chair_Idle'),
      rideHorse: loopAct('Ride_Horse_Idle') || loopAct('Sit_Chair_Idle'),
      rideSled: loopAct('Sit_Sled_Idle') || loopAct('Sit_Chair_Idle'),
    };
    this.onces = {
      jump: onceAct('Jump_Start'),
      land: onceAct('Jump_Land'),
      cheer: onceAct('Cheer'),
      wave: onceAct('Interact'),
    };
    this.w = { idle: 1, walk: 0, run: 0, air: 0, sit: 0, rideHorse: 0, rideSled: 0 };
    this.oneShot = null;
    this.oneShotW = 0;
    this.walkRef = 2.85;
    this.runRef = 5.9;
    this.leanBank = 0;
    this.forwardPitch = 0;
    this.scarfPhase = 0;

    // 预采样各乘骑姿态臀高，确保旋转木马、小火车、摩天轮、过山车与雪橇稳稳贴合座垫！
    const samplePoseHipY = (loopKey, fallback) => {
      const act = this.loops[loopKey];
      if (!act || !this.hipsBone) return fallback;
      for (const k in this.loops) this.loops[k] && this.loops[k].setEffectiveWeight(k === loopKey ? 1 : 0);
      this.mixer.update(0.0001);
      parent.updateMatrixWorld(true);
      const hp = new THREE.Vector3();
      this.hipsBone.getWorldPosition(hp);
      return Math.max(0.30, Math.min(0.88, parent.worldToLocal(hp).y));
    };
    this.sitHipHeight = samplePoseHipY('sit', 0.50);
    this.horseHipHeight = samplePoseHipY('rideHorse', 0.62);
    this.sledHipHeight = samplePoseHipY('rideSled', 0.40);
    for (const k in this.loops) this.loops[k] && this.loops[k].setEffectiveWeight(k === 'idle' ? 1 : 0);
    this.mixer.update(0.0001);

    // 圣诞节庆盛装默认主角配置：经典圣诞红北欧雪花提花针织毛衣 + 垂球圣诞帽 + 森绿奶油红果针织围巾 + 暖栗棕少年微卷碎发！
    this.currentProfile = {
      topHex: '#c81d2e',
      hairFluff: 1.0,
      showSantaHat: true,
      showScarf: true,
    };
  }

  _prepareNeutralKnitSweaterMap() {
    if (!this.sweaterMats.length) return;
    const srcMat = this.sweaterMats[0];
    if (!srcMat.map || !srcMat.map.image) return;
    const img = srcMat.map.image;
    // 采用 512x512 黄金精度合成北欧雪花针织毛衣贴图，比 2048x2048 减少 94% 像素读取耗时（<4ms 瞬间完成）！
    const w = Math.min(512, img.width || 512);
    const h = Math.min(512, img.height || 512);
    const cv = document.createElement('canvas');
    cv.width = w;
    cv.height = h;
    const ctx = cv.getContext('2d');
    ctx.drawImage(img, 0, 0, w, h);
    const id = ctx.getImageData(0, 0, w, h);
    const d = id.data;
    let sumL = 0;
    const n = w * h;
    for (let p = 0; p < n; p++) {
      const i = p * 4;
      sumL += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    }
    const meanL = Math.max(20, sumL / n);
    for (let p = 0; p < n; p++) {
      const i = p * 4;
      const lum = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
      // 保留精致针织线圈凹凸纹理并归一化至亮白底色，供 mat.color 染出浓郁圣诞红，随后叠加北欧奶油白雪花提花图案！
      const v = Math.max(198, Math.min(255, Math.round((lum / meanL) * 238)));
      d[i] = v;
      d[i + 1] = v;
      d[i + 2] = v;
      d[i + 3] = 255;
    }
    ctx.putImageData(id, 0, 0);

    // 在针织底纹上织入精致的北欧圣诞费尔岛 (Fair Isle) 奶油金菱格与雪花星芒纹饰！
    ctx.save();
    const drawFairIsleBand = (cyFrac) => {
      const cy = h * cyFrac;
      const bandH = h * 0.15;
      // 上下双道鎏金奶油细锯齿针织边线
      ctx.strokeStyle = 'rgba(255, 246, 224, 0.82)';
      ctx.lineWidth = Math.max(2, w * 0.007);
      for (const yOff of [-bandH * 0.52, bandH * 0.52]) {
        ctx.beginPath();
        const step = w / 28;
        for (let sx = 0; sx <= w; sx += step) {
          const zig = ((Math.round(sx / step) % 2) - 0.5) * (h * 0.012);
          if (sx === 0) ctx.moveTo(sx, cy + yOff + zig);
          else ctx.lineTo(sx, cy + yOff + zig);
        }
        ctx.stroke();
      }
      // 中央八芒北欧圣诞雪花阵列 + 小菱形星点
      const cols = 8;
      const cellW = w / cols;
      const rFlake = Math.min(cellW * 0.24, bandH * 0.30);
      for (let c = 0; c < cols; c++) {
        const cx = (c + 0.5) * cellW;
        ctx.strokeStyle = 'rgba(255, 250, 238, 0.92)';
        ctx.lineWidth = Math.max(2, w * 0.0065);
        for (let a = 0; a < 4; a++) {
          const ang = (a * Math.PI) / 4;
          const dx = Math.cos(ang) * rFlake;
          const dy = Math.sin(ang) * rFlake;
          ctx.beginPath();
          ctx.moveTo(cx - dx, cy - dy);
          ctx.lineTo(cx + dx, cy + dy);
          ctx.stroke();
        }
        ctx.fillStyle = 'rgba(255, 232, 162, 0.95)';
        ctx.beginPath();
        ctx.arc(cx, cy, rFlake * 0.24, 0, Math.PI * 2);
        ctx.fill();

        // 雪花之间的松石绿与奶油小菱格点缀
        const mx = (c + 1) * cellW;
        const dSz = rFlake * 0.26;
        ctx.fillStyle = 'rgba(255, 248, 232, 0.85)';
        ctx.beginPath();
        ctx.moveTo(mx, cy - dSz);
        ctx.lineTo(mx + dSz, cy);
        ctx.lineTo(mx, cy + dSz);
        ctx.lineTo(mx - dSz, cy);
        ctx.closePath();
        ctx.fill();
      }
    };
    drawFairIsleBand(0.46);
    drawFairIsleBand(0.76);
    ctx.restore();

    const knitTex = new THREE.CanvasTexture(cv);
    knitTex.flipY = false;
    knitTex.colorSpace = THREE.SRGBColorSpace;
    knitTex.wrapS = THREE.RepeatWrapping;
    knitTex.wrapT = THREE.RepeatWrapping;
    knitTex.anisotropy = 8;
    for (const mat of this.sweaterMats) {
      mat.map = knitTex;
      mat.emissiveMap = knitTex;
      mat.emissiveIntensity = 0.22;
      mat.needsUpdate = true;
    }
  }

  applyProfile(partial = {}) {
    Object.assign(this.currentProfile, partial);
    const p = this.currentProfile;

    if (this.sweaterMats.length > 0) {
      const topC = new THREE.Color(p.topHex || '#c81d2e');
      const hsl = { h: 0, s: 0, l: 0 };
      topC.getHSL(hsl, THREE.SRGBColorSpace);
      if (hsl.l < 0.28) {
        topC.setHSL(hsl.h, Math.min(1.0, hsl.s * 1.08 + 0.06), 0.30, THREE.SRGBColorSpace);
      }
      for (const mat of this.sweaterMats) {
        mat.color.copy(topC);
        mat.emissive.copy(topC);
      }
    }

    if (this.headBone) {
      const f = THREE.MathUtils.clamp(p.hairFluff || 1.0, 0.90, 1.14);
      this.headBone.scale.setScalar(f);
    }
    if (this.santaHat) this.santaHat.visible = p.showSantaHat !== false;
    if (this.scarf) this.scarf.visible = p.showScarf !== false;
  }

  play(name) {
    const a = this.onces[name];
    if (!a) return;
    if (this.oneShot && this.oneShot !== a) this.oneShot.setEffectiveWeight(0);
    a.reset();
    a.setEffectiveWeight(1);
    a.play();
    this.oneShot = a;
    this.oneShotName = name;
  }

  update(dt, s) {
    // 还原上一帧 IK 叠加前的骨骼基准旋转，防止无动画轨骨骼产生任何跨帧累积漂移
    if (this._hasAppliedIkLastFrame) {
      for (let i = 0; i < this._ikManagedBones.length; i++) {
        this._ikManagedBones[i].quaternion.copy(this._preIkQuats[i]);
      }
      this._hasAppliedIkLastFrame = false;
    }

    const tgt = { idle: 0, walk: 0, run: 0, air: 0, sit: 0, rideHorse: 0, rideSled: 0 };
    if (s.riding === 'carousel') {
      tgt.rideHorse = 1;
    } else if (s.riding === 'sled') {
      tgt.rideSled = 1;
    } else if (s.riding) {
      tgt.sit = 1;
    } else if (!s.onGround) {
      tgt.air = 1;
    } else {
      const v = s.speed;
      // ⛸️ 镜面冰湖花样滑冰长步幅滑行姿态 vs 雪原真人动捕踏雪步态！
      if (s.skating) {
        const idleW = THREE.MathUtils.clamp(1 - v / 0.85, 0, 1);
        const glideRunW = THREE.MathUtils.clamp((v - 5.2) / 3.2, 0, 0.32);
        tgt.idle = idleW;
        tgt.run = glideRunW;
        tgt.walk = Math.max(0, 1 - idleW - glideRunW);
      } else {
        const idleW = THREE.MathUtils.clamp(1 - v / 0.72, 0, 1);
        const rawRunW = THREE.MathUtils.clamp((v - 4.05) / 1.95, 0, 1);
        const runW = rawRunW * (1 - this.pushIkWeight * 0.72);
        tgt.idle = idleW;
        tgt.run = runW;
        tgt.walk = Math.max(0, 1 - idleW - runW);
      }
    }

    const k = 1 - Math.exp(-(s.riding ? 10 : 13) * dt);
    for (const key in this.w) this.w[key] += (tgt[key] - this.w[key]) * k;

    let osTarget = 0;
    if (this.oneShot) {
      const a = this.oneShot;
      const dur = a.getClip().duration;
      const remain = dur - a.time;
      const blocked =
        (this.oneShotName === 'cheer' || this.oneShotName === 'wave') &&
        (s.speed > 2.6 || Boolean(s.riding));
      if (!a.isRunning() || remain < 0.12 || blocked) {
        osTarget = 0;
        if (this.oneShotW < 0.02) {
          a.stop();
          a.setEffectiveWeight(0);
          this.oneShot = null;
        }
      } else {
        osTarget = 1;
      }
    }
    this.oneShotW += (osTarget - this.oneShotW) * (1 - Math.exp(-15 * dt));
    if (this.oneShot) this.oneShot.setEffectiveWeight(this.oneShotW);

    const rest = 1 - this.oneShotW;
    for (const key in this.loops) {
      const a = this.loops[key];
      if (a) a.setEffectiveWeight(this.w[key] * rest);
    }

    const v = Math.max(0.01, s.speed);
    const skateCadence = s.skating && s.onGround ? 0.54 : 1.0;
    if (this.loops.walk) {
      this.loops.walk.timeScale = THREE.MathUtils.clamp((v / this.walkRef) * skateCadence, s.skating ? 0.36 : 0.74, s.skating ? 0.78 : 1.38);
    }
    if (this.loops.run) {
      this.loops.run.timeScale = THREE.MathUtils.clamp((v / this.runRef) * skateCadence, s.skating ? 0.45 : 0.84, s.skating ? 0.85 : 1.42);
    }
    if (this.loops.walk && this.loops.run && this.w.walk > 0.05 && this.w.run > 0.05) {
      const wd = this.loops.walk.getClip().duration;
      const rd = this.loops.run.getClip().duration;
      const lead = this.w.run >= this.w.walk ? 'run' : 'walk';
      if (lead === 'run') this.loops.walk.time = (this.loops.run.time / rd) * wd;
      else this.loops.run.time = (this.loops.walk.time / wd) * rd;
    }

    // 旋转木马跨鞍律动与骏马 2.7 rad/s 升降相位 100% 同步锁定！
    if (this.loops.rideHorse) {
      if (s.riding === 'carousel' && Number.isFinite(s.carouselPhase)) {
        const cd = this.loops.rideHorse.getClip().duration || 2.0;
        const twoCycleRad = Math.PI * 4.0;
        const wrapped = ((s.carouselPhase % twoCycleRad) + twoCycleRad) % twoCycleRad;
        this.loops.rideHorse.timeScale = 0.0;
        this.loops.rideHorse.time = (wrapped / twoCycleRad) * cd;
      } else {
        this.loops.rideHorse.timeScale = 1.0;
      }
    }

    // 转向重心自然内倾与冰上破风前倾姿态，消除直立滑轨生硬感
    const turnRate = Number.isFinite(s.turnRate) ? s.turnRate : 0;
    const moveFactor = !s.riding && s.onGround ? THREE.MathUtils.clamp(s.speed / 3.4, 0, 1.35) : 0;
    const bankGain = s.skating ? 0.068 : 0.022;
    const bankCap = s.skating ? 0.22 : 0.115;
    const targetBank = THREE.MathUtils.clamp(-turnRate * bankGain * moveFactor, -bankCap, bankCap);
    const targetPitch =
      !s.riding && s.onGround
        ? s.skating
          ? THREE.MathUtils.clamp(s.speed * 0.015, 0, 0.088)
          : 0.018 * this.w.walk + 0.048 * this.w.run
        : 0.0;
    const tiltSmooth = 1 - Math.exp(-11 * dt);
    this.leanBank += (targetBank - this.leanBank) * tiltSmooth;
    this.forwardPitch += (targetPitch - this.forwardPitch) * tiltSmooth;
    if (this.root) {
      this.root.rotation.z = this.leanBank;
      this.root.rotation.x = this.forwardPitch;
    }

    // 围巾前后垂尾随步频与马背起伏轻巧飘动
    if (this.scarf && this.scarf.visible && this.scarf.userData.backTailPivot) {
      const freq = s.riding === 'carousel' ? 2.7 : 3.2 + Math.min(8.5, s.speed * 1.45);
      this.scarfPhase += dt * freq;
      const windLift = s.riding === 'carousel' ? 0.08 : Math.min(0.34, s.speed * 0.042);
      const flutter = Math.sin(this.scarfPhase) * (0.025 + windLift * 0.22);
      const sway = Math.cos(this.scarfPhase * 0.5) * 0.03 + this.leanBank * 0.65;
      this.scarf.userData.backTailPivot.rotation.set(-(windLift + Math.abs(flutter) * 0.4), 0, sway);
      this.scarf.userData.frontTailPivot.rotation.set(windLift * 0.22 + flutter * 0.35, 0, -sway * 0.6);
    }

    this.mixer.update(dt);
  }

  /**
   * ⛄🔔🔥 三大物理玩具双手真实解析 IK（推雪球双掌贴球 / 拉钟绳双手握绳后仰发力 / 烤棉花糖双手持签伸缩翻转）
   * 返回：若当前握持钟绳 ('bell')，返回左右手腕世界中心点 Vector3 供 3D 丝绒钟绳零误差锚定！
   */
  applySnowballPushIK(dt, { pushInfo, speed = 0, onGround = true, riding = false } = {}) {
    const hasValidTarget = Boolean(
      pushInfo &&
        (pushInfo.center || pushInfo.kind === 'bell' || (pushInfo.kind === 'cocoa' && pushInfo.skewerGroup))
    );
    const canEngage =
      hasValidTarget &&
      !riding &&
      onGround &&
      (!this.oneShot || this.oneShotW < 0.35) &&
      Boolean(
        this.leftArmBone &&
          this.leftForeArmBone &&
          this.leftHandBone &&
          this.rightArmBone &&
          this.rightForeArmBone &&
          this.rightHandBone
      );

    if (hasValidTarget) {
      this._lastIkKind = pushInfo.kind || 'snowball';
      if (this._lastIkKind === 'snowball' && pushInfo.center) {
        this._lastPushCenter.copy(pushInfo.center);
        this._lastPushRadius = pushInfo.radius || 0.5;
      } else if (this._lastIkKind === 'bell') {
        this._lastBellPull01 = pushInfo.pull01 || 0;
        this._lastBellX = pushInfo.bellX ?? 0;
        this._lastBellZ = pushInfo.bellZ ?? 0;
      } else if (this._lastIkKind === 'cocoa') {
        this._lastSkewerGroup = pushInfo.skewerGroup;
        this._lastCocoaProx = pushInfo.prox ?? 0.35;
      }
    }

    const wantW = canEngage ? 1.0 : 0.0;
    const blendRate = canEngage ? 16.0 : 12.0;
    this.pushIkWeight += (wantW - this.pushIkWeight) * (1 - Math.exp(-blendRate * dt));

    if (this.pushIkWeight <= 0.002) {
      this.pushIkWeight = 0;
      return null;
    }

    // 保存当前帧 mixer 输出的纯净骨骼姿态，供下一帧 mixer.update 前无损还原
    for (let i = 0; i < this._ikManagedBones.length; i++) {
      this._preIkQuats[i].copy(this._ikManagedBones[i].quaternion);
    }
    this._hasAppliedIkLastFrame = true;

    const w = this.pushIkWeight;
    const pPos = this.parent.position;

    // 分支 B：🔔 双手握紧大摆钟丝绒拉绳，随鼠标下拉蓄力真实后仰屈膝拽绳！
    if (this._lastIkKind === 'bell') {
      const pull01 = this._lastBellPull01;
      if (this.root) {
        this.root.position.y = -0.075 * pull01 * w;
        this.root.rotation.x = this.forwardPitch + (0.02 - 0.14 * pull01) * w;
      }
      const spinePitch = (0.025 - 0.095 * pull01) * w;
      this._ikQSpine.setFromAxisAngle(this._ikXAxis, spinePitch);
      if (this.spine02Bone) this.spine02Bone.quaternion.multiply(this._ikQSpine);
      if (this.spine01Bone) this.spine01Bone.quaternion.multiply(this._ikQSpine);
      if (this.chestBone) this.chestBone.quaternion.multiply(this._ikQSpine);
      if (this.headBone) {
        this._ikQHead.setFromAxisAngle(this._ikXAxis, (-0.12 - spinePitch * 1.4) * w);
        this.headBone.quaternion.multiply(this._ikQHead);
      }
      this.parent.updateMatrixWorld(true);

      let dx = this._lastBellX - pPos.x;
      let dz = this._lastBellZ - pPos.z;
      const hLen = Math.hypot(dx, dz);
      if (hLen > 1e-4) {
        dx /= hLen;
        dz /= hLen;
      } else {
        dx = Math.sin(this.parent.rotation.y);
        dz = Math.cos(this.parent.rotation.y);
      }
      this._ikU.set(dx, 0, dz);
      this._ikLeft.set(dz, 0, -dx);

      const fwdReach = THREE.MathUtils.lerp(0.28, 0.20, pull01);
      const gripY = pPos.y + THREE.MathUtils.lerp(1.10, 0.80, pull01);

      this._ikTargetL
        .set(pPos.x, gripY + 0.036, pPos.z)
        .addScaledVector(this._ikU, fwdReach)
        .addScaledVector(this._ikLeft, 0.036);
      this._ikTargetR
        .set(pPos.x, gripY - 0.036, pPos.z)
        .addScaledVector(this._ikU, fwdReach)
        .addScaledVector(this._ikLeft, -0.036);

      this._ikFingerHint.copy(this._ikU).setY(0.25).normalize();
      this._ikPalmIn.copy(this._ikLeft).negate();
      this._solveTwoBoneArmToTarget(
        this.leftArmBone,
        this.leftForeArmBone,
        this.leftHandBone,
        true,
        this._ikTargetL,
        this._ikPalmIn,
        this._ikFingerHint,
        w
      );
      this._ikPalmIn.copy(this._ikLeft);
      this._solveTwoBoneArmToTarget(
        this.rightArmBone,
        this.rightForeArmBone,
        this.rightHandBone,
        false,
        this._ikTargetR,
        this._ikPalmIn,
        this._ikFingerHint,
        w
      );

      this.leftHandBone.getWorldPosition(this._ikTargetL);
      this.rightHandBone.getWorldPosition(this._ikTargetR);
      return this._ikBellGripOut.copy(this._ikTargetL).add(this._ikTargetR).multiplyScalar(0.5);
    }

    // 分支 C：🔥 双手握持 3D 篝火烤棉花糖长竹签柄，随鼠标推拉翻转灵动联动！
    if (this._lastIkKind === 'cocoa' && this._lastSkewerGroup) {
      const prox = this._lastCocoaProx;
      const sk = this._lastSkewerGroup;
      if (this.root) {
        this.root.position.y = -0.03 * prox * w;
        this.root.rotation.x = this.forwardPitch + (0.035 + 0.055 * prox) * w;
      }
      const spinePitch = (0.04 + 0.045 * prox) * w;
      this._ikQSpine.setFromAxisAngle(this._ikXAxis, spinePitch);
      if (this.spine02Bone) this.spine02Bone.quaternion.multiply(this._ikQSpine);
      if (this.spine01Bone) this.spine01Bone.quaternion.multiply(this._ikQSpine);
      if (this.chestBone) this.chestBone.quaternion.multiply(this._ikQSpine);
      this.parent.updateMatrixWorld(true);
      sk.updateMatrixWorld(true);

      const dx = Math.sin(this.parent.rotation.y);
      const dz = Math.cos(this.parent.rotation.y);
      this._ikU.set(dx, 0, dz);
      this._ikLeft.set(dz, 0, -dx);

      // 左手托握竹签后尾 (z=0.03m)，右手前握竹签中前柄 (z=0.14m)
      this._ikTargetL.set(0.032, -0.015, 0.03);
      sk.localToWorld(this._ikTargetL);
      this._ikTargetR.set(-0.032, -0.015, 0.14);
      sk.localToWorld(this._ikTargetR);

      this._ikFingerHint.copy(this._ikU).setY(0.35).normalize();
      this._ikPalmIn.copy(this._ikLeft).negate();
      this._solveTwoBoneArmToTarget(
        this.leftArmBone,
        this.leftForeArmBone,
        this.leftHandBone,
        true,
        this._ikTargetL,
        this._ikPalmIn,
        this._ikFingerHint,
        w
      );
      this._ikPalmIn.copy(this._ikLeft);
      this._solveTwoBoneArmToTarget(
        this.rightArmBone,
        this.rightForeArmBone,
        this.rightHandBone,
        false,
        this._ikTargetR,
        this._ikPalmIn,
        this._ikFingerHint,
        w
      );
      return null;
    }

    // 分支 A：⛄ 双手贴球推大雪球（默认主分支）
    const C = this._lastPushCenter;
    const R = Math.max(0.32, this._lastPushRadius);

    const smallT = 1 - THREE.MathUtils.clamp((R - 0.38) / 0.30, 0, 1);
    const smallSq = smallT * smallT;
    if (this.root) {
      this.root.position.y = -0.13 * smallSq * w;
      this.root.rotation.x = this.forwardPitch + (0.045 + 0.155 * smallSq) * w;
    }

    const spinePitch = (0.072 + 0.155 * smallSq) * w;
    this._ikQSpine.setFromAxisAngle(this._ikXAxis, spinePitch);
    if (this.spine02Bone) this.spine02Bone.quaternion.multiply(this._ikQSpine);
    if (this.spine01Bone) this.spine01Bone.quaternion.multiply(this._ikQSpine);
    if (this.chestBone) this.chestBone.quaternion.multiply(this._ikQSpine);
    if (this.headBone) {
      this._ikQHead.setFromAxisAngle(this._ikXAxis, -spinePitch * 1.7);
      this.headBone.quaternion.multiply(this._ikQHead);
    }
    this.parent.updateMatrixWorld(true);

    let dx = C.x - pPos.x;
    let dz = C.z - pPos.z;
    const horizLen = Math.hypot(dx, dz);
    if (horizLen > 1e-4) {
      dx /= horizLen;
      dz /= horizLen;
    } else {
      dx = Math.sin(this.parent.rotation.y);
      dz = Math.cos(this.parent.rotation.y);
    }
    this._ikU.set(dx, 0, dz);
    this._ikLeft.set(dz, 0, -dx); // UP(0,1,0) × U(dx,0,dz) = (dz, 0, -dx)

    const moveBlend = THREE.MathUtils.clamp(speed / 2.4, 0, 1);
    if (moveBlend > 0.02) {
      this.pushPhase = (this.pushPhase + dt * (3.2 + speed * 1.55)) % (Math.PI * 200);
    }
    const scrubAmp = 0.024 * moveBlend;

    this.leftArmBone.getWorldPosition(this._ikS);
    const shoulderY = this._ikS.y;
    const halfSpread = THREE.MathUtils.clamp(R * 0.28, 0.115, 0.195);
    const baseContactY = THREE.MathUtils.clamp(shoulderY - 0.19, C.y - R * 0.16, C.y + R * 0.54);

    this._solveSinglePushArm(
      this.leftArmBone,
      this.leftForeArmBone,
      this.leftHandBone,
      true,
      C,
      R,
      halfSpread,
      baseContactY + Math.sin(this.pushPhase) * scrubAmp,
      w
    );
    this._solveSinglePushArm(
      this.rightArmBone,
      this.rightForeArmBone,
      this.rightHandBone,
      false,
      C,
      R,
      -halfSpread,
      baseContactY - Math.sin(this.pushPhase) * scrubAmp,
      w
    );
    return null;
  }

  _solveSinglePushArm(armBone, foreArmBone, handBone, isLeft, ballCenter, R, latOffset, contactY, weight) {
    const dy = THREE.MathUtils.clamp(contactY - ballCenter.y, -R * 0.48, R * 0.72);
    const horizBack = Math.sqrt(Math.max(0.01, R * R - latOffset * latOffset - dy * dy));

    // 雪球后半球接触面法向与手腕贴球点（预留 3.2cm 掌心厚度使手掌外表面恰好严丝合缝贴住雪球！）
    this._ikSurfDir
      .set(0, dy, 0)
      .addScaledVector(this._ikLeft, latOffset)
      .addScaledVector(this._ikU, -horizBack)
      .normalize();
    this._ikWristTarget.copy(ballCenter).addScaledVector(this._ikSurfDir, R + 0.032);
    this._ikPalmIn.copy(ballCenter).sub(this._ikWristTarget).normalize();
    this._ikFingerHint
      .set(0, 1.0, 0)
      .addScaledVector(this._ikLeft, isLeft ? -0.22 : 0.22)
      .normalize();

    this._solveTwoBoneArmToTarget(
      armBone,
      foreArmBone,
      handBone,
      isLeft,
      this._ikWristTarget,
      this._ikPalmIn,
      this._ikFingerHint,
      weight
    );
  }

  _solveTwoBoneArmToTarget(
    armBone,
    foreArmBone,
    handBone,
    isLeft,
    wristTargetWorld,
    palmInNormalWorld,
    fingerHintWorld,
    weight
  ) {
    this._ikQArmAnim.copy(armBone.quaternion);
    this._ikQForeAnim.copy(foreArmBone.quaternion);
    this._ikQHandAnim.copy(handBone.quaternion);

    // 手肘自然朝下并微向外展开的极向量 (Pole Vector)，杜绝手肘反折
    const outSign = isLeft ? 0.36 : -0.36;
    this._ikPoleDir
      .set(0, -1.0, 0)
      .addScaledVector(this._ikLeft, outSign)
      .addScaledVector(this._ikU, -0.28)
      .normalize();

    armBone.getWorldPosition(this._ikS);
    foreArmBone.getWorldPosition(this._ikE);
    handBone.getWorldPosition(this._ikW);

    const L1 = Math.max(0.05, this._ikS.distanceTo(this._ikE));
    const L2 = Math.max(0.05, this._ikE.distanceTo(this._ikW));

    this._ikVecST.copy(wristTargetWorld).sub(this._ikS);
    const rawDist = this._ikVecST.length();
    const d = THREE.MathUtils.clamp(rawDist, Math.abs(L1 - L2) + 0.03, (L1 + L2) * 0.985);
    if (rawDist > 1e-5) {
      this._ikDirST.copy(this._ikVecST).divideScalar(rawDist);
    } else {
      this._ikDirST.copy(this._ikU);
    }

    const cosA = THREE.MathUtils.clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const sinA = Math.sqrt(Math.max(0, 1 - cosA * cosA));

    this._ikPoleOrtho.copy(this._ikPoleDir).addScaledVector(this._ikDirST, -this._ikPoleDir.dot(this._ikDirST));
    if (this._ikPoleOrtho.lengthSq() < 1e-6) this._ikPoleOrtho.set(0, -1, 0);
    else this._ikPoleOrtho.normalize();

    this._ikDesiredElbow
      .copy(this._ikS)
      .addScaledVector(this._ikDirST, L1 * cosA)
      .addScaledVector(this._ikPoleOrtho, L1 * sinA);

    this._ikCurDir.copy(this._ikE).sub(this._ikS).normalize();
    this._ikDesDir.copy(this._ikDesiredElbow).sub(this._ikS).normalize();
    this._ikQDelta.setFromUnitVectors(this._ikCurDir, this._ikDesDir);

    armBone.getWorldQuaternion(this._ikQBoneWorld);
    armBone.parent.getWorldQuaternion(this._ikQParentWorld);
    armBone.quaternion.copy(this._ikQParentWorld.invert().multiply(this._ikQDelta.multiply(this._ikQBoneWorld)));
    armBone.updateMatrixWorld(true);

    foreArmBone.getWorldPosition(this._ikE);
    handBone.getWorldPosition(this._ikW);
    this._ikClampedTarget.copy(this._ikS).addScaledVector(this._ikDirST, d);

    this._ikCurDir.copy(this._ikW).sub(this._ikE).normalize();
    this._ikDesDir.copy(this._ikClampedTarget).sub(this._ikE).normalize();
    this._ikQDelta.setFromUnitVectors(this._ikCurDir, this._ikDesDir);

    foreArmBone.getWorldQuaternion(this._ikQBoneWorld);
    foreArmBone.parent.getWorldQuaternion(this._ikQParentWorld);
    foreArmBone.quaternion.copy(this._ikQParentWorld.invert().multiply(this._ikQDelta.multiply(this._ikQBoneWorld)));
    foreArmBone.updateMatrixWorld(true);

    // 掌心朝向目标法线（LeftHand 掌心为 +X，RightHand 掌心为 -X，五指 +Y 沿切平面舒展）
    this._ikNIn.copy(palmInNormalWorld).normalize();
    this._ikFingerDir.copy(fingerHintWorld);
    this._ikFingerDir.addScaledVector(this._ikNIn, -this._ikFingerDir.dot(this._ikNIn));
    if (this._ikFingerDir.lengthSq() < 1e-6) this._ikFingerDir.set(0, 1, 0);
    else this._ikFingerDir.normalize();

    if (isLeft) this._ikAxisX.copy(this._ikNIn);
    else this._ikAxisX.copy(this._ikNIn).negate();
    this._ikAxisY.copy(this._ikFingerDir);
    this._ikAxisZ.crossVectors(this._ikAxisX, this._ikAxisY).normalize();
    this._ikAxisY.crossVectors(this._ikAxisZ, this._ikAxisX).normalize();

    this._ikMat4.makeBasis(this._ikAxisX, this._ikAxisY, this._ikAxisZ);
    this._ikQHandDesired.setFromRotationMatrix(this._ikMat4);
    handBone.parent.getWorldQuaternion(this._ikQParentWorld);
    handBone.quaternion.copy(this._ikQParentWorld.invert().multiply(this._ikQHandDesired));

    if (weight < 0.999) {
      this._ikQBoneWorld.copy(armBone.quaternion);
      armBone.quaternion.copy(this._ikQArmAnim).slerp(this._ikQBoneWorld, weight);
      this._ikQBoneWorld.copy(foreArmBone.quaternion);
      foreArmBone.quaternion.copy(this._ikQForeAnim).slerp(this._ikQBoneWorld, weight);
      this._ikQBoneWorld.copy(handBone.quaternion);
      handBone.quaternion.copy(this._ikQHandAnim).slerp(this._ikQBoneWorld, weight);
    }
    armBone.updateMatrixWorld(true);
  }
}
