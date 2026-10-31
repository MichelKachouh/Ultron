VARYING float instanceLevel;
void MAIN() {
    BASE_COLOR = vec4(tint.rgb * 0.12, 1.0);
    METALNESS = 0.35;
    ROUGHNESS = 0.42;
    EMISSIVE_COLOR = tint.rgb * power * pow(instanceLevel, 2.0);
}
