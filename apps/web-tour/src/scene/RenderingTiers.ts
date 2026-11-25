import { createImageQualityControls } from "./ImageQuality";
import { DefaultRenderingPipeline, ImageProcessingConfiguration, Scene, Camera, ShadowGenerator, Color3, HemisphericLight, DirectionalLight } from "@babylonjs/core";
import daylight from "../../../../content/scene-data/hero-street.daylight.json";
import finish from "../../../../content/scene-data/hero-street.finish-lighting.json";

export function configureRendering(scene: Scene, camera: Camera, tier: string) {
  const pipeline = new DefaultRenderingPipeline("desktop-quality", true, scene, [camera]);
  const imageQuality = createImageQualityControls(scene,camera,pipeline,tier);
  function apply(headset: boolean) {
    pipeline.fxaaEnabled = !headset;
    pipeline.bloomEnabled = false;
    pipeline.depthOfFieldEnabled = false;
    pipeline.imageProcessingEnabled = !headset;
    const image = scene.imageProcessingConfiguration;
    image.applyByPostProcess = !headset;
    image.toneMappingEnabled = true;
    image.toneMappingType = ImageProcessingConfiguration.TONEMAPPING_ACES;
    image.exposure = finish.exposure;
    image.contrast = finish.contrast;
    image.vignetteEnabled = !headset && tier === "cinematic";
    image.vignetteWeight = .15;
    scene.fogDensity = finish.fogDensity;
    const sky = scene.getLightByName("skyLight");
    if (sky) sky.intensity = finish.skyFillIntensity;
    // One shared calibration across the tour; reuse the existing light count,
    // irradiance maps and contact-shadow pass rather than adding fill lights.
    if (sky instanceof HemisphericLight) {
      sky.diffuse = Color3.FromHexString(finish.peopleSkyColor);
      sky.groundColor = Color3.FromHexString(finish.peopleGroundColor);
    }
    const peopleSun = scene.getLightByName("lowGoldSun");
    if (peopleSun instanceof DirectionalLight) peopleSun.diffuse = Color3.FromHexString(finish.peopleSunColor);
    const shadowMapSize = headset || tier === "performance" ? 1024 : 2048;
    const shadows = scene.getLightByName("lowGoldSun")?.getShadowGenerator();
    const softShadows = !headset && tier === "cinematic";
    if (shadows instanceof ShadowGenerator) {
      if (shadows.mapSize !== shadowMapSize) shadows.mapSize = shadowMapSize;
      shadows.usePercentageCloserFiltering = !softShadows;
      shadows.useContactHardeningShadow = softShadows;
      shadows.contactHardeningLightSizeUVRatio = .015;
    }
    scene.metadata.rendering = {
      tier: headset ? "headset" : tier,
      antialiasing: headset ? "XR framebuffer" : pipeline.samples > 1 ? "MSAA4 + FXAA" : "FXAA",
      toneMapping: "ACES", exposure: image.exposure, contrast: image.contrast,
      shadowMapSize, shadowFilter: softShadows ? "PCSS" : "PCF",
      daylightProfile: daylight.id, indirectLightGain: daylight.indirectLightGain,
      finishLighting: scene.metadata.finalLighting ?? {profile:finish.id},
      textureTrial: scene.metadata.textureTrial ?? null
    };
    imageQuality.apply(headset);
  }
  apply(tier === "headset");
  return { setHeadset: apply };
}
