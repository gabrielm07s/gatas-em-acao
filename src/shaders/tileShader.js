import * as THREE from 'three';
import { patchMaterial } from './materialPatch.js';

export const NWIN = 10;

export function createWindowUniforms() {
  const A = [];
  const B = [];
  const R = [];
  for (let i = 0; i < NWIN; i++) {
    A.push(new THREE.Vector4(0, -99, 0, 0));
    B.push(new THREE.Vector4());
    R.push(new THREE.Vector4());
  }
  return {
    A,
    B,
    R,
    uniforms: {
      uWA: { value: A },
      uWB: { value: B },
      uWR: { value: R }
    }
  };
}

export const TILE_GLSL = /* glsl */ `
float tG_,tM_;vec2 tE_;vec3 tU_,tV_;
vec3 tile(vec2 tp,vec2 sz,float gr,vec3 a,vec3 b,vec3 gc){
  vec2 q=tp/sz,id=floor(q),f=fract(q),m=min(f,1.-f)*sz;
  float e=min(m.x,m.y),fw=max(max(fwidth(tp.x),fwidth(tp.y)),.0003);
  float w=max(gr,fw*.6);
  tG_=mix(1.,smoothstep(w-fw*.6,w+fw*.6+.0006,e),min(1.,gr*2./fw));
  vec2 dir=m.x<m.y?vec2(f.x<.5?-1.:1.,0.):vec2(0.,f.y<.5?-1.:1.);
  tE_=dir*exp(-max(e-gr,0.)*230.)*tG_*.5*min(1.,.0000045/(fw*fw));
  float h=h12(id+sz*17.);
  tM_=texture(uN,tp*.23+h*vec2(7.,3.)).r;
  float veio=(1.-smoothstep(.0,.022,abs(texture(uN,tp*vec2(.13,.42)+h*5.).g-.5)));
  vec3 c=mix(a,b,clamp(h*.55+(tM_-.28)*.9,0.,1.));
  c*=1.-.045*veio*step(.3,sz.x);
  c*=.93+.14*texture(uN,tp*5.).b;
  return mix(gc*(.8+.4*tM_),c,tG_);
}
`;

export const WINREF_GLSL = /* glsl */ `{
  vec3 Vw=normalize(vWP-cameraPosition),Rw=reflect(Vw,wn);
  float fr=.045+.75*pow(1.-saturate(dot(-Vw,wn)),4.);
  for(int i=0;i<${NWIN};i++){
    vec4 a=uWA[i],b=uWB[i],r=uWR[i];
    if(vWP.x<r.x||vWP.z<r.y||vWP.x>r.z||vWP.z>r.w||abs(vWP.y-a.y)>2.4)continue;
    float along=a.w<.5?Rw.x:Rw.z;
    if(abs(along)<.0001) continue;
    float t=(a.w<.5?a.x-vWP.x:a.z-vWP.z)/along;
    if(t<=0.)continue;
    vec3 h=vWP+Rw*t-a.xyz;
    vec2 q=vec2(a.w<.5?h.z:h.x,h.y);
    float bl=.012+t*(.05+.25*roughnessFactor*roughnessFactor);
    vec2 d=abs(q)-b.xy;
    float m=(1.-smoothstep(-bl,bl,d.x))*(1.-smoothstep(-bl,bl,d.y));
    m*=1.-.55*(1.-smoothstep(.0,.03+bl,abs(q.x)));
    reflectedLight.indirectSpecular+=vec3(2.65,2.57,2.48)*uLuz.x*m*fr*(1.-roughnessFactor)*refMask*ao;
  }
}`;

export function createTileMaterial(G, winU, a, b, gc, sx, sy, gr, rough, maps) {
  return patchMaterial(
    new THREE.MeshStandardMaterial({ ...maps, bumpScale: 0.21, roughness: rough * 1.18, envMapIntensity: 0.58 }),
    G,
    {
      key: 'tile',
      vPars: 'uniform vec3 uTS;',
      vUv: `vec3 axis=abs(normal);
            vec2 laid=axis.y>.6?position.xz:axis.x>.6?position.zy:position.xy;
            vMapUv=vBumpMapUv=vRoughnessMapUv=laid/(uTS.xy*4.);`,
      u: {
        ...winU.uniforms,
        uTA: { value: new THREE.Color(a) },
        uTB: { value: new THREE.Color(b) },
        uTG: { value: new THREE.Color(gc) },
        uTS: { value: new THREE.Vector3(sx, sy, gr) }
      },
      fPars: TILE_GLSL + `uniform vec3 uTA,uTB,uTG,uTS;uniform vec4 uWA[${NWIN}],uWB[${NWIN}],uWR[${NWIN}];`,
      fColor: /* glsl */ `
        vec3 gn=abs(normalize(cross(dFdx(vWP),dFdy(vWP))));
        vec2 tp=gn.y>.6?vWP.xz:gn.x>.6?vWP.zy:vWP.xy;
        tU_=gn.x>.6?vec3(0,0,1):vec3(1,0,0);
        tV_=gn.y>.6?vec3(0,0,1):vec3(0,1,0);
        diffuseColor.rgb*=tile(tp,uTS.xy,uTS.z,uTA,uTB,uTG);
      `,
      fRough: 'roughnessFactor=mix(.95,roughnessFactor*(.75+.6*tM_),tG_);',
      fNormal:
        'vec2 und=(texture(uN,tp*.45).ba-.5)*.016;normal=normalize(normal+(viewMatrix*vec4(tU_*(tE_.x+und.x)+tV_*(tE_.y+und.y),0.)).xyz);',
      fLight: 'float refMask=tG_;' + WINREF_GLSL
    }
  );
}
