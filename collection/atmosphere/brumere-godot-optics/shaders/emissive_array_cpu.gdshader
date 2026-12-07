// Pure-CPU & Integrated-GPU Fast Unshaded Emissive Windows & Streetlamps Shader (Rev-3).
shader_type spatial;
render_mode unshaded, cull_back;

global uniform vec4 brumere_pane_energy;
global uniform vec4 brumere_lit_energy;
global uniform float brumere_lamp_energy;
global uniform vec4 brumere_weather;

uniform sampler2DArray pane_base_array : source_color, filter_nearest_mipmap;
uniform sampler2DArray pane_emissive_array : source_color, filter_nearest_mipmap;
uniform vec4 mat_c0[24];
uniform vec4 mat_c1[24];

varying float v_layer;
varying vec3 v_em_col;

vec3 srgb_to_lin(vec3 c) {
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

void vertex() {
	int mid = clamp(int(UV2.x + 0.5), 0, 23);
	vec4 em = mat_c0[mid];
	vec4 pb = mat_c1[mid];
	int slot = int(em.a + 0.5);
	v_layer = slot < 4 ? float(slot) : 4.0;
	float energy = pb.w;
	if (slot == 0) { energy = brumere_pane_energy.x; }
	else if (slot == 1) { energy = brumere_pane_energy.y; }
	else if (slot == 2) { energy = brumere_pane_energy.z; }
	else if (slot == 3) { energy = brumere_pane_energy.w; }
	else if (slot == 4) { energy = brumere_lit_energy.x; }
	else if (slot == 5) { energy = brumere_lit_energy.y; }
	else if (slot == 6) { energy = brumere_lit_energy.z; }
	else if (slot == 7) { energy = brumere_lit_energy.w; }
	else if (slot == 8) { energy = brumere_lamp_energy; }
	v_em_col = srgb_to_lin(em.rgb) * energy;
}

void fragment() {
	vec3 base_tex = v_layer < 3.5 ? texture(pane_base_array, vec3(UV, v_layer)).rgb : vec3(1.0);
	vec3 em_tex = v_layer < 3.5 ? texture(pane_emissive_array, vec3(UV, v_layer)).rgb : vec3(1.0);
	vec3 amb = base_tex * COLOR.rgb * mix(0.76, 0.15, brumere_weather.w);
	ALBEDO = amb + v_em_col * em_tex;
}
