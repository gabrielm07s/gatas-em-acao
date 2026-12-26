import * as THREE from 'three';
import { R, V, rr } from '../core/math.js';
import { SUN_DIR } from './materialPatch.js';

export function createSunShafts(scene, windows, G, floor2Y, isMobile) {
  const shafts = [];
  const dustP = [];
  const dustK = [];

  for (const w of windows) {
    const U = w.X ? V(1, 0, 0) : V(0, 0, 1);
    const O = w.X ? V(w.c - w.l / 2, w.y, w.at + w.inn * 0.08) : V(w.at + w.inn * 0.08, w.y, w.c - w.l / 2);
    const fl = w.y > floor2Y ? floor2Y : 0;
    if (SUN_DIR.dot(w.X ? V(0, 0, w.inn) : V(w.inn, 0, 0)) <= 0.05) continue;

    const pt = (a, b, c) =>
      O.clone()
        .addScaledVector(U, a)
        .add(V(0, b, 0))
        .addScaledVector(SUN_DIR, c);
    const L = (b) => (O.y + b - fl - 0.015) / -SUN_DIR.y;
    const v = [
      pt(0, 0, 0),
      pt(w.l, 0, 0),
      pt(w.l, w.h, 0),
      pt(0, w.h, 0),
      pt(0, 0, L(0)),
      pt(w.l, 0, L(0)),
      pt(w.l, w.h, L(w.h)),
      pt(0, w.h, L(w.h))
    ];
    const g = new THREE.BufferGeometry().setFromPoints(v);
    const f = [
      0, 1, 2, 0, 2, 3, 5, 4, 7, 5, 7, 6, 4, 0, 3, 4, 3, 7, 1, 5, 6, 1, 6, 2, 3, 2, 6, 3, 6, 7, 4, 5, 1, 4, 1, 0
    ];
    const ce = v.reduce((a, b) => a.add(b), V(0, 0, 0)).multiplyScalar(1 / 8);
    for (let i = 0; i < f.length; i += 3) {
      const [a, b, c] = [v[f[i]], v[f[i + 1]], v[f[i + 2]]];
      const n = b.clone().sub(a).cross(c.clone().sub(a));
      if (n.dot(a.clone().sub(ce)) < 0) [f[i + 1], f[i + 2]] = [f[i + 2], f[i + 1]];
    }
    g.setIndex(f);

    const inv = new THREE.Matrix3().set(U.x, 0, SUN_DIR.x, U.y, 1, SUN_DIR.y, U.z, 0, SUN_DIR.z).invert();
    const mat = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: {
        uTime: G.uTime,
        uCF: G.uFeixe,
        uN: G.uN,
        uO: { value: O },
        uI: { value: inv },
        uS: { value: new THREE.Vector2(w.l, w.h) },
        uF: { value: fl + 0.01 }
      },
      vertexShader:
        'varying vec3 w;void main(){w=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
      fragmentShader: /* glsl */ `
        varying vec3 w;
        uniform vec3 uO;
        uniform mat3 uI;
        uniform vec2 uS;
        uniform float uF,uTime;
        uniform vec3 uCF;
        uniform sampler2D uN;
        void main(){
          vec3 rd=normalize(w-cameraPosition),o=uI*(cameraPosition-uO),d=uI*rd;
          d+=vec3(1e-5);
          vec3 a=(vec3(0.)-o)/d,b=(vec3(uS,9.)-o)/d,n=min(a,b),f=max(a,b);
          float t0=max(max(n.x,n.y),max(n.z,0.)),t1=min(min(f.x,f.y),f.z);
          float tf=(uF-cameraPosition.y)/rd.y;
          if(rd.y<0.)t1=min(t1,tf);
          if(t1<=t0)discard;
          float s=0.;
          for(int i=0;i<5;i++){
            float t=mix(t0,t1,(float(i)+.5)/5.);
            vec3 q=o+d*t,p=cameraPosition+rd*t;
            vec2 e=smoothstep(vec2(0.),vec2(.13),q.xy)*smoothstep(vec2(0.),vec2(.13),uS-q.xy);
            float mu=smoothstep(.0,.05,abs(q.x-uS.x*.5));
            s+=smoothstep(.35,2.4,t)*e.x*e.y*(.55+.45*mu)*(.36+1.04*textureLod(uN,vec2(p.x+p.y*.7,p.z+p.y*.6)*.19+vec2(uTime*.004,-uTime*.003),1.).b)*exp(-q.z*.16);
          }
          s*=(t1-t0)/5.;
          float ph=.55+.75*pow(max(dot(rd,-normalize(vec3(${SUN_DIR.x},${SUN_DIR.y},${SUN_DIR.z}))),0.),3.);
          gl_FragColor=vec4(uCF*(1.-exp(-s*.335*ph)),1.);
        }`
    });

    const m = new THREE.Mesh(g, mat);
    const n = m.clone();
    n.material = mat.clone();
    n.material.uniforms = mat.uniforms;
    n.material.side = THREE.BackSide;
    n.material.depthTest = false;
    m.renderOrder = n.renderOrder = 4;
    scene.add(m, n);
    shafts.push({ m, n, O, inv, w, fl });

    const dustCount = 90;
    for (let i = 0; i < dustCount; i++) {
      const b = R();
      const c = R();
      const p = pt(rr(0.05, 0.95) * w.l, b * w.h, c * L(b * w.h));
      dustP.push(p.x, p.y, p.z);
      dustK.push(R());
    }
  }

  const dg = new THREE.BufferGeometry();
  dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(dustP), 3));
  dg.setAttribute('k', new THREE.BufferAttribute(new Float32Array(dustK), 1));
  const dust = new THREE.Points(
    dg,
    new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      uniforms: { uTime: G.uTime, uH: G.uH, uCF: G.uFeixe },
      vertexShader:
        'attribute float k;varying float a;uniform float uTime,uH;void main(){vec3 p=position+vec3(sin(uTime*.21+k*40.),sin(uTime*.17+k*70.),cos(uTime*.19+k*55.))*.09;vec4 v=viewMatrix*vec4(p,1.);gl_Position=projectionMatrix*v;a=.25+.75*pow(.5+.5*sin(uTime*(.6+k)+k*90.),3.);a*=(1.-smoothstep(2.,9.,-v.z))*smoothstep(.1,.5,-v.z);gl_PointSize=clamp(uH*.00355*(.6+k)/-v.z,1.2,9.);}',
      fragmentShader:
        'varying float a;uniform vec3 uCF;void main(){float r=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(uCF*1.28*(1.-smoothstep(.1,1.,r))*a,1.);}'
    })
  );
  dust.frustumCulled = false;
  dust.renderOrder = 4;
  scene.add(dust);

  const q = V();
  const order = [];
  for (const k of [0, 1, 2]) for (let i = k; i < dustK.length; i += 3) order.push(i);
  dg.setIndex(order);
  const setProfile = (mobile) => {
    // A subamostragem inclui todas as janelas, inclusive as do piso superior.
    dg.setDrawRange(0, mobile ? Math.ceil(dustK.length / 3) : dustK.length);
  };
  setProfile(isMobile);

  return {
    shafts,
    setProfile,
    dust,
    update(camera) {
      const p = camera.position;
      for (const s of shafts) {
        q.copy(p).sub(s.O).applyMatrix3(s.inv);
        const ins =
          q.x > -0.1 && q.x < s.w.l + 0.1 && q.y > -0.1 && q.y < s.w.h + 0.1 && q.z > -0.1 && p.y > s.fl - 0.1;
        const v = p.y > floor2Y - 0.1 === s.fl > 1;
        s.m.visible = v && !ins;
        s.n.visible = v && ins;
      }
    }
  };
}
