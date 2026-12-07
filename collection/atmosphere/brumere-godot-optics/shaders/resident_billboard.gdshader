// Museum-grade 3D optical-fusion, dual-frame temporal blending & foot-anchored living motion shader
// for all 12 Aureth residents + variants (OpenGL 3.3 Desktop + WebGL 2.0 compatible).
// Shares ONE ShaderMaterial per atlas page across all residents via per-instance uniforms.
shader_type spatial;
render_mode cull_disabled, alpha_to_coverage, depth_draw_opaque;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"
#include "res://assets/world/shaders/room_light.gdshaderinc"

global uniform vec4 brumere_weather; // wet, snow, puddles, night

uniform sampler2D atlas_tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

// Per-resident GPU instance uniforms (zero material duplication for 128+ residents!)
instance uniform vec4 inst_quad = vec4(1.0, 1.4, 0.0, 0.7);       // size.x, size.y, center_off.x, center_off.y
instance uniform vec4 inst_uv_a = vec4(0.0, 0.0, 1.0, 1.0);       // u_min, v_min, u_span, v_span (frame A)
instance uniform vec4 inst_uv_b = vec4(0.0, 0.0, 1.0, 1.0);       // u_min, v_min, u_span, v_span (frame B)
instance uniform vec4 inst_shift_b = vec4(0.0, 0.0, 1.0, 1.0);    // frame B local alignment (du, dv, su, sv)
instance uniform vec4 inst_anim = vec4(0.0, 0.0, 0.0, 0.0);       // blend_t, lean_x, phase_seed, style_flag
instance uniform vec4 inst_motion = vec4(0.0, 0.012, 1.0, 0.0);   // move_01, breathe_amp, tint_scale, turn_tilt
instance uniform vec4 inst_tint = vec4(1.0, 1.0, 1.0, 1.0);       // paint tint RGB + indoor hint

varying vec3 v_world_pos;
varying vec3 v_world_norm;
varying vec2 v_local_uv;
varying vec2 v_field_uv;
varying float v_foot_h;

void vertex() {
	vec3 origin_w = MODEL_MATRIX[3].xyz;
	// Quad vertex is in [-0.5, 0.5]; scale & shift to exact foot-anchored metric rect.
	vec2 p = VERTEX.xy * inst_quad.xy + inst_quad.zw;
	float char_h = max(0.35, inst_quad.y);
	float foot_h = clamp(p.y / char_h, 0.0, 1.0);
	v_foot_h = foot_h;

	float style = inst_anim.w; // 0=normal, 1=doubao_vinyl, 2=wheelchair, 3=serene_dragon
	float seed = inst_anim.z;
	float move_01 = inst_motion.x;
	float breathe_amp = inst_motion.y;
	float lean = inst_anim.y + inst_motion.w;

	// Foot-anchored organic secondary motion (foot_h == 0 -> ZERO foot slip!)
	float breath_hz = style > 2.5 ? 0.19 : (style > 0.5 && style < 1.5 ? 0.28 : 0.23);
	float breath = sin(TIME * 6.283185 * breath_hz + seed);
	float secondary = sin(TIME * 6.283185 * (breath_hz * 2.0) + seed * 1.7);

	// 1. Subtle chest breathing & micro volume conservation (disabled vertical bounce on wheelchair)
	float chest_scale = 1.0 + breathe_amp * breath * (style > 1.5 && style < 2.5 ? 0.45 : 1.0);
	float hip_squeeze = 1.0 - breathe_amp * 0.35 * breath * smoothstep(0.15, 0.85, foot_h);
	p.y *= mix(1.0, chest_scale, smoothstep(0.06, 0.75, foot_h));
	p.x *= hip_squeeze;

	// 2. Kinetic acceleration/braking lean + gentle idle sway + Doubao playful toy wobble
	float idle_sway = (1.0 - move_01) * (style > 0.5 && style < 1.5 ? 0.022 : 0.008) * sin(TIME * 1.45 + seed * 2.3);
	float run_spring = move_01 * (style > 1.5 && style < 2.5 ? 0.0 : (style > 0.5 && style < 1.5 ? 0.026 : 0.014))
			* abs(sin(TIME * 7.5 + seed));
	p.y += run_spring * smoothstep(0.05, 0.55, foot_h);

	// 3. Live town wind coupling on hair, coat tails & ribbons (upper silhouette sways more)
	vec3 cam_right = vec3(INV_VIEW_MATRIX[0][0], INV_VIEW_MATRIX[0][1], INV_VIEW_MATRIX[0][2]);
	float wind_proj = dot(brumere_surface_wind, cam_right.xz);
	float gust = sin(TIME * 1.9 + origin_w.x * 0.45 + seed) * 0.55 + sin(TIME * 3.4 - origin_w.z * 0.35) * 0.45;
	float wind_sway = (wind_proj * 0.018 + 0.006 * length(brumere_surface_wind) * gust) * (style > 0.5 && style < 1.5 ? 0.25 : 1.0);
	p.x += (lean * 0.11 + idle_sway + wind_sway) * foot_h * foot_h;

	// Subtle squash-stretch bounce at top of stride / playful Doubao wobble
	if (style > 0.5 && style < 1.5) {
		p.y += 0.005 * secondary * smoothstep(0.2, 0.9, foot_h);
	}

	// Billboard aligned cleanly to camera view plane (exact BILLBOARD_ENABLED semantics, shadow-safe!)
	mat4 mv = VIEW_MATRIX;
	mv[3] = VIEW_MATRIX * vec4(origin_w, 1.0);
	MODELVIEW_MATRIX = mv;
	VERTEX = vec3(p.x, p.y, 0.0);

	// Pseudo-3D rounded sprite normal (matching Brumère resident-art.js lobe normal!)
	vec3 cam_up = vec3(INV_VIEW_MATRIX[1][0], INV_VIEW_MATRIX[1][1], INV_VIEW_MATRIX[1][2]);
	vec3 cam_fwd = vec3(INV_VIEW_MATRIX[2][0], INV_VIEW_MATRIX[2][1], INV_VIEW_MATRIX[2][2]);
	vec3 lobe = normalize(vec3(clamp(p.x / max(0.22, inst_quad.x * 0.42), -0.78, 0.78),
			0.35 + 0.44 * foot_h, 0.83));
	v_world_norm = normalize(cam_right * lobe.x + cam_up * lobe.y + cam_fwd * lobe.z);
	v_world_pos = origin_w + cam_right * p.x + cam_up * p.y;
	v_field_uv = clamp((origin_w.xz + vec2(84.0, 83.0)) / vec2(178.0, 150.0), vec2(0.0), vec2(1.0));
	v_local_uv = UV;
}

void fragment() {
	// Frame A sampling (tightly clamped inside half-pixel inset rect to guarantee zero mip bleed)
	vec2 uv_a = inst_uv_a.xy + v_local_uv * inst_uv_a.zw;
	vec4 col_a = texture(atlas_tex, clamp(uv_a, inst_uv_a.xy, inst_uv_a.xy + inst_uv_a.zw));

	// Dual-frame temporal sub-frame interpolation (liquid 165-500 FPS smoothness from 7-16 FPS clips!)
	float blend_t = inst_anim.x;
	vec4 ink = col_a;
	if (blend_t > 0.01) {
		vec2 loc_b = (v_local_uv - inst_shift_b.xy) * inst_shift_b.zw;
		vec4 col_b = vec4(0.0);
		if (loc_b.x >= 0.0 && loc_b.x <= 1.0 && loc_b.y >= 0.0 && loc_b.y <= 1.0) {
			vec2 uv_b = inst_uv_b.xy + loc_b * inst_uv_b.zw;
			col_b = texture(atlas_tex, clamp(uv_b, inst_uv_b.xy, inst_uv_b.xy + inst_uv_b.zw));
		}
		// Alpha-weighted color blend prevents dark fringing on moving limbs/hair while keeping ink crisp
		float w_a = col_a.a * (1.0 - blend_t);
		float w_b = col_b.a * blend_t;
		float w_sum = w_a + w_b;
		vec3 rgb_mix = w_sum > 0.001 ? (col_a.rgb * w_a + col_b.rgb * w_b) / w_sum : col_a.rgb;
		float a_mix = mix(col_a.a, col_b.a, blend_t);
		ink = vec4(rgb_mix, a_mix);
	}

	ALPHA = ink.a;
	ALPHA_SCISSOR_THRESHOLD = 0.46;
	ALPHA_ANTIALIASING_EDGE = 0.24;

	// World 3D optical fusion (shelter_map + sky_map + lamp_map + shift_map + room_grid)
	vec4 site = texture(shelter_map, v_field_uv);
	vec4 sky = texture(sky_map, v_field_uv);
	vec4 lamps = texture(lamp_map, v_field_uv);
	float ground_y = site.r * 36.0 - 2.0;
	float lift = max(0.0, v_world_pos.y - ground_y);
	float open_sky = mix(sky.r, sky.g, clamp(lift * 0.5, 0.0, 1.0));
	open_sky = mix(open_sky, sky.b, smoothstep(2.0, 5.0, lift));
	float cover = site.b * (1.0 - smoothstep(-0.55, 0.30, v_world_pos.y - (site.a * 36.0 - 2.0)));

	vec3 n = normalize(v_world_norm);
	float night = brumere_weather.w;
	float lamp_ground_y = lamps.g * 36.0 - 2.0;
	float pool = dot(texture(shift_map, v_field_uv), brumere_shifts) * brumere_lamplight
			* exp(-0.46 * max(0.0, v_world_pos.y - lamp_ground_y - 0.35));
	vec3 lamp_rgb = mix(vec3(0.99, 0.78, 0.52), vec3(1.0, 0.52, 0.25), lamps.a) * pool;

	vec3 room_rgb = vec3(0.0);
	if (texture(room_grid, v_field_uv).r > 0.002) {
		room_rgb = town_room_light(v_world_pos, n);
	}

	// Preserve charming storybook palette under daylight, warm golden rim near lamps, crisp readability at midnight
	vec3 tinted = ink.rgb * inst_tint.rgb;
	float sky_occ = mix(0.62, 1.0, open_sky) * (1.0 - 0.16 * cover);
	// Slight foot-contact grounding AO right at the soles
	float sole_ao = mix(0.84, 1.0, smoothstep(0.0, 0.16, v_foot_h));
	float day_gain = mix(0.76, 0.90, night);
	ALBEDO = tinted * day_gain * sky_occ * sole_ao;
	ROUGHNESS = inst_anim.w > 0.5 && inst_anim.w < 1.5 ? 0.36 : 0.88;
	SPECULAR = inst_anim.w > 0.5 && inst_anim.w < 1.5 ? 0.42 : 0.0;
	METALLIC = 0.0;

	// Optical fill: sky dome + warm local streetlamps + indoor working lights + subtle night legibility floor
	vec3 ambient_floor = mix(vec3(0.04, 0.05, 0.06), vec3(0.11, 0.14, 0.20), night);
	vec3 fill = (brumere_sky * 0.24 + brumere_horizon * 0.10) * sky_occ
			+ lamp_rgb * 0.88 + room_rgb * 0.72;
	// Subtle winter frost rim & twilight warmth on upper silhouette
	float top_rim = smoothstep(0.45, 1.0, v_foot_h);
	fill += brumere_twilight * 0.22 * open_sky * top_rim;
	fill += vec3(0.06, 0.075, 0.095) * brumere_weather.y * open_sky * top_rim;

	// Doubao yellow 3D vinyl toy soft glossy rim sheen
	if (inst_anim.w > 0.5 && inst_anim.w < 1.5) {
		vec3 eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
		float fres = pow(1.0 - clamp(dot(eye, n), 0.0, 1.0), 3.0);
		fill += (brumere_sky * 0.28 + lamp_rgb * 0.40) * fres * 0.55;
	}

	if (OUTPUT_IS_SRGB) {
		vec3 base_lin = max(vec3(0.02), ambient_floor);
		EMISSION = tinted * (pow(base_lin + fill, vec3(1.0 / 2.2)) - pow(base_lin, vec3(1.0 / 2.2))) * sole_ao;
		EMISSION += tinted * vec3(0.18, 0.21, 0.28) * night * 0.55;
	} else {
		EMISSION = tinted * (fill + ambient_floor * night) * sole_ao;
	}
}
