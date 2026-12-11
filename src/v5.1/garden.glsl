// -- screen.vert
out vec2 uv;
void main() {
    vec2 p=vec2((gl_VertexID<<1)&2, gl_VertexID&2);
    uv=p; gl_Position=vec4(p*2.-1.,0.,1.);
}

// -- paper.frag
in vec2 uv;
uniform sampler2D sky, brush, spectrum;
uniform vec2 pan;
uniform float moment, zoom, ground, lightness, paperLight;
out vec4 color;
void main() {
    vec2 q=vec2(uv.x,1.-uv.y);
    vec2 aspect=vec2(1.777778,1.);
    vec2 pos=(q-.5)*aspect/zoom+pan;
    vec2 sq=vec2(.49,.43)+pos*vec2(.73,.64);
    sq.x+=.008*sin(moment*.045+sq.y*5.);
    sq=1.-abs(mod(sq,2.)-1.);
    vec3 base=texture(sky,clamp(sq,.002,.998)).rgb;
    vec3 paint=texture(brush,pos*3.9+vec2(.23,.34)).rgb-.502;
    vec3 fiber=texture(brush,pos*8.2+vec2(.38,.26)).rgb-.502;
    float pool=texture(sky,vec2(.63,.28)+pos*vec2(.43,.43)).r;
    vec3 c=base*.96+vec3(.014,.024,.031);
    c+=paint*.94+fiber*.29;
    float haze=ground*pow(clamp(q.y,0.,1.),2.4)*.32+lightness;
    c=mix(c,vec3(.867,.919,.924),clamp(haze,0.,.48));
    float ridge=.827+.044*cos(pos.x*3.75+1.5)+.025*sin(pos.x*6.4+.45)+.018*(pool-.5)+.013*(paint.r+fiber.r);
    float shore=smoothstep(ridge-.012,ridge+.012,q.y)*ground;
    float fore=smoothstep(ridge+.032+.021*sin(pos.x*6.1),ridge+.051+.021*sin(pos.x*6.1),q.y);
    vec3 snowy=mix(vec3(.762,.848,.889),vec3(.901,.932,.929),fore*.72+.16);
    snowy+=paint*.36+fiber*.22;
    c=mix(c,snowy,shore);
    // Plant the frequency columns into the painted snow, before compositing
    // the branch planes. The bases follow the ridge and camera together.
    float span=1260.*(.94+.06*zoom);
    float along=(q.x-.5-pan.x*.10)*1920./span+.5;
    float bed=1080.*(.890+.35*(ridge-.827)+pan.y*.035);
    float above=bed-q.y*1080.;
    float aa=max(.65,1080.*fwidth(q.y)*.70);
    if (along>0. && along<1. && above> -27. && above<124.) {
        int n=textureSize(spectrum,0).x;
        float index=along*float(n);
        float energy=texelFetch(spectrum,ivec2(int(index),0),0).r;
        float taper=.56+.44*smoothstep(0.,.079,min(along,1.-along));
        float h=114.*energy*taper;
        float width=span/float(n);
        float across=abs((fract(index)-.5)*width-above*.017);
        float bar=1.-smoothstep(width*.252-aa,width*.252+aa,across);
        float live=smoothstep(.35,3.2,h);
        float stem=bar*smoothstep(-aa,aa,above)*(1.-smoothstep(h-aa,h+aa,above))*live;
        float tip=smoothstep(h-3.8,h-1.3,above);
        vec3 pigment=mix(vec3(.265,.439,.505),vec3(.204,.354,.429),clamp(above/90.,0.,1.));
        pigment+=paint*.44+fiber*.28;
        pigment=mix(pigment,vec3(.969,.948,.840),tip*.96);
        c=mix(c,pigment,stem*(.66+.24*taper));
        float echo=bar*(1.-smoothstep(0.,max(1.,h*.20),-above))*
                   (1.-smoothstep(-aa,aa,above))*live;
        c=mix(c,vec3(.390,.559,.627)+fiber*.22,.25*echo);
    }
    c=mix(c,vec3(.925,.948,.946),paperLight*.23);
    color=vec4(c,1.);
}

// -- branch.vert
out vec2 uv;
out vec2 page;
uniform vec2 anchor, extent, root;
uniform float angle, bend, sway, blurMip;
void main() {
    const vec2 corners[4]=vec2[4](vec2(0,0),vec2(1,0),vec2(0,1),vec2(1,1));
    uv=corners[gl_VertexID];
    vec2 d=(uv-root)*extent;
    float r=angle;
    vec2 v=vec2(cos(r)*d.x-sin(r)*d.y,sin(r)*d.x+cos(r)*d.y);
    float flex=dot(d/1600.,d/1600.);
    v+=vec2(sway*flex, bend*flex);
    page=(anchor+v)/vec2(1920.,1080.);
    gl_Position=vec4(page.x*2.-1.,1.-page.y*2.,0.,1.);
}

// -- branch.frag
in vec2 uv;
in vec2 page;
uniform sampler2D plate;
uniform float weight, distant, blurMip, spaceX, spaceY, clearing;
out vec4 color;
void main() {
    vec4 c=texture(plate,uv,blurMip);
    // Alpha is pre-multiplied in the texture before its mip chain is built.
    vec3 rgb=c.rgb/max(c.a,.002);
    rgb=mix(rgb,vec3(.60,.774,.862),distant*.51);
    float dx=abs(page.x-spaceX),dy=abs(page.y-spaceY);
    float openSky=(1.-smoothstep(.21,.46,dx))*(1.-smoothstep(.12,.34,dy));
    vec2 margin=min(uv,1.-uv);
    float trim=smoothstep(0.,.066,margin.x)*smoothstep(0.,.072,margin.y);
    float alpha=c.a*weight*trim*(1.-clearing*openSky);
    color=vec4(rgb,alpha);
}

// -- snow.vert
uniform float moment, wind, pulse;
uniform vec2 size, pan;
out vec2 local;
out float strength, focus;
float hash(float n){uint h=uint(n)*747796405u+2891336453u; h=((h>>((h>>28u)+4u))^h)*277803737u;return float((h>>22u)^h)/4294967295.;}
void main(){
    const vec2 c[6]=vec2[6](vec2(-1,-1),vec2(1,-1),vec2(-1,1),vec2(-1,1),vec2(1,-1),vec2(1,1));
    float id=float(gl_InstanceID)*5.+7.;
    float z=hash(id), a=hash(id+1.), b=hash(id+2.), speed=hash(id+3.);
    float near=pow(z,3.);
    vec2 base=vec2(a+moment*(.005+.019*near)*wind+.016*sin(moment*.23+id)+pan.x*(.12+.26*z),
                   b+moment*(.019+.066*near)*(.60+.54*speed)+pan.y*(.12+.25*z));
    vec2 xy=fract(base)*1.10-.05;
    local=c[gl_VertexID];
    float radius=(.72+near*(3.9+.9*speed))*(size.y/1080.);
    vec2 px=vec2(local.x*(1.+.25*speed),local.y)*radius;
    vec2 pos=xy+px/size;
    gl_Position=vec4(pos.x*2.-1.,1.-pos.y*2.,0.,1.);
    focus=near;
    strength=(.22+.33*z+.16*speed)*(.86+.14*pulse);
}

// -- snow.frag
in vec2 local;
in float strength,focus;
out vec4 color;
void main(){
    float r=length(local);
    float core=1.-smoothstep(.14+.07*(1.-focus),1.,r);
    color=vec4(.961,.980,.981,core*strength);
}

// -- finish.frag
in vec2 uv;
uniform sampler2D frame, grain;
uniform float moment, fade;
out vec4 color;
void main(){
    vec2 q=vec2(uv.x,1.-uv.y);
    vec3 rgb=texture(frame,q).rgb;
    ivec2 cell=ivec2(gl_FragCoord.xy)+ivec2(17,37)*int(floor(moment*18.));
    float g=texelFetch(grain,cell&ivec2(255),0).r-.5;
    vec2 e=(q-.5)*vec2(1.,.72);
    rgb*=1.-.052*smoothstep(.27,.68,length(e));
    rgb+=g*.011;
    color=vec4(mix(vec3(.839,.886,.908),rgb,fade),1.);
}
