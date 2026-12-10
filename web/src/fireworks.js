/**
 * 漫天烟花秀系统 v5.2 (fireworks.js)
 * - 一键开关功能按钮驱动：打开后无需靠近任何炮台，全园夜空（前景视野扇面 + 广场中景 + 高空礼花）持续绚丽绽放！
 * - 11 种礼花造型：锦冠牡丹 / 流金拉丝菊 / 皇家垂柳 / 极光斜星环 / 十字分裂星 / 黄金棕榈 / 银白频闪星雨 / 绯红爱心 / 璀璨五角星 / 双色芯球 / 子母连环礼花
 * - 柔和唯美夜空映照：物理衰减点光源轻柔映亮积雪，彻底杜绝过曝闪白
 */
import * as THREE from 'three';
import { getSharedAudioContext } from './audio.js?v=38.1';
import { getAppSize } from './viewport.js?v=38.1';

// 模块加载阶段即预先生成轻量 22050Hz 噪声与碎钻波形数组 (<0.5ms)，点击开启烟花时零计算卡顿！
const _PRE_SR = 22050;
const _PRE_NOISE = new Float32Array(_PRE_SR * 1.5);
for (let i = 0; i < _PRE_NOISE.length; i++) _PRE_NOISE[i] = Math.random() * 2 - 1;
const _PRE_CRACKLE = new Float32Array(Math.floor(_PRE_SR * 1.4));
for (let k = 0; k < 20; k++) {
  const start = Math.floor((0.12 + Math.random() * 1.1) * _PRE_SR);
  const burstSamples = Math.floor(0.02 * _PRE_SR);
  for (let s = 0; s < burstSamples && start + s < _PRE_CRACKLE.length; s++) {
    const env = 1.0 - s / burstSamples;
    _PRE_CRACKLE[start + s] += (Math.random() * 2 - 1) * env * env * 0.85;
  }
}

const MAX_STARS = 5400;

const F_TWINKLE = 1; // 尾段高频闪烁
const F_SPARK = 2; // 飞行中洒下流金火星
const F_CROSSETTE = 4; // 定时十字四裂
const F_GLITTER = 8; // 全程碎钻频闪
const F_SUBBURST = 16; // 子母二次绽放

const hex = (h) => new THREE.Color(h);
const PALETTES = [
  [hex(0xff3366), hex(0xff94b8), hex(0xffd972)], // 绯红玫瑰金
  [hex(0x2ef5d8), hex(0x38bdf8), hex(0xdffef9)], // 极光翡翠蓝
  [hex(0xffcb52), hex(0xffe9a8), hex(0xff922b)], // 皇家香槟金
  [hex(0xc084fc), hex(0xff55dd), hex(0xf5e9ff)], // 星云紫罗兰
  [hex(0x38f27f), hex(0xd9ff70), hex(0xffffff)], // 圣诞森绿金
  [hex(0x5488ff), hex(0x9ad8ff), hex(0xffffff)], // 冰川星海蓝
  [hex(0xff4252), hex(0x28eb89), hex(0xffd447), hex(0x38bdf8), hex(0xf472b6)], // 圣诞狂欢五彩
];
const GOLD = hex(0xffc962);
const WHITE = hex(0xfffaf0);

function starMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { uScale: { value: 780 } },
    vertexShader: /* glsl */ `
      attribute float aSize;
      attribute vec3 aColor;
      uniform float uScale;
      varying vec3 vColor;
      void main() {
        if (aSize <= 0.001) {
          vColor = vec3(0.0);
          gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
          gl_PointSize = 0.0;
          return;
        }
        vColor = aColor;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = clamp(aSize * uScale / max(1.0, -mv.z), 0.0, 28.0);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec3 vColor;
      void main() {
        vec2 c = gl_PointCoord - 0.5;
        float d2 = dot(c, c) * 4.0;
        if (d2 > 1.0) discard;
        float core = exp(-d2 * 7.5);
        float oneMinusD2 = clamp(1.0 - d2, 0.0, 1.0);
        float halo = oneMinusD2 * oneMinusD2 * 0.42;
        vec3 col = vColor * (core * 1.35 + halo) + vec3(core * core * 0.28);
        gl_FragColor = vec4(col, 1.0);
      }
    `,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
}

export class FestiveFireworkManager {
  constructor(scene) {
    this.scene = scene;
    this.audio = null;
    this.showActive = false;
    this.launchSites = [];
    this.viewportHeight = getAppSize().height * Math.min(window.devicePixelRatio || 1, 1.5);

    // ---------- 星点粒子池 (SoA) ----------
    this.pos = new Float32Array(MAX_STARS * 3);
    this.col = new Float32Array(MAX_STARS * 3);
    this.size = new Float32Array(MAX_STARS);
    this.vel = new Float32Array(MAX_STARS * 3);
    this.base = new Float32Array(MAX_STARS * 3);
    this.life = new Float32Array(MAX_STARS);
    this.maxLife = new Float32Array(MAX_STARS);
    this.drag = new Float32Array(MAX_STARS);
    this.grav = new Float32Array(MAX_STARS);
    this.baseSize = new Float32Array(MAX_STARS);
    this.streak = new Float32Array(MAX_STARS);
    this.timer = new Float32Array(MAX_STARS);
    this.flags = new Uint8Array(MAX_STARS);
    this.phase = new Float32Array(MAX_STARS);
    for (let i = 0; i < MAX_STARS; i++) {
      this.pos[i * 3 + 1] = -9999;
      this.phase[i] = Math.random() * 100;
    }
    this.cursor = 0;

    const pg = new THREE.BufferGeometry();
    pg.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    pg.setAttribute('aColor', new THREE.BufferAttribute(this.col, 3).setUsage(THREE.DynamicDrawUsage));
    pg.setAttribute('aSize', new THREE.BufferAttribute(this.size, 1).setUsage(THREE.DynamicDrawUsage));
    this.starMat = starMaterial();
    this.points = new THREE.Points(pg, this.starMat);
    this.points.frustumCulled = false;
    this.points.renderOrder = 10;
    pg.setDrawRange(0, 0);
    scene.add(this.points);

    // ---------- 流光拉丝尾迹 ----------
    this.linePos = new Float32Array(MAX_STARS * 6);
    this.lineCol = new Float32Array(MAX_STARS * 6);
    for (let i = 0; i < MAX_STARS; i++) {
      this.linePos[i * 6 + 1] = -9999;
      this.linePos[i * 6 + 4] = -9999;
    }
    const lg = new THREE.BufferGeometry();
    lg.setAttribute('position', new THREE.BufferAttribute(this.linePos, 3).setUsage(THREE.DynamicDrawUsage));
    lg.setAttribute('color', new THREE.BufferAttribute(this.lineCol, 3).setUsage(THREE.DynamicDrawUsage));
    lg.setDrawRange(0, 0);
    this.lines = new THREE.LineSegments(
      lg,
      new THREE.LineBasicMaterial({
        vertexColors: true,
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    this.lines.frustumCulled = false;
    this.lines.renderOrder = 9;
    scene.add(this.lines);

    // ---------- 升空礼花弹 / 编排队列 ----------
    this.shells = [];
    this.pending = [];
    this.clockT = 0;

    // ---------- 柔和夜空环境色映照（精简为2盏常驻点光源，零Shader重编译卡顿！） ----------
    this.flashes = Array.from({ length: 2 }, () => {
      const light = new THREE.PointLight(0xffffff, 0.001, 165, 1.55);
      light.position.set(0, 48, 0);
      scene.add(light);
      return { light, t: 0, dur: 1, peak: 0 };
    });
    this.flashIdx = 0;
    this.skyGlow = new THREE.HemisphereLight(0xffffff, 0x000000, 0.001);
    scene.add(this.skyGlow);
    this.skyGlowColor = new THREE.Color();

    this.activeStarCount = 0;
    this.buffersDirty = false;
    // 紧凑活跃索引表 + 精确脏区间追踪：单发礼花仅遍历真实存活粒子并按局部脏切片上传 GPU，带宽开销直降 95%！
    this.activeIndices = new Uint16Array(MAX_STARS);
    this.inActive = new Uint8Array(MAX_STARS);
    this._dirtyMin = MAX_STARS;
    this._dirtyMax = -1;
    this._drawCap = 0;

    this.nextLaunch = 0;
    this.nextSalvo = 5;
    this.nextFinale = 18;

    this._v = new THREE.Vector3();
    this._siteTmp = new THREE.Vector3();
    this._camRight = new THREE.Vector3(1, 0, 0);
    this._camFwd = new THREE.Vector3(0, 0, -1);
    this._camPos = new THREE.Vector3(0, 3, 24);
    this.boomTimes = [];
  }

  setLaunchSites(list) {
    this.launchSites = (list || []).map((p) => new THREE.Vector3(p.x, p.y || 0.6, p.z));
    for (let i = 0; i < 28; i++) {
      const a = (i / 28) * Math.PI * 2 + 0.17;
      const r = 24 + (i % 4) * 14;
      this.launchSites.push(new THREE.Vector3(Math.cos(a) * r, 0.6, Math.sin(a) * r));
    }
  }

  setViewportHeight(px) {
    this.viewportHeight = px;
  }

  isShowActive() {
    return this.showActive;
  }

  setShowActive(on) {
    this.showActive = Boolean(on);
    this.pending.length = 0;
    if (this.showActive) {
      this._ensureAudio();
      // 开启瞬间：立即向高阔极光夜空扇面齐射 9 枚高耸入云的迎宾大礼花（高度 38m ~ 66m，远高于22米圣树与摩天轮！）
      const fanCount = 9;
      for (let i = 0; i < fanCount; i++) {
        const frac = i / (fanCount - 1) - 0.5; // -0.5 .. +0.5
        this.pending.push({
          t: this.clockT + i * 0.09,
          fn: () => {
            const site = this._computeForwardFanSite(frac * 1.18, 62 + (i % 3) * 16);
            const targetY = 38 + (i % 3) * 8.5 + Math.abs(frac) * 6;
            this.launchShell(site, i % 11, i === 4 || i === 2 || i === 6, targetY);
          },
        });
      }
      this.nextLaunch = this.clockT + 0.85;
      this.nextSalvo = this.clockT + 5.2;
      this.nextFinale = this.clockT + 16.5;
    }
    return this.showActive;
  }

  toggleShow() {
    return this.setShowActive(!this.showActive);
  }

  // ======================================================================
  // 音效系统
  // ======================================================================
  _ensureAudio() {
    const ctx = getSharedAudioContext();
    if (!ctx) return null;
    if (!this.audio) {
      const comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -18;
      comp.knee.value = 12;
      comp.ratio.value = 6;
      comp.attack.value = 0.004;
      comp.release.value = 0.25;
      const master = ctx.createGain();
      master.gain.value = 0.65;
      master.connect(comp);
      comp.connect(ctx.destination);
      const noise = ctx.createBuffer(1, _PRE_NOISE.length, _PRE_SR);
      noise.getChannelData(0).set(_PRE_NOISE);
      const crackleBuf = ctx.createBuffer(1, _PRE_CRACKLE.length, _PRE_SR);
      crackleBuf.getChannelData(0).set(_PRE_CRACKLE);
      this.audio = { ctx, master, noise, crackleBuf };
    }
    return this.audio;
  }

  _noise(ctx, when, dur, type, freq, q, gain, attack = 0.005) {
    const src = ctx.createBufferSource();
    src.buffer = this.audio.noise;
    const f = ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = freq;
    f.Q.value = q;
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, when);
    g.gain.linearRampToValueAtTime(gain, when + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, when + dur);
    src.connect(f);
    f.connect(g);
    g.connect(this.audio.master);
    src.start(when, Math.random() * 1.0, dur + 0.05);
    return f;
  }

  _sndLaunch(dist, whistle, flight) {
    const a = this.audio;
    if (!a || a.ctx.state !== 'running') return;
    const ctx = a.ctx;
    const vol = THREE.MathUtils.clamp(22 / Math.max(dist, 10), 0.08, 0.65);
    const t = ctx.currentTime + Math.min(0.25, dist / 343);
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = 'sine';
    o.frequency.setValueAtTime(108, t);
    o.frequency.exponentialRampToValueAtTime(38, t + 0.15);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.18 * vol, t + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.19);
    o.connect(g);
    g.connect(a.master);
    o.start(t);
    o.stop(t + 0.21);
    if (whistle) {
      const w = ctx.createOscillator();
      const wg = ctx.createGain();
      w.type = 'sine';
      w.frequency.setValueAtTime(680 + Math.random() * 200, t);
      w.frequency.exponentialRampToValueAtTime(2100 + Math.random() * 450, t + flight * 0.85);
      wg.gain.setValueAtTime(0.0001, t);
      wg.gain.linearRampToValueAtTime(0.028 * vol, t + 0.1);
      wg.gain.exponentialRampToValueAtTime(0.0001, t + flight * 0.9);
      w.connect(wg);
      wg.connect(a.master);
      w.start(t);
      w.stop(t + flight);
    }
  }

  _sndBoom(dist, big, crackle) {
    const a = this.audio;
    if (!a || a.ctx.state !== 'running') return;
    const ctx = a.ctx;
    const now = ctx.currentTime;
    this.boomTimes = this.boomTimes.filter((x) => now - x < 0.28);
    if (this.boomTimes.length >= 4) return;
    this.boomTimes.push(now);

    const vol = THREE.MathUtils.clamp(32 / Math.max(dist, 12), 0.14, 0.85) * (big ? 1.2 : 1.0);
    const t = now + Math.min(0.38, dist / 343);
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    o.type = 'triangle';
    o.frequency.setValueAtTime(big ? 64 : 82, t);
    o.frequency.exponentialRampToValueAtTime(25, t + 0.82);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(0.36 * vol, t + 0.006);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.92);
    o.connect(g);
    g.connect(a.master);
    o.start(t);
    o.stop(t + 0.96);
    const lp = this._noise(ctx, t, big ? 1.5 : 1.15, 'lowpass', 2100, 0.6, 0.26 * vol, 0.004);
    lp.frequency.setValueAtTime(2400, t);
    lp.frequency.exponentialRampToValueAtTime(260, t + 1.1);

    if (crackle && a.crackleBuf) {
      const cSrc = ctx.createBufferSource();
      cSrc.buffer = a.crackleBuf;
      const cg = ctx.createGain();
      cg.gain.value = 0.12 * vol;
      cSrc.connect(cg);
      cg.connect(a.master);
      cSrc.start(t + 0.25);
    }
  }

  beginWarmupDraw() {
    this.pos[0] = 0;
    this.pos[1] = -9999;
    this.pos[2] = 0;
    this.size[0] = 0;
    this.linePos[1] = -9999;
    this.linePos[4] = -9999;
    this.points.geometry.setDrawRange(0, 1);
    this.lines.geometry.setDrawRange(0, 2);
  }

  endWarmupDraw() {
    this.points.geometry.setDrawRange(0, 0);
    this.lines.geometry.setDrawRange(0, 0);
  }

  _markDirtySlot(i) {
    if (i < this._dirtyMin) this._dirtyMin = i;
    if (i > this._dirtyMax) this._dirtyMax = i;
    if (i + 1 > this._drawCap) this._drawCap = i + 1;
    this.buffersDirty = true;
  }

  // ======================================================================
  // 粒子分配与高空发射点计算
  // ======================================================================
  _alloc(x, y, z, vx, vy, vz, c, size, life, drag, grav, streak, flags = 0, timer = 0) {
    const i = this.cursor;
    this.cursor = (this.cursor + 1) % MAX_STARS;
    if (!this.inActive[i]) {
      this.inActive[i] = 1;
      this.activeIndices[this.activeStarCount++] = i;
    }
    this._markDirtySlot(i);
    const i3 = i * 3;
    const i6 = i * 6;
    this.pos[i3] = x;
    this.pos[i3 + 1] = y;
    this.pos[i3 + 2] = z;
    this.vel[i3] = vx;
    this.vel[i3 + 1] = vy;
    this.vel[i3 + 2] = vz;
    this.base[i3] = c.r;
    this.base[i3 + 1] = c.g;
    this.base[i3 + 2] = c.b;
    this.col[i3] = c.r;
    this.col[i3 + 1] = c.g;
    this.col[i3 + 2] = c.b;
    this.size[i] = size;
    if (streak <= 0) {
      this.linePos[i6 + 1] = -9999;
      this.linePos[i6 + 4] = -9999;
      this.lineCol[i6] = this.lineCol[i6 + 1] = this.lineCol[i6 + 2] = 0;
      this.lineCol[i6 + 3] = this.lineCol[i6 + 4] = this.lineCol[i6 + 5] = 0;
    }
    this.life[i] = life;
    this.maxLife[i] = life;
    this.drag[i] = drag;
    this.grav[i] = grav;
    this.baseSize[i] = size;
    this.streak[i] = streak;
    this.flags[i] = flags;
    this.timer[i] = timer;
    return i;
  }

  _computeForwardFanSite(angleRad, dist) {
    const ca = Math.cos(angleRad);
    const sa = Math.sin(angleRad);
    const dirX = this._camFwd.x * ca + this._camRight.x * sa;
    const dirZ = this._camFwd.z * ca + this._camRight.z * sa;
    return new THREE.Vector3(this._camPos.x + dirX * dist, 0.6, this._camPos.z + dirZ * dist);
  }

  _pickShowTrajectory(big = false) {
    const roll = Math.random();
    if (roll < 0.62) {
      // 1) 前景高空剧场扇面：位于镜头前方 60..118m，绽放高度全面拔高至 35..66m（远高于圣树与摩天轮！）
      const ang = (Math.random() - 0.5) * 1.55;
      const dist = 60 + Math.random() * 58;
      const site = this._computeForwardFanSite(ang, dist);
      const targetY = (big ? 50 : 35) + Math.random() * 24;
      return { site, targetY };
    }
    if (roll < 0.86 && this.launchSites.length > 0) {
      // 2) 全园环绕高空礼花：环绕圣树与巨型游乐设施上空 38..68m 绽放
      const s = this.launchSites[(Math.random() * this.launchSites.length) | 0].clone();
      const targetY = (big ? 52 : 38) + Math.random() * 24;
      return { site: s, targetY };
    }
    // 3) 云霄巨型锦冠主礼花：高达 54..82m 直入北极光天幕，气势磅礴！
    const a = Math.random() * Math.PI * 2;
    const r = 28 + Math.random() * 52;
    return {
      site: new THREE.Vector3(Math.cos(a) * r, 0.6, Math.sin(a) * r),
      targetY: 54 + Math.random() * 28,
    };
  }

  launchShell(site = null, style = null, big = false, explicitTargetY = null) {
    let s = site;
    let h = explicitTargetY;
    if (!s || h === null) {
      const picked = this._pickShowTrajectory(big);
      if (!s) s = picked.site;
      if (h === null) h = picked.targetY;
    }
    const T = 1.42 + Math.random() * 0.48 + (big ? 0.24 : 0);
    const g = 9.0;
    const dx = (Math.random() - 0.5) * 6.5;
    const dz = (Math.random() - 0.5) * 6.5;
    const st = style === null ? (Math.random() * 11) | 0 : style % 11;

    this.shells.push({
      x: s.x,
      y: s.y + 0.3,
      z: s.z,
      vx: dx / T,
      vy: (h - s.y + 0.5 * g * T * T) / T,
      vz: dz / T,
      age: 0,
      fuse: T,
      style: st,
      palette: (Math.random() * PALETTES.length) | 0,
      big,
      spark: 0,
    });

    for (let k = 0; k < 10; k++) {
      this._alloc(
        s.x,
        s.y + 0.35,
        s.z,
        (Math.random() - 0.5) * 2.6,
        3.2 + Math.random() * 4.5,
        (Math.random() - 0.5) * 2.6,
        GOLD,
        0.22,
        0.32 + Math.random() * 0.18,
        0.9,
        9,
        0.03
      );
    }
    this._sndLaunch(this._camPos.distanceTo(s), Math.random() < 0.24, T);
  }

  // ======================================================================
  // 11 种高颜值礼花绽放算法
  // ======================================================================
  _sphere(x, y, z, n, speed, jitter, colors, size, life, drag, grav, streak, flags) {
    const ga = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < n; i++) {
      const yy = 1 - (i / Math.max(1, n - 1)) * 2;
      const r = Math.sqrt(Math.max(0, 1 - yy * yy));
      const th = ga * i + Math.random() * 0.14;
      const sp = speed * (1 + (Math.random() - 0.5) * jitter);
      const c = colors[i % colors.length];
      this._alloc(
        x,
        y,
        z,
        Math.cos(th) * r * sp,
        yy * sp,
        Math.sin(th) * r * sp,
        c,
        size * (0.85 + Math.random() * 0.32),
        life * (0.85 + Math.random() * 0.3),
        drag,
        grav,
        streak,
        flags
      );
    }
  }

  _planar(x, y, z, pts, speed, c, size, life, drag, grav, streak, flags = F_TWINKLE) {
    const R = this._camRight;
    for (const [px, py] of pts) {
      const sp = speed * (0.96 + Math.random() * 0.08);
      this._alloc(x, y, z, R.x * px * sp, py * sp, R.z * px * sp, c, size, life, drag, grav, streak, flags);
    }
  }

  _flash(x, y, z, c, big) {
    const f = this.flashes[this.flashIdx];
    this.flashIdx = (this.flashIdx + 1) % this.flashes.length;
    f.light.color.copy(c);
    f.light.position.set(x, y, z);
    f.dur = big ? 1.05 : 0.78;
    f.t = f.dur;
    f.peak = big ? 10.5 : 6.2;
    this.skyGlowColor.copy(c);
  }

  _explode(sh) {
    const { x, y, z } = sh;
    const P = PALETTES[sh.palette];
    const big = sh.big;
    const k = big ? 1.58 : 1.24;
    this._flash(x, y, z, P[0], big);
    this._sndBoom(this._camPos.distanceTo(this._v.set(x, y, z)), big, sh.style === 6);

    // 柔和亮芯点缀
    this._sphere(x, y, z, 22, 5.8, 0.7, [WHITE], 1.15, 0.22, 0.9, 0, 0.02, 0);

    switch (sh.style) {
      case 0: // 饱满牡丹
        this._sphere(x, y, z, Math.round(280 * k), 22 * k, 0.14, P, 0.82, 2.05, 0.962, 3.8, 0.075, Math.random() < 0.55 ? F_TWINKLE : 0);
        break;
      case 1: // 拉丝流金菊花
        this._sphere(x, y, z, Math.round(220 * k), 24 * k, 0.1, P, 0.76, 2.25, 0.962, 4.0, 0.16, F_SPARK);
        break;
      case 2: // 皇家金色长垂柳
        this._sphere(x, y, z, Math.round(180 * k), 19 * k, 0.16, [GOLD, hex(0xffe49e)], 0.74, 3.4, 0.954, 5.8, 0.22, F_SPARK | F_TWINKLE);
        break;
      case 3: {
        // 极光双层斜星环 + 牡丹芯
        const tilt = new THREE.Euler((Math.random() - 0.5) * 1.1, Math.random() * Math.PI, (Math.random() - 0.5) * 1.1);
        const m = new THREE.Matrix4().makeRotationFromEuler(tilt);
        const v = new THREE.Vector3();
        const n = Math.round(140 * k);
        for (let i = 0; i < n; i++) {
          const a = (i / n) * Math.PI * 2;
          v.set(Math.cos(a), 0, Math.sin(a)).applyMatrix4(m).multiplyScalar(21 * k);
          this._alloc(x, y, z, v.x, v.y, v.z, P[0], 0.88, 2.0, 0.962, 3.0, 0.08, F_TWINKLE);
        }
        this._sphere(x, y, z, 85, 11, 0.28, [P[1] || WHITE], 0.72, 1.65, 0.956, 2.8, 0.05, 0);
        break;
      }
      case 4: {
        // 十字四裂礼花
        const cnt = Math.round(42 * k);
        this._sphere(x, y, z, cnt, 19 * k, 0.1, P, 0.92, 0.82, 0.96, 2.8, 0.1, F_CROSSETTE);
        for (let i = this.cursor - cnt; i < this.cursor; i++) {
          const j = (i + MAX_STARS) % MAX_STARS;
          this.timer[j] = 0.52 + Math.random() * 0.15;
        }
        break;
      }
      case 5: {
        // 黄金棕榈树
        const arms = 12;
        for (let i = 0; i < arms; i++) {
          const th = (i / arms) * Math.PI * 2 + Math.random() * 0.18;
          const up = 0.28 + Math.random() * 0.55;
          const r = Math.sqrt(Math.max(0, 1 - up * up));
          this._alloc(x, y, z, Math.cos(th) * r * 22 * k, up * 22 * k, Math.sin(th) * r * 22 * k, GOLD, 1.25, 2.45, 0.958, 4.8, 0.2, F_SPARK);
        }
        this._sphere(x, y, z, 75, 12, 0.35, P, 0.68, 1.6, 0.955, 3.2, 0.06, 0);
        break;
      }
      case 6: // 银白碎钻星雨
        this._sphere(x, y, z, Math.round(320 * k), 17 * k, 0.75, [WHITE, P[0], hex(0xdbeafe)], 0.65, 2.35, 0.956, 2.8, 0.04, F_GLITTER);
        break;
      case 7: {
        // 绯红浪漫爱心
        const pts = [];
        const n = 108;
        for (let i = 0; i < n; i++) {
          const t = (i / n) * Math.PI * 2;
          const hx = 16 * Math.pow(Math.sin(t), 3);
          const hy = 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t);
          pts.push([hx / 16, hy / 16]);
        }
        this._planar(x, y, z, pts, 18 * k, hex(0xff3b72), 0.92, 2.15, 0.958, 1.5, 0.06);
        this._sphere(x, y, z, 55, 6, 0.4, [hex(0xffd6e4)], 0.65, 1.5, 0.95, 1.5, 0.02, F_TWINKLE);
        break;
      }
      case 8: {
        // 璀璨圣诞五角星
        const pts = [];
        const verts = [];
        for (let i = 0; i < 10; i++) {
          const a = Math.PI / 2 + (i * Math.PI) / 5;
          const r = i % 2 === 0 ? 1 : 0.42;
          verts.push([Math.cos(a) * r, Math.sin(a) * r]);
        }
        for (let i = 0; i < 10; i++) {
          const [ax, ay] = verts[i];
          const [bx, by] = verts[(i + 1) % 10];
          for (let s = 0; s < 12; s++) {
            const t = s / 12;
            pts.push([ax + (bx - ax) * t, ay + (by - ay) * t]);
          }
        }
        this._planar(x, y, z, pts, 19 * k, hex(0xffd447), 0.9, 2.15, 0.958, 1.5, 0.06);
        break;
      }
      case 9: // 双层撞色牡丹球
        this._sphere(x, y, z, 110, 11 * k, 0.12, [P[1] || WHITE], 0.75, 1.85, 0.958, 3.2, 0.05, 0);
        this._sphere(x, y, z, Math.round(230 * k), 23 * k, 0.08, [P[0]], 0.86, 2.15, 0.962, 3.8, 0.09, F_TWINKLE);
        break;
      default: {
        // 子母七彩连环礼花
        this._sphere(x, y, z, 110, 16 * k, 0.15, [GOLD], 0.72, 1.2, 0.95, 3.2, 0.08, 0);
        const n = 6;
        for (let i = 0; i < n; i++) {
          const th = (i / n) * Math.PI * 2;
          const idx = this._alloc(x, y, z, Math.cos(th) * 14, 3 + Math.random() * 5, Math.sin(th) * 14, WHITE, 0.95, 1.15, 0.95, 3.8, 0.09, F_SUBBURST);
          this.timer[idx] = 0.55 + Math.random() * 0.22;
          this.phase[idx] = (sh.palette + i) % PALETTES.length;
        }
        break;
      }
    }
  }

  _subBurst(i) {
    const i3 = i * 3;
    const P = PALETTES[(this.phase[i] | 0) % PALETTES.length];
    const x = this.pos[i3];
    const y = this.pos[i3 + 1];
    const z = this.pos[i3 + 2];
    this._sphere(x, y, z, 85, 13, 0.15, P, 0.72, 1.45, 0.955, 3.2, 0.07, F_TWINKLE);
    this._flash(x, y, z, P[0], false);
    this._sndBoom(this._camPos.distanceTo(this._v.set(x, y, z)) + 6, false, false);
  }

  _crossette(i) {
    const i3 = i * 3;
    const c = { r: this.base[i3], g: this.base[i3 + 1], b: this.base[i3 + 2] };
    const vx = this.vel[i3];
    const vz = this.vel[i3 + 2];
    const hl = Math.hypot(vx, vz) || 1;
    const fx = vx / hl;
    const fz = vz / hl;
    const dirs = [
      [fx, 0.18, fz],
      [-fx, 0.18, -fz],
      [-fz, 0.55, fx],
      [fz, -0.35, -fx],
    ];
    for (const [dx, dy, dz] of dirs) {
      this._alloc(this.pos[i3], this.pos[i3 + 1], this.pos[i3 + 2], dx * 11 + vx * 0.28, dy * 11, dz * 11 + vz * 0.28, c, 0.72, 1.2, 0.955, 3.6, 0.1, F_TWINKLE);
    }
  }

  // ======================================================================
  // 主循环更新
  // ======================================================================
  update(dt, elapsed, camera) {
    this.clockT += dt;
    if (camera) {
      this._camPos.copy(camera.position);
      camera.getWorldDirection(this._camFwd);
      this._camFwd.y = 0;
      if (this._camFwd.lengthSq() < 1e-4) this._camFwd.set(0, 0, -1);
      this._camFwd.normalize();
      this._camRight.set(-this._camFwd.z, 0, this._camFwd.x);
      this.starMat.uniforms.uScale.value =
        this.viewportHeight / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) * 0.5));
    }

    // 1) 持续烟花秀编排：单发连绵 + 扇面齐射 + 锦冠高潮波
    if (this.showActive) {
      if (this.clockT >= this.nextLaunch) {
        this.launchShell();
        if (Math.random() < 0.48) this.launchShell();
        this.nextLaunch = this.clockT + 0.22 + Math.random() * 0.26;
      }
      if (this.clockT >= this.nextSalvo) {
        const style = (Math.random() * 11) | 0;
        const n = 7 + ((Math.random() * 4) | 0);
        for (let i = 0; i < n; i++) {
          const frac = i / (n - 1) - 0.5;
          this.pending.push({
            t: this.clockT + i * 0.11,
            fn: () => {
              const site = this._computeForwardFanSite(frac * 1.32, 66 + (i % 2) * 20);
              this.launchShell(site, (style + (i % 2)) % 11, i % 3 === 1, 38 + Math.abs(frac) * 16 + (i % 3) * 7);
            },
          });
        }
        this.nextSalvo = this.clockT + 6.2 + Math.random() * 3.5;
      }
      if (this.clockT >= this.nextFinale) {
        for (let i = 0; i < 16; i++) {
          this.pending.push({
            t: this.clockT + i * 0.1,
            fn: () => this.launchShell(null, null, true),
          });
        }
        this.nextFinale = this.clockT + 19 + Math.random() * 6;
      }
    }

    for (let i = this.pending.length - 1; i >= 0; i--) {
      if (this.clockT >= this.pending[i].t) {
        const p = this.pending[i];
        this.pending.splice(i, 1);
        if (this.showActive) p.fn();
      }
    }

    // 2) 升空礼花弹与螺旋金尾
    for (let i = this.shells.length - 1; i >= 0; i--) {
      const sh = this.shells[i];
      sh.age += dt;
      sh.vy -= 9.0 * dt;
      sh.x += sh.vx * dt;
      sh.y += sh.vy * dt;
      sh.z += sh.vz * dt;
      sh.spark -= dt;
      if (sh.spark <= 0) {
        sh.spark = 0.014;
        this._alloc(
          sh.x,
          sh.y,
          sh.z,
          (Math.random() - 0.5) * 1.1,
          -1.2 - Math.random(),
          (Math.random() - 0.5) * 1.1,
          GOLD,
          0.42,
          0.38 + Math.random() * 0.22,
          0.93,
          2.8,
          0.05
        );
      }
      if (sh.age >= sh.fuse) {
        this._explode(sh);
        this.shells.splice(i, 1);
      }
    }

    // 空闲短路：烟花未开启且无残留粒子/礼花弹时，零循环直接返回并将 drawRange 置 0（零 GPU 顶点空转！）
    if (!this.showActive && this.shells.length === 0 && this.activeStarCount === 0 && !this.buffersDirty) {
      if (this.points.geometry.drawRange.count !== 0) {
        this.points.geometry.setDrawRange(0, 0);
        this.lines.geometry.setDrawRange(0, 0);
        this._drawCap = 0;
        this.cursor = 0;
      }
      return;
    }

    // 3) 仅对紧凑存活列表中的粒子做动力学与流光拖尾更新（避免扫描全部空闲槽位！）
    const pos = this.pos;
    const vel = this.vel;
    const col = this.col;
    const lp = this.linePos;
    const lc = this.lineCol;
    let sparkBudget = 220;
    const f60 = dt * 60;
    let maxAliveIdx = -1;

    // 倒序遍历当前帧已有的存活粒子（新衍生出的火星将在下一帧平滑接续）
    for (let k = this.activeStarCount - 1; k >= 0; k--) {
      const i = this.activeIndices[k];
      const i3 = i * 3;
      const i6 = i * 6;
      this.life[i] -= dt;
      this._markDirtySlot(i);

      if (this.life[i] <= 0) {
        this.life[i] = 0;
        this.size[i] = 0;
        pos[i3 + 1] = -9999;
        lp[i6 + 1] = -9999;
        lp[i6 + 4] = -9999;
        col[i3] = col[i3 + 1] = col[i3 + 2] = 0;
        lc[i6] = lc[i6 + 1] = lc[i6 + 2] = lc[i6 + 3] = lc[i6 + 4] = lc[i6 + 5] = 0;
        this.inActive[i] = 0;
        const lastIdx = this.activeIndices[--this.activeStarCount];
        this.activeIndices[k] = lastIdx;
        continue;
      }

      if (i > maxAliveIdx) maxAliveIdx = i;
      const fl = this.flags[i];
      const dk = Math.pow(this.drag[i], f60);
      vel[i3] *= dk;
      vel[i3 + 1] = vel[i3 + 1] * dk - this.grav[i] * dt;
      vel[i3 + 2] *= dk;
      pos[i3] += vel[i3] * dt;
      pos[i3 + 1] += vel[i3 + 1] * dt;
      pos[i3 + 2] += vel[i3 + 2] * dt;

      const t = this.life[i] / this.maxLife[i];
      let bright = t > 0.86 ? 1.0 + (t - 0.86) * 2.4 : Math.pow(t / 0.86, 0.58);
      if (fl & F_TWINKLE && t < 0.45) bright *= Math.sin(this.phase[i] + elapsed * 32) > 0.08 ? 1.25 : 0.14;
      if (fl & F_GLITTER) bright *= Math.random() < 0.36 ? 1.45 : 0.18;
      const b = bright * 1.35;
      col[i3] = this.base[i3] * b;
      col[i3 + 1] = this.base[i3 + 1] * b;
      col[i3 + 2] = this.base[i3 + 2] * b;
      this.size[i] = this.baseSize[i] * (0.55 + 0.52 * Math.min(1.15, bright));

      const s = this.streak[i];
      if (s > 0) {
        lp[i6] = pos[i3];
        lp[i6 + 1] = pos[i3 + 1];
        lp[i6 + 2] = pos[i3 + 2];
        lp[i6 + 3] = pos[i3] - vel[i3] * s;
        lp[i6 + 4] = pos[i3 + 1] - vel[i3 + 1] * s;
        lp[i6 + 5] = pos[i3 + 2] - vel[i3 + 2] * s;
        lc[i6] = col[i3] * 0.9;
        lc[i6 + 1] = col[i3 + 1] * 0.9;
        lc[i6 + 2] = col[i3 + 2] * 0.9;
        lc[i6 + 3] = col[i3] * 0.08;
        lc[i6 + 4] = col[i3 + 1] * 0.08;
        lc[i6 + 5] = col[i3 + 2] * 0.08;
      } else {
        lp[i6 + 1] = -9999;
        lp[i6 + 4] = -9999;
      }

      if (fl & F_SPARK && sparkBudget > 0) {
        this.timer[i] -= dt;
        if (this.timer[i] <= 0) {
          this.timer[i] = 0.056 + Math.random() * 0.045;
          sparkBudget--;
          const spIdx = this._alloc(
            pos[i3],
            pos[i3 + 1],
            pos[i3 + 2],
            vel[i3] * 0.08 + (Math.random() - 0.5) * 0.8,
            vel[i3 + 1] * 0.08 - 0.5,
            vel[i3 + 2] * 0.08 + (Math.random() - 0.5) * 0.8,
            GOLD,
            0.34,
            0.48 + Math.random() * 0.45,
            0.92,
            2.4,
            0,
            Math.random() < 0.5 ? F_TWINKLE : 0
          );
          if (spIdx > maxAliveIdx) maxAliveIdx = spIdx;
        }
      } else if (fl & (F_CROSSETTE | F_SUBBURST)) {
        this.timer[i] -= dt;
        if (this.timer[i] <= 0) {
          if (fl & F_CROSSETTE) this._crossette(i);
          else this._subBurst(i);
          this.life[i] = 0.001;
          this.flags[i] = 0;
        }
      }
    }

    if (this.buffersDirty && this._dirtyMax >= this._dirtyMin) {
      const minI = this._dirtyMin;
      const cnt = this._dirtyMax - minI + 1;
      const applyRange = (attr, stride) => {
        if (typeof attr.clearUpdateRanges === 'function') {
          attr.clearUpdateRanges();
          attr.addUpdateRange(minI * stride, cnt * stride);
        } else if (attr.updateRange) {
          attr.updateRange.offset = minI * stride;
          attr.updateRange.count = cnt * stride;
        }
        attr.needsUpdate = true;
      };
      const pg = this.points.geometry.attributes;
      applyRange(pg.position, 3);
      applyRange(pg.aColor, 3);
      applyRange(pg.aSize, 1);
      const lg = this.lines.geometry.attributes;
      applyRange(lg.position, 6);
      applyRange(lg.color, 6);

      const drawCount = this.activeStarCount > 0 ? Math.max(maxAliveIdx + 1, this._drawCap) : 0;
      this.points.geometry.setDrawRange(0, drawCount);
      this.lines.geometry.setDrawRange(0, drawCount * 2);
      if (drawCount === 0) {
        this._drawCap = 0;
        this.cursor = 0;
      }

      this._dirtyMin = MAX_STARS;
      this._dirtyMax = -1;
      this.buffersDirty = false;
    }

    // 4) 柔和夜空环境微光衰减
    let glow = 0;
    for (const f of this.flashes) {
      if (f.t > 0) {
        f.t = Math.max(0, f.t - dt);
        const r = f.t / f.dur;
        f.light.intensity = Math.max(0.001, f.peak * r * r);
        glow += r * r;
      } else {
        f.light.intensity = 0.001;
      }
    }
    this.skyGlow.color.copy(this.skyGlowColor);
    this.skyGlow.intensity = Math.max(0.001, Math.min(0.16, glow * 0.07));
  }
}
