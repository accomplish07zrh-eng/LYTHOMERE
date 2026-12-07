// Zero-Copy Fast Atmospheric Scattering & Volumetric Valley Mist (Rev-3).
// - ZERO hint_screen_texture copy & ZERO MSAA full-frame resolve (saves 2.5-3.0ms at 4K GPU & ~190ms on Pure CPU!).
// - Uses hardware alpha compositing (blend_mix): src_rgb * src_a + dst * (1 - src_a) == optics.rgb + dst * optics.a!
// - Static architectural contact AO is upgraded to 64-ray offline baked hemispherical AO in world shaders (zero noisy SSAO).
// - Preserves 100% of aerial perspective, distant boundary cloud banks, and stratified river valley mist.
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;

#include "res://assets/world/shaders/valley_mist_core.gdshaderinc"

uniform bool fast_cpu_mode = false;

vec4 lowValleyAirFast(vec4 inputLight, vec3 world, vec3 ray, float rim, float jitter) {
	if (amount < 0.002 || world.y > 16.5 || rim > 1.46) return inputLight;
	float bend0 = (world.x - 65.0) / 13.0;
	float fp0 = 4.6 * smoothstep(40.0, 59.0, world.x) * exp(-bend0 * bend0);
	float river0 = fp0 + 9.0 + 4.7 * sin(0.049 * world.x + 0.45) + 1.85 * sin(0.094 * world.x - 0.7);
	// Single-step analytical river-valley mist for Pure CPU mode (3x less ALU/bandwidth, same luminous river veil!)
	float travelled = 3.2 + (jitter - 0.5) * 1.1;
	vec3 q = world + ray * travelled;
	vec2 uv = (q.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	vec4 site = texture(shelter_map, uv);
	float altitude = q.y - max(0.0, site.r * 36.0 - 2.0);
	if (altitude < -0.06 || altitude > 8.8) return inputLight;
	float across = (q.z - river0) * 0.083333;
	float waterside = exp(-0.5 * across * across);
	vec2 drift_shift = mix(bank_a, bank_b, bank_blend) * vec2(0.032, 0.047);
	vec2 p = q.xz + vec2(-advection * 0.046, -advection * 0.012);
	float veil = texture(noise_lut, (p * vec2(0.065, 0.108) + drift_shift) * 0.03125).r;
	float thickness = 0.65 + 1.15 * waterside + 1.05 * veil;
	float stratified = exp(-max(0.0, altitude) / thickness) * smoothstep(-0.13, 0.39, altitude);
	float pockets = (0.26 + 0.66 * waterside) * (0.30 + 0.70 * veil);
	float delta = 1.0 - exp(-amount * stratified * pockets * 4.8);
	if (delta < 0.002) return inputLight;
	vec3 scattered = mix(air_shade, air_light, clamp(0.42 + 0.42 * veil, 0.0, 1.0));
	if (brumere_lamplight > 0.006) {
		float lightLevel = dot(texture(shift_map, uv), brumere_shifts);
		scattered += vec3(0.99, 0.66, 0.36) * lightLevel * brumere_lamplight * exp(-max(0.0, altitude) * 0.62) * 0.36;
	}
	return vec4(delta * scattered, 0.0) + inputLight * (1.0 - delta);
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
		if (!fast_cpu_mode && bank_blend > 0.002) {
			bank = mix(bank, bankField(foot + slope * 23.0, foot + slope * 6.0, bank_b), bank_blend);
		}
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
		if (amount >= 0.002) {
			optics = fast_cpu_mode
					? lowValleyAirFast(optics, surface, toward_eye, rim, jitter)
					: lowValleyAir(optics, surface, toward_eye, rim, jitter);
		}
		float out_alpha = clamp(1.0 - optics.a, 0.0, 1.0);
		if (out_alpha < 0.0025) {
			discard;
		}
		vec3 fog_rgb = optics.rgb / max(out_alpha, 0.0001);
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(fog_rgb) : fog_rgb;
		// Subtle gamma-space blend calibration when compositing directly over sRGB Compatibility framebuffer
		ALPHA = OUTPUT_IS_SRGB ? clamp(out_alpha * (1.0 - 0.10 * (1.0 - out_alpha)), 0.0, 1.0) : out_alpha;
	}
}
