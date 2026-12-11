// -- powder.vert
in vec2 origin, launch;
in vec4 timing, material;
uniform float moment;
out vec2 local;
out float opacity, chip, seed;
void main() {
    const vec2 corners[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(-1,1),
                                  vec2(-1,1),vec2(1,-1),vec2(1,1));
    float age=moment-timing.x, life=timing.y;
    seed=timing.w; chip=material.w; local=corners[gl_VertexID];
    if(age<0. || age>life) {
        opacity=0.; gl_Position=vec4(3.,3.,0.,1.); return;
    }
    float u=age/life;
    float caught=age-.145*(1.-exp(-5.8*age));
    vec2 pos=origin+vec2(launch.x*caught,launch.y*age+material.x*age*age);
    pos+=material.y*vec2(.75*(sin(3.6*age+seed)-sin(seed)),
                          cos(2.7*age+seed)-cos(seed))*smoothstep(0.,.46,age);
    float spin=seed+age*(.7+chip*2.);
    vec2 corner=local*vec2(1.08+.25*chip,.91);
    pos+=timing.z*(1.+.20*u)*mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*corner;
    gl_Position=vec4(pos.x/960.-1.,1.-pos.y/540.,0.,1.);
    opacity=material.z*smoothstep(0.,.065,age)*(1.-smoothstep(.60,1.,u));
}

// -- powder.frag
in vec2 local;
in float opacity,chip,seed;
out vec4 color;
void main() {
    float ang=atan(local.y,local.x);
    float outline=length(local)*(.99+.087*cos(5.*ang+seed)+.06*sin(3.*ang-seed));
    float softness=mix(.48,.14,smoothstep(.50,.85,chip));
    float body=1.-smoothstep(.92-softness,.94+min(.20,fwidth(outline)*.55),outline);
    float ridge=smoothstep(-.81,.65,-local.y-.24*local.x+.12*sin(seed+local.x*5.));
    vec3 ice=mix(vec3(.61,.75,.81),vec3(.977,.985,.955),.16+.84*ridge);
    color=vec4(ice,body*opacity);
}
