// Pure-CPU & Integrated-GPU Full-Fidelity Instanced Resident Crowd Shader (Rev-3).
// - 2D-tiled RGBAF crowd_data (STRIDE=1024 -> 10,000+ residents cleanly within 1024x70, WebGL2 safe!).
// - Unshaded + WorldLightCache (1 world fetch instead of 5) + crisp alpha-scissor (zero MSAA alpha_to_coverage stall).
// - Preserves ALL 13 resident silhouettes, foot-anchored breathing, wind coupling, Doubao gloss & Wenxin wheelchair stability!
shader_type spatial;
render_mode unshaded, cull_disabled;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"

global uniform vec4 brumere_weather; // wet, snow, puddles, night
global uniform vec4 brumere_key_dir; // xyz = sun/moon dir, w = shadow_opacity

uniform sampler2D atlas_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D crowd_data : repeat_disable, filter_nearest; // RGBAF 2D-tiled (STRIDE=1024 x 7*bands)
uniform sampler2D world_light_cache : repeat_disable, filter_linear, hint_default_white;
uniform float mist_amount = 0.2;

varying vec2 v_local_uv;
varying vec2 v_field_uv;
varying vec4 v_uv_a;
varying vec4 v_uv_b;
varying vec4 v_shift_b;
varying vec4 v_anim;     // blend_t, style_flag, foot_h, move_01
varying vec3 v_tint;
varying vec3 v_amb;
varying vec3 v_direct;
varying vec3 v_lamp;
varying vec3 v_fog_col;
varying float v_fog_t;

void vertex() {
	int iid = INSTANCE_ID;
	int col = iid & 1023;
	int band = (iid >> 10) * 7;
	vec3 origin_w = MODEL_MATRIX[3].xyz;
	vec4 r0 = texelFetch(crowd_data, ivec2(col, band + 0), 0); // quad: size.x, size.y, off.x, off.y
	vec4 r1 = texelFetch(crowd_data, ivec2(col, band + 1), 0); // uv_a
	vec4 r2 = texelFetch(crowd_data, ivec2(col, band + 2), 0); // uv_b
	vec4 r3 = texelFetch(crowd_data, ivec2(col, band + 3), 0); // shift_b
	vec4 r4 = texelFetch(crowd_data, ivec2(col, band + 4), 0); // blend_t, lean_x, phase_seed, move_01
	vec4 r5 = texelFetch(crowd_data, ivec2(col, band + 5), 0); // tint.rgb, turn_tilt
	vec4 r6 = texelFetch(crowd_data, ivec2(col, band + 6), 0); // breathe_amp, breathe_hz, sway_amp, style_flag

	float style = r6.w;
	vec2 p = VERTEX.xy * r0.xy + r0.zw;
	float char_h = max(0.35, r0.y);
	float foot_h = clamp(p.y / char_h, 0.0, 1.0);

	float seed = r4.z;
	float move_01 = r4.w;
	float lean = r4.y + r5.w;
	float breathe_amp = r6.x;
	float breathe_hz = max(0.14, r6.y);
	float sway_amp = r6.z;

	float t_ang = TIME * 6.2831853 * breathe_hz + seed;
	float breath = sin(t_ang) * 0.78 + sin(t_ang * 2.0 + 0.6) * 0.22;
	float head_micro = sin(TIME * (1.1 + 0.25 * fract(seed)) + seed * 3.1) * smoothstep(0.55, 0.96, foot_h);

	bool is_doubao = (style > 0.5 && style < 1.5);
	bool is_wheelchair = (style > 1.5 && style < 2.5);

	float chest_scale = 1.0 + breathe_amp * breath * (is_wheelchair ? 0.42 : 1.0);
	float hip_squeeze = 1.0 - breathe_amp * 0.34 * breath * smoothstep(0.15, 0.85, foot_h);
	p.y *= mix(1.0, chest_scale, smoothstep(0.06, 0.78, foot_h));
	p.x *= hip_squeeze;

	float idle_sway = (1.0 - move_01) * (sway_amp * sin(TIME * (1.28 + 0.3 * fract(seed * 2.1)) + seed * 2.3) + 0.004 * head_micro);
	float stride_spring = move_01 * (is_wheelchair ? 0.0 : (is_doubao ? 0.024 : 0.013))
			* abs(sin(TIME * 7.6 + seed));
	p.y += stride_spring * smoothstep(0.05, 0.52, foot_h);

	vec3 cam_right = INV_VIEW_MATRIX[0].xyz;
	vec3 cam_up = INV_VIEW_MATRIX[1].xyz;
	if (cam_up.y < 0.0) {
		cam_right = -cam_right;
		cam_up = vec3(cam_up.x, -cam_up.y, cam_up.z);
	}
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

	v_field_uv = clamp((origin_w.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));
	v_local_uv = UV;
	v_uv_a = r1;
	v_uv_b = r2;
	v_shift_b = r3;
	v_anim = vec4(r4.x, style, foot_h, move_01);
	v_tint = r5.rgb;

	float night = brumere_weather.w;
	float sole_ao = mix(0.84, 1.0, smoothstep(0.0, 0.16, foot_h));
	float top_rim = smoothstep(0.45, 1.0, foot_h);
	v_direct = brumere_key_light * (mix(0.44, 0.13, night) * sole_ao);
	v_amb = (max(vec3(0.06), brumere_sky * mix(0.58, 0.24, night)) + brumere_twilight * (0.45 * top_rim)) * sole_ao;
	if (is_doubao) {
		v_amb += vec3(0.14, 0.11, 0.05) * top_rim * (1.0 - 0.4 * night);
	}
	v_lamp = vec3(1.0, 0.78, 0.48) * (0.92 * (0.45 + 0.55 * top_rim));

	float rim = length((origin_w.xz - vec2(3.0, -5.0)) / vec2(90.0, 74.0));
	v_fog_t = clamp(max(smoothstep(0.90, 1.72, rim) * 0.85, (1.0 - smoothstep(0.4, 8.5, origin_w.y)) * clamp((mist_amount - 0.22) * 0.50, 0.0, 0.30)), 0.0, 0.90);
	vec3 day_fog = clamp(brumere_horizon * 0.92 + brumere_sky * 0.36 + vec3(0.06, 0.08, 0.10), vec3(0.0), vec3(1.18));
	vec3 night_fog = brumere_sky * 0.30 + vec3(0.02, 0.03, 0.05);
	v_fog_col = mix(day_fog, night_fog, night);
}

void fragment() {
	vec2 min_a = v_uv_a.xy;
	vec2 max_a = v_uv_a.xy + v_uv_a.zw;
	vec2 uv_a = min_a + v_local_uv * v_uv_a.zw;
	vec4 col_a = texture(atlas_tex, clamp(uv_a, min_a, max_a));

	float blend_t = v_anim.x;
	vec4 ink = col_a;
	if (blend_t > 0.04) {
		vec2 loc_b = (v_local_uv - v_shift_b.xy) * v_shift_b.zw;
		vec4 col_b = vec4(0.0);
		if (loc_b.x >= 0.0 && loc_b.x <= 1.0 && loc_b.y >= 0.0 && loc_b.y <= 1.0) {
			vec2 min_b = v_uv_b.xy;
			vec2 max_b = v_uv_b.xy + v_uv_b.zw;
			col_b = texture(atlas_tex, clamp(min_b + loc_b * v_uv_b.zw, min_b, max_b));
		}
		float w_a = col_a.a * (1.0 - blend_t);
		float w_b = col_b.a * blend_t;
		float w_sum = w_a + w_b;
		vec3 rgb_mix = w_sum > 0.001 ? (col_a.rgb * w_a + col_b.rgb * w_b) / w_sum : col_a.rgb;
		ink = vec4(rgb_mix, mix(col_a.a, col_b.a, blend_t));
	}
	if (ink.a < 0.45) {
		discard;
	}
	vec4 lc = texture(world_light_cache, v_field_uv);
	vec3 lit = v_amb * (0.66 + 0.34 * lc.b) + v_direct * (0.45 + 0.55 * lc.r) + v_lamp * lc.g;
	ALBEDO = mix(ink.rgb * v_tint * lit, v_fog_col, v_fog_t);
}
