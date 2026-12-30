// SPDX-License-Identifier: GPL-3.0-or-later
shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D yarn : repeat_enable, filter_linear_mipmap_anisotropic;
uniform float repeats = 19.;
uniform float nap = .18;

void fragment() {
    vec3 base = texture(atlas,UV).rgb * COLOR.rgb;
    bool brass=UV.x<.002 && UV.y<.002 && COLOR.r>.8 && COLOR.b<.55;
    vec2 weave_uv = UV;
    if (UV2.x>.5) {
        vec2 st = UV2-1.;
        vec2 dist = min(st,1.-st);
        float seam = min(dist.x,dist.y);
        float along = dist.x<dist.y ? st.y : st.x;
        float thread = 1.-smoothstep(.002,.010,abs(seam-.048));
        base = vec3(.21,.257,.135)*(.68+.32*smoothstep(0.,.06,seam));
        base += vec3(.14,.124,.08)*thread*step(.26,fract(along*28.));
        weave_uv = st*.086;
        base *= 1.+(texture(yarn,st*1.7).b-.5)*.52;
    }
    vec3 sample_yarn = texture(yarn,weave_uv*repeats).rgb-.5;
    vec3 n = normalize(NORMAL);
    vec3 dpdx = dFdx(VERTEX);
    vec3 dpdy = dFdy(VERTEX);
    vec2 du = dFdx(weave_uv);
    vec2 dv = dFdy(weave_uv);
    float det = du.x*dv.y-du.y*dv.x;
    vec3 t = dpdx*dv.y-dpdy*du.y;
    vec3 b = dpdy*du.x-dpdx*dv.x;
    if (abs(det)>1e-14) {
        n = normalize(n+sign(det)*nap*(normalize(t)*sample_yarn.x+normalize(b)*sample_yarn.y));
    }
    float grazing = pow(1.-clamp(abs(dot(VIEW,n)),0.,1.),3.);
    NORMAL = n;
    ALBEDO = mix(base,vec3(dot(base,vec3(.2126,.7152,.0722))),.105)*(1.+sample_yarn.z*.43)+grazing*vec3(.046,.048,.055);
    ROUGHNESS = .85+.12*sample_yarn.z;
    SPECULAR = .23;
    if (brass) {
        vec3 refl=reflect(-VIEW,normalize(NORMAL));
        float strip=pow(max(0.,dot(refl,normalize(vec3(-.7,.36,.7)))),9.);
        ALBEDO=vec3(.47,.224,.067);
        METALLIC=.77;
        ROUGHNESS=.32;
        EMISSION=vec3(1.,.71,.31)*(.08+strip*.57);
    }
}
