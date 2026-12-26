import {limpaProjeto,personagem,escreve,D} from './cad.mjs';import {PAIS} from './glb.mjs';import {writeFileSync} from 'fs';
limpaProjeto();let t=0;const H=22;
// id, título, pasta, árvore, x, y, primeiro nó, placa, cor da placa, y da placa
const L=[['b','Bilili','saida/bilili',PAIS.bilili,-420,70,'BILILI','#d9527f',-218],['z','Ziluzinha','saida/zilu',PAIS.zilu,-20,70,'ZILUZINHA','#5e3a22',-218],['a','Caixa de areia','saida/areia',PAIS.areia,430,60,'CAIXA DE AREIA','#d9527f',-155],
 ['t','Tigela de ração','saida/tigela',PAIS.tigela,-480,-365,'RAÇÃO','#2f8f89',-484],['p','Petiscos','saida/petiscos',PAIS.petiscos,-215,-365,'PETISCOS','#b5772a',-484],['r','Barata','saida/barata_comum',PAIS.barata,85,-385,'BARATA','#4c1c0d',-484-90],['v','Barata alada','saida/barata_voadora',PAIS.barata,430,-385,'BARATA ALADA','#4c1c0d',-484-90]];
const fr=[],us=[],jo=[];L.forEach(([id,tit,pasta,pais,x,y,pl,cor,yp],i)=>{t+=personagem(id,tit,pasta,pais);const n0=pais.body?'body':Object.keys(pais).filter(n=>n!=='root')[0];fr.push(`  frame f_${id} = place(origin: [${x} mm, ${y} mm, ${H} mm], z: [0, 0, 1])`,`  frame n_${id} = place(origin: [${x} mm, ${yp} mm, ${H} mm], z: [0, 0, 1])`);us.push(`  use ${id} = assembly("${id}.asm")`,`  use nome_${id} = part("nome_${id}.part")`);jo.push(`  joint j_${id} = fixed(palco.f_${id}, ${id}.${n0}.p0.base, same_way: true)`,`  joint k_${id} = fixed(palco.n_${id}, nome_${id}.base, same_way: true)`);
  escreve(`nome_${id}.part`,`partdown 3\npart "Placa ${tit}" {\n  color "${cor}"\n  sketch letras on xy { escrito = text("${pl}", height: ${i<3?24:19} mm, font: bold, at: [0, 0], align: center) }\n  corpo = extrude(letras, 2.5 mm)\n  frame base = place(origin: [0, 0, 0], z: [0, 0, 1])\n}\n`)});
escreve('palco.part',`partdown 3
part "Palco" {
  color "#e4dfd6"
  sketch planta on xy { base = rect(1420 mm, 1090 mm, corner: 120 mm, center: [0, -80 mm]) }
  placa = extrude(planta, ${H} mm)
  borda = fillet(edges(placa.top, placa.sides), 7 mm)
${fr.join('\n')}
}
`);
escreve('main.asm',`partdown 3\nassembly "Bilili e Ziluzinha: modelos do jogo" {\n  use palco = part("palco.part")\n${us.join('\n')}\n${jo.join('\n')}\n}\n`);
writeFileSync(D+'/design.json',JSON.stringify({v:1,createdOnFiles:{v:1,at:new Date().toISOString()},title:'Bilili e Ziluzinha: modelos 3D',units:'metric',couldInjure:false,hideNote:true,risks:[]}));
writeFileSync(D+'/saved-views.json',JSON.stringify({views:[{name:'De frente',look:'front'},{name:'De lado',look:'right'},{name:'De costas',look:'back'}]}));console.log('total',t,'triângulos');
