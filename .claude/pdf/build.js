#!/usr/bin/env node
// build — makes a PDF of each Markdown doc, beside the Markdown file
// Author: Pito Salas
// Open Source Under MIT license
//
// Renders the way the VS Code Markdown PDF extension does: its stylesheets,
// then markdown-pdf.css from this folder, its margins, header and footer, with
// the Mermaid diagrams drawn and the frontmatter left out. Needs that
// extension and Google Chrome installed.
//
// With no argument it builds every explainer in process/06-algorithms. An
// argument is a Markdown file, or a folder whose Markdown files are all built.
// Paths are read from where the command is run.
//
//   npm install                    once, in this folder (.claude/pdf)
//   npm run build                  every explainer
//   node .claude/pdf/build.js process/06-algorithms/show-radar.md
//   node .claude/pdf/build.js process/01-literate

const fs = require('fs');
const os = require('os');
const path = require('path');
const { pathToFileURL } = require('url');
const matter = require('gray-matter');
const hljs = require('highlight.js');
const markdownIt = require('markdown-it');
const puppeteer = require('puppeteer-core');

const EXPLAINERS_DIR = path.resolve(__dirname, '../../process/06-algorithms');
const REPO_CSS = path.resolve(__dirname, 'markdown-pdf.css');
const EXTENSIONS_DIR = path.join(os.homedir(), '.vscode/extensions');
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const MERMAID_JS = require.resolve('mermaid/dist/mermaid.min.js');
const HEADER =
  '<div style="font-size: 9px; margin-left: 1cm;"><span class="title"></span></div>' +
  '<div style="font-size: 9px; margin-left: auto; margin-right: 1cm;">DATE</div>';
const FOOTER =
  '<div style="font-size: 9px; margin: 0 auto;">' +
  '<span class="pageNumber"></span> / <span class="totalPages"></span></div>';

function escapeHtml(text) {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

function extensionDir() {
  const found = fs.readdirSync(EXTENSIONS_DIR)
    .filter(name => name.startsWith('yzane.markdown-pdf-')).sort();
  if (!found.length) {
    throw new Error(`Markdown PDF extension not found in ${EXTENSIONS_DIR}`);
  }
  return path.join(EXTENSIONS_DIR, found[found.length - 1]);
}

function styleTags() {
  const extension = extensionDir();
  const files = [
    path.join(extension, 'styles/markdown.css'),
    path.join(extension, 'node_modules/highlight.js/styles/github.css'),
    path.join(extension, 'styles/markdown-pdf.css'),
    REPO_CSS,
  ];
  return files.map(file => `<style>\n${fs.readFileSync(file, 'utf8')}\n</style>`)
    .join('\n');
}

function markdownRenderer() {
  const renderer = markdownIt({
    html: true,
    highlight(code, language) {
      const body = language && hljs.getLanguage(language)
        ? hljs.highlight(code, { language, ignoreIllegals: true }).value
        : escapeHtml(code);
      return `<pre class="hljs"><code><div>${body}</div></code></pre>`;
    },
  });
  const defaultFence = renderer.renderer.rules.fence;
  renderer.renderer.rules.fence = (tokens, index, ...rest) => {
    const token = tokens[index];
    if (token.info.trim() === 'mermaid') {
      return `<div class="mermaid">${escapeHtml(token.content)}</div>`;
    }
    return defaultFence(tokens, index, ...rest);
  };
  return renderer;
}

function pageHtml(sourcePath, renderer, styles) {
  const body = renderer.render(matter(fs.readFileSync(sourcePath, 'utf8')).content);
  const baseUrl = pathToFileURL(path.dirname(sourcePath)).href;
  return `<!DOCTYPE html><html><head>
<title>${path.basename(sourcePath, '.md')}</title>
<meta charset="UTF-8"><base href="${baseUrl}/">
${styles}<script src="${pathToFileURL(MERMAID_JS).href}"></script>
</head><body>
${body}
</body></html>`;
}

// Draws the diagrams in the page; returns what did not draw or load.
function drawDiagrams() {
  mermaid.initialize({ startOnLoad: false, theme: 'default' });
  return mermaid.run({ querySelector: 'div.mermaid' })
    .then(() => document.fonts.ready)
    .then(() => ({
      undrawn: document.querySelectorAll('div.mermaid:not(:has(svg))').length,
      missingImages: [...document.images]
        .filter(image => !image.naturalWidth).map(image => image.src),
    }));
}

async function buildPdf(browser, sourcePath, htmlPath, html) {
  fs.writeFileSync(htmlPath, html);
  const page = await browser.newPage();
  await page.goto(pathToFileURL(htmlPath).href, { waitUntil: 'networkidle0' });
  const { undrawn, missingImages } = await page.evaluate(drawDiagrams);
  if (undrawn || missingImages.length) {
    throw new Error(`${sourcePath}: ${undrawn} diagrams not drawn, ` +
      `images not loaded: ${missingImages.join(', ') || 'none'}`);
  }
  const pdfPath = sourcePath.replace(/\.md$/, '.pdf');
  await page.pdf({
    path: pdfPath,
    format: 'A4',
    printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: HEADER.replace('DATE', new Date().toISOString().slice(0, 10)),
    footerTemplate: FOOTER,
    margin: { top: '1.5cm', bottom: '1cm', left: '1cm', right: '1cm' },
  });
  await page.close();
  return pdfPath;
}

// The Markdown files of a folder, in name order; a file stands for itself.
function markdownFiles(target) {
  if (!fs.statSync(target).isDirectory()) {
    return [target];
  }
  return fs.readdirSync(target).filter(name => name.endsWith('.md')).sort()
    .map(name => path.join(target, name));
}

async function main() {
  const named = process.argv.slice(2).map(target => path.resolve(target));
  const sources = (named.length ? named : [EXPLAINERS_DIR]).flatMap(markdownFiles);
  const renderer = markdownRenderer();
  const styles = styleTags();
  const workDir = fs.mkdtempSync(path.join(os.tmpdir(), 'explainers-pdf-'));
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true });
  try {
    for (const sourcePath of sources) {
      const htmlPath = path.join(workDir, `${path.basename(sourcePath, '.md')}.html`);
      const html = pageHtml(sourcePath, renderer, styles);
      console.log(await buildPdf(browser, sourcePath, htmlPath, html));
    }
  } finally {
    await browser.close();
    fs.rmSync(workDir, { recursive: true });
  }
}

main().catch(error => {
  console.error(error.message);
  process.exit(1);
});
