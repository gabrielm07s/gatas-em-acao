shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;

void fragment() {
	ALBEDO = vec3(0.065, 0.025, 0.018);
	ALPHA = (1.0 - smoothstep(0.12, 0.5, length(UV - vec2(0.5)))) * 0.43;
}
