// Pass instance luminance explicitly: emissiveFactor on PrincipledMaterial
// does not give our old alpha-derived instance colors the desired hierarchy.
VARYING float instanceLevel;
void MAIN() {
    instanceLevel = INSTANCE_COLOR.r;
}
