import * as THREE from 'three';
import { PI, R, TAU, cos, exp, min, pick, rr, sin, ss } from '../core/math.js';
import { NOISE_GLSL } from './materialPatch.js';

const WHITE = [1, 1, 1];
const AXIS_Z = new THREE.Vector3(0, 0, 1);

export class EffectSystem {
  constructor(scene, G) {
    this.scene = scene;
    this.rings = [];
    this.claws = [];
    this.np = 520;
    this.pp = [];
    this._rot = new THREE.Quaternion();
    this._offset = new THREE.Vector3();
    this.pi = 0;
    this._makeRings();
    this._makeParticles(G);
    this._makeClaws();
  }

  _makeRings() {
    for (let i = 0; i < 8; i++) {
      const g = new THREE.PlaneGeometry(1, 1);
      g.rotateX(-PI / 2);
      const m = new THREE.Mesh(
        g,
        new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.CustomBlending,
          blendSrc: THREE.OneFactor,
          blendDst: THREE.OneMinusSrcAlphaFactor,
          uniforms: {
            uT: { value: 1 },
            uM: { value: 0 },
            uC: { value: new THREE.Color() },
            uB: { value: new THREE.Vector4(-99, -99, 99, 99) }
          },
          vertexShader:
            'varying vec2 u;varying vec3 w;void main(){u=uv*2.-1.;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
          fragmentShader: /* glsl */ `
            ${NOISE_GLSL}
            varying vec2 u;
            varying vec3 w;
            uniform float uT,uM;
            uniform vec3 uC;
            uniform vec4 uB;
            void main(){
              float r=length(u),a=atan(u.y,u.x),e=1.-pow(1.-uT,3.);
              vec2 dir=u/max(r,.001);
              if(uM<.5){
                float wob=(vn(vec3(dir*5.,uT*3.))-.5)*.07;
                float R=e*.92+wob*e;
                float edge=1.-smoothstep(0.,.10*(1.-uT)+.012,abs(r-R));
                float inner=smoothstep(R-.45,R,r)*step(r,R);
                float raios=pow(vn(vec3(dir*11.,1.)),3.)*2.2*(1.-smoothstep(R-.5,R,r))*smoothstep(.02,.25,r)*step(r,R);
                float r2=e*.62;
                float eco=(1.-smoothstep(0.,.03,abs(r-r2)))*.6;
                float poeira=fbm(vec3(u*6.-dir*e*3.,uT*2.))*smoothstep(R-.30,R,r)*(1.-smoothstep(R,R+.06,r));
                float f=pow(1.-uT,1.4);
                vec3 luz=uC*(edge*2.2+eco+raios*.7+inner*.28)*f;
                float al=poeira*.75*f;
                vec2 q=min(w.xz-uB.xy,uB.zw-w.xz);
                float clip=smoothstep(-.01,.02,min(q.x,q.y));
                gl_FragColor=vec4((luz+vec3(.55,.47,.38)*al*.6)*clip,al*clip);
              }else{
                float s=0.;
                for(int i=0;i<3;i++){
                  float R=e-float(i)*.13;
                  if(R>0.)s+=(1.-smoothstep(0.,.022,abs(r-R)))*(1.-float(i)*.28);
                }
                s*=.75+.25*sin(a*22.+uT*30.);
                float f=(1.-uT)*(1.-uT);
                gl_FragColor=vec4(uC*s*f*1.3,s*f*.25);
              }
            }`
        })
      );
      m.visible = false;
      m.frustumCulled = false;
      m.renderOrder = 5;
      this.scene.add(m);
      this.rings.push({ m, t: 1, d: 1 });
    }
  }

  _makeParticles(G) {
    this.pGeo = new THREE.BufferGeometry();
    this.pGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.np * 3).fill(-99), 3));
    this.pGeo.setAttribute('c', new THREE.BufferAttribute(new Float32Array(this.np * 4), 4));
    this.pGeo.setAttribute('k', new THREE.BufferAttribute(new Float32Array(this.np * 2), 2));
    for (let i = 0; i < this.np; i++) this.pp.push({ t: 1, d: 0 });
    const m = new THREE.Points(
      this.pGeo,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        uniforms: { uH: G.uH },
        vertexShader:
          'attribute vec4 c;attribute vec2 k;varying vec4 v;varying float q;uniform float uH;void main(){v=c;q=k.y;vec4 p=viewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=min(180.,k.x*uH/-p.z);}',
        fragmentShader: /* glsl */ `
          varying vec4 v;
          varying float q;
          void main(){
            vec2 p=gl_PointCoord*2.-1.;
            float a;
            if(q<.5)a=(1.-smoothstep(0.,1.,length(p)))*.55;
            else if(q<1.5)a=1.-smoothstep(.8,1.,max(abs(p.x)*1.1+abs(p.y)*.5,abs(p.y)));
            else if(q<2.5){float s=abs(p.x)*abs(p.y)*9.+length(p);a=1.-smoothstep(.75,1.,s);}
            else{p.y=-p.y;p.y-=sqrt(abs(p.x))*.62-.28;a=1.-smoothstep(.62,.72,length(p*vec2(.92,1.)));}
            if(a*v.a<.01)discard;
            gl_FragColor=vec4(v.rgb,a*v.a);
          }`
      })
    );
    m.frustumCulled = false;
    m.renderOrder = 7;
    this.scene.add(m);
    this.particles = m;
    m.visible = false;
  }

  _makeClaws() {
    for (let i = 0; i < 4; i++) {
      const m = new THREE.Mesh(
        new THREE.PlaneGeometry(1, 1, 20, 6),
        new THREE.ShaderMaterial({
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
          blending: THREE.AdditiveBlending,
          uniforms: { uT: { value: 1 }, uS: { value: 1 } },
          vertexShader:
            'varying vec2 u;uniform float uS;void main(){u=uv;float a=(uv.x-.5)*2.3*uS,r=.36+.03*uv.y;vec3 p=vec3(sin(a)*r,(uv.y-.5)*.17-(uv.x-.5)*.17,cos(a)*r);gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',
          fragmentShader: /* glsl */ `
            varying vec2 u;
            uniform float uT;
            void main(){
              float s=0.;
              for(int i=0;i<4;i++){
                float y=(float(i)+.5)/4.;
                float w=.055*sin(3.1416*clamp(u.x,0.,1.));
                s+=1.-smoothstep(w*.15,w+.0001,abs(u.y-y-.03*sin(u.x*5.)));
              }
              float hd=uT*1.5;
              float tr=smoothstep(hd-.75,hd,u.x)*step(u.x,hd);
              s*=tr*(1.-smoothstep(.55,1.,uT));
              if(s<.01)discard;
              gl_FragColor=vec4(vec3(2.6,2.3,1.9)*s,s);
            }`
        })
      );
      m.visible = false;
      m.renderOrder = 6;
      m.frustumCulled = false;
      this.scene.add(m);
      this.claws.push({ m, t: 1, fix: false });
    }
  }

  ring(p, size, dur, mode, color, b = null, rot = null) {
    let r = this.rings[0];
    for (const candidate of this.rings) {
      if (candidate.t >= 1) {
        r = candidate;
        break;
      }
    }
    r.t = 0;
    r.d = dur;
    r.m.visible = true;
    r.m.position.copy(p);
    r.m.scale.setScalar(size);
    const u = r.m.material.uniforms;
    u.uM.value = mode;
    u.uC.value.setRGB(color[0], color[1], color[2]);
    if (b) u.uB.value.set(b.x0, b.z0, b.x1, b.z1);
    else u.uB.value.set(-99, -99, 99, 99);
    if (rot) r.m.quaternion.copy(rot);
    else r.m.quaternion.identity();
  }

  puff(n, x, y, z, o, vx = 0) {
    for (let i = 0; i < n; i++) {
      const p = this.pp[(this.pi = (this.pi + 1) % this.np)];
      const a = R() * TAU;
      const s = (o.s ?? 1) * rr(0.35, 1);
      p.t = 0;
      p.d = (o.d ?? 0.7) * rr(0.6, 1.2);
      p.x = x + cos(a) * (o.r ?? 0.05) * R();
      p.y = y + (o.h ?? 0) * R();
      p.z = z + sin(a) * (o.r ?? 0.05) * R();
      p.vx = cos(a) * s + vx;
      p.vy = (o.up ?? 1) * rr(0.4, 1);
      p.vz = sin(a) * s;
      p.g = o.g ?? 5;
      p.sz = (o.sz ?? 0.03) * rr(0.6, 1.3);
      p.k = o.k ?? 0;
      p.c = o.cs ? pick(o.cs) : (o.c ?? WHITE);
      p.a = o.a ?? 1;
      p.fl = y - (o.fl ?? 0);
    }
    this.particles.visible = true;
  }

  triggerClaw(combo) {
    const c = this.claws[combo % 2];
    c.t = 0;
    c.fix = false;
    c.m.scale.setScalar(1);
    c.m.visible = true;
    c.m.material.uniforms.uS.value = combo % 2 ? -1 : 1;
  }

  triggerCoelhoSlash(index, pos, camera) {
    const u = this.claws[2 + (index % 2)];
    u.t = 0;
    u.fix = true;
    u.m.visible = true;
    u.m.material.uniforms.uS.value = index % 2 ? -1 : 1;
    const qa = this._rot.setFromAxisAngle(AXIS_Z, rr(-0.9, 0.9) + (index % 2 ? 0.5 : -0.5));
    u.m.quaternion.copy(camera.quaternion).multiply(qa);
    u.m.scale.setScalar(rr(0.55, 0.72));
    const offset = this._offset.set(0, 0, 0.17).applyQuaternion(camera.quaternion);
    u.m.position.copy(pos).add(offset);
  }

  _updateParticles(dt) {
    let active = false;
    const P = this.pGeo.attributes.position;
    const C = this.pGeo.attributes.c;
    const K = this.pGeo.attributes.k;
    for (let i = 0; i < this.np; i++) {
      const p = this.pp[i];
      if (p.t >= 1) {
        if (p.d) {
          p.d = 0;
          P.setY(i, -99);
        }
        continue;
      }
      active = true;
      p.t += dt / p.d;
      p.vy -= p.g * dt;
      const dr = exp(-dt * (p.k === 0 ? 3.2 : 0.8));
      p.vx *= dr;
      p.vz *= dr;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.z += p.vz * dt;
      if (p.y < p.fl + 0.006 && p.vy < 0 && p.g > 0) {
        p.y = p.fl + 0.006;
        p.vy *= -0.3;
        p.vx *= 0.5;
        p.vz *= 0.5;
      }
      P.setXYZ(i, p.x, p.y, p.z);
      C.setXYZW(i, p.c[0], p.c[1], p.c[2], p.a * (1 - ss(0.55, 1, p.t)));
      K.setXY(i, p.sz * (p.k === 0 ? 1 + p.t * 2.2 : 1), p.k);
    }
    this.particles.visible = active;
    if (active) P.needsUpdate = C.needsUpdate = K.needsUpdate = true;
  }

  update(dt, me, visY) {
    if (this.particles.visible) this._updateParticles(dt);

    // Rings
    for (const r of this.rings) {
      if (r.t < 1) {
        r.t += dt / r.d;
        r.m.material.uniforms.uT.value = min(1, r.t);
        if (r.t >= 1) r.m.visible = false;
      }
    }

    // Claw arcs
    for (const u of this.claws) {
      if (u.t >= 1) {
        u.m.visible = false;
        continue;
      }
      u.t += dt / (u.fix ? 0.17 : 0.24);
      u.m.material.uniforms.uT.value = min(1, u.t);
      if (!u.fix && me) {
        u.m.position.set(me.p.x + sin(me.yaw) * 0.12, visY + 0.18, me.p.z + cos(me.yaw) * 0.12);
        u.m.rotation.set(0, me.yaw, 0);
      }
    }
  }
}
