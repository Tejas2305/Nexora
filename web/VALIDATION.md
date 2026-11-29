# Delivery validation

```text
CSV_PRODUCTS: 1074
UNIQUE_PRODUCT_IDS: 1074
PREPARED_PRODUCT_WEBP_ASSETS: 416
GENERATED_PHOTO_VARIANTS: 416 (1074 SKU rows, 16 categories)
RASTER_ILLUSTRATIONS: 0
GENERATED_PHOTO_SHEETS: 2 (28 base photos, plus existing editorial hero)
GENERATED_EDITORIAL_PHOTOGRAPHS: 1 (existing hero)
UNIQUE_IMAGE_MAPPINGS: 1074
MISSING_MAPPINGS: 0
BROKEN_IMAGE_FILES: 0 (file existence, WebP signature, and Pillow decoding)
PRODUCT_CARDS_RENDERED: 12 initial in source; browser count unverified
CATEGORY_ASSETS: 16 mapped raster category assets
BUILD_STATUS: PASS
TEST_SUITE: PASS (14 tests)
SHIPPED_VECTOR_ASSETS: 0
```

The build validates every local mapping, not just initially visible cards. Product card, quick view, committed panel, and cart all read the same `image` property on the corresponding catalogue row.

All 416 prepared WebP files were fully decoded with Pillow at 600 × 600 pixels. A contact sheet of the 12 newly photographed categories was visually inspected for recognizable products, complete crops, and colour assignments. There are zero superseded illustration files remaining in the product folder.

The preview tab was available, but its read-only image inspection returned `operation-unconfirmed`. Browser image decoding and rendered category/card counts therefore remain unverified; this is not treated as an app failure or a passing browser check. The full browser acceptance statement is intentionally withheld.

The Vite build reports an advisory warning for the catalogue-containing JavaScript chunk (approximately 155 kB gzip); the production build succeeds.

The additional generation succeeded. All 12 previously missing apparel/accessory categories now use locally cropped, colour-adapted generated photographs. All 416 product asset paths were changed to `.photo.webp`, ensuring existing browser sessions request the replacements rather than retaining cached illustrations. The old product illustrations were removed.

Photographic coverage means every catalogue row maps to generated **representative category photography**; it does not mean 416 independently generated, exact branded-product designs. Provenance is recorded for all models, and tests verify that the supplied catalogue still has full photographic coverage.

## Missing-image fallback addition

One generated category-neutral shopping-bag photograph is bundled at `/assets/catalogue-fallback.webp` (600 × 600 WebP). Missing build-time mappings/files and missing category images resolve to this explicit fallback. Runtime loading failures are handled across every catalogue-image surface, with a bounded retry that cannot loop if the fallback also fails.

Fallback-specific automated tests cover empty/absent image sources, unknown product mappings, missing product files, missing category mappings, and preferring real category photography. There are 14 tests in total. The current 1,074 products retain their original mapped photos; fallback usage is zero. Runtime browser error injection was not performed for this addition.
