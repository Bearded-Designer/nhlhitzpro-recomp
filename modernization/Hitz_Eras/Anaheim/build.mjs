// One file, including the shaders, display fonts and third-party notices.
import {build} from 'esbuild';
import {profile} from './src/cues.js';
import {readFileSync as read, writeFileSync as write} from 'node:fs';
const {outputFiles} = await build({entryPoints:['src/app.js'],bundle:true,write:false,
  target:'es2020', format:'iife', minify:true, legalComments:'inline', charset:'utf8'});
const fonts = {barlow:[500,700], 'barlow-condensed':[600,800,900]};
let css = '';
for (const [font, weights] of Object.entries(fonts)) {
  const base='node_modules/@fontsource/'+font;
  for (const w of weights) {
    const name=font==='barlow'?'Barlow':'Barlow Condensed';
    css += `@font-face{font-family:"${name}";font-weight:${w};src:url("data:font/woff2;base64,${read(base+'/files/'+font+'-latin-'+w+'-normal.woff2').toString('base64')}") format("woff2")}`;
  }
}
const licenses=['three','@fontsource/barlow','@fontsource/barlow-condensed'].map(p=>read('node_modules/'+p+'/LICENSE','utf8')).join('\n');
const html=read('src/index.html','utf8')
  .replace('/*CSS*/',()=>css+read('src/style.css','utf8'))
  .replace('/*APP*/',()=>outputFiles[0].text.replace(/<\/script/ig,'<\\/script'))
  .replace('/*LICENSES*/',()=>licenses);
write('Anaheim.html', html.replace(/[ \t]+$/gm,''));
write('Anaheim-lights.json',JSON.stringify(profile(),null,2)+'\n');
console.log('Anaheim.html', (html.length/1024).toFixed(1)+' KiB');
