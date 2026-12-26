import * as THREE from 'three';

// As hierarquias GLB ficam inteiras na CPU. Cada primitiva do mesmo modelo
// usa uma chamada de desenho, com a matriz mundial do respectivo pivô.
export class RigBatch {
  constructor(group, capacity, flash = false) {
    this.group = group;
    this.capacity = capacity;
    this.flash = flash;
    this.tint = new THREE.Color();
    this.parts = [];
    this.count = 0;
    this.distance = Infinity;
    this.distant = null;
  }

  // Um nível de detalhe por lote mantém o número de chamadas estável.
  // As duas variantes validadas compartilham nomes, pivôs e primitivas.
  setLOD(modelLoader, key, tier) {
    this.distant = null;
    this.mobile = false;
    if (tier !== 'high' || !this.parts.length) return;
    const low = modelLoader.cache.mobile.get(key);
    if (!low || low.tier !== 'mobile') return;
    const geo = [];
    low.scene.traverse((n) => {
      if (n.isMesh) geo.push(n.geometry);
    });
    if (geo.length !== this.parts.length) return;
    this.distant = geo;
    this.near = this.parts.map((m) => m.geometry);
  }

  bind(root) {
    const nodes = [];
    root.traverse((node) => {
      if (node.isMesh) nodes.push(node);
    });
    if (!this.parts.length) {
      for (const node of nodes) {
        const m = new THREE.InstancedMesh(node.geometry, node.material, this.capacity);
        m.name = 'batch_' + node.name;
        m.frustumCulled = false; // o teste usa a esfera de cada animal/objeto
        m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        m.receiveShadow = true;
        if (this.flash) {
          m.setColorAt(0, this.tint);
          m.instanceColor.setUsage(THREE.DynamicDrawUsage);
        }
        this.parts.push(m);
        this.group.add(m);
      }
    }
    return nodes;
  }

  add(root, nodes, flash = 0, distanceSq = 0) {
    this.distance = Math.min(this.distance, distanceSq);
    root.updateMatrixWorld(true);
    const slot = this.count++;
    this.tint.setRGB(1 + flash, 1, 1);
    for (let i = 0; i < this.parts.length; i++) {
      const m = this.parts[i];
      m.setMatrixAt(slot, nodes[i].matrixWorld);
      if (this.flash) m.setColorAt(slot, this.tint);
    }
  }

  flush() {
    if (this.distant && this.count) {
      const mobile = this.distance > (this.mobile ? 5.3 : 7.3);
      if (mobile !== this.mobile) {
        const geometry = mobile ? this.distant : this.near;
        for (let i = 0; i < this.parts.length; i++) this.parts[i].geometry = geometry[i];
        this.mobile = mobile;
      }
    }
    this.distance = Infinity;
    for (let i = 0; i < this.parts.length; i++) {
      const m = this.parts[i];
      m.visible = this.count > 0;
      m.count = this.count;
      if (!m.visible) continue;
      m.instanceMatrix.needsUpdate = true;
      if (this.flash) m.instanceColor.needsUpdate = true;
    }
    this.count = 0;
  }

  dispose() {
    for (const m of this.parts) {
      this.group.remove(m);
      m.dispose(); // a geometria e o material pertencem ao cache do GLB
    }
    this.parts.length = 0;
    this.count = 0;
    this.distance = Infinity;
    this.distant = this.near = null;
  }
}

export class ViewVolume {
  constructor(physics) {
    this.physics = physics;
    this.frustum = new THREE.Frustum();
    this.projection = new THREE.Matrix4();
    this.sphere = new THREE.Sphere();
    this.stairs = new THREE.Box3();
  }

  update(camera) {
    camera.updateMatrixWorld();
    this.projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.frustum.setFromProjectionMatrix(this.projection);
    this.origin = camera.position;
    const { floor2Y: f, stairwell: h } = this.physics.bounds;
    this.stairs.min.set(h.x0 - 0.15, f - 0.2, -0.15);
    this.stairs.max.set(h.x1 + 0.15, f + 0.15, h.z1 + 0.15);
    this.throughStairs = this.frustum.intersectsBox(this.stairs);
  }

  sees(p, r, offset = 0) {
    this.sphere.center.set(p.x, p.y + offset, p.z);
    this.sphere.radius = r;
    if (!this.frustum.intersectsSphere(this.sphere)) return false;
    // A laje inteira é opaca exceto no vão da escada. A margem inclui a
    // esfera e conserva objetos parcialmente visíveis junto à abertura.
    const eye = this.origin,
      floor = this.physics.bounds.floor2Y;
    const y = p.y + offset;
    if ((eye.y > floor && y + r < floor - 0.14) || (eye.y < floor - 0.14 && y - r > floor)) {
      if (!this.throughStairs) return false;
      const t = (floor - eye.y) / (y - eye.y);
      const x = eye.x + (p.x - eye.x) * t,
        z = eye.z + (p.z - eye.z) * t;
      const hole = this.physics.bounds.stairwell;
      if (x < hole.x0 - r || x > hole.x1 + r || z > hole.z1 + r) return false;
    }
    // Oculta apenas quando uma mesma parede opaca cobre a esfera inteira.
    const walls = this.physics.struct;
    for (let i = 0; i < walls.length; i++) {
      const w = walls[i];
      if (!w.wall) continue;
      const alongX = w.x1 - w.x0 < w.z1 - w.z0;
      const axis = alongX ? eye.x : eye.z;
      const da = (alongX ? p.x : p.z) - axis;
      const delta = (alongX ? w.x0 + w.x1 : w.z0 + w.z1) * 0.5 - axis;
      if (da * delta <= 0 || Math.abs(da) <= Math.abs(delta) + r) continue;
      const t = delta / da,
        dr = Math.abs(da) - r;
      const dy = y - eye.y,
        yy = eye.y + dy * t,
        ry = t * r * (1 + Math.abs(dy) / dr);
      if (yy - ry < w.y0 || yy + ry > w.y1) continue;
      const u = alongX ? eye.z : eye.x;
      const du = (alongX ? p.z : p.x) - u;
      const x = u + du * t,
        rx = t * r * (1 + Math.abs(du) / dr);
      if (x - rx > (alongX ? w.z0 : w.x0) && x + rx < (alongX ? w.z1 : w.x1)) return false;
    }
    return true;
  }
}
