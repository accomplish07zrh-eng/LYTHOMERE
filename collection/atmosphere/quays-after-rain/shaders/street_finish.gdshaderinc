#include "res://assets/world/shaders/valley_section.gdshaderinc"

// Brumère geography.js. Follow the road crowns in world space, including
// the mill bypass and the links to both bridges. Keep snow on the kerbs.
float street_wear(vec2 xz, float kind, float road, float height, float fleck) {
	// Only paved streets, setts and gravel paths.
	if (road < 0.1 || abs(height) > 0.46 || abs(kind - 1.0) > 0.5) return 0.0;
	vec2 section = river_section(xz.x);
	float north = section.x - section.y;
	float bypass = (xz.x + 44.0) / 4.5;
	vec4 centres = vec4(north - 3.85 - 2.8 * exp(-bypass * bypass),
			north - 15.5 + 0.7 * sin(xz.x * 0.11),
			section.x + section.y + 10.8 + 0.6 * sin(xz.x * 0.10),
			-35.6 + 2.65 * sin(xz.x * 0.065 - 0.5));
	vec4 offset = abs(xz.y - centres);
	float lateral = min(min(offset.x, offset.y), min(offset.z, offset.w));
	float across = abs(xz.x + sin((xz.y - section.x) * 0.064) * 1.05 - 0.9);
	float walk = 1.0 - smoothstep(0.22, 0.65, abs(across - 24.0) + fleck * 0.07);
	float rut = 1.0 - smoothstep(0.105, 0.32, abs(lateral - 0.61 + fleck * 0.065));
	float drift = 0.5 + 0.5 * sin(xz.x * 0.42 + sin(xz.y * 0.37) * 1.4) * cos(xz.y * 0.51 - xz.x * 0.19);
	return road * (1.0 - smoothstep(0.19, 0.46, abs(height)))
			* (0.075 + 0.065 * drift + max(rut * 0.37, walk * 0.23) * (0.89 + 0.11 * fleck));
}

// On clear days the original paper-coloured soil shows through the meadow.
// Limit the adjustment to green turf. Bricks, paths and walls keep their pigments.
vec3 meadow_colour(vec3 paint, float kind) {
	if (kind < 1.5) return paint;
	float leaf = smoothstep(0.01, 0.085, paint.g - 0.5 * (paint.r + paint.b));
	float value = dot(paint, vec3(0.27, 0.61, 0.12));
	return mix(paint, value * vec3(0.99, 0.966, 0.88), 0.41 * leaf);
}
