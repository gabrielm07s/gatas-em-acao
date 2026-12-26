import * as L from './lib.mjs';import {pata} from './gata.mjs';import {cordao} from './corpo.mjs';import {esculpe,hex3,mix,lin3,m_} from './gato.mjs';import {peso} from './pelagem.mjs';
const{E,C,par,max,min,hypot,lerp,clamp,ss,semente}=L;semente(23);
const HC=[0,-166,303],Sc=1,J={pescoco:[0,-120,262],ombro:[32,-90,190],quadril:[36,110,192],raiz:[0,150,224],cauda:[[0,146,226],[0,204,223],[-5,254,234],[-14,296,264],[-23,324,308],[-28,334,356],[-25,321,400]]},PT=[-18,297,434];
const T3=hex3('#161414'),T1=hex3('#4b2e1b'),T2=hex3('#5e3a22'),rampa=t=>t<.72?mix(T3,T1,t/.72):mix(T1,T2,(t-.72)/.28);
esculpe({id:'zilu',HC,Sc,J,PT,centro:[0,15,204],
 cab:{c:HC,s:Sc,rosto:{larg:.90,foc:1.0},olho:{p:[18.4,-26.2,6.4],r:11.6,giro:16,sobe:4,tilt:9,fenda:[10.2,8.1,6.7]},orelha:{base:[23.5,6,29],dir:[.27,.02,1],giro:20,alt:57,larg:18.2,ponta:1.65,fundo:11,casca:2.5,beira:2.4,fusao:11},bigode:{n:7,comp:74,cai:1.0,r:.44}},iris:[7.2,6.9,2.9,6.5],tufo:1.12,nTufo:13,
 mat:{pads:'pads_dark',orelha:'ear_dark',tufo:'ear_tuft',nariz:'nose_black',olho:'eye_lime',iris:'eye_iris2',bigode:'whisker_grey'},
 // corpo esguio, um pouco mais cheio; volume macio no peito, flancos e "calças"
 formas:cab=>({T:[E([0,-74,200],[46,74,58]),E([0,20,201],[43,102,51],42),E([0,104,204],[48,62,55],42),E([0,-108,204],[36,38,50],34),E([0,-128,186],[27,27,42],28),C([0,-84,220],[0,-130,268],48,40,42),E([0,30,166],[30,86,27],32)],
  F:par(C([32,-90,190],[37,-60,124],27,17.6,0),C([37,-60,124],[34,-84,38],17.4,11.8,16),E([35,-62,146],[17,25,34],18),...pata([34,-98,12.8],.90).map((p,i)=>i?p:{...p,k:15})),
  B:par(E([36,102,164],[25,51,58]),C([36,110,192],[44,68,124],31,22.5,28),E([34,140,156],[22,30,48],24),C([44,68,124],[41,139,72],21.5,14,19),C([41,139,72],[41,122,20],13.4,12.3,14),...pata([41,106,12.6],.89,1.15).map((p,i)=>i?p:{...p,k:14})),
  H:[...cab.cranio,...cab.queixo.map(p=>({...p,k:max(p.k,8)})),...par(E(cab.T([26.5,9,-13]),[14,20,19],15)),C(cab.T([0,16,-9]),J.pescoco,34,37,20)],
  K:cordao(J.cauda.map((p,i)=>[...p,[16,20.5,26,29,29,26,20.5][i]]).concat([[...PT,9.5]]),7,2)}),
 ORD:[['T',0],['F',26],['B',30],['H',20],['K',20]],rot:[28.4,25.2],patas:[[[34,-98],.90,1],[[41,106],.89,1.15]],
 caixas:{corpo:[-78,-200,104,78,200,340],pernas:[-78,-156,-3,78,206,262],cauda:[-68,104,160,48,384,464],cabeca:[-64,-240,196,64,-58,418]},
 cai:{rc:27,zc:204,R:50,yf:[-100,-138]},REL:{k:[1.9,1.4,9.5,48,2.4,46],h:[.4,.55,7.5,32],f:[.4,.6,8,42],b:[1.1,1.0,9.5,44,2,40],t:[.9,1.05,9.5,54,2.4,44],p:[1.3,1.2,9.5,46,2.4,40]},
 alvo:{body:19000,paw_f:4800,paw_b:5600,tail:4600,head:19000},
 cores:({em,fios,TR})=>{const tm=(x,y,z,vf)=>{const d=em(x,y,z),f=fios(d,x,y,z),on=f[0]*vf,Y=y+on*44,Z=z+on*26,pk=d[4]<900?peso(d[4],d[0],d[2]):0,nuca=ss(262,236,z-.62*(y+112)),pt=.80*ss(1.75,.10,hypot(x/42,(y+146)/48,(Z-192)/62))*ss(296,232,z),sela=.80*ss(-104,-18,Y)*ss(124,14,Y)*ss(132,212,Z),cu=.30*ss(108,158,Y)*ss(100,150,z)*ss(240,194,z),co=.26*ss(108,150,z)*ss(212,174,z)*ss(-38,-80,y);let ca=0;if(pk>0){const s=TR.em(x,y,z)[0]+on*50;ca=.78*pk*ss(14,150,s)*ss(TR.total+8,TR.total-140,s)}const a=max(pt,sela,ca),w=clamp((a+(cu+co)*(1-a))*nuca+.05);return clamp(w+(f[0]*.45*vf+f[1]*.5*vf+(vf>.9?f[2]*.8:0))*(.10+1.25*w*(1.25-w)))};
  return{cor:(x,y,z,ao)=>{const c=lin3(rampa(tm(x,y,z,1))),k=lerp(.50,1.08,ao);return c.map(v=>v*k)},micro:(x,y,z)=>{const f=fios(em(x,y,z),x,y,z);return(.25+.75*f[3])*(.62*f[1]+.34*f[2])},tons:[{tom:(x,y,z)=>tm(x,y,z,.6),N:6,Nn:n=>/^paw/.test(n)?4:6,rampa,lisos:/head|ear/}]}}
},process.argv[2]);
