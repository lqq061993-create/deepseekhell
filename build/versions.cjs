#!/usr/bin/env node
// Three-place version guard for the local mod layout:
// mod.json version == <id>.mjs header Version == source/Mod.cs AssemblyVersion (four-part, trailing .0 is dropped for comparison).
const fs = require('node:fs');
const root = process.argv[2] || process.cwd();
const mod = JSON.parse(fs.readFileSync(root + '/mod.json', 'utf8'));
const mjsPath = root + '/' + mod.id + '.mjs';
const mjs = fs.readFileSync(mjsPath, 'utf8');
const uiMatch = /^ \* Version: (.*)$/m.exec(mjs);
const ui = uiMatch ? uiMatch[1].trim() : null;
const src = fs.readFileSync(root + '/source/Mod.cs', 'utf8');
const asmMatch = /AssemblyVersion\("([0-9.]+)"\)/.exec(src);
const asm = asmMatch ? asmMatch[1] : null;
let base = asm;
if (base && /^[0-9]+\.[0-9]+\.[0-9]+\.0$/.test(base)) base = base.slice(0, -2);
console.log('版本核对: mod.json=' + mod.version + '  ' + mod.id + '.mjs=' + ui + '  source/Mod.cs AssemblyVersion=' + asm);
if (!ui || mod.version !== ui)
    throw new Error('version mismatch: ' + mod.id + '.mjs Version is ' + ui + ', mod.json version is ' + mod.version);
if (!base || mod.version !== base)
    throw new Error('version mismatch: source/Mod.cs AssemblyVersion is ' + asm + ', mod.json version is ' + mod.version);
console.log('版本一致');
