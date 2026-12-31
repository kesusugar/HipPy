// Build the game from web/ and bind its script and stylesheet to this release.
import { build } from 'esbuild'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
const dir=process.argv[2] || '../docs'
const bundle=await build({entryPoints:['rhythm/main.js'],bundle:true,minify:true,write:false})
let html=readFileSync('rhythm/index.html','utf8')
for (const [name,attr,bytes] of [
  ['game.css','href',readFileSync('rhythm/game.css')],
  ['main.js','src',bundle.outputFiles[0].contents]
]){
  const hash=createHash('sha384').update(bytes).digest('base64')
  const ref=attr+'="'+name+'"'
  if(!html.includes(ref))throw Error('Missing reference to '+name)
  html=html.replace(ref,attr+'="'+name+'?v='+encodeURIComponent(hash.slice(0,12))+'" integrity="sha384-'+hash+'"')
  writeFileSync(join(dir,name),bytes)
}
writeFileSync(join(dir,'index.html'),html)
