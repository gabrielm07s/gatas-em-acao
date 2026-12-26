import * as THREE from 'three';

export const SUN_DIR = new THREE.Vector3(0.62, -0.55, -0.66).normalize();

export const NOISE_GLSL = /* glsl */ `
float h12(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float h13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
vec3 h33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
float vn(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);
 return mix(mix(mix(h13(i),h13(i+vec3(1,0,0)),f.x),mix(h13(i+vec3(0,1,0)),h13(i+vec3(1,1,0)),f.x),f.y),
            mix(mix(h13(i+vec3(0,0,1)),h13(i+vec3(1,0,1)),f.x),mix(h13(i+vec3(0,1,1)),h13(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){return vn(p)*.5+vn(p*2.1+3.)*.3+vn(p*4.3+7.)*.2;}
`;

export function createGlobalUniforms() {
  return {
    uTime: { value: 0 },
    uAO: { value: null },
    uGI: { value: null },
    uVMin: { value: new THREE.Vector3(-0.3, -0.3, -0.3) },
    uVSize: { value: new THREE.Vector3(12.6, 6.3, 7.65) },
    uCat: { value: [0, 1, 2, 3].map(() => new THREE.Vector4(0, -9, 0, 0.01)) },
    uSky: { value: new THREE.Color(0.86, 0.94, 1.06) },
    uWarm: { value: new THREE.Color(1.16, 0.9, 0.64) },
    uN: { value: null },
    uLuz: { value: new THREE.Vector2(1, 1) },
    uFeixe: { value: new THREE.Color(1.25, 0.86, 0.5) },
    uRimColor: { value: new THREE.Color(1.0, 0.9, 0.78) },
    uRimBoost: { value: 1.0 },
    uCatFlash: { value: 0 },
    uZoomies: { value: 0 },
    uH: { value: 800 }
  };
}

/**
 * Injects baked 3D GI, volumetric AO, and analytical cat contact shadows into PBR materials.
 */
export function patchMaterial(mat, G, o = {}) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, G, o.u || {});
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWP;\n' + (o.vPars || ''))
      .replace('#include <uv_vertex>', '#include <uv_vertex>\n' + (o.vUv || ''))
      .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n' + (o.vNormal || ''))
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + (o.vMain || ''))
      .replace(
        '#include <project_vertex>',
        `#include <project_vertex>
        vec4 wp_=vec4(transformed,1.);
        #ifdef USE_INSTANCING
        wp_=instanceMatrix*wp_;
        #endif
        vWP=(modelMatrix*wp_).xyz;`
      );
    s.fragmentShader = s.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        varying vec3 vWP;
        uniform sampler3D uAO,uGI;
        uniform sampler2D uN;
        uniform vec3 uVMin,uVSize,uSky,uWarm;
        uniform float uTime;
        uniform vec2 uLuz;
        uniform vec4 uCat[4];
        ${NOISE_GLSL}${o.fPars || ''}`
      )
      .replace('#include <color_fragment>', '#include <color_fragment>\n' + (o.fColor || ''))
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + (o.fRough || ''))
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + (o.fNormal || ''))
      .replace(
        '#include <aomap_fragment>',
        /* glsl */ `
        #include <aomap_fragment>
        vec3 wn=inverseTransformDirection(normal,viewMatrix);
        vec2 gi=texture(uGI,(vWP+wn*.2-uVMin)/uVSize).rg;gi*=gi*uLuz;
        float occ=texture(uAO,(vWP+wn*.09-uVMin)/uVSize).r;
        float ao=1.-.82*smoothstep(.30,.92,occ);
        ${
          o.self
            ? ''
            : `for(int i=0;i<4;i++){
                vec3 part = uCat[i].xyz-vWP;
                float dist = length(part)+1e-4, radius = uCat[i].w;
                float facing = clamp(dot(wn,part/dist)*.75+.25,0.,1.);
                ao *= 1.-.9*facing*min(1.,radius*radius/(dist*dist));
              }`
        }
        vec3 irr=(uSky*(gi.r*4.2+.36*uLuz.x)+uWarm*gi.g*1.75)*(.88+.12*wn.y);
        reflectedLight.indirectDiffuse=(material.diffuseColor*irr*.91+reflectedLight.indirectDiffuse*.10)*ao;
        reflectedLight.directDiffuse*=.55+.45*ao;
        reflectedLight.directSpecular*=.66+.34*ao;
        reflectedLight.indirectSpecular*=(gi.r*2.2+gi.g*.8+.12*uLuz.x)*ao;
        ${o.fLight || ''}`
      )
      .replace('#include <opaque_fragment>', (o.fEnd || '') + '\n#include <opaque_fragment>');
  };
  const key = o.key || JSON.stringify([o.vUv, o.vMain, o.fColor, o.fRough, o.fNormal, o.fLight, o.fEnd, o.self]);
  mat.customProgramCacheKey = () => key;
  return mat;
}

/** O componente vermelho da cor da instância transporta a intensidade do impacto. */
export function applyChitin(mat, wing) {
  mat.customProgramCacheKey = () => (wing ? 'wing' : 'shell');
  mat.onBeforeCompile = (shader) => {
    shader.vertexShader =
      'varying float vHit;\n' +
      shader.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvHit=instanceColor.r-1.;');
    shader.fragmentShader =
      'varying float vHit;\n' +
      shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        `float rim=pow(1.-saturate(dot(normal,normalize(vViewPosition))),2.);
       outgoingLight+=rim*${wing ? 'vec3(.31,.33,.25)' : 'vec3(.13,.072,.035)'};
       outgoingLight+=vec3(1.35,.31,.08)*vHit;
       #include <opaque_fragment>`
      );
  };
}
