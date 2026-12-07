// Pure-CPU & Integrated-GPU Fast Unshaded Greenhouse Glass Shader (Rev-3).
shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;

#include "res://assets/world/shaders/reflected_sky.gdshaderinc"

varying vec3 v_col;
varying float v_alpha;

void vertex() {
	vec3 place = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	vec3 eye = normalize(CAMERA_POSITION_WORLD - place);
	float ndv = clamp(abs(dot(wn, eye)), 0.0, 1.0);
	float fresnel = pow(1.0 - ndv, 3.0);
	vec3 tint = COLOR.rgb;
	v_col = tint * 0.72 + (brumere_sky * 0.42 + brumere_horizon * 0.25) * (0.35 + 0.65 * fresnel);
	v_alpha = COLOR.a < 0.99 ? COLOR.a : mix(0.28, 0.52, fresnel);
}

void fragment() {
	ALBEDO = v_col;
	ALPHA = v_alpha;
}
