// Pure-CPU & iGPU Cutaway-Enabled Opaque Shader (used ONLY on the 1 active zoomed-in cutaway building shell!).
shader_type spatial;
render_mode unshaded, cull_back;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"

global uniform vec4 brumere_weather;
global uniform vec4 brumere_key_dir;

uniform sampler2DArray base_array : source_color, filter_nearest_mipmap;
uniform sampler2D mat_lut : repeat_disable, filter_nearest;
uniform int mat_lut_count = 1;
uniform sampler2D world_light_cache : repeat_disable, filter_linear, hint_default_white;
uniform bool cut_enabled = false;
uniform vec4 cut_plane;
uniform float mist_amount = 0.2;

varying vec3 place;
varying vec2 field_uv;
varying float v_layer;
varying float v_roof_sh;
varying vec3 v_amb;
varying vec3 v_direct;
varying vec3 v_warm_gi;
varying vec3 v_lamp_col;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	field_uv = clamp((place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));
	int mid = clamp(int(UV2.x + 0.5), 0, max(0, mat_lut_count - 1));
	vec4 prp = texelFetch(mat_lut, ivec2(mid, 1), 0);
	v_layer = floor(prp.x + 0.5);
	float night = brumere_weather.w;
	vec3 ldir = normalize(brumere_key_dir.xyz);
	float ndl = max(0.0, dot(wn, ldir));
	v_roof_sh = smoothstep(5.5, 11.0, place.y) * smoothstep(0.55, 0.85, wn.y);
	v_direct = brumere_key_light * (mix(0.64, 0.145, night) * ndl);
	v_amb = max(vec3(0.032), brumere_sky * mix(0.62, 0.18, night)) + brumere_twilight * mix(0.95, 0.72, night);
	v_warm_gi = (0.35 + 0.65 * (1.0 - max(0.0, wn.y))) * (brumere_horizon * 0.145 + brumere_key_light * 0.045) * vec3(1.0, 0.86, 0.68);
	v_lamp_col = vec3(0.99, 0.72, 0.40) * (exp(-0.42 * max(0.0, place.y - 1.2)) * 0.88);
}

void fragment() {
	if (cut_enabled && dot(cut_plane.xyz, place) + cut_plane.w < 0.0) {
		discard;
	}
	vec3 coat = COLOR.rgb;
	if (v_layer > 0.5) {
		coat *= texture(base_array, vec3(UV, v_layer)).rgb;
	}
	vec4 lc = texture(world_light_cache, field_uv);
	float sh = mix(lc.r, 1.0, v_roof_sh);
	vec3 lit = v_amb * (0.58 + 0.42 * lc.b) + v_direct * sh + v_warm_gi * lc.a + v_lamp_col * lc.g;
	ALBEDO = coat * lit;
}
