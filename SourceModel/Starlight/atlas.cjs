/* Original UV artwork, painted in local coordinates. Node.js + Inkscape + ImageMagick.
   No source photographs or external textures. Usage: node SourceModel/Starlight/atlas.cjs */
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),cp=require('node:child_process'),os=require('node:os');
const root=path.resolve(__dirname,'../..');
function face(q,side) {
 const svg=require("./portrait.cjs")(q,side);
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'atlas-'));
 try{
 fs.writeFileSync(path.join(tmp,'face.svg'),svg);
 cp.execFileSync('inkscape',['face.svg','-o','face.png','--export-png-color-mode=RGBA_8'],{cwd:tmp});
 return cp.execFileSync('convert',['face.png','-depth','8','rgba:-'],{cwd:tmp,maxBuffer:side*side*6});
 } finally{for(let f of ['face.svg','face.png'])fs.rmSync(path.join(tmp,f),{force:true});fs.rmdirSync(tmp)}
}
function png(out,N,buf){
 const pack=n=>{let a=Buffer.alloc(4);a.writeUInt32BE(n>>>0);return a},cat=Buffer.concat;
 const chunk=(s,data)=>{const d=cat([Buffer.from(s),data]);return cat([pack(data.length),d,pack(zlib.crc32(d))])};
 const lines=Buffer.alloc(N*(1+N*4));
 for(let j=0;j<N;j++){
   const p=j*(N*4+1);lines[p]=1;
   for(let i=0;i<N*4;i++){let n=j*4*N+i;lines[p+1+i]=buf[n]-(i>=4?buf[n-4]:0)}
 }
 fs.writeFileSync(out,cat([Buffer.from([137,80,78,71,13,10,26,10]),chunk('IHDR',cat([pack(N),pack(N),Buffer.from([8,6,0,0,0])])),chunk('IDAT',zlib.deflateSync(lines,{level:9})),chunk('IEND',Buffer.alloc(0))]));
}
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sin=Math.sin,cos=Math.cos,PI=Math.PI,exp=Math.exp,abs=Math.abs,gauss=x=>exp(-x*x);
const RGB=h=>[parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16)];
const palette='272143 393468 574f8f 7162c8 f8ca76 fff0bd b67549 fff7fa dad0f3 b3a2db ffdcca efa7a0 9888fa 6964cb c5b1fc f2b2ff 84dcff ebc4ff a78bff 648df4 fff1ae fde4f4 4598d7 f3a2da 4b4276 302956 191a3a bfa3ff c37aaa ffbaa4 fffbf3 9579f3'.split(' ').map(RGB);
const hairStops=[
 '7d77db 8b85f5 9d98ff a099ff b797fa c2a2fa',
 '7775d7 8a87f2 9a98ff bc9bff e69cff ffb4f5',
 '7473d3 8385ea 9295fa 979dfb c190ff e992fa',
 '635ac2 807ceb 9298fa 99b3ff b588ff de95ff'].map(a=>a.split(' ').map(RGB));
const lerp=(a,b,t)=>a.map((v,k)=>v+(b[k]-v)*t);
function sample(st,t){let s=clamp(t)* (st.length-1),k=Math.min(st.length-2,Math.floor(s));return lerp(st[k],st[k+1],s-k)}
const iridescent='8459bd bc88ff 73cfff b4efff e3afe9 887ae5 77b5fa f29ee8 956af0'.split(' ').map(RGB);
function atlas(name,N,tail){
 const q=name.endsWith('Chibi'),skin=face(q,N/2),B=()=>Buffer.alloc(N*N*4),diff=B(),mr=B(),norm=B(),em=B(),ctl=B();
 const glb=B();
 for(let y=0,p=0;y<N;y++)for(let x=0;x<N;x++,p+=4){
  let X=(x+.5)*1024/N,Y=(y+.5)*1024/N, c=[95,85,180],m=0,s=78,e=0,coat=0,nx=0,ny=0,sh=1;
  if(Y<512 && X<512){
    let k=(y*(N>>1)+x)*4;c=[skin[k],skin[k+1],skin[k+2]];
    let ex=(abs(X/2-128)-49)/21,ey=(248-Y/2-(q?75:85))/(q?21:18);
    if(ex*ex+ey*ey<1){s=150;coat=28;e=.055}
  }else if(Y<512){
    let id=(X-512)>>7,t=clamp((Y-8)/496),u=clamp((X%128-6)/116);
    const a=(u-.5)*PI*2, f=.5+.5*cos(a),curve=u+.008*sin(6*t+id);
    c=sample(hairStops[id],t);
    const comb=sin(74*curve+id)+.65*cos(161*curve)+.4*sin(297*curve);
    let streak=gauss(72*(curve-.355))+.65*gauss(52*(curve-.617));
    let w=t-(id==0?.33:id==3?.63:.29)+.021*cos(a*3)-.023*cos(4*a)+.004*comb;
    let glint=.20*gauss(w/.052)+.25*gauss(w/.014)*clamp(comb+.3)+.15*gauss((t-.70-.02*cos(a*4))/.048);
    sh=(.82+.17*f+.036*cos(2*a)+.018*comb+.10*streak)*(1-.12*gauss((u-.25)/.012)-.1*gauss((u-.75)/.012));
    c=lerp(c,[236,226,255],glint*(.44+.56*f));s=100+Math.round(5*comb);nx=4*comb;
  }else if(Y<768){
    let id=X>>8,u=clamp((X%256-7)/242),t=clamp((Y-519)/242),a=u*PI*2;
    if(id===0){
      c=lerp([38,34,79],[76,64,136],t*.72+.22*sin(PI*t));sh=.95+.052*cos(6*a)+.02*cos(14*a);
      let A=abs((u*8)%1-.5),B=abs(t-.79-.11*cos(2*a)),g=clamp(1-(A/.073+B/.039));
      if(t>.6)c=lerp(c,[250,204,141],g);
      nx=2*cos(6*a);s=73;
    }else if(id===1){c=lerp([189,172,223],[255,249,255],.50+.5*sin(3*t));sh=.982+.018*cos(8*a);s=48;nx=1.4*sin(16*a)}
    else if(id===2){c=sample(iridescent,.5+.5*sin(a+.55*sin(4*t)+.3*t));sh=.9+.13*sin(3.14*t)+.058*cos(17*a+t*2);m=48;coat=40;s=155;e=.12;nx=4*sin(17*a)}
    else{c=lerp([255,228,211],[242,161,155],.5*gauss((t-.05)/.13)+.34*gauss((t-.48)/.09)+.22*gauss((t-.96)/.12));sh=.95+.05*cos(a);s=63;}
  }else{
    let id=((Y-768)>>6)*16+(X>>6),u=clamp((X%64-6)/52),t=clamp((Y%64-6)/52);
    c=palette[id%32];if(id>=32)sh=.88+.12*sin(t*PI);
    if(id===32)c=lerp([46,22,54],[83,35,60],t);
    if(id===33)c=[178,112,109];
    if(id===34)c=[107,77,146];
    if(id===35)c=[254,242,231];
    if([4,5,6].includes(id%32)){m=147;s=157;coat=34;sh*=.88+.13*sin(3.14*t)+.095*cos(u*6.28)}
    if(id%32>=16&&id%32<=23){m=54;s=162;coat=57;e=.30; sh*=.91+.095*t}
    if(id%32==10)sh*=.96+.04*sin(3.14*t);
  }
  for(let k=0;k<3;k++){diff[p+k]=clamp(Math.round(c[k]*sh),0,255);em[p+k]=Math.round(e*diff[p+k])}
  diff[p+3]=em[p+3]=norm[p+3]=glb[p+3]=255;mr[p]=m;mr[p+1]=coat;mr[p+3]=s;glb[p]=255;glb[p+1]=255-s;glb[p+2]=m;
  norm[p]=128+Math.round(nx);norm[p+1]=128+Math.round(ny);norm[p+2]=Math.round(Math.sqrt(127*127-nx*nx-ny*ny)+128);
 }
 const dir=path.join(root,'Art',name);fs.mkdirSync(dir,{recursive:true});
 for (let [key,buf] of Object.entries({BaseColor:diff,Normal:norm,MaskMap:mr,Emissive:em,ControlMask:ctl})){
   png(path.join(dir,name+tail+'_'+key+'.png'),N,buf);
   if(tail)fs.copyFileSync(path.join(dir,name+tail+'_'+key+'.png'),path.join(dir,name+'_LOD2_'+key+'.png'))
 }
 if(!tail)png(path.join(__dirname,name+'_ORM.png'),N,glb);
}
for(const name of ['StarlightChibi','StarlightMuse']){atlas(name,2048,'');atlas(name,512,'_LOD1');console.log(name)}
