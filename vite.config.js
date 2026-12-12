import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';

// Hash of the compiled content (build_content.mjs runs before Vite). Data URLs carry it as
// ?v=, so a deploy with new content gets new URLs and browsers never reuse a stale copy.
function dataVersion() {
  const dir = fileURLToPath(new URL('public/data', import.meta.url));
  const hash = createHash('sha256');
  try {
    for (const name of readdirSync(dir, { recursive: true }).sort()) {
      const file = path.join(dir, name);
      if (statSync(file).isFile()) hash.update(name).update(readFileSync(file));
    }
  } catch {
    return 'dev';
  }
  return hash.digest('hex').slice(0, 12);
}

// KaTeX ships woff2, woff and ttf; every browser we target loads woff2.
const katexWoff2Only = {
  name: 'katex-woff2-only',
  enforce: 'pre',
  transform(code, id) {
    if (!id.includes('katex') || !id.split('?')[0].endsWith('.css')) return null;
    return code.replace(/,url\([^)]+\.woff\) format\("woff"\),url\([^)]+\.ttf\) format\("truetype"\)/g, '');
  },
};

export default defineConfig({
  oxc: { jsx: { runtime: 'automatic', importSource: 'preact' } },
  build: { target: 'es2020', assetsInlineLimit: 0 },
  define: { __DATA_VERSION__: JSON.stringify(dataVersion()) },
  plugins: [katexWoff2Only],
});
