import { createRequire } from 'module'; import fs from 'fs';
const require = createRequire('/Users/kangyi/projects/tantalum/console/package.json');
const { chromium } = require('@playwright/test');
const OUT = '/Users/kangyi/projects/compute-desk/run/video/anim/'; fs.mkdirSync(OUT,{recursive:true});
const FPS = Number(process.env.FPS||15);
const b = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true });
const p = await (await b.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })).newPage();
await p.goto('file:///Users/kangyi/projects/compute-desk-media/anim/'+(process.env.PAGE||'flow.html')+'');
const T = await p.evaluate(()=>window.T); const n = Math.round(T*FPS); const lines=[];
const only = process.env.AT ? process.env.AT.split(',').map(Number) : null;
for (let i=0;i<n;i++){ const t=i/FPS; if(only && !only.some(a=>Math.abs(a-t)<0.5/FPS)) continue;
  await p.evaluate(t=>render(t), t); const f=OUT+String(i).padStart(4,'0')+'.png'; await p.screenshot({path:f}); lines.push(`${f}\t${1/FPS}`); }
fs.writeFileSync(OUT+'anim.tsv', lines.join('\n')+'\n'); console.log(lines.length,'frames'); await b.close();
