import { TAU, cos, sin, rr, pick } from '../core/math.js';

// Pequenas gravuras para o corredor e a escada, no mesmo atlas das duas telas da sala.
export function gallery(g) {
  const disk = (x, y, r, c) => {
    g.fillStyle = c;
    g.beginPath();
    g.arc(x, y, r, 0, TAU);
    g.fill();
  };
  const rect = (x, y, w, h, c) => {
    g.fillStyle = c;
    g.fillRect(x, y, w, h);
  };
  const horizon = (y, a, c, phase) => {
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(0, 256);
    for (let i = 0; i <= 256; i += 2) g.lineTo(i, y + a * (sin(i * 0.026 + phase) + 0.28 * cos(i * 0.051)));
    g.lineTo(256, 256);
    g.fill();
  };
  for (let n = 2; n < 8; n++) {
    g.save();
    g.translate(n * 256, 0);
    g.beginPath();
    g.rect(0, 0, 256, 256);
    g.clip();
    if (n === 2 || n === 6) {
      rect(0, 0, 256, 256, n === 2 ? '#87b69f' : '#73594d');
      const fur = n === 2 ? '#1b2225' : '#fbdfbf';
      disk(126, 146, 88, fur);
      g.fillStyle = fur;
      g.beginPath();
      g.moveTo(40, 141);
      g.lineTo(42, 28);
      g.lineTo(119, 91);
      g.lineTo(208, 31);
      g.lineTo(216, 141);
      g.fill();
      for (const x of [88, 164]) {
        disk(x, 135, 16, '#e1bb47');
        disk(x, 135, 8, '#151917');
        disk(x - 4, 129, 3, '#fff5db');
      }
      disk(127, 159, 8, '#ae7567');
      for (let i = 0; i < 3; i++)
        for (const sign of [-1, 1]) {
          g.strokeStyle = '#fbefcf';
          g.lineWidth = 1.7;
          g.beginPath();
          g.moveTo(127 + sign * 38, 159 + i * 9);
          g.lineTo(127 + sign * 114, 150 + 17 * i);
          g.stroke();
        }
    } else if (n === 4) {
      rect(0, 0, 256, 256, '#f0d4a9');
      for (let i = 0; i < 9; i++) {
        const x = 46 + i * 20,
          y = 86 + sin(i * 2.4) * 41;
        g.strokeStyle = '#325852';
        g.lineWidth = 5;
        g.beginPath();
        g.moveTo(128, 218);
        g.lineTo(x, y);
        g.stroke();
        for (let j = 0; j < 6; j++)
          disk(x + cos((j * TAU) / 6) * 12, y + sin((j * TAU) / 6) * 12, 10, i % 2 ? '#fcf1d5' : '#ba563d');
        disk(x, y, 8, '#cb8b32');
      }
      disk(128, 204, 51, '#376f77');
      rect(87, 154, 82, 16, '#215257');
    } else {
      const night = n === 5;
      rect(0, 0, 256, 256, night ? '#385166' : n === 3 ? '#e3b0a1' : '#95c5cf');
      disk(n === 3 ? 174 : 76, 74, 36, night ? '#faedc5' : '#ffda7c');
      horizon(116, 19, night ? '#345369' : '#7c9792', n);
      horizon(146, 21, night ? '#264154' : '#527974', n * 3);
      if (n === 3) {
        rect(60, 84, 33, 111, '#ffe5bd');
        rect(94, 120, 80, 75, '#f0cfb0');
        g.fillStyle = '#a44734';
        g.beginPath();
        g.moveTo(49, 86);
        g.lineTo(76, 45);
        g.lineTo(102, 86);
        g.fill();
        rect(89, 111, 96, 11, '#a44734');
        disk(76, 101, 9, '#694f43');
      }
      horizon(207, 24, night ? '#152f39' : '#285749', n * 0.5);
    }
    g.restore();
  }
}

// Árvores em três planos no fundo da rua. Mantém as janelas claras sem
// sacrificar a silhueta da serra de Araxá.
export function vegetation(g, w, h) {
  for (let i = 0; i < 80; i++) {
    const x = rr(0, w),
      y = rr(0.58, 0.84) * h;
    const size = rr(12, 37),
      hue = pick([73, 85, 92, 108]);
    g.fillStyle = '#644b37';
    g.fillRect(x - size * 0.07, y, size * 0.14, size * 1.62);
    for (let j = 0; j < 135; j++) {
      const a = rr(0, TAU),
        d = rr(0.06, 1),
        dy = sin(a) * d;
      const l = 35 - 12 * dy + rr(-8, 9);
      g.fillStyle = 'hsl(' + hue + ' 26% ' + l + '%)';
      g.beginPath();
      g.arc(x + cos(a) * d * size * 0.86, y + dy * size, size * rr(0.04, 0.28), 0, TAU);
      g.fill();
    }
  }
}
