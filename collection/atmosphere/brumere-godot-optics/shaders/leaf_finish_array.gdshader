// Dedicated high-speed batched foliage card shader (1 draw per super-tile for all trees & flowers).
// Uses UV2 = (layer_idx, crown_tip) — zero CUSTOM attributes, 100% WebGL 2 / GLES3 proof.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"

global uniform vec4 brumere_weather; // wet film, snowfall on the ground, puddles, night
global uniform vec4 brumere_shifts;
global uniform float brumere_lamplight;

uniform sampler2DArray leaf_array : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

varying vec3 place;
varying vec3 facing;
varying vec2 field_uv;
varying vec2 sky_uv;
varying float v_layer;
varying vec3 v_amb_gamma;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	facing = wn;
	v_layer = floor(UV2.x + 0.5);
	v_amb_gamma = pow(max(vec3(0.025), brumere_sky * 0.17), vec3(1.0 / 2.2));
	float tip = UV2.y;
	// Multi-harmonic gentle breeze flutter driven by town wind & original local crown height
	float sway = 0.026 * sin(TIME * 0.85 + place.x * 0.57 + place.z * 0.40)
			+ 0.012 * sin(TIME * 1.65 + place.x * 1.40 - place.z * 0.90);
	VERTEX.xz += tip * brumere_surface_wind * sway;
	field_uv = (place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	sky_uv = field_uv + wn.xz * (0.41 / vec2(178.0, 150.0));
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(12.92 * COLOR.rgb, 1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), COLOR.rgb));
	}
}

void fragment() {
	vec4 paint = texture(leaf_array, vec3(UV, v_layer)) * COLOR;
	ALPHA = paint.a;
	ALPHA_SCISSOR_THRESHOLD = 0.39;
	ALPHA_ANTIALIASING_EDGE = 0.28;
	ALPHA_TEXTURE_COORDINATE = UV * 256.0;

	vec3 outward = normalize(facing);
	NORMAL = normalize(mat3(VIEW_MATRIX) * outward);

	vec4 site = texture(shelter_map, field_uv);
	vec4 sky = texture(sky_map, sky_uv);
	vec4 lamps = texture(lamp_map, field_uv);
	float height = place.y - (site.r * 36.0 - 2.0);
	float sky_view = mix(
		mix(mix(sky.r, sky.g, smoothstep(0.12, 2.1, height)), sky.b, smoothstep(2.1, 4.7, height)),
		sky.a, smoothstep(4.7, 8.2, height)
	);
	float ground_contact = lamps.b * exp(-max(0.0, place.y - (lamps.g * 36.0 - 2.0) - 0.09) * 3.6);

	float wet = 0.0;
	float snow = 0.0;
	float fleck = 0.0;
	if (brumere_weather.x > 0.001 || brumere_weather.y > 0.001) {
		fleck = sin(place.x * 2.08 + sin(place.z * 2.93)) * sin(place.z * 1.64 + place.x * 0.35);
		float up_face = smoothstep(-0.15, 0.72, outward.y + 0.14 * fleck);
		wet = brumere_weather.x * up_face;
		// Delicate winter snow frosting on tree crowns & upper boughs (matching Brumère snow.png!)
		float canopy_frost = brumere_weather.y * (0.45 + 0.55 * up_face) * (0.76 + 0.24 * sky_view);
		snow = smoothstep(0.12 + 0.14 * fleck, 0.80, canopy_frost);
	}

	vec3 frosted = mix(vec3(0.86, 0.90, 0.95), vec3(0.94, 0.96, 0.99), 0.5 + 0.5 * fleck);
	vec3 coat = mix(paint.rgb * (1.0 - wet * 0.16), frosted, snow * 0.86);
	ALBEDO = coat * mix(1.0, 0.84, ground_contact);
	AO = mix(0.58, 1.0, sky_view) * (1.0 - 0.24 * ground_contact);
	AO_LIGHT_AFFECT = 0.14;
	METALLIC = 0.0;
	ROUGHNESS = mix(mix(0.82, 0.38, wet), 0.90, snow);
	SPECULAR = mix(0.28, 0.50, wet);

	float bounce = 0.0;
	vec3 lamp_tint = vec3(0.97, 0.79, 0.52);
	if (brumere_lamplight > 0.004) {
		float floor_lift = place.y - (lamps.g * 36.0 - 2.0);
		bounce = dot(texture(shift_map, field_uv), brumere_shifts) * exp(-0.48 * max(0.0, floor_lift - 0.38));
		lamp_tint = mix(vec3(0.97, 0.79, 0.52), vec3(1.0, 0.49, 0.18), lamps.a);
	}

	float horizon_open = 0.17 + 0.83 * smoothstep(-0.52, 0.96, dot(outward.xz, brumere_sun_bearing) + outward.y * 0.27);
	float far_sky = 0.22 + 0.78 * smoothstep(-0.33, 0.96, -dot(outward.xz, brumere_sun_bearing) + outward.y * 0.72);
	vec3 sky_arch = brumere_sky * (0.72 * max(brumere_twilight.r, brumere_twilight.b)) * far_sky;
	vec3 daylight = (brumere_twilight * horizon_open + sky_arch) * sky_view * sky_view * (1.0 - 0.55 * ground_contact);
	vec3 fill = daylight + lamp_tint * brumere_lamplight * bounce * 0.52;

	if (OUTPUT_IS_SRGB) {
		vec3 ambient = max(vec3(0.025), brumere_sky * 0.17);
		EMISSION = coat * (pow(ambient + fill, vec3(1.0 / 2.2)) - v_amb_gamma);
	} else {
		EMISSION = coat * fill;
	}
	BACKLIGHT = paint.rgb * vec3(0.13, 0.14, 0.10) * sky_view * (1.0 - snow);
	EMISSION += coat * brumere_sky * 0.065 * sky_view * (1.0 - snow);
}
