// Pure-CPU & Integrated-GPU AVX2-Vectorized Full-Fidelity Foliage Shader (Rev-3 v3).
// Early alpha discard BEFORE WorldLightCache lookup + ALL lighting/fog hoisted to vertex()!
shader_type spatial;
render_mode unshaded, cull_disabled;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"

global uniform vec4 brumere_weather;
global uniform vec4 brumere_key_dir;

uniform sampler2DArray leaf_array : source_color, filter_nearest_mipmap;
uniform sampler2D world_light_cache : repeat_disable, filter_linear, hint_default_white;
uniform float mist_amount = 0.2;

varying vec2 v_fuv;
varying float v_layer;
varying float v_snow;
varying float v_fog_t;
varying vec3 v_amb;
varying vec3 v_dir;
varying vec3 v_lamp;
varying vec3 v_fog_col;

void vertex() {
	vec3 place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	v_layer = floor(UV2.x + 0.5);
	VERTEX.xz += UV2.y * brumere_surface_wind * (0.022 * sin(TIME * 0.85 + place.x * 0.57 + place.z * 0.40));
	v_fuv = clamp((place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));

	v_snow = 0.0;
	if (brumere_weather.y > 0.001) {
		v_snow = smoothstep(0.14, 0.80, brumere_weather.y * (0.45 + 0.55 * smoothstep(-0.15, 0.72, wn.y))) * 0.84;
	}
	float night = brumere_weather.w;
	vec3 ldir = normalize(brumere_key_dir.xyz);
	float wrap_ndl = clamp((dot(wn, ldir) + 0.45) / 1.45, 0.0, 1.0);
	float key_scale = mix(0.60, 0.14, night);
	v_dir = brumere_key_light * (key_scale * wrap_ndl);
	v_amb = max(vec3(0.032), brumere_sky * mix(0.60, 0.18, night)) + brumere_twilight * mix(0.88, 0.62, night) + brumere_sky * (0.08 * (1.0 - v_snow));
	v_lamp = vec3(0.98, 0.72, 0.42) * (exp(-0.45 * max(0.0, place.y - 1.5)) * 0.55);

	float rim = length((place.xz - vec2(3.0, -5.0)) / vec2(90.0, 74.0));
	float low_mist = (1.0 - smoothstep(0.4, 8.5, place.y)) * clamp((mist_amount - 0.22) * 0.55, 0.0, 0.34);
	v_fog_t = clamp(max(smoothstep(0.90, 1.72, rim) * 0.86, low_mist), 0.0, 0.92);
	vec3 day_fog = clamp(brumere_horizon * 0.92 + brumere_sky * 0.36 + vec3(0.06, 0.08, 0.10), vec3(0.0), vec3(1.18));
	vec3 night_fog = brumere_sky * 0.30 + vec3(0.02, 0.03, 0.05);
	v_fog_col = mix(day_fog, night_fog, night);
}

void fragment() {
	vec4 paint = texture(leaf_array, vec3(UV, v_layer)) * COLOR;
	if (paint.a < 0.40) {
		discard;
	}
	vec4 lc = texture(world_light_cache, v_fuv);
	vec3 coat = mix(paint.rgb, vec3(0.90, 0.93, 0.97), v_snow);
	vec3 lit = v_amb * (0.60 + 0.40 * lc.b) + v_dir * (0.68 + 0.32 * lc.r) + v_lamp * lc.g;
	ALBEDO = mix(coat * lit, v_fog_col, v_fog_t);
}
