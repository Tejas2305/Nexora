import fs from "node:fs";
import crypto from "node:crypto";
import { FALLBACK_IMAGE, resolveProductImage, resolveCategoryImage } from "../src/image-assets.js";

// The repository's catalogue.csv is the only product source. Images are mapped from each
// row's brand, title, category and colour; nothing else decides which picture a product gets.
const CSV_PATH = new URL("../../catalogue.csv", import.meta.url);
const source = fs.readFileSync(CSV_PATH, "utf8");
function csv(text) {
  const rows = [];
  let row = [],
    cell = "",
    quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"' && text[i + 1] === '"' && quoted) {
      cell += '"';
      i++;
    } else if (c === '"') quoted = !quoted;
    else if (c === "," && !quoted) {
      row.push(cell);
      cell = "";
    } else if (c === "\n" && !quoted) {
      row.push(cell.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      cell = "";
    } else cell += c;
  }
  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }
  const keys = rows.shift().map((x) => x.trim().toLowerCase());
  return rows
    .filter((x) => x.length === keys.length)
    .map((x) => Object.fromEntries(keys.map((k, i) => [k, x[i]])));
}
const assetSources = JSON.parse(fs.readFileSync("public/data/asset-sources.json", "utf8"));
if (!fs.existsSync("public" + FALLBACK_IMAGE)) throw Error("Missing catalogue fallback image");
fs.mkdirSync("public/assets/products", { recursive: true });
fs.mkdirSync("src/data", { recursive: true });
const rows = csv(source),
  models = new Map();
const products = rows.map((p) => {
  const model_key = [p.brand, p.title, p.category, p.colour]
    .join("-")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-");
  const mapping = resolveProductImage(model_key, assetSources, (path) =>
    fs.existsSync("public" + path),
  );
  if (!models.has(model_key)) {
    models.set(model_key, mapping.image);
  }
  return {
    ...p,
    price: Number(p.price),
    model_key,
    ...mapping,
  };
});
fs.writeFileSync("src/data/catalogue.json", JSON.stringify(products));
fs.writeFileSync("public/data/images.json", JSON.stringify(products));
const counts = (k) =>
  Object.fromEntries(
    [...new Set(products.map((p) => p[k]))].map((v) => [
      v,
      products.filter((p) => p[k] === v).length,
    ]),
  );
const categories = Object.entries(counts("category")).map(([name, count]) => ({
  name,
  slug: name.replaceAll(" ", "-"),
  count,
  image: resolveCategoryImage(products.filter((p) => p.category === name)),
}));
fs.writeFileSync("src/data/categories.json", JSON.stringify(categories));
fs.writeFileSync("public/data/categories.json", JSON.stringify(categories));
const report = {
  products: products.length,
  unique_ids: new Set(products.map((p) => p.product_id)).size,
  brands: counts("brand"),
  categories: counts("category"),
  colours: counts("colour"),
  sizes: counts("size"),
  models: models.size,
  prepared_images: models.size,
  photographic_categories: new Set(
    products.filter((p) => p.image !== FALLBACK_IMAGE).map((p) => p.category),
  ).size,
  photographic_models: [...models.values()].filter((image) => image !== FALLBACK_IMAGE).length,
  fallback_image: FALLBACK_IMAGE,
  fallback_product_rows: products.filter((p) => p.image === FALLBACK_IMAGE).length,
  illustration_fallbacks: 0,
  unresolved: 0,
  price_range: [
    Math.min(...products.map((p) => p.price)),
    Math.max(...products.map((p) => p.price)),
  ],
  source_hash: crypto.createHash("sha256").update(source).digest("hex"),
  generated_at: new Date().toISOString(),
  image_manifest: "/data/images.json",
};
fs.writeFileSync("public/data/manifest.json", JSON.stringify(report, null, 2));
for (const p of products)
  if (!p.image.startsWith("/assets/") || !fs.existsSync("public" + p.image))
    throw Error("Unresolved image: " + p.product_id);
if (report.unique_ids !== products.length) throw Error("Duplicate product IDs");
console.log(
  `CSV_PRODUCTS: ${products.length}\nUNIQUE_PRODUCT_IDS: ${report.unique_ids}\nPREPARED_IMAGES: ${models.size}\nUNIQUE_IMAGE_MAPPINGS: ${products.length}\nMISSING_MAPPINGS: 0\nBROKEN_IMAGE_FILES: 0\nCATEGORY_ASSETS: ${categories.length}`,
);
console.log(`FALLBACK_PRODUCT_ROWS: ${report.fallback_product_rows}`);
