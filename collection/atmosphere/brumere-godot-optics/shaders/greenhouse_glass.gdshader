shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never;
#include "res://assets/world/shaders/reflected_sky.gdshaderinc"

uniform sampler2D sky_map : filter_linear, repeat_disable;
uniform bool cut_enabled = false;
uniform vec4 cut_plane;
varying vec3 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX,1.)).xyz;
}

void fragment() {
	if (cut_enabled && dot(cut_plane.xyz, place) + cut_plane.w < 0.0) {
		discard;
	}
	// The original paint is linear vertex color. The thin panes leave workbenches,
	// clocks and roof trusses visible through both sides of the glass.
	vec3 tint = COLOR.rgb;
	ALBEDO = OUTPUT_IS_SRGB ? pow(max(tint,vec3(0.)),vec3(1./2.2)) : tint;
	ROUGHNESS = .24;
	METALLIC = .04;
	vec3 n = normalize(NORMAL);
	float cosine = clamp(abs(dot(n,VIEW)),0.,1.);
	vec3 ray = (INV_VIEW_MATRIX * vec4(reflect(-VIEW,n),0.)).xyz;
	float sky = texture(sky_map,(place.xz+vec2(84.,83.))/vec2(178.,150.)).b;
	EMISSION = town_sky_reflection(ray,cosine,tint,.04,.24,sky);
	ALPHA = COLOR.a < 0.99 ? COLOR.a : .30;
}
