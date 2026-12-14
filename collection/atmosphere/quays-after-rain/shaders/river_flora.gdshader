shader_type spatial;
render_mode cull_disabled;
#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/canopy.gdshaderinc"

global uniform vec4 brumere_weather;
varying float leaf;
varying float sky_side;
varying float wet_stone;

void vertex() {
	// Bark, wet stone and the bases of stems are pinned. Long pendant shoots
	// bow further at their tips while sharing the old canopy's gust field.
	float weight = COLOR.a;
	leaf = smoothstep(0.10, 0.23, weight);
	float bend = smoothstep(0.22, 0.99, weight);
	vec3 place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (weight > 0.18) {
		vec2 sway = canopy_breeze(place, weight - 0.18, brumere_surface_wind, TIME) * (0.75 + 1.94 * bend);
		// Preserve the water margin at peak storm gusts. The longest
		// hanging shoots stay inside their enlarged visibility bounds.
		float limit = place.y < 1.04 ? 0.012 : 0.21;
		VERTEX.xz += sway * min(1.0, limit / max(length(sway), 0.0001));
		COLOR.rgb *= canopy_tint(place, weight, NORMAL, brumere_sun_bearing);
	}
	wet_stone = (1.0 - step(0.04, weight)) * (1.0 - smoothstep(0.01, 0.26, place.y));
	sky_side = smoothstep(-0.26, 0.94, NORMAL.y + dot(NORMAL.xz, brumere_sun_bearing) * 0.38);
	NORMAL = normalize(NORMAL + vec3(0.0, 0.38 * leaf, 0.0));
}

void fragment() {
	vec3 paint = COLOR.rgb;
	if (!OUTPUT_IS_SRGB) {
		paint = pow(paint, vec3(2.2));
	}
	float wet = max(brumere_weather.x, wet_stone);
	float snow = smoothstep(0.14, 0.9, brumere_weather.y) * sky_side * (1.0 - wet_stone);
	ALBEDO = mix(paint * (1.0 - 0.16 * wet), vec3(0.83, 0.88, 0.94), snow);
	ROUGHNESS = mix(0.90, 0.46, wet);
	SPECULAR = 0.21 + 0.13 * wet_stone;
	BACKLIGHT = ALBEDO * vec3(0.21,0.24,0.14) * leaf * (1.0-snow);
	EMISSION = ALBEDO * (brumere_sky * 0.105 + brumere_twilight * 0.14) * leaf * sky_side;
}
