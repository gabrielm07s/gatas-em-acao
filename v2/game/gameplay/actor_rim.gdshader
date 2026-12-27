shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled;

uniform float rim = 0.0;
uniform float flash = 0.0;

void fragment() {
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = vec3(0.62, 0.78, 1.0) * rim * edge + vec3(1.5, 1.15, 0.65) * flash;
	ALPHA = 1.0;
}
