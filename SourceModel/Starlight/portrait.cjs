// UV artwork. Coordinates in the same chin-centred space as portrait.py.
// The low-frequency painting remains on the face for the last LOD.
module.exports=function portrait(q,side) {
 const ellipse=(x,y,rx,ry,fill,a=1)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+fill+'" opacity="'+a+'"/>';
 const grad=(id,stops,rad=false)=>'<'+(rad?'radialGradient':'linearGradient x1="0%" y1="0%" x2="0%" y2="100%"')+' id="'+id+'">'+stops.map(([t,c,a=1])=>'<stop offset="'+t+'" stop-color="#'+c+'" stop-opacity="'+a+'"/>').join('')+'</'+(rad?'radialGradient':'linearGradient')+'>';
 const P=(d,c,a=1)=>'<path d="'+d+'" opacity="'+a+'" fill="'+c+'"/>';
 const defs=grad('skin',[[0,'eba495'],[.32,'ffd9c9'],[.55,'ffe6d7'],[.75,'ffebdf'],[.91,'ffebe0'],[1,'ffe5d9']])+
 grad('blush',[[0,'ff908c',.60],[.45,'ffa091',.35],[1,'ffaca0',0]],true)+
 grad('white',[[0,'885b86'],[.15,'d6b3ce'],[.37,'f8f1f5'],[.65,'fffaff'],[1,'fff3eb']])+
 grad('ink',[[0,'24152f'],[.47,'341839'],[.94,'87383f']])+
 grad('amber',[[0,'351638'],[.29,'803d45'],[.49,'c8753e'],[.74,'ffbf50'],[1,'fffbb0']])+
 grad('sakura',[[0,'1d123a'],[.29,'512367'],[.54,'a83288'],[.76,'f966b9'],[1,'ffcae6']])+
 grad('warm',[[0,'fff8ba'],[.52,'ffed83',.76],[1,'ffd76a',0]],true)+
 grad('pink',[[0,'ffe9ff'],[.5,'ff9fe6',.74],[1,'ff67bc',0]],true)+
 grad('pupil',[[0,'23133b'],[.75,'622856'],[1,'ad5380']])+
 grad('shine',[[0,'ffffff'],[.24,'fffdfc',.88],[1,'fffafa',0]],true);
 const eye=(d)=>{
   const gold=d>0,id=gold?'amber':'sakura',edge=gold?'#73363f':'#522259';
   const cx=q?50:50, cz=q?75:85;
   let art=ellipse(d*63,q?-46:-57,38,21,'url(#blush)',.71);
   art+='<g transform="translate('+(d*cx)+' '+(-cz)+') scale('+d+' '+(q?1:.84)+')">';
   let shape=[];
   for (let i=0;i<128;i++){
     let a=Math.PI*2*i/128,t=.5-.5*Math.cos(a), b=Math.sin(a);
     let x=-28+57*t, y=-5-(q?1.5:5.8)*t-(b>=0?14*(.77+.46*t):27*(1.04-.08*t))*b;
     shape.push((i?'L':'M')+x+' '+y)
   }
   const clip=shape.join('')+'Z';
   art+=ellipse(1,-19,37,15,'url(#blush)',.45)+P('M-26 -19 Q-16 -33 3 -32 Q-13 -29 -26 -19','#b26873',.88)
     +'<clipPath id="lens'+id+'">'+P(clip,'#fff')+'</clipPath>'+P(clip,'url(#white)')+'<g clip-path="url(#lens'+id+')">';
   let x=q?-2:-2.4, w=q?17.6:17.1;
   art+=ellipse(x,-.4,w+1.25,22.1,edge)+ellipse(x,.1,w,21.55,'url(#'+id+')');
   for(let i=0;i<46;i++){
     let a=i*2*Math.PI/46, l=1.9+3*Math.sin(1.95*i)**2;
     art+='<path d="M'+(x+(w-.6)*Math.cos(a))+' '+(21.1*Math.sin(a))+'l '+(-l*Math.cos(a))+' '+(-1.35*l*Math.sin(a))+'" stroke="'+(i%3?'#fff1c9':edge)+'" opacity="'+(.045+.135*Math.sin(a)**2)+'" stroke-width="'+(.52+i%3*.2)+'"/>';
   }
   art+=P('M-19 3 Q-13 10 -9 8 Q-1 5 5 9 Q10 10 15 1 Q14 22 -3 22 Q-15 22 -19 3',gold?'#ffe584':'#ff83d0',.70);
   art+=ellipse(-1,15,15,12,gold?'url(#warm)':'url(#pink)')+ellipse(x,-2.6,q?4.25:4.6,q?7.3:8.8,gold?'#7c3830':'url(#pupil)',.95)+ellipse(x,-3.6,2.3,5.3,gold?'#743132':'#411d4b',.84);
   art+=ellipse(x-.8,-12,5.8,6.4,'url(#shine)',.40)+ellipse(x-.8,-12,2.2,2.65,'#fffaf3');
   art+=ellipse(-16,-7,4.65,1.85,'#fff',.94)+ellipse(11,-8.3,3.35,1.74,'#fff',.97);
   art+=ellipse(-11,12.8,1.65,1.1,'#fff',.87)+ellipse(10.6,7,.96,1.42,'#fff2fb',.8)+ellipse(3,16,1.35,1.6,'#fffde7',.82);
   art+='</g>';
   art+=P(q?'M-30 -5 Q-22 -24 -4 -26 C10 -30 19 -26 27 -21 L35 -21 L33 -16 L47 -13 L34 -6 Q30 6 22 12 Q28 3 25 -9 Q21 -22 4 -20 Q-15 -20 -30 -5Z':'M-30 -5 C-21 -23 -4 -31 10 -31 Q21 -31 29 -27 L40 -30 L36 -23 L47 -21 L35 -11 Q32 2 24 9 Q29 -4 26 -15 Q18 -24 6 -23 Q-13 -23 -30 -5Z','url(#ink)');
   art+=P('M6 -24 Q14 -26 16 -34 Q17 -27 14 -24 M21 -21 Q29 -22 32 -29 Q32 -20 28 -19','#301631');
   art+=P('M-29 -6 Q-23 -18 -13 -20 Q-25 -11 -30 -2 M-12 18 Q-6 22.5 7 19.6 Q-4 24 -12 18 M17 16 L24 12 L20 16Z','#913e4e',.8);
   art+=P('M-15 -62 Q-4 -75 29 -58 Q4 -68 -14 -59Z','#694687',.95);
   art+=ellipse(-17,25,1.2,.68,'#fffbf7',.84);
   for(let k=0;k<3;k++)art+=P('M'+(k*4+4)+' 25 l-1.8 3.5 l.5 0Z','#eb847d',.58);
   return art+'</g>'
 };
 let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+side+'" height="'+side+'" viewBox="-128 -248 256 256"><defs>'+defs+'</defs>'+P('M-128 -248H128V8H-128Z','url(#skin)')+eye(-1)+eye(1);
 const y=q?-53:-59;
 svg+=ellipse(0,y,10,6,'url(#blush)',.29)+ellipse(-1,y-1,3.25,1.68,'#fffaf5')+ellipse(-1.4,y+2,.8,.63,'#db8c7f',.78);
 // Only a soft blush and one matching hairline smile; no bright horizontal lip band.
 svg+=ellipse(.3,q?-27:-33,13,5,'url(#blush)',.12);
 svg+=q?'<path d="M-11.3 -29.35 Q-7 -28 -1.9 -28.03 M1.7 -28.02 Q7 -28 11.4 -29.34" fill="none" stroke="#b77671" stroke-width=".70" stroke-linecap="round"/>':'<path d="M-11.8 -35.32 Q0 -32.68 11.9 -35.34" fill="none" stroke="#b77671" stroke-width=".77" stroke-linecap="round"/>';
 svg+='</svg>';
 return svg;
}
