import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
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
      if (g.index) tris += Math.floor(g.index.count / 3);
      else if (g.attributes.position) tris += Math.floor(g.attributes.position.count / 3);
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

    scene.traverse((obj) => {
      if (!obj.isMesh) return;
      obj.castShadow = true;
      obj.receiveShadow = true;

      const nodeName = (obj.name || '').toLowerCase();
      const parentName = (obj.parent?.name || '').toLowerCase();
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];

      for (const mat of mats) {
        if (!mat) continue;
        if (mat.map) mat.map.colorSpace = THREE.SRGBColorSpace;
        if (mat.emissiveMap) mat.emissiveMap.colorSpace = THREE.SRGBColorSpace;

        if (isCat) {
          const matName = (mat.name || '').toLowerCase();
          const isEye = matName.includes('olho') || matName.includes('eye') || matName.includes('pupil') || matName.includes('iris');
          const isBellOrCollar = matName.includes('guizo') || matName.includes('metal') || matName.includes('coleira');
          if (!isEye && !isBellOrCollar) {
            // Keep plush, velvety matte fur look
            mat.roughness = Math.max(mat.roughness ?? 0.85, 0.84);
            mat.metalness = Math.min(mat.metalness ?? 0, 0.04);
            mat.envMapIntensity = 0.42;
            applyFresnelRim(mat, this.globalUniforms, {
              rimStrength: key === 'ziluzinha' ? 0.55 : 0.34,
              rimPower: key === 'ziluzinha' ? 2.4 : 2.8,
              keyTag: `cat_${key}`
            });
          } else if (isEye) {
            mat.roughness = Math.min(mat.roughness ?? 0.12, 0.14);
            mat.envMapIntensity = 1.45;
          }
        } else if (isRoach) {
          const isWing =
            nodeName.includes('wing') ||
            parentName.includes('wing') ||
            (mat.name || '').toLowerCase().includes('asa') ||
            (mat.name || '').toLowerCase().includes('wing') ||
            mat.transparent;

          if (isWing && key === 'barata_alada') {
            mat.transparent = true;
            mat.opacity = Math.min(mat.opacity ?? 0.62, 0.66);
            mat.depthWrite = false;
            mat.side = THREE.DoubleSide;
            mat.roughness = 0.25;
            mat.envMapIntensity = 1.25;
          } else {
            mat.roughness = Math.min(mat.roughness ?? 0.28, 0.32);
            mat.envMapIntensity = 1.15;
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
    let done = 0;
    await Promise.all(
      keys.map(async (k) => {
        await this.load(k, tier);
        done++;
        onProgress?.(done, keys.length, k);
      })
    );
  }

  /**
   * Smart clone: shares BufferGeometry & textures across instances.
   * Only clones materials when per-instance emissive/tint animation is required.
   */
  cloneInstance(key, tier = 'high', { cloneMaterials = false } = {}) {
    const entry = this.cache[tier].get(key) || this.cache.high.get(key);
    if (!entry) throw new Error(`Modelo ainda não carregado: ${key} (${tier})`);
    const clone = entry.scene.clone(true);
    if (cloneMaterials) {
      clone.traverse((obj) => {
        if (!obj.isMesh || !obj.material) return;
        obj.material = Array.isArray(obj.material)
          ? obj.material.map((m) => m.clone())
          : obj.material.clone();
      });
    }
    return { scene: clone, tris: entry.tris };
  }
}
