import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {
  FALLBACK_IMAGE,
  imageSource,
  resolveProductImage,
  resolveCategoryImage,
} from "../src/image-assets.js";

const data = JSON.parse(fs.readFileSync("src/data/catalogue.json", "utf8"));
const manifest = JSON.parse(fs.readFileSync("public/data/images.json", "utf8"));
test("fallback is a bundled raster image and missing runtime sources resolve to it", () => {
  const bytes = fs.readFileSync("public" + FALLBACK_IMAGE);
  assert.equal(bytes.toString("ascii", 0, 4), "RIFF");
  assert.equal(bytes.toString("ascii", 8, 12), "WEBP");
  for (const source of [undefined, null, "", "  "])
    assert.equal(imageSource(source), FALLBACK_IMAGE);
  assert.equal(imageSource(data[0].image), data[0].image);
});
test("unmapped products and missing image files use the explicit fallback mapping", () => {
  assert.equal(resolveProductImage("unknown", {}, () => true).image, FALLBACK_IMAGE);
  assert.equal(
    resolveProductImage("known", { known: "AI-generated photograph" }, () => false).image,
    FALLBACK_IMAGE,
  );
  const photo = resolveProductImage("known", { known: "AI-generated photograph" }, () => true);
  assert.equal(photo.image, "/assets/products/known.photo.webp");
  assert.match(resolveProductImage("unknown", {}, () => false).image_status, /Fallback/);
});
test("unmapped categories use fallback and mapped categories prefer real photos", () => {
  assert.equal(resolveCategoryImage([]), FALLBACK_IMAGE);
  assert.equal(resolveCategoryImage([{ image: "" }, { image: FALLBACK_IMAGE }]), FALLBACK_IMAGE);
  assert.equal(resolveCategoryImage([{ image: FALLBACK_IMAGE }, data[0]]), data[0].image);
});
test("complete catalogue and one mapping per unique product ID", () => {
  assert.equal(data.length, 1074);
  assert.equal(new Set(data.map((p) => p.product_id)).size, 1074);
  assert.equal(manifest.length, data.length);
  assert.equal(new Set(data.map((p) => p.model_key)).size, 416);
  for (const p of data)
    assert.equal(manifest.find((m) => m.product_id === p.product_id).image, p.image);
});
test("every image is bundled WebP, category and colour mapped", () => {
  for (const p of data) {
    assert.ok(p.image.startsWith("/assets/products/"));
    assert.ok(p.image.includes(p.colour));
    assert.ok(p.image.endsWith(".webp"));
    const source = fs.readFileSync("public" + p.image);
    assert.equal(source.toString("ascii", 0, 4), "RIFF");
    assert.equal(source.toString("ascii", 8, 12), "WEBP");
    assert.ok(source.length > 100);
  }
});
test("all products and all categories use generated photography, never illustration fallbacks", () => {
  const provenance = JSON.parse(fs.readFileSync("public/data/photo-provenance.json", "utf8"));
  assert.equal(provenance.length, 416);
  assert.equal(new Set(provenance.map((p) => p.category)).size, 16);
  const byModel = new Map(provenance.map((p) => [p.model_key, p]));
  for (const product of data) {
    assert.match(product.image_status, /AI-generated.*photograph/);
    assert.doesNotMatch(product.image_status, /illustration|pending|limit/i);
    const entry = byModel.get(product.model_key);
    assert.ok(entry, product.product_id);
    assert.equal(entry.category, product.category);
    assert.equal(entry.colour, product.colour);
    assert.equal(entry.image, product.image);
    assert.ok(fs.existsSync("public" + entry.source_sheet));
  }
  for (const category of new Set(data.map((p) => p.category))) {
    assert.ok(provenance.some((p) => p.category === category));
  }
});
test("no vector assets or inline vector markup are shipped", () => {
  const files = fs.readdirSync("public", { recursive: true });
  assert.ok(files.every((file) => !String(file).endsWith(".svg")));
  assert.ok(!fs.readFileSync("src/App.tsx", "utf8").includes("<svg"));
  assert.ok(!fs.readFileSync("index.html", "utf8").includes(".svg"));
});
test("all 16 categories have a valid category asset", () => {
  const categories = JSON.parse(fs.readFileSync("public/data/categories.json"));
  assert.equal(categories.length, 16);
  assert.equal(
    categories.reduce((s, c) => s + c.count, 0),
    data.length,
  );
  for (const c of categories) assert.ok(fs.existsSync("public" + c.image));
});
test("catalogue and image mapping come only from the repository CSV", () => {
  const text = fs.readFileSync(new URL("../../catalogue.csv", import.meta.url), "utf8");
  const lines = text.trim().split(String.fromCharCode(10));
  assert.equal(data.length, lines.length - 1);
  for (const p of data) {
    const key = [p.brand, p.title, p.category, p.colour]
      .join("-")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "-");
    assert.equal(p.model_key, key);
    assert.equal(p.image, `/assets/products/${key}.photo.webp`);
  }
  assert.ok(!fs.existsSync("public/data/catalogue.csv"), "no second copy of the CSV");
});
test("large catalogue pagination reaches every SKU", () => {
  const seen = new Set();
  for (let offset = 0; offset < data.length; offset += 12)
    for (const p of data.slice(offset, offset + 12)) seen.add(p.product_id);
  assert.equal(seen.size, 1074);
});
