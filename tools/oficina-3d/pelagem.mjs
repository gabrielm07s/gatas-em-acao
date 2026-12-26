// Caimento do pelo: em cada região, coordenada ao longo do fio (u) e através dele (v,w); as regiões se misturam sem degrau.
import * as L from './lib.mjs';const{min,max,clamp,ss,abs,atan2,sign,sin,cos,vn}=L;
export const peso=(a,...o)=>clamp((min(...o)-a)/9+.5);
export function fazCaimento({TR,rc,zc,R,yf,HC,Sc}){return(d,x,y,z,fn)=>{const[t,f,b,h,k]=d,wk=k<900?peso(k,t,b):0,wh=h<900?peso(h,t):0,wf=f<900?peso(f,t,h):0,wb=b<900?peso(b,t,k):0,wt=max(0,1-wk-wh-wf-wb);
  if(wk>0){const[s,a,c]=TR.em(x,y,z),fi=atan2(c,a);fn(wk,'k',s,cos(fi)*rc+s*.12,sin(fi)*rc,ss(4,50,s)*ss(TR.total+10,TR.total-16,s))}
  if(wh>0){const Y=(y-HC[1])/Sc,Z=(z-HC[2])/Sc;fn(wh,'h',y*.86-z*.5,y*.5+z*.86,x,ss(-38,-4,Y)*(1-.7*ss(24,36,Z)))}
  if(wf>0)fn(wf,'f',z-y*.2,x,y,ss(24,90,z));if(wb>0)fn(wb,'b',z-y*.35,x,y+z*.35,ss(24,90,z));
  if(wt>0){const fr=ss(yf[0],yf[1],y),an=atan2(abs(x),z-zc),sg=sign(x)||1,ba=ss(2.0,2.6,an);if(fr<1){if(ba<1)fn(wt*(1-fr)*(1-ba),'t',y,sg*(an*R-.5*y*ss(.1,1.3,an)),sg*9,1);if(ba>0)fn(wt*(1-fr)*ba,'t',y,x,2.2,1)}if(fr>0)fn(wt*fr,'p',-z*.95+y*.3,y*.95+z*.3,x,1)}}}
// três espessuras de fio (mecha, fio, fiapo), cada uma de -0,5 a 0,5
export const fazFios=cai=>{const a=[0,0,0,0];return(d,x,y,z)=>{a[0]=a[1]=a[2]=a[3]=0;cai(d,x,y,z,(w,g,u,v,q,am)=>{a[0]+=w*(vn(u/56+1.7,v/6.4,q/6.4)-.5);a[1]+=w*(vn(u/34+8,v/2.9,q/2.9)-.5);a[2]+=w*(vn(u/22+3,v/1.35,q/1.35)-.5);a[3]+=w*am});return a}};
