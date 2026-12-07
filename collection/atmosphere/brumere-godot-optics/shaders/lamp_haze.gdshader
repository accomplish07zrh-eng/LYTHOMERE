shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;
// 路灯光晕（原版 atmosphere.js lamps Points additive）——
// 每实例 transform 平移 = 街灯灯头（layout.landmarks.streetLamps 前 3 列），
// INSTANCE_CUSTOM = (level=reach 归一, warmth, 0, 0)。
// 原作 mistDisc 贴图采样改为程序化圆盘衰减。

global uniform vec4 brumere_shifts;
uniform float amount = 0.0;         // 管理器： (0.015 + 0.29*night) * (0.67 + humidity*0.81)
uniform float world_scale = 0.9;    // 光晕世界半径（原作像素口径的世界化）

varying vec4 tint;
varying vec2 v_uv;

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	float level = seed.x;
	float warmth = seed.y;
	vec3 hue = mix(vec3(0.94, 0.78, 0.54), vec3(1.0, 0.49, 0.18), warmth);
	float circuit = clamp(brumere_shifts.x, 0.2, 1.0);
	tint = vec4(hue, clamp(amount * level * circuit, 0.0, 1.0));
	v_uv = UV;
	vec3 q = MODEL_MATRIX[3].xyz;
	mat4 mv = VIEW_MATRIX;
	mv[3] = VIEW_MATRIX * vec4(q, 1.0);
	MODELVIEW_MATRIX = mv;
	VERTEX *= (0.57 + 0.45 * level) * world_scale * 2.0;
}

void fragment() {
	float d = length(v_uv - 0.5) * 2.0;
	float a = exp(-3.2 * d * d) * pow(max(1.0 - smoothstep(0.75, 1.0, d), 0.0), 2.0);
	ALBEDO = tint.rgb;
	ALPHA = tint.a * a;
}
