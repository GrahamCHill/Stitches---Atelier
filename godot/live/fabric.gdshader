shader_type spatial;
render_mode cull_disabled;
uniform sampler2D motion : filter_nearest,repeat_disable;
uniform vec4 action;
uniform bool textile=true;
uniform bool shoe=false;
uniform bool sock=false;
uniform bool stride=false;
uniform sampler2D target_pose : filter_nearest,repeat_disable;
uniform vec3 quarter : source_color = vec3(.15,.19,.18);
varying vec3 last;
uniform bool ribbed=false;
uniform bool hardware=false;
varying vec3 rest_pos;
uniform vec4 tint : source_color;
uniform bool driven_by_skin=false;

vec3 sim(float id) {return texelFetch(motion,ivec2(int(id+.5),0),0).xyz;}
mat2 rot(float a) {return mat2(vec2(cos(a),sin(a)),vec2(-sin(a),cos(a)));}
void vertex(){
    rest_pos=VERTEX;
    if(stride){
        VERTEX=texelFetch(target_pose,ivec2(VERTEX_ID%512,VERTEX_ID/512),0).xyz;
    }
    if (shoe || sock) {
        // The sample's shoe last has ten 32-vertex rings. Interpolate a
        // circular coordinate so the pattern has no seam at the heel.
        float a=float(VERTEX_ID % 32)*.19634954;
        last=vec3(cos(a),-sin(a),float(VERTEX_ID / 32));
    }
    if(!driven_by_skin){
        float h=VERTEX.y;
        float knee=smoothstep(.08,.49,h)*(1.-smoothstep(.49,.98,h));
        float hip=smoothstep(.09,1.,h);
        float upper=smoothstep(.72,1.24,h);
        VERTEX.z+=action.y*(.165*knee-.10*hip);
        VERTEX.y-=action.y*.245*hip;
        float lean=action.y*.32*upper;
        vec2 axis=vec2(.94-.245*action.y,-.1*action.y);
        VERTEX.yz=axis+rot(lean)*(VERTEX.yz-axis);
        NORMAL.yz=rot(lean)*NORMAL.yz;
        float turn=action.z+action.w*upper;
        VERTEX.xz=rot(turn)*VERTEX.xz;
        NORMAL.xz=rot(turn)*NORMAL.xz;
        VERTEX.y+=action.x;
    }
    vec3 offset=sim(CUSTOM0.x)*CUSTOM1.x+sim(CUSTOM0.y)*CUSTOM1.y+sim(CUSTOM0.z)*CUSTOM1.z+sim(CUSTOM0.w)*CUSTOM1.w;
    if (!driven_by_skin) {
        float budget=dot(CUSTOM1,vec4(1.));
        offset/=max(budget,.000001);
        offset*=min(1.,.05*budget/max(length(offset),.000001));
    }
    VERTEX+=offset;
}
float stripe(float d,float radius){
    float aa=max(fwidth(d)*.6,.001);
    return 1.-smoothstep(radius-aa,radius+aa,abs(d));
}
void fragment(){
    vec3 face=normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
    if(dot(face,NORMAL)<0.)face=-face;
    NORMAL=normalize(mix(NORMAL,face,.23));
    ALBEDO=tint.rgb;
    ROUGHNESS=hardware ? .27 : .62;
    METALLIC=hardware ? .82 : 0.;
    if(sock){
        float rib=cos(44.*atan(last.x,last.y));
        ALBEDO=tint.rgb*(.91+.09*rib);
        ALBEDO=mix(ALBEDO,quarter,stripe(last.z-7.18,.125));
    } else if(shoe){
        float row=last.z;
        float u=abs(last.x);
        vec3 rubber=vec3(.77,.72,.62);
        vec3 dark=vec3(.09,.09,.09);
        if (row<3.) {
            ALBEDO=mix(dark,rubber,smoothstep(.85,1.08,row));
            ALBEDO=mix(ALBEDO,quarter,stripe(row-2.44,.09));
        } else {
            float edge=row-4.7+1.4*last.y;
            ALBEDO=mix(quarter,tint.rgb,smoothstep(-.09,.09,edge));
            ALBEDO=mix(ALBEDO,rubber,.52*stripe(edge-.13,.045));
            ALBEDO=mix(ALBEDO,quarter,smoothstep(7.35,7.65,row));
            ALBEDO=mix(ALBEDO,dark,smoothstep(8.,8.45,row));
            if(last.y>.6 && row>5. && row<7.3 && u<.54){
                ALBEDO=mix(tint.rgb,quarter,.52);
                float cord=abs(fract((row-5.)*2.)-.5);
                ALBEDO=mix(ALBEDO,rubber,stripe(cord-.21*u,.113));
            }
        }
        ROUGHNESS=.64;
    } else if(textile){
        // Filter the rib and twill repeats as they approach a pixel in size.
        vec2 uv=vec2(rest_pos.x+.65*rest_pos.z,rest_pos.y);
        float yarn=dot(uv,ribbed ? vec2(140.,0.) : vec2(110.,85.));
        float weave=sin(yarn*6.283185)*(1.-smoothstep(.15,.55,fwidth(yarn)));
        float dye=sin(uv.y*41.+sin(uv.x*23.))*sin(uv.x*34.+uv.y*19.);
        ALBEDO *= 1.+weave*(ribbed ? .105 : .018)+.012*dye;
        float fuzz=pow(1.-clamp(abs(dot(NORMAL,VIEW)),0.,1.),3.);
        ALBEDO+=vec3(.085,.077,.066)*fuzz;
        ROUGHNESS=.89;
        SPECULAR=.22;
    }
}
