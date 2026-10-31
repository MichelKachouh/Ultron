VARYING float instanceLevel;
VARYING vec3 pathData;
void MAIN() {
    vec3 tint = pathData.x < .5 ? secondary.rgb : pathData.x < 1.5 ? energy.rgb : pathData.x < 2.5 ? secondary.rgb : highlight.rgb;
    float power = pathData.x < .5 ? .25 : pathData.x < 1.5 ? 3.0 : pathData.x < 2.5 ? 1.7 : 7.0;
    // A moving head traverses each real segment; a coherent radial wave links paths.
    float head = pow(max(0.0,cos(UV0.x*6.283-phase*3.6+pathData.z*2.0)),14.0);
    float wave = pow(max(0.0,cos(pathData.y*10.0-phase*2.4*flowDirection)),8.0);
    BASE_COLOR = vec4(tint*.12,1.0);
    METALNESS = .35;
    ROUGHNESS = .42;
    // Retain dim seeded paths: squaring the already dark instance levels hid
    // most of the inherited circuitry behind the brighter panel assemblies.
    EMISSIVE_COLOR = tint*power*sqrt(instanceLevel)*dim*(.85+head*.8+wave*.9+audioLevel*.55);
}
