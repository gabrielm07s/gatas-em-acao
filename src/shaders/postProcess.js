import * as THREE from 'three';
import { max, min } from '../core/math.js';

export class PostProcessor {
  constructor(renderer) {
    this.renderer = renderer;
    this.shock = [0, 1].map(() => ({ p: new THREE.Vector3(0, -9, 0), t: 1 }));
    this.hurt = 0;
    this.zoom = 0;

    this.fsCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const quad = new THREE.PlaneGeometry(2, 2);
    const vs = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}';
    const mk = (fs, uniforms) => {
      const s = new THREE.Scene();
      const m = new THREE.ShaderMaterial({
        vertexShader: vs,
        fragmentShader: 'varying vec2 u;' + fs,
        uniforms,
        depthTest: false,
        depthWrite: false
      });
      const mesh = new THREE.Mesh(quad, m);
      mesh.frustumCulled = false;
      s.add(mesh);
      return { s, u: m.uniforms };
    };

    const mkRt = (o) => {
      const r = new THREE.WebGLRenderTarget(4, 4, {
        type: THREE.HalfFloatType,
        format: THREE.RGBAFormat,
        ...o
      });
      return r;
    };

    this.rt = mkRt({ samples: 4 });
    this.a = mkRt({ depthBuffer: false });
    this.b = mkRt({ depthBuffer: false });

    this.down = mk(
      'uniform sampler2D t;uniform vec2 px;void main(){vec3 c=vec3(0.);for(int i=0;i<4;i++){vec2 o=vec2(i%2,i/2)*2.-1.;vec3 s=min(texture2D(t,u+o*px).rgb,vec3(12.));c+=s/(1.+max(s.r,max(s.g,s.b))*.25);}c*=.25;float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c*smoothstep(.78,1.95,l),1.);}',
      { t: { value: null }, px: { value: new THREE.Vector2() } }
    );
    this.blur = mk(
      'uniform sampler2D t;uniform vec2 d;void main(){vec3 c=texture2D(t,u).rgb*.2;for(int i=1;i<5;i++){float w=.2*exp(-float(i*i)*.09);c+=(texture2D(t,u+d*float(i)).rgb+texture2D(t,u-d*float(i)).rgb)*w;}gl_FragColor=vec4(c*.72,1.);}',
      { t: { value: null }, d: { value: new THREE.Vector2() } }
    );
    this.fin = mk(
      /* glsl */ `
      uniform sampler2D t,b;
      uniform vec4 s0,s1;
      uniform float as,hurt,zoom,ex;
      vec2 onda(vec2 p,vec4 s){
        if(s.w>=1.)return vec2(0.);
        vec2 d=(p-s.xy)*vec2(as,1.);
        float r=length(d),R=s.z*(1.-pow(1.-s.w,2.5));
        float w=.07+.05*s.w;
        float k=(r-R)/w;
        return -d/max(r,.001)/vec2(as,1.)*exp(-k*k)*k*.035*(1.-s.w)*(1.-s.w);
      }
      vec3 aces(vec3 x){
        x*=.78;
        mat3 a=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777);
        mat3 c=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);
        x=a*x;
        x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.4329510)+.238081);
        return clamp(c*x,0.,1.);
      }
      void main(){
        vec2 p=u+onda(u,s0)+onda(u,s1);
        vec2 q=p-.5;
        float ca=(.0010+.004*hurt+.0035*zoom)*dot(q,q)*4.;
        vec3 c=vec3(texture2D(t,p+q*ca).r,texture2D(t,p).g,texture2D(t,p-q*ca).b);
        c+=texture2D(b,p).rgb*.38;
        if(zoom>0.){
          vec3 z=vec3(0.);
          for(int i=1;i<5;i++)z+=texture2D(t,p-q*float(i)*.014*zoom).rgb;
          c=mix(c,z*.25,smoothstep(.12,.45,length(q))*.7*zoom);
        }
        c*=1.-dot(q,q)*.50;
        c=aces(c*ex);
        c=mix(vec3(dot(c,vec3(.25,.6,.15))),c,1.08);
        c=mix(12.92*c,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));
        c+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.;
        gl_FragColor=vec4(c,1.);
      }`,
      {
        t: { value: null },
        b: { value: null },
        s0: { value: new THREE.Vector4(0, 0, 0, 1) },
        s1: { value: new THREE.Vector4(0, 0, 0, 1) },
        as: { value: 1 },
        hurt: { value: 0 },
        zoom: { value: 0 },
        ex: { value: 1.18 }
      }
    );
  }

  setSamples(samples) {
    if (this.rt.samples !== samples) {
      this.rt.samples = samples;
      this.rt.dispose();
    }
  }

  resize(widthPx, heightPx) {
    this.rt.setSize(max(1, widthPx), max(1, heightPx));
    this.a.setSize(max(1, widthPx >> 2), max(1, heightPx >> 2));
    this.b.setSize(max(1, widthPx >> 2), max(1, heightPx >> 2));
  }

  shockAt(pos) {
    const s = this.shock.find((k) => k.t >= 1) || this.shock[0];
    s.p.copy(pos);
    s.t = 0;
  }

  update(dt) {
    for (const s of this.shock) {
      if (s.t < 1) s.t = min(1, s.t + dt / 0.55);
    }
    this.hurt = max(0, this.hurt - dt * 2);
    this.zoom = max(0, this.zoom - dt * 4);
    this.fin.u.hurt.value = this.hurt;
    this.fin.u.zoom.value = this.zoom;
  }

  render(scene, camera) {
    const r = this.renderer;
    const go = (pass, target) => {
      r.setRenderTarget(target);
      r.render(pass.s, this.fsCam);
    };
    const w = this.a.width;
    const h = this.a.height;

    r.setRenderTarget(this.rt);
    r.render(scene, camera);

    this.down.u.t.value = this.rt.texture;
    this.down.u.px.value.set(1 / this.rt.width, 1 / this.rt.height);
    go(this.down, this.a);

    this.blur.u.t.value = this.a.texture;
    this.blur.u.d.value.set(1.6 / w, 0);
    go(this.blur, this.b);
    this.blur.u.t.value = this.b.texture;
    this.blur.u.d.value.set(0, 1.6 / h);
    go(this.blur, this.a);

    this.blur.u.t.value = this.a.texture;
    this.blur.u.d.value.set(3.4 / w, 0);
    go(this.blur, this.b);
    this.blur.u.t.value = this.b.texture;
    this.blur.u.d.value.set(0, 3.4 / h);
    go(this.blur, this.a);

    const f = this.fin.u;
    f.t.value = this.rt.texture;
    f.b.value = this.a.texture;
    f.as.value = camera.aspect;
    [f.s0, f.s1].forEach((s, i) => {
      const k = this.shock[i];
      if (k.t >= 1) {
        s.value.w = 1;
        return;
      }
      const v = k.p.clone().project(camera);
      const d = k.p.distanceTo(camera.position);
      s.value.set(v.x * 0.5 + 0.5, v.y * 0.5 + 0.5, v.z < 1 ? (1.25 / max(0.6, d)) * 0.9 : 0, v.z < 1 ? k.t : 1);
    });
    go(this.fin, null);
  }
}
