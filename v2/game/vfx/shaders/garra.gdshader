shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never, shadows_disabled;
// Três riscos de garra varrendo um arco em torno da gata (+Y do UV é a frente). Escala da peça = alcance.

uniform vec4 cor_miolo : source_color = vec4(1.0, 1.0, 0.95, 1.0);
uniform vec4 cor_borda : source_color = vec4(1.0, 0.55, 0.75, 1.0);
uniform float brilho = 1.6;
uniform float arco_deg = 168.0;
uniform bool espelho = false; // pata esquerda
uniform float progresso = 0.0;
uniform float opacidade = 1.0;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float ang = degrees(atan(espelho ? -p.x : p.x, p.y));
	float meio = arco_deg * 0.5;
	const float CAUDA = 110.0;
	float ponta = mix(-meio, meio + CAUDA, progresso);
	float na_cauda = (ponta - ang) / CAUDA; // 0 na ponta, 1 no fim do rastro
	float corpo = step(0.0, na_cauda) * (1.0 - smoothstep(0.35, 1.0, na_cauda));
	corpo *= smoothstep(-meio, -meio + 14.0, ang) * (1.0 - smoothstep(meio - 14.0, meio, ang));
	float largura = 0.055 * sqrt(max(1.0 - na_cauda, 0.0));
	float risco = 0.0;
	float nucleo = 0.0;
	for (int i = 0; i < 3; i++) {
		float d = abs(r - (0.64 + 0.16 * float(i)));
		risco = max(risco, 1.0 - smoothstep(largura * 0.6, largura, d));
		nucleo = max(nucleo, 1.0 - smoothstep(largura * 0.15, largura * 0.45, d));
	}
	ALBEDO = mix(cor_borda.rgb, cor_miolo.rgb, nucleo) * brilho;
	ALPHA = risco * corpo * opacidade;
}
