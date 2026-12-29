shader_type spatial;
render_mode unshaded;
uniform float lift;
uniform float spacing=1.21;
varying vec2 floor_pos;
void vertex() {
    floor_pos = (MODEL_MATRIX * vec4(VERTEX,1.)).xz;
}
void fragment() {
    vec2 p = floor_pos;
    float glow = exp(-.08*p.x*p.x-.005*(p.y+6.)*(p.y+6.));
    vec3 slate = mix(vec3(.072,.083,.096),vec3(.255,.285,.295),glow);
    vec2 local = vec2(p.x-clamp(round(p.x/spacing-.5),-2.,1.)*spacing-spacing*.5,p.y);
    float r = length(local);
    float edge = max(fwidth(r),.001);
    float ring = 1.-smoothstep(0.,edge*1.4,abs(r-.525));
    slate += ring*vec3(.12,.095,.06);
    slate += .032*(1.-smoothstep(.52,.54,r));
    vec2 shadow = local-vec2(.07,-.17);
    float occlusion = .32*exp(-dot(shadow*vec2(4.,2.),shadow*vec2(4.,2.)));
    for (int i=0;i<2;i++) {
        vec2 q = local - (float(i)*2.-1.)*vec2(.116,.17);
        q *= vec2(9.,5.);
        occlusion += .18*exp(-dot(q,q));
    }
    slate *= 1.-occlusion*exp(-lift*6.);
    ALBEDO = OUTPUT_IS_SRGB ? slate : pow(slate,vec3(2.2));
}
