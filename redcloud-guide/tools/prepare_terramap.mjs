import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const SRC = process.env.REDCLOUD_TERRAMAP_SRC || path.join(os.tmpdir(), 'terramap-src2', 'src');
const DST = path.join(HERE, 'terramap');
const files = ['DataStream.ts','MapHelper.ts','walls.ts','sets.ts','npcs.ts','WorldLoader.ts','lib/mapRenderer.ts','lib/tileMapColor.ts','lib/paintColors.ts'];
fs.mkdirSync(path.join(DST,'lib'), {recursive:true});
for (const f of files) {
  let s = fs.readFileSync(path.join(SRC,f),'utf8');
  s = s.replace(/(from\s+['"])(\.\.?\/[^'"]+?)(['"])/g, (m,a,spec,c)=>{
    if (/\.(ts|tsx|js|json)$/.test(spec)) return m;
    return a + spec + '.ts' + c;
  });
  fs.writeFileSync(path.join(DST,f), s, 'utf8');
  console.log('copied', f, s.length);
}
fs.mkdirSync(path.join(DST,'types'), {recursive:true});
fs.copyFileSync(path.join(SRC,'types','settings.d.ts'), path.join(DST,'types','settings.d.ts'));
const cc = path.join(DST,'node_modules','color-convert');
fs.mkdirSync(cc,{recursive:true});
fs.writeFileSync(path.join(cc,'package.json'), JSON.stringify({name:'color-convert',version:'0.0.0',main:'index.js'}));
fs.writeFileSync(path.join(cc,'index.js'), "function rgbToHsv(r,g,b){\n  r/=255;g/=255;b/=255;\n  const max=Math.max(r,g,b), min=Math.min(r,g,b), d=max-min;\n  let h=0;\n  if(d!==0){\n    if(max===r) h=((g-b)/d)%6;\n    else if(max===g) h=(b-r)/d+2;\n    else h=(r-g)/d+4;\n    h*=60; if(h<0) h+=360;\n  }\n  return [h, max===0?0:d/max, max];\n}\nfunction hsvToRgb(h,s,v){\n  h=((h%360)+360)%360;\n  const c=v*s, x=c*(1-Math.abs(((h/60)%2)-1)), m=v-c;\n  let r=0,g=0,b=0;\n  if(h<60){r=c;g=x;} else if(h<120){r=x;g=c;} else if(h<180){g=c;b=x;}\n  else if(h<240){g=x;b=c;} else if(h<300){r=x;b=c;} else {r=c;b=x;}\n  return [Math.round((r+m)*255), Math.round((g+m)*255), Math.round((b+m)*255)];\n}\nmodule.exports = { rgb: { hsv: rgbToHsv }, hsv: { rgb: hsvToRgb } };", 'utf8');
console.log('terramap sources prepared at', DST);