import { RigBatch } from '../core/instances.js';
import * as THREE from 'three';
import { V, abs, hypot, sin } from '../core/math.js';

/**
 * Manages the 3 interactive item GLB types:
 * - caixa_areia.glb (root -> box, sand, scoop)
 * - tigela.glb      (root -> bowl, food)
 * - petisco.glb     (root -> treats)
 */
export class ItemManager {
  constructor(scene, modelLoader) {
    this.scene = scene;
    this.modelLoader = modelLoader;
    this.group = new THREE.Group();
    this.group.name = 'level_items';
    this.scene.add(this.group);

    this.bowls = [];
    this.treats = [];
    this.litter = null;
    this.litterModel = null;
    this.litterScoop = null;
    this.litterScoopBase = null;
    this.digAction = { k: 'dig', t: 'Usar a caixinha de areia' };
  }

  build(levelConfig, tier = 'high') {
    this.dispose();
    const { litter, bowls, treats } = levelConfig;

    // 1. Pink Litter Box (caixa_areia.glb)
    if (litter) {
      const { scene: model } = this.modelLoader.cloneInstance('caixa_areia', tier);
      const scale = litter.scale ?? 1.25;
      model.scale.setScalar(scale);
      model.position.set(litter.x, litter.y, litter.z);
      if (litter.rotY) model.rotation.y = litter.rotY;
      this.group.add(model);
      this.litter = { ...litter, scale };
      this.litterModel = model;
      this.litterScoop = model.getObjectByName('scoop');
      this.litterScoopBase = this.litterScoop ? this.litterScoop.rotation.clone() : null;
    }

    // 2. Food Bowls (tigela.glb)
    this.bowls = [];
    for (const b of bowls || []) {
      const { scene: model } = this.modelLoader.cloneInstance('tigela', tier);
      const scale = b.scale ?? 1.15;
      model.scale.setScalar(scale);
      model.position.set(b.x, b.y, b.z);
      if (b.rotY) model.rotation.y = b.rotY;
      this.group.add(model);
      const foodNode = model.getObjectByName('food');
      this.bowls.push({
        x: b.x,
        y: b.y,
        z: b.z,
        scale,
        rotY: b.rotY || 0,
        model,
        foodNode,
        t: 0
      });
    }

    for (const b of this.bowls) b.action = { k: 'eat', t: 'Comer ração', b };

    // 3. Collectible Treats (petisco.glb)
    this.treats = [];
    this.batch = new RigBatch(this.group, treats.length);
    for (const [x, y, z] of treats || []) {
      const { scene: model } = this.modelLoader.cloneInstance('petisco', tier);
      model.scale.setScalar(1.05);
      model.position.set(x, y + 0.08, z);
      this.treats.push({
        parts: this.batch.bind(model),
        p: V(x, y, z),
        m: model,
        on: true
      });
    }
    this.batch.setLOD(this.modelLoader, 'petisco', tier);
  }

  swapQuality(tier) {
    if (this.litter && this.litterModel) {
      this.group.remove(this.litterModel);
      const { scene: model } = this.modelLoader.cloneInstance('caixa_areia', tier);
      model.scale.setScalar(this.litter.scale);
      model.position.set(this.litter.x, this.litter.y, this.litter.z);
      if (this.litter.rotY) model.rotation.y = this.litter.rotY;
      this.group.add(model);
      this.litterModel = model;
      this.litterScoop = model.getObjectByName('scoop');
      this.litterScoopBase = this.litterScoop ? this.litterScoop.rotation.clone() : null;
    }

    for (const b of this.bowls) {
      this.group.remove(b.model);
      const { scene: model } = this.modelLoader.cloneInstance('tigela', tier);
      model.scale.setScalar(b.scale);
      model.position.set(b.x, b.y, b.z);
      if (b.rotY) model.rotation.y = b.rotY;
      this.group.add(model);
      b.model = model;
      b.foodNode = model.getObjectByName('food');
      if (b.foodNode) b.foodNode.visible = b.t <= 0;
    }

    this.batch.dispose();
    for (const t of this.treats) {
      const wasVis = t.m.visible;
      const prevPos = t.m.position.clone();
      const { scene: model } = this.modelLoader.cloneInstance('petisco', tier);
      model.scale.setScalar(1.05);
      model.position.copy(prevPos);
      model.visible = wasVis;
      t.parts = this.batch.bind(model);
      t.m = model;
    }
    this.batch.setLOD(this.modelLoader, 'petisco', tier);
  }

  updateVisuals(view) {
    for (const t of this.treats) {
      t.drawn = t.on && t.m.visible && view.sees(t.m.position, 0.12, 0.03);
      if (t.drawn) this.batch.add(t.m, t.parts, 0, t.m.position.distanceToSquared(view.origin));
    }
    this.batch.flush();
    for (const b of this.bowls) b.model.visible = view.sees(b.model.position, 0.16, 0.04);
    if (this.litterModel) this.litterModel.visible = view.sees(this.litterModel.position, 0.42, 0.09);
  }

  resetForGame() {
    for (const t of this.treats) {
      t.on = true;
      t.m.visible = true;
    }
    for (const b of this.bowls) {
      b.t = 0;
      if (b.foodNode) b.foodNode.visible = true;
    }
  }

  hideTitleTableTreat() {
    for (const t of this.treats) {
      t.m.visible = abs(t.p.y - 0.435) > 0.02;
    }
  }

  getUsefulNearby(me, litterCd) {
    if (me.act || !me.on) return null;
    if (
      this.litter &&
      abs(me.p.y - this.litter.y) < 0.35 &&
      hypot(me.p.x - this.litter.x, me.p.z - this.litter.z) < 0.65
    ) {
      return litterCd > 0 ? null : this.digAction;
    }
    for (const b of this.bowls) {
      if (b.t <= 0 && abs(me.p.y - b.y) < 0.25 && hypot(me.p.x - b.x, me.p.z - b.z) < 0.52) {
        return b.action;
      }
    }
    return null;
  }

  consumeBowl(b) {
    b.t = 35;
    if (b.foodNode) b.foodNode.visible = false;
  }

  step(dt, clock, me, mode, onTreatCollected) {
    for (const t of this.treats) {
      if (!t.on) continue;
      t.m.rotation.y = clock * 1.4 + t.p.x;
      t.m.position.y = t.p.y + 0.08 + 0.018 * sin(clock * 2.6 + t.p.z);
      if (
        mode === 'play' &&
        !me.dead &&
        hypot(t.p.x - me.p.x, t.p.z - me.p.z) < 0.34 &&
        abs(t.p.y - me.p.y) < 0.42
      ) {
        t.on = false;
        t.m.visible = false;
        onTreatCollected?.(t);
      }
    }

    for (const b of this.bowls) {
      if (b.t > 0) {
        b.t -= dt;
        if (b.t <= 0) {
          b.t = 0;
          if (b.foodNode) b.foodNode.visible = true;
        }
      }
    }

    // Subtle scoop rattle while digging in the litter box
    if (this.litterScoop && this.litterScoopBase) {
      if (me.act === 'dig' && me.at < 1.35) {
        this.litterScoop.rotation.set(
          this.litterScoopBase.x + sin(clock * 28) * 0.14,
          this.litterScoopBase.y,
          this.litterScoopBase.z + sin(clock * 21) * 0.1
        );
      } else {
        this.litterScoop.rotation.copy(this.litterScoopBase);
      }
    }
  }

  dispose() {
    this.batch?.dispose();
    while (this.group.children.length) this.group.remove(this.group.children[0]);
    this.bowls = [];
    this.treats = [];
    this.litter = null;
    this.litterModel = null;
  }
}
