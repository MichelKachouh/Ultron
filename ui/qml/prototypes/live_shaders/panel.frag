VARYING float instanceLevel;
VARYING vec3 pathData;
// Etching lives on the actual depth-tested panel faces, not a screen overlay.
float stroke(float distance, float width) {
    float aa = max(fwidth(distance), 0.0005);
    return 1.0 - smoothstep(width-aa, width+aa, distance);
}
void MAIN() {
    vec2 p = UV0;
    float border = max(stroke(min(p.x, 1.0-p.x), 0.014),
                       stroke(min(p.y, 1.0-p.y), 0.018));
    vec2 grid = vec2(3.0, 6.0);
    vec2 index = floor(p*grid);
    vec2 cell = fract(p*grid);
    float seed = fract(sin(dot(index,vec2(12.9898,78.233))+instanceLevel*90.0)*43758.5453);
    float buses = stroke(abs(p.y-0.22),0.006) + stroke(abs(p.y-0.76),0.007);
    float lanes = stroke(abs(cell.x-0.25),0.025) * step(0.17,cell.y) * step(cell.y,0.78);
    float elbows = stroke(abs(cell.y-0.78),0.025) * step(0.25,cell.x) * step(cell.x,0.72);
    float pads = stroke(length((cell-vec2(0.25,0.22))*vec2(1.0,1.7)),0.07);
    float etch = border*.7 + buses*.55 + (lanes+elbows)*step(.3,seed)*.35 + pads*step(.7,seed)*2.0;
    float variation = 0.5 + 0.5*instanceLevel;
    BASE_COLOR = vec4(vec3(0.055,0.060,0.068) + energy.rgb*0.02,1.0);
    METALNESS = 0.32;
    ROUGHNESS = 0.4;
    float packet = pow(max(0.0,cos(p.x*6.283-phase*4.0+pathData.z)),10.0);
    float scan = pow(max(0.0,cos(p.y*6.283-phase*2.0*flowDirection)),16.0);
    EMISSIVE_COLOR = energy.rgb*etch*variation*dim*(.9+packet*2.5+scan+audioLevel);
}
