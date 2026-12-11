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
uniform float moment, zoom, ground, lightness, paperLight, cloud, dusk;
out vec4 color;

float roundedBox(vec2 p, vec2 halfSize, float radius) {
    vec2 d=abs(p)-halfSize+radius;
    return length(max(d,0.))+min(max(d.x,d.y),0.)-radius;
}

float snowSeed(uint n) {
    n=n*747796405u+2891336453u;
    n=((n>>((n>>28u)+4u))^n)*277803737u;
    return float((n>>22u)^n)/4294967295.;
}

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
    // Late light reaches the gap between the branches. Its boundary shifts
    // with the source painting, and connects to the real snowbank at the foot.
    if (cloud>0. || dusk>0.) {
        float l=dot(c,vec3(.24,.61,.15));
        vec3 overcast=vec3(l*.92+.032,l*.96+.026,l*1.015+.016);
        c=mix(c,overcast,cloud*.88);
        float lightY=.498+.052*(q.x-.48)+.014*sin(pos.x*3.9+.5)+.037*(pool-.55);
        vec2 offset=(q-vec2(.51,lightY))/vec2(.72,.52);
        float edge=smoothstep(.27,1.10,length(offset)+paint.r*.72);
        float nearGround=smoothstep(ridge-.04,ridge+.08,q.y);
        edge=max(edge,nearGround*.73);
        vec3 slate=vec3(.070,.103,.205)+vec3(.179,.209,.247)*l;
        vec3 skylight=vec3(.37,.474,.595)+vec3(.36,.34,.29)*l;
        vec3 twilight=mix(skylight,slate,edge);
        twilight+=(paint*.72+fiber*.32)+(c-vec3(l))*.15;
        float afterglow=exp(-10.*abs(q.y-ridge+.036))*smoothstep(-.3,.6,pos.x);
        twilight+=vec3(.058,.020,.011)*afterglow*(1.-.46*nearGround);
        c=mix(c,twilight,dusk);
    }
    // Plant the frequency columns into the painted snow, before compositing
    // the branch planes. The bases follow the ridge and camera together.
    float span=1360.*(.94+.06*zoom);
    float bed=1080.*(.890+.35*(ridge-.827)+pan.y*.035);
    float above=bed-q.y*1080.;
    float along=((q.x-.5-pan.x*.10)*1920.-above*.0075)/span+.5;
    float aa=max(.65,1080.*fwidth(q.y)*.70);
    const float maxHeight=148.;
    if (along>0. && along<1. && above> -maxHeight*.20-aa && above<maxHeight+6.+aa) {
        int n=textureSize(spectrum,0).x;
        float index=along*float(n);
        int bin=min(int(index),n-1);
        float energy=texelFetch(spectrum,ivec2(bin,0),0).r;
        float taper=.56+.44*smoothstep(0.,.079,min(along,1.-along));
        float h=maxHeight*energy*taper;
        float width=span/float(n);
        float x=(fract(index)-.5)*width, across=abs(x);
        float halfWidth=width*.465;
        float bar=1.-smoothstep(halfWidth-aa,halfWidth+aa,across);
        float live=smoothstep(.35,3.2,h);
        vec2 bodySize=vec2(halfWidth,h*.5);
        float body=roundedBox(vec2(x,above-h*.5),bodySize,min(2.15,h*.5));
        float stem=(1.-smoothstep(-aa,aa,body))*live;
        float heightMix=clamp(above/(maxHeight*.79),0.,1.);
        vec3 pigment=mix(vec3(.265,.439,.505),vec3(.204,.354,.429),heightMix);
        pigment+=paint*.44+fiber*.28;
        if(dusk>0.) {
            float glacial=smoothstep(.48,.83,dusk);
            vec3 ice=vec3(.645,.758,.837)+.066*heightMix+paint*.24;
            pigment=mix(pigment,ice,glacial);
            float side=smoothstep(width*.24,halfWidth,across);
            pigment=mix(pigment,vec3(.17,.27,.35),side*(.13+2.7*glacial*(1.-glacial))*dusk);
        }
        c=mix(c,pigment,stem*(.66+.24*taper));
        // A wind-loaded shoulder and a smaller lip retain their own shape
        // on each frequency band while its height follows the recording.
        uint id=uint(bin)*3u;
        float s=snowSeed(id+1u), drift=snowSeed(id+2u), grain=snowSeed(id+3u);
        float u=clamp(x/halfWidth,-1.,1.);
        float peak=(u-mix(-.71,.71,drift))/mix(.53,.88,grain);
        float shelf=(u-(.5-drift)*1.13)/(.40+.28*s);
        float curl=(u-mix(-.74,.74,s))/mix(.27,.53,drift);
        float frost=smoothstep(.8,11.,h);
        float load=mix(.46,1.13,smoothstep(.03,.94,grain));
        float top=h+frost*load*(.34+1.06*(1.-u*u)+(.72+2.63*s)*exp(-peak*peak)
                        +(.30+.80*(1.-s))*exp(-shelf*shelf)+(drift-.5)*1.42*u);
        float baseSnow=h-frost*(.65+.47*grain)*(.80+1.25*grain+(1.15+1.52*drift)*exp(-curl*curl));
        float deep=(top-baseSnow)*.5;
        if(deep>0.) {
            float cap=roundedBox(vec2(x-.16*(drift-.5),above-(top+baseSnow)*.5),
                                 vec2(halfWidth*(.95+.04*grain),deep),min(1.8,deep));
            float capMask=(1.-smoothstep(-aa,aa,cap))*live*frost;
            float face=smoothstep(0.,.82,(above-baseSnow)/max(.01,2.*deep));
            vec3 snowInk=mix(vec3(.678,.782,.819),vec3(.974,.964,.918),.20+.80*face);
            snowInk+=paint*.28+fiber*.17;
            c=mix(c,snowInk,capMask*(.89+.09*taper));
        }
        float echo=bar*(1.-smoothstep(0.,max(1.,h*.20),-above))*
                   (1.-smoothstep(-aa,aa,above))*live;
        c=mix(c,vec3(.390,.559,.627)+fiber*.22,.25*echo);
    }
    c=mix(c,vec3(.925,.948,.946),paperLight*.23*(1.-dusk));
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
uniform float weight, distant, blurMip, spaceX, spaceY, clearing, cloud, dusk, editMask;
out vec4 color;
void main() {
    vec4 c=texture(plate,uv,blurMip);
    // Alpha is pre-multiplied in the texture before its mip chain is built.
    vec3 rgb=c.rgb/max(c.a,.002);
    rgb=mix(rgb,vec3(.60,.774,.862),distant*.51);
    if(cloud>0. || dusk>0.) {
        float l=dot(rgb,vec3(.24,.61,.15));
        rgb=mix(rgb,vec3(l*.90+.024,l*.95+.022,l*1.01+.018),cloud*.54);
        vec3 wood=vec3(.048,.064,.122)+distant*vec3(.075,.102,.130);
        vec3 snowcap=vec3(.595,.708,.808)+distant*vec3(.083,.063,.043);
        vec3 nightInk=mix(wood,snowcap,pow(clamp(l,0.,1.),1.23));
        float rim=smoothstep(.72,.96,l)*(1.-smoothstep(.12,.96,page.y));
        nightInk+=vec3(.065,.073,.073)*rim + (rgb-vec3(l))*.17;
        rgb=mix(rgb,nightInk,min(1.,dusk*(1.08-.25*distant)));
    }
    float dx=abs(page.x-spaceX),dy=abs(page.y-spaceY);
    float openSky=(1.-smoothstep(.21,.46,dx))*(1.-smoothstep(.12,.34,dy));
    float subtitle=(1.-smoothstep(.14,.33,abs(page.x-.50)))*
                   (1.-smoothstep(.029,.133,abs(page.y-704./1080.)));
    openSky=max(openSky,subtitle*editMask);
    vec2 margin=min(uv,1.-uv);
    float trim=smoothstep(0.,.066+.082*editMask,margin.x)*
               smoothstep(0.,.072+.048*editMask,margin.y);
    float alpha=c.a*weight*trim*(1.-clearing*openSky);
    color=vec4(rgb,alpha);
}

// -- snow.vert
uniform float moment, windTravel, density, middle, zoom, ground;
uniform vec2 pan;
out vec2 local;
flat out vec2 paperUV, skyUV;
flat out float strength, shade;

float random01(uint key) {
    uint h = key * 747796405u + 2891336453u;
    h = ((h >> ((h >> 28u) + 4u)) ^ h) * 277803737u;
    return float((h >> 22u) ^ h) / 4294967295.;
}

void main(){
    const vec2 corners[6] = vec2[6](vec2(-1,-1),vec2(1,-1),vec2(-1,1),
                                     vec2(-1,1),vec2(1,-1),vec2(1,1));
    const vec2 page = vec2(1920.,1080.), span = vec2(2112.,1220.);
    uint id = uint(gl_InstanceID) * 17u + (middle > .5 ? 9403u : 241u);
    float scale = random01(id+1u), fall = random01(id+2u);
    float depth = mix(.15+.08*scale, .42+.08*scale, middle);
    float speed = mix(22.+16.*fall, 41.+22.*fall, middle);
    float phase = random01(id+3u) + moment * speed / span.y;
    // Each flake starts its next descent above the frame at a fresh x.
    float originX = random01(id+4u+uint(floor(phase))*3217u)*span.x;
    float seed = random01(id+5u)*6.283185;
    float sway = (2.+2.8*scale)*sin(moment*(.37+.21*fall)+seed);
    float x = mod(originX + windTravel*(.39+.53*middle+.18*fall) + sway, span.x);
    vec2 pos = vec2(x,fract(phase)*span.y) - .5*(span-page);
    float focal = mix(1.,zoom,depth);
    pos = (pos-.5*page)*focal + .5*page + pan*page*depth;

    local = corners[gl_VertexID];
    float radius = mix(1.05+.95*scale, 1.65+1.36*scale, middle)*focal;
    vec2 nib = local * vec2(.88+.12*fall, 1.02+.18*scale);
    nib.x += (.13+.06*sin(seed))*nib.y;
    vec2 screen = (pos+radius*nib)/page;
    gl_Position = vec4(screen.x*2.-1.,1.-screen.y*2.,0.,1.);

    vec2 place = pos/page;
    vec2 scene = (place-.5)*vec2(1.777778,1.)/zoom+pan;
    skyUV = 1.-abs(mod(vec2(.49,.43)+scene*vec2(.73,.64),2.)-1.);
    paperUV = vec2(random01(id+6u),random01(id+7u));
    shade = random01(id+8u);
    float bank = mix(.88,1.,middle) + .023*sin(pos.x/290.) + .024*(shade-.5);
    float settle = 1.-smoothstep(bank-.055,bank+.025,place.y)*(.60+.40*ground);
    strength = mix(.30+.17*shade,.46+.19*shade,middle)*density*settle;
}

// -- snow.frag
in vec2 local;
flat in vec2 paperUV, skyUV;
flat in float strength, shade;
uniform sampler2D brush, sky;
uniform float middle, dusk;
out vec4 color;
void main(){
    // This patch of the cover's paper travels with the flake, so a soft
    // chipped edge retains its shape from one frame to the next.
    float tooth = clamp((textureLod(brush,paperUV+local*.022,1.).r-.5)*4.,-.18,.18);
    vec2 p = vec2(local.x + (.13*shade-.055)*local.y*local.y, local.y);
    float r = length(p) + tooth*.58;
    float aa = min(.34,.44*fwidth(r));
    float body = 1.-smoothstep(mix(.16,.28,middle)-aa,1.+.24*aa,r);
    vec3 snowPaint = mix(vec3(202.,223.,233.),vec3(219.,245.,253.),shade)/255.;
    vec3 air = textureLod(sky,skyUV,4.).rgb;
    vec3 pigment = mix(air,snowPaint,mix(.66,.88,middle));
    pigment = mix(pigment,vec3(.60,.72,.82),.83*dusk);
    color = vec4(pigment,body*strength*(.96+.20*tooth));
}

// -- finish.frag
in vec2 uv;
uniform sampler2D frame, grain;
uniform float moment, fade, dusk;
out vec4 color;
void main(){
    vec2 q=vec2(uv.x,1.-uv.y);
    vec3 rgb=texture(frame,q).rgb;
    ivec2 cell=ivec2(gl_FragCoord.xy)+ivec2(17,37)*int(floor(moment*18.));
    float g=texelFetch(grain,cell&ivec2(255),0).r-.5;
    vec2 e=(q-.5)*vec2(1.,.72);
    rgb*=1.-.052*smoothstep(.27,.68,length(e));
    rgb+=g*.011;
    vec3 endPaper=mix(vec3(.839,.886,.908),vec3(.078,.110,.187),dusk);
    color=vec4(mix(endPaper,rgb,fade),1.);
}
