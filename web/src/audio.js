/**
 * 全局共享单实例 Web Audio 引擎 (audio.js v36.4)
 * - 全局复用唯一 AudioContext，支持桌面端零延迟自动开播 + 浏览器任意交互瞬时无感解锁；
 * - 包含：
 *   1. 圣诞经典金曲八音盒与温暖弦乐垫联奏（《We Wish You a Merry Christmas》+《Jingle Bells》+《Silent Night》），默认自动开启；
 *   2. 星核创世开场动画五幕交响音效（星核觉醒低频暖流、星钻点火竖琴滑音、五旋臂星盘银铃、七层圣树螺旋凝结琶音、树巅星冠点亮圣咏和弦）与全园粒子展开潮汐音；
 *   3. 1034m 极光巨龙过山车实时链条棘轮/俯冲呼啸风声/加速光环音爆、雪橇铜铃、音阶戳泡泡音与星愿盲盒竖琴琶音。
 */
let _sharedAudioCtx = null;
const _resumeListeners = new Set();

export function onAudioContextRunning(cb) {
  if (typeof cb !== 'function') return;
  if (_sharedAudioCtx && _sharedAudioCtx.state === 'running') {
    try {
      cb(_sharedAudioCtx);
    } catch (_e) {}
    return;
  }
  _resumeListeners.add(cb);
}

function _notifyIfRunning() {
  if (_sharedAudioCtx && _sharedAudioCtx.state === 'running' && _resumeListeners.size > 0) {
    const list = [..._resumeListeners];
    _resumeListeners.clear();
    for (const fn of list) {
      try {
        fn(_sharedAudioCtx);
      } catch (_e) {}
    }
  }
}

export function getSharedAudioContext() {
  if (!_sharedAudioCtx) {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return null;
    try {
      _sharedAudioCtx = new AudioCtx();
      _sharedAudioCtx.addEventListener('statechange', _notifyIfRunning);
    } catch (_e) {
      return null;
    }
  }
  if (_sharedAudioCtx.state === 'suspended') {
    _sharedAudioCtx
      .resume()
      .then(_notifyIfRunning)
      .catch(() => {});
  } else if (_sharedAudioCtx.state === 'running') {
    _notifyIfRunning();
  }
  return _sharedAudioCtx;
}

const _unlockEvents = ['pointerdown', 'pointerup', 'click', 'touchstart', 'keydown', 'wheel'];
const _unlockAudioHandler = () => {
  const ctx = getSharedAudioContext();
  if (ctx && ctx.state === 'running') {
    for (const ev of _unlockEvents) {
      window.removeEventListener(ev, _unlockAudioHandler, true);
    }
  }
};
for (const ev of _unlockEvents) {
  window.addEventListener(ev, _unlockAudioHandler, { capture: true, passive: true });
}

const PENTATONIC_SCALE = [
  523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.66, 1318.51, 1567.98, 1760.0,
];

export class CelestaMusicBox {
  constructor() {
    this.ctx = null;
    this.isPlaying = false;
    this._activeLoopRunning = false;
    this.timerId = null;
    this.stepIdx = 0;
    this.masterGain = null;
    this.musicBusGain = null;
    this.sfxBusGain = null;
    this._introDucked = false;

    const N = {
      G3: 196.00, A3: 220.00, B3: 246.94,
      C4: 261.63, D4: 293.66, E4: 329.63, F4: 349.23, Fs4: 369.99, G4: 392.00, A4: 440.00, B4: 493.88,
      C5: 523.25, Cs5: 554.37, D5: 587.33, E5: 659.25, F5: 698.46, Fs5: 739.99, G5: 783.99, A5: 880.00, B5: 987.77,
      C6: 1046.50, D6: 1174.66, E6: 1318.51, REST: 0,
    };

    // [主旋律, 温暖和声/低音, 拍数, 装饰银铃标记(0/1)] —— 三首经典圣诞颂歌无缝联奏：
    // 1) 《We Wish You a Merry Christmas》(欢快迎宾开场)
    // 2) 《Jingle Bells 铃儿响叮当》(经典副歌 + 清脆雪橇铃)
    // 3) 《Silent Night 平安夜》(极光星空梦幻段落)
    this.score = [
      // === Part 1: We Wish You a Merry Christmas ===
      [N.D5, N.G4, 1, 0],
      [N.G5, N.B4, 1, 1], [N.G5, 0, 0.5, 0], [N.A5, 0, 0.5, 0], [N.G5, N.D4, 0.5, 0], [N.Fs5, 0, 0.5, 0],
      [N.E5, N.C4, 1, 0], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 1, 0],
      [N.A5, N.F4, 1, 1], [N.A5, 0, 0.5, 0], [N.B5, 0, 0.5, 0], [N.A5, N.Cs5, 0.5, 0], [N.G5, 0, 0.5, 0],
      [N.Fs5, N.D4, 1, 0], [N.D5, N.A4, 1, 0], [N.D5, N.Fs4, 1, 0],
      [N.B5, N.G4, 1, 1], [N.B5, 0, 0.5, 0], [N.C6, 0, 0.5, 0], [N.B5, N.D5, 0.5, 0], [N.A5, 0, 0.5, 0],
      [N.G5, N.E4, 1, 0], [N.E5, N.B4, 1, 0], [N.D5, 0, 0.5, 0], [N.D5, 0, 0.5, 0],
      [N.E5, N.C4, 1, 0], [N.A5, N.D4, 1, 0], [N.Fs5, N.A4, 1, 0],
      [N.G5, N.G4, 2.5, 1], [N.REST, 0, 0.5, 0],

      // === Part 2: Jingle Bells (铃儿响叮当) ===
      [N.E5, N.C4, 1, 1], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 2, 1],
      [N.E5, N.C4, 1, 1], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 2, 1],
      [N.E5, N.C4, 1, 0], [N.G5, N.G4, 1, 0], [N.C5, N.E4, 1.5, 0], [N.D5, 0, 0.5, 0], [N.E5, N.C4, 3.5, 1], [N.REST, 0, 0.5, 0],

      [N.F5, N.F4, 1, 0], [N.F5, N.A4, 1, 0], [N.F5, N.C5, 1.5, 0], [N.F5, 0, 0.5, 0],
      [N.F5, N.C4, 1, 0], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 1, 0], [N.E5, 0, 0.5, 0], [N.E5, 0, 0.5, 0],
      [N.E5, N.G4, 1, 0], [N.D5, N.B4, 1, 0], [N.D5, N.G4, 1, 0], [N.E5, 0, 1, 0], [N.D5, N.G4, 2, 1], [N.G5, N.B4, 2, 1],

      [N.E5, N.C4, 1, 1], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 2, 1],
      [N.E5, N.C4, 1, 1], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 2, 1],
      [N.E5, N.C4, 1, 0], [N.G5, N.G4, 1, 0], [N.C5, N.E4, 1.5, 0], [N.D5, 0, 0.5, 0], [N.E5, N.C4, 3.5, 1], [N.REST, 0, 0.5, 0],

      [N.F5, N.F4, 1, 0], [N.F5, N.A4, 1, 0], [N.F5, N.C5, 1.5, 0], [N.F5, 0, 0.5, 0],
      [N.F5, N.C4, 1, 0], [N.E5, N.G4, 1, 0], [N.E5, N.C5, 1, 0], [N.E5, 0, 1, 0],
      [N.G5, N.G4, 1, 1], [N.G5, N.B4, 1, 0], [N.F5, N.D5, 1, 0], [N.D5, N.G4, 1, 0], [N.C5, N.C4, 3.5, 1], [N.REST, 0, 0.5, 0],

      // === Part 3: Silent Night (平安夜极光柔板) ===
      [N.G5, N.C4, 1.5, 0], [N.A5, 0, 0.5, 0], [N.G5, N.E4, 1, 0], [N.E5, N.G4, 3, 1],
      [N.G5, N.C4, 1.5, 0], [N.A5, 0, 0.5, 0], [N.G5, N.E4, 1, 0], [N.E5, N.G4, 3, 1],
      [N.D6, N.G4, 2, 0], [N.D6, N.B4, 1, 0], [N.B5, N.G4, 3, 0],
      [N.C6, N.C4, 2, 0], [N.C6, N.G4, 1, 0], [N.G5, N.E4, 3, 1],
      [N.A5, N.F4, 2, 0], [N.A5, N.C5, 1, 0], [N.C6, N.A4, 1.5, 0], [N.B5, 0, 0.5, 0], [N.A5, N.F4, 1, 0],
      [N.G5, N.C4, 1.5, 0], [N.A5, 0, 0.5, 0], [N.G5, N.E4, 1, 0], [N.E5, N.G4, 3, 0],
      [N.D6, N.G4, 2, 0], [N.D6, N.B4, 1, 0], [N.F5, N.D5, 1.5, 0], [N.D5, 0, 0.5, 0], [N.B4, N.G3, 1, 0],
      [N.C5, N.C4, 3, 1], [N.E5, N.G4, 2.5, 0], [N.REST, 0, 0.5, 0],
    ];
  }

  _ensureContext() {
    const ctx = getSharedAudioContext();
    if (!ctx) return null;
    if (!this.ctx) {
      this.ctx = ctx;
      this.masterGain = ctx.createGain();
      this.masterGain.gain.value = 0.30;

      // 圣诞音乐总线（支持开场动画期间柔和压低衬托开场粒子音效，随后平滑渐强）
      this.musicBusGain = ctx.createGain();
      this.musicBusGain.gain.value = this._introDucked ? 0.66 : 0.92;

      // 交互与开场特效音总线（始终清澈饱满）
      this.sfxBusGain = ctx.createGain();
      this.sfxBusGain.gain.value = 1.0;

      const delay = ctx.createDelay();
      delay.delayTime.value = 0.27;
      const feedback = ctx.createGain();
      feedback.gain.value = 0.32;
      const filter = ctx.createBiquadFilter();
      filter.type = 'lowpass';
      filter.frequency.value = 2750;

      this.musicBusGain.connect(this.masterGain);
      this.sfxBusGain.connect(this.masterGain);

      this.masterGain.connect(ctx.destination);
      this.masterGain.connect(delay);
      delay.connect(filter);
      filter.connect(feedback);
      feedback.connect(delay);
      filter.connect(ctx.destination);

      // 预构建轻盈高频银铃噪声粉尘缓冲 (< 0.2ms)
      const sr = ctx.sampleRate;
      const bellLen = Math.floor(sr * 0.16);
      this._sleighShimmerBuf = ctx.createBuffer(1, bellLen, sr);
      const bd = this._sleighShimmerBuf.getChannelData(0);
      for (let i = 0; i < bellLen; i++) {
        const env = Math.exp(-i / (sr * 0.032));
        bd[i] = (Math.random() * 2 - 1) * env;
      }
    }
    return this.ctx;
  }

  setIntroDuck(ducked) {
    this._introDucked = Boolean(ducked);
    if (this.musicBusGain && this.ctx && this.ctx.state === 'running') {
      this.musicBusGain.gain.setTargetAtTime(this._introDucked ? 0.66 : 0.92, this.ctx.currentTime, 0.35);
    }
  }

  _playCelestaNote(freq, durationSec, volume = 0.45, offsetSec = 0, targetBus = null) {
    if (!freq || !this.ctx || this.ctx.state !== 'running') return;
    const bus = targetBus || this.sfxBusGain || this.masterGain;
    const t0 = this.ctx.currentTime + offsetSec;

    const osc1 = this.ctx.createOscillator();
    const osc2 = this.ctx.createOscillator();
    const gain = this.ctx.createGain();

    osc1.type = 'sine';
    osc1.frequency.setValueAtTime(freq, t0);
    osc2.type = 'triangle';
    osc2.frequency.setValueAtTime(freq * 2.0, t0);

    const g2 = this.ctx.createGain();
    g2.gain.setValueAtTime(0.15, t0);
    g2.gain.exponentialRampToValueAtTime(0.001, t0 + 0.20);

    gain.gain.setValueAtTime(0.001, t0);
    gain.gain.linearRampToValueAtTime(volume, t0 + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0008, t0 + Math.max(0.68, durationSec * 1.48));

    osc1.connect(gain);
    osc2.connect(g2);
    g2.connect(gain);
    gain.connect(bus);

    osc1.start(t0);
    osc2.start(t0);
    const stopAt = t0 + Math.max(0.74, durationSec * 1.55);
    osc1.stop(stopAt);
    osc2.stop(stopAt);
  }

  _playWarmPadNote(freq, durationSec, volume = 0.14, offsetSec = 0, targetBus = null) {
    if (!freq || !this.ctx || this.ctx.state !== 'running') return;
    const bus = targetBus || this.musicBusGain || this.masterGain;
    const t0 = this.ctx.currentTime + offsetSec;

    const osc = this.ctx.createOscillator();
    const lp = this.ctx.createBiquadFilter();
    const gain = this.ctx.createGain();

    osc.type = 'triangle';
    osc.frequency.setValueAtTime(freq, t0);
    lp.type = 'lowpass';
    lp.frequency.setValueAtTime(Math.min(1800, freq * 3.2), t0);

    const hold = Math.max(0.65, durationSec * 1.45);
    gain.gain.setValueAtTime(0.0008, t0);
    gain.gain.linearRampToValueAtTime(volume, t0 + 0.08);
    gain.gain.exponentialRampToValueAtTime(0.0008, t0 + hold);

    osc.connect(lp);
    lp.connect(gain);
    gain.connect(bus);

    osc.start(t0);
    osc.stop(t0 + hold + 0.06);
  }

  _playSoftJingleShake(volume = 0.09, offsetSec = 0, targetBus = null) {
    if (!this.ctx || this.ctx.state !== 'running' || !this._sleighShimmerBuf) return;
    const bus = targetBus || this.musicBusGain || this.masterGain;
    const t0 = this.ctx.currentTime + offsetSec;

    const src = this.ctx.createBufferSource();
    src.buffer = this._sleighShimmerBuf;
    const bp = this.ctx.createBiquadFilter();
    bp.type = 'bandpass';
    bp.frequency.setValueAtTime(4800, t0);
    bp.Q.setValueAtTime(2.6, t0);

    const g = this.ctx.createGain();
    g.gain.setValueAtTime(volume, t0);
    src.connect(bp);
    bp.connect(g);
    g.connect(bus);
    src.start(t0);

    // 叠加两枚微晶高频铜铃泛音
    this._playCelestaNote(2637.02, 0.14, volume * 0.65, offsetSec, bus);
    this._playCelestaNote(3135.96, 0.14, volume * 0.55, offsetSec + 0.035, bus);
  }

  /**
   * 星核创世开场动画 & 万粒星尘全园展开专属电影级音效组
   */
  playGenesisOpeningSFX(cueName) {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const bus = this.sfxBusGain || this.masterGain;
    const now = this.ctx.currentTime;

    if (cueName === 'seed_awaken') {
      // 0.06s：深邃极光暖流低频涌动 + 晶莹星尘风铃
      this._playWarmPadNote(130.81, 1.8, 0.24, 0, bus);
      this._playWarmPadNote(196.00, 1.8, 0.18, 0.05, bus);
      const dust = [1046.5, 1318.51, 1567.98, 1975.53];
      for (let i = 0; i < dust.length; i++) {
        this._playCelestaNote(dust[i], 0.55, 0.16, 0.08 + i * 0.075, bus);
      }
    } else if (cueName === 'star_burst') {
      // 0.65s：星核爆燃点火 + 璀璨水晶竖琴上行滑音 + 柔和星风扫频
      const sweepOsc = this.ctx.createOscillator();
      const sweepGain = this.ctx.createGain();
      sweepOsc.type = 'sine';
      sweepOsc.frequency.setValueAtTime(185, now);
      sweepOsc.frequency.exponentialRampToValueAtTime(880, now + 0.42);
      sweepGain.gain.setValueAtTime(0.001, now);
      sweepGain.gain.linearRampToValueAtTime(0.24, now + 0.04);
      sweepGain.gain.exponentialRampToValueAtTime(0.0008, now + 0.62);
      sweepOsc.connect(sweepGain);
      sweepGain.connect(bus);
      sweepOsc.start(now);
      sweepOsc.stop(now + 0.66);

      const harp = [523.25, 659.25, 783.99, 987.77, 1046.5, 1318.51, 1567.98, 2093.0];
      for (let i = 0; i < harp.length; i++) {
        this._playCelestaNote(harp[i], 0.72, 0.26, i * 0.048, bus);
      }
      this._playSoftJingleShake(0.14, 0.12, bus);
    } else if (cueName === 'galaxy_swirl') {
      // 2.15s：五旋臂银河星盘舒展旋转银铃与星光涟漪
      this._playWarmPadNote(220.0, 1.6, 0.18, 0, bus);
      const swirl = [659.25, 783.99, 987.77, 1174.66, 1567.98];
      for (let i = 0; i < swirl.length; i++) {
        this._playCelestaNote(swirl[i], 0.58, 0.20, i * 0.07, bus);
      }
      this._playSoftJingleShake(0.12, 0.05, bus);
    } else if (cueName && cueName.startsWith('tree_tier_')) {
      // 3.65s ~ 6.35s：七层棱镜圣诞树自下而上螺旋凝结逐级攀升琶音
      const step = Math.max(0, Math.min(3, (parseInt(cueName.split('_').pop(), 10) || 1) - 1));
      const chords = [
        [392.00, 493.88, 587.33, 783.99],
        [440.00, 523.25, 659.25, 880.00],
        [493.88, 587.33, 783.99, 987.77],
        [523.25, 659.25, 783.99, 1046.50, 1318.51],
      ][step];
      for (let i = 0; i < chords.length; i++) {
        this._playCelestaNote(chords[i], 0.55, 0.22, i * 0.052, bus);
      }
      if (step >= 2) this._playSoftJingleShake(0.10, 0.08, bus);
    } else if (cueName === 'crown_blessing') {
      // 7.55s：树巅幻彩星云水晶冠冕点亮 + 雪橇银铃庆典和弦
      this._playWarmPadNote(261.63, 2.2, 0.22, 0, bus);
      this._playWarmPadNote(392.00, 2.2, 0.18, 0.04, bus);
      const grand = [523.25, 659.25, 783.99, 987.77, 1174.66, 1567.98, 2093.0];
      for (let i = 0; i < grand.length; i++) {
        this._playCelestaNote(grand[i], 0.95, 0.28, i * 0.055, bus);
      }
      this._playSoftJingleShake(0.16, 0.06, bus);
      this._playSoftJingleShake(0.15, 0.26, bus);
    } else if (cueName === 'blessing_appear') {
      // 开场结束「圣诞快乐！」星光粒子落笔音效
      const notes = [783.99, 1046.5, 1318.51, 1567.98, 2093.0];
      for (let i = 0; i < notes.length; i++) {
        this._playCelestaNote(notes[i], 0.72, 0.24, i * 0.06, bus);
      }
      this._playSoftJingleShake(0.12, 0.1, bus);
    } else if (cueName === 'world_unfold_wave') {
      // 点击「✨ 展开场景」万粒星尘光潮向外扩散音效
      this._playWarmPadNote(196.00, 2.0, 0.22, 0, bus);
      this._playWarmPadNote(293.66, 2.0, 0.18, 0.05, bus);
      const wave = [523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98, 1975.53];
      for (let i = 0; i < wave.length; i++) {
        this._playCelestaNote(wave[i], 0.82, 0.26, i * 0.055, bus);
      }
      this._playSoftJingleShake(0.16, 0.12, bus);
    }
  }

  playSleighBellBurst() {
    if (!this._ensureContext()) return;
    const bellFreqs = [1318.5, 1567.98, 1975.53, 2637.02];
    for (let idx = 0; idx < bellFreqs.length; idx++) {
      this._playCelestaNote(bellFreqs[idx], 0.32, 0.22, idx * 0.055);
    }
    this._playSoftJingleShake(0.15, 0.02, this.sfxBusGain);
  }

  playBubblePopBurst() {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const baseFreqs = [520, 680, 880, 1120];
    for (let i = 0; i < baseFreqs.length; i++) {
      const t0 = this.ctx.currentTime + i * 0.065;
      const osc = this.ctx.createOscillator();
      const g = this.ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(baseFreqs[i], t0);
      osc.frequency.exponentialRampToValueAtTime(baseFreqs[i] * 1.85, t0 + 0.085);
      g.gain.setValueAtTime(0.001, t0);
      g.gain.linearRampToValueAtTime(0.24, t0 + 0.012);
      g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.11);
      osc.connect(g);
      g.connect(this.sfxBusGain || this.masterGain);
      osc.start(t0);
      osc.stop(t0 + 0.12);
    }
  }

  playComboBubblePop(combo = 1) {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const base = PENTATONIC_SCALE[(Math.max(1, combo) - 1) % PENTATONIC_SCALE.length];
    const t0 = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(base * 0.85, t0);
    osc.frequency.exponentialRampToValueAtTime(base * 1.92, t0 + 0.09);
    g.gain.setValueAtTime(0.001, t0);
    g.gain.linearRampToValueAtTime(0.30, t0 + 0.01);
    g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.13);
    osc.connect(g);
    g.connect(this.sfxBusGain || this.masterGain);
    osc.start(t0);
    osc.stop(t0 + 0.14);
  }

  playSnowballThrow() {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const t0 = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(390, t0);
    osc.frequency.exponentialRampToValueAtTime(155, t0 + 0.11);
    g.gain.setValueAtTime(0.001, t0);
    g.gain.linearRampToValueAtTime(0.18, t0 + 0.015);
    g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.12);
    osc.connect(g);
    g.connect(this.sfxBusGain || this.masterGain);
    osc.start(t0);
    osc.stop(t0 + 0.13);
  }

  playSnowballHit(combo = 1, isBell = false) {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const idx = (Math.max(1, combo) - 1) % PENTATONIC_SCALE.length;
    const f1 = PENTATONIC_SCALE[idx];
    this._playCelestaNote(f1, isBell ? 0.55 : 0.28, isBell ? 0.36 : 0.24, 0);
    if (isBell) {
      this._playCelestaNote(f1 * 1.5, 0.55, 0.24, 0.045);
    }
  }

  playGiftCollect(collectedCount = 1) {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const notes =
      collectedCount % 4 === 0
        ? [523.25, 659.25, 783.99, 1046.5, 1318.51, 1567.98]
        : [659.25, 783.99, 1046.5, 1318.51];
    for (let i = 0; i < notes.length; i++) {
      this._playCelestaNote(notes[i], 0.45, 0.28, i * 0.055);
    }
  }

  playLanternWishChime() {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const chime = [783.99, 987.77, 1174.66, 1567.98];
    for (let i = 0; i < chime.length; i++) {
      this._playCelestaNote(chime[i], 0.65, 0.24, i * 0.08);
    }
  }

  _ensureCoasterWindRig() {
    if (!this._ensureContext() || this.ctx.state !== 'running') return false;
    if (this._coasterWindGain) return true;

    const sr = this.ctx.sampleRate;
    const len = sr * 2;
    const buf = this.ctx.createBuffer(1, len, sr);
    const data = buf.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < len; i++) {
      const white = Math.random() * 2 - 1;
      b0 = 0.99765 * b0 + white * 0.099046;
      b1 = 0.96300 * b1 + white * 0.296516;
      b2 = 0.57000 * b2 + white * 1.052691;
      data[i] = (b0 + b1 + b2 + white * 0.1848) * 0.12;
    }

    const src = this.ctx.createBufferSource();
    src.buffer = buf;
    src.loop = true;

    const filter = this.ctx.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.value = 320;
    filter.Q.value = 0.85;

    const gain = this.ctx.createGain();
    gain.gain.value = 0.0;

    src.connect(filter);
    filter.connect(gain);
    gain.connect(this.ctx.destination);
    src.start();

    this._coasterWindFilter = filter;
    this._coasterWindGain = gain;
    this._chainClickAcc = 0;
    return true;
  }

  playChainLiftClick() {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const t0 = this.ctx.currentTime;
    const osc = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(920, t0);
    osc.frequency.exponentialRampToValueAtTime(240, t0 + 0.032);
    g.gain.setValueAtTime(0.001, t0);
    g.gain.linearRampToValueAtTime(0.055, t0 + 0.004);
    g.gain.exponentialRampToValueAtTime(0.0008, t0 + 0.038);
    osc.connect(g);
    g.connect(this.ctx.destination);
    osc.start(t0);
    osc.stop(t0 + 0.042);
  }

  playBoosterRingWhoosh(ringIndex = 0) {
    if (!this._ensureContext() || this.ctx.state !== 'running') return;
    const t0 = this.ctx.currentTime;
    const baseFreq = [523.25, 659.25, 783.99, 1046.5][ringIndex % 4];
    const osc = this.ctx.createOscillator();
    const g = this.ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(baseFreq * 0.65, t0);
    osc.frequency.exponentialRampToValueAtTime(baseFreq * 2.1, t0 + 0.18);
    g.gain.setValueAtTime(0.001, t0);
    g.gain.linearRampToValueAtTime(0.18, t0 + 0.03);
    g.gain.exponentialRampToValueAtTime(0.001, t0 + 0.24);
    osc.connect(g);
    g.connect(this.sfxBusGain || this.masterGain);
    osc.start(t0);
    osc.stop(t0 + 0.26);
    this._playCelestaNote(baseFreq * 2.0, 0.35, 0.20, 0.02);
  }

  updateCoasterRideAudio(isRidingCoaster, speedMps, zoneCode, dt) {
    if (!isRidingCoaster) {
      if (this._coasterWindGain && this.ctx && this.ctx.state === 'running') {
        this._coasterWindGain.gain.setTargetAtTime(0.0, this.ctx.currentTime, 0.08);
      }
      return;
    }
    if (!this._ensureCoasterWindRig()) return;

    const normSpd = Math.min(1.0, Math.max(0.0, (speedMps - 6.0) / 29.0));
    const cavernBoost = zoneCode === 6 ? 1.32 : 1.0;
    const targetGain = Math.min(0.22, (0.015 + normSpd * normSpd * 0.155) * cavernBoost);
    const targetFreq = (zoneCode === 6 ? 260 : 320) + normSpd * 1350;

    const now = this.ctx.currentTime;
    this._coasterWindGain.gain.setTargetAtTime(targetGain, now, 0.06);
    this._coasterWindFilter.frequency.setTargetAtTime(targetFreq, now, 0.06);

    if (zoneCode === 1) {
      this._chainClickAcc = (this._chainClickAcc || 0) + speedMps * dt;
      if (this._chainClickAcc >= 0.68) {
        this._chainClickAcc %= 0.68;
        this.playChainLiftClick();
      }
    } else {
      this._chainClickAcc = 0;
    }
  }

  /**
   * 默认自动开启圣诞歌联奏：若当前浏览器上下文已激活则立即起播；若受浏览器自动播放策略暂挂，则在首次任意点击/按键解锁瞬间无缝起播！
   */
  startAutoPlay() {
    this.isPlaying = true;
    const ctx = this._ensureContext();
    if (ctx && ctx.state === 'running') {
      if (!this._activeLoopRunning) {
        this._activeLoopRunning = true;
        this._scheduleNext();
      }
    } else {
      onAudioContextRunning(() => {
        if (this.isPlaying && !this._activeLoopRunning) {
          this._ensureContext();
          this._activeLoopRunning = true;
          this._scheduleNext();
        }
      });
    }
    return this.isPlaying;
  }

  toggle() {
    this._ensureContext();
    if (this.isPlaying) {
      this.stop();
      return false;
    }
    return this.startAutoPlay();
  }

  _scheduleNext() {
    if (!this.isPlaying) {
      this._activeLoopRunning = false;
      return;
    }
    if (!this.ctx || this.ctx.state !== 'running') {
      this._activeLoopRunning = false;
      onAudioContextRunning(() => {
        if (this.isPlaying && !this._activeLoopRunning) {
          this._activeLoopRunning = true;
          this._scheduleNext();
        }
      });
      return;
    }

    const [melody, bass, beats, jingle] = this.score[this.stepIdx];
    const beatMs = 268;
    const durSec = (beats * beatMs) / 1000;
    const bus = this.musicBusGain || this.masterGain;

    if (melody) {
      this._playCelestaNote(melody, durSec, 0.38, 0, bus);
    }
    if (bass) {
      this._playCelestaNote(bass, durSec * 1.4, 0.16, 0, bus);
      this._playWarmPadNote(bass * 0.5, durSec * 1.85, 0.13, 0, bus);
    }
    if (jingle) {
      this._playSoftJingleShake(0.075, 0.01, bus);
    }

    this.stepIdx = (this.stepIdx + 1) % this.score.length;
    this.timerId = setTimeout(() => this._scheduleNext(), beats * beatMs);
  }

  stop() {
    this.isPlaying = false;
    this._activeLoopRunning = false;
    if (this.timerId) {
      clearTimeout(this.timerId);
      this.timerId = null;
    }
  }

  /**
   * 🚂 复古黄铜蒸汽小火车温暖双音和弦汽笛 (“呜——呜——！”)
   */
  playTrainWhistle() {
    const ctx = this._ensureContext();
    if (!ctx || ctx.state !== 'running') return;
    const now = ctx.currentTime;
    const bus = this.sfxBusGain || this.masterGain || ctx.destination;
    for (const [tOff, dur] of [
      [0.0, 0.34],
      [0.42, 0.56],
    ]) {
      for (const [freq, amp] of [
        [392.0, 0.085],
        [493.88, 0.068],
        [587.33, 0.052],
      ]) {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = 'triangle';
        osc.frequency.setValueAtTime(freq * 0.97, now + tOff);
        osc.frequency.exponentialRampToValueAtTime(freq, now + tOff + 0.06);
        g.gain.setValueAtTime(0.0001, now + tOff);
        g.gain.linearRampToValueAtTime(amp, now + tOff + 0.05);
        g.gain.exponentialRampToValueAtTime(0.0001, now + tOff + dur);
        osc.connect(g);
        g.connect(bus);
        osc.start(now + tOff);
        osc.stop(now + tOff + dur + 0.04);
      }
    }
  }

  /**
   * 🔥 篝火添柴轰燃暖流低频呼啸 + 清脆火星银铃音
   */
  playCampfireStoke() {
    const ctx = this._ensureContext();
    if (!ctx || ctx.state !== 'running') return;
    const now = ctx.currentTime;
    const bus = this.sfxBusGain || this.masterGain || ctx.destination;
    const osc = ctx.createOscillator();
    const g = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(110, now);
    osc.frequency.exponentialRampToValueAtTime(220, now + 0.22);
    osc.frequency.exponentialRampToValueAtTime(82, now + 0.65);
    g.gain.setValueAtTime(0.0001, now);
    g.gain.linearRampToValueAtTime(0.14, now + 0.08);
    g.gain.exponentialRampToValueAtTime(0.0001, now + 0.68);
    osc.connect(g);
    g.connect(bus);
    osc.start(now);
    osc.stop(now + 0.72);
    this._playCelestaNote(659.25, 0.45, 0.18, 0.05);
    this._playCelestaNote(987.77, 0.55, 0.16, 0.12);
  }

  /**
   * 🚂 复古蒸汽小火车双音和弦黄铜汽笛声 ("呜——呜——！")
   */
  playTrainWhistle() {
    this._ensureContext();
    if (!this.ctx || !this.masterGain) return;
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
    const now = this.ctx.currentTime;

    const blowBurst = (startOffset, dur) => {
      const t0 = now + startOffset;
      // 温暖三度和弦蒸汽管风琴音色 (F4 + A4 + C5)
      const freqs = [349.23, 440.0, 523.25];
      const gains = [0.16, 0.13, 0.08];
      for (let i = 0; i < freqs.length; i++) {
        const osc = this.ctx.createOscillator();
        const g = this.ctx.createGain();
        osc.type = i === 0 ? 'triangle' : 'sine';
        osc.frequency.setValueAtTime(freqs[i] * 0.96, t0);
        osc.frequency.exponentialRampToValueAtTime(freqs[i], t0 + 0.06);
        osc.frequency.setValueAtTime(freqs[i], t0 + dur - 0.08);
        osc.frequency.exponentialRampToValueAtTime(freqs[i] * 0.94, t0 + dur);

        g.gain.setValueAtTime(0.0001, t0);
        g.gain.linearRampToValueAtTime(gains[i], t0 + 0.045);
        g.gain.setValueAtTime(gains[i] * 0.88, t0 + dur - 0.09);
        g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);

        osc.connect(g);
        g.connect(this.masterGain);
        osc.start(t0);
        osc.stop(t0 + dur + 0.02);
      }
    };

    blowBurst(0.0, 0.28);
    blowBurst(0.34, 0.48);
  }
}
