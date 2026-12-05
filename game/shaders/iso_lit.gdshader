// Lighting for pre-rendered isometric sprites ("Pre-rendered + Live Light").
//
// Every sprite carries albedo (TEXTURE), camera-space normals, height above ground,
// a material map and an emissive map, all rendered by tools/blender. From the
// height and the canvas position the shader reconstructs the true 3D position of
// every pixel, so point lights, sun, wetness and fog behave like in a 3D scene
// while the cost stays that of a 2D sprite.
//
// Keep in sync with tools/preview/compose.py (offline preview of the same maths).
shader_type canvas_item;
render_mode unshaded;

global uniform vec3 iso_sun_dir;
global uniform vec3 iso_sun_color;      // colour * intensity, linear
global uniform vec3 iso_amb_sky;        // colour * intensity, linear
global uniform vec3 iso_amb_ground;
global uniform vec3 iso_fog_color;
global uniform float iso_fog_density;
global uniform float iso_fog_height;
global uniform float iso_wetness;
global uniform float iso_lamps_on;
global uniform float iso_window_lit;
global uniform float iso_emissive_gain;
global uniform float iso_exposure;
global uniform sampler2D iso_lights : filter_nearest;   // 2 texels per light, see light_manager.gd
global uniform int iso_light_count;

uniform sampler2D normal_tex : filter_linear;
uniform sampler2D height_tex : filter_nearest;
uniform sampler2D material_tex : filter_nearest;
uniform sampler2D emissive_tex : filter_linear;
uniform float height_range = 128.0;
uniform float window_seed = 0.0;
uniform float power = 1.0;              // 0 = this building lost its power

const float PPM = 90.50966799187809;
const float C45 = 0.7071067811865476;
const vec3 AXIS_R = vec3(0.70710678, 0.70710678, 0.0);
const vec3 AXIS_U = vec3(-0.35355339, 0.35355339, 0.8660254);
const vec3 AXIS_F = vec3(0.61237244, -0.61237244, 0.5);
const float PI = 3.14159265;

varying vec2 canvas_pos;

void vertex() {
	canvas_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

vec3 srgb_to_lin(vec3 c) {
	return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c));
}

vec3 lin_to_srgb(vec3 c) {
	c = clamp(c, 0.0, 1.0);
	return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}

vec3 aces(vec3 x) {
	return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float hash11(float x) {
	return fract(sin(x * 12.9898 + 4.1414) * 43758.5453);
}

float spec_term(vec3 N, vec3 L, vec3 V, float shin, float NdotL) {
	vec3 H = normalize(L + V);
	float NdotH = clamp(dot(N, H), 0.0, 1.0);
	float VdotH = clamp(dot(H, V), 0.0, 1.0);
	float fres = 0.04 + 0.96 * pow(1.0 - VdotH, 5.0);
	return (shin + 8.0) / (8.0 * PI) * pow(NdotH, shin) * fres * NdotL;
}

void fragment() {
	vec4 albedo_s = texture(TEXTURE, UV);
	if (albedo_s.a < 0.002) {
		discard;
	}
	vec3 n = texture(normal_tex, UV).rgb * 2.0 - 1.0;
	vec2 hrg = texture(height_tex, UV).rg;
	float h = (hrg.r * 65280.0 + hrg.g * 255.0) / 65535.0 * height_range;
	vec4 mat = texture(material_tex, UV);
	vec3 emissive = texture(emissive_tex, UV).rgb;

	// world position of this pixel
	float s = canvas_pos.x / (PPM * C45);
	float t = (-canvas_pos.y / PPM - AXIS_U.z * h) / (0.5 * C45);
	vec3 P = vec3((s - t) * 0.5, (s + t) * 0.5, h);

	vec3 N = normalize(n.x * AXIS_R + n.y * AXIS_U + n.z * AXIS_F);
	vec3 V = AXIS_F;

	vec3 albedo = srgb_to_lin(albedo_s.rgb);
	float rough = mat.r;
	float wetmask = mat.g;
	float winid = floor(mat.b * 255.0 + 0.5);
	float sunvis = mat.a;

	// wetness: everything darkens, flat ground gets glossy, low spots become puddles
	float up = smoothstep(0.6, 0.9, N.z);
	float wet = iso_wetness * (0.25 + 0.75 * up * (0.45 + 0.55 * wetmask));
	float puddle = iso_wetness * up * smoothstep(0.45, 0.7, wetmask);
	albedo *= 1.0 - 0.45 * wet;
	rough = rough * (1.0 - 0.8 * wet) * (1.0 - puddle) + 0.04 * puddle;
	float shin = exp2(11.0 * (1.0 - rough) + 1.0);

	// ambient hemisphere (ambient occlusion is baked into the albedo)
	vec3 diffuse = mix(iso_amb_ground, iso_amb_sky, N.z * 0.5 + 0.5);
	vec3 specular = vec3(0.0);

	// sun / moon with baked visibility
	float nl = clamp(dot(N, iso_sun_dir), 0.0, 1.0) * sunvis;
	diffuse += iso_sun_color * nl;
	specular += iso_sun_color * spec_term(N, iso_sun_dir, V, shin, nl);

	// point lights
	for (int i = 0; i < iso_light_count; i++) {
		vec4 a = texelFetch(iso_lights, ivec2(0, i), 0);
		vec4 b = texelFetch(iso_lights, ivec2(1, i), 0);
		vec3 d = a.xyz - P;
		float dist = length(d);
		if (dist > a.w) {
			continue;
		}
		vec3 Ld = d / max(dist, 1e-4);
		float win = clamp(1.0 - pow(dist / a.w, 4.0), 0.0, 1.0);
		float att = 10.0 * win * win / (dist * dist + 1.0);
		if (b.a > 0.5) {
			att *= smoothstep(-0.1, 0.55, Ld.z);    // cobra head: only surfaces below the lamp
		}
		float lnl = clamp(dot(N, Ld), 0.0, 1.0);
		diffuse += b.rgb * att * lnl;
		specular += b.rgb * att * spec_term(N, Ld, V, shin, lnl);
	}

	vec3 color = albedo * diffuse + min(specular, vec3(8.0));
	float NdotV = clamp(dot(N, V), 0.0, 1.0);
	float fres_v = 0.04 + 0.96 * pow(1.0 - NdotV, 5.0);
	float gloss = (1.0 - rough) * (1.0 - rough);
	color += iso_amb_sky * (fres_v * gloss + 0.12 * puddle);

	// emissive: windows are switched individually by id, everything else follows the lamps
	float lit = step(hash11(winid + window_seed * 131.0), iso_window_lit - 1e-4);
	float on = (winid > 0.5 ? lit : iso_lamps_on) * power;
	color += pow(emissive, vec3(2.2)) * on * iso_emissive_gain * 2.2;

	// height fog
	float fog = 1.0 - exp(-iso_fog_density * exp(-h / iso_fog_height));
	color = mix(color, iso_fog_color, fog);

	COLOR = vec4(lin_to_srgb(aces(color * iso_exposure)), albedo_s.a);
}
