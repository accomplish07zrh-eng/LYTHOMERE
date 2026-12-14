// Brumère valley.js, in metres. x = centre, y = half width.
vec2 river_section(float x) {
	float bend = (x - 65.0) / 13.0;
	float fan = (x - 71.0) / 10.0;
	return vec2(9.0 + 4.7 * sin(0.049 * x + 0.45) + 1.85 * sin(0.094 * x - 0.7)
			+ 4.6 * smoothstep(40.0, 59.0, x) * exp(-bend * bend),
			5.1 + 0.8 * sin(0.072 * x + 0.9) + 0.48 * cos(0.14 * x) + 1.42 * exp(-fan * fan));
}
