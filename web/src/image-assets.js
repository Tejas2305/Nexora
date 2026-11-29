export const FALLBACK_IMAGE = "/assets/catalogue-fallback.webp";

export function imageSource(source) {
  return typeof source === "string" && source.trim() ? source.trim() : FALLBACK_IMAGE;
}

export function resolveProductImage(modelKey, assetSources, fileExists) {
  const image = `/assets/products/${modelKey}.photo.webp`;
  const status = assetSources[modelKey];
  return status?.includes("photograph") && fileExists(image)
    ? { image, image_status: status }
    : {
        image: FALLBACK_IMAGE,
        image_status: "Fallback — product photograph not mapped or missing",
      };
}

export function resolveCategoryImage(products) {
  return (
    products.find((product) => product.image && product.image !== FALLBACK_IMAGE)?.image ||
    FALLBACK_IMAGE
  );
}
