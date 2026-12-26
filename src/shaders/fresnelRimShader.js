/**
 * Adds a subtle Fresnel / rim-light response to GLB PBR materials,
 * preserving matte fur roughness and supporting hit-flash feedback.
 */
export function applyFresnelRim(
  material,
  G,
  { rimStrength = 0.36, rimPower = 2.6, rimColor = null, keyTag = 'glb_rim' } = {}
) {
  if (!material || material.userData._fresnelPatched) return material;
  material.userData._fresnelPatched = true;

  const localColor = rimColor ? { value: rimColor.clone() } : G.uRimColor;

  material.onBeforeCompile = (shader) => {
    shader.uniforms.uRimColor = localColor;
    shader.uniforms.uRimBoost = G.uRimBoost;
    shader.uniforms.uCatFlash = keyTag.startsWith('cat_') ? G.uCatFlash : { value: 0 };
    shader.uniforms.uZoomies = keyTag.startsWith('cat_') ? G.uZoomies : { value: 0 };
    shader.uniforms.uRimStrength = { value: rimStrength };
    shader.uniforms.uRimPower = { value: rimPower };

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform vec3 uRimColor;
        uniform float uRimBoost;
        uniform float uCatFlash;
        uniform float uZoomies;
        uniform float uRimStrength;
        uniform float uRimPower;`
      )
      .replace(
        '#include <opaque_fragment>',
        `
        vec3 viewDirRim = normalize(vViewPosition);
        float ndvRim = clamp(dot(normalize(normal), viewDirRim), 0.0, 1.0);
        float fresnelRim = pow(1.0 - ndvRim, uRimPower);
        outgoingLight += uRimColor * fresnelRim * uRimStrength * uRimBoost * (.34+.43*diffuseColor.rgb);
        float darkFur=1.-smoothstep(.005,.09,dot(diffuseColor.rgb,vec3(.2126,.7152,.0722)));
        outgoingLight+=vec3(.0063,.0065,.0085)*darkFur*(.52+.48*ndvRim);
        outgoingLight += vec3(1.15, 0.28, 0.34) * uCatFlash * 0.45;
        outgoingLight += vec3(.58, .9, .13) * fresnelRim * uZoomies;
        #include <opaque_fragment>`
      );
  };

  material.customProgramCacheKey = () => `fresnel_${keyTag}_${rimStrength.toFixed(2)}`;
  return material;
}
