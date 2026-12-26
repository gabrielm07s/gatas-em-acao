import * as THREE from 'three';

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
    shader.uniforms.uCatFlash = G.uCatFlash;
    shader.uniforms.uRimStrength = { value: rimStrength };
    shader.uniforms.uRimPower = { value: rimPower };

    shader.fragmentShader = shader.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
        uniform vec3 uRimColor;
        uniform float uRimBoost;
        uniform float uCatFlash;
        uniform float uRimStrength;
        uniform float uRimPower;`
      )
      .replace(
        '#include <opaque_fragment>',
        `
        vec3 viewDirRim = normalize(vViewPosition);
        float ndvRim = clamp(dot(normalize(normal), viewDirRim), 0.0, 1.0);
        float fresnelRim = pow(1.0 - ndvRim, uRimPower);
        outgoingLight += uRimColor * fresnelRim * uRimStrength * uRimBoost * (0.35 + 0.65 * diffuseColor.rgb);
        outgoingLight += vec3(1.15, 0.28, 0.34) * uCatFlash * 0.45;
        #include <opaque_fragment>`
      );
  };

  material.customProgramCacheKey = () => `fresnel_${keyTag}_${rimStrength.toFixed(2)}`;
  return material;
}
