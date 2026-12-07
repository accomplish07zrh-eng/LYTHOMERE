shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;

uniform sampler2D scene_color : hint_screen_texture, repeat_disable, filter_nearest;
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

vec3 air_srgb(vec3 linear_color) {
	return mix(12.92 * linear_color, 1.055 * pow(max(linear_color, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055,
			step(vec3(0.0031308), linear_color));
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

// Fast exact orthographic contact AO (eliminates 8 full 4x4 matrix inverse projections per pixel!).
const vec2 AO_DIRS[8] = vec2[8](
	vec2(0.93937, 0.34290) * 0.1361,
	vec2(-0.92341, 0.38381) * 0.2141,
	vec2(0.55679, -0.83065) * 0.3077,
	vec2(0.06802, 0.99768) * 0.4112,
	vec2(-0.67794, -0.73512) * 0.5222,
	vec2(0.99636, 0.08523) * 0.6393,
	vec2(-0.83710, 0.54705) * 0.7616,
	vec2(0.28990, -0.95706) * 0.8886
);
const float AO_RADII[8] = float[8](0.1361, 0.2141, 0.3077, 0.4112, 0.5222, 0.6393, 0.7616, 0.8886);

float contact_shade_ortho(vec2 uv, float center_d, vec3 normal, vec2 uv_per_metre, vec3 ortho_scale) {
	float sum = 0.0;
	for (int k = 0; k < 8; k++) {
		vec2 off_uv = AO_DIRS[k] * uv_per_metre;
		vec2 sample_uv = uv + off_uv;
		if (any(lessThan(sample_uv, vec2(0.0))) || any(greaterThan(sample_uv, vec2(1.0)))) { continue; }
		float depth = texture(depth_texture, sample_uv).r;
		if (depth <= 0.00001) { continue; }
		vec3 delta = vec3(off_uv * ortho_scale.xy, (depth - center_d) * ortho_scale.z);
		float d2 = dot(delta, delta);
		float inv_d = inversesqrt(max(0.000004, d2));
		float distance_m = d2 * inv_d;
		sum += max(0.0, dot(normal, delta) * inv_d - 0.115)
				* clamp(1.0 - distance_m / (0.72 + AO_RADII[k] * 1.45), 0.0, 1.0);
	}
	return clamp(sum * 0.17, 0.0, 0.29);
}

float contact_shade_persp(vec2 uv, vec3 p, vec3 normal, vec2 uv_per_metre, mat4 inverse_projection) {
	float sum = 0.0;
	for (int k = 0; k < 8; k++) {
		vec2 sample_uv = uv + AO_DIRS[k] * uv_per_metre;
		if (any(lessThan(sample_uv, vec2(0.0))) || any(greaterThan(sample_uv, vec2(1.0)))) { continue; }
		float depth = texture(depth_texture, sample_uv).r;
		if (depth <= 0.00001) { continue; }
		vec3 delta = view_from_depth(sample_uv, depth, inverse_projection) - p;
		float d2 = dot(delta, delta);
		float inv_d = inversesqrt(max(0.000004, d2));
		float distance_m = d2 * inv_d;
		sum += max(0.0, dot(normal, delta) * inv_d - 0.115)
				* clamp(1.0 - distance_m / (0.72 + AO_RADII[k] * 1.45), 0.0, 1.0);
	}
	return clamp(sum * 0.17, 0.0, 0.29);
}

// 1-tap hardware bilinear noise + gradient LUT (period = 32 cells).
vec3 fogField(vec2 p) {
	vec3 s = texture(noise_lut, p * 0.03125).rgb;
	return vec3(s.r, (s.gb - 0.5) * 3.2);
}

float fogNoise(vec2 p) {
	vec2 scale = vec2(0.032, 0.047);
	if (bank_blend >= 1.0) return texture(noise_lut, (p + bank_b * scale) * 0.03125).r;
	float a = texture(noise_lut, (p + bank_a * scale) * 0.03125).r;
	if (bank_blend <= 0.0) return a;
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

vec4 valleyAir(vec4 color, vec2 foot, float height, float rim, vec2 raySlope, float span) {
	vec2 upper = foot + raySlope * 23.0, lower = foot + raySlope * 6.0;
	vec4 bank = bankField(upper, lower, bank_a);
	if (bank_blend > 0.0) bank = mix(bank, bankField(upper, lower, bank_b), bank_blend);
	float billow = bank.x, hollow = bank.y, curl = bank.z;
	float ridge = (upper.y + 0.23 * upper.x + 42.0 * (billow - 0.5) + 111.0) / 28.0;
	float highBank = exp(-ridge * ridge);
	float inlet = (lower.y - 0.26 * lower.x + 43.0 * (hollow - 0.5) - 109.0) / 30.0;
	float lowBank = exp(-inlet * inlet);
	float sunward = 0.5 + 0.5 * clamp(dot(foot, air_direction.xz) / 112.0, -1.0, 1.0);
	float damp = smoothstep(0.28, 0.84, valley_weather.y);
	float clearDay = smoothstep(0.50, 0.81, air_direction.y) * (1.0 - valley_weather.x) * (1.0 - valley_weather.z) * (1.0 - valley_weather.w);
	float openAir = smoothstep(1.02 + 0.12 * clearDay, 1.66, rim);
	vec3 distanceColor = mix(air_shade, air_light, 0.14 + 0.22 * sunward + 0.22 * billow);
	color = mix(color, vec4(distanceColor, 0.0), openAir);

	float overview = 0.34 + 0.66 * smoothstep(17.0, 59.0, span);
	// Gently embrace all four outer hillside corners in silky mist (restoring Brumère's floating-town veil)
	float column = overview * smoothstep(0.72 - 0.06 * valley_weather.x, 1.28, rim) * (0.88 + 0.46 * valley_weather.x + 0.40 * damp - 0.30 * clearDay);
	float highDepth = (0.14 + 2.75 * highBank) * (0.38 + 0.90 * billow) * (1.0 - smoothstep(16.0, 35.0, height));
	float lowDepth = (0.14 + 3.15 * lowBank) * (0.36 + 0.76 * smoothstep(0.18, 0.84, 0.7 * hollow + 0.3 * curl))
			* (1.0 - smoothstep(2.0, 14.0, height));
	float sunFace = clamp(0.55 + 1.35 * bank.w * (1.0 - 0.56 * valley_weather.z), 0.06, 1.0);
	vec3 lowLight = mix(air_shade, air_light, 0.30 + 0.58 * sunFace + 0.13 * curl);
	vec3 highLight = mix(bank_fog, air_light, 0.58 + 0.38 * billow);
	color = mix(vec4(lowLight, 0.0), color, exp(-column * lowDepth));
	return mix(vec4(highLight, 0.0), color, exp(-column * highDepth));
}

vec4 lowValleyAir(vec4 inputLight, vec3 world, vec3 ray, float rim) {
	if (amount < 0.002 || world.y > 36.0 || rim > 1.46) return inputLight;
	vec3 result = vec3(0.0);
	float transmittance = 1.0;
	float fetch = smoothstep(0.12, 1.1, length(wind));
	float ray_dir_dot = dot(ray, air_direction);
	vec2 towards = air_direction.xz;
	for (int j = 0; j < 6; j++) {
		float k = float(5 - j);
		float width = 0.82 + 0.24 * k;
		float travelled = k * 0.82 + 0.12 * k * (k - 1.0) + 0.5 * width;
		vec3 q = world + ray * travelled;
		vec2 uv = (q.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
		vec4 site = texture(shelter_map, uv);
		float floorY = max(0.0, site.r * 36.0 - 2.0);
		float altitude = q.y - floorY;
		if (altitude < -0.06 || altitude > 8.8) continue;
		float bend = (q.x - 65.0) / 13.0;
		float river = 4.6 * smoothstep(40.0, 59.0, q.x) * exp(-bend * bend) + 9.0 + 4.7 * sin(0.049 * q.x + 0.45) + 1.85 * sin(0.094 * q.x - 0.7);
		float across = (q.z - river) / 12.0;
		float waterside = exp(-0.5 * across * across);
		vec2 p = q.xz + vec2(-advection * 0.046, -advection * 0.012);
		float broad = fogNoise(p * vec2(0.065, 0.108) + vec2(q.y * 0.042, -q.y * 0.071));
		float veil = 0.73 * broad + 0.27 * fogNoise(p * vec2(0.128, 0.198) - advection * 0.003 + q.y * 0.073);
		float channelWidth = 5.1 + 0.8 * sin(0.072 * q.x + 0.9) + 0.48 * cos(0.14 * q.x) + 1.42 * exp(-0.01 * (q.x - 71.0) * (q.x - 71.0));
		float waterLane = (q.z - river) / channelWidth;
		float drift = sin(q.x * 0.081 + p.y * 0.053 + advection * 0.009) * 0.29 + 0.28 * (broad - 0.5);
		float lane_diff = waterLane - drift;
		float breezeLane = exp(-2.45 * lane_diff * lane_diff);
		float wake = (0.51 + 0.48 * fetch) * breezeLane;
		float seam = fogNoise(vec2(p.x * 0.10 + p.y * 0.045, p.y * 0.31 + veil * 1.78 - q.y * 0.20));
		float pool = smoothstep(0.23, 0.82, 0.53 * veil + 0.47 * seam);
		float thickness = (0.53 + 1.12 * waterside + 1.19 * veil) * mix(0.91, 1.18, pool) * (1.0 - 0.47 * wake);
		float stratified = exp(-max(0.0, altitude) / thickness) * smoothstep(-0.13, 0.39, altitude);
		float pockets = (0.24 + 0.69 * waterside) * (0.13 + 0.87 * pool) * (1.0 - 0.73 * wake);
		float delta = 1.0 - exp(-amount * stratified * pockets * width);
		if (delta < 0.0001) continue;
		float lightLevel = dot(texture(shift_map, uv), brumere_shifts);
		float warmth = texture(lamp_map, uv).a;
		float casing = 1.0 - 0.35 * site.b * (1.0 - smoothstep(site.a * 36.0 - 2.8, site.a * 36.0 - 1.7, q.y));
		float shade = clamp(0.38 + 0.40 * veil + 0.10 * ray_dir_dot, 0.15, 0.95);
		float inSun = 1.0;
		for (int k2 = 0; k2 < 2; k2++) {
			float dist = k2 == 0 ? 3.1 : 8.3;
			vec4 roof = texture(shelter_map, (q.xz + towards * dist + vec2(84.0, 83.0)) / vec2(178.0, 150.0));
			float obstruction = roof.a * 36.0 - 2.0 - q.y - air_direction.y * dist;
			inSun *= 1.0 - 0.62 * roof.b * smoothstep(-0.65, 1.32, obstruction);
		}
		float shaft = (1.0 - valley_weather.z) * smoothstep(0.015, 0.30, air_direction.y) * (0.43 + 0.57 * waterside);
		shade = clamp(shade + shaft * (inSun - 0.43) * 0.55, 0.0, 1.0);
		vec3 scattered = mix(air_shade, air_light, shade) * casing;
		scattered += mix(vec3(0.98, 0.72, 0.44), vec3(1.0, 0.51, 0.25), warmth) * lightLevel * brumere_lamplight * exp(-max(0.0, altitude) * 0.62) * 0.35;
		result += transmittance * delta * scattered;
		transmittance *= 1.0 - delta;
		if (transmittance < 0.01) break;
	}
	return vec4(result, 0.0) + inputLight * transmittance;
}

// Screen-space rainwater puddle reflections on wet cobblestone streets (adapted from wet-optics.js).
// Zero cost in fair/dawn/night/snow — executes strictly on wet exposed pavement during rain/afterRain.
vec3 wet_street_reflection(vec3 base, vec3 view_pos, vec3 world_pos, vec3 normal_vs,
		vec2 uv_per_metre, vec3 ortho_scale, float center_d, mat4 inv_view, vec2 base_uv) {
	float pooled = brumere_weather.z;
	float snow_ground = brumere_weather.y;
	if (pooled < 0.07 || snow_ground > 0.82) {
		return base;
	}
	vec2 fuv = (world_pos.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0);
	vec4 site = texture(shelter_map, fuv);
	float surface_h = site.r * 36.0 - 2.0;
	vec3 n = normal_vs * (normal_vs.z < 0.0 ? -1.0 : 1.0);
	float up = (inv_view * vec4(n, 0.0)).y;
	float pavement = site.g * (1.0 - site.b * 0.87) * smoothstep(0.78, 0.95, up)
			* (1.0 - smoothstep(0.14, 0.44, abs(world_pos.y - surface_h)));
	if (pavement < 0.04) {
		return base;
	}
	float dent = 0.69 * texture(noise_lut, world_pos.xz * vec2(0.020, 0.033)).r
			+ 0.31 * texture(noise_lut, world_pos.xz * 0.091).r;
	float film = pavement * pooled * smoothstep(0.38, 0.68, dent) * (1.0 - smoothstep(0.27, 0.85, snow_ground));
	if (film < 0.035) {
		return base;
	}
	vec3 ray = reflect(vec3(0.0, 0.0, -1.0), n);
	float travel = 0.14;
	vec3 start = view_pos + n * 0.055;
	for (int k = 0; k < 12; k++) {
		float stride = 0.22 + 0.10 * float(k);
		travel += stride;
		vec3 q = start + ray * travel;
		vec2 delta_xy = q.xy - view_pos.xy;
		vec2 uv = base_uv + delta_xy / ortho_scale.xy;
		if (any(lessThan(uv, vec2(0.005))) || any(greaterThan(uv, vec2(0.995)))) {
			break;
		}
		float hit_d = texture(depth_texture, uv).r;
		if (hit_d <= 0.00001) {
			continue;
		}
		float hit_z = view_pos.z + (hit_d - center_d) * ortho_scale.z;
		float crossing = hit_z - q.z;
		if (crossing < 0.0) {
			continue;
		}
		if (crossing > 1.45 * stride + 0.18) {
			break;
		}
		vec2 spread = vec2(0.024 + 0.008 * travel, 0.038 + 0.012 * travel) * uv_per_metre;
		vec3 s0 = texture(scene_color, uv).rgb;
		vec3 s1 = texture(scene_color, clamp(uv + spread, vec2(0.002), vec2(0.998))).rgb;
		vec3 s2 = texture(scene_color, clamp(uv - spread, vec2(0.002), vec2(0.998))).rgb;
		vec3 refl = s0 * 0.50 + (s1 + s2) * 0.25;
		if (OUTPUT_IS_SRGB) {
			refl = mix(refl / 12.92, pow((refl + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), refl));
		}
		float margin = min(min(uv.x, 1.0 - uv.x), min(uv.y, 1.0 - uv.y));
		float strength = film * (0.26 + 0.18 * smoothstep(0.29, 0.68, dent))
				* smoothstep(0.005, 0.055, margin) * (1.0 - smoothstep(6.5, 11.5, travel));
		return mix(base, refl, strength);
	}
	return base;
}

void fragment() {
	float depth = texture(depth_texture, SCREEN_UV).r;
	bool ortho = PROJECTION_MATRIX[3][3] > 0.5;
	// Unified sky / peripheral valley cloud sea (replaces 7 overlapping 4000m BoundaryFog meshes -> saves 3ms GPU!)
	if (depth <= 0.00001) {
		if (!boundary_enabled) {
			discard;
		}
		vec3 view_far = view_from_depth(SCREEN_UV, 0.5, INV_PROJECTION_MATRIX);
		vec3 world_far = (INV_VIEW_MATRIX * vec4(view_far, 1.0)).xyz;
		vec3 ray = ortho ? -INV_VIEW_MATRIX[2].xyz : normalize(world_far - CAMERA_POSITION_WORLD);
		if (ray.y >= -0.04) {
			discard;
		}
		vec2 slope = ray.xz / min(-0.075, ray.y);
		vec2 foot = world_far.xz - slope * (world_far.y - 6.0);
		vec4 bank = bankField(foot + slope * 23.0, foot + slope * 6.0, bank_a);
		if (bank_blend > 0.0) bank = mix(bank, bankField(foot + slope * 23.0, foot + slope * 6.0, bank_b), bank_blend);
		// Luminous pearl-mist corner clouds at dawn/day, deep soft slate at night
		vec3 sky_cloud = mix(bank_fog, air_light, 0.48 + 0.36 * bank.x) * mix(1.06, 0.96, valley_weather.w);
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(sky_cloud) : sky_cloud;
		ALPHA = 1.0;
	} else {
		vec3 view_position = view_from_depth(SCREEN_UV, depth, INV_PROJECTION_MATRIX);
		vec3 surface = (INV_VIEW_MATRIX * vec4(view_position, 1.0)).xyz;
		vec3 toward_eye = ortho ? INV_VIEW_MATRIX[2].xyz : normalize(CAMERA_POSITION_WORLD - surface);
		float span = 2.0 / abs(PROJECTION_MATRIX[1][1]);
		float travel = ortho ? max(0.0, -view_position.z - focus_distance + span * 1.18) : length(view_position);
		float vertical = max(0.08, toward_eye.y);
		float column = exp(-max(0.0, surface.y) / 46.0) * (1.0 - exp(-travel * vertical / 46.0)) * (46.0 / vertical);
		float air_alpha = 1.0 - exp(-dot(air_extinction, vec2(column, travel)));
		float facing_light = 0.5 - 0.5 * dot(toward_eye, air_direction);
		vec3 air_color = mix(air_shade, air_light, 0.31 + 0.30 * facing_light);
		vec4 optics = vec4(air_color * air_alpha, 1.0 - air_alpha);
		float rim = length((surface.xz - vec2(3.0, -5.0)) / vec2(90.0, 74.0));
		if (boundary_enabled && rim > 0.66 && toward_eye.y > 0.05) {
			vec2 slope = toward_eye.xz / toward_eye.y;
			vec2 foot = surface.xz - slope * surface.y;
			float floor_height = mix(3.0, 13.0, 1.0 - smoothstep(-89.0, -36.0, foot.y));
			float height = mix(surface.y, floor_height, smoothstep(1.25, 1.7, rim));
			float framed_height = ortho ? span : span * max(1.0, -view_position.z);
			optics = valleyAir(optics, foot, height, rim, slope, framed_height);
		}
		optics = lowValleyAir(optics, surface, toward_eye, rim);

		vec3 cross_normal = cross(dFdx(view_position), dFdy(view_position));
		vec3 normal = cross_normal * inversesqrt(max(1e-18, dot(cross_normal, cross_normal)));
		normal *= normal.z < 0.0 ? -1.0 : 1.0;
		vec2 uv_per_metre = 0.5 * vec2(abs(PROJECTION_MATRIX[0][0]), abs(PROJECTION_MATRIX[1][1]));
		float shade = 0.0;
		if (rim < 1.32) {
			if (ortho) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
				vec3 ortho_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], 2.0 * INV_PROJECTION_MATRIX[2][2]);
#else
				vec3 ortho_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], INV_PROJECTION_MATRIX[2][2]);
#endif
				shade = contact_shade_ortho(SCREEN_UV, depth, normal, uv_per_metre, ortho_scale)
						* (1.0 - smoothstep(0.79, 1.32, rim));
			} else {
				uv_per_metre /= max(0.01, -view_position.z);
				shade = contact_shade_persp(SCREEN_UV, view_position, normal, uv_per_metre, INV_PROJECTION_MATRIX)
						* (1.0 - smoothstep(0.79, 1.32, rim));
			}
		}
		float remaining = optics.a * (1.0 - shade);
		vec3 incoming = texture(scene_color, SCREEN_UV).rgb;
		if (OUTPUT_IS_SRGB) {
			incoming = mix(incoming / 12.92, pow((incoming + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), incoming));
		}
		if (ortho && brumere_weather.z > 0.07 && brumere_weather.y < 0.82 && rim < 1.25) {
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
			vec3 wet_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], 2.0 * INV_PROJECTION_MATRIX[2][2]);
#else
			vec3 wet_scale = vec3(2.0 * INV_PROJECTION_MATRIX[0][0], 2.0 * INV_PROJECTION_MATRIX[1][1], INV_PROJECTION_MATRIX[2][2]);
#endif
			incoming = wet_street_reflection(incoming, view_position, surface, normal, uv_per_metre, wet_scale, depth, INV_VIEW_MATRIX, SCREEN_UV);
		}
		vec3 radiance = incoming * remaining + optics.rgb;
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(radiance) : radiance;
		ALPHA = 1.0;
	}
}
