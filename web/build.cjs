require('fs').mkdirSync('public',{recursive:true})
const fs=require('fs'), icons=require('lucide')
let html=fs.readFileSync('index.template','utf8').replace(/<i data-icon="(.*?)"><\/i>/g,(_,name)=>{
const nodes=icons[name]||icons.CircleQuestionMark
return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">'+nodes.map(([type,attr])=>'<'+type+' '+Object.entries(attr).map(([key,val])=>key+'="'+val+'"').join(' ')+'/>').join('')+'</svg>'
})
const js=require('esbuild').buildSync({entryPoints:['main.js'],bundle:true,minify:true,write:false,loader:{'.bin':'binary'}}).outputFiles[0].text
fs.writeFileSync('public/index.html',html.replace('/*APP*/',()=>js).replace('</body>',()=>'<template>'+['three/LICENSE','lucide/LICENSE'].map(name=>fs.readFileSync('node_modules/'+name,'utf8')).join('\n')+'</template></body>'))
