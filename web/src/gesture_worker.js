/**
 * 极光圣诞奇幻乐园 · 独立后台线程 AI 手势推理 Worker (gesture_worker.js v26.2)
 * 将 MediaPipe HandLandmarker 完全隔离在独立系统线程中运行：
 * 1. 彻底消除主线程每隔 32ms 同步执行 detectForVideo 造成的 6~18ms 周期性微顿挫；
 * 2. 优先使用独立线程 WASM CPU (XNNPACK SIMD) 推理，零抢占主线程 Three.js WebGL 渲染管线；
 * 3. 接收零拷贝传输的 256×192 ImageBitmap，推理完毕立即 close() 释放显存/内存。
 */

let landmarker = null;
let initPromise = null;

async function ensureInitialized(urls) {
  if (landmarker) return landmarker;
  if (initPromise) return initPromise;

  initPromise = (async () => {
    let mp;
    let wasmRoot = urls.wasmRoot;
    let modelPath = urls.modelPath;
    try {
      mp = await import(urls.bundleUrl);
    } catch (_localErr) {
      const ver = '0.10.14';
      mp = await import(`https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${ver}/vision_bundle.mjs`);
      wasmRoot = `https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@${ver}/wasm`;
      modelPath =
        'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task';
    }

    const fs = await mp.FilesetResolver.forVisionTasks(wasmRoot);
    const mkOpt = (delegate) => ({
      baseOptions: {
        modelAssetPath: modelPath,
        delegate,
      },
      runningMode: 'VIDEO',
      numHands: 1,
      minHandDetectionConfidence: 0.65,
      minHandPresenceConfidence: 0.65,
      minTrackingConfidence: 0.60,
    });

    // 在独立 Worker 线程优先使用 CPU (WASM SIMD)，完全不与主线程 Three.js 争抢同一块 GPU 上下文！
    try {
      landmarker = await mp.HandLandmarker.createFromOptions(fs, mkOpt('CPU'));
    } catch (_cpuErr) {
      landmarker = await mp.HandLandmarker.createFromOptions(fs, mkOpt('GPU'));
    }
    return landmarker;
  })().catch((err) => {
    initPromise = null;
    throw err;
  });

  return initPromise;
}

self.onmessage = async (ev) => {
  const msg = ev.data;
  if (!msg) return;

  if (msg.type === 'init') {
    try {
      await ensureInitialized(msg.urls);
      self.postMessage({ type: 'ready' });
    } catch (err) {
      self.postMessage({
        type: 'init_error',
        message: err && err.message ? err.message : String(err),
      });
    }
    return;
  }

  if (msg.type === 'frame') {
    const bmp = msg.bitmap;
    const ts = msg.timestamp;
    try {
      if (!landmarker) {
        if (bmp && typeof bmp.close === 'function') bmp.close();
        self.postMessage({ type: 'landmarks', landmarks: null });
        return;
      }
      const res = landmarker.detectForVideo(bmp, ts);
      if (bmp && typeof bmp.close === 'function') bmp.close();
      const lm = res && res.landmarks && res.landmarks[0] ? res.landmarks[0] : null;
      // 仅回传单手 21 个关键点纯数值数组，消息体积不足 600 字节
      const compact = lm ? lm.map((p) => ({ x: p.x, y: p.y, z: p.z })) : null;
      self.postMessage({ type: 'landmarks', landmarks: compact });
    } catch (_inferErr) {
      if (bmp && typeof bmp.close === 'function') bmp.close();
      self.postMessage({ type: 'landmarks', landmarks: null });
    }
  }
};
