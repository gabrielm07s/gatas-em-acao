// Controle lento da resolução 3D. Usa janelas inteiras de tempo real para
// não reagir a um único quadro caro, ao hitstop ou ao reinício da aba.
export class Resolution {
  constructor() {
    this.configure(1, 1, false);
  }

  configure(width, height, mobile) {
    this.scale = 1;
    this.target = mobile ? 45 : 60;
    const floor = mobile ? 260000 : 720000;
    this.min = Math.min(1, Math.max(0.55, Math.sqrt(floor / (width * height))));
    this.seconds = this.frames = this.fast = 0;
    this.wait = 0.12;
    this.windowTime = this.windowFrames = 0;
    this.initial = true;
    this.restoreDelay = 0;
  }

  sample(dt) {
    if (dt <= 0) return false;
    if (this.wait > 0) {
      this.wait -= dt;
      return false;
    }
    dt = Math.min(dt, 0.05);
    this.seconds += dt;
    this.frames++;
    // No início o navegador pode enfileirar dezenas de quadros antes
    // de esperar a GPU. Uma janela curta detecta a queda sustentada.
    this.windowTime += dt;
    this.windowFrames++;
    let overloaded = false;
    let fps = this.frames / this.seconds;
    if (this.windowFrames === 12) {
      const recent = this.windowFrames / this.windowTime;
      if (this.initial && recent < this.target * 0.76) {
        fps = recent;
        overloaded = true;
      }
      this.windowTime = this.windowFrames = 0;
    }
    if (!overloaded && this.seconds < (this.initial ? 0.55 : 0.92)) return false;
    if (this.initial && fps >= this.target * 0.935 && this.seconds < 1.15) return false;
    this.initial = false;
    this.restoreDelay = Math.max(0, this.restoreDelay - this.seconds);
    this.frames = this.seconds = this.windowFrames = this.windowTime = 0;
    let next = this.scale;
    if (fps < this.target * 0.935 && this.scale > this.min) {
      // Estima em 18% a parcela fixa (geometria e composição de saída).
      // O restante diminui com a área dos alvos 3D. Deixa margem para o combate.
      const budget = fps / (this.target * 1.18);
      const ratio = Math.sqrt(Math.max(0, (budget - 0.18) / 0.82));
      next = Math.max(this.min, Math.floor(this.scale * ratio * 16) / 16);
      this.restoreDelay = 4;
    }
    this.fast = this.scale < 1 && fps > this.target * 1.22 && !this.restoreDelay ? this.fast + 1 : 0;
    if (this.fast >= 3 && this.scale < 1) next = Math.min(1, this.scale + 0.0625);
    if (next === this.scale) return false;
    this.fast = 0;
    this.wait = 0.25;
    this.scale = next;
    return true;
  }
}
