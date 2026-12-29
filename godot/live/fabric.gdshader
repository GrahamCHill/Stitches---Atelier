shader_type spatial;
render_mode cull_disabled;
uniform sampler2D motion : filter_nearest,repeat_disable;
uniform vec4 action;
uniform bool textile=true;
uniform bool ribbed=false;
uniform bool hardware=false;
varying vec3 rest_pos;
uniform vec4 tint : source_color;
uniform bool driven_by_skin=false;

vec3 sim(float id) {return texelFetch(motion,ivec2(int(id+.5),0),0).xyz;}
mat2 rot(float a) {return mat2(vec2(cos(a),sin(a)),vec2(-sin(a),cos(a)));}
void vertex(){
    rest_pos=VERTEX;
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
void fragment(){
    vec3 face=normalize(cross(dFdx(VERTEX),dFdy(VERTEX)));
    if(dot(face,NORMAL)<0.)face=-face;
    NORMAL=normalize(mix(NORMAL,face,.23));
    ALBEDO=tint.rgb;
    ROUGHNESS=hardware ? .27 : .62;
    METALLIC=hardware ? .82 : 0.;
    if(textile){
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
