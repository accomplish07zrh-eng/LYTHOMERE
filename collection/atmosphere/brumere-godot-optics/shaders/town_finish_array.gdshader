// Batched world-space opaque surface shader using Texture2DArray + UV2 material LUT.
// Zero CUSTOM0/CUSTOM1 vertex attributes (immune to GLES3 RGBA8_UNORM quirk; 100% WebGL 2 proof).
shader_type spatial;
render_mode cull_back;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"
#include "res://assets/world/shaders/coach_light.gdshaderinc"

global uniform vec4 brumere_weather; // wet film, snowfall on the ground, puddles, night

uniform sampler2DArray base_array : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2DArray finish_array : filter_linear_mipmap;
uniform sampler2DArray normal_array : hint_normal, filter_linear_mipmap;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

uniform vec4 mat_c0[48]; // (roughness, metallic, specular, normal_scale)
uniform vec4 mat_c1[48]; // (layer_idx, water_absorb, snow_retention, polished)
uniform bool cut_enabled = false;
uniform vec4 cut_plane;

varying vec3 place;
varying vec3 facing;
varying vec2 field_uv;
varying vec2 sky_uv;
varying vec4 v_finish;
varying vec4 v_props;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	facing = wn;
	field_uv = (place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	sky_uv = field_uv + wn.xz * (0.41 / vec2(178.0, 150.0));
	int mid = clamp(int(UV2.x + 0.5), 0, 47);
	v_finish = mat_c0[mid];
	v_props = mat_c1[mid];
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(12.92 * COLOR.rgb, 1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), COLOR.rgb));
	}
}

void fragment() {
	if (cut_enabled && dot(cut_plane.xyz, place) + cut_plane.w < 0.0) {
		discard;
	}
	float layer = floor(v_props.x + 0.5);
	vec4 paint = COLOR;
	vec3 properties = vec3(1.0);
	if (layer > 0.5) {
		vec3 uvw = vec3(UV, layer);
		paint *= texture(base_array, uvw);
		properties = texture(finish_array, uvw).rgb;
		if (v_finish.w > 0.001) {
			NORMAL_MAP = texture(normal_array, uvw).rgb;
		}
	}

	vec4 site = texture(shelter_map, field_uv);
	vec4 sky = texture(sky_map, sky_uv);
	vec4 lamps = texture(lamp_map, field_uv);
	vec3 outward = normalize(facing);

	float ground_y = site.r * 36.0 - 2.0;
	float height = place.y - ground_y;
	float sky_view = mix(
		mix(mix(sky.r, sky.g, smoothstep(0.12, 2.1, height)), sky.b, smoothstep(2.1, 4.7, height)),
		sky.a, smoothstep(4.7, 8.2, height)
	);
	float lamp_ground_y = lamps.g * 36.0 - 2.0;
	float ground_contact = lamps.b * exp(-max(0.0, place.y - lamp_ground_y - 0.09) * 3.6);
	// Suppress false dark ground-contact blotches high up on roofs/chimneys
	ground_contact *= (1.0 - smoothstep(1.2, 2.8, height));

	float wet = 0.0;
	float snow = 0.0;
	float puddle = 0.0;
	float fleck = 0.0;
	if (brumere_weather.x > 0.001 || brumere_weather.y > 0.001) {
		// Only walls/ground (absorb ~0.96) receive overhead eave cover; pitched roofs (absorb ~0.11) never blotch around chimneys.
		float cover = site.b * (1.0 - smoothstep(-0.60, 0.28, place.y - (site.a * 36.0 - 2.0))) * smoothstep(0.25, 0.80, v_props.y);
		fleck = sin(place.x * 2.08 + sin(place.z * 2.93)) * sin(place.z * 1.64 + place.x * 0.35);
		float up_face = smoothstep(0.12, 0.86, outward.y + 0.05 * fleck);
		wet = brumere_weather.x * up_face * (1.0 - cover * 0.88);
		float raw_snow = brumere_weather.y * up_face * (1.0 - cover) * v_props.z;
		// Organic drifted snow wear along exposed road paving (no periodic banding)
		float road_wear = 0.0;
		if (abs(layer - 5.0) < 0.5 || abs(layer - 9.0) < 0.5) {
			float drift = 0.5 + 0.5 * sin(place.x * 0.42 + sin(place.z * 0.37) * 1.4) * cos(place.z * 0.51 - place.x * 0.19);
			road_wear = 0.10 * smoothstep(0.35, 0.92, drift) * (1.0 - smoothstep(0.35, 1.2, height));
		}
		snow = smoothstep(0.055 + 0.05 * fleck + site.g * 0.11 + road_wear, 0.91, raw_snow);
		puddle = wet * brumere_weather.z * up_face * (0.45 + 0.27 * fleck + 0.28 * site.g);
	}

	vec3 snow_tone = vec3(0.89, 0.925, 0.97) * (0.91 + 0.055 * fleck + 0.035 * paint.g);
	vec3 coat = mix(paint.rgb * (1.0 - wet * v_props.y * 0.24), snow_tone, snow);
	ALBEDO = coat * mix(1.0, 0.81, ground_contact);
	AO = mix(0.55, 1.0, sky_view) * (1.0 - 0.27 * ground_contact);
	AO_LIGHT_AFFECT = 0.14;
	METALLIC = mix(v_finish.y * properties.b, 0.0, snow);
	ROUGHNESS = mix(mix(v_finish.x * properties.g, 0.16, clamp(puddle + wet * 0.30, 0.0, 1.0)), 0.86, snow);
	SPECULAR = mix(v_finish.z, 0.62, wet);
	NORMAL_MAP_DEPTH = (layer > 0.5 ? v_finish.w : 0.0) * mix(1.0, 0.4, snow);

	float floor_lift = place.y - lamp_ground_y;
	float bounce = dot(texture(shift_map, field_uv), brumere_shifts) * exp(-0.52 * max(0.0, floor_lift - 0.38));
	vec3 lamp_tint = mix(vec3(0.97, 0.79, 0.52), vec3(1.0, 0.49, 0.18), lamps.a);

	// Fast room-light early-out (85% of pixels outside buildings have zero emitters)
	vec3 room = vec3(0.0);
	if (texture(room_grid, field_uv).r > 0.002) {
		room = town_room_light(place, outward);
	}

	float horizon_open = 0.17 + 0.83 * smoothstep(-0.52, 0.96, dot(outward.xz, brumere_sun_bearing) + outward.y * 0.27);
	float far_sky = 0.22 + 0.78 * smoothstep(-0.33, 0.96, -dot(outward.xz, brumere_sun_bearing) + outward.y * 0.72);
	vec3 sky_arch = brumere_sky * (0.72 * max(brumere_twilight.r, brumere_twilight.b)) * far_sky;
	vec3 daylight = (brumere_twilight * horizon_open + sky_arch) * sky_view * sky_view * (1.0 - 0.65 * ground_contact);
	float facing_court = 0.3 + 0.7 * (1.0 - max(0.0, outward.y));
	daylight += (1.0 - sky_view) * facing_court * (brumere_horizon * 0.048 + brumere_key_light * 0.012) * vec3(1.0, 0.84, 0.68);
	vec3 fill = daylight + room + lamp_tint * brumere_lamplight * bounce * 0.78;

	if (OUTPUT_IS_SRGB) {
		vec3 ambient = max(vec3(0.025), brumere_sky * 0.17);
		EMISSION = coat * (pow(ambient + fill, vec3(1.0 / 2.2)) - pow(ambient, vec3(1.0 / 2.2)));
	} else {
		EMISSION = coat * fill;
	}
	EMISSION += lamp_tint * brumere_lamplight * bounce * 0.024;
	if (dot(brumere_car_lamps, vec3(1.0)) > 0.001) {
		EMISSION += coach_bounce(place, outward, coat, OUTPUT_IS_SRGB);
	}
	// Polished surfaces + wet road/puddle sky sheen reflection
	float sheen = max(v_props.w, clamp(puddle * 0.85, 0.0, 1.0));
	if (sheen > 0.02 && snow < 0.95) {
		vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
		EMISSION += town_sky_reflection(reflect(-eye, outward), dot(eye, outward), coat, METALLIC, ROUGHNESS, sky_view) * sheen * (1.0 - snow);
	}
}
