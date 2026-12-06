// Screen-space reflections in puddles and on wet ground.
//
// In our isometric projection a ray reflected by the ground goes straight UP on
// screen: a point at height z above the reflecting surface appears
// 1.732 * PPM * z canvas pixels higher. So we march upward and compare with the
// height G-buffer; the first surface the ray passes is what the puddle mirrors.
// Output is blended over the frame (alpha = reflection strength).
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
global uniform sampler2D iso_gbuffer : filter_nearest;
global uniform vec4 iso_view;
global uniform vec2 iso_screen_size;
global uniform vec3 iso_amb_sky;
global uniform vec3 iso_fog_color;
global uniform float iso_rain;
global uniform float iso_exposure;

uniform int steps = 40;
uniform float max_height_m = 24.0;
uniform float strength = 0.75;

const float PPM = 90.50966799187809;
const float RISE = 1.7320508;            // canvas px per metre of height = RISE * PPM
const float GBUF_RANGE = 128.0;

float height_at(vec2 uv, out float valid) {
	vec4 g = textureLod(iso_gbuffer, uv, 0.0);
	valid = g.a;
	return (g.r * 65280.0 + g.g * 255.0) / 65535.0 * GBUF_RANGE;
}

void fragment() {
	vec4 g0 = textureLod(iso_gbuffer, SCREEN_UV, 0.0);
	float refl = g0.b;
	if (g0.a < 0.5 || refl < 0.01) {
		COLOR = vec4(0.0);
	} else {
		float v;
		float h0 = height_at(SCREEN_UV, v);
		float zoom = iso_view.y;
		// rain ripples wobble the mirror image
		vec2 wob = vec2(sin(SCREEN_UV.y * 900.0 + TIME * 7.0), cos(SCREEN_UV.x * 700.0 + TIME * 5.0));
		vec2 base = SCREEN_UV + wob * (0.0006 + 0.0015 * iso_rain);
		float max_px = max_height_m * RISE * PPM * zoom;
		vec3 hit_col = vec3(0.0);
		float hit = 0.0;
		float prev = 0.0;
		for (int i = 1; i <= steps; i++) {
			float k = float(i) / float(steps);
			float dpx = max_px * k * k;                     // denser steps near the puddle
			vec2 uv = base - vec2(0.0, dpx / iso_screen_size.y);
			if (uv.y < 0.0) {
				break;
			}
			float valid;
			float hb = height_at(uv, valid);
			float zr = h0 + dpx / (RISE * PPM * zoom);
			if (valid > 0.5 && hb >= zr - 0.05) {
				// refine between previous and current step
				float a = prev;
				float b = dpx;
				for (int j = 0; j < 4; j++) {
					float m = 0.5 * (a + b);
					vec2 um = base - vec2(0.0, m / iso_screen_size.y);
					float vm;
					float hm = height_at(um, vm);
					if (vm > 0.5 && hm >= h0 + m / (RISE * PPM * zoom) - 0.05) {
						b = m;
					} else {
						a = m;
					}
				}
				vec2 uh = base - vec2(0.0, b / iso_screen_size.y);
				hit_col = texture(screen_tex, uh).rgb;
				hit = 1.0 - smoothstep(0.6, 1.0, k);
				break;
			}
			prev = dpx;
		}
		// nothing hit: the sky (tone mapped like the scene)
		vec3 sky = clamp(iso_amb_sky * iso_exposure * 0.9 + iso_fog_color * 0.3, 0.0, 1.0);
		vec3 col = mix(sky, hit_col, hit);
		COLOR = vec4(col * 0.85, refl * strength);
	}
}
