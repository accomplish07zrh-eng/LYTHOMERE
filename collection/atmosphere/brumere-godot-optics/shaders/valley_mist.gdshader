// Full atmospheric mist + screen-space wet cobblestone puddle reflections (active strictly during rain/afterRain).
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;

uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_nearest;

#include "res://assets/world/shaders/valley_mist_core.gdshaderinc"

// Screen-space rainwater puddle reflections with raindrop ripple shimmer on wet cobblestones.
vec3 wet_street_reflection(vec3 base, vec3 view_pos, vec3 world_pos, vec3 normal_vs,
		vec2 uv_per_metre, vec3 ortho_scale, float center_d, mat4 inv_view, vec2 base_uv, float jitter) {
	float pooled = brumere_weather.z;
	float snow_ground = brumere_weather.y;
	if (pooled < 0.065 || snow_ground > 0.82) {
		return base;
	}
	vec2 fuv = (world_pos.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	vec4 site = texture(shelter_map, fuv);
	float surface_h = site.r * 36.0 - 2.0;
	vec3 n = normal_vs * (normal_vs.z < 0.0 ? -1.0 : 1.0);
	float up = (inv_view * vec4(n, 0.0)).y;
	float pavement = site.g * (1.0 - site.b * 0.87) * smoothstep(0.78, 0.95, up)
			* (1.0 - smoothstep(0.14, 0.44, abs(world_pos.y - surface_h)));
	if (pavement < 0.04) {
		return base;
	}
	float dent = 0.69 * texture(noise_lut, world_pos.xz * vec2(0.020, 0.033)).r
			+ 0.31 * texture(noise_lut, world_pos.xz * 0.091).r;
	float film = pavement * pooled * smoothstep(0.35, 0.66, dent) * (1.0 - smoothstep(0.27, 0.85, snow_ground));
	if (film < 0.035) {
		return base;
	}
	// Subtle live raindrop micro-ripple distortion on street puddles
	vec2 rp_grid = world_pos.xz * 2.1;
	vec2 rp_cell = floor(rp_grid);
	vec2 rp_f = fract(rp_grid) - 0.5;
	float rp_hash = fract(sin(dot(rp_cell, vec2(127.1, 311.7))) * 43758.5453);
	float rp_age = fract(TIME * 1.25 + rp_hash);
	float rp_r = length(rp_f);
	float rp_ring = sin((rp_r - rp_age * 0.42) * 44.0) * exp(-abs(rp_r - rp_age * 0.42) * 24.0) * (1.0 - rp_age);
	vec2 ripple_off = rp_f / max(rp_r, 0.05) * rp_ring * 0.018 * pooled;

	vec3 ray = reflect(vec3(0.0, 0.0, -1.0), n);
	float travel = 0.14 + jitter * 0.12;
	vec3 start = view_pos + n * 0.055;
	for (int k = 0; k < 10; k++) {
		float stride = 0.25 + 0.12 * float(k);
		travel += stride;
		vec3 q = start + ray * travel;
		vec2 delta_xy = q.xy - view_pos.xy;
		vec2 uv = base_uv + delta_xy / ortho_scale.xy + ripple_off * uv_per_metre;
		if (any(lessThan(uv, vec2(0.005))) || any(greaterThan(uv, vec2(0.995)))) {
			break;
		}
		float hit_d = texture(depth_texture, uv).r;
		if (hit_d <= 0.00001) {
			continue;
		}
		float hit_z = view_pos.z + (hit_d - center_d) * ortho_scale.z;
		float crossing = hit_z - q.z;
		if (crossing < 0.0) {
			continue;
		}
		if (crossing > 1.55 * stride + 0.18) {
			break;
		}
		vec2 spread = vec2(0.022 + 0.008 * travel, 0.036 + 0.012 * travel) * uv_per_metre;
		vec3 s0 = texture(scene_color, uv).rgb;
		vec3 s1 = texture(scene_color, clamp(uv + spread, vec2(0.002), vec2(0.998))).rgb;
		vec3 s2 = texture(scene_color, clamp(uv - spread, vec2(0.002), vec2(0.998))).rgb;
		// Decode each sRGB tap to linear before filtering (avoids bright/dark edge darkening).
		if (OUTPUT_IS_SRGB) {
			s0 = air_linear(s0);
			s1 = air_linear(s1);
			s2 = air_linear(s2);
		}
		vec3 refl = s0 * 0.50 + (s1 + s2) * 0.25;
		float margin = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
		float strength = film * (0.28 + 0.20 * smoothstep(0.28, 0.68, dent))
				* smoothstep(0.005, 0.055, margin) * (1.0 - smoothstep(6.5, 11.8, travel));
		return mix(base, refl, strength);
	}
	return base;
}

void fragment() {
	float depth = texture(depth_texture, SCREEN_UV).r;
	bool ortho = PROJECTION_MATRIX[3][3] > 0.5;
	if (depth <= 0.00001) {
		if (!boundary_enabled) {
			discard;
		}
		vec3 view_far = view_from_depth(SCREEN_UV, 0.5, INV_PROJECTION_MATRIX);
		vec3 world_far = (INV_VIEW_MATRIX * vec4(view_far, 1.0)).xyz;
		vec3 ray = ortho ? -INV_VIEW_MATRIX[2].xyz : normalize(world_far - CAMERA_POSITION_WORLD);
		if (ray.y >= -0.04) {
			discard;
		}
		vec2 slope = ray.xz / min(-0.075, ray.y);
		vec2 foot = world_far.xz - slope * (world_far.y - 6.0);
		vec4 bank = bankField(foot + slope * 23.0, foot + slope * 6.0, bank_a);
		if (bank_blend > 0.002) bank = mix(bank, bankField(foot + slope * 23.0, foot + slope * 6.0, bank_b), bank_blend);
		vec3 sky_cloud = mix(bank_fog, air_light, 0.48 + 0.36 * bank.x) * mix(1.06, 0.96, valley_weather.w);
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(sky_cloud) : sky_cloud;
		ALPHA = 1.0;
	} else {
		float jitter = ign(FRAGCOORD.xy);
		vec3 view_position = view_from_depth(SCREEN_UV, depth, INV_PROJECTION_MATRIX);
		vec3 surface = (INV_VIEW_MATRIX * vec4(view_position, 1.0)).xyz;
		vec3 toward_eye = ortho ? INV_VIEW_MATRIX[2].xyz : normalize(CAMERA_POSITION_WORLD - surface);
		float span = 2.0 / abs(PROJECTION_MATRIX[1][1]);
		float travel = ortho ? max(0.0, -view_position.z - focus_distance + span * 1.18) : length(view_position);
		float vertical = max(0.08, toward_eye.y);
		float column = exp(-max(0.0, surface.y) / 46.0) * (1.0 - exp(-travel * vertical / 46.0)) * (46.0 / vertical);
		float air_alpha = 1.0 - exp(-dot(air_extinction, vec2(column, travel)));
		float facing_light = 0.5 - 0.5 * dot(toward_eye, air_direction);
		vec3 air_color = mix(air_shade, air_light, 0.31 + 0.30 * facing_light);
		vec4 optics = vec4(air_color * air_alpha, 1.0 - air_alpha);
		float rim = length((surface.xz - vec2(3.0, -5.0)) / vec2(90.0, 74.0));
		if (boundary_enabled && rim > 0.66 && toward_eye.y > 0.05) {
			vec2 slope = toward_eye.xz / toward_eye.y;
			vec2 foot = surface.xz - slope * surface.y;
			float floor_height = mix(3.0, 13.0, 1.0 - smoothstep(-89.0, -36.0, foot.y));
			float height = mix(surface.y, floor_height, smoothstep(1.25, 1.7, rim));
			float framed_height = ortho ? span : span * max(1.0, -view_position.z);
			optics = valleyAir(optics, foot, height, rim, slope, framed_height);
		}
		optics = lowValleyAir(optics, surface, toward_eye, rim, jitter);

		vec3 cross_normal = cross(dFdx(view_position), dFdy(view_position));
		vec3 normal = cross_normal * inversesqrt(max(1e-18, dot(cross_normal, cross_normal)));
		normal *= normal.z < 0.0 ? -1.0 : 1.0;
		vec2 uv_per_metre = 0.5 * vec2(abs(PROJECTION_MATRIX[0][0]), abs(PROJECTION_MATRIX[1][1]));
		float shade = 0.0;
		if (rim < 1.32) {
			if (ortho) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
				vec3 ortho_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], 2.0 * INV_PROJECTION_MATRIX[2][2]);
#else
				vec3 ortho_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], INV_PROJECTION_MATRIX[2][2]);
#endif
				shade = contact_shade_ortho(SCREEN_UV, depth, normal, uv_per_metre, ortho_scale, jitter)
						* (1.0 - smoothstep(0.79, 1.32, rim));
			} else {
				uv_per_metre /= max(0.01, -view_position.z);
				shade = contact_shade_persp(SCREEN_UV, view_position, normal, uv_per_metre, INV_PROJECTION_MATRIX, jitter)
						* (1.0 - smoothstep(0.79, 1.32, rim));
			}
		}
		float remaining = optics.a * (1.0 - shade);
		vec3 incoming = texture(scene_color, SCREEN_UV).rgb;
		if (OUTPUT_IS_SRGB) {
			incoming = air_linear(incoming);
		}
		if (ortho && brumere_weather.z > 0.065 && brumere_weather.y < 0.82 && rim < 1.25) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
			vec3 wet_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], 2.0 * INV_PROJECTION_MATRIX[2][2]);
#else
			vec3 wet_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], INV_PROJECTION_MATRIX[2][2]);
#endif
			incoming = wet_street_reflection(incoming, view_position, surface, normal, uv_per_metre, wet_scale, depth, INV_VIEW_MATRIX, SCREEN_UV, jitter);
		}
		vec3 radiance = incoming * remaining + optics.rgb;
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(radiance) : radiance;
		ALPHA = 1.0;
	}
}
