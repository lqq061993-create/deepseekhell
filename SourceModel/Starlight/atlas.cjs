/* Original UV artwork, painted in local coordinates. Node.js + Inkscape + ImageMagick.
   No source photographs or external textures. Usage: node SourceModel/Starlight/atlas.cjs */
const fs=require('node:fs'),path=require('node:path'),zlib=require('node:zlib'),cp=require('node:child_process'),os=require('node:os');
const root=path.resolve(__dirname,'../..');
function face(q,side) {
 const grad=(id,stops,rad=false)=>'<'+(rad?'radialGradient':'linearGradient x1="0%" y1="0%" x2="0%" y2="100%"')+' id="'+id+'">'+stops.map(([t,c,a=1])=>'<stop offset="'+t+'" stop-color="#'+c+'" stop-opacity="'+a+'"/>').join('')+'</'+(rad?'radialGradient':'linearGradient')+'>';
 const defs=grad('skin',[[0,'e99795'],[.32,'f9c7b7'],[.55,'ffdfce'],[.75,'ffe3d6'],[.9,'ffe8d9'],[1,'fccebc']])+grad('blush',[[0,'ff858c',.70],[.38,'ff9494',.45],[1,'ffb1a8',0]],true)+grad('lid',[[0,'a96885',.77],[1,'ffc1bd',0]])+grad('lash',[[0,'211634'],[.57,'311836'],[1,'8d3e4a']])+grad('cornea',[[0,'956793'],[.42,'f4e3ef'],[.65,'fff9fc'],[1,'fff7ef']])+grad('gold',[[0,'34183b'],[.32,'72394a'],[.61,'d68637'],[.82,'ffc84a'],[1,'fff7ab']])+grad('rose',[[0,'231539'],[.3,'502259'],[.62,'b13892'],[.84,'fe72c1'],[1,'ffcae2']])+grad('pupil',[[0,'211431'],[.72,'411938'],[1,'84385f']])+grad('lit',[[0,'ffffff',1],[.23,'fff7f1',.84],[1,'ffdaf0',0]],true);
 const dot=(x,y,rx,ry,fill,a=1)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+fill+'" opacity="'+a+'"/>';
 const spark=(x,y,w,h,c)=>'<path fill="'+c+'" d="M '+x+' '+(y-h)+' q '+w*.16+' '+h*.86+' '+w+' '+h+' q '+(-w*.84)+' '+h*.15+' '+(-w)+' '+h+' q '+(-w*.13)+' '+(-h*.85)+' '+(-w)+' '+(-h)+' q '+w*.85+' '+(-h*.16)+' '+w+' '+(-h)+'"/>';
 const eye=(s)=>{
  let gold=s>0, id=gold?'gold':'rose', col=gold?'#ffe587':'#ff99ef', edge=gold?'#633242':'#44183e', ep='M-31 -7 Q-17 -27 4 -26 Q28 -26 30 -4 Q24 21 5 22 Q-19 23 -31 -7Z';
  let str=dot(58*s,-49,37,20,'url(#blush)')+'<g transform="translate('+(s*49)+' '+(q?-75:-81)+') scale('+(s*(q?1.015:.98))+' '+(q?1:.84)+')">';
  for(let j=0;j<4;j++)str+='<path d="M'+(j*5+1)+' 28 l-2.8 5" stroke="#e98687" stroke-width=".85" opacity=".72"/>';
  str+='<path d="M -32 -3 C-24 -45 30 -40 34 -18 L29 -1Z" fill="url(#lid)"/><path d="M -30 -17 Q -14 -37 13 -34 Q-11 -39 -30 -19Z" fill="#ac626d"/>';
  str+='<clipPath id="m'+id+'"><path d="'+ep+'"/></clipPath><path d="'+ep+'" fill="url(#cornea)"/><g clip-path="url(#m'+id+')">';
  str+=dot(-1,-1,19.6,25.3,edge)+dot(-1,0,18.3,23.4,'url(#'+id+')');
  str+='<path d="M-18 4 Q-15 17 -2 23 Q15 22 17 4 Q14 12 8 11 Q-6 20 -18 4Z" fill="'+col+'" opacity=".8"/>';
  for(let i=0;i<24;i++) {
    let a=i*Math.PI/23;
    str+='<path d="M'+(-1+17*Math.cos(a))+' '+(22*Math.sin(a))+'l '+(-4.2*Math.cos(a))+' '+(-4.2*Math.sin(a))+'" stroke="#fff2d1" opacity="'+(.14+.22*(i%2))+'" stroke-width=".82"/>';
  }
  str+=dot(-.6,-3,6.3,12,'url(#pupil)')+dot(-1,-4,3.25,9,'#241330')+dot(-2,15,12,9,'url(#lit)',.56);
  str+=spark(-.9,1,3.1,6.5,gold?'#fff4b7':'#ffc7ee')+dot(-1,-1,1.8,3,'#fff2f8');
  str+=dot(-s*11,-10,9,10,'url(#lit)',.46)+dot(-s*10,-11,3.9,4.6,'#fff')+dot(10*s,-5,2.25,2.2,'#fff')+dot(-s*3,-17,1.3,1.6,'#fff')+spark(10*s,10,3,4.6,'#fff5e0')+dot(-s*9,14,2,1.5,'#fff')+dot(-s*13,10,1.3,1.3,'#fff4d4');
  str+='</g><path fill="url(#lash)" d="M-35 -6 Q-19 -35 8 -31 Q20 -30 26 -26 L32 -33 L31 -24 Q35 -22 40 -23 L34 -18 L46 -16 Q39 -10 34 -6 Q29 10 18 16 Q28 7 25 -8 Q23 -22 6 -22 Q-20 -23 -35 -6 Z M18 -27 Q24 -33 23 -36 Q27 -31 26 -25Z"/>';
  str+='<path fill="#6c3245" d="M-16 15 Q-4 26 18 16 Q1 29 -16 15 M21 13 L31 8 L24 14 L29 14L19 18Z"/>';
  str+='<path d="M-12 -26 Q-2 -30 7 -28 L4 -26Z" fill="#906896"/><path d="M-24 -52 Q-3 -73 25 -56 Q-1 -68 -24 -49Z" fill="#764177"/>';
  return str+'</g>';
 };
 let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+side+'" height="'+side+'" viewBox="-128 -248 256 256"><defs>'+defs+'</defs><rect x="-128" y="-248" width="256" height="256" fill="url(#skin)"/>'+eye(-1)+eye(1);
 svg+=dot(-1,-54,11,8,'url(#blush)',.54)+dot(-1,-53,3,1.5,'#fff6e9')+dot(0,-24,16,4,'url(#blush)',.5)+dot(1,-24,5,1.15,'#fff5eb')+'<path d="'+(q?'M-12 -31 Q-6 -26 0 -30 Q5 -26 13 -32':'M-15 -32 Q-4 -25 13 -35')+'" stroke="#9b4b5a" stroke-width="1.75" fill="none" stroke-linecap="round"/>'+dot(-34,-45,1.8,.98,'#fffbeb')+dot(36,-45,1.8,.98,'#fffbeb')+'</svg>';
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
 '6964c5 8b85f5 9d98ff a099ff b797fa c2a2fa',
 '5b5db0 8581ea 9a98ff bc9bff e69cff ffb4f5',
 '5152ac 7474d6 838aec 979dfb c190ff e992fa',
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
    let ex=(abs(X/2-128)-49)/21,ey=(248-Y/2-(q?75:81))/(q?23:19);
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
