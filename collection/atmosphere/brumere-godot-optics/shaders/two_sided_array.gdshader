// Batched two-sided finish shader (linen, cloth, paper, grass, petal, leaf) using Texture2DArray + UV2 LUT.
shader_type spatial;
render_mode cull_disabled;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"

global uniform vec4 brumere_weather;

uniform sampler2DArray base_array : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2DArray finish_array : filter_linear_mipmap;
uniform sampler2DArray normal_array : hint_normal, filter_linear_mipmap;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

uniform vec4 mat_c0[24]; // (roughness, metallic, specular, normal_scale)
uniform vec4 mat_c1[24]; // (layer_idx, water_absorb, snow_retention, flags: 0=none, 1=linen, 2=foliage)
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
	int mid = clamp(int(UV2.x + 0.5), 0, 23);
	v_finish = mat_c0[mid];
	v_props = mat_c1[mid];
	float flags = v_props.w;
	if (flags > 0.5 && flags < 1.5) {
		float hem = 1.0 - UV.y;
		float breeze = 0.033 * sin(TIME * 1.12 + place.x * 2.3) + 0.016 * sin(TIME * 2.07 + place.z * 3.6 + hem * 2.0);
		VERTEX.z += hem * hem * breeze * length(brumere_surface_wind);
		VERTEX.x += 0.013 * hem * sin(TIME * 0.73 + place.z);
	} else if (flags > 1.5) {
		VERTEX.xz += brumere_surface_wind * (0.026 * sin(TIME * 0.85 + place.x * 0.57 + place.z * 0.4) + 0.012 * sin(TIME * 1.6 + place.x * 1.4));
	}
	field_uv = (place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	sky_uv = field_uv + wn.xz * (0.41 / vec2(178.0, 150.0));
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

	float height = place.y - (site.r * 36.0 - 2.0);
	float sky_view = mix(
		mix(mix(sky.r, sky.g, smoothstep(0.12, 2.1, height)), sky.b, smoothstep(2.1, 4.7, height)),
		sky.a, smoothstep(4.7, 8.2, height)
	);
	float lamp_ground_y = lamps.g * 36.0 - 2.0;
	float ground_contact = lamps.b * exp(-max(0.0, place.y - lamp_ground_y - 0.09) * 3.6);

	float wet = 0.0;
	float snow = 0.0;
	float fleck = 0.0;
	if (brumere_weather.x > 0.001 || brumere_weather.y > 0.001) {
		float cover = site.b * (1.0 - smoothstep(-0.60, 0.28, place.y - (site.a * 36.0 - 2.0)));
		fleck = sin(place.x * 2.08 + sin(place.z * 2.93)) * sin(place.z * 1.64 + place.x * 0.35);
		float up_face = smoothstep(0.05, 0.82, abs(outward.y) + 0.06 * fleck);
		wet = brumere_weather.x * up_face * (1.0 - cover * 0.88);
		// Foliage shrubs/trees receive softer winter frosting even on vertical leaves
		float canopy_boost = v_props.w > 1.5 ? 0.32 : 0.0;
		float raw_snow = brumere_weather.y * (canopy_boost + (1.0 - canopy_boost) * up_face) * (1.0 - cover) * v_props.z;
		snow = smoothstep(0.08 + 0.06 * fleck + site.g * 0.11, 0.88, raw_snow);
	}

	vec3 coat = mix(paint.rgb * (1.0 - wet * v_props.y * 0.22), vec3(0.88, 0.92, 0.97) * (0.91 + 0.055 * fleck + 0.035 * paint.g), snow);
	ALBEDO = coat * mix(1.0, 0.81, ground_contact);
	AO = mix(0.55, 1.0, sky_view) * (1.0 - 0.27 * ground_contact);
	AO_LIGHT_AFFECT = 0.14;
	METALLIC = mix(v_finish.y * properties.b, 0.0, snow);
	ROUGHNESS = mix(mix(v_finish.x * properties.g, 0.26, wet * 0.6), 0.88, snow);
	SPECULAR = mix(v_finish.z, 0.52, wet);
	NORMAL_MAP_DEPTH = (layer > 0.5 ? v_finish.w : 0.0) * mix(1.0, 0.4, snow);

	float floor_lift = place.y - lamp_ground_y;
	float bounce = dot(texture(shift_map, field_uv), brumere_shifts) * exp(-0.52 * max(0.0, floor_lift - 0.38));
	vec3 lamp_tint = mix(vec3(0.97, 0.79, 0.52), vec3(1.0, 0.49, 0.18), lamps.a);

	vec3 room = vec3(0.0);
	if (texture(room_grid, field_uv).r > 0.002) {
		room = town_room_light(place, outward);
	}

	float horizon_open = 0.17 + 0.83 * smoothstep(-0.52, 0.96, dot(outward.xz, brumere_sun_bearing) + outward.y * 0.27);
	float far_sky = 0.22 + 0.78 * smoothstep(-0.33, 0.96, -dot(outward.xz, brumere_sun_bearing) + outward.y * 0.72);
	vec3 sky_arch = brumere_sky * (0.72 * max(brumere_twilight.r, brumere_twilight.b)) * far_sky;
	vec3 daylight = (brumere_twilight * horizon_open + sky_arch) * sky_view * sky_view * (1.0 - 0.65 * ground_contact);
	vec3 fill = daylight + room + lamp_tint * brumere_lamplight * bounce * 0.74;

	if (OUTPUT_IS_SRGB) {
		vec3 ambient = max(vec3(0.025), brumere_sky * 0.17);
		EMISSION = coat * (pow(ambient + fill, vec3(1.0 / 2.2)) - pow(ambient, vec3(1.0 / 2.2)));
	} else {
		EMISSION = coat * fill;
	}
}
