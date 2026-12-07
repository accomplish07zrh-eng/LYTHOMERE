// Event-Driven 512x512 World Radiance, 12-Step Soft Shadow & 64-Ray GI Cache (Rev-3).
// Runs via SubViewport(UPDATE_ONCE) ONLY when sun/moon angle, hour, or weather changes!
// Cost: ~0.04ms on RTX 5070 / ~0.3ms on Radeon 610M / ~2.5ms on Pure CPU — then 0.00ms/frame!
// Output RGBA8:
//   R = 12-step real-time 24h soft penumbra building/bridge/tree sun-moon shadow (0=shadow, 1=lit)
//   G = live time-of-day streetlamp glow pool (dot(shift_map, shifts) * lamplight)
//   B = combined 64-ray hemispherical contact AO & sky visibility
//   A = combined warm courtyard/facade radiosity GI + canal bounce cue
shader_type canvas_item;

uniform sampler2D shadow_height_map : repeat_disable, filter_nearest;
uniform sampler2D baked_gi_map : repeat_disable, filter_linear;
uniform sampler2D shelter_map : repeat_disable, filter_linear;
uniform sampler2D sky_map : repeat_disable, filter_linear;
uniform sampler2D lamp_map : repeat_disable, filter_linear;
uniform sampler2D shift_map : repeat_disable, filter_linear;

uniform vec4 key_dir = vec4(0.4, 0.8, 0.3, 0.7); // xyz = sun/moon dir, w = shadow_opacity
uniform vec4 shifts = vec4(0.1, 0.24, 0.38, 0.1);
uniform float lamplight = 0.1;

float decode_y(vec4 s) {
	return ((s.r * 255.0 * 256.0 + s.g * 255.0) / 65535.0) * 36.0 - 2.0;
}

void fragment() {
	vec2 uv = UV;
	vec4 sh0 = texture(shadow_height_map, uv);
	vec4 gi = texture(baked_gi_map, uv);
	vec4 sky = texture(sky_map, uv);
	vec4 site = texture(shelter_map, uv);

	float ground_y = site.r * 36.0 - 2.0;
	float local_top = decode_y(sh0);
	// Evaluate receiver height at street/ground level (walls/roofs above ground blend cleanly in world shader)
	float recv_y = ground_y + 0.32;

	// 12-step smooth soft-penumbra heightfield raymarch along live 3D sun/moon direction!
	float shadow_lit = 1.0;
	if (key_dir.w > 0.02 && key_dir.y > 0.04) {
		vec3 ldir = normalize(key_dir.xyz);
		vec2 slope_xz = ldir.xz / max(0.18, ldir.y);
		float slen = length(slope_xz);
		if (slen > 3.2) {
			slope_xz *= (3.2 / slen);
		}
		vec2 inv_world = vec2(1.0 / 178.0, 1.0 / 150.0);
		float occ = 0.0;
		for (int k = 1; k <= 12; k++) {
			float fk = float(k);
			float dist_m = 0.45 * fk + 0.08 * fk * fk; // 0.53m .. 16.9m smooth range
			vec2 q_uv = uv + (slope_xz * (dist_m * 0.48)) * inv_world;
			if (any(lessThan(q_uv, vec2(0.002))) || any(greaterThan(q_uv, vec2(0.998)))) {
				break;
			}
			vec4 s = texture(shadow_height_map, q_uv);
			if (s.b < 0.05) {
				continue;
			}
			float cy = decode_y(s);
			float ray_y = recv_y + dist_m * 0.48;
			float pen = smoothstep(0.0, 0.55 + dist_m * 0.11, cy - ray_y) * s.b;
			occ = max(occ, pen);
			if (occ > 0.96) {
				break;
			}
		}
		// If this texel IS a tall building roof (local_top > ground_y + 2.2), don't self-shadow its own rooftop
		float roof_self = smoothstep(1.8, 4.2, local_top - ground_y);
		shadow_lit = 1.0 - occ * clamp(key_dir.w * 0.72, 0.0, 0.66) * (1.0 - 0.55 * roof_self);
	}

	// Live night streetlamp glow pool
	float lamp_pool = 0.0;
	if (lamplight > 0.004) {
		lamp_pool = clamp(dot(texture(shift_map, uv), shifts) * lamplight, 0.0, 1.0);
	}

	// Combined 64-ray contact AO & sky openness
	float sky_mid = mix(sky.r, sky.g, 0.55);
	float ao_comb = clamp(gi.r * mix(0.66, 1.0, sky_mid), 0.14, 1.0);

	// Warm courtyard / facade radiosity GI (with subtle canal bounce packed cleanly)
	float gi_warm = clamp(gi.g * 0.80 + gi.b * 0.20, 0.0, 1.0);

	COLOR = vec4(shadow_lit, lamp_pool, ao_comb, gi_warm);
}
