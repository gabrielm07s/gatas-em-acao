import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { applyChitin } from '../shaders/materialPatch.js';
import { applyFresnelRim } from '../shaders/fresnelRimShader.js';

export const MODEL_FILES = {
  bilili: 'bilili.glb',
  ziluzinha: 'ziluzinha.glb',
  barata_comum: 'barata_comum.glb',
  barata_alada: 'barata_alada.glb',
  caixa_areia: 'caixa_areia.glb',
  tigela: 'tigela.glb',
  petisco: 'petisco.glb'
};

export function countTrianglesInObject(root, visibleOnly = false) {
  let tris = 0;
  const walk = (obj) => {
    if (visibleOnly && !obj.visible) return;
    if (obj.isMesh && obj.geometry) {
      const g = obj.geometry;
      const length = g.index?.count ?? g.attributes.position?.count ?? 0;
      const drawn = Math.max(0, Math.min(length - g.drawRange.start, g.drawRange.count));
      tris += Math.floor(drawn / 3) * (obj.isInstancedMesh ? obj.count : 1);
    }
    for (const child of obj.children) walk(child);
  };
  walk(root);
  return tris;
}

export class ModelLoader {
  constructor(globalUniforms) {
    this.loader = new GLTFLoader();
    this.globalUniforms = globalUniforms;
    this.cache = {
      high: new Map(),
      mobile: new Map()
    };
    this.triCounts = {
      high: {},
      mobile: {}
    };
  }

  getModelUrl(key, tier = 'high') {
    const base = import.meta.env.BASE_URL || '/';
    const file = MODEL_FILES[key];
    if (!file) throw new Error(`Modelo desconhecido: ${key}`);
    return tier === 'mobile' ? `${base}assets/models/mobile/${file}` : `${base}assets/models/${file}`;
  }

  _calibrateModel(key, scene) {
    const isCat = key === 'bilili' || key === 'ziluzinha';
    const isRoach = key === 'barata_comum' || key === 'barata_alada';
    const isTreat = key === 'petisco';

    const seen = new Set();
    scene.traverse((obj) => {
      if (!obj.isMesh) return;
      obj.castShadow = false; // casters estáticos + sombra dinâmica de contato
      obj.receiveShadow = true;

      const nodeName = (obj.name || '').toLowerCase();
      const parentName = (obj.parent?.name || '').toLowerCase();
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];

      for (const mat of mats) {
        if (!mat || seen.has(mat)) continue;
        seen.add(mat);
        if (mat.map) mat.map.colorSpace = THREE.SRGBColorSpace;
        if (mat.emissiveMap) mat.emissiveMap.colorSpace = THREE.SRGBColorSpace;

        if (isCat) {
          const matName = (mat.name || '').toLowerCase();
          const eye = /eye|olho|iris|pupil/.test(matName);
          const nose = /nose|focinho/.test(matName);
          if (eye || nose) {
            mat.roughness = nose ? 0.23 : 0.105;
            mat.metalness = 0;
            mat.envMapIntensity = nose ? 1.08 : 1.38;
            if (matName.includes('glint')) {
              mat.emissive.setRGB(0.82, 0.79, 0.69);
            }
          } else if (matName === 'bell') {
            mat.roughness = 0.22;
            mat.envMapIntensity = 1.25;
          } else if (/pelo|ear_hair|ear_tuft|ear_dark/.test(matName)) {
            mat.roughness = 0.91;
            mat.metalness = 0;
            mat.envMapIntensity = 0.36;
            applyFresnelRim(mat, this.globalUniforms, {
              rimStrength: key === 'ziluzinha' ? 0.47 : 0.29,
              rimPower: key === 'ziluzinha' ? 2.25 : 2.8,
              keyTag: 'cat_' + key
            });
          }
        } else if (isRoach) {
          const isWing =
            nodeName.includes('wing') ||
            parentName.includes('wing') ||
            (mat.name || '').toLowerCase().includes('asa') ||
            (mat.name || '').toLowerCase().includes('wing') ||
            mat.transparent;

          applyChitin(mat, isWing);
          if (isWing && key === 'barata_alada') {
            mat.transparent = true;
            mat.opacity = mat.name === 'wing_clear' ? 0.49 : mat.name === 'wing_vein' ? 0.86 : 0.64;
            mat.forceSinglePass = true;
            mat.depthWrite = false;
            mat.side = THREE.DoubleSide;
            mat.roughness = 0.25;
            mat.envMapIntensity = 1.25;
          } else {
            mat.roughness = mat.name === 'chitin_eye' ? 0.13 : 0.29;
            mat.envMapIntensity = 1.22;
            if (mat.isMeshPhysicalMaterial) {
              mat.clearcoat = 0.54;
              mat.clearcoatRoughness = 0.19;
            }
          }
        } else if (isTreat) {
          mat.roughness = 0.58;
          mat.envMapIntensity = 0.65;
          applyFresnelRim(mat, this.globalUniforms, {
            rimStrength: 0.6,
            rimPower: 2.1,
            rimColor: new THREE.Color(1.0, 0.82, 0.45),
            keyTag: 'treat_rim'
          });
        } else {
          mat.envMapIntensity = mat.envMapIntensity ?? 0.85;
        }
        mat.needsUpdate = true;
      }
    });
  }

  async load(key, tier = 'high') {
    const bucket = this.cache[tier];
    if (bucket.has(key)) return bucket.get(key);

    const url = this.getModelUrl(key, tier);
    try {
      const gltf = await this.loader.loadAsync(url);
      this._calibrateModel(key, gltf.scene);
      const tris = countTrianglesInObject(gltf.scene);
      this.triCounts[tier][key] = tris;
      const entry = { scene: gltf.scene, tris, tier };
      bucket.set(key, entry);
      return entry;
    } catch (err) {
      if (tier === 'mobile') {
        console.warn(`[ModelLoader] Fallback de mobile para alta em ${key}:`, err);
        const fallback = await this.load(key, 'high');
        bucket.set(key, fallback);
        this.triCounts.mobile[key] = fallback.tris;
        return fallback;
      }
      throw err;
    }
  }

  async preloadAll(tier = 'high', onProgress) {
    const keys = Object.keys(MODEL_FILES);
    const lod = tier === 'high' ? ['petisco', 'barata_comum', 'barata_alada'] : [];
    const total = keys.length + lod.length;
    let done = 0;
    await Promise.all(
      keys.concat(lod).map(async (k, i) => {
        await this.load(k, i < keys.length ? tier : 'mobile');
        onProgress?.(++done, total, k);
      })
    );
  }

  cloneInstance(key, tier = 'high') {
    const entry = this.cache[tier].get(key) || this.cache.high.get(key);
    if (!entry) throw new Error(`Modelo ainda não carregado: ${key} (${tier})`);
    const clone = entry.scene.clone(true);
    return { scene: clone, tris: entry.tris };
  }
}
