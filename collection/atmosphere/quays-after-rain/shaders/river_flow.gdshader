// 河床折射、风浪、桥岸天光遮蔽、临岸灯火碎光与随昼夜变化的平面倒影。
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_opaque, cull_back;

global uniform vec4 brumere_weather; // wet, snow, puddles, night
global uniform vec4 brumere_shifts;
global uniform float brumere_lamplight;

// 河床和反射按线性光计算，最后经 ACES 柔和滚降转换到当前渲染器的色域。
uniform vec3 water_tone = vec3(0.0395, 0.0999, 0.0887);
uniform vec3 horizon_tone = vec3(0.38, 0.51, 0.56);
uniform vec3 bed_albedo = vec3(0.33, 0.286, 0.222);
uniform vec3 sky_irradiance = vec3(0.45, 0.62, 0.78);
uniform vec3 sun_tone = vec3(1.0, 0.85, 0.68);
uniform vec3 sun_direction = vec3(0.4, 0.8, 0.3);
uniform vec3 fill_tone = vec3(0.0);
uniform vec3 fill_direction = vec3(0.0, 1.0, 0.0);
uniform float flow_speed = 1.13;
uniform vec2 wind_vector = vec2(0.48, 0.36);
uniform float rainfall = 0.0;
uniform float silt = 0.0;
uniform float reflection_enabled = 0.0;
uniform sampler2D reflection_tex : filter_linear, repeat_disable;
uniform sampler2D sky_map : repeat_disable, filter_linear, hint_default_white;
uniform sampler2D bank_lamps : repeat_disable, filter_nearest, hint_default_black;
uniform mat4 mirror_matrix;
uniform vec2 mirror_texel = vec2(0.001, 0.001);

// Each hull supplies its world origin and three local axes after streaming and motion.
uniform int skiff_count = 0;
uniform vec4 skiff_frames[20];

// (local X, half width, rail height) from the original skiffs.js hull.
const float SKIFF_HALF_LENGTH = 1.53;
const float SKIFF_KEEL_Y = -0.13;
const float SKIFF_KEEL_HALF_GAP = 0.015;
const vec3 SKIFF_RIBS[6] = vec3[6](
	vec3(-SKIFF_HALF_LENGTH, 0.024, 0.45), vec3(-1.16, 0.37, 0.31), vec3(-0.46, 0.52, 0.26),
	vec3(0.5, 0.54, 0.27), vec3(1.14, 0.36, 0.34), vec3(SKIFF_HALF_LENGTH, 0.025, 0.49));

varying vec3 world_pos;

const float IOR = 1.333;

float hash21(vec2 p) {
	vec3 a = fract(p.xyx * 0.1031);
	a += dot(a, a.yzx + 33.33);
	return fract((a.x + a.y) * a.z);
}

float noise2(vec2 p) {
	vec2 cell = floor(p);
	vec2 u = fract(p);
	u = u * u * (3.0 - 2.0 * u);
	return mix(mix(hash21(cell), hash21(cell + vec2(1.0, 0.0)), u.x),
			mix(hash21(cell + vec2(0.0, 1.0)), hash21(cell + 1.0), u.x), u.y);
}

float refracted_cos(float above_water) {
	return sqrt(1.0 - (1.0 - above_water * above_water) / (IOR * IOR));
}

float glint_lobe(vec3 n, vec3 v, vec3 l, float exponent) {
	vec3 h = (l + v) / max(length(l + v), 0.001);
	return pow(max(0.0, dot(n, h)), exponent) * max(0.0, dot(n, l));
}

vec2 rain_slope(vec2 p) {
	vec2 grid = p * 1.75;
	vec2 cell = floor(grid);
	vec2 delta = fract(grid) - 0.5 - (vec2(hash21(cell), hash21(cell + 5.3)) - 0.5) * 0.26;
	float radius = length(delta);
	float age = fract(TIME * 1.15 + hash21(cell + 9.4));
	float crest = radius - (0.035 + age * 0.32);
	float envelope = smoothstep(0.0, 0.09, age) * (1.0 - smoothstep(0.56, 1.0, age));
	float ring = sin(crest * 54.0) * exp(-abs(crest) * 29.0) * envelope;
	return delta / max(radius, 0.01) * ring * 0.052 * rainfall;
}

vec3 srgb_to_linear(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 linear_to_srgb(vec3 c) {
	return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

vec3 water_tonemap(vec3 c) {
	// Soft highlight roll-off matching Three.js ACES while keeping shadow richness.
	return (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
}

vec3 reflected_radiance(vec3 n, float open_water, vec3 night_horizon) {
	if (reflection_enabled < 0.5) {
		return night_horizon;
	}
	// Keep the anchor at a bank or pier steady. Open water bends the reflected ray.
	vec3 point = world_pos + vec3(n.x, 0.0, n.z) * (0.45 + 3.1 * open_water);
	vec4 projected = mirror_matrix * vec4(point, 1.0);
	vec2 uv = projected.xy / max(projected.w, 0.0001);
	vec2 edge = min(uv, 1.0 - uv) / mirror_texel;
	float covered = smoothstep(0.5, 3.0, min(edge.x, edge.y));
	if (covered <= 0.001) {
		return night_horizon;
	}
	vec4 reflected = texture(reflection_tex, uv);
	if (rainfall > 0.08 && open_water > 0.15) {
		vec2 blur = vec2(1.8 * rainfall * open_water * mirror_texel.x, 0.0);
		reflected = 0.50 * reflected + 0.25 * (texture(reflection_tex, uv - blur) + texture(reflection_tex, uv + blur));
	}
	vec3 radiance = reflected.rgb;
	if (OUTPUT_IS_SRGB) {
		radiance = srgb_to_linear(radiance);
	}
	return mix(night_horizon, radiance, covered * reflected.a);
}

// Shimmering warm amber lantern reflections dancing on dark night/rain river wavelets (river-lamps.js).
vec3 quayside_glints(vec3 v, vec3 n, float fresnel, float pixel, float night, float sparkle) {
	float circuit = brumere_lamplight * max(0.35, brumere_shifts.x) * smoothstep(0.18, 0.72, night + 0.22 * rainfall);
	if (circuit < 0.04) {
		return vec3(0.0);
	}
	float address = clamp((world_pos.x + 84.0) / 178.0, 0.002, 0.998);
	float light = 0.0;
	for (int i = 0; i < 4; i++) {
		vec4 source = texture(bank_lamps, vec2(address, (float(i) + 0.5) * 0.25));
		if (source.w <= 0.001) {
			continue;
		}
		vec3 delta = source.xyz - world_pos;
		float d2 = dot(delta, delta);
		if (d2 > 130.0) {
			continue;
		}
		float dist = sqrt(d2);
		vec3 half_ray = normalize(v + delta / dist);
		vec2 tilt = half_ray.xz / max(0.12, half_ray.y) - n.xz / max(0.2, n.y);
		vec2 width = vec2(0.036, 0.062) + vec2(0.032, 0.048) * rainfall + (0.088 + 0.22 * pixel) / max(dist, 0.6);
		vec2 slopes = tilt / width;
		float r2 = dot(slopes, slopes);
		float ndf = (1.0 - smoothstep(4.0, 18.0, r2)) / ((1.0 + r2) * (1.0 + r2) * 3.14159 * width.x * width.y);
		light += source.w * ndf * (1.0 - smoothstep(84.0, 130.0, d2)) / (d2 + 0.14);
	}
	return vec3(1.0, 0.56, 0.22) * (light * sparkle * circuit * max(fresnel, 0.12) * 0.58 / max(0.25, v.y));
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float strake_width(vec2 bottom, vec2 diagonal, vec2 top, float height) {
	vec2 a = height < diagonal.x ? bottom : diagonal;
	vec2 b = height < diagonal.x ? diagonal : top;
	float u = clamp((height - a.x) / max(b.x - a.x, 0.00001), 0.0, 1.0);
	return mix(a.y, b.y, u);
}

float skiff_half_width(vec2 p) {
	int rib = 0;
	for (int i = 1; i < 5; i++) {
		if (p.x >= SKIFF_RIBS[i].x) {
			rib = i;
		}
	}
	vec3 left = SKIFF_RIBS[rib];
	vec3 right = SKIFF_RIBS[rib + 1];
	float along = (p.x - left.x) / (right.x - left.x);
	vec2 low_l = vec2(SKIFF_KEEL_Y, SKIFF_KEEL_HALF_GAP);
	vec2 low_r = low_l;
	vec2 high_l = vec2(-0.04, 0.62 * left.y);
	vec2 high_r = vec2(-0.04, 0.62 * right.y);
	if (p.y >= -0.04) {
		low_l = high_l;
		low_r = high_r;
		high_l = vec2(0.57 * left.z, 0.9 * left.y);
		high_r = vec2(0.57 * right.z, 0.9 * right.y);
	}
	vec2 bottom = mix(low_l, low_r, along);
	vec2 top = mix(high_l, high_r, along);
	if (p.y >= top.x) {
		return 0.0;
	}
	float width_a = strake_width(bottom, mix(low_l, high_r, along), top, p.y);
	float width_b = strake_width(bottom, mix(high_l, low_r, along), top, p.y);
	return min(width_a, width_b);
}

bool skiff_open_gap(vec3 p, vec3 toward_eye) {
	if (toward_eye.y <= 0.0) {
		return true;
	}
	vec3 keel = p - toward_eye * ((p.y - SKIFF_KEEL_Y) / toward_eye.y);
	if (abs(keel.x) <= SKIFF_HALF_LENGTH) {
		return abs(keel.z) <= SKIFF_KEEL_HALF_GAP + 0.001;
	}
	float stem_x = clamp(keel.x, -SKIFF_HALF_LENGTH, SKIFF_HALF_LENGTH);
	vec3 stem = p - toward_eye * ((p.x - stem_x) / toward_eye.x);
	return abs(stem.z) <= skiff_half_width(vec2(stem_x, stem.y)) + 0.001;
}

bool dry_skiff_at(vec3 point, vec3 toward_eye) {
	for (int i = 0; i < skiff_count; i++) {
		int frame = i * 4;
		vec3 d = point - skiff_frames[frame].xyz;
		if (max(abs(d.x), abs(d.z)) > 1.7) {
			continue;
		}
		mat3 axes = mat3(skiff_frames[frame + 1].xyz, skiff_frames[frame + 2].xyz,
				skiff_frames[frame + 3].xyz);
		vec3 local = d * axes;
		if (abs(local.x) >= SKIFF_HALF_LENGTH || local.y <= SKIFF_KEEL_Y
				|| abs(local.z) + 0.002 >= skiff_half_width(local.xy)) {
			continue;
		}
		if (!skiff_open_gap(local, toward_eye * axes)) {
			return true;
		}
	}
	return false;
}

void fragment() {
	float across = UV.y;
	float shore = max(0.0, UV.x - abs(across));
	float open_water = smoothstep(0.22, 2.45, shore);

	vec2 current = vec2(world_pos.x, across);
	float eddy = noise2(current * vec2(0.20, 0.31) - vec2(TIME * 0.046, 0.0));
	float long_wave = across * 2.63 + world_pos.x * 0.56 + eddy * 3.6 - TIME * flow_speed;
	float short_wave = across * 7.5 - world_pos.x * 1.74 + eddy * 4.4;
	float chop = mix(sin(short_wave + TIME * 1.74), sin(short_wave - TIME * 1.74),
			smoothstep(-0.36, 0.36, wind_vector.y));
	chop *= 1.0 - smoothstep(0.75, 2.7, fwidth(short_wave));
	float swell = sin(long_wave) * (1.0 - smoothstep(0.95, 3.1, fwidth(long_wave)));
	vec2 slope = vec2(0.21, 0.98) * swell * (0.013 + 0.010 * eddy) + vec2(-0.72, 0.69) * chop * 0.013;
	slope *= mix(0.48, 1.0, open_water) * (0.72 + 0.47 * length(wind_vector));
	vec2 footprint = fwidth(world_pos.xz);
	float pixel = max(footprint.x, footprint.y);
	// Close-up capillary wind wavelets (faded cleanly by pixel footprint — zero aliasing at wide zoom).
	if (pixel < 0.14) {
		float cap_fade = (1.0 - smoothstep(0.035, 0.14, pixel)) * mix(0.55, 1.0, open_water);
		vec2 wind_dir = normalize(wind_vector + vec2(0.001, 0.0007));
		float cap_a = dot(world_pos.xz, wind_dir * 16.5) + eddy * 6.2 - TIME * 2.9;
		float cap_b = dot(world_pos.xz, vec2(-wind_dir.y, wind_dir.x) * 21.0 + wind_dir * 9.0) + TIME * 2.3;
		vec2 cap_slope = wind_dir * sin(cap_a) * 0.0095 + vec2(-wind_dir.y, wind_dir.x) * cos(cap_b) * 0.0075;
		slope += cap_slope * cap_fade * (0.75 + 0.35 * length(wind_vector));
	}
	vec3 v = PROJECTION_MATRIX[3][3] > 0.5 ? normalize(INV_VIEW_MATRIX[2].xyz)
			: normalize(CAMERA_POSITION_WORLD - world_pos);
	if (dry_skiff_at(world_pos, v)) {
		discard;
	}
	if (rainfall > 0.015 && pixel < 0.19) {
		slope += rain_slope(world_pos.xz) * (1.0 - smoothstep(0.045, 0.19, pixel));
	}
	vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
	float cos_i = clamp(dot(n, v), 0.01, 1.0);
	float cos_t = refracted_cos(cos_i);
	float rs = (cos_i - IOR * cos_t) / (cos_i + IOR * cos_t);
	float rp = (IOR * cos_i - cos_t) / (IOR * cos_i + cos_t);
	float fresnel = 0.5 * (rs * rs + rp * rp);

	float depth = 0.12 + 0.73 * smoothstep(0.03, 1.10, shore) + 2.19 * smoothstep(0.53, 3.67, shore);
	vec3 bed_ray = refract(-v, n, 1.0 / IOR);
	vec2 bed = world_pos.xz + bed_ray.xz * depth / max(0.35, -bed_ray.y);
	float sediment = noise2(bed * vec2(0.71, 1.08));
	float grain = 0.5;
	if (depth < 1.85 && pixel < 0.36) {
		float detail = (1.0 - smoothstep(0.08, 0.36, pixel)) * (1.0 - smoothstep(1.1, 1.85, depth));
		float fine_silt = noise2(bed * vec2(3.7, 5.2));
		float stones = noise2(bed * vec2(14.7, 20.2) + fine_silt * 1.6);
		grain = mix(0.5, 0.66 * fine_silt + 0.48 * stones, detail);
	}
	vec3 bed_col = bed_albedo * (0.65 + 0.38 * sediment + 0.28 * grain);

	float night = brumere_weather.w;
	vec2 field_uv = clamp((world_pos.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));
	vec2 seen_sky = texture(sky_map, field_uv).rg;
	float sky_occ = mix(0.48, 1.0, mix(seen_sky.x, seen_sky.y, 0.38));
	// Light reaches the water through the surveyed gap between the two banks.
	vec3 skylight = sky_irradiance * sky_occ * mix(0.95, 0.54, night);
	vec3 night_horizon = horizon_tone * mix(0.94, 0.66, night);

	vec3 absorption = vec3(0.96, 0.59, 0.50) + silt * vec3(0.27, 0.24, 0.17);
	vec3 sun_dir = normalize(sun_direction);
	vec3 fill_dir = normalize(fill_direction);
	vec3 key_light = sun_tone * max(0.0, sun_dir.y) * mix(1.0, 0.38, night);
	vec3 other_light = fill_tone * max(0.0, fill_dir.y) * mix(1.0, 0.42, night);

	float caustic = 1.0;
	if (depth < 1.75 && sun_dir.y > 0.08 && pixel < 0.18) {
		vec2 phase = bed * vec2(10.6, 13.1) + vec2(eddy * 4.3 + TIME * 0.67, sediment * 2.8 - TIME * 0.53);
		float fold_a = sin(phase.x + 0.81 * sin(phase.y * 0.62)) + sin(phase.y - 0.72 * cos(phase.x * 0.58));
		float fold_b = sin(phase.x * 1.48 - TIME * 0.42 + cos(phase.y * 0.94));
		float ribbon = (1.0 - smoothstep(0.03, 0.38, abs(fold_a))) * 0.75 + (1.0 - smoothstep(0.04, 0.30, abs(fold_b))) * 0.35;
		ribbon *= smoothstep(0.18, 0.76, grain + 0.25 * eddy);
		caustic += (ribbon - 0.08) * 0.28 * (1.0 - smoothstep(0.45, 1.75, depth)) * (1.0 - smoothstep(0.045, 0.18, pixel)) * (1.0 - 0.85 * rainfall);
	}

	vec3 at_bed = skylight * exp(-absorption * depth / 0.85)
			+ caustic * key_light * exp(-absorption * depth / refracted_cos(sun_dir.y))
			+ other_light * exp(-absorption * depth / refracted_cos(fill_dir.y));
	vec3 to_eye = exp(-absorption * depth / cos_t);
	float plume = noise2(current * vec2(0.121, 0.61) + vec2(-TIME * 0.042, eddy * 1.73));
	float suspension = smoothstep(0.17, 0.86, 0.72 * plume + 0.28 * sediment + 0.10 * silt);
	vec3 deep_tint = mix(water_tone, water_tone * vec3(0.74, 0.99, 1.12), night);
	vec3 water_scatter = deep_tint * mix(vec3(0.76, 0.90, 0.97), vec3(1.24, 1.10, 0.985), suspension);
	vec3 scatter = water_scatter * (0.72 * skylight + 0.36 * (key_light + other_light));
	vec3 body = mix(scatter, bed_col * at_bed / 3.14159, to_eye);

	vec3 reflected = reflected_radiance(n, open_water, night_horizon);
	float contact = 1.0 - smoothstep(0.45, 3.9, shore);
	float mirror_weight = min(0.87, fresnel * (1.32 + 0.66 * contact * (1.0 - 0.28 * rainfall)));
	vec3 color = mix(body, reflected, mix(fresnel, mirror_weight, reflection_enabled));
	// Delicate shoreline meniscus & embankment lapping foam (architecturally subtle, never cartoon white).
	if (shore < 0.44 && pixel < 0.26) {
		float edge_fade = (1.0 - smoothstep(0.02, 0.44, shore)) * (1.0 - smoothstep(0.08, 0.26, pixel));
		float lap = smoothstep(0.32, 0.88, 0.50 + 0.36 * swell + 0.38 * eddy + 0.22 * chop);
		float foam_k = edge_fade * lap * (0.16 + 0.10 * length(wind_vector) + 0.08 * rainfall) * mix(1.0, 0.45, night);
		vec3 foam_lit = (skylight * 0.75 + (key_light + other_light) * 0.42) * vec3(0.84, 0.91, 0.90);
		color = mix(color, foam_lit, clamp(foam_k, 0.0, 0.28));
	}
	// A reflected lamp breaks into short ribbons along the same ripples
	// that bend the mirrored bridge. Fade the finest changes before aliasing.
	float sparkle = 1.0 + open_water * (0.55 * chop + 0.22 * swell) * (1.0 - smoothstep(0.09, 0.22, pixel));
	color += quayside_glints(v, n, fresnel, pixel, night, sparkle);
	float lobe = mix(118.0, 68.0, rainfall);
	color += (0.26 - 0.064 * rainfall) * (sun_tone * glint_lobe(n, v, sun_dir, lobe) * mix(1.0, 0.45, night)
			+ fill_tone * glint_lobe(n, v, fill_dir, lobe) * mix(1.0, 0.50, night));
	// Gentle filmic shoulder prevents blown-out glints while preserving dark mirror richness.
	color = mix(color, water_tonemap(color * 1.12), 0.35 + 0.25 * night);
	ALBEDO = OUTPUT_IS_SRGB ? linear_to_srgb(color) : color;
}
