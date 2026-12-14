// Pure-CPU & Integrated-GPU Full-Fidelity River Water Shader (Rev-3).
// Preserves real planar mirror reflections, Schlick Fresnel, depth-tinted riverbed absorption,
// flowing wave normal highlights, quayside warm night lantern trails, and skiff hull cutouts
// at a fraction of software/iGPU ALU cost!
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_opaque, cull_back;

global uniform vec4 brumere_weather; // wet, snow, puddles, night
global uniform vec4 brumere_shifts;
global uniform float brumere_lamplight;

uniform vec3 water_tone = vec3(0.0395, 0.0999, 0.0887);
uniform vec3 horizon_tone = vec3(0.38, 0.51, 0.56);
uniform vec3 bed_albedo = vec3(0.33, 0.286, 0.222);
uniform vec3 sky_irradiance = vec3(0.45, 0.62, 0.78);
uniform vec3 sun_tone = vec3(1.0, 0.85, 0.68);
uniform vec3 sun_direction = vec3(0.4, 0.8, 0.3);
uniform vec3 fill_tone = vec3(0.0);
uniform vec3 fill_direction = vec3(0.0, 1.0, 0.0);
uniform float flow_speed = 1.13;
uniform vec2 wind_vector = vec2(0.48, 0.36);
uniform float rainfall = 0.0;
uniform float silt = 0.0;
uniform float reflection_enabled = 0.0;
uniform sampler2D reflection_tex : filter_linear, repeat_disable;
uniform sampler2D sky_map : repeat_disable, filter_linear, hint_default_white;
uniform sampler2D bank_lamps : repeat_disable, filter_nearest, hint_default_black;
uniform mat4 mirror_matrix;
uniform vec2 mirror_texel = vec2(0.001, 0.001);

uniform int skiff_count = 0;
uniform vec4 skiff_frames[20];

#include "res://assets/world/shaders/valley_mist_vertex.gdshaderinc"
#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
varying vec3 world_pos;
varying vec4 water_air;

vec3 fast_srgb(vec3 x) {
	vec3 s = sqrt(max(x, vec3(0.0)));
	return s * (0.932 + 0.068 * s);
}

vec3 fast_linear(vec3 c) {
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

vec3 water_tonemap(vec3 c) {
	return (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	water_air = vec4(valley_air(brumere_horizon, brumere_sky, brumere_weather.w), valley_veil(world_pos));
}

bool inside_skiff_hull(vec3 point) {
	for (int i = 0; i < skiff_count; i++) {
		int frame = i * 4;
		vec3 d = point - skiff_frames[frame].xyz;
		if (max(abs(d.x), abs(d.z)) > 1.65) {
			continue;
		}
		mat3 axes = mat3(skiff_frames[frame + 1].xyz, skiff_frames[frame + 2].xyz, skiff_frames[frame + 3].xyz);
		vec3 loc = d * axes;
		if (abs(loc.x) < 1.48) {
			float half_w = 0.50 * sqrt(max(0.0, 1.0 - (loc.x / 1.53) * (loc.x / 1.53)));
			if (abs(loc.z) < half_w) {
				return true;
			}
		}
	}
	return false;
}

void fragment() {
	if (skiff_count > 0 && inside_skiff_hull(world_pos)) {
		discard;
	}
	float across = UV.y;
	float shore = max(0.0, UV.x - abs(across));
	float open_water = smoothstep(0.22, 2.45, shore);

	// Analytic 2-harmonic flowing wave normal (zero expensive per-pixel procedural noise2!)
	float w1 = sin(across * 2.6 + world_pos.x * 0.56 - TIME * flow_speed);
	float w2 = sin(across * 7.2 - world_pos.x * 1.65 + TIME * 1.65);
	vec2 slope = (vec2(0.22, 0.96) * w1 * 0.018 + vec2(-0.72, 0.69) * w2 * 0.011)
			* mix(0.48, 1.0, open_water) * (0.75 + 0.40 * length(wind_vector));
	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	vec3 v = PROJECTION_MATRIX[3][3] > 0.5 ? normalize(INV_VIEW_MATRIX[2].xyz)
			: normalize(CAMERA_POSITION_WORLD - world_pos);
	float cos_i = clamp(dot(n, v), 0.05, 1.0);
	float fresnel = 0.02 + 0.98 * pow(1.0 - cos_i, 4.5);

	float depth = 0.14 + 0.72 * smoothstep(0.03, 1.10, shore) + 2.15 * smoothstep(0.53, 3.67, shore);
	float night = brumere_weather.w;
	vec2 field_uv = clamp((world_pos.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));
	vec2 seen_sky = texture(sky_map, field_uv).rg;
	float sky_occ = mix(0.48, 1.0, mix(seen_sky.x, seen_sky.y, 0.38));

	vec3 skylight = sky_irradiance * sky_occ * mix(0.92, 0.38, night);
	vec3 night_horizon = horizon_tone * mix(0.94, 0.50, night);
	vec3 sun_dir = normalize(sun_direction);
	vec3 key_light = sun_tone * max(0.0, sun_dir.y) * mix(1.0, 0.38, night);
	vec3 absorption = vec3(0.96, 0.59, 0.50) + silt * vec3(0.27, 0.24, 0.17);
	vec3 to_eye = exp(-absorption * depth * 1.15);
	vec3 deep_tint = mix(water_tone, water_tone * vec3(0.68, 0.78, 1.12), night);
	vec3 scatter = deep_tint * (0.72 * skylight + 0.36 * key_light);
	vec3 body = mix(scatter, bed_albedo * 0.85 * (skylight + key_light) * to_eye / 3.14159, to_eye);

	vec3 reflected = night_horizon;
	if (reflection_enabled > 0.5) {
		vec3 point = world_pos + vec3(n.x, 0.0, n.z) * (0.45 + 2.8 * open_water);
		vec4 proj = mirror_matrix * vec4(point, 1.0);
		vec2 uv = proj.xy / max(proj.w, 0.0001);
		if (uv.x > 0.005 && uv.x < 0.995 && uv.y > 0.005 && uv.y < 0.995) {
			vec4 rtex = texture(reflection_tex, uv);
			vec3 rad = OUTPUT_IS_SRGB ? fast_linear(rtex.rgb) : rtex.rgb;
			reflected = mix(night_horizon, rad, rtex.a);
		}
	}
	float contact = 1.0 - smoothstep(0.45, 3.9, shore);
	float mirror_weight = min(0.86, fresnel * (1.32 + 0.66 * contact * (1.0 - 0.28 * rainfall)));
	vec3 color = mix(body, reflected, mix(fresnel, mirror_weight, reflection_enabled));

	// Warm quayside lantern shimmer on dark night river wavelets (isotropic ripple, zero stripe artifacts!)
	float circuit = brumere_lamplight * max(0.35, brumere_shifts.x) * smoothstep(0.18, 0.72, night + 0.22 * rainfall);
	if (circuit > 0.04) {
		float addr = clamp((world_pos.x + 84.0) / 178.0, 0.002, 0.998);
		float gl = 0.0;
		for (int i = 0; i < 2; i++) {
			vec4 src = texture(bank_lamps, vec2(addr, (float(i) + 0.5) * 0.25));
			if (src.w > 0.001) {
				vec3 del = src.xyz - world_pos;
				float d2 = dot(del, del);
				if (d2 < 85.0) {
					float ripple = 0.80 + 0.20 * sin(world_pos.x * 2.4 + across * 2.1 - TIME * 2.0);
					float atten = 1.0 / (d2 * 0.55 + 1.8);
					gl += src.w * ripple * atten * (1.0 - smoothstep(45.0, 85.0, d2));
				}
			}
		}
		color += vec3(1.0, 0.58, 0.24) * (gl * circuit * max(fresnel, 0.14) * 0.62);
	}

	// Crisp sun glint lobe
	vec3 h = normalize(sun_dir + v);
	float glint = pow(max(0.0, dot(n, h)), mix(96.0, 48.0, rainfall)) * max(0.0, dot(n, sun_dir));
	color += (0.24 - 0.06 * rainfall) * sun_tone * glint * mix(1.0, 0.45, night);
	color = mix(color, water_tonemap(color * 1.12), 0.35 + 0.25 * night);
	color = mix(color, water_air.rgb, water_air.a);
	ALBEDO = OUTPUT_IS_SRGB ? fast_srgb(color) : color;
}
