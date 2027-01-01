function array(base64) {
  const s = atob(base64),
    result = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) result[i] = s.charCodeAt(i);
  return result;
}
export function eyes(eye, canvases) {
  if (eye.codec !== "rgb-spans-v1") throw new Error("Unsupported image encoding");
  const { width: w, height: h } = eye,
    base = array(eye.base);
  const bg = new Uint8ClampedArray(w * h * 4);
  for (let j = 0, k = 0; j < base.length; j += 3, k += 4) {
    bg[k] = base[j];
    bg[k + 1] = base[j + 1];
    bg[k + 2] = base[j + 2];
    bg[k + 3] = 255;
  }
  return canvases.map((canvas) => {
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d", { alpha: false });
    const image = ctx.createImageData(w, h);
    return (entry) => {
      let bytes = array(entry);
      const pixels = image.data;
      pixels.set(bg);
      for (let p = 0; p < bytes.length; p += 6) {
        let offset = 4 * (bytes[p] + 256 * bytes[p + 1]);
        const stop = offset + bytes[p + 2] * 4;
        for (; offset < stop; offset += 4) {
          pixels[offset] = bytes[p + 3];
          pixels[offset + 1] = bytes[p + 4];
          pixels[offset + 2] = bytes[p + 5];
        }
      }
      ctx.putImageData(image, 0, 0);
      return new Uint32Array(pixels.buffer);
    };
  });
}
