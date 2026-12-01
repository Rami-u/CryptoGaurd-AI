import { createHash } from 'node:crypto'
import { readFile, writeFile } from 'node:fs/promises'

// WebView2 loads HTML directly, with a 2 MB NavigateToString limit.
const htmlLimit = 2_000_000
const index = new URL('../dist/index.html', import.meta.url)
let html = await readFile(index, 'utf8')
const scriptTag = /<script\b[^>]*\bsrc="(\.\/assets\/[^"/]+\.js)"[^>]*><\/script>/
const styleTag = /<link\b[^>]*\bhref="(\.\/assets\/[^"/]+\.css)"[^>]*>/

const scriptMatch = html.match(scriptTag)
const styleMatch = html.match(styleTag)
if (!scriptMatch || !styleMatch) {
  throw new Error('Expected one Vite script and one stylesheet for the desktop build.')
}

const script = (await readFile(new URL(scriptMatch[1], index), 'utf8'))
  .replace(/\r\n?/g, '\n').replace(/<\/script/gi, '<\\/script')
const css = (await readFile(new URL(styleMatch[1], index), 'utf8')).replace(/<\/style/gi, '<\\/style')
const hash = createHash('sha256').update(script).digest('base64')
// PyWebView 6 resolves bridge promises through evaluate_js. The hash still pins the embedded script.
const policy = `default-src 'none'; script-src 'sha256-${hash}' 'unsafe-eval'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'`

html = html.replace(scriptTag, () => `<script type="module">${script}</script>`)
html = html.replace(styleTag, () => `<style>${css}</style>`)
html = html.replace('<head>', `<head>\n    <meta http-equiv="Content-Security-Policy" content="${policy}">`)

const size = Buffer.byteLength(html, 'utf8')
if (size > htmlLimit) throw new Error(`Desktop HTML is ${size} bytes. WebView2 allows up to ${htmlLimit}.`)
await writeFile(index, html, 'utf8')
console.log(`Embedded desktop UI in dist/index.html (${size.toLocaleString('en-US')} bytes).`)
