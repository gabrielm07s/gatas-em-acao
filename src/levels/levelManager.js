import { LEVEL1_META, buildLevel1CasaAraxa } from './level1_casa_araxa.js';

/**
 * Decoupled Level Registry & Manager.
 * Ready for future levels (e.g. Level 2: Quintal à Noite) without touching core game loop.
 */
export const LEVEL_REGISTRY = {
  level1_casa_araxa: {
    meta: LEVEL1_META,
    playable: true,
    build: buildLevel1CasaAraxa
  },
  level2_quintal_noite: {
    meta: {
      id: 'level2_quintal_noite',
      nome: 'Fase 2 — Quintal à Noite (Em breve)',
      subtitulo: 'Muro, varal, jardim e baratas voadoras noturnas',
      floor2Y: 2.2,
      bounds: { w: 16, d: 12, top: 6 }
    },
    playable: false,
    build: null
  }
};

export class LevelManager {
  constructor(scene, renderer, globalUniforms) {
    this.scene = scene;
    this.renderer = renderer;
    this.G = globalUniforms;
    this.currentId = null;
    this.current = null;
  }

  getAvailableLevels() {
    return Object.values(LEVEL_REGISTRY).map((l) => ({
      ...l.meta,
      playable: l.playable
    }));
  }

  load(levelId, isMobile = false) {
    const entry = LEVEL_REGISTRY[levelId];
    if (!entry || !entry.playable || !entry.build) {
      throw new Error(`Fase indisponível ou não implementada: ${levelId}`);
    }
    this.disposeCurrent();
    this.currentId = levelId;
    this.current = entry.build(this.scene, this.renderer, this.G, isMobile);
    return this.current;
  }

  disposeCurrent() {
    if (this.current) {
      this.current.dispose?.();
      this.current = null;
      this.currentId = null;
    }
  }
}
