// Final image: bloom, colour grade, vignette, chromatic aberration, film grain.
// Parameters come from the lighting preset (IsoEnv).
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap;

global uniform float iso_bloom;
global uniform float iso_bloom_threshold;
global uniform float iso_saturation;
global uniform float iso_contrast;
global uniform vec3 iso_tint;
global uniform vec3 iso_lift;
global uniform float iso_grain;
global uniform float iso_vignette;

uniform float chroma = 0.0012;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 dc = uv - 0.5;
	float dist = length(dc) * 1.41421;

	// lateral chromatic aberration towards the corners
	vec2 ca = dc * chroma * dist;
	vec3 col;
	col.r = textureLod(screen_tex, uv + ca, 0.0).r;
	col.g = textureLod(screen_tex, uv, 0.0).g;
	col.b = textureLod(screen_tex, uv - ca, 0.0).b;

	// bloom from the screen mip chain (wide, cheap, soft)
	vec3 bloom = vec3(0.0);
	float wsum = 0.0;
	for (int l = 1; l <= 6; l++) {
		float w = 1.0 / float(l);
		vec3 m = textureLod(screen_tex, uv, float(l)).rgb;
		bloom += max(m - iso_bloom_threshold, 0.0) * w;
		wsum += w;
	}
	bloom /= wsum * max(1.0 - iso_bloom_threshold, 0.05);
	col += bloom * iso_bloom;

	// grade
	float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
	col = mix(vec3(l), col, iso_saturation);
	col = (col - 0.5) * iso_contrast + 0.5;
	col = col * iso_tint + iso_lift * (1.0 - col);

	// vignette
	col *= 1.0 - iso_vignette * smoothstep(0.35, 1.15, dist);

	// animated film grain, stronger in the shadows
	float g = hash(FRAGCOORD.xy + fract(TIME * 7.13) * vec2(113.0, 71.0)) - 0.5;
	col += g * iso_grain * (1.2 - l);

	COLOR = vec4(clamp(col, 0.0, 1.0), 1.0);
}
