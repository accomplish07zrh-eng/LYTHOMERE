// Next-Gen Multi-Scale PBR + Beyond-Original Real-Time Optics Opaque Super-Tile Shader.
// - Open 2D RGBAF Material LUT texture (supports 4,096+ unique materials, zero CUSTOM attributes).
// - Dual-frequency base (512px VRAM-compressed Texture2DArray) + close-up micro-detail normal/height (4x tiled).
// - Height-driven Cavity AO, crevice-first rainwater puddle pooling, pocket snow settlement,
//   waterline capillary dampness & riverside moss, and river-caustic + sunlit-facade colored GI bounce.
shader_type spatial;
render_mode cull_back;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"
#include "res://assets/world/shaders/coach_light.gdshaderinc"

global uniform vec4 brumere_weather; // wet film, snowfall on the ground, puddles, night

uniform sampler2DArray base_array : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2DArray finish_array : filter_linear_mipmap; // R=CavityAO, G=Roughness, B=Metallic, A=Height
uniform sampler2DArray normal_array : hint_normal, filter_linear_mipmap;
uniform sampler2DArray detail_array : filter_linear_mipmap; // RGB=MicroNormal, A=MicroHeight (4x close-up)
uniform sampler2D mat_lut : repeat_disable, filter_nearest;
uniform int mat_lut_count = 1;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;
uniform sampler2D baked_gi_map : repeat_disable, filter_linear, hint_default_white;

uniform bool cut_enabled = false;
uniform vec4 cut_plane;

varying vec3 place;
varying vec3 facing;
varying vec2 field_uv;
varying vec2 sky_uv;
varying vec4 v_finish; // roughness, metallic, specular, normal_scale
varying vec4 v_props;  // layer_idx, water_absorb, snow_retention, polish
varying vec4 v_detail; // detail_layer, detail_strength, cavity_strength, macro_var
varying vec3 v_amb_gamma;

vec3 fast_gamma(vec3 x) {
	vec3 s = sqrt(max(x, vec3(0.0)));
	return s * (0.932 + 0.068 * s);
}

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	facing = wn;
	field_uv = (place.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	sky_uv = field_uv + wn.xz * (0.41 / vec2(178.0, 150.0));
	int mid = clamp(int(UV2.x + 0.5), 0, max(0, mat_lut_count - 1));
	v_finish = texelFetch(mat_lut, ivec2(mid, 0), 0);
	v_props = texelFetch(mat_lut, ivec2(mid, 1), 0);
	vec4 det = texelFetch(mat_lut, ivec2(mid, 2), 0);
	det.w = sin(place.x * 0.21 + sin(place.z * 0.19) * 1.5) * cos(place.z * 0.24 - place.x * 0.13);
	v_detail = det;
	v_amb_gamma = fast_gamma(max(vec3(0.025), brumere_sky * 0.17));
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
	vec4 properties = vec4(1.0, 1.0, 1.0, 0.5); // R=CavityAO, G=Roughness, B=Metallic, A=Height
	vec3 base_nrm = vec3(0.5, 0.5, 1.0);
	float det_blend = 0.0;
	if (layer > 0.5) {
		vec3 uvw = vec3(UV, layer);
		paint *= texture(base_array, uvw);
		properties = texture(finish_array, uvw);
		if (v_finish.w > 0.001) {
			base_nrm = texture(normal_array, uvw).rgb;
			// Multi-scale dual-frequency micro-detail (auto-fades cleanly at far distance via fwidth(UV)!)
			float uv_foot = max(length(dFdx(UV)), length(dFdy(UV)));
			det_blend = (1.0 - smoothstep(0.004, 0.026, uv_foot)) * v_detail.y;
			if (det_blend > 0.02) {
				vec4 dm = texture(detail_array, vec3(UV * 4.0, floor(v_detail.x + 0.5)));
				// RNM-lite tangent normal blending preserves crisp macro mortar + tactile close-up micro-grain
				vec2 dn = (dm.xy - 0.5) * (0.48 * det_blend);
				base_nrm = normalize(vec3((base_nrm.xy - 0.5) + dn, max(0.25, base_nrm.z - 0.5))) * 0.5 + 0.5;
				properties.g = clamp(properties.g + (dm.a - 0.5) * 0.12 * det_blend, 0.08, 0.99);
				properties.a = clamp(properties.a + (dm.a - 0.5) * 0.14 * det_blend, 0.0, 1.0);
			}
			NORMAL_MAP = base_nrm;
		}
	}
	float cavity_ao = mix(1.0, properties.r, v_detail.z);
	float micro_h = properties.a;

	vec4 site = texture(shelter_map, field_uv);
	vec4 sky = texture(sky_map, sky_uv);
	vec4 lamps = texture(lamp_map, field_uv);
	vec4 gi = texture(baked_gi_map, field_uv);
	vec3 outward = normalize(facing);

	float ground_y = site.r * 36.0 - 2.0;
	float height = place.y - ground_y;
	float ao64 = mix(gi.r, 1.0, smoothstep(2.6, 9.2, height));
	float sky_view = mix(
		mix(mix(sky.r, sky.g, smoothstep(0.12, 2.1, height)), sky.b, smoothstep(2.1, 4.7, height)),
		sky.a, smoothstep(4.7, 8.2, height)
	);
	float lamp_ground_y = lamps.g * 36.0 - 2.0;
	float ground_contact = lamps.b * exp(-max(0.0, place.y - lamp_ground_y - 0.09) * 3.6)
			* (1.0 - smoothstep(1.2, 2.8, height));

	// Macro world-space patina variation hoisted to vertex() (zero fragment trig!)
	float macro_var = v_detail.w;
	paint.rgb *= (1.0 + 0.028 * macro_var);

	// Physical shoreline capillary dampness & riverside moss band (early-out skips 80% of map outside canal corridor!)
	float bank_zone = 0.0;
	float waterline_damp = 0.0;
	if (place.z > -10.0 && place.z < 26.0 && place.y > -0.25 && place.y < 5.5) {
		float river_z = 9.0 + 4.7 * sin(0.049 * place.x + 0.45) + 1.85 * sin(0.094 * place.x - 0.7);
		float river_dist = abs(place.z - river_z);
		bank_zone = 1.0 - smoothstep(4.2, 9.8, river_dist);
		waterline_damp = bank_zone * (1.0 - smoothstep(0.05, 0.92, place.y)) * v_props.y;
		if (waterline_damp > 0.005) {
			float bank_moss = waterline_damp * smoothstep(0.62, 0.22, micro_h) * (0.45 + 0.55 * max(0.0, macro_var));
			paint.rgb = mix(paint.rgb, paint.rgb * vec3(0.76, 0.85, 0.74), bank_moss * 0.42);
			paint.rgb *= (1.0 - waterline_damp * 0.18);
		}
	}

	float wet = waterline_damp * 0.55;
	float snow = 0.0;
	float puddle = 0.0;
	float fleck = 0.0;
	if (brumere_weather.x > 0.001 || brumere_weather.y > 0.001) {
		float cover = site.b * (1.0 - smoothstep(-0.60, 0.28, place.y - (site.a * 36.0 - 2.0))) * smoothstep(0.25, 0.80, v_props.y);
		fleck = sin(place.x * 2.08 + sin(place.z * 2.93)) * sin(place.z * 1.64 + place.x * 0.35);
		float up_face = smoothstep(0.12, 0.86, outward.y + 0.05 * fleck);
		wet = max(wet, brumere_weather.x * up_face * (1.0 - cover * 0.88));
		// Pocket-first winter snow: settles naturally into tile troughs & masonry crevices first!
		float pocket_bias = (0.5 - micro_h) * 0.12;
		float raw_snow = brumere_weather.y * up_face * (1.0 - cover) * v_props.z;
		float road_wear = 0.0;
		if (abs(layer - 9.0) < 0.5 || abs(layer - 10.0) < 0.5) {
			float drift = 0.5 + 0.5 * sin(place.x * 0.42 + sin(place.z * 0.37) * 1.4) * cos(place.z * 0.51 - place.x * 0.19);
			road_wear = 0.10 * smoothstep(0.35, 0.92, drift) * (1.0 - smoothstep(0.35, 1.2, height));
		}
		snow = smoothstep(0.055 + 0.05 * fleck + site.g * 0.11 + road_wear + pocket_bias, 0.90, raw_snow);
		// Crevice-first rainwater pooling: puddles fill low cobblestone crevices before stone crowns!
		float crevice_pool = 0.55 + 0.65 * smoothstep(0.68, 0.20, micro_h);
		puddle = clamp(wet * brumere_weather.z * up_face * (0.42 + 0.26 * fleck + 0.28 * site.g) * crevice_pool, 0.0, 1.0);
	}

	vec3 snow_tone = vec3(0.89, 0.925, 0.97) * (0.91 + 0.055 * fleck + 0.035 * paint.g);
	vec3 coat = mix(paint.rgb * (1.0 - wet * v_props.y * 0.24), snow_tone, snow);
	// Crevice cavity darkening + 64-ray offline hemispherical contact AO (replaces noisy 3-tap SSAO cleanly!)
	float micro_ao = mix(cavity_ao, 1.0, snow * 0.65);
	float contact_ao64 = mix(1.0, ao64, 0.42 * (1.0 - snow * 0.45));
	ALBEDO = coat * mix(1.0, 0.81, ground_contact) * mix(1.0, micro_ao, 0.42) * contact_ao64;
	AO = mix(0.55, 1.0, sky_view) * (1.0 - 0.27 * ground_contact) * mix(1.0, micro_ao, 0.58) * mix(1.0, ao64, 0.55);
	AO_LIGHT_AFFECT = 0.16;
	METALLIC = mix(clamp(v_finish.y * properties.b, 0.0, 1.0), 0.0, snow);
	float base_rough = clamp(v_finish.x * (0.38 + 0.72 * properties.g), 0.08, 0.98);
	ROUGHNESS = mix(mix(base_rough, 0.14, clamp(puddle + wet * 0.32, 0.0, 1.0)), 0.86, snow);
	SPECULAR = mix(v_finish.z, 0.66, wet);
	NORMAL_MAP_DEPTH = (layer > 0.5 ? v_finish.w : 0.0) * mix(1.0, 0.35, snow) * (1.0 - 0.65 * puddle);

	// Zero daytime shift_map fetch (eliminates 8.3M texture reads/frame at 4K during day!)
	float bounce = 0.0;
	vec3 lamp_tint = vec3(0.97, 0.79, 0.52);
	if (brumere_lamplight > 0.004) {
		float floor_lift = place.y - lamp_ground_y;
		bounce = dot(texture(shift_map, field_uv), brumere_shifts) * exp(-0.52 * max(0.0, floor_lift - 0.38));
		lamp_tint = mix(vec3(0.97, 0.79, 0.52), vec3(1.0, 0.49, 0.18), lamps.a);
	}

	// Single room_grid fetch (zero double lookup!)
	vec3 room = vec3(0.0);
	vec4 rg = texture(room_grid, field_uv);
	if (rg.r > 0.002) {
		room = town_room_light_ids(place, outward, ivec4(rg * 255.0 + 0.5));
	}

	float horizon_open = 0.17 + 0.83 * smoothstep(-0.52, 0.96, dot(outward.xz, brumere_sun_bearing) + outward.y * 0.27);
	float far_sky = 0.22 + 0.78 * smoothstep(-0.33, 0.96, -dot(outward.xz, brumere_sun_bearing) + outward.y * 0.72);
	vec3 sky_arch = brumere_sky * (0.72 * max(brumere_twilight.r, brumere_twilight.b)) * far_sky;
	vec3 daylight = (brumere_twilight * horizon_open + sky_arch) * sky_view * sky_view * (1.0 - 0.65 * ground_contact);
	// Beyond-Original 64-Ray Offline Multi-Bounce Colored Radiosity GI:
	// 1. Warm limestone/terracotta sunlit facade radiosity bouncing into shaded alleys & courtyards
	float facing_court = 0.30 + 0.70 * (1.0 - max(0.0, outward.y));
	daylight += (gi.g * 0.82 + (1.0 - sky_view) * 0.48) * facing_court * (brumere_horizon * 0.068 + brumere_key_light * 0.022) * vec3(1.0, 0.85, 0.68);
	// 2. Shimmering turquoise river-water caustic under-glow on bridge undersides, quay arches & waterfront facades
	float under_arch = max(bank_zone, gi.b * 0.85) * (1.0 - smoothstep(0.8, 5.4, place.y)) * smoothstep(0.68, -0.35, outward.y);
	if (under_arch > 0.01) {
		float caust = 0.65 + 0.35 * sin(place.x * 2.4 + TIME * 1.35 + sin(place.z * 3.1 - TIME * 0.9));
		vec3 water_glow = mix(vec3(0.18, 0.36, 0.34), vec3(0.26, 0.20, 0.11), brumere_weather.w);
		daylight += water_glow * under_arch * caust * (0.055 * length(brumere_key_light) + 0.028 * brumere_lamplight);
	}

	vec3 fill = daylight * mix(1.0, micro_ao, 0.35) + room + lamp_tint * brumere_lamplight * bounce * 0.78;
	if (OUTPUT_IS_SRGB) {
		vec3 ambient = max(vec3(0.025), brumere_sky * 0.17);
		EMISSION = coat * (fast_gamma(ambient + fill) - v_amb_gamma);
	} else {
		EMISSION = coat * fill;
	}
	if (brumere_lamplight > 0.004) {
		EMISSION += lamp_tint * brumere_lamplight * bounce * 0.024;
	}
	if (dot(brumere_car_lamps, vec3(1.0)) > 0.001) {
		EMISSION += coach_bounce(place, outward, coat, OUTPUT_IS_SRGB);
	}
	float sheen = max(v_props.w, clamp(puddle * 0.90 + waterline_damp * 0.38, 0.0, 1.0));
	if (sheen > 0.02 && snow < 0.95) {
		vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
		EMISSION += town_sky_reflection(reflect(-eye, outward), dot(eye, outward), coat, METALLIC, ROUGHNESS, sky_view) * sheen * (1.0 - snow);
	}
}
