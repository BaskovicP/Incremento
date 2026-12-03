// A 300 dpi full-page scan can exceed 32 MiB as RGBA before it is drawn.
export const PDF_IMAGE_CANVAS_BYTES = 64 * 1024 * 1024;
export const PDF_SNAPSHOT_MAX_PIXELS = 2_000_000;

// Bound backing pixels without changing CSS page geometry, text or highlights.
export function pdfCanvasPlan(viewport, pixelRatio, maxPixels = 8_000_000) {
  const {width, height} = viewport;
  if (![width, height].every(value => Number.isFinite(value) && value > 0)) {
    throw new RangeError('Invalid PDF page geometry');
  }
  const density = Number.isFinite(pixelRatio) && pixelRatio > 0 ? pixelRatio : 1;
  // Reserve rounding headroom for ceil(width * pixels) and ceil(height * pixels).
  const pixels = Math.min(density, 8192 / width, 8192 / height,
    Math.sqrt((maxPixels - 32768) / (width * height)));
  return {pixels, canvasWidth: Math.max(1, Math.ceil(width * pixels)),
    canvasHeight: Math.max(1, Math.ceil(height * pixels))};
}
