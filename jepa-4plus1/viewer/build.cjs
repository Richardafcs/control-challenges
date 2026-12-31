const fs=require('node:fs'),zlib=require('node:zlib');
const esbuild=require('esbuild');
process.chdir(__dirname);
const read=(p)=>fs.readFileSync(p,'utf8');
const files=['../LICENSE','../assets/agilex_piper/LICENSE','node_modules/three/LICENSE'];
const license=files.map(x=>read(x)).join('\n\n').replaceAll('&','&amp;').replaceAll('<','&lt;');
const data=JSON.parse(read('../work/viewer/clips.json'));
data.meshes=JSON.parse(read('meshes.json'));
data.policy=read('../sim/policy.py');
if(fs.existsSync('../results/summary.json')){
 data.summary=JSON.parse(read('../results/summary.json'));
 data.bundle=fs.readFileSync('../work/viewer/evaluation.zip').toString('base64');
}
const encoded=zlib.gzipSync(Buffer.from(JSON.stringify(data)),{level:9}).toString('base64');
const app=esbuild.buildSync({absWorkingDir:__dirname,entryPoints:['app.js'],bundle:true,platform:'browser',target:'es2021',format:'iife',minify:true,write:false,legalComments:'none'}).outputFiles[0].text;
const html=read('page.html').replace('__LICENSES__',()=>license).replace('__DATA__',()=>encoded).replace('__APP__',()=>app.replace(/<\/script/gi,'<\\/script'));
fs.mkdirSync('../media',{recursive:true});
fs.writeFileSync('../media/replay.html',html);
console.log('Standalone HTML',Buffer.byteLength(html),'bytes');
