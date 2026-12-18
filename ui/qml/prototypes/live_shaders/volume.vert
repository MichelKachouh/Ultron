VARYING float instanceLevel;
VARYING vec3 pathData;
void MAIN() {
    instanceLevel = INSTANCE_COLOR.r;
    pathData = INSTANCE_DATA.xyz;
}
