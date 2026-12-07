// Batched double-sided material shader (linen, canvas awnings, meadow grass, petals, paper).
// Shares the unified 42-layer PBR Texture2DArray + open 2D RGBAF Material LUT (zero VRAM duplication!).
shader_type spatial;
render_mode cull_disabled;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"
#include "res://assets/world/shaders/coach_light.gdshaderinc"

global uniform vec4 brumere_weather; // wet film, snowfall on the ground, puddles, night

uniform sampler2DArray base_array : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2DArray finish_array : filter_linear_mipmap;
uniform sampler2DArray normal_array : hint_normal, filter_linear_mipmap;
uniform sampler2D mat_lut : repeat_disable, filter_nearest;
uniform int mat_lut_count = 1;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

varying vec3 place;
varying vec3 facing;
varying vec2 field_uv;
varying vec2 sky_uv;
varying vec4 v_finish; // roughness, metallic, specular, normal_scale
varying vec4 v_props;  // layer_idx, absorb, snow_retention, flags (1=linen, 2=foliage)
varying vec3 v_amb_gamma;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	facing = wn;
	int mid = clamp(int(UV2.x + 0.5), 0, max(0, mat_lut_count - 1));
	v_finish = texelFetch(mat_lut, ivec2(mid, 0), 0);
	v_props = texelFetch(mat_lut, ivec2(mid, 1), 0);
	v_amb_gamma = pow(max(vec3(0.025), brumere_sky * 0.17), vec3(1.0 / 2.2));
	float flag = v_props.w;
	if (flag > 0.5 && flag < 1.5) {
		float hem = 1.0 - UV.y;
		float breeze = 0.033 * sin(TIME * 1.12 + place.x * 2.3) + 0.016 * sin(TIME * 2.07 + place.z * 3.6 + hem * 2.0);
		VERTEX.z += hem * hem * breeze * length(brumere_surface_wind);
		VERTEX.x += 0.013 * hem * sin(TIME * 0.73 + place.z);
		place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	} else if (flag >= 1.5) {
		VERTEX.xz += brumere_surface_wind * (0.026 * sin(TIME * 0.85 + place.x * 0.57 + place.z * 0.40) + 0.012 * sin(TIME * 1.60 + place.x * 1.40));
		place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	}
	field_uv = (place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	sky_uv = field_uv + wn.xz * (0.41 / vec2(178.0, 150.0));
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(12.92 * COLOR.rgb, 1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), COLOR.rgb));
	}
}

void fragment() {
	float layer = floor(v_props.x + 0.5);
	vec4 paint = COLOR;
	vec4 properties = vec4(1.0, 1.0, 0.0, 0.5);
	if (layer > 0.5) {
		vec3 uvw = vec3(UV, layer);
		paint *= texture(base_array, uvw);
		properties = texture(finish_array, uvw);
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
	float ground_contact = lamps.b * exp(-max(0.0, place.y - lamp_ground_y - 0.09) * 3.6)
			* (1.0 - smoothstep(1.2, 2.8, height));

	float wet = 0.0;
	float snow = 0.0;
	float fleck = 0.0;
	if (brumere_weather.x > 0.001 || brumere_weather.y > 0.001) {
		float cover = site.b * (1.0 - smoothstep(-0.60, 0.28, place.y - (site.a * 36.0 - 2.0)));
		fleck = sin(place.x * 2.08 + sin(place.z * 2.93)) * sin(place.z * 1.64 + place.x * 0.35);
		float up_face = smoothstep(0.12, 0.86, outward.y + 0.05 * fleck);
		wet = brumere_weather.x * up_face * (1.0 - cover * 0.88);
		if (v_props.w >= 1.5) {
			float canopy_up = smoothstep(-0.20, 0.70, outward.y + 0.14 * fleck);
			snow = smoothstep(0.14 + 0.14 * fleck, 0.82, brumere_weather.y * (0.45 + 0.55 * canopy_up) * (1.0 - cover * 0.6));
		} else {
			snow = smoothstep(0.055 + 0.05 * fleck + site.g * 0.11, 0.93, brumere_weather.y * up_face * (1.0 - cover) * v_props.z);
		}
	}

	vec3 coat = mix(paint.rgb * (1.0 - wet * v_props.y * 0.22), vec3(0.89, 0.925, 0.97) * (0.91 + 0.055 * fleck + 0.035 * paint.g), snow);
	ALBEDO = coat * mix(1.0, 0.81, ground_contact) * mix(1.0, properties.r, 0.30);
	AO = mix(0.55, 1.0, sky_view) * (1.0 - 0.27 * ground_contact) * mix(1.0, properties.r, 0.45);
	AO_LIGHT_AFFECT = 0.14;
	METALLIC = 0.0;
	ROUGHNESS = mix(mix(v_finish.x * (0.45 + 0.60 * properties.g), 0.26, wet * 0.45), 0.88, snow);
	SPECULAR = mix(v_finish.z, 0.56, wet);
	NORMAL_MAP_DEPTH = (layer > 0.5 ? v_finish.w : 0.0) * mix(1.0, 0.4, snow);
	// Subsurface sunlight transmission on foliage, petals & hanging linen!
	if (v_props.w > 0.5) {
		BACKLIGHT = coat * (v_props.w >= 1.5 ? vec3(0.14, 0.16, 0.09) : vec3(0.10, 0.09, 0.08)) * sky_view * (1.0 - snow);
	}

	float bounce = 0.0;
	vec3 lamp_tint = vec3(0.97, 0.79, 0.52);
	if (brumere_lamplight > 0.004) {
		float floor_lift = place.y - lamp_ground_y;
		bounce = dot(texture(shift_map, field_uv), brumere_shifts) * exp(-0.52 * max(0.0, floor_lift - 0.38));
		lamp_tint = mix(vec3(0.97, 0.79, 0.52), vec3(1.0, 0.49, 0.18), lamps.a);
	}

	vec3 room = vec3(0.0);
	vec4 rg = texture(room_grid, field_uv);
	if (rg.r > 0.002) {
		room = town_room_light_ids(place, outward, ivec4(rg * 255.0 + 0.5));
	}

	float horizon_open = 0.17 + 0.83 * smoothstep(-0.52, 0.96, dot(outward.xz, brumere_sun_bearing) + outward.y * 0.27);
	float far_sky = 0.22 + 0.78 * smoothstep(-0.33, 0.96, -dot(outward.xz, brumere_sun_bearing) + outward.y * 0.72);
	vec3 sky_arch = brumere_sky * (0.72 * max(brumere_twilight.r, brumere_twilight.b)) * far_sky;
	vec3 daylight = (brumere_twilight * horizon_open + sky_arch) * sky_view * sky_view * (1.0 - 0.65 * ground_contact);
	float facing_court = 0.3 + 0.7 * (1.0 - max(0.0, outward.y));
	daylight += (1.0 - sky_view) * facing_court * (brumere_horizon * 0.048 + brumere_key_light * 0.012) * vec3(1.0, 0.84, 0.68);
	vec3 fill = daylight + room + lamp_tint * brumere_lamplight * bounce * 0.74;

	if (OUTPUT_IS_SRGB) {
		vec3 ambient = max(vec3(0.025), brumere_sky * 0.17);
		EMISSION = coat * (pow(ambient + fill, vec3(1.0 / 2.2)) - v_amb_gamma);
	} else {
		EMISSION = coat * fill;
	}
	if (brumere_lamplight > 0.004) {
		EMISSION += lamp_tint * brumere_lamplight * bounce * 0.021;
	}
	if (dot(brumere_car_lamps, vec3(1.0)) > 0.001) {
		EMISSION += coach_bounce(place, outward, coat, OUTPUT_IS_SRGB);
	}
}
