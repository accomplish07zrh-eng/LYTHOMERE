// World-space surface response for the Brumère GLBs and their original optical surveys.
#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"
#include "res://assets/world/shaders/coach_light.gdshaderinc"
uniform bool polished = false;
uniform bool hanging_linen = false;
uniform bool foliage = false;
global uniform vec4 brumere_weather; // wet film, snowfall on the ground, puddles, night
uniform sampler2D base_map : source_color, hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D finish_map : hint_default_white, filter_linear_mipmap;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;
uniform vec4 base_tint : source_color = vec4(1.0);
uniform vec4 finish = vec4(1., 0., .5, 0.); // roughness, metallic, specular, normal strength
uniform vec2 settlement = vec2(1., 1.); // water absorption and snow retention
uniform vec4 map_transform = vec4(1., 1., 0., 0.);
uniform bool cut_enabled = false;
uniform vec4 cut_plane;
varying vec3 place;
varying vec3 facing;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 1.)).xyz;
	facing = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	// glTF COLOR_0 is linear. Compatibility multiplies vertex RGB in display space.
	if (OUTPUT_IS_SRGB) {
		COLOR.rgb = mix(12.92 * COLOR.rgb, 1.055 * pow(max(COLOR.rgb, vec3(0.0)), vec3(1.0/2.4)) - .055, step(vec3(.0031308), COLOR.rgb));
	}
#ifdef TWO_SIDED_PAINT
	if (hanging_linen) {
		float hem = 1. - UV.y;
		float breeze = .033*sin(TIME*1.12 + place.x*2.3) + .016*sin(TIME*2.07 + place.z*3.6 + hem*2.);
		VERTEX.z += hem*hem*breeze*length(brumere_surface_wind);
		VERTEX.x += .013*hem*sin(TIME*.73 + place.z);
	} else if (foliage) {
		VERTEX.xz += brumere_surface_wind * (.026*sin(TIME*.85 + place.x*.57 + place.z*.4) + .012*sin(TIME*1.6 + place.x*1.4));
	}
#endif
#ifdef LEAF_CARD
	float tip = clamp(abs(VERTEX.y) * .13, 0., 1.);
	VERTEX.xz += tip * brumere_surface_wind * (.026 * sin(TIME*.85 + place.x*.57 + place.z*.4) + .012 * sin(TIME*1.6 + place.x*1.4));
#endif
}

void fragment() {
	if (cut_enabled && dot(cut_plane.xyz, place) + cut_plane.w < 0.) { discard; }
	vec2 uv = UV * map_transform.xy + map_transform.zw;
	vec4 paint = texture(base_map, uv) * base_tint * COLOR;
#ifdef LEAF_CARD
	// Both sides of the painted shoot use its authored, upward-facing normal.
	NORMAL = normalize(mat3(VIEW_MATRIX) * facing);
	ALPHA = paint.a;
	ALPHA_SCISSOR_THRESHOLD = .39;
	ALPHA_ANTIALIASING_EDGE = .28;
	ALPHA_TEXTURE_COORDINATE = uv * vec2(textureSize(base_map, 0));
#endif
	vec2 field_uv = (place.xz + vec2(84., 83.)) / vec2(178., 150.);
	vec4 site = texture(shelter_map, field_uv);
	vec4 sky = texture(sky_map, field_uv + normalize(facing).xz * .41/vec2(178.,150.));
	vec4 lamps = texture(lamp_map, field_uv);
	float height = place.y - (site.r * 36. - 2.);
	float cover = site.b * (1. - smoothstep(-.60, .28, place.y - (site.a * 36. - 2.))) * smoothstep(0.25, 0.80, settlement.x);
	float sky_view = mix(mix(mix(sky.r, sky.g, smoothstep(.12, 2.1, height)), sky.b, smoothstep(2.1, 4.7, height)), sky.a, smoothstep(4.7, 8.2, height));
	float ground_contact = lamps.b * exp(-max(0., place.y - (lamps.g * 36. - 2.) - .09) * 3.6) * (1.0 - smoothstep(1.2, 2.8, height));
	float fleck = sin(place.x * 2.08 + sin(place.z * 2.93)) * sin(place.z * 1.64 + place.x * .35);
	float up_face = smoothstep(.12, .86, normalize(facing).y + .05 * fleck);
	float wet = brumere_weather.x * up_face * (1. - cover * .88);
#ifdef LEAF_CARD
	float canopy_up = smoothstep(-0.15, 0.72, normalize(facing).y + 0.14 * fleck);
	float snow = smoothstep(0.12 + 0.14 * fleck, 0.80, brumere_weather.y * (0.45 + 0.55 * canopy_up) * (0.76 + 0.24 * sky_view));
#else
	float snow = brumere_weather.y * up_face * (1. - cover) * settlement.y;
	snow = smoothstep(.055 + .05 * fleck + site.g * .11, .93, snow);
#endif
	vec3 coat = mix(paint.rgb * (1. - wet * settlement.x * .24), vec3(.87, .91, .96) * (.91 + .055 * fleck + .035 * paint.g), snow);
	ALBEDO = coat * mix(1., .81, ground_contact);
	AO = mix(.55, 1., sky_view) * (1. - .27 * ground_contact);
	AO_LIGHT_AFFECT = .14;
	vec3 properties = texture(finish_map, uv).rgb;
	METALLIC = mix(finish.y * properties.b, .0, snow);
	float puddle = wet * brumere_weather.z * up_face * (.45 + .27 * fleck + .28 * site.g);
	ROUGHNESS = mix(mix(finish.x * properties.g, .19, clamp(puddle + wet * .27, 0., 1.)), .88, snow);
	SPECULAR = mix(finish.z, .58, wet);
	NORMAL_MAP = texture(normal_map, uv).rgb;
	NORMAL_MAP_DEPTH = finish.w * mix(1., .4, snow);
	float floor_lift = place.y - (lamps.g*36.-2.);
	float bounce = dot(texture(shift_map, field_uv), brumere_shifts) * exp(-.52*max(0.,floor_lift-.38));
	vec3 lamp_tint = mix(vec3(.97,.79,.52), vec3(1.,.49,.18), lamps.a);
	vec3 outward = normalize(facing);
	vec3 room = town_room_light(place, outward);
	vec3 eye = normalize((INV_VIEW_MATRIX*vec4(VIEW,0.)).xyz);
	float horizon_open = .17+.83*smoothstep(-.52,.96,dot(outward.xz,brumere_sun_bearing)+outward.y*.27);
	float far_sky = .22+.78*smoothstep(-.33,.96,-dot(outward.xz,brumere_sun_bearing)+outward.y*.72);
	vec3 sky_arch = brumere_sky * (.72*max(brumere_twilight.r,brumere_twilight.b))*far_sky;
	vec3 daylight = (brumere_twilight*horizon_open+sky_arch) * sky_view*sky_view*(1.-.65*ground_contact);
	float facing_court = .3+.7*(1.-max(0.,outward.y));
	daylight += (1.-sky_view)*facing_court * (brumere_horizon*.048+brumere_key_light*.012)*vec3(1.,.84,.68);
	vec3 fill = daylight + room + lamp_tint * brumere_lamplight * bounce * .74;
	if (OUTPUT_IS_SRGB) {
		// GLES3 sums light in display space. Convert the contribution above the ambient floor once.
		vec3 ambient = max(vec3(.025), brumere_sky*.17);
		EMISSION = coat * (pow(ambient+fill, vec3(1./2.2))-pow(ambient, vec3(1./2.2)));
	} else {
		EMISSION = coat * fill;
	}
	EMISSION += lamp_tint * brumere_lamplight * bounce *.021;
	EMISSION += coach_bounce(place, outward, coat, OUTPUT_IS_SRGB);
	if (polished) {
		EMISSION += town_sky_reflection(reflect(-eye,outward), dot(eye,outward), coat, METALLIC, ROUGHNESS, sky_view) * (1.-snow);
	}
#ifdef LEAF_CARD
	// Light scattered through thin leaves keeps the sunlit side of the canopy distinct.
	BACKLIGHT = paint.rgb * vec3(.11,.12,.09) * sky_view * (1.-snow);
	EMISSION += coat * brumere_sky * .065 * sky_view * (1.-snow);
#endif
}
