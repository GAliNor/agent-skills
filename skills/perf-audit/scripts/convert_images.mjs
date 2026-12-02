#!/usr/bin/env node
// Convert images to WebP next to the originals, with resize, and print before/after sizes.
//
//   node convert_images.mjs --tools <dir with sharp installed> [--width 1600] [--quality 78] [--lossless] FILE...
//
// sharp is loaded from --tools so the project gets no new dependency:
//   npm install --prefix <OUT>/tools sharp
// Use lossy (default) for photos, --lossless for logos, UI graphics and flat illustrations.
// The originals are kept: update every reference to the new .webp first, then move the originals
// to _to_delete/ only after the user approves.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const opt = (name, fallback) => {
  const i = args.indexOf(name);
  if (i === -1) return fallback;
  const [value] = args.splice(i, 2).slice(1);
  return value;
};
const flag = (name) => {
  const i = args.indexOf(name);
  if (i !== -1) args.splice(i, 1);
  return i !== -1;
};
const tools = opt('--tools');
const width = Number(opt('--width', 1600));
const quality = Number(opt('--quality', 78));
const lossless = flag('--lossless');
if (!tools || !args.length) {
  console.error('usage: node convert_images.mjs --tools DIR [--width N] [--quality N] [--lossless] FILE...');
  process.exit(1);
}
const sharp = createRequire(path.resolve(tools, 'package.json'))('sharp');

let before = 0;
let after = 0;
for (const file of args) {
  if (!/\.(png|jpe?g|gif|tiff?)$/i.test(file)) {
    console.log(`skip  ${file} (not png/jpg/gif/tiff)`);
    continue;
  }
  const out = file.replace(/\.[^.]+$/, '.webp');
  if (fs.existsSync(out)) {
    console.log(`skip  ${file} (${out} exists)`);
    continue;
  }
  const info = await sharp(file, { animated: /\.gif$/i.test(file) })
    .resize({ width, withoutEnlargement: true })
    .webp(lossless ? { lossless: true, effort: 6 } : { quality, effort: 6 })
    .toFile(out);
  const b = fs.statSync(file).size;
  before += b;
  after += info.size;
  console.log(`${(b / 1024).toFixed(0).padStart(7)} KB -> ${(info.size / 1024).toFixed(0).padStart(6)} KB  ${info.width}x${info.height}  ${out}`);
}
console.log(`total ${(before / 1024).toFixed(0)} KB -> ${(after / 1024).toFixed(0)} KB`);
