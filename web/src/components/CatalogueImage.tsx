import { useState, type ImgHTMLAttributes } from "react";
import { FALLBACK_IMAGE, imageSource } from "../image-assets";

type Props = Omit<ImgHTMLAttributes<HTMLImageElement>, "src"> & { src?: string | null };

export function CatalogueImage({ src, ...props }: Props) {
  const source = imageSource(src);
  // Reset loading/error state when a quick-view size or product changes.
  return <ImageAttempt key={source} source={source} {...props} />;
}

function ImageAttempt({
  source,
  alt = "",
  onError,
  className = "",
  ...props
}: Omit<Props, "src"> & { source: string }) {
  const [useFallback, setUseFallback] = useState(source === FALLBACK_IMAGE);
  const [unavailable, setUnavailable] = useState(false);
  if (unavailable) {
    return (
      <span
        className={`${className} catalogue-image-unavailable`}
        role={alt ? "img" : undefined}
        aria-label={alt ? `${alt} — image unavailable` : undefined}
      >
        Image unavailable
      </span>
    );
  }
  return (
    <img
      {...props}
      className={className}
      src={useFallback ? FALLBACK_IMAGE : source}
      alt={useFallback && alt ? `${alt} — image unavailable` : alt}
      data-image-fallback={useFallback ? "true" : undefined}
      onError={(event) => {
        if (useFallback) setUnavailable(true);
        else setUseFallback(true);
        onError?.(event);
      }}
    />
  );
}
