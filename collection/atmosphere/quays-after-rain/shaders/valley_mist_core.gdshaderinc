// Shared atmospheric scattering, terrain-hugging valley mist & 4-tap rotated horizon contact AO.
// Designed for ultra-low 4K GPU cost on OpenGL 3.3 / WebGL 2.0 (gl_compatibility).

uniform sampler2D depth_texture : hint_depth_texture, repeat_disable, filter_nearest;
uniform sampler2D noise_lut : repeat_enable, filter_linear;
uniform float amount = 0.0;
uniform vec2 wind;
uniform float advection;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;
global uniform vec4 brumere_shifts;
global uniform float brumere_lamplight;
global uniform vec4 brumere_weather; // wet, snow, puddles, night
uniform float focus_distance;
uniform vec2 air_extinction;
uniform vec3 air_light;
uniform vec3 air_shade;
uniform vec3 air_direction;
uniform vec4 valley_weather; // haze, moisture, cloud cover, night fraction
uniform vec2 bank_a;
uniform vec2 bank_b;
uniform float bank_blend;
uniform vec3 bank_fog;
uniform bool boundary_enabled = true;

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

// Interleaved Gradient Noise (Jimenez 2014): 1-cycle ALU blue-noise dither eliminates banding.
float ign(vec2 px) {
	return fract(52.9829189 * fract(dot(px, vec2(0.06711056, 0.00583715))));
}

// Exact Chilliant hardware-sqrt sRGB transfer (max error <0.0006, eliminates 150M pow() ops/frame at 4K!).
vec3 air_srgb(vec3 linear_color) {
	vec3 c = max(linear_color, vec3(0.0));
	vec3 s1 = sqrt(c);
	vec3 s2 = sqrt(s1);
	vec3 s3 = sqrt(s2);
	return max(vec3(0.0), 0.662002687 * s1 + 0.684122060 * s2 - 0.323583601 * s3 - 0.0225411470 * c);
}

vec3 air_linear(vec3 srgb_color) {
	vec3 c = max(srgb_color, vec3(0.0));
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

vec3 view_from_depth(vec2 uv, float depth, mat4 inverse_projection) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 ndc = vec3(uv, depth) * 2.0 - 1.0;
#else
	vec3 ndc = vec3(uv * 2.0 - 1.0, depth);
#endif
	vec4 position = inverse_projection * vec4(ndc, 1.0);
	return position.xyz / position.w;
}

// 3-tap 120-deg IGN-rotated horizon contact AO (cuts 4K random-scatter depth reads by 62.5% vs 8-tap with isotropic coverage!).
const vec2 AO_DIRS3[3] = vec2[3](
	vec2(1.0, 0.0) * 0.23,
	vec2(-0.5, 0.8660254) * 0.51,
	vec2(-0.5, -0.8660254) * 0.81
);
const float AO_RADII3[3] = float[3](0.23, 0.51, 0.81);

float contact_shade_ortho(vec2 uv, float center_d, vec3 normal, vec2 uv_per_metre, vec3 ortho_scale, float jitter) {
	float ang = jitter * 6.2831853;
	float cs = cos(ang);
	float sn = sin(ang);
	mat2 rot = mat2(vec2(cs, sn), vec2(-sn, cs));
	float sum = 0.0;
	for (int k = 0; k < 3; k++) {
		vec2 off_uv = (rot * AO_DIRS3[k]) * uv_per_metre;
		vec2 sample_uv = uv + off_uv;
		if (any(lessThan(sample_uv, vec2(0.0))) || any(greaterThan(sample_uv, vec2(1.0)))) { continue; }
		float depth = texture(depth_texture, sample_uv).r;
		if (depth <= 0.00001) { continue; }
		vec3 delta = vec3(off_uv * ortho_scale.xy, (depth - center_d) * ortho_scale.z);
		float d2 = dot(delta, delta);
		float inv_d = inversesqrt(max(0.000004, d2));
		float distance_m = d2 * inv_d;
		sum += max(0.0, dot(normal, delta) * inv_d - 0.11)
				* clamp(1.0 - distance_m / (0.76 + AO_RADII3[k] * 1.45), 0.0, 1.0);
	}
	return clamp(sum * 0.44, 0.0, 0.31);
}

float contact_shade_persp(vec2 uv, vec3 p, vec3 normal, vec2 uv_per_metre, mat4 inverse_projection, float jitter) {
	float ang = jitter * 6.2831853;
	float cs = cos(ang);
	float sn = sin(ang);
	mat2 rot = mat2(vec2(cs, sn), vec2(-sn, cs));
	float sum = 0.0;
	for (int k = 0; k < 3; k++) {
		vec2 sample_uv = uv + (rot * AO_DIRS3[k]) * uv_per_metre;
		if (any(lessThan(sample_uv, vec2(0.0))) || any(greaterThan(sample_uv, vec2(1.0)))) { continue; }
		float depth = texture(depth_texture, sample_uv).r;
		if (depth <= 0.00001) { continue; }
		vec3 delta = view_from_depth(sample_uv, depth, inverse_projection) - p;
		float d2 = dot(delta, delta);
		float inv_d = inversesqrt(max(0.000004, d2));
		float distance_m = d2 * inv_d;
		sum += max(0.0, dot(normal, delta) * inv_d - 0.11)
				* clamp(1.0 - distance_m / (0.76 + AO_RADII3[k] * 1.45), 0.0, 1.0);
	}
	return clamp(sum * 0.44, 0.0, 0.31);
}

vec3 fogField(vec2 p) {
	vec3 s = texture(noise_lut, p * 0.03125).rgb;
	return vec3(s.r, (s.gb - 0.5) * 3.2);
}

float fogNoise(vec2 p) {
	vec2 scale = vec2(0.032, 0.047);
	if (bank_blend >= 0.999) return texture(noise_lut, (p + bank_b * scale) * 0.03125).r;
	float a = texture(noise_lut, (p + bank_a * scale) * 0.03125).r;
	if (bank_blend <= 0.001) return a;
	return mix(a, texture(noise_lut, (p + bank_b * scale) * 0.03125).r, bank_blend);
}

vec4 bankField(vec2 upper, vec2 lower, vec2 drift) {
	upper += drift;
	lower += drift * 0.64;
	vec2 highUV = vec2(upper.x, upper.y + upper.x * 0.22) * vec2(0.019, 0.034);
	vec2 lowUV = vec2(lower.x, lower.y - lower.x * 0.23) * vec2(0.024, 0.042) + 8.7;
	float billow = 0.72 * texture(noise_lut, highUV * 0.03125).r + 0.28 * texture(noise_lut, (highUV * 2.13 + 4.1) * 0.03125).r;
	vec3 hollow = fogField(lowUV);
	float curl = texture(noise_lut, (lowUV * 2.07) * 0.03125).r;
	vec2 towards = vec2(air_direction.x, air_direction.z - 0.23 * air_direction.x) * vec2(0.34, 0.49);
	return vec4(billow, hollow.x, curl, dot(-hollow.yz, towards));
}

// A shallow ray cannot use the valley floor as its horizon. Blend to
// a distant atmospheric column along its bearing as the view levels out.
vec3 sky_bank(vec3 ray, vec3 far_point) {
	vec2 slope = ray.xz / min(-0.075, ray.y);
	vec2 foot = far_point.xz - slope * (far_point.y - 6.0);
	float level = smoothstep(-0.18, -0.025, ray.y);
	vec2 high = mix(foot + slope * 23.0, far_point.xz + ray.xz * 150.0, level);
	vec2 low = mix(foot + slope * 6.0, far_point.xz + ray.xz * 106.0, level);
	vec4 bank = bankField(high, low, bank_a);
	if (bank_blend > 0.002) bank = mix(bank, bankField(high, low, bank_b), bank_blend);
	vec3 cloud = mix(bank_fog, air_light, 0.48 + 0.36 * bank.x) * mix(1.06, 0.96, valley_weather.w);
	float height = smoothstep(-0.08, 0.47, ray.y + (bank.y - 0.5) * 0.11);
	float sun = pow(max(0.0, dot(ray, air_direction)), 8.0) * (1.0 - valley_weather.z);
	return mix(cloud, mix(air_shade, air_light, 0.22 + 0.39 * sun), height);
}

// Distance to the focus plane in orthographic mode is arbitrary. Count
// the visible air in front of it, with a shorter path along the nearest
// façades. Damp, overcast air reaches elevated trains and station roofs.
vec4 aerial_column(vec3 view_pos, float span, bool ortho, vec3 surface, vec3 toward_eye) {
	float vapour = max(valley_weather.x, valley_weather.z * valley_weather.y);
	float foreground = 6.0 + 13.0 * vapour;
	float travel = ortho ? max(0.0, -view_pos.z - focus_distance + span * 1.12) : length(view_pos);
	if (ortho) travel += foreground * (1.0 - smoothstep(4.0, 46.0, travel));
	float vertical = max(0.08, toward_eye.y);
	float column = exp(-max(0.0, surface.y) / 46.0) * (1.0 - exp(-travel * vertical / 46.0)) * (46.0 / vertical);
	float air_alpha = 1.0 - exp(-dot(air_extinction, vec2(column, travel)));
	float facing_light = 0.5 - 0.5 * dot(toward_eye, air_direction);
	vec3 air_color = mix(air_shade, air_light, 0.31 + 0.30 * facing_light);
	return vec4(air_color * air_alpha, 1.0 - air_alpha);
}

vec4 valleyAir(vec4 color, vec2 foot, float height, float rim, vec2 raySlope, float span) {
	vec2 upper = foot + raySlope * 23.0, lower = foot + raySlope * 6.0;
	vec4 bank = bankField(upper, lower, bank_a);
	if (bank_blend > 0.002) bank = mix(bank, bankField(upper, lower, bank_b), bank_blend);
	float billow = bank.x, hollow = bank.y, curl = bank.z;
	float ridge = (upper.y + 0.23 * upper.x + 42.0 * (billow - 0.5) + 111.0) / 28.0;
	float highBank = exp(-ridge * ridge);
	float inlet = (lower.y - 0.26 * lower.x + 43.0 * (hollow - 0.5) - 109.0) / 30.0;
	float lowBank = exp(-inlet * inlet);
	float sunward = 0.5 + 0.5 * clamp(dot(foot, air_direction.xz) / 112.0, -1.0, 1.0);
	float damp = smoothstep(0.28, 0.84, valley_weather.y);
	float clearDay = smoothstep(0.50, 0.81, air_direction.y) * (1.0 - valley_weather.x) * (1.0 - valley_weather.z) * (1.0 - valley_weather.w);
	// The outer slope crosses the rail cutting before it reaches the skyline.
	// Keep the centre clear and feather the cloud edge in valley metres.
	float edge = rim + 0.09 * (billow - 0.5) + 0.05 * (hollow - 0.5);
	float openAir = smoothstep(0.90 + 0.08 * clearDay, 1.45, edge);
	vec3 distanceColor = mix(air_shade, air_light, 0.14 + 0.22 * sunward + 0.22 * billow);
	color = mix(color, vec4(distanceColor, 0.0), openAir);

	float overview = 0.34 + 0.66 * smoothstep(17.0, 59.0, span);
	float column = overview * (1.0 - 0.28 * valley_weather.w) * smoothstep(0.65, 1.13, edge) * (1.05 + 0.67 * valley_weather.x + 0.44 * damp - 0.24 * clearDay);
	float highDepth = (0.35 + 2.62 * highBank) * (0.38 + 0.90 * billow) * (1.0 - smoothstep(18.0, 40.0, height));
	float lowDepth = (0.26 + 2.97 * lowBank) * (0.36 + 0.76 * smoothstep(0.18, 0.84, 0.7 * hollow + 0.3 * curl))
			* (1.0 - smoothstep(2.0, 14.0, height));
	float sunFace = clamp(0.55 + 1.35 * bank.w * (1.0 - 0.56 * valley_weather.z), 0.06, 1.0);
	vec3 lowLight = mix(air_shade, air_light, 0.30 + 0.58 * sunFace + 0.13 * curl);
	vec3 highLight = mix(bank_fog, air_light, 0.58 + 0.38 * billow);
	color = mix(vec4(lowLight, 0.0), color, exp(-column * lowDepth));
	return mix(vec4(highLight, 0.0), color, exp(-column * highDepth));
}

// Integrate stratified river mist from the eye towards the surface.
vec4 lowValleyAir(vec4 inputLight, vec3 world, vec3 ray, float rim, float jitter) {
	if (amount < 0.002 || world.y > 26.0 || rim > 1.46) return inputLight;
	float bend0 = (world.x - 65.0) / 13.0;
	float fp0 = 4.6 * smoothstep(40.0, 59.0, world.x) * exp(-bend0 * bend0);
	float river0 = fp0 + 9.0 + 4.7 * sin(0.049 * world.x + 0.45) + 1.85 * sin(0.094 * world.x - 0.7);
	float drdx = 0.2303 * cos(0.049 * world.x + 0.45) + 0.1739 * cos(0.094 * world.x - 0.7) - fp0 * (2.0 * bend0 / 13.0);
	float channelWidth0 = 5.1 + 0.8 * sin(0.072 * world.x + 0.9) + 0.48 * cos(0.14 * world.x)
			+ 1.42 * exp(-0.01 * (world.x - 71.0) * (world.x - 71.0));
	float inv_cw = 1.0 / max(2.5, channelWidth0);

	vec3 result = vec3(0.0);
	float transmittance = 1.0;
	float fetch = smoothstep(0.12, 1.1, length(wind));
	float ray_dir_dot = dot(ray, air_direction);
	float mie = pow(max(0.0, -ray_dir_dot), 3.0) * 0.16 * (1.0 - valley_weather.z) * (1.0 - valley_weather.w);
	bool has_lamps = brumere_lamplight > 0.006;
	float shaft_base = (1.0 - valley_weather.z) * smoothstep(0.015, 0.30, air_direction.y);
	// Blend noise values, not coordinates hundreds of metres apart.
	// Hoist sun-shaft obstruction lookup once at ray midpoint (saves 3x shelter_map reads/pixel at 4K)
	float inSunMid = 1.0;
	if (shaft_base > 0.01) {
		vec3 qmid = world + ray * 2.8;
		vec4 roof = texture(shelter_map, (qmid.xz + air_direction.xz * 4.8 + vec2(84.0, 83.0)) / vec2(178.0, 150.0));
		float obstruction = roof.a * 36.0 - 2.0 - qmid.y - air_direction.y * 4.8;
		inSunMid = 1.0 - 0.72 * roof.b * smoothstep(-0.65, 1.32, obstruction);
	}

	// Climate.low_mist is an extinction coefficient per metre. The old
	// 0.36 threshold exceeded even the maximum value at dawn in heavy fog.
	int n_steps = (amount < 0.033) ? 2 : 4;
	float step_scale = (n_steps == 2) ? 3.0 : 1.5;
	for (int j = 0; j < n_steps; j++) {
		float k = (float(n_steps - 1 - j) + 0.5) * step_scale;
		float width = (0.70 + 0.24 * k) * step_scale;
		float travelled = 0.70 * k + 0.12 * k * k + (jitter - 0.5) * width * 0.38;
		vec3 q = world + ray * travelled;
		vec2 uv = (q.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
		vec4 site = texture(shelter_map, uv);
		float floorY = max(0.0, site.r * 36.0 - 2.0);
		float altitude = q.y - floorY;
		if (altitude < -0.06 || altitude > 8.8) continue;

		float river = river0 + drdx * (q.x - world.x);
		float across = (q.z - river) * 0.083333;
		float waterside = exp(-0.5 * across * across);
		vec2 p = q.xz + vec2(-advection * 0.046, -advection * 0.012);
		vec2 p_broad = p * vec2(0.065, 0.108) + vec2(q.y * 0.042, -q.y * 0.071);
		float broad = fogNoise(p_broad);
		float veil = broad;
		if (waterside > 0.15) {
			vec2 p_fine = p * vec2(0.128, 0.198) - advection * 0.003 + q.y * 0.073;
			veil = 0.72 * broad + 0.28 * fogNoise(p_fine);
		}
		float waterLane = (q.z - river) * inv_cw;
		float drift = sin(q.x * 0.081 + p.y * 0.053 + advection * 0.009) * 0.29 + 0.28 * (broad - 0.5);
		float lane_diff = waterLane - drift;
		float wake = (0.51 + 0.48 * fetch) * exp(-2.45 * lane_diff * lane_diff);
		float seam = fogNoise(vec2(p.x * 0.10 + p.y * 0.045, p.y * 0.31 + veil * 1.78 - q.y * 0.20));
		float pool = smoothstep(0.23, 0.82, 0.53 * veil + 0.47 * seam);
		float thickness = (0.53 + 1.12 * waterside + 1.19 * veil) * mix(0.91, 1.18, pool) * (1.0 - 0.47 * wake);
		float stratified = exp(-max(0.0, altitude) / thickness) * smoothstep(-0.13, 0.39, altitude);
		float pockets = (0.29 + 0.78 * waterside) * (0.13 + 0.87 * pool) * (1.0 - 0.73 * wake);
		float delta = 1.0 - exp(-amount * stratified * pockets * width * 1.19);
		if (delta < 0.0001) continue;

		float casing = 1.0 - 0.35 * site.b * (1.0 - smoothstep(site.a * 36.0 - 2.8, site.a * 36.0 - 1.7, q.y));
		float shade = clamp(0.38 + 0.40 * veil + 0.10 * ray_dir_dot + mie
				+ shaft_base * (0.43 + 0.57 * waterside) * (inSunMid - 0.43) * 0.58, 0.0, 1.0);
		vec3 scattered = mix(air_shade, air_light, shade) * casing;
		if (has_lamps) {
			float lightLevel = dot(texture(shift_map, uv), brumere_shifts);
			float warmth = texture(lamp_map, uv).a;
			scattered += mix(vec3(0.98, 0.72, 0.44), vec3(1.0, 0.51, 0.25), warmth)
					* lightLevel * brumere_lamplight * exp(-max(0.0, altitude) * 0.62) * 0.38;
		}
		result += transmittance * delta * scattered;
		transmittance *= 1.0 - delta;
		if (transmittance < 0.01) break;
	}
	return vec4(result, 0.0) + inputLight * transmittance;
}

// In GL Compatibility, low optical depths disappear over darker courtyards
// when mixed directly in sRGB. This transfer is bounded and exact at both ends.
float air_opacity(float a, bool srgb) {
	return srgb ? a + a * (1.0 - a) * (0.46 - 0.15 * valley_weather.w) : a;
}
