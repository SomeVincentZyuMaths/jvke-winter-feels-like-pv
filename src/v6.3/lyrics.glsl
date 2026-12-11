// -- type.vert
uniform vec2 center, extent, focus;
uniform float depth;
out vec2 uv;
void main() {
    const vec2 corners[4] = vec2[4](vec2(0,0),vec2(1,0),vec2(0,1),vec2(1,1));
    uv = corners[gl_VertexID];
    vec2 fromAxis = center - focus + (uv - .5) * extent;
    const float nearZ = .008, farZ = 12.;
    float zClip = ((farZ + nearZ) * depth - 2. * farZ * nearZ) / (farZ - nearZ);
    gl_Position = vec4(fromAxis / vec2(960., -540.), zClip, depth);
}

// -- type.frag
uniform sampler2D mask;
uniform vec3 ink;
uniform vec2 texel;
uniform vec2 center, extent, focus;
uniform float depth;
uniform float opacity, speed;
uniform vec2 wordRange;
uniform float wordPhase;
uniform float viewportHeight, headerY;
in vec2 uv;
out vec4 color;
void main() {
    vec2 glyph=texture(mask,uv).rg;
    if(speed>.02) {
        // During the pass earlier silhouettes were smaller around this same axis.
        vec2 fromAxis = center - focus + (uv - .5) * extent;
        float shutter = min(.10, 22. * depth / max(length(fromAxis), 1.));
        vec2 slip = fromAxis / extent * shutter * speed * speed;
        glyph=.54*glyph+.23*texture(mask,uv+.32*slip).rg+
              .15*texture(mask,uv+.67*slip).rg+.08*texture(mask,uv+slip).rg;
    }
    float a=glyph.r;
    vec2 kernel=texel*2.;
    float side=max(max(texture(mask,uv+vec2(kernel.x,0)).r,texture(mask,uv-vec2(kernel.x,0)).r),
                   max(texture(mask,uv+vec2(0,kernel.y)).r,texture(mask,uv-vec2(0,kernel.y)).r));
    float halo=max(0., side-a)*.50;
    float alpha=a+halo*(1.-a);
    vec3 premul=ink*a+vec3(.86,.92,.94)*halo*(1.-a);
    if (wordPhase>=0. && uv.x>=wordRange.x && uv.x<wordRange.y) {
        float line=glyph.g;
        float shadow=texture(mask,uv-texel*vec2(.9,3.2)).g*.32;
        float local=(uv.x-wordRange.x)/max(wordRange.y-wordRange.x,.0001);
        float glint=1.-smoothstep(.04,.34,abs(local-mix(-.15,1.15,wordPhase)));
        vec3 warm=mix(vec3(.997,.939,.785),vec3(1.,.986,.914),glint*.84);
        float border=max(0.,line-a);
        float shade=shadow*(1.-line);
        alpha=line+shade;
        premul=warm*a+vec3(.135,.223,.253)*border+vec3(.126,.232,.287)*shade;
    }
    float y = 1080. * (1. - gl_FragCoord.y / viewportHeight);
    float visibility = 1. - smoothstep(headerY - 95., headerY + 68., y);
    color=vec4(premul/max(alpha,.0001),alpha*opacity*visibility);
}
