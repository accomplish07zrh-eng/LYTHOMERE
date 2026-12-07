shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;
// 烟囱蒸汽（原版 atmosphere.js chimneyVapour）—— 原作 CPU 逐帧改写 position/alpha/size
// attribute；本移植全 GPU 化：life/fract/lift/drift/curl 全部在 shader 内由 TIME 推导，
// CPU 每帧零属性上传（性能红线直接消除）。
// 每实例 transform 平移 = 烟囱出口（layout.landmarks.chimneyOutlets），
// INSTANCE_CUSTOM = (phase, angle, id, speed)。

uniform float intensity = 1.0;      // 环境湿度包络已在管理器并入
uniform float humidity = 0.5;       // climate.humidity
uniform vec2 wind_vector = vec2(0.0);
uniform vec3 tone = vec3(0.82, 0.86, 0.90); // 管理器：fog→skyLight lerp 0.39 × 亮度
uniform float world_scale = 1.15;

varying vec4 tint;
varying vec2 v_uv;
varying float v_curl;

void vertex() {
	vec4 seed = INSTANCE_CUSTOM;
	float time = TIME;
	float phase = seed.x;
	float angle = seed.y;
	float id = seed.z;
	float speed = seed.w;
	// 同一烟囱共用发射周期（id 相位锁相），原版口径
	float life = fract(phase + id * 0.317 + time * (0.101 + 0.019 * sin(id)));
	float lift = life * (2.38 + 0.25 * sin(id * 2.3));
	float drift = life * life;
	v_curl = sin(time * 0.58 - life * 4.9 + id) * life;
	vec3 q = MODEL_MATRIX[3].xyz;
	q.x += drift * wind_vector.x * 1.29 + 0.13 * v_curl + 0.039 * life * sin(angle);
	q.y += lift;
	q.z += drift * wind_vector.y * 1.17 - 0.11 * v_curl;
	float firing = 0.77 + 0.2 * sin(time * 0.079 + id * 2.11) + 0.06 * sin(time * 0.29 + id);
	float alpha = min(1.0, life * 19.0) * pow(1.0 - life, 1.28) * (0.109 + 0.043 * humidity) * firing * intensity;
	float size = 0.18 + life * (0.69 + 0.18 * speed);
	tint = vec4(tone, alpha);
	v_uv = UV;
	mat4 mv = VIEW_MATRIX;
	mv[3] = VIEW_MATRIX * vec4(q, 1.0);
	MODELVIEW_MATRIX = mv;
	VERTEX *= size * world_scale;
}

void fragment() {
	vec2 p = v_uv - 0.5;
	// 原版 mistDisc 贴图采样的程序化替代：涡流扰动 + 丝缕明暗
	vec2 eddy = vec2(sin(p.y * 8.0 + v_curl + TIME * 0.31), cos(p.x * 10.0 - v_curl - TIME * 0.19));
	float core = 1.0 - smoothstep(0.12, 0.5, length(p + 0.056 * eddy));
	float thread = 0.80 + 0.20 * sin(8.2 * p.x + 4.6 * p.y + v_curl + eddy.x * 1.7);
	ALBEDO = tint.rgb;
	ALPHA = tint.a * core * thread;
}
