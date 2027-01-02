// static parts (no needles, lit arcs, readings) and a full picture of each theme, per palette
// Draws from an idv7lol checkout at the path below: npx tsx static.ts <output folder> <theme>, run in that checkout. Then gen_dials.py.
import {existsSync,readFileSync,writeFileSync} from 'node:fs';
import {parseThemeJson} from '/home/user/idv7lol/packages/theme-schema/src/index.js';
import {renderThumbnail,THUMB_SAMPLE} from '/home/user/idv7lol/packages/theme-compiler/src/thumbnail.js';
import {encodePng,imagesFor} from '/home/user/idv7lol/packages/theme-compiler/src/node.js';
Object.assign(THUMB_SAMPLE,{'engine.power':186,'environment.outside.temp':19,'engine.rpm':4200});
const [out,id]=process.argv.slice(2);
const load=()=>{const r=parseThemeJson(readFileSync(`/home/user/idv7lol/themes/${id}/theme.json`,'utf8')) as any;if(!r.ok)throw new Error(JSON.stringify(r.issues));const t=r.theme;
 // the speed dial with the uneven scale (gen_dials.py CITY), where the theme has one
 const own=new URL(`./${id}-speed.png`,import.meta.url);if(existsSync(own))t.assets['relief-speed'].data='data:image/png;base64,'+readFileSync(own).toString('base64');
 // the background ends black above the strip where BMW draws its gear letter
 const bg=t.components.find((c:any)=>c.type==='rect'&&c.height===720&&c.props.fill?.stops);if(bg&&id!=='dual-glass'){bg.height=660;bg.props.fill.stops[1].color='#000000';}
 return t;};
const save=(t:any,p:string,name:string,w=1920)=>{t.palette.default=p;const o=renderThumbnail(t,imagesFor(t,`/home/user/idv7lol/themes/${id}`),w);writeFileSync(`${out}/${id}-${p}-${name}.png`,encodePng(o.width,o.height,o.rgba));};
const strip=(t:any)=>{
 if(id==='dual-glass'){const k=t.components.find((c:any)=>c.id==='card-range-panel');for(const x of [16,1768])for(const y of [312,415])t.components.push({...structuredClone(k),id:`p${x}-${y}`,x,y});}
 const live=new Set(['clock','indicator.gear','telltale','alert','value.digital','map']);
 t.components=t.components.filter((c:any)=>!live.has(c.type)&&!c.visibleWhen&&!(c.type==='text'&&c.binding)).filter((c:any)=>!(c.type==='gauge.arc'&&!c.props.track?.show&&!c.props.ticks?.major));
 if(id==='mirror')t.components=t.components.filter((c:any)=>c.id!=='lens-top');      // the small round window between the dials: nothing to show in it here
 for(const c of t.components){if(c.type==='gauge.arc'){c.props.fill.show=false;if(c.props.needle)c.props.needle.show=false;if(c.props.glow)c.props.glow.show=false;}
  if(c.type==='gauge.bar'){c.props.fill.color='#00000000';}}return t;};
// the widths gen_dials.py's "grow" themes are drawn at (1920 x their scales)
const GROW:any={boxer:[2304],tifosi:[2304,1920],'grand-tourer':[2304,2208],mirror:[2496]};
for(const p of ['night','sport','eco']){save(load(),p,'full');save(strip(load()),p,'static');
 for(const w of GROW[id]??[])for(const [n,col] of [['b','#000000'],['w','#ffffff']] as any){const t=strip(load());t.components=t.components.filter((c:any)=>c.id!=='shade'&&c.id!=='floor');const g=t.components.find((c:any)=>c.id==='bg'||c.id==='panel');g.height=720;g.props.fill=col;save(t,p,`${n}@${w}`,w);}
 if(id==='vertex'){for(const [n,col] of [['b','#000000'],['w','#ffffff']] as any){const t=strip(load());t.components=t.components.filter((c:any)=>!c.id.startsWith('edge'));t.components.find((c:any)=>c.id==='bg').props.fill=col;save(t,p,n);}}}
// Boxer's own dials (gen_boxer.py): the gear in the oil's place, empty rims for the map and the music
if(id==='boxer')for(const p of ['night','sport','eco'])for(const [n,col] of [['b','#000000'],['w','#ffffff']] as any){const t=strip(load());
 t.components=t.components.filter((c:any)=>!['hub-oil','hub-fuel'].includes(c.id));for(const c of t.components)if(['relief-oil','relief-fuel'].includes(c.id))c.props.asset='relief-gear';
 const g=t.components.find((c:any)=>c.id==='bg');g.height=720;g.props.fill=col;save(t,p,`own-${n}@2304`,2304);}
