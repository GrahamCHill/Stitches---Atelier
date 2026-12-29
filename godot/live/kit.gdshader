shader_type spatial;
render_mode cull_disabled;
uniform vec3 jersey;
void fragment(){
    float h=UV.y;
    float u=abs(UV.x);
    vec3 navy=vec3(.014,.025,.043);
    vec3 gold=vec3(.72,.52,.23);
    float arm=smoothstep(.109,.128,u);
    vec3 top=mix(jersey,jersey*.49,arm);
    float band=h-.72-.12*u;
    float stripe=1.-smoothstep(.008,.009,abs(band));
    stripe+=1.-smoothstep(.001,.002,abs(band+.017));
    top=mix(top,gold,stripe);
    vec3 kit=mix(navy,top,smoothstep(.539,.541,h));
    if(h>.799 || (h>.514 && h<.54)) kit=navy*.55;
    if(abs(h-.241)<.004 || abs(h-.25)<.0016 || abs(h-.535)<.0015)kit=gold;
    float hem=mix(.228,.71,smoothstep(.125,.143,u));
    if(h<hem || h>.814)discard;
    float thread=sin(840.*u)*sin(910.*h);
    kit*=1.+.055*thread;
    ALBEDO=OUTPUT_IS_SRGB ? pow(kit,vec3(.4545)) : kit;
    ROUGHNESS=.69;
}
