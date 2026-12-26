import * as THREE from 'three';
import { patchMaterial } from '../shaders/materialPatch.js';
import { TILE_GLSL, createTileMaterial } from '../shaders/tileShader.js';

export function makeMaterials(G, TX, winU) {
  const mats = {};
  const { wood, fabric, granite, plaster, ceramic, tile } = TX.pbr;
  const S = (n, p, o = {}) =>
    (mats[n] = patchMaterial(new THREE.MeshStandardMaterial({ vertexColors: true, ...p }), G, o));
  const F = (n, p, o = {}) =>
    (mats[n] = patchMaterial(new THREE.MeshLambertMaterial({ vertexColors: true, ...p }), G, { key: n, ...o }));

  S('paint', { roughness: 0.62, envMapIntensity: 0.5 });
  S('gloss', { roughness: 0.16, envMapIntensity: 1 });
  S('metal', { roughness: 0.28, metalness: 1, envMapIntensity: 1.6 });
  S('steel', { roughness: 0.23, metalness: 0.82, envMapIntensity: 1.78, side: THREE.DoubleSide });
  S('ovenGlass', {
    transparent: true,
    roughness: 0.105,
    metalness: 0.46,
    opacity: 0.51,
    envMapIntensity: 1.6,
    depthWrite: false
  });
  S('mirror', { roughness: 0.03, metalness: 1, envMapIntensity: 2 });
  S('wood', { ...wood, roughness: 0.58, bumpScale: 0.36, envMapIntensity: 0.72 });
  S(
    'fabric',
    { ...fabric, bumpScale: 0.62, roughness: 0.96, envMapIntensity: 0.34 },
    {
      fEnd: 'float rm=pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.);outgoingLight+=diffuseColor.rgb*rm*.35*(gi.r+gi.g);'
    }
  );

  const cloth = { ...fabric, side: THREE.DoubleSide, bumpScale: 0.69, roughness: 0.95, envMapIntensity: 0.32 };
  S('plush', cloth);
  S('quilt', cloth, {
    fColor: 'float seam=length(sin(vMapUv*vec2(3.3,2.6)));diffuseColor.rgb*=.89+.11*smoothstep(.0,.53,seam);'
  });
  S('throw', cloth, {
    fColor:
      'float band=abs(fract(vMapUv.y*.60)-.5);diffuseColor.rgb*=mix(vec3(1.),vec3(.55,.32,.28),1.-smoothstep(.028,.049,band));'
  });

  S(
    'leather',
    { roughness: 0.42, envMapIntensity: 0.7 },
    {
      fNormal: 'normal=normalize(normal+(vec3(vn(vWP*260.),vn(vWP*260.+9.),vn(vWP*260.+17.))-.5)*.22);'
    }
  );
  S('granite', { ...granite, roughness: 0.32, bumpScale: 0.28, envMapIntensity: 1.15 });
  S('mantaF', { ...cloth, map: TX.flor });

  F(
    'mureta',
    {},
    {
      fPars: `float ra_,tp_;vec2 mp_;
      float racha(vec2 p){vec2 i=floor(p),f=fract(p);float a=9.,b=9.;for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 g=vec2(x,y),o=h33(vec3(i+g,3.)).xy,d=g+o*.86-f;float l=dot(d,d);if(l<a){b=a;a=l;}else if(l<b)b=l;}return sqrt(b)-sqrt(a);}`,
      fColor: /* glsl */ `
      vec3 gm=abs(normalize(cross(dFdx(vWP),dFdy(vWP))));
      tp_=step(.6,gm.y);
      mp_=tp_>.5?vWP.xz:gm.x>.6?vWP.zy:vWP.xy;
      vec4 n1=texture(uN,mp_*.34),n2=texture(uN,mp_*1.5+.3),n3=texture(uN,mp_*7.);
      ra_=(1.-smoothstep(.010,.055,racha(mp_*4.6+(n1.rg-.5)*1.5+(n2.rg-.5)*.95+(n3.rg-.5)*.34)))*smoothstep(.36,.50,n1.b*.5+n2.b*.5);
      float des=smoothstep(.535,.575,n1.r*.34+n2.g*.40+n3.r*.26);
      vec3 cal=vec3(.70,.685,.64)*(.80+.34*n3.g),cim=mix(vec3(.34,.33,.30),vec3(.40,.34,.24),n2.r)*(.65+.7*n3.b);
      float esc_=(1.-tp_)*smoothstep(.40,.62,texture(uN,vec2(mp_.x*1.5,mp_.y*.10)).r)*smoothstep(-.1,.75,vWP.y+(n2.g-.5)*.5);
      diffuseColor.rgb=mix(cal,cim,des*.34);diffuseColor.rgb*=1.-.21*esc_;diffuseColor.rgb*=1.-.32*ra_;`,
      fNormal:
        'vec2 mb=(texture(uN,mp_*4.5).ba-.5)*.7;normal=normalize(normal+(viewMatrix*vec4(tp_>.5?vec3(mb.x,0.,mb.y):vec3(mb.x*.5,mb.y,mb.x*.5),0.)).xyz*.6);'
    }
  );

  S('rug', { ...fabric, map: TX.rug, roughness: 0.96, bumpScale: 1.3, envMapIntensity: 0.27 });
  S('pic', { roughness: 0.4, map: TX.pic, envMapIntensity: 0.4 });
  F('leaf', { side: THREE.DoubleSide }, { fEnd: 'outgoingLight+=diffuseColor.rgb*gi.r*.25;' });
  F(
    'sand',
    {},
    {
      fColor: 'float sg=h13(floor(vWP*260.));diffuseColor.rgb*=.62+.6*sg*sg+.12*vn(vWP*60.);',
      fNormal: 'normal=normalize(normal+(h33(floor(vWP*260.))-.5)*1.1);'
    }
  );
  F('glow', {}, { fEnd: 'outgoingLight=diffuseColor.rgb*2.4;' });
  mats.tv = new THREE.MeshBasicMaterial({ map: TX.tv, color: new THREE.Color(1.1, 1.1, 1.1) });

  mats.wall = patchMaterial(
    new THREE.MeshStandardMaterial({
      ...plaster,
      roughness: 0.96,
      bumpScale: 0.29,
      envMapIntensity: 0.19,
      shadowSide: THREE.FrontSide
    }),
    G,
    {
      u: { uGlaze: { value: tile.map }, uGlazeRM: { value: tile.roughnessMap } },
      vPars: 'varying vec3 vWallAxis;',
      vUv: `vWallAxis=normal;
        vec3 axis=abs(normal);
        vec2 plane=axis.y>.6?position.xz:axis.x>.6?position.zy:position.xy;
        vMapUv=vBumpMapUv=vRoughnessMapUv=plane*1.7;`,
      fPars:
        TILE_GLSL +
        'varying vec3 vWallAxis;uniform sampler2D uGlaze,uGlazeRM;float az_,glazeR_;vec3 gW_;vec2 wp2_;',
      fColor: /* glsl */ `
        gW_=vWallAxis;
        vec3 rp=vWP+gW_*.12;
        vec3 c_=vec3(.80,.77,.71);
        if(rp.y<2.8){if(rp.x>6.6)c_=vec3(.83,.74,.55);}
        else if(rp.z>2.4){if(rp.x<4.6)c_=vec3(.80,.66,.58);else if(rp.x>7.3)c_=vec3(.55,.67,.66);else c_=vec3(.82,.84,.84);}
        if(abs(gW_.y)>.6)c_=vec3(.85,.84,.80);
        wp2_=vMapUv/1.7;
        c_*=.93+.11*texture(uN,wp2_*.13).r+.05*texture(uN,wp2_*2.3).g;
        az_=0.;glazeR_=1.;tG_=0.;tE_=vec2(0.);
        bool ban=rp.y>2.9&&rp.y<4.7&&rp.z>2.4&&rp.x>4.6&&rp.x<7.3;
        bool coz=rp.y>.88&&rp.y<1.5&&rp.x>7.5&&rp.z<3.4&&(rp.z<.4||rp.x>11.6);
        if(abs(gW_.y)<.5&&(ban||coz)){
          az_=1.;
          vec2 tp=wp2_;
          c_=ban?tile(tp,vec2(.2),.0016,vec3(.72,.83,.84),vec3(.80,.89,.89),vec3(.62)):tile(tp,vec2(.15),.0014,vec3(.86,.84,.77),vec3(.93,.91,.86),vec3(.62));
          vec2 uvT=tp/(ban?.8:.6);
          c_*=texture(uGlaze,uvT).rgb;
          vec2 hr=texture(uGlazeRM,uvT).rg;
          glazeR_=mix(.94,.34*hr.g,tG_);
          tE_*=.68+hr.r*.45;
          if(ban&&vWP.y>4.5)c_=mix(c_,vec3(.10,.24,.36),tG_*step(.5,fract((vWP.x+vWP.z)*5.)));
        }
        diffuseColor.rgb*=c_;`,
      fEnd: 'if(az_>.5){float nv=saturate(dot(normal,normalize(vViewPosition)));outgoingLight+=vec3(1.,1.02,1.05)*tG_*(.03+.45*pow(1.-nv,4.))*(gi.r*2.4+gi.g*.6);}',
      key: 'wall',
      fRough: 'roughnessFactor=mix(roughnessFactor,glazeR_,az_);',
      fNormal:
        'vec2 rb=(texture(uN,wp2_*1.9).ba-.5)*(az_>.5?.012:.075);if(az_>.5)rb+=tE_;vec3 rn=abs(gW_.y)>.6?vec3(rb.x,0.,rb.y):abs(gW_.x)>.6?vec3(0.,rb.y,rb.x):vec3(rb,0.);normal=normalize(normal+(viewMatrix*vec4(rn,0.)).xyz);'
    }
  );

  mats.t_sala = createTileMaterial(G, winU, 0xa28068, 0xc2a28a, 0x807065, 0.45, 0.45, 0.0022, 0.3, ceramic);
  mats.t_coz = createTileMaterial(G, winU, 0xb9a284, 0xd6c3a4, 0x8a7b69, 0.4, 0.4, 0.002, 0.24, ceramic);
  mats.t_ban = createTileMaterial(G, winU, 0x9fb0b2, 0xc4d0d0, 0x7e8686, 0.2, 0.2, 0.0018, 0.22, tile);
  mats.t_quarto = createTileMaterial(G, winU, 0xa88972, 0xc8aa93, 0x766459, 0.45, 0.45, 0.002, 0.34, ceramic);
  mats.t_deg = createTileMaterial(G, winU, 0xa57a52, 0xc49a70, 0x4f4034, 0.55, 0.182, 0.0016, 0.32, ceramic);

  S(
    'friso',
    { metalness: 0.68, roughness: 0.38, envMapIntensity: 0.95 },
    {
      fNormal: 'normal=normalize(normal+(viewMatrix*vec4(vec3(sin(vWP.x*1500.)*.35,0.,0.),0.)).xyz);'
    }
  );
  mats.glass = new THREE.MeshStandardMaterial({
    color: 0xcfe6ea,
    transparent: true,
    opacity: 0.17,
    side: THREE.DoubleSide,
    forceSinglePass: true,
    roughness: 0.06,
    envMapIntensity: 0.95,
    depthWrite: false
  });
  mats.cortina = patchMaterial(
    new THREE.MeshLambertMaterial({
      map: fabric.map,
      vertexColors: true,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.72,
      depthWrite: false,
      forceSinglePass: true
    }),
    G,
    {
      key: 'cort',
      vPars: 'uniform float uTime;',
      vMain:
        'transformed.xz+=normal.xz*(1.-uv.y)*(.014*sin(position.y*2.+uTime*.84)+.009*sin(uv.x*10.+uTime*1.25));',
      fEnd: 'outgoingLight+=diffuseColor.rgb*gi.r*.55;'
    }
  );

  return mats;
}
