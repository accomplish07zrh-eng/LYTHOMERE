// Dry air uses hardware compositing without a scene-colour resolve.
shader_type spatial;
render_mode unshaded, blend_mix, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled;

#include "res://assets/world/shaders/valley_mist_core.gdshaderinc"

void fragment() {
	float depth = texture(depth_texture, SCREEN_UV).r;
	bool ortho = PROJECTION_MATRIX[3][3] > 0.5;
	if (depth <= 0.00001) {
		if (!boundary_enabled) {
			discard;
		}
		vec3 view_far = view_from_depth(SCREEN_UV, 0.5, INV_PROJECTION_MATRIX);
		vec3 world_far = (INV_VIEW_MATRIX * vec4(view_far, 1.0)).xyz;
		vec3 ray = ortho ? -INV_VIEW_MATRIX[2].xyz : normalize(world_far - CAMERA_POSITION_WORLD);
		vec3 sky_cloud = sky_bank(ray, world_far);
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(sky_cloud) : sky_cloud;
		ALPHA = 1.0;
	} else {
		float jitter = ign(FRAGCOORD.xy);
		vec3 view_position = view_from_depth(SCREEN_UV, depth, INV_PROJECTION_MATRIX);
		vec3 surface = (INV_VIEW_MATRIX * vec4(view_position, 1.0)).xyz;
		vec3 toward_eye = ortho ? INV_VIEW_MATRIX[2].xyz : normalize(CAMERA_POSITION_WORLD - surface);
		float span = 2.0 / abs(PROJECTION_MATRIX[1][1]);
		vec4 optics = aerial_column(view_position, span, ortho, surface, toward_eye);
		float rim = length((surface.xz - vec2(3.0, -5.0)) / vec2(90.0, 74.0));
		if (boundary_enabled && rim > 0.66 && toward_eye.y > 0.05) {
			vec2 slope = toward_eye.xz / toward_eye.y;
			vec2 foot = surface.xz - slope * surface.y;
			float floor_height = mix(3.0, 13.0, 1.0 - smoothstep(-89.0, -36.0, foot.y));
			float height = mix(surface.y, floor_height, smoothstep(1.25, 1.7, rim));
			float framed_height = ortho ? span : span * max(1.0, -view_position.z);
			optics = valleyAir(optics, foot, height, rim, slope, framed_height);
		}
		optics = lowValleyAir(optics, surface, toward_eye, rim, jitter);
		float out_alpha = clamp(1.0 - optics.a, 0.0, 1.0);
		if (out_alpha < 0.0025) {
			discard;
		}
		vec3 fog_rgb = optics.rgb / max(out_alpha, 0.0001);
		ALBEDO = OUTPUT_IS_SRGB ? air_srgb(fog_rgb) : fog_rgb;
		// Account for gamma-space blending in the Compatibility framebuffer.
		ALPHA = air_opacity(out_alpha, OUTPUT_IS_SRGB);
	}
}
