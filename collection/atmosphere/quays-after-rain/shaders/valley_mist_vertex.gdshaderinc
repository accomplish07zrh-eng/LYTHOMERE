// The light-cache tiers have no full-screen depth pass. Sample a broad
// river channel at each vertex and let the rasterizer interpolate the veil.
uniform float mist_amount = 0.0;
vec3 valley_air(vec3 horizon, vec3 sky, float night) {
	vec3 day_air = clamp(horizon * 0.92 + sky * 0.36 + vec3(0.06, 0.08, 0.10), vec3(0.0), vec3(1.18));
	return mix(day_air, sky * 0.30 + vec3(0.02, 0.03, 0.05), night);
}
float valley_veil(vec3 place) {
	float rim = length((place.xz - vec2(3.0, -5.0)) / vec2(90.0, 74.0));
	float distance_fog = smoothstep(0.77, 1.51, rim) * 0.92;
	if (mist_amount < 0.006 || place.y > 12.0) return distance_fog;
	float river = 9.0 + 4.7 * sin(0.049 * place.x + 0.45) + 1.85 * sin(0.094 * place.x - 0.7);
	float water = 1.0 - smoothstep(2.0, 16.0, abs(place.z - river));
	float bank = 1.0 - smoothstep(0.3, 6.5 + water * 3.0, place.y);
	float low_mist = min(0.38, mist_amount * (0.52 + water * 1.39)) * bank;
	return distance_fog + (1.0 - distance_fog) * low_mist;
}
