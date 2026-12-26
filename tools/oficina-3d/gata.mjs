// Partes comuns às duas gatas: cabeça, olhos, orelhas, patas, bigodes e recorte em peças articuladas.
import * as L from './lib.mjs';const{E,C,M,par,esp,junta,Campo,malha,enxuga,smin,smax,V,abs,min,max,sqrt,sin,cos,PI,hypot,pow,lerp,clamp,ss,vn,tubo,soma,espM,rr,stl,caixa}=L;
import {writeFileSync,mkdirSync} from 'fs';

// ---------- olho: globo, íris, pupila e brilho são calotas sobre a mesma esfera
export function olho(o,lado){const s=o.s,c=[o.c[0]+lado*o.olho.p[0]*s,o.c[1]+o.olho.p[1]*s,o.c[2]+o.olho.p[2]*s],R=o.olho.r*s,a=o.olho.giro*PI/180,b=(o.olho.sobe||0)*PI/180,f=[lado*sin(a)*cos(b),-cos(a)*cos(b),sin(b)],r=[lado*cos(a),sin(a),0],u=V.cross(r,f).map(v=>v*-lado*-1);
  const up=u[2]<0?V.mul(u,-1):u,t=o.olho.tilt*PI/180,[W,Hu,Hl]=o.olho.fenda.map(v=>v*s);
  const plano=(x,y,z)=>{const q=[x-c[0],y-c[1],z-c[2]],l=V.len(q)||1e-6,k=R/l,A=V.dot(q,r)*k,B=V.dot(q,up)*k;return[A*cos(t)+B*sin(t),-A*sin(t)+B*cos(t),l,V.dot(q,f)/l]};
  const amendoa=(A,B)=>{const w=A<0?W*1.10:W,n=min(1,abs(A)/w);let yu=Hu*(1-pow(n,2.2)),yl=-Hl*(1-pow(n,1.9));if(A<0){const g=ss(.55,1,n)*1.5*s;yu-=g;yl-=g*1.25}return max((B-yu),(yl-B),(abs(A)-w)*1.0)*.82};
  return{c,R,f,r,up,plano,amendoa,
    // capas: casca em volta do globo com a fenda amendoada
    palpebra:{k:2.4*s,bb:[c[0]-R*1.4,c[1]-R*1.4,c[2]-R*1.4,c[0]+R*1.4,c[1]+R*1.4,c[2]+R*1.4],f:(x,y,z)=>{const[A,B,l,g]=plano(x,y,z);return max(abs(l-(R+1.75*s))-1.15*s,-amendoa(A,B),(.12-g)*R)}},
    soquete:E(c,R+.6*s),
    ponto:(A,B,e)=>{const A0=A*cos(t)-B*sin(t),B0=A*sin(t)+B*cos(t),z=sqrt(max(0,R*R-A0*A0-B0*B0)),q=V.add(V.add(V.mul(r,A0),V.mul(up,B0)),V.mul(f,z)),l=V.len(q);return V.add(c,V.mul(q,(R+e)/l))}}}
// calota com contorno livre: tampa abaulada que mergulha na borda
export function calota(ol,cont,alto,cen=[0,0],nr=7,nt=40){const p=[],t=[];p.push(...ol.ponto(cen[0],cen[1],alto));for(let i=1;i<=nr;i++)for(let j=0;j<nt;j++){const k=i/nr,q=cont(2*PI*j/nt);p.push(...ol.ponto(cen[0]+(q[0]-cen[0])*k,cen[1]+(q[1]-cen[1])*k,lerp(alto,-.25,pow(k,9))))}
  const A=(i,j)=>1+(i-1)*nt+(j%nt+nt)%nt;for(let j=0;j<nt;j++)t.push(0,A(1,j),A(1,j+1));for(let i=1;i<nr;i++)for(let j=0;j<nt;j++)t.push(A(i,j),A(i+1,j),A(i+1,j+1),A(i,j),A(i+1,j+1),A(i,j+1));const b=p.length/3;p.push(...ol.ponto(cen[0],cen[1],-1.6));for(let j=0;j<nt;j++)t.push(b,A(nr,j+1),A(nr,j));return orienta({p:Float64Array.from(p),t:Uint32Array.from(t)})}
export function orienta(m){let v=0;const{p,t}=m;for(let i=0;i<t.length;i+=3){const a=3*t[i],b=3*t[i+1],c=3*t[i+2];v+=p[a]*(p[b+1]*p[c+2]-p[b+2]*p[c+1])-p[a+1]*(p[b]*p[c+2]-p[b+2]*p[c])+p[a+2]*(p[b]*p[c+1]-p[b+1]*p[c])}if(v<0)for(let i=0;i<t.length;i+=3){const a=t[i];t[i]=t[i+1];t[i+1]=a}return m}
export function esfera(c,R,n=28){const p=[],t=[];for(let i=0;i<=n;i++)for(let j=0;j<2*n;j++){const a=PI*i/n,b=PI*j/n;p.push(c[0]+R*sin(a)*cos(b),c[1]+R*sin(a)*sin(b),c[2]+R*cos(a))}const A=(i,j)=>i*2*n+j%(2*n);for(let i=0;i<n;i++)for(let j=0;j<2*n;j++){if(i)t.push(A(i,j),A(i+1,j),A(i,j+1));if(i<n-1)t.push(A(i+1,j),A(i+1,j+1),A(i,j+1))}
  // funde os polos
  const q=t.map(v=>v<2*n?0:v>=n*2*n?n*2*n:v);return orienta(limpa({p:Float64Array.from(p),t:Uint32Array.from(q)}))}
export function limpa(m){const n=new Int32Array(m.p.length/3).fill(-1),P=[],T=[];for(let i=0;i<m.t.length;i+=3){const a=m.t[i],b=m.t[i+1],c=m.t[i+2];if(a===b||b===c||a===c)continue;for(const v of[a,b,c]){if(n[v]<0){n[v]=P.length/3;P.push(m.p[3*v],m.p[3*v+1],m.p[3*v+2])}T.push(n[v])}}return{p:Float64Array.from(P),t:Uint32Array.from(T)}}

// ---------- orelha: folha em concha. eixos: w sobe até a ponta, u largura, n para onde ela abre
export function orelha(o,lado){const s=o.s,q=o.orelha,B=[o.c[0]+lado*q.base[0]*s,o.c[1]+q.base[1]*s,o.c[2]+q.base[2]*s],w=V.norm([lado*q.dir[0],q.dir[1],q.dir[2]]),g=q.giro*PI/180;let n=[lado*sin(g),-cos(g),0];n=V.norm(V.sub(n,V.mul(w,V.dot(n,w))));const u=V.cross(w,n),H=q.alt*s,hw=t=>q.larg*s*pow(max(0,1-pow(clamp(t),q.ponta)),.72)*(1+.10*sin(PI*clamp(t))),cv=t=>lerp(q.fundo,q.fundo*.30,clamp(t))*s,th=q.casca*s;
  const L_=(x,y,z)=>{const p=[x-B[0],y-B[1],z-B[2]],W=V.dot(p,w),U=V.dot(p,u),N=V.dot(p,n),t=W/H,h=max(.5,hw(max(0,t))),m=min(1.25,abs(U)/h),n0=-cv(t)*(1-m*m);return[W,U,N,t,h,n0]};
  const R_=H*1.15,bb=[B[0]-R_,B[1]-R_,B[2]-14*s,B[0]+R_,B[1]+R_,B[2]+R_];
  return{B,w,u,n,H,ponta:V.add(B,V.mul(w,H)),
    casca:{k:q.fusao*s,bb,f:(x,y,z)=>{const[W,U,N,t,h,n0]=L_(x,y,z);return smax(smax(abs(N-n0)*.86-th*lerp(.62,.42,clamp(t)),(abs(U)-h)*.86,1.6*s),max(W-H,-W-13*s),1.2*s)}},
    pele:{k:0,bb,f:(x,y,z)=>{const[W,U,N,t,h,n0]=L_(x,y,z),e=th*lerp(.62,.42,clamp(t));return max(abs(N-n0-e-.15*s)*.86-.62*s,(abs(U)-h+q.beira*s)*.86,W-H*.93,-W-4*s)}}}}

export function tufosOrelha(e,s,q,n=11){const m=[];for(let i=0;i<n;i++){const k=i/(n-1),W=(1+k*13+rr(-1.5,1.5))*s,U=-lerp(11,8.5,k)*s,cp=rr(8,14)*s,ab=rr(.35,.95),cx=t=>{const u=U+t*cp*cos(ab),w=W+t*cp*sin(ab)+rr(-.2,.2);const h=max(2,q.larg*s*pow(max(.02,1-pow(clamp(w/e.H),q.ponta)),.72)),nn=-lerp(q.fundo,q.fundo*.3,w/e.H)*s*(1-pow(min(1,abs(u)/h),2))+(1.8+2.2*sin(t*PI*.8))*s;return V.add(e.B,V.add(V.mul(e.u,u),V.add(V.mul(e.w,w),V.mul(e.n,nn))))};m.push(tubo([0,.45,1].map(t=>[...cx(t),lerp(.8,.08,pow(t,.8))*s]),4,3,1))}return soma(m)}

// mecha de pelo: corrente de cones achatados na direção da normal
export function mecha(P,N,r,k=1.1,ch=.6){const n=P.length-1,bb=[1e9,1e9,1e9,-1e9,-1e9,-1e9];P.forEach((p,i)=>{for(let e=0;e<3;e++){bb[e]=min(bb[e],p[e]-r[i]);bb[e+3]=max(bb[e+3],p[e]+r[i])}});const S=[];for(let i=0;i<n;i++){const a=P[i],b=V.sub(P[i+1],a);S.push([a[0],a[1],a[2],b[0],b[1],b[2],1/(V.dot(b,b)||1e-6),...N[i],r[i],r[i+1]-r[i]])}
  return{k,bb,f:(x,y,z)=>{let d=1e9;for(const q of S){const px=x-q[0],py=y-q[1],pz=z-q[2],t=clamp((px*q[3]+py*q[4]+pz*q[5])*q[6]),ox=px-q[3]*t,oy=py-q[4]*t,oz=pz-q[5]*t,m=ox*q[7]+oy*q[8]+oz*q[9],l2=ox*ox+oy*oy+oz*oz-m*m+m*m/(ch*ch),e=(sqrt(max(0,l2))-(q[10]+q[11]*t))*.8;if(e<d)d=e}return d}}}

// ---------- pata: palma + quatro dedos, almofadas embaixo
export function pata(c,s,comp=1){const[x,y,z]=c;return[E([x,y,z],[19.5*s,27*s*comp,15.5*s],9*s),...[[-13.2,-17.5,6.6],[-4.8,-25.5,7.6],[4.8,-25.5,7.6],[13.2,-17.5,6.6]].map(([a,b,r])=>E([x+a*s,y+b*s*comp,z-4.6*s],[r*s,12.2*s,(r+2.0)*s],3.2*s))]}
export function almofadas(c,s,comp=1){const[x,y]=c,z=2.4*s;return[junta([E([x,y+2*s,z],[9.5*s,8*s,2.3*s]),E([x-6*s,y+6*s,z],[5*s,5.5*s,2.2*s],4*s),E([x+6*s,y+6*s,z],[5*s,5.5*s,2.2*s],4*s)]),...[[-13,-15.5],[-4.8,-24],[4.8,-24],[13,-15.5]].map(([a,b])=>E([x+a*s,y+b*s*comp,z],[4.1*s,5.6*s,2.2*s]))]}

// ---------- cabeça (coordenadas locais em mm para 88 mm de largura; frente = -y)
export function cabeca(o){const S=o.s,q=o.rosto,T=p=>[o.c[0]+S*p[0],o.c[1]+S*p[1],o.c[2]+S*p[2]],e=(c,r,k=0,a)=>E(T(c),r.map(v=>v*S),k*S,a),cn=(a,b,r1,r2,k=0)=>C(T(a),T(b),r1*S,r2*S,k*S),l=q.larg,f=q.foc;
  const cranio=[e([0,9,7],[38*l,41,33]),e([0,-13,17],[29*l,22,18],15),...par(e([23*l,-4,-12],[20.5*l,26,21.5],15)),...par(e([25*l,-20,-5],[13*l,14,12.5],11)),
    cn([0,-15,13],[0,-44*f,-3.5],14.5*l,8.2*l,11),e([0,-37*f,-12],[18.5*l,17,12.5],10),...par(e([8.8*l,-46.5*f,-14],[11*l,10.2,8.8],4.5)),e([0,-50*f,-7],[7.2*l,7,6.5],5)];
  const queixo=[...par(cn([20*l,2,-22],[7*l,-34*f,-24.5],11.5,7.4,10)),e([0,-14,-27],[17*l,24,9],10),e([0,-44.5*f,-24.2],[9.6*l,8.6,6.6],2.6)];
  const ol=[1,-1].map(d=>olho(o,d)),or=[1,-1].map(d=>orelha(o,d));
  const nariz=[e([0,-57.4*f,-4.9],[5.1*l,3.0,2.5]),...par(e([2.9*l,-56.6*f,-6.7],[2.7*l,2.9,2.3],1.6)),e([0,-56.3*f,-9.4],[1.7*l,2.5,2.2],1.8)],ventas=par(M([[1.9*l,-60.4*f,-6.9,.75],[3.3*l,-59.8*f,-6.2,1.05],[4.9*l,-57.6*f,-6.9,.6]].map(p=>[...T(p),p[3]*S]),.5*S,4));
  const sulcos=[M([[0,-59.6*f,-10.6,.55],[0,-58.2*f,-14,.7],[0,-55.4*f,-18.0,.75]].map(p=>[...T(p),p[3]*S]),.9*S,4),...par(M([[0,-55.6*f,-18.0,.75],[5.5*l,-54*f,-20.6,.85],[12*l,-48.5*f,-20.8,.8],[18*l,-39*f,-17.8,.5],[21*l,-33*f,-15.0,.25]].map(p=>[...T(p),p[3]*S]),1.1*S,4))];
  const boca=(x,y)=>{const X=abs(x-o.c[0])/S/l,Y=(y-o.c[1])/S;return o.c[2]+S*(-18.6-2.6*ss(1,9,X)+3.4*ss(11,24,X)-1.2*ss(-40,-8,Y))}; // altura da linha da boca
  const linhas=[[[0,-59.6*f,-10.6],[0,-58.2*f,-14],[0,-55.6*f,-18.0]],...[1,-1].map(d=>[[0,-55.6*f,-18.0],[d*5.5*l,-54*f,-20.6],[d*12*l,-48.5*f,-20.8],[d*18*l,-39*f,-17.8],[d*21*l,-33*f,-15.0]])].map(L_=>L_.map(T));return{linhas,T,cranio,queixo,ol,or,nariz,ventas,sulcos,boca,dobra:T([0,-4,-20])}}

export function bigodes(o,cab){const S=o.s,l=o.rosto.larg,f=o.rosto.foc,q=o.bigode,T=cab.T,m=[];
  for(const d of[1,-1]){for(let i=0;i<q.n;i++){const h=i/(q.n-1),fila=i%2,b=[d*(9.5+fila*3.8+h*2)*l,(-54.5+fila*4.5+h*2)*f,-10.5-h*8.5],ab=lerp(.42,-.38,h)+rr(-.05,.05),cp=q.comp*rr(.86,1.08)*(1-.18*abs(h-.45)),dir=V.norm([d*.93,lerp(-.10,.38,fila*.6+.2),ab]);const p=[0,.3,.65,1].map(t=>{const a=V.add(b,V.mul(dir,cp*t));a[2]-=q.cai*t*t*cp*.2;a[1]+=t*t*cp*.16;return[...T(a),lerp(q.r,.10,pow(t,.8))]});m.push(tubo(p,12,3))}
    for(let i=0;i<3;i++){const b=[d*(13.5+i*3.2)*l,-33+i*1.5,18.5-i*1.2],dir=V.norm([d*(.25+i*.22),-.30+i*.1,.85-i*.12]),cp=q.comp*.52*rr(.85,1.1);m.push(tubo([0,.4,1].map(t=>{const a=V.add(b,V.mul(dir,cp*t));a[1]+=t*t*cp*.30;return[...T(a),lerp(q.r*.8,.10,t)]}),12,3))}}return soma(m)}

// ---------- recorte em nós: malha fechada (vitrine) + superfície visível com normais e oclusão (GLB)
export const MAT={};const f32=a=>Buffer.from(Float32Array.from(a).buffer);
export class Oficina{constructor(pasta,parte=''){this.pasta=pasta;this.parte=parte;this.l=[];mkdirSync(pasta,{recursive:true})}
  // m: malha fechada; S: campo da superfície (null = normais pela própria malha); reg: parede interna de junta
  guarda(nome,no,mat,m,S,reg,q={}){m=limpa(m);if(!m.t.length){console.log('  vazia:',nome);return}const{p,t}=m,P=[],N=[],A=[],I=[],mp=new Map(),nv=p.length/3;let nm=null;
    if(!S){nm=new Float64Array(p.length);for(let i=0;i<t.length;i+=3){const[a,b,c]=[t[i]*3,t[i+1]*3,t[i+2]*3],u=[p[b]-p[a],p[b+1]-p[a+1],p[b+2]-p[a+2]],v=[p[c]-p[a],p[c+1]-p[a+1],p[c+2]-p[a+2]],n=V.cross(u,v);for(const k of[a,b,c])for(let e=0;e<3;e++)nm[k+e]+=n[e]}}
    const oc=(x,y,z,n)=>{if(!S)return 1;let o=0,k=1;for(const h of[3,7,15,28]){const d=min(h,S.em(x+n[0]*h,y+n[1]*h,z+n[2]*h));o+=(h-d)/h*k;k*=.72}return clamp(1-o*.42,.25,1)};
    for(let i=0;i<t.length;i+=3){const T=[t[i],t[i+1],t[i+2]],c=[0,1,2].map(e=>(p[3*T[0]+e]+p[3*T[1]+e]+p[3*T[2]+e])/3);let fora=true;if(S){const s=S.em(...c);if(s<-1.3){if(!reg||reg(...c)<-1.6)continue;fora=false}}
      const fn=fora?null:V.norm(V.cross([0,1,2].map(e=>p[3*T[1]+e]-p[3*T[0]+e]),[0,1,2].map(e=>p[3*T[2]+e]-p[3*T[0]+e])));for(const v of T){const key=fora?v:v+'/'+(i);let q_=mp.get(key);if(q_===undefined){q_=P.length/3;mp.set(key,q_);const x=p[3*v],y=p[3*v+1],z=p[3*v+2];P.push(x,y,z);const n=fn||(S?S.grad(x,y,z,S.h*.9):V.norm([nm[3*v],nm[3*v+1],nm[3*v+2]]));N.push(...n);A.push(fora?oc(x,y,z,n):.35)}I.push(q_)}}
    const cor=q.cor?A.map((a,i)=>q.cor(P[3*i],P[3*i+1],P[3*i+2],a)).flat():A.flatMap(a=>[a,a,a]);
    writeFileSync(`${this.pasta}/${nome}.stl`,stl(m));writeFileSync(`${this.pasta}/${nome}.bin`,Buffer.concat([Buffer.from(Uint32Array.from([P.length/3,I.length]).buffer),f32(P),f32(N),f32(cor),Buffer.from(Uint32Array.from(I).buffer)]));this.l.push({nome,no,mat,n:t.length/3,ng:I.length/3,bb:caixa(m)})}
  // cores: a primeira é a base; as outras são embutidas numa casca de "prof" mm onde g > 0
  peca(S,nome,no,bb,reg,base,emb=[],q={}){const fo=q.folga??2.4,af=q.afunda??.42,pr=q.prof??5,R_=(x,y,z)=>reg(x,y,z)-fo,W=(v,x,y,z)=>{const r=R_(x,y,z);return max(v+af*ss(-2*fo,0,r),r)};const lista=[[base,(v,x,y,z)=>{if(v>9)return v;const w=W(v,x,y,z);if(v<-pr-2||!emb.length||w>6)return w;let e=-99;for(const c of emb)e=max(e,min(c.g(x,y,z),v+pr));return max(w,e)}],...emb.map(c=>[c,(v,x,y,z)=>{if(v>9)return v;if(v<-pr-3)return 9;const w=W(v,x,y,z);return w>6?w:max(w,-c.g(x,y,z),-v-pr)}])];
    for(const[c,fn]of lista){const m=limpa(malha(S.corta(bb,fn)));if(!m.t.length){console.log('  sem',nome,c.mat);continue}this.guarda(nome+'_'+c.mat,no,c.mat,enxuga(m,c.alvo),S,R_,{cor:c.cor||q.cor})}}
  fim(extra={}){writeFileSync(`${this.pasta}/pecas${this.parte}.json`,JSON.stringify({pecas:this.l,...extra}));let t=0,g=0;for(const p of this.l){t+=p.n;g+=p.ng}console.log(this.pasta,this.parte,this.l.length,'peças',t,'triângulos fechados,',g,'visíveis')}}
export const capsula=(a,b,r1,r2)=>C(a,b,r1,r2??r1).f,bola=(c,r)=>(x,y,z)=>hypot(x-c[0],y-c[1],z-c[2])-r;
// relevo de pelo curto: ondas finas ao longo da direção em que o pelo assenta
export const pelo=(d,x,y,z,amp,cy,cz,fino,longo)=>{const u=y*cy+z*cz,v=-y*cz+z*cy;return d-amp*((vn(u/longo,v/fino,x/fino)-.5)*1.5+(vn(u/longo*2.1+9,v/fino*2.2,x/fino*2.2)-.5)*.8)};
