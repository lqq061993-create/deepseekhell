#!/usr/bin/env node
// Writes the runtime staging markers for dist/DFY.PavilionSetup after build.sh has copied Art and icons.
const fs = require('node:fs');
const crypto = require('node:crypto');
const root = process.argv[2];
const out = process.argv[3];
const stage = root + '/dist/DFY.PavilionSetup';
const dll = out + '/DFY_BlueWhale.dll';
const signature = 'DFY.BlueWhale.0.2';
fs.writeFileSync(stage + '/install.request', signature, 'utf8');
if (fs.existsSync(dll)) {
    const hash = crypto.createHash('sha256').update(fs.readFileSync(dll)).digest('hex');
    fs.writeFileSync(stage + '/helper.sha256', hash, 'utf8');
}
console.log('stage ready: ' + stage);
