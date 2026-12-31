import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'
import fs from 'node:fs'
export default defineConfig({
  base:'./', build:{assetsInlineLimit:1000000,target:'safari16',cssCodeSplit:false,license:{fileName:'ui-licenses.md'}},
  plugins:[tailwindcss(),{
    name:'offline-html',apply:'build',closeBundle(){
      let html=fs.readFileSync('dist/index.html','utf8')
      const read=p=>fs.readFileSync('dist/'+p,'utf8')
      html=html.replace(/<script[^>]+src="([^"]+)"[^>]*><\/script>/g,(_,path)=>'<script type="module">'+read(path).replaceAll('</script','<\\/script')+'</script>')
        .replace(/<link[^>]+href="([^"]+\.css)"[^>]*>/g,(_,path)=>'<style>'+read(path)+'</style>')
      fs.writeFileSync('dist/index.html',html)
    }
  }]
})
