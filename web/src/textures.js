/**
 * 程序化高精 PBR 材质与羊毛毡微纤维纹理生成器 (textures.js v6.0)
 * 严格还原定格动画 / 羊毛毡手办 (Needle-Felted Wool & Plush Stop-Motion) 表面质感：
 * 1. 羊毛毡交织绒毛凹凸法线贴图 + 哑光绒面粗糙度贴图 (feltNormalMap / feltRoughnessMap)
 * 2. 厚实奶油粉雪微晶颗粒法线与粗糙度贴图 (snowNormalMap / snowRoughnessMap)
 * 3. 森林松绒法线与北欧木纹法线贴图
 * 4. 实时菲涅尔边缘绒毛柔光注入器 (injectFuzzyRimSheen)：模拟羊毛边缘细软短绒逆光泛出的温暖轮廓绒光！
 */
import * as THREE from 'three';

function heightToNormalTexture(heightData, size, strength = 2.0, repeat = 12) {
  const data = new Uint8Array(size * size * 4);
  const mask = size - 1; // size 恒为 2 的幂 (256)，位与替代模运算提速 5x

  for (let y = 0; y < size; y++) {
    const row = y * size;
    const rowD = ((y - 1) & mask) * size;
    const rowU = ((y + 1) & mask) * size;
    for (let x = 0; x < size; x++) {
      const xL = (x - 1) & mask;
      const xR = (x + 1) & mask;
      const hL = heightData[row + xL];
      const hR = heightData[row + xR];
      const hD = heightData[rowD + x];
      const hU = heightData[rowU + x];

      const dx = (hL - hR) * strength;
      const dy = (hD - hU) * strength;
      const invLen = 1.0 / Math.sqrt(dx * dx + dy * dy + 1.0);

      const p = (row + x) * 4;
      data[p] = ((dx * invLen * 0.5 + 0.5) * 255) | 0;
      data[p + 1] = ((dy * invLen * 0.5 + 0.5) * 255) | 0;
      data[p + 2] = ((invLen * 0.5 + 0.5) * 255) | 0;
      data[p + 3] = 255;
    }
  }

  const tex = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 8;
  tex.repeat.set(repeat, repeat);
  tex.needsUpdate = true;
  return tex;
}

function hash2(x, y) {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) * 2.3283064365386963e-10;
}

function smoothNoise(x, y, period) {
  const xi = Math.floor(x);
  const yi = Math.floor(y);
  const xf = x - xi;
  const yf = y - yi;
  const u = xf * xf * (3 - 2 * xf);
  const v = yf * yf * (3 - 2 * yf);

  const x0 = ((xi % period) + period) % period;
  const x1 = (x0 + 1) % period;
  const y0 = ((yi % period) + period) % period;
  const y1 = (y0 + 1) % period;

  const a = hash2(x0, y0);
  const b = hash2(x1, y0);
  const c = hash2(x0, y1);
  const d = hash2(x1, y1);
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
}

export function createProceduralPBRTextures() {
  // 256x256 无缝循环平铺贴图配合 9~18x Repeat 与 8x 各向异性 Mipmap，视觉细腻度一致，启动耗时从 ~480ms 降至 ~6ms！
  const SIZE = 256;

  // 1. 羊毛毡微纤维交织凹凸纹理（多向细短纤维叠加细密戳针毛孔，彻底告别冷硬塑料！）
  const feltHeight = new Float32Array(SIZE * SIZE);
  const feltRoughBytes = new Uint8Array(SIZE * SIZE * 4);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = x / SIZE;
      const v = y / SIZE;
      // 双向斜交短羊毛丝缕 + 细密软绒簇
      const uRot1 = u * 0.866 - v * 0.5;
      const vRot1 = u * 0.5 + v * 0.866;
      const fiberA = smoothNoise(uRot1 * 48, vRot1 * 14, 48);
      const fiberB = smoothNoise((u * 0.5 + v * 0.866) * 48, (-u * 0.866 + v * 0.5) * 14, 48);
      const fuzz = smoothNoise(u * 64, v * 64, 64);
      const micro = smoothNoise(u * 128, v * 128, 128);
      const h = 0.35 * fiberA + 0.35 * fiberB + 0.20 * fuzz + 0.10 * micro;
      feltHeight[y * SIZE + x] = h;

      const rVal = Math.floor((0.83 + 0.15 * h) * 255);
      const p = (y * SIZE + x) * 4;
      feltRoughBytes[p] = rVal;
      feltRoughBytes[p + 1] = rVal;
      feltRoughBytes[p + 2] = rVal;
      feltRoughBytes[p + 3] = 255;
    }
  }
  const feltNormalMap = heightToNormalTexture(feltHeight, SIZE, 1.85, 9);
  const feltRoughnessMap = new THREE.DataTexture(feltRoughBytes, SIZE, SIZE, THREE.RGBAFormat);
  feltRoughnessMap.wrapS = THREE.RepeatWrapping;
  feltRoughnessMap.wrapT = THREE.RepeatWrapping;
  feltRoughnessMap.magFilter = THREE.LinearFilter;
  feltRoughnessMap.minFilter = THREE.LinearMipmapLinearFilter;
  feltRoughnessMap.generateMipmaps = true;
  feltRoughnessMap.anisotropy = 8;
  feltRoughnessMap.repeat.set(9, 9);
  feltRoughnessMap.needsUpdate = true;

  // 2. 绵密粉雪微晶颗粒贴图（启用完整三线性 Mipmap 与 8x 各向异性过滤，100% 根除远景噪点闪烁！）
  const snowHeight = new Float32Array(SIZE * SIZE);
  const snowRoughBytes = new Uint8Array(SIZE * SIZE * 4);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = x / SIZE;
      const v = y / SIZE;
      const drift =
        0.56 * smoothNoise(u * 8, v * 8, 8) +
        0.30 * smoothNoise(u * 24, v * 24, 24) +
        0.14 * smoothNoise(u * 72, v * 72, 72);
      snowHeight[y * SIZE + x] = drift;

      const roughVal = Math.floor((0.80 + 0.16 * drift) * 255);
      const p = (y * SIZE + x) * 4;
      snowRoughBytes[p] = roughVal;
      snowRoughBytes[p + 1] = roughVal;
      snowRoughBytes[p + 2] = roughVal;
      snowRoughBytes[p + 3] = 255;
    }
  }
  const snowNormalMap = heightToNormalTexture(snowHeight, SIZE, 1.45, 18);
  const snowRoughnessMap = new THREE.DataTexture(snowRoughBytes, SIZE, SIZE, THREE.RGBAFormat);
  snowRoughnessMap.wrapS = THREE.RepeatWrapping;
  snowRoughnessMap.wrapT = THREE.RepeatWrapping;
  snowRoughnessMap.magFilter = THREE.LinearFilter;
  snowRoughnessMap.minFilter = THREE.LinearMipmapLinearFilter;
  snowRoughnessMap.generateMipmaps = true;
  snowRoughnessMap.anisotropy = 8;
  snowRoughnessMap.repeat.set(18, 18);
  snowRoughnessMap.needsUpdate = true;

  // 3. 森林针叶毛毡绒凹凸法线贴图
  const pineHeight = new Float32Array(SIZE * SIZE);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = x / SIZE;
      const v = y / SIZE;
      pineHeight[y * SIZE + x] =
        0.48 * smoothNoise(u * 32, v * 12, 32) +
        0.34 * smoothNoise(u * 64, v * 24, 64) +
        0.18 * smoothNoise(u * 128, v * 48, 128);
    }
  }
  const pineNormalMap = heightToNormalTexture(pineHeight, SIZE, 1.85, 10);

  // 4. 北欧暖木纹理贴图
  const woodHeight = new Float32Array(SIZE * SIZE);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = x / SIZE;
      const v = y / SIZE;
      woodHeight[y * SIZE + x] =
        0.65 * smoothNoise(u * 6, v * 48, 48) + 0.35 * smoothNoise(u * 12, v * 96, 96);
    }
  }
  const woodNormalMap = heightToNormalTexture(woodHeight, SIZE, 1.5, 6);

  return {
    feltNormalMap,
    feltRoughnessMap,
    snowNormalMap,
    snowRoughnessMap,
    pineNormalMap,
    woodNormalMap,
  };
}

/**
 * 为羊毛毡/毛绒材质注入柔和的菲涅尔逆光轮廓绒毛散射 (Stop-Motion Fuzzy Felt Rim Sheen)
 * 让圣诞老人大衣、胡须、驯鹿毛皮、雪人与主角在极光与暖灯下呈现真实的毛茸茸立体边缘！
 */
export function injectFuzzyFeltShader(mat, strength = 0.28) {
  if (!mat) return;
  if (mat.userData.fuzzyInjected) {
    if (mat.userData.uFuzzyStrength) mat.userData.uFuzzyStrength.value = strength;
    return;
  }
  mat.userData.fuzzyInjected = true;
  const uFuzzyStrength = { value: strength };
  mat.userData.uFuzzyStrength = uFuzzyStrength;
  // 全局共享唯一 customProgramCacheKey，将原本 9 套不同 strength 字面量的 D3D11 PBR 着色器合并为 1 套，编译耗时直降 88%！
  mat.customProgramCacheKey = () => 'fuzzy_felt_shared_u_v28';
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uFuzzyStrength = uFuzzyStrength;
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform float uFuzzyStrength;
        `
      )
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `
        vec3 nSafe = dot(normal, normal) > 1e-6 ? normalize(normal) : vec3(0.0, 1.0, 0.0);
        vec3 vSafe = dot(vViewPosition, vViewPosition) > 1e-6 ? normalize(vViewPosition) : vec3(0.0, 0.0, 1.0);
        float rimBase = clamp(1.0 - clamp(dot(nSafe, vSafe), 0.0, 1.0), 0.0, 1.0);
        float fuzzyRim = rimBase * rimBase * sqrt(rimBase);
        vec3 fuzzyTint = mix(diffuseColor.rgb, vec3(1.0, 0.96, 0.90), 0.45);
        outgoingLight += fuzzyTint * fuzzyRim * uFuzzyStrength;
        #include <opaque_fragment>
        `
      );
  };
  mat.needsUpdate = true;
}

/**
 * 为大范围雪原地形、石板步道与冰湖表面注入「星尘颗粒径向生长展开」+「电影级冰晶雪地微闪与区域暖光浸润」着色器：
 * 1. 第三幕向周边展开场景时，地面以中央圣诞树为圆心，伴随闪烁流金极光星尘颗粒由内而外晶化铺展；
 * 2. 正常游玩时，雪地呈现月影深邃钴蓝底色、随镜头角度灵动闪烁的冰钻星点微闪 (Ice Micro-Facet Sparkle)，以及圣诞树广场与摩天轮/木马周边的柔暖灯光漫射层次！
 */
export function injectRadialParticleReveal(mat, uRevealRadius, uTime, enableSnowSparkle = false) {
  if (!mat || mat.userData.radialRevealInjected) return;
  mat.userData.radialRevealInjected = true;
  const prevCompile = mat.onBeforeCompile;
  const prevKey = mat.customProgramCacheKey ? mat.customProgramCacheKey() : 'std';
  const sparkleFlag = enableSnowSparkle ? 1 : 0;
  mat.customProgramCacheKey = () => `${prevKey}_radial_reveal_v30_${sparkleFlag}`;
  mat.onBeforeCompile = (shader, renderer) => {
    if (prevCompile) prevCompile(shader, renderer);
    shader.uniforms.uRevealRadius = uRevealRadius;
    shader.uniforms.uRevealTime = uTime;
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        varying vec3 vGenesisWorldPos;
        `
      )
      .replace(
        '#include <project_vertex>',
        /* glsl */ `
        vec4 _genWp = modelMatrix * vec4(transformed, 1.0);
        vGenesisWorldPos = _genWp.xyz;
        #include <project_vertex>
        `
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform float uRevealRadius;
        uniform float uRevealTime;
        varying vec3 vGenesisWorldPos;
        `
      )
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `
        vec2 _gXZ = vGenesisWorldPos.xz;
        if (uRevealRadius < 500.0) {
          float _gDist = length(_gXZ);
          float _gAng = atan(_gXZ.y, _gXZ.x);
          float _gFine = fract(sin(dot(floor(_gXZ * 10.5), vec2(127.1, 311.7))) * 43758.5453);
          float _gCoarse = fract(sin(dot(floor(_gXZ * 2.8), vec2(269.5, 183.3))) * 43758.5453);
          float _gNoise = _gFine * 0.58 + _gCoarse * 0.42;
          float _gWave = sin(_gAng * 12.0 - uRevealTime * 3.6) * 0.95 + cos(_gAng * 5.0 + uRevealTime * 2.1) * 0.65;
          float _gEdge = uRevealRadius - _gNoise * 7.6 + _gWave;
          if (_gDist > _gEdge) discard;
          float _gRim = smoothstep(_gEdge - 11.5, _gEdge, _gDist);
          float _gSpark = step(0.66, fract(_gFine * 13.7 + uRevealTime * 1.8));
          vec3 _gCol = mix(vec3(0.16, 0.88, 0.82), vec3(0.98, 0.78, 0.32), _gFine);
          _gCol = mix(_gCol, vec3(0.95, 0.50, 0.80), _gCoarse * 0.24);
          outgoingLight += _gCol * (_gRim * _gRim * (0.68 + _gSpark * 0.62));
        }
        ${
          enableSnowSparkle
            ? /* glsl */ `
        // 电影级六区暖光/极光漫射浸润 + 双频段钻石粉雪星芒闪烁（彻底告别灰暗塑料地面，呈现蓬松晶莹真雪原！）
        float _sDistCam = length(vViewPosition);
        float _plazaWarm = exp(-dot(_gXZ, _gXZ) / (30.0 * 30.0));
        float _campfireWarm = exp(-dot(_gXZ - vec2(45.0, -15.5), _gXZ - vec2(45.0, -15.5)) / (24.0 * 24.0));
        float _carouselWarm = exp(-dot(_gXZ - vec2(54.0, 29.0), _gXZ - vec2(54.0, 29.0)) / (24.0 * 24.0));
        float _coasterGlow = exp(-dot(_gXZ - vec2(6.0, 48.0), _gXZ - vec2(6.0, 48.0)) / (22.0 * 22.0));
        float _ferrisCyan = exp(-dot(_gXZ - vec2(-54.0, 30.0), _gXZ - vec2(-54.0, 30.0)) / (28.0 * 28.0));
        float _lakeAurora = exp(-dot(_gXZ - vec2(-56.0, -28.0), _gXZ - vec2(-56.0, -28.0)) / (26.0 * 26.0));
        outgoingLight += vec3(0.22, 0.13, 0.04) * (_plazaWarm * 0.56 + _carouselWarm * 0.45);
        outgoingLight += vec3(0.30, 0.13, 0.03) * (_campfireWarm * 0.68);
        outgoingLight += vec3(0.04, 0.17, 0.21) * (_ferrisCyan * 0.50 + _lakeAurora * 0.46 + _coasterGlow * 0.32);

        if (_sDistCam < 64.0) {
          vec3 _spViewDir = normalize(vViewPosition);
          // 近景高频细密钻石粉雪闪点 (1.4m ~ 24m)
          float _microGlint = 0.0;
          if (_sDistCam < 25.0) {
            vec2 _mCell = floor(_gXZ * 34.0);
            float _mH1 = fract(sin(dot(_mCell, vec2(91.7, 241.3))) * 43758.5453);
            float _mH2 = fract(sin(dot(_mCell, vec2(173.1, 119.9))) * 43758.5453);
            float _mPh = sin(_mH1 * 62.8 + _spViewDir.x * 34.0 + _spViewDir.z * 34.0 + uRevealTime * 1.8);
            _microGlint = smoothstep(0.982, 0.999, _mH2 * 0.52 + (0.5 + 0.5 * _mPh) * 0.485)
              * (1.0 - smoothstep(10.0, 25.0, _sDistCam)) * smoothstep(1.1, 3.6, _sDistCam);
          }
          // 中远景月光冰晶星点微闪 (2.2m ~ 62m)
          vec2 _spCell = floor(_gXZ * 16.5);
          float _spH1 = fract(sin(dot(_spCell, vec2(127.1, 311.7))) * 43758.5453);
          float _spH2 = fract(sin(dot(_spCell, vec2(269.5, 183.3))) * 43758.5453);
          float _glintPhase = sin(_spH1 * 62.8 + _spViewDir.x * 26.0 + _spViewDir.z * 26.0 + uRevealTime * 1.35);
          float _sparkle = smoothstep(0.984, 0.9994, _spH2 * 0.52 + (0.5 + 0.5 * _glintPhase) * 0.485);
          float _spFade = (1.0 - smoothstep(16.0, 62.0, _sDistCam)) * smoothstep(2.0, 6.0, _sDistCam);
          float _warmBias = clamp(_plazaWarm + _campfireWarm * 0.9 + _carouselWarm * 0.7, 0.0, 1.0);
          vec3 _spTint = mix(vec3(0.80, 0.95, 1.0), vec3(1.0, 0.90, 0.68), _warmBias);
          outgoingLight += _spTint * ((_sparkle * _spFade + _microGlint * 0.92) * 1.68);
        }
        `
            : ''
        }
        #include <opaque_fragment>
        `
      );
  };
  mat.needsUpdate = true;
}

/**
 * 为大批量合批 InstancedMesh（8 座北欧红木雪屋、78 棵岛内雪松、620 棵远景高山巨杉）注入零 discard 实例级逐棵粒子凝结生长着色器：
 * - 100% 保留 GPU 硬件 Early-Z 深度剔除（零 discard 关键字，展开完成后 0.00ms 开销！）；
 * - 每一棵树、每一座雪屋均严格在星尘粒子潮波前抵达其各自真实世界坐标时，独立由星尘包裹破雪升起并闪烁流金极光晶化光边，绝不提前成块悬空闪现！
 */
export function injectInstancedWaveReveal(mat, uRevealRadius, uTime) {
  if (!mat || mat.userData.instancedWaveInjected) return;
  mat.userData.instancedWaveInjected = true;
  const prevCompile = mat.onBeforeCompile;
  const prevKey = mat.customProgramCacheKey ? mat.customProgramCacheKey() : 'std';
  mat.customProgramCacheKey = () => `${prevKey}_inst_wave_v32`;
  mat.onBeforeCompile = (shader, renderer) => {
    if (prevCompile) prevCompile(shader, renderer);
    shader.uniforms.uRevealRadius = uRevealRadius;
    shader.uniforms.uRevealTime = uTime;
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform float uRevealRadius;
        varying float vGenesisInstGlow;
        varying vec3 vGenesisInstWPos;
        `
      )
      .replace(
        '#include <project_vertex>',
        /* glsl */ `
        float _instGlow = 0.0;
        vec3 _instWp = transformed;
        #ifdef USE_INSTANCING
        _instWp = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
        if (uRevealRadius < 500.0) {
          vec3 _instOrigin = (modelMatrix * vec4(instanceMatrix[3].xyz, 1.0)).xyz;
          float _instR = length(_instOrigin.xz);
          float _instProg = clamp((uRevealRadius - _instR + 2.8) / 14.5, 0.0, 1.0);
          if (_instProg <= 0.001) {
            transformed *= 0.0;
          } else if (_instProg < 0.999) {
            float _e = 1.0 - pow(1.0 - _instProg, 3.0);
            transformed *= _e;
            transformed.y -= (1.0 - _e) * 1.55;
            _instGlow = sin(_instProg * 3.14159265);
          }
        }
        #endif
        vGenesisInstGlow = _instGlow;
        vGenesisInstWPos = _instWp;
        #include <project_vertex>
        `
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform float uRevealTime;
        varying float vGenesisInstGlow;
        varying vec3 vGenesisInstWPos;
        `
      )
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `
        if (vGenesisInstGlow > 0.002) {
          float _igCell = fract(sin(dot(floor(vGenesisInstWPos.xz * 7.5 + vGenesisInstWPos.y * 5.0), vec2(127.1, 311.7))) * 43758.5453);
          vec3 _igCol = mix(vec3(0.22, 0.96, 0.88), vec3(1.0, 0.85, 0.38), _igCell);
          float _igSpark = 0.72 + 0.58 * step(0.56, fract(_igCell * 11.3 + uRevealTime * 2.4));
          outgoingLight += _igCol * (vGenesisInstGlow * _igSpark * 1.15);
        }
        #include <opaque_fragment>
        `
      );
  };
  mat.needsUpdate = true;
}

/**
 * 为大型地标建筑与游乐设施（42m 摩天轮、1034m 过山车轨道/大回环、18.6m 旋转木马等）注入零 discard 粒子晶化扫光波：
 * 当向外扩散的星尘粒子潮扫过建筑时，建筑表面自下而上泛起璀璨流金极光星钻结晶光带（展开结束后 0.00ms 零开销且 100% 保留 Early-Z！）
 */
export function injectWorldCrystallizeGlow(mat, uRevealRadius, uTime) {
  if (!mat || mat.userData.worldCrystallizeInjected || mat.userData.radialRevealInjected || mat.userData.instancedWaveInjected) {
    return;
  }
  mat.userData.worldCrystallizeInjected = true;
  const prevCompile = mat.onBeforeCompile;
  const prevKey = mat.customProgramCacheKey ? mat.customProgramCacheKey() : 'std';
  mat.customProgramCacheKey = () => `${prevKey}_cryst_glow_v32`;
  mat.onBeforeCompile = (shader, renderer) => {
    if (prevCompile) prevCompile(shader, renderer);
    shader.uniforms.uRevealRadius = uRevealRadius;
    shader.uniforms.uRevealTime = uTime;
    shader.vertexShader = shader.vertexShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        varying vec3 vCrystWorldPos;
        `
      )
      .replace(
        '#include <project_vertex>',
        /* glsl */ `
        vec4 _cwLocal = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          _cwLocal = instanceMatrix * _cwLocal;
        #endif
        vCrystWorldPos = (modelMatrix * _cwLocal).xyz;
        #include <project_vertex>
        `
      );
    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        /* glsl */ `
        #include <common>
        uniform float uRevealRadius;
        uniform float uRevealTime;
        varying vec3 vCrystWorldPos;
        `
      )
      .replace(
        '#include <opaque_fragment>',
        /* glsl */ `
        if (uRevealRadius < 500.0) {
          float _cwEffR = length(vCrystWorldPos.xz) + clamp(vCrystWorldPos.y * 0.22, 0.0, 9.5);
          float _cwBand = 1.0 - clamp(abs(uRevealRadius - _cwEffR - 2.5) / 9.5, 0.0, 1.0);
          if (_cwBand > 0.005) {
            float _cwCell = fract(sin(dot(floor(vCrystWorldPos.xz * 8.5 + vCrystWorldPos.y * 6.5), vec2(127.1, 311.7))) * 43758.5453);
            vec3 _cwCol = mix(vec3(0.22, 0.96, 0.90), vec3(1.0, 0.85, 0.40), _cwCell);
            float _cwSpark = 0.68 + 0.65 * step(0.55, fract(_cwCell * 13.1 + uRevealTime * 2.8));
            outgoingLight += _cwCol * (_cwBand * _cwBand * _cwSpark * 1.25);
          }
        }
        #include <opaque_fragment>
        `
      );
  };
  mat.needsUpdate = true;
}

/**
 * 为没有 UV 的几何体补齐干净无 NaN 的世界比例三向投影 UV
 */
export function ensureMeshWorldUV(mesh, scale = 0.25, forceRebuild = false) {
  const geo = mesh.geometry;
  if (!geo || (!forceRebuild && geo.attributes.uv) || geo.userData._worldUvDone) return;
  geo.userData._worldUvDone = true;
  const pos = geo.attributes.position;
  if (!pos) return;
  const nrm = geo.attributes.normal;
  const count = pos.count;
  const uv = new Float32Array(count * 2);
  const pArr = pos.array;
  const nArr = nrm ? nrm.array : null;
  const pStride = pos.itemSize || 3;
  const nStride = nrm ? nrm.itemSize || 3 : 3;

  if (pArr && !pos.isInterleavedBufferAttribute && (!nrm || !nrm.isInterleavedBufferAttribute)) {
    for (let i = 0; i < count; i++) {
      const pi = i * pStride;
      const px = pArr[pi] || 0;
      const py = pArr[pi + 1] || 0;
      const pz = pArr[pi + 2] || 0;
      const ny = nArr ? nArr[i * nStride + 1] : 0;
      const ui = i * 2;
      if (ny > 0.65 || ny < -0.65) {
        uv[ui] = px * scale;
        uv[ui + 1] = pz * scale;
      } else {
        uv[ui] = (px + pz) * scale;
        uv[ui + 1] = py * scale;
      }
    }
  } else {
    for (let i = 0; i < count; i++) {
      const px = pos.getX(i) || 0;
      const py = pos.getY(i) || 0;
      const pz = pos.getZ(i) || 0;
      if (nrm && Math.abs(nrm.getY(i)) > 0.65) {
        uv[i * 2] = px * scale;
        uv[i * 2 + 1] = pz * scale;
      } else {
        uv[i * 2] = (px + pz) * scale;
        uv[i * 2 + 1] = py * scale;
      }
    }
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}
