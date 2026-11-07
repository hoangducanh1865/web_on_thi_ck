// Model output may contain $...$. KaTeX JavaScript loads only when such text appears.
const escapeHtml = (text) =>
  text.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

export async function mathText(text) {
  if (!text.includes('$')) return escapeHtml(text);
  const { default: katex } = await import('katex');
  return text
    .split(/(\$[^$\n]+\$)/g)
    .map((part) =>
      /^\$[^$]+\$$/.test(part)
        ? katex.renderToString(part.slice(1, -1), { throwOnError: false, output: 'html', strict: false })
        : escapeHtml(part),
    )
    .join('');
}
