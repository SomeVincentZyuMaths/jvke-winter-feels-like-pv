// -- instruments.frag
in vec2 uv;
uniform sampler2D engraved, bandLevels, paperGrain;
uniform vec4 rows[8];
uniform vec4 plot; // left, right, baseline, maximum bar height
uniform float scoreOpacity, beatCount, scoreBottom;
out vec4 color;

const vec3 ink = vec3(.125,.241,.284);
const vec3 slate = vec3(.275,.405,.432);
const vec3 brass = vec3(.66,.388,.164);
const vec3 ice = vec3(.924,.952,.931);

float seed(uint x) {
    x = x * 747796405u + 2891336453u;
    x = ((x >> ((x >> 28u) + 4u)) ^ x) * 277803737u;
    return float((x >> 22u) ^ x) / 4294967295.;
}
float box(vec2 p, vec2 halfSize, float radius) {
    vec2 q = abs(p) - halfSize + radius;
    return length(max(q,0.)) + min(max(q.x,q.y),0.) - radius;
}
float cover(float distance, float aa) { return 1. - smoothstep(-aa,aa,distance); }
float segment(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b-a;
    return length(p-a-ab*clamp(dot(p-a,ab)/dot(ab,ab),0.,1.));
}
void stroke(inout vec3 c, vec2 p, vec2 a, vec2 b, float width, vec3 pigment, float aa) {
    c = mix(c,pigment,cover(segment(p,a,b)-width,aa));
}

vec4 chart(vec2 p, float aa) {
    float tooth = texture(paperGrain,p/438.+vec2(.27,.61)).r-.5;
    float fiber = texture(paperGrain,p/98.+vec2(.31,.17)).r-.5;
    vec3 c = mix(vec3(.873,.924,.918),vec3(.929,.942,.902),.43+.28*sin(p.x*.0015));
    c += vec3(.15,.13,.11)*tooth + vec3(.058)*fiber;
    float alpha = .66*mix(.85,1.,smoothstep(0.,86.,min(p.x,1920.-p.x)));
    float above = plot.z-p.y;
    if (p.x >= 67. && p.x <= 1851.)
        c = mix(c,slate,.64*cover(abs(p.y-scoreBottom-1.)-.55,aa));
    if (p.x < plot.x || p.x >= plot.y) return vec4(c,alpha);
    c = mix(c,vec3(.64,.78,.80),.09*exp(-abs(above)/59.));
    c = mix(c,slate,.48*cover(abs(above)-.52,aa));
    if (above < -aa || above > plot.w+6.) return vec4(c,alpha);

    int n = textureSize(bandLevels,0).x;
    float width = (plot.y-plot.x)/float(n);
    float along = (p.x-plot.x)/width;
    int band = int(floor(along));
    float value = texelFetch(bandLevels,ivec2(band,0),0).r;
    float h = value*plot.w;
    float x = (fract(along)-.5)*width;
    float halfBar = width*.447;
    float live = smoothstep(.50,3.7,h);
    if (live <= 0. || above > h+5.) return vec4(c,alpha);
    float body = box(vec2(x,above-h*.5),vec2(halfBar,h*.5),min(1.65,h*.5));
    float wash = clamp(above/plot.w,0.,1.);
    vec3 pigment = mix(vec3(.365,.516,.548),vec3(.154,.309,.358),.26+.74*wash);
    pigment += tooth*.14 + fiber*.105 + .026*(.5-x/width);
    c = mix(c,pigment,.95*live*cover(body,aa));

    uint id = uint(band)*3u;
    float a = seed(id+1u), b = seed(id+2u), d = seed(id+3u);
    float u = clamp(x/halfBar,-1.,1.);
    float shoulder = (u-mix(-.64,.64,a)) / (.45+.32*d);
    float frost = smoothstep(1.,13.,h);
    float top = h+frost*(.6+(1.-u*u)*(.55+.8*b)+(1.+1.75*d)*exp(-shoulder*shoulder)+(a-.5)*u);
    float foot = h-frost*(1.10+1.2*b+.62*(1.-u*u));
    float halfSnow = max(.02,.5*(top-foot));
    float cap = box(vec2(x,above-(top+foot)*.5),vec2(halfBar*.99,halfSnow),min(1.26,halfSnow));
    float edge = cover(cap-.54,aa);
    alpha = mix(alpha,.97,live*max(cover(body,aa),edge*frost));
    c = mix(c,vec3(.382,.515,.539),.70*edge*live*frost);
    vec3 snow = mix(vec3(.75,.832,.84),vec3(.982,.971,.903),smoothstep(foot,top,above));
    c = mix(c,snow+fiber*.10,cover(cap,aa)*live*frost);
    return vec4(c,alpha);
}

void metronome(inout vec3 c, vec2 p, float aa) {
    // Local origin at the centre of the engraved instrument.
    vec2 markPos = p;
    p /= 1.13;
    vec2 pivot = vec2(0.,13.);
    float phase = fract(beatCount);
    float click = exp(-10.*phase);
    float angle = -.62*cos(3.14159265*beatCount);
    vec2 arm = vec2(sin(angle),-cos(angle)), normal = vec2(-arm.y,arm.x);
    float shellWidth = mix(7.,19.,clamp((p.y+18.)/35.,0.,1.));
    float shell = max(abs(p.x)-shellWidth,max(-18.-p.y,p.y-17.));
    c = mix(c,ink,cover(shell-.35,aa));
    c = mix(c,mix(vec3(.65,.753,.737),vec3(.80,.850,.806),clamp((p.y+18.)/36.,0.,1.)),
            cover(shell+1.45,aa));
    stroke(c,p,vec2(-18.,19.),vec2(18.,19.),1.2,ink,aa);
    stroke(c,p,vec2(0.,-13.),vec2(0.,6.),.65,slate,aa);
    for(int k=-1;k<=1;k+=2) {
        vec2 tip = pivot+vec2(float(k)*sin(.62),-cos(.62))*39.;
        stroke(c,p,tip-vec2(float(k)*1.8,1.6),tip+vec2(float(k)*1.8,-1.6),.85,slate,aa);
        float struck = step(0.,float(k)*(-cos(3.14159265*floor(beatCount))));
        c = mix(c,brass,.35*click*struck*exp(-dot(p-tip,p-tip)/13.));
    }
    stroke(c,p,pivot,pivot+arm*35.5,1.55,ink,aa);
    stroke(c,p,pivot+arm*4.,pivot+arm*34.5,.57,vec3(.84,.691,.441),aa);
    vec2 offset = p-(pivot+arm*25.);
    float weight = box(vec2(dot(offset,normal),dot(offset,arm)),vec2(3.8,4.3),.85);
    c = mix(c,ink,cover(weight-.8,aa));
    c = mix(c,mix(brass,vec3(.93,.763,.479),click*.55),cover(weight+.3,aa));
    c = mix(c,ink,cover(length(p-pivot)-3.6,aa));
    c = mix(c,vec3(.82,.675,.451),cover(length(p-pivot)-1.65,aa));

    int current = int(mod(floor(beatCount),4.));
    for(int i=0;i<4;i++) {
        vec2 v = markPos-vec2(43.+17.*float(i),1.);
        float edge = i==0 ? (abs(v.x)+abs(v.y))*.7071-4.15 : length(v)-4.15;
        c = mix(c,slate,.85*cover(edge,aa));
        c = mix(c,ice,cover(edge+1.35,aa));
        if(i==current) {
            c = mix(c,brass,cover(edge-.45-.75*click,aa));
            c = mix(c,vec3(.94,.788,.516),.80*click*cover(edge+1.6,aa));
        }
    }
}

void main() {
    vec2 p = vec2(uv.x*1920.,(1.-uv.y)*1080.);
    float aa = max(.55,fwidth(p.y)*.55);
    if (p.y >= scoreBottom && p.y < 1005.) {
        color = chart(p,aa);
    } else {
        float sy = p.y, reveal = 1.;
        if (p.y < rows[0].x) {
            float headerTop = rows[0].x-105.;
            sy = p.y<headerTop ? p.y*372./headerTop : 477.+p.y-rows[0].x;
        } else if (p.y < scoreBottom) {
            for(int i=0;i<8;i++) {
                vec4 row = rows[i];
                if(row.y>.001 && p.y>=row.x && p.y<row.x+row.y) {
                    sy = row.z+(p.y-row.x)*row.w/row.y;
                    reveal = smoothstep(.10,.68,row.y/row.w);
                    break;
                }
            }
        }
        float v = 1.-sy/1080.;
        color = texture(engraved,vec2(uv.x,v));
        if(reveal<1.) color.rgb = mix(texture(engraved,vec2(.027,v)).rgb,color.rgb,reveal);
        vec2 local = p-vec2(467.,rows[0].x-32.);
        if(local.x>=-30. && local.x<=105. && abs(local.y)<33.) metronome(color.rgb,local,aa);
        // Pale paper transmits the garden while darker engraving retains its weight.
        float pigment = 1. - smoothstep(.47,.87,dot(color.rgb,vec3(.21,.72,.07)));
        color.a *= mix(1.,mix(.68,1.,pigment),smoothstep(367.,426.,sy));
    }
    color.a *= scoreOpacity;
}
