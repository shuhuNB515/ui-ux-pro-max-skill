#!/usr/bin/env node
/**
 * embed-tokens.cjs
 * Reads design-tokens.css and outputs embeddable inline CSS.
 * Use when generating standalone HTML files (infographics, slides, etc.)
 *
 * Usage:
 *   node embed-tokens.cjs           # Output full CSS
 *   node embed-tokens.cjs --minimal # Output only commonly used tokens
 *   node embed-tokens.cjs --style   # Wrap in <style> tags
 */

const fs = require('fs');
const path = require('path');

// Find project root (look for assets/design-tokens.css)
function findProjectRoot(startDir) {
  // Walk up until dirname stops changing: on Windows the root is 'C:\', so a
  // `dir !== '/'` guard never terminates.
  let dir = startDir;
  for (;;) {
    if (fs.existsSync(path.join(dir, 'assets', 'design-tokens.css'))) {
      return dir;
    }
    const parent = path.dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  return null;
}

// Minimal tokens commonly used in infographics/slides
const MINIMAL_TOKENS = [
  '--primitive-spacing-',
  '--primitive-fontSize-',
  '--primitive-fontWeight-',
  '--primitive-lineHeight-',
  '--primitive-radius-',
  '--primitive-shadow-glow-',
  '--primitive-gradient-',
  '--primitive-duration-',
  '--color-primary',
  '--color-secondary',
  '--color-accent',
  '--color-background',
  '--color-surface',
  '--color-foreground',
  '--color-border',
  '--typography-font-',
  '--card-',
];

function stripCssComments(css) {
  return css.replace(
    /"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\/\*[\s\S]*?(?:\*\/|$)/g,
    match => (match.startsWith('/*') ? '' : match)
  );
}

function extractTokens(css, minimal = false) {
  const cleaned = stripCssComments(css);
  // Extract :root blocks (non-consuming lookbehind handles minified `:root{...}:root{...}`)
  const rootBlocks = [];
  const rootRegex = /(?<=^|[\s},]):root\s*\{([^}]+)\}/g;
  let match;
  while ((match = rootRegex.exec(cleaned)) !== null) {
    rootBlocks.push(match[1]);
  }
  if (rootBlocks.length === 0) return '';

  const deduped = new Map();
  for (const body of rootBlocks) {
    const vars = body.match(/--[\w-]+:\s*[^;]+;/g) || [];
    for (const rawDecl of vars) {
      const colonIdx = rawDecl.indexOf(':');
      const name = rawDecl.slice(0, colonIdx).trim();
      const value = rawDecl.slice(colonIdx + 1, -1).trim();
      if (minimal && !MINIMAL_TOKENS.some(prefix => name.startsWith(prefix))) {
        continue;
      }
      // Keep the last cascade declaration for each custom property.
      if (deduped.has(name)) {
        deduped.delete(name);
      }
      deduped.set(name, `${name}: ${value};`);
    }
  }

  if (deduped.size === 0) return '';

  return `:root {\n  ${[...deduped.values()].join('\n  ')}\n}`;
}

function main() {
  const projectRoot = findProjectRoot(process.cwd());
  if (!projectRoot) {
    console.error('Error: Could not find assets/design-tokens.css');
    process.exit(1);
  }

  const tokensPath = path.join(projectRoot, 'assets', 'design-tokens.css');

  // Parse args
  const args = process.argv.slice(2);
  const minimal = args.includes('--minimal');
  const wrapStyle = args.includes('--style');

  try {
    const css = fs.readFileSync(tokensPath, 'utf-8');
    let output = extractTokens(css, minimal);

    if (wrapStyle) {
      output = `<style>\n/* Design Tokens (embedded for standalone HTML) */\n${output}\n</style>`;
    } else {
      output = `/* Design Tokens (embedded for standalone HTML) */\n${output}`;
    }

    console.log(output);
  } catch (err) {
    console.error(`Error reading tokens: ${err.message}`);
    process.exit(1);
  }
}

module.exports = {
  MINIMAL_TOKENS,
  findProjectRoot,
  stripCssComments,
  extractTokens,
};

if (require.main === module) {
  main();
}
