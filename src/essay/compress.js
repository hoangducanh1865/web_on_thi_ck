// Shrink a submission below Vercel's 4.5 MB function body limit before upload.
// Gemini accepts PNG, JPEG, WEBP, HEIC, HEIF and PDF; everything decodable becomes JPEG.
const MAX_TOTAL = 4_300_000;
const MAX_FILES = 8;
const PASSES = [
  [2000, 0.82],
  [1600, 0.75],
  [1280, 0.7],
  [1024, 0.6],
];
const HEIC = /\.(heic|heif)$/i;

export class UploadError extends Error {}

const isHeic = (file) => /image\/hei[cf]/.test(file.type) || HEIC.test(file.name);

async function decode(file) {
  try {
    return await createImageBitmap(file);
  } catch {
    return null; // Chrome and Firefox cannot decode HEIC; Safari can.
  }
}

async function toJpeg(bitmap, maxSide, quality) {
  const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  return new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', quality));
}

const jpegName = (name) => name.replace(/\.[^.]+$/, '') + '.jpg';

export async function fitForUpload(files) {
  if (files.length > MAX_FILES) throw new UploadError(`Tối đa ${MAX_FILES} tệp cho mỗi lần nộp.`);
  const fixed = []; // sent untouched: PDF, and HEIC this browser cannot decode
  const images = [];
  for (const file of files) {
    if (file.type === 'application/pdf') {
      fixed.push({ blob: file, name: file.name });
      continue;
    }
    const bitmap = await decode(file);
    if (bitmap) images.push({ bitmap, name: jpegName(file.name) });
    else if (isHeic(file)) fixed.push({ blob: new Blob([file], { type: 'image/heic' }), name: file.name });
    else throw new UploadError(`Không đọc được tệp ${file.name}. Hãy dùng ảnh JPG, PNG, HEIC hoặc PDF.`);
  }
  const fixedSize = fixed.reduce((sum, f) => sum + f.blob.size, 0);
  if (fixedSize > MAX_TOTAL) {
    throw new UploadError('PDF hoặc ảnh HEIC quá lớn (tối đa 4.3 MB). Hãy chụp ảnh JPG từng trang rồi nộp lại.');
  }
  for (const [side, quality] of PASSES) {
    const blobs = await Promise.all(images.map((i) => toJpeg(i.bitmap, side, quality)));
    const total = fixedSize + blobs.reduce((sum, b) => sum + b.size, 0);
    if (total <= MAX_TOTAL) return [...fixed, ...images.map((image, k) => ({ blob: blobs[k], name: image.name }))];
  }
  throw new UploadError('Bài nộp vẫn quá lớn sau khi nén. Hãy nộp ít trang hơn.');
}
