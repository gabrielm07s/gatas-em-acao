shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Sprite desenhado por conta, sem textura. forma: 0 poeira, 1 estrela, 2 faísca, 3 pufe cartoon, 4 seta (chevron).

uniform int forma = 0;
uniform float brilho = 1.0;
uniform bool de_frente = true;

varying float giro;

void vertex() {
	giro = INSTANCE_CUSTOM.x;
	if (de_frente) {
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
		MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(
			vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0),
			vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	}
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (de_frente) {
		float c = cos(giro);
		float s = sin(giro);
		p = mat2(vec2(c, s), vec2(-s, c)) * p;
	}
	float r = length(p);
	float a = 0.0;
	vec3 tom = COLOR.rgb;
	if (forma == 0) {
		a = 1.0 - smoothstep(0.35, 1.0, r);
	} else if (forma == 1) {
		float k = 0.5 + 0.5 * cos(atan(p.x, p.y) * 5.0);
		float limite = mix(0.42, 1.0, pow(k, 2.5));
		a = 1.0 - smoothstep(limite - 0.08, limite, r);
		tom = mix(vec3(1.0), tom, smoothstep(0.0, 0.25, r));
	} else if (forma == 2) {
		a = 1.0 - smoothstep(0.55, 1.0, abs(p.x) * 3.5 + abs(p.y));
		tom = mix(vec3(1.0), tom, smoothstep(0.0, 0.45, abs(p.y)));
	} else if (forma == 3) {
		float limite = 0.76 + 0.22 * abs(cos(atan(p.y, p.x) * 2.5)); // nuvenzinha de cinco gomos
		a = 1.0 - smoothstep(limite - 0.05, limite, r);
		tom *= mix(1.0, 0.62, smoothstep(limite - 0.24, limite - 0.14, r));
	} else {
		float v = p.y + abs(p.x) * 0.75;
		a = (1.0 - smoothstep(0.16, 0.24, abs(v - 0.15))) * (1.0 - smoothstep(0.7, 0.9, abs(p.x)));
	}
	ALBEDO = tom * brilho;
	ALPHA = a * COLOR.a;
}
