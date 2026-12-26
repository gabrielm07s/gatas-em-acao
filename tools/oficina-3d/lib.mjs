// Oficina de escultura: campos de distância → malha fechada → simplificação → STL. Unidades em mm; frente = -Y, cima = +Z.
import {writeFileSync,mkdirSync} from 'fs';
export const {abs,min,max,sqrt,sin,cos,PI,floor,ceil,hypot,exp,atan2,pow,round,sign,acos}=Math;
export const lerp=(a,b,t)=>a+(b-a)*t,clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x,ss=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
export const smin=(a,b,k)=>{if(k<=0)return a<b?a:b;const h=max(k-abs(a-b),0)/k;return min(a,b)-h*h*k*.25},smax=(a,b,k)=>-smin(-a,-b,k);
let _s=7;export const semente=s=>{_s=s>>>0||1};export const R=()=>{_s=(_s+0x6D2B79F5)|0;let t=Math.imul(_s^_s>>>15,1|_s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};export const rr=(a,b)=>a+(b-a)*R();
const H3=(i,j,k)=>{let n=Math.imul(i,374761393)^Math.imul(j,668265263)^Math.imul(k,1440662683);n=Math.imul(n^n>>>13,1274126177);return((n^n>>>16)>>>0)/4294967296};
export function vn(x,y,z){const i=floor(x),j=floor(y),k=floor(z);let a=x-i,b=y-j,c=z-k;a=a*a*(3-2*a);b=b*b*(3-2*b);c=c*c*(3-2*c);
  const q=(u,v,w)=>H3(i+u,j+v,k+w);return lerp(lerp(lerp(q(0,0,0),q(1,0,0),a),lerp(q(0,1,0),q(1,1,0),a),b),lerp(lerp(q(0,0,1),q(1,0,1),a),lerp(q(0,1,1),q(1,1,1),a),b),c)}
export const V={add:(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]],sub:(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],mul:(a,s)=>[a[0]*s,a[1]*s,a[2]*s],dot:(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],cross:(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],len:a=>hypot(a[0],a[1],a[2]),norm:a=>{const l=hypot(a[0],a[1],a[2])||1;return[a[0]/l,a[1]/l,a[2]/l]},mix:(a,b,t)=>[lerp(a[0],b[0],t),lerp(a[1],b[1],t),lerp(a[2],b[2],t)]};
// rotação XYZ em graus → função que leva do mundo para os eixos da forma
export const rot=(rx=0,ry=0,rz=0)=>{const g=PI/180,a=cos(rx*g),b=sin(rx*g),c=cos(ry*g),d=sin(ry*g),e=cos(rz*g),f=sin(rz*g);return[c*e,-c*f,d,a*f+b*d*e,a*e-b*d*f,-b*c,b*f-a*d*e,b*e+a*d*f,a*c]};
export const aplica=(m,p)=>[m[0]*p[0]+m[1]*p[1]+m[2]*p[2],m[3]*p[0]+m[4]*p[1]+m[5]*p[2],m[6]*p[0]+m[7]*p[1]+m[8]*p[2]];

// ---- formas: {bb, f, k}
export function E(c,r,k=0,ang){const[cx,cy,cz]=c,[a,b,d]=typeof r==='number'?[r,r,r]:r,m=ang&&rot(...ang),R_=max(a,b,d),e=m?[R_,R_,R_]:[a,b,d];
  return{k,bb:[cx-e[0],cy-e[1],cz-e[2],cx+e[0],cy+e[1],cz+e[2]],f:(x,y,z)=>{x-=cx;y-=cy;z-=cz;if(m){const X=m[0]*x+m[3]*y+m[6]*z,Y=m[1]*x+m[4]*y+m[7]*z;z=m[2]*x+m[5]*y+m[8]*z;x=X;y=Y}
    const k0=sqrt(x*x/(a*a)+y*y/(b*b)+z*z/(d*d)),k1=sqrt(x*x/(a*a*a*a)+y*y/(b*b*b*b)+z*z/(d*d*d*d));return k1<1e-9?-min(a,b,d):k0*(k0-1)/k1}}}
export function C(a,b,r1,r2,k=0){const ax=a[0],ay=a[1],az=a[2],bx=b[0]-ax,by=b[1]-ay,bz=b[2]-az,l2=bx*bx+by*by+bz*bz||1e-6,rr_=r1-r2,a2=l2-rr_*rr_,il=1/l2,R_=max(r1,r2);
  return{k,bb:[min(ax,b[0])-R_,min(ay,b[1])-R_,min(az,b[2])-R_,max(ax,b[0])+R_,max(ay,b[1])+R_,max(az,b[2])+R_],f:(x,y,z)=>{const px=x-ax,py=y-ay,pz=z-az,yy=px*bx+py*by+pz*bz,zz=yy-l2,qx=px*l2-bx*yy,qy=py*l2-by*yy,qz=pz*l2-bz*yy,x2=qx*qx+qy*qy+qz*qz,y2=yy*yy*l2,z2=zz*zz*l2,kk=sign(rr_)*rr_*rr_*x2;
    if(sign(zz)*a2*z2>kk)return sqrt(x2+z2)*il-r2;if(sign(yy)*a2*y2<kk)return sqrt(x2+y2)*il-r1;return(sqrt(x2*a2*il)+yy*rr_)*il-r1}}}
export const curva=(P,n=6)=>{const o=[];for(let i=0;i<P.length-1;i++){const a=P[max(0,i-1)],b=P[i],c=P[i+1],d=P[min(P.length-1,i+2)];for(let j=0;j<n;j++){const t=j/n,u=t*t,v=u*t;o.push(b.map((_,q)=>.5*(2*b[q]+(c[q]-a[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*u+(3*b[q]-a[q]-3*c[q]+d[q])*v)))}}o.push(P[P.length-1].slice());return o};
export const junta=(l,k=0)=>({k,bb:l.reduce((b,p)=>[min(b[0],p.bb[0]),min(b[1],p.bb[1]),min(b[2],p.bb[2]),max(b[3],p.bb[3]),max(b[4],p.bb[4]),max(b[5],p.bb[5])],[1e9,1e9,1e9,-1e9,-1e9,-1e9]),f:(x,y,z)=>{let d=1e9;for(const p of l)d=smin(d,p.f(x,y,z),p.k||0);return d}});
// membro: pontos [x,y,z,r] alisados
export const M=(P,k=0,n=6)=>{const c=curva(P,n),l=[];for(let i=0;i<c.length-1;i++)l.push(C(c[i],c[i+1],max(.05,c[i][3]),max(.05,c[i+1][3])));return junta(l,k)};
export const esp=p=>({k:p.k,bb:[-p.bb[3],p.bb[1],p.bb[2],-p.bb[0],p.bb[4],p.bb[5]],f:(x,y,z)=>p.f(-x,y,z)}); // espelho em x
export const par=(...l)=>l.flatMap(p=>[p,esp(p)]);

// ---- grade
export class Campo{
  constructor(b,h){this.h=h;this.o=[b[0],b[1],b[2]];this.n=[0,1,2].map(i=>ceil((b[i+3]-b[i])/h)+1);this.d=new Float32Array(this.n[0]*this.n[1]*this.n[2]).fill(999)}
  anda(bb,fn){const{h,o,n,d}=this,a=[0,1,2].map(i=>max(0,floor((bb[i]-o[i])/h))),b=[0,1,2].map(i=>min(n[i]-1,ceil((bb[i+3]-o[i])/h)));for(let k=a[2];k<=b[2];k++){const z=o[2]+k*h;for(let j=a[1];j<=b[1];j++){const y=o[1]+j*h;let q=a[0]+n[0]*(j+n[1]*k);for(let i=a[0];i<=b[0];i++,q++)d[q]=fn(d[q],o[0]+i*h,y,z)}}return this}
  mais(p,m){m??=max(p.k+3*this.h,this.marg||0);const b=p.bb;return[b[0]-m,b[1]-m,b[2]-m,b[3]+m,b[4]+m,b[5]+m]}
  uni(...l){for(const p of l.flat()){const k=p.k||0;this.anda(this.mais(p),k?(a,x,y,z)=>smin(a,p.f(x,y,z),k):(a,x,y,z)=>min(a,p.f(x,y,z)))}return this}
  tira(...l){for(const p of l.flat()){const k=p.k||0;this.anda(this.mais(p),(a,x,y,z)=>smax(a,-p.f(x,y,z),k))}return this}
  tudo(fn){return this.anda([-1e9,-1e9,-1e9,1e9,1e9,1e9],fn)}
  perto(b,fn){const{h,o,n,d}=this;let q=0;for(let k=0;k<n[2];k++)for(let j=0;j<n[1];j++)for(let i=0;i<n[0];i++,q++)if(abs(d[q])<b)d[q]=fn(d[q],o[0]+i*h,o[1]+j*h,o[2]+k*h);return this}
  em(x,y,z){const{h,o,n,d}=this;let i=(x-o[0])/h,j=(y-o[1])/h,k=(z-o[2])/h;i=clamp(i,0,n[0]-1.001);j=clamp(j,0,n[1]-1.001);k=clamp(k,0,n[2]-1.001);const a=i|0,b=j|0,c=k|0,u=i-a,v=j-b,w=k-c,q=a+n[0]*(b+n[1]*c),X=1,Y=n[0],Z=n[0]*n[1];
    return lerp(lerp(lerp(d[q],d[q+X],u),lerp(d[q+Y],d[q+X+Y],u),v),lerp(lerp(d[q+Z],d[q+X+Z],u),lerp(d[q+Y+Z],d[q+X+Y+Z],u),v),w)}
  grad(x,y,z,e=this.h){return V.norm([this.em(x+e,y,z)-this.em(x-e,y,z),this.em(x,y+e,z)-this.em(x,y-e,z),this.em(x,y,z+e)-this.em(x,y,z-e)])}
  // recorte: mesma malha de pontos, só a caixa pedida
  corta(bb,fn){const{h,o,n,d}=this,a=[0,1,2].map(i=>max(0,floor((bb[i]-o[i])/h))),b=[0,1,2].map(i=>min(n[i]-1,ceil((bb[i+3]-o[i])/h))),c=Object.create(Campo.prototype);c.h=h;c.o=a.map((v,i)=>o[i]+v*h);c.n=b.map((v,i)=>v-a[i]+1);c.d=new Float32Array(c.n[0]*c.n[1]*c.n[2]);let t=0;for(let k=a[2];k<=b[2];k++)for(let j=a[1];j<=b[1];j++)for(let i=a[0];i<=b[0];i++,t++){const Q=i+n[0]*(j+n[1]*k),v=d[Q],borda=i===a[0]||j===a[1]||k===a[2]||i===b[0]||j===b[1]||k===b[2];const w=fn?fn(v,o[0]+i*h,o[1]+j*h,o[2]+k*h,Q):v;c.d[t]=borda?max(w,h*.5):w}return c}
  copia(){return this.corta([-1e9,-1e9,-1e9,1e9,1e9,1e9])}
}
// ---- superfície (surface nets) com vértices levados à superfície real
export function malha(g,passos=2){const{d,h,o}=g,[nx,ny,nz]=g.n,X=1,Y=nx,Z=nx*ny,idx=new Int32Array(d.length).fill(-1),P=[],T=[],co=[0,X,Y,X+Y,Z,X+Z,Y+Z,X+Y+Z],ar=[[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]],cx=c=>[c&1,c>>1&1,c>>2&1];
  for(let k=0;k<nz-1;k++)for(let j=0;j<ny-1;j++){let q=nx*(j+ny*k);for(let i=0;i<nx-1;i++,q++){let m=0;for(let c=0;c<8;c++)if(d[q+co[c]]<0)m|=1<<c;if(m===0||m===255)continue;let x=0,y=0,z=0,s=0;for(const[a,b]of ar){const A=m>>a&1,B=m>>b&1;if(A===B)continue;const va=d[q+co[a]],vb=d[q+co[b]],t=va/(va-vb),p=cx(a),r=cx(b);x+=lerp(p[0],r[0],t);y+=lerp(p[1],r[1],t);z+=lerp(p[2],r[2],t);s++}idx[q]=P.length/3;P.push(o[0]+(i+x/s)*h,o[1]+(j+y/s)*h,o[2]+(k+z/s)*h)}}
  const quad=(a,b,c,e,inv)=>{if(a<0||b<0||c<0||e<0)return;if(inv){const t=b;b=e;e=t}const D=(p,q)=>(P[3*p]-P[3*q])**2+(P[3*p+1]-P[3*q+1])**2+(P[3*p+2]-P[3*q+2])**2;D(a,c)<=D(b,e)?T.push(a,b,c,a,c,e):T.push(a,b,e,b,c,e)};
  for(let k=1;k<nz-1;k++)for(let j=1;j<ny-1;j++){let q=1+nx*(j+ny*k);for(let i=1;i<nx-1;i++,q++){const s=d[q]<0;if(s!==d[q+X]<0)quad(idx[q-Y-Z],idx[q-Z],idx[q],idx[q-Y],!s);if(s!==d[q+Y]<0)quad(idx[q-X-Z],idx[q-X],idx[q],idx[q-Z],!s);if(s!==d[q+Z]<0)quad(idx[q-X-Y],idx[q-Y],idx[q],idx[q-X],!s)}}
  const p=Float64Array.from(P);for(let s=0;s<passos;s++)for(let i=0;i<p.length;i+=3){const v=g.em(p[i],p[i+1],p[i+2]);if(abs(v)>h)continue;const G=g.grad(p[i],p[i+1],p[i+2],h*.6),t=clamp(v,-.4*h,.4*h)*.7;p[i]-=G[0]*t;p[i+1]-=G[1]*t;p[i+2]-=G[2]*t}
  return{p,t:Uint32Array.from(T)}}
// ---- simplificação por erro quadrático (colapso de arestas em passadas)
export function enxuga(m,alvo,agr=6){let nt=m.t.length/3;if(nt<=alvo)return m;const nv=m.p.length/3,p=m.p,t=m.t,Q=new Float64Array(nv*10),err=new Float64Array(nt*4),N=new Float64Array(nt*3),morto=new Uint8Array(nt),sujo=new Uint8Array(nt);
  const nrm=(a,b,c)=>{const ux=p[3*b]-p[3*a],uy=p[3*b+1]-p[3*a+1],uz=p[3*b+2]-p[3*a+2],vx=p[3*c]-p[3*a],vy=p[3*c+1]-p[3*a+1],vz=p[3*c+2]-p[3*a+2];let x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx;const l=hypot(x,y,z)||1e-12;return[x/l,y/l,z/l]};
  for(let i=0;i<nt;i++){const a=t[3*i],b=t[3*i+1],c=t[3*i+2],n=nrm(a,b,c);N.set(n,3*i);const D=-(n[0]*p[3*a]+n[1]*p[3*a+1]+n[2]*p[3*a+2]),q=[n[0]*n[0],n[0]*n[1],n[0]*n[2],n[0]*D,n[1]*n[1],n[1]*n[2],n[1]*D,n[2]*n[2],n[2]*D,D*D];for(const v of[a,b,c])for(let j=0;j<10;j++)Q[10*v+j]+=q[j]}
  const pt=[0,0,0],verr=(q,x,y,z)=>q[0]*x*x+2*q[1]*x*y+2*q[2]*x*z+2*q[3]*x+q[4]*y*y+2*q[5]*y*z+2*q[6]*y+q[7]*z*z+2*q[8]*z+q[9],qq=new Float64Array(10);
  const custo=(a,b)=>{for(let j=0;j<10;j++)qq[j]=Q[10*a+j]+Q[10*b+j];const q=qq,det=q[0]*(q[4]*q[7]-q[5]*q[5])-q[1]*(q[1]*q[7]-q[5]*q[2])+q[2]*(q[1]*q[5]-q[4]*q[2]);const ax=p[3*a],ay=p[3*a+1],az=p[3*a+2],bx=p[3*b],by=p[3*b+1],bz=p[3*b+2];
    if(abs(det)>1e-9){const i=-1/det,x=i*(q[3]*(q[4]*q[7]-q[5]*q[5])-q[1]*(q[6]*q[7]-q[5]*q[8])+q[2]*(q[6]*q[5]-q[4]*q[8])),y=i*(q[0]*(q[6]*q[7]-q[8]*q[5])-q[3]*(q[1]*q[7]-q[5]*q[2])+q[2]*(q[1]*q[8]-q[6]*q[2])),z=i*(q[0]*(q[4]*q[8]-q[5]*q[6])-q[1]*(q[1]*q[8]-q[6]*q[2])+q[3]*(q[1]*q[5]-q[4]*q[2]));const L=hypot(ax-bx,ay-by,az-bz);if(hypot(x-(ax+bx)/2,y-(ay+by)/2,z-(az+bz)/2)<L*1.5){pt[0]=x;pt[1]=y;pt[2]=z;return abs(verr(q,x,y,z))}}
    const mx=(ax+bx)/2,my=(ay+by)/2,mz=(az+bz)/2,e1=verr(q,ax,ay,az),e2=verr(q,bx,by,bz),e3=verr(q,mx,my,mz),e=min(e1,e2,e3);if(e===e3){pt[0]=mx;pt[1]=my;pt[2]=mz}else if(e===e1){pt[0]=ax;pt[1]=ay;pt[2]=az}else{pt[0]=bx;pt[1]=by;pt[2]=bz}return abs(e)};
  const atual=i=>{const a=t[3*i],b=t[3*i+1],c=t[3*i+2];err[4*i]=custo(a,b);err[4*i+1]=custo(b,c);err[4*i+2]=custo(c,a);err[4*i+3]=min(err[4*i],err[4*i+1],err[4*i+2])};for(let i=0;i<nt;i++)atual(i);
  let vivos=nt;const total=nt;let ini=new Uint32Array(nv+1),ref=new Uint32Array(nt*3),extra=new Map();
  const refs=()=>{ini.fill(0);for(let i=0;i<total;i++)if(!morto[i])for(let j=0;j<3;j++)ini[t[3*i+j]+1]++;for(let i=0;i<nv;i++)ini[i+1]+=ini[i];const c=ini.slice();for(let i=0;i<total;i++)if(!morto[i])for(let j=0;j<3;j++)ref[c[t[3*i+j]]++]=i;extra=new Map()},de=v=>extra.get(v)||ref.subarray(ini[v],ini[v+1]);
  for(let it=0;it<140&&vivos>alvo;it++){if(it%4===0)refs();sujo.fill(0);const lim=1e-9*pow(it+3,agr);
    for(let i=0;i<total&&vivos>alvo;i++){if(morto[i]||sujo[i]||err[4*i+3]>lim)continue;for(let j=0;j<3;j++){if(err[4*i+j]>=lim)continue;const a=t[3*i+j],b=t[3*i+(j+1)%3];custo(a,b);const nx=pt[0],ny=pt[1],nz=pt[2];
        const vira=(v,o)=>{for(const r of de(v)){if(morto[r])continue;const x=t[3*r],y=t[3*r+1],z=t[3*r+2];if(x===o||y===o||z===o)continue;const s=x===v?0:y===v?1:2,u=t[3*r+(s+1)%3],w=t[3*r+(s+2)%3];let ux=p[3*u]-nx,uy=p[3*u+1]-ny,uz=p[3*u+2]-nz,vx=p[3*w]-nx,vy=p[3*w+1]-ny,vz=p[3*w+2]-nz;const lu=hypot(ux,uy,uz)||1e-12,lv=hypot(vx,vy,vz)||1e-12;ux/=lu;uy/=lu;uz/=lu;vx/=lv;vy/=lv;vz/=lv;if(abs(ux*vx+uy*vy+uz*vz)>.999)return true;let cx=uy*vz-uz*vy,cy=uz*vx-ux*vz,cz=ux*vy-uy*vx;const lc=hypot(cx,cy,cz)||1e-12;if((cx*N[3*r]+cy*N[3*r+1]+cz*N[3*r+2])/lc<.25)return true}return false};
        // vizinhança: só colapsa se a aresta tiver exatamente dois vizinhos em comum (mantém a malha fechada)
        const viz=v=>{const s=new Set();for(const r of de(v))if(!morto[r]&&(t[3*r]===v||t[3*r+1]===v||t[3*r+2]===v))for(let q=0;q<3;q++)if(t[3*r+q]!==v)s.add(t[3*r+q]);return s};if(vira(a,b)||vira(b,a))continue;const va=viz(a),vb=viz(b);let com=0;for(const v of va)if(vb.has(v))com++;if(com!==2)continue;
        p[3*a]=nx;p[3*a+1]=ny;p[3*a+2]=nz;for(let q=0;q<10;q++)Q[10*a+q]+=Q[10*b+q];const nova=[];for(const v of[a,b])for(const r of de(v)){if(morto[r])continue;const T0=t[3*r],T1=t[3*r+1],T2=t[3*r+2];if(T0!==v&&T1!==v&&T2!==v)continue;if(v===b&&(T0===a||T1===a||T2===a)){morto[r]=1;vivos--;continue}if(v===a&&(T0===b||T1===b||T2===b)){morto[r]=1;vivos--;continue}if(v===b)for(let q=0;q<3;q++)if(t[3*r+q]===b)t[3*r+q]=a;sujo[r]=1;N.set(nrm(t[3*r],t[3*r+1],t[3*r+2]),3*r);atual(r);nova.push(r)}extra.set(a,nova);extra.set(b,[]);break}}}
  const novo=new Int32Array(nv).fill(-1),P=[],T=[];for(let i=0;i<total;i++)if(!morto[i])for(let j=0;j<3;j++){const v=t[3*i+j];if(novo[v]<0){novo[v]=P.length/3;P.push(p[3*v],p[3*v+1],p[3*v+2])}T.push(novo[v])}return{p:Float64Array.from(P),t:Uint32Array.from(T)}}
// ---- malhas diretas
export const soma=(...l)=>{const m=l.flat().filter(Boolean);let np=0,nt=0;for(const a of m){np+=a.p.length;nt+=a.t.length}const p=new Float64Array(np),t=new Uint32Array(nt);let i=0,j=0;for(const a of m){p.set(a.p,i);for(let q=0;q<a.t.length;q++)t[j+q]=a.t[q]+i/3;i+=a.p.length;j+=a.t.length}return{p,t}};
export function tubo(P,lados=7,n=5,achata=1){const c=curva(P,n),p=[],t=[];let u=null;const m=c.length;for(let i=0;i<m;i++){const d=V.norm(V.sub(c[min(m-1,i+1)],c[max(0,i-1)]));if(!u){u=V.norm(V.cross(d,abs(d[2])<.9?[0,0,1]:[1,0,0]))}else u=V.norm(V.sub(u,V.mul(d,V.dot(u,d))));const v=V.cross(d,u);for(let j=0;j<lados;j++){const a=2*PI*j/lados,r=max(.04,c[i][3]);p.push(...V.add(c[i],V.add(V.mul(u,cos(a)*r),V.mul(v,sin(a)*r*achata))))}}
  for(let i=0;i<m-1;i++)for(let j=0;j<lados;j++){const a=i*lados+j,b=i*lados+(j+1)%lados,e=a+lados,f=b+lados;t.push(a,b,f,a,f,e)}const A=p.length/3;p.push(...c[0].slice(0,3),...c[m-1].slice(0,3));for(let j=0;j<lados;j++){t.push(A,(j+1)%lados,j,A+1,(m-1)*lados+j,(m-1)*lados+(j+1)%lados)}return{p:Float64Array.from(p),t:Uint32Array.from(t)}}
export const muda=(m,f)=>{const p=new Float64Array(m.p.length);for(let i=0;i<p.length;i+=3){const q=f([m.p[i],m.p[i+1],m.p[i+2]]);p[i]=q[0];p[i+1]=q[1];p[i+2]=q[2]}return{p,t:m.t}};
export const espM=m=>{const n=muda(m,([x,y,z])=>[-x,y,z]),t=n.t.slice();for(let i=0;i<t.length;i+=3){const a=t[i];t[i]=t[i+1];t[i+1]=a}return{p:n.p,t}};
export function stl(m){const n=m.t.length/3,b=Buffer.alloc(84+n*50);b.writeUInt32LE(n,80);for(let i=0;i<n;i++){let o=84+i*50+12;for(let j=0;j<3;j++){const v=m.t[3*i+j]*3;b.writeFloatLE(m.p[v],o);b.writeFloatLE(m.p[v+1],o+4);b.writeFloatLE(m.p[v+2],o+8);o+=12}}return b}
export const caixa=m=>{const b=[1e9,1e9,1e9,-1e9,-1e9,-1e9];for(let i=0;i<m.p.length;i+=3)for(let j=0;j<3;j++){b[j]=min(b[j],m.p[i+j]);b[j+3]=max(b[j+3],m.p[i+j])}return b.map(v=>+v.toFixed(1))};
export const salva=(dir,nome,m)=>{mkdirSync(dir,{recursive:true});writeFileSync(`${dir}/${nome}.stl`,stl(m));return m};
