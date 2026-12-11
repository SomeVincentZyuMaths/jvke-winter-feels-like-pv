// -- reflow.frag
in vec2 uv;
uniform sampler2D engraved;
// Destination top and height, followed by the source top and height.
uniform vec4 rows[8];
uniform float scoreOpacity;
out vec4 color;

void main() {
    float y = (1.0 - uv.y) * 1080.0;
    float sourceY = y, reveal = 1.0;
    if (y < rows[0].x) {
        float headerBottom = rows[0].x;
        float headerTop = headerBottom - 105.0;
        sourceY = y < headerTop ? y * 372.0 / headerTop : 477.0 + y - headerBottom;
    } else if (y < 994.0) {
        for (int i = 0; i < 8; i++) {
            vec4 row = rows[i];
            if (row.y > 0.001 && y >= row.x && y < row.x + row.y) {
                sourceY = row.z + (y - row.x) * row.w / row.y;
                reveal = smoothstep(.10, .68, row.y / row.w);
                break;
            }
        }
    }
    float v = 1.0 - sourceY / 1080.0;
    color = texture(engraved, vec2(uv.x, v));
    if (reveal < 1.0) {
        vec3 blankPaper = texture(engraved, vec2(.027, v)).rgb;
        color.rgb = mix(blankPaper, color.rgb, reveal);
    }
    color.a *= scoreOpacity;
}

// -- approach.vert
uniform vec2 center, extent, focus;
uniform float depth, verticalOffset;
out vec2 uv;
void main() {
    const vec2 corners[4] = vec2[4](vec2(0,0), vec2(1,0), vec2(0,1), vec2(1,1));
    uv = corners[gl_VertexID];
    vec2 axis = center - focus + (uv - .5) * extent;
    float z = (12.008 * depth - .192) / 11.992;
    vec2 screenCenter = vec2(0., .604 - verticalOffset / 540.);
    gl_Position = vec4(axis * vec2(.91/960., -.91/540.) + screenCenter * depth, z, depth);
}

// -- film.frag
in vec2 uv;
uniform sampler2D frame, grain;
uniform float moment;
out vec4 color;
void main() {
    vec2 q = vec2(uv.x, 1. - uv.y);
    vec3 rgb = texture(frame, q).rgb;
    ivec2 cell = ivec2(gl_FragCoord.xy) + ivec2(17, 37) * int(floor(moment * 18.));
    float g = texelFetch(grain, cell & ivec2(255), 0).r - .5;
    rgb *= 1. - .052 * smoothstep(.27, .68, length((q - .5) * vec2(1., .72)));
    rgb += g * .011;
    // Hold the printed sources at full contrast when playback stops.
    float fadeIn = smoothstep(0., 1.25, moment + .045);
    color = vec4(mix(vec3(.839, .886, .908), rgb, fadeIn), 1.);
}
