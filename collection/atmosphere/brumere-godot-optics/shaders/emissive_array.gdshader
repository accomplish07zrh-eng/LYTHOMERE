// Batched emissive windows, streetlamps & fixed lamps using Texture2DArray + UV2 LUT.
// Driven by NightLights global uniforms — 333+ window/lamp draw calls collapse into 1 per tile.
shader_type spatial;
render_mode cull_back;

global uniform vec4 brumere_pane_energy;
global uniform vec4 brumere_lit_energy;
global uniform float brumere_lamp_energy;

uniform sampler2DArray pane_base_array : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2DArray pane_emissive_array : source_color, filter_linear_mipmap;

uniform vec4 mat_c0[24]; // (orig_em_srgb.r, g, b, slot_id: 0..3=pane0..3, 4..7=lit0..3, 8=lamp, 9=fixed)
uniform vec4 mat_c1[24]; // (roughness, metallic, specular, fixed_energy_or_1)
uniform bool cut_enabled = false;
uniform vec4 cut_plane;

varying vec3 place;
varying vec4 v_emissive;
varying vec4 v_pbr;

vec3 srgb_to_linear_e(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 linear_to_srgb_e(vec3 c) {
	return mix(12.92 * c, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	int mid = clamp(int(UV2.x + 0.5), 0, 23);
	v_emissive = mat_c0[mid];
	v_pbr = mat_c1[mid];
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = linear_to_srgb_e(COLOR.rgb);
	}
}

void fragment() {
	if (cut_enabled && dot(cut_plane.xyz, place) + cut_plane.w < 0.0) {
		discard;
	}
	int slot = int(v_emissive.a + 0.5);
	float layer = slot < 4 ? float(slot) : 4.0;
	vec3 base_tex = slot < 4 ? texture(pane_base_array, vec3(UV, layer)).rgb : vec3(1.0);
	vec3 em_tex = slot < 4 ? texture(pane_emissive_array, vec3(UV, layer)).rgb : vec3(1.0);

	ALBEDO = base_tex * COLOR.rgb;
	ROUGHNESS = v_pbr.x;
	METALLIC = v_pbr.y;
	SPECULAR = v_pbr.z;

	float energy = v_pbr.w;
	if (slot == 0) { energy = brumere_pane_energy.x; }
	else if (slot == 1) { energy = brumere_pane_energy.y; }
	else if (slot == 2) { energy = brumere_pane_energy.z; }
	else if (slot == 3) { energy = brumere_pane_energy.w; }
	else if (slot == 4) { energy = brumere_lit_energy.x; }
	else if (slot == 5) { energy = brumere_lit_energy.y; }
	else if (slot == 6) { energy = brumere_lit_energy.z; }
	else if (slot == 7) { energy = brumere_lit_energy.w; }
	else if (slot == 8) { energy = brumere_lamp_energy; }

	vec3 tone = v_emissive.rgb;
	if (OUTPUT_IS_SRGB) {
		vec3 radiance = srgb_to_linear_e(tone) * energy;
		float peak = max(1.0, max(radiance.r, max(radiance.g, radiance.b)));
		vec3 encoded = linear_to_srgb_e(radiance / peak);
		float window_gain = slot < 4 ? mix(1.0, 1.42, smoothstep(1.3, 6.0, energy)) : 1.0;
		EMISSION = encoded * em_tex * window_gain;
	} else {
		EMISSION = srgb_to_linear_e(tone) * em_tex * energy;
	}
}
