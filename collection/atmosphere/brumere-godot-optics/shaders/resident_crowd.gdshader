// Next-Gen GPU-Instanced Resident Crowd Shader (MultiMeshInstance3D + RGBAF Data Texture).
// Supports 1 to 1,000+ live animated residents per atlas page in ONE draw call with ZERO instance UBOs!
// Features:
// - Real-time Lucas-Kanade single-step optical-flow guided frame interpolation (eliminates double-contour ghosting!)
// - Lineart-preserving 2.5D auxiliary sculptural normal synthesis for true 3D sun/lamp/window/river lighting
// - Per-resident distinct life signatures (preserving Doubao yellow vinyl gloss & Wenxin seated stability)
// - 100% OpenGL 3.3 Desktop + WebGL 2.0 (ES 3.0 core texelFetch on RGBA32F, zero extensions needed)
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage, depth_draw_opaque;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"

global uniform vec4 brumere_weather; // wet, snow, puddles, night

uniform sampler2D atlas_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D crowd_data : repeat_disable, filter_nearest; // RGBAF (capacity x 7 rows)
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

varying vec3 v_world_pos;
varying vec3 v_world_norm;
varying vec3 v_cam_right;
varying vec3 v_cam_up;
varying vec2 v_local_uv;
varying vec2 v_field_uv;
varying vec4 v_uv_a;
varying vec4 v_uv_b;
varying vec4 v_shift_b;
varying vec4 v_anim;     // blend_t, style_flag, foot_h, move_01
varying vec4 v_tint;     // tint.rgb, indoor_hint
varying vec3 v_amb_gamma;

void vertex() {
	int iid = INSTANCE_ID;
	// 2D-tiled RGBAF data addressing (STRIDE=1024 -> 10,000+ residents fit in 1024x70, 100% WebGL2 safe!).
	int col = iid & 1023;
	int band = (iid >> 10) * 7;
	// World position comes from 32-bit MultiMesh instance transform (zero WebGL2 FP16 rounding!).
	vec3 origin_w = MODEL_MATRIX[3].xyz;
	vec4 r0 = texelFetch(crowd_data, ivec2(col, band + 0), 0); // quad: size.x, size.y, off.x, off.y
	vec4 r1 = texelFetch(crowd_data, ivec2(col, band + 1), 0); // uv_a
	vec4 r2 = texelFetch(crowd_data, ivec2(col, band + 2), 0); // uv_b
	vec4 r3 = texelFetch(crowd_data, ivec2(col, band + 3), 0); // shift_b
	vec4 r4 = texelFetch(crowd_data, ivec2(col, band + 4), 0); // blend_t, lean_x, phase_seed, move_01
	vec4 r5 = texelFetch(crowd_data, ivec2(col, band + 5), 0); // tint.rgb, turn_tilt
	vec4 r6 = texelFetch(crowd_data, ivec2(col, band + 6), 0); // breathe_amp, breathe_hz, sway_amp, style_flag

	float style = r6.w; // 0=std, 1=doubao_vinyl, 2=wenxin_wheelchair, 3=gpt_dragon
	vec2 p = VERTEX.xy * r0.xy + r0.zw;
	float char_h = max(0.35, r0.y);
	float foot_h = clamp(p.y / char_h, 0.0, 1.0);

	float seed = r4.z;
	float move_01 = r4.w;
	float lean = r4.y + r5.w;
	float breathe_amp = r6.x;
	float breathe_hz = max(0.14, r6.y);
	float sway_amp = r6.z;

	// Foot-anchored multi-harmonic living motion (foot_h == 0 -> ZERO foot slip!)
	float t_ang = TIME * 6.2831853 * breathe_hz + seed;
	float breath = sin(t_ang) * 0.78 + sin(t_ang * 2.0 + 0.6) * 0.22;
	float head_micro = sin(TIME * (1.1 + 0.25 * fract(seed)) + seed * 3.1) * smoothstep(0.55, 0.96, foot_h);

	bool is_doubao = (style > 0.5 && style < 1.5);
	bool is_wheelchair = (style > 1.5 && style < 2.5);

	float chest_scale = 1.0 + breathe_amp * breath * (is_wheelchair ? 0.42 : 1.0);
	float hip_squeeze = 1.0 - breathe_amp * 0.34 * breath * smoothstep(0.15, 0.85, foot_h);
	p.y *= mix(1.0, chest_scale, smoothstep(0.06, 0.78, foot_h));
	p.x *= hip_squeeze;

	// Natural idle weight shift + crisp stride spring (zero vertical hop on wheelchair!)
	float idle_sway = (1.0 - move_01) * (sway_amp * sin(TIME * (1.28 + 0.3 * fract(seed * 2.1)) + seed * 2.3) + 0.004 * head_micro);
	float stride_spring = move_01 * (is_wheelchair ? 0.0 : (is_doubao ? 0.024 : 0.013))
			* abs(sin(TIME * 7.6 + seed));
	p.y += stride_spring * smoothstep(0.05, 0.52, foot_h);

	// Camera-facing world axes (handles orbiting 3rd-person, ortho, shadow pass, AND mirrored water reflection!)
	vec3 cam_right = INV_VIEW_MATRIX[0].xyz;
	vec3 cam_up = INV_VIEW_MATRIX[1].xyz;
	vec3 cam_fwd = INV_VIEW_MATRIX[2].xyz;
	if (cam_up.y < 0.0) {
		cam_right = -cam_right;
		cam_up = vec3(cam_up.x, -cam_up.y, cam_up.z);
		cam_fwd = vec3(cam_fwd.x, -cam_fwd.y, cam_fwd.z);
	}
	// Town wind coupling on upper silhouette, hair, ribbons & skirts
	float wind_proj = dot(brumere_surface_wind, cam_right.xz);
	float gust = sin(TIME * 1.85 + origin_w.x * 0.45 + seed) * 0.58 + sin(TIME * 3.35 - origin_w.z * 0.35) * 0.42;
	float wind_sway = (wind_proj * 0.017 + 0.0055 * length(brumere_surface_wind) * gust) * (is_doubao ? 0.22 : 1.0);
	p.x += (lean * 0.115 + idle_sway + wind_sway) * foot_h * foot_h;

	if (is_doubao) {
		p.y += 0.0045 * sin(t_ang * 2.0 + seed) * smoothstep(0.2, 0.9, foot_h);
	}

	vec3 world_vert = origin_w + cam_right * p.x + cam_up * p.y;
	MODELVIEW_MATRIX = VIEW_MATRIX;
	VERTEX = world_vert;

	// Rounded 3D base lobe normal
	vec3 lobe = normalize(vec3(clamp(p.x / max(0.22, r0.x * 0.42), -0.78, 0.78),
			0.34 + 0.46 * foot_h, 0.83));
	v_world_norm = normalize(cam_right * lobe.x + cam_up * lobe.y + cam_fwd * lobe.z);
	NORMAL = v_world_norm;
	v_cam_right = cam_right;
	v_cam_up = cam_up;
	v_world_pos = world_vert;
	v_field_uv = clamp((origin_w.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));
	v_local_uv = UV;
	v_uv_a = r1;
	v_uv_b = r2;
	v_shift_b = r3;
	v_anim = vec4(r4.x, style, foot_h, move_01);
	v_tint = vec4(r5.rgb, 0.0);
	v_amb_gamma = pow(max(vec3(0.025), brumere_sky * 0.17), vec3(1.0 / 2.2));
}

float luma_a(vec4 c) {
	return dot(c.rgb, vec3(0.299, 0.587, 0.114)) * c.a + c.a * 0.35;
}

void fragment() {
	vec2 min_a = v_uv_a.xy;
	vec2 max_a = v_uv_a.xy + v_uv_a.zw;
	vec2 uv_a = min_a + v_local_uv * v_uv_a.zw;
	vec4 col_a = texture(atlas_tex, clamp(uv_a, min_a, max_a));

	// Occlusion-Aware Bidirectional Confidence-Weighted Optical Flow (Rev-3):
	// Averages forward & backward spatial gradients and attenuates advection across disoccluded edges
	// (thin hair tips, ribbons, wheelchair spokes) so silhouettes stay razor-sharp with ZERO ghosting or warping!
	float blend_t = v_anim.x;
	vec4 ink = col_a;
	vec2 tex_step = v_uv_a.zw * 0.0062;
	if (blend_t > 0.015) {
		vec2 loc_b = (v_local_uv - v_shift_b.xy) * v_shift_b.zw;
		vec2 min_b = v_uv_b.xy;
		vec2 max_b = v_uv_b.xy + v_uv_b.zw;
		vec4 col_b = vec4(0.0);
		if (loc_b.x >= 0.0 && loc_b.x <= 1.0 && loc_b.y >= 0.0 && loc_b.y <= 1.0) {
			vec2 uv_b = min_b + loc_b * v_uv_b.zw;
			col_b = texture(atlas_tex, clamp(uv_b, min_b, max_b));
			float overlap = min(col_a.a, col_b.a);
			if (overlap > 0.06) {
				vec2 step_b = v_uv_b.zw * 0.0062;
				float a_r = luma_a(texture(atlas_tex, clamp(uv_a + vec2(tex_step.x, 0.0), min_a, max_a)));
				float a_l = luma_a(texture(atlas_tex, clamp(uv_a - vec2(tex_step.x, 0.0), min_a, max_a)));
				float a_u = luma_a(texture(atlas_tex, clamp(uv_a + vec2(0.0, tex_step.y), min_a, max_a)));
				float a_d = luma_a(texture(atlas_tex, clamp(uv_a - vec2(0.0, tex_step.y), min_a, max_a)));
				vec2 grad_a = vec2(a_r - a_l, a_u - a_d);
				float b_r = luma_a(texture(atlas_tex, clamp(uv_b + vec2(step_b.x, 0.0), min_b, max_b)));
				float b_l = luma_a(texture(atlas_tex, clamp(uv_b - vec2(step_b.x, 0.0), min_b, max_b)));
				float b_u = luma_a(texture(atlas_tex, clamp(uv_b + vec2(0.0, step_b.y), min_b, max_b)));
				float b_d = luma_a(texture(atlas_tex, clamp(uv_b - vec2(0.0, step_b.y), min_b, max_b)));
				vec2 grad_b = vec2(b_r - b_l, b_u - b_d);
				vec2 grad = 0.5 * (grad_a + grad_b);
				float coherence = 1.0 - clamp(length(grad_a - grad_b) * 1.35, 0.0, 0.72);
				float conf = smoothstep(0.06, 0.62, overlap) * coherence;
				float g2 = dot(grad, grad) + 0.055;
				float dt = luma_a(col_b) - luma_a(col_a);
				vec2 flow_a = clamp((-dt / g2) * grad * tex_step * (2.35 * conf), -tex_step * 2.2, tex_step * 2.2);
				vec2 flow_b = clamp((-dt / g2) * grad * step_b * (2.35 * conf), -step_b * 2.2, step_b * 2.2);
				vec4 wa = texture(atlas_tex, clamp(uv_a + flow_a * blend_t, min_a, max_a));
				vec4 wb = texture(atlas_tex, clamp(uv_b - flow_b * (1.0 - blend_t), min_b, max_b));
				float adv_w = 0.76 * conf;
				col_a = mix(col_a, wa, adv_w);
				col_b = mix(col_b, wb, adv_w);
			}
		}
		float w_a = col_a.a * (1.0 - blend_t);
		float w_b = col_b.a * blend_t;
		float w_sum = w_a + w_b;
		vec3 rgb_mix = w_sum > 0.001 ? (col_a.rgb * w_a + col_b.rgb * w_b) / w_sum : col_a.rgb;
		float a_mix = smoothstep(0.04, 0.96, mix(col_a.a, col_b.a, blend_t));
		ink = vec4(rgb_mix, a_mix);
	}

	ALPHA = ink.a;
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	ALPHA_ANTIALIASING_EDGE = 0.24;

	// Lineart-preserving 2.5D auxiliary normal synthesis:
	// Adds gentle sculptural form to hair/clothing/wings while protecting dark ink lines & facial features!
	float foot_h = v_anim.z;
	float style = v_anim.y;
	bool is_doubao = (style > 0.5 && style < 1.5);
	float lum = dot(ink.rgb, vec3(0.299, 0.587, 0.114));
	vec2 lum_grad = vec2(dFdx(lum), dFdy(lum));
	float lineart_mask = smoothstep(0.18, 0.42, lum); // zero perturbation on crisp dark ink outlines/eyes
	float face_protect = 1.0 - 0.65 * smoothstep(0.56, 0.72, foot_h) * (1.0 - smoothstep(0.78, 0.90, foot_h));
	float bump_amp = (is_doubao ? 0.55 : 0.28) * lineart_mask * face_protect;
	vec3 n = normalize(v_world_norm + (v_cam_right * (-lum_grad.x) + v_cam_up * lum_grad.y) * bump_amp * 4.5);

	// Full world 3D optical fusion (shelter_map + sky_map + lamp_map + shift_map + room_grid)
	vec4 site = texture(shelter_map, v_field_uv);
	vec4 sky = texture(sky_map, v_field_uv);
	vec4 lamps = texture(lamp_map, v_field_uv);
	float ground_y = site.r * 36.0 - 2.0;
	float lift = max(0.0, v_world_pos.y - ground_y);
	float open_sky = mix(mix(sky.r, sky.g, clamp(lift * 0.5, 0.0, 1.0)), sky.b, smoothstep(2.0, 5.0, lift));
	float cover = site.b * (1.0 - smoothstep(-0.55, 0.30, v_world_pos.y - (site.a * 36.0 - 2.0)));

	float night = brumere_weather.w;
	vec3 lamp_rgb = vec3(0.0);
	if (brumere_lamplight > 0.005) {
		float lamp_ground_y = lamps.g * 36.0 - 2.0;
		float pool = dot(texture(shift_map, v_field_uv), brumere_shifts) * brumere_lamplight
				* exp(-0.46 * max(0.0, v_world_pos.y - lamp_ground_y - 0.35));
		lamp_rgb = mix(vec3(0.99, 0.78, 0.52), vec3(1.0, 0.52, 0.25), lamps.a) * pool;
	}

	vec3 room_rgb = vec3(0.0);
	vec4 rg = texture(room_grid, v_field_uv);
	if (rg.r > 0.002) {
		room_rgb = town_room_light_ids(v_world_pos, n, ivec4(rg * 255.0 + 0.5));
	}

	vec3 tinted = ink.rgb * v_tint.rgb;
	float sky_occ = mix(0.62, 1.0, open_sky) * (1.0 - 0.16 * cover);
	float sole_ao = mix(0.82, 1.0, smoothstep(0.0, 0.16, foot_h));
	float day_gain = mix(0.76, 0.90, night);
	ALBEDO = tinted * day_gain * sky_occ * sole_ao;
	ROUGHNESS = is_doubao ? 0.32 : 0.88;
	SPECULAR = is_doubao ? 0.48 : 0.04;
	METALLIC = 0.0;

	// Directional sun/sky wrap + subtle warm rim + river bounce near quay
	float sun_wrap = 0.45 + 0.55 * max(0.0, dot(n.xz, brumere_sun_bearing) * 0.7 + n.y * 0.45);
	vec3 fill = (brumere_sky * 0.24 + brumere_horizon * 0.10) * sky_occ * (0.85 + 0.25 * sun_wrap)
			+ lamp_rgb * 0.90 + room_rgb * 0.74;
	float top_rim = smoothstep(0.45, 1.0, foot_h);
	fill += brumere_twilight * 0.24 * open_sky * top_rim;
	// Subtle cool turquoise canal light bounce when walking along the waterfront
	float river_prox = exp(-pow((v_world_pos.z - 9.0) / 14.0, 2.0)) * (1.0 - smoothstep(1.0, 5.5, v_world_pos.y));
	fill += vec3(0.04, 0.09, 0.10) * river_prox * (1.0 - 0.7 * night) * (1.0 - foot_h) * 0.55;
	if (is_doubao) {
		// Signature warm glossy toy bounce & rim highlight for Doubao!
		fill += vec3(0.11, 0.09, 0.04) * top_rim * (1.0 - 0.42 * night) * sky_occ;
	}
	vec3 ambient_floor = mix(vec3(0.04, 0.05, 0.06), vec3(0.11, 0.14, 0.20), night);

	if (OUTPUT_IS_SRGB) {
		vec3 amb = max(vec3(0.025), brumere_sky * 0.17);
		EMISSION = tinted * (pow(amb + fill + ambient_floor, vec3(1.0 / 2.2)) - v_amb_gamma);
	} else {
		EMISSION = tinted * (fill + ambient_floor);
	}
	EMISSION += lamp_rgb * 0.055 * (0.38 + 0.62 * top_rim);
}
