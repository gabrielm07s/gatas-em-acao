shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Anel (ou setor) num quadrado de lado 2: a borda externa cai em r = 1, então a escala da peça é o raio em metros.

uniform vec4 cor_miolo : source_color = vec4(1.0, 0.9, 0.6, 0.4);
uniform vec4 cor_borda : source_color = vec4(1.0, 0.72, 0.2, 1.0);
uniform float brilho = 1.0; // acima de 1,1 acende o glow das fases
uniform float espessura = 0.2; // fração do raio
uniform float enche = 0.0; // opacidade do miolo (área de perigo)
uniform float tracos = 0.0; // traços na borda, 0 = contínua
uniform float some = 0.6; // ponto do ciclo em que começa a apagar, 1 = não apaga
uniform float arco_deg = 360.0; // abertura do setor, centrado em +Y do UV
uniform bool de_frente = false; // billboard: usar com QuadMesh
uniform float progresso = 0.0;
uniform float opacidade = 1.0;

void vertex() {
	if (de_frente) {
		MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
		MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(
			vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0),
			vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));
		// puxa para a câmera sem mudar o tamanho na tela, para o chão não cortar o anel
		float dist = max(length(MODELVIEW_MATRIX[3].xyz), 0.001);
		float f = max(1.0 - 1.5 * length(MODEL_MATRIX[0].xyz) / dist, 0.3);
		MODELVIEW_MATRIX = mat4(vec4(f, 0.0, 0.0, 0.0), vec4(0.0, f, 0.0, 0.0), vec4(0.0, 0.0, f, 0.0), vec4(0.0, 0.0, 0.0, 1.0)) * MODELVIEW_MATRIX;
	}
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float borda = smoothstep(1.0 - espessura, 0.96, r) * (1.0 - smoothstep(0.975, 1.0, r));
	if (tracos > 0.0) {
		borda *= mix(0.45, 1.0, step(0.35, fract(atan(p.y, p.x) / TAU * tracos + TIME * 0.6)));
	}
	float miolo = enche * (1.0 - smoothstep(0.9, 1.0, r)) * mix(0.55, 1.0, r);
	float quente = smoothstep(1.0 - espessura * 0.55, 0.95, r);
	vec4 cor = mix(cor_miolo, cor_borda, quente);
	float setor = 1.0;
	if (arco_deg < 359.0) {
		float ang = degrees(abs(atan(p.x, p.y)));
		setor = 1.0 - smoothstep(arco_deg * 0.5 - 6.0, arco_deg * 0.5, ang);
	}
	float apaga = some >= 1.0 ? 1.0 : 1.0 - smoothstep(some, 1.0, progresso);
	ALBEDO = cor.rgb * brilho;
	ALPHA = clamp(borda * cor.a + miolo * cor_miolo.a, 0.0, 1.0) * setor * apaga * opacidade;
}
