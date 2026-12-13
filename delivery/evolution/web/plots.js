"use strict";

// All geometry is drawn from the current Python response.
const Plot = (() => {
  const teal = "#006d68", rust = "#c85f24", navy = "#173a4e";
  const spectrum = [[18,53,90],[17,105,145],[32,166,163],[129,207,176],[244,211,129],[229,128,66]];
  const palette = Array.from({length:256}, (_, i) => {
    const t = i / 255 * (spectrum.length - 1);
    const j = Math.min(spectrum.length - 2, Math.floor(t));
    return "rgb(" + spectrum[j].map((v,k) => Math.round(v + (t-j)*(spectrum[j+1][k]-v))).join(",") + ")";
  });
  const color = v => palette[Math.max(0, Math.min(255, Math.round(255*v)))];
  const ratio = (x, low, high) => (x-low) / (high-low || 1);
  const number = x => Math.abs(x) < 1e-10 ? "0" : Number(x.toPrecision(4)).toString();
  function canvas(node) {
    const width = node.clientWidth, height = node.clientHeight;
    const dpr = Math.min(window.devicePixelRatio, 2);
    node.width = Math.round(width*dpr);
    node.height = Math.round(height*dpr);
    const ctx = node.getContext("2d");
    ctx.scale(dpr, dpr);
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.font = "12px Consolas, monospace";
    return {ctx,width,height};
  }
  function path(ctx, points, stroke, weight=1, fill=null) {
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (let i=1; i<points.length; i++) ctx.lineTo(...points[i]);
    if (fill) {
      ctx.closePath();
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = weight;
      ctx.stroke();
    }
  }
  function arrow(ctx, x, y, dx, dy, ink, halo=false) {
    const length = Math.hypot(dx, dy);
    if (length < 1) return;
    const a = Math.min(4.6, length*0.42), u = a*dx/length, v = a*dy/length;
    const xx = x+dx, yy = y+dy;
    const points = [[x,y],[xx,yy],[xx-u+0.6*v, yy-v-0.6*u],[xx,yy],[xx-u-0.6*v,yy-v+0.6*u]];
    if (halo) path(ctx, points, "#072d4480", 3.5);
    path(ctx, points, ink, 1.55);
  }
  function dot(ctx,x,y,r,ink) {
    ctx.beginPath();
    ctx.arc(x,y,r,0,Math.PI*2);
    ctx.fillStyle=ink;
    ctx.fill();
  }
  function cloud(node, values, m, field, low, high, rotation, top) {
    const {ctx,width,height} = canvas(node);
    const {n,values:positions}=m;
    const squash=top?1:0.64, rise=top?0:0.25;
    const R=Math.min((width-35)/2.16,(height-29)/(2*squash+rise));
    const project=(x,y,z=0)=>[width/2+R*x,height/2+R*(-squash*y+rise*(0.5-z))];
    const [cx,cy]=project(0,0);
    const inner=Math.exp(-m.width);
    ctx.beginPath();
    for(const r of [1,inner]) {
      ctx.moveTo(cx+R*r,cy);
      ctx.ellipse(cx,cy,R*r,R*r*squash,0,0,Math.PI*2);
    }
    ctx.fillStyle="#eaf1f3";
    ctx.fill("evenodd");
    ctx.strokeStyle="#b4cbd1";
    ctx.stroke();
    const size=R*Math.sqrt(2*Math.PI*m.width/n)*0.49;
    const points=[];
    for(let i=0;i<n;i++) {
      const r=Math.exp(positions[i]-.5*m.width);
      const a=rotation+positions[n+i], cs=Math.cos(a), sn=Math.sin(a);
      const z=ratio(values[field*n+i],low,high);
      const [x,y]=project(r*cs,r*sn,z);
      points.push({i,x,y,z,r,cs,sn});
    }
    points.sort((a,b)=>b.r*b.sn-a.r*a.sn);
    const arrows=[];
    const spacing=Math.max(32,0.235*R);
    for (const p of points) {
      const {x,y,r,z}=p;
      const radius=Math.max(1.1,Math.min(9,size*r));
      if(!top) dot(ctx,x,y+.7,radius+.35,"#12365038");
      dot(ctx,x,y,radius,color(z));
      if(arrows.every(q=>(q.x-x)**2+(q.y-y)**2>spacing**2)) arrows.push(p);
    }
    for (const {x,y,i,sn,cs,z} of arrows) {
      const v=values[n+i], w=values[2*n+i];
      const len=Math.min(18,R*.123)/Math.max(1e-8,Math.hypot(v,w));
      const dx=(v*cs-w*sn)*len, dy=-(v*sn+w*cs)*squash*len;
      arrow(ctx,x-dx/2,y-dy/2,dx,dy,z<.39?"#fff":navy);
    }
    if (!top && width>405) {
      const a=35,b=height-29;
      for (let k=0;k<2;k++) {
        const t=rotation+k*Math.PI/2, dx=24*Math.cos(t), dy=-16*Math.sin(t);
        arrow(ctx,a,b,dx,dy,navy);
        ctx.fillStyle=navy;
        ctx.fillText(k?"y":"x",a+dx-3,b+dy+(dy<0?-5:11));
      }
    }
  }
  function lines(node,xs,series,progress=1,origin=false,scattered=false) {
    const {ctx,width,height}=canvas(node);
    const x0=68, x1=width-32, y0=19, y1=height-32;
    const bottom=origin?0:Math.min(...series.flatMap(a=>Array.from(a)));
    const top=Math.max(...series.flatMap(a=>Array.from(a)));
    const pad=Math.max((top-bottom)*0.1,1e-7);
    const lo=origin?0:bottom-pad, hi=top+pad;
    const X=i=>x0+(x1-x0)*ratio(xs[i],xs[0],xs[xs.length-1]);
    const Y=v=>y1-(y1-y0)*ratio(v,lo,hi);
    ctx.fillStyle="#536e79";
    ctx.textAlign="right";
    for (let i=0;i<=4;i++) {
      const z=lo+(hi-lo)*i/4;
      path(ctx,[[x0,Y(z)],[x1,Y(z)]],"#dfebeb");
      ctx.fillText(number(z),x0-9,Y(z)+4);
    }
    ctx.textAlign="center";
    for(let j=0;j<=4;j++) {
      const i=Math.round((xs.length-1)*j/4);
      ctx.fillText(number(xs[i]),X(i),y1+21);
    }
    const end=Math.max(0,Math.min(xs.length-1,Math.round(progress*(xs.length-1))));
    for (const [j,ys] of series.entries()) {
      const points=[];
      for (let i=0;i<=end;i++) points.push([X(i),Y(ys[i])]);
      const ink = j===0?teal:rust;
      if(scattered && j===0) {
        for(const [x,y] of points) dot(ctx,x,y,2,"#006d6880");
        continue;
      }
      ctx.setLineDash(j===0?[]:[7,6]);
      path(ctx,points,ink,j===0?3:2);
      ctx.setLineDash([]);
      for (const p of (origin ? points : [points[end]])) {
        ctx.beginPath();
        ctx.arc(...p,j?3.2:5,0,2*Math.PI);
        ctx.fillStyle=ink;
        ctx.fill();
      }
    }
  }
  function map(node,x,values,low,high,kind) {
    const {ctx,width,height}=canvas(node);
    const x1=[],x2=[];
    for (let i=0;i<x.length;i+=2) {x1.push(x[i]);x2.push(x[i+1]);}
    const xmin=Math.min(...x1),ymin=Math.min(...x2);
    const dx=Math.max(...x1)-xmin,dy=Math.max(...x2)-ymin;
    const s=Math.min((width-66)/dx,(height-60)/dy);
    const side=s*dx/Math.max(1,new Set(x1).size-1);
    for(let i=0;i<x1.length;i++) {
      const u=width/2+s*(x1[i]-xmin-dx/2),v=height/2-s*(x2[i]-ymin-dy/2);
      if (kind==="vector") {
        const a=values[2*i],b=values[2*i+1],scale=36/high;
        arrow(ctx,u,v,a*scale,-b*scale,color(Math.hypot(a,b)/high));
        ctx.fillStyle=navy;
        ctx.fillRect(u-1.4,v-1.4,2.8,2.8);
      } else {
        ctx.fillStyle=color(ratio(values[i],low,high));
        if (kind==="bed") {
          ctx.fillRect(u-side/2,v-side/2,side+0.7,side+0.7);
        } else {
          ctx.beginPath();ctx.arc(u,v,5,0,2*Math.PI);ctx.fill();
        }
      }
    }
  }
  function signedMap(node, bed, m) {
    const {ctx,width,height}=canvas(node);
    const n=m.n, x0=54, y0=12, w=width-x0-22, h=height-y0-31;
    const limit=Math.max(Math.abs(Math.min(...bed)), Math.max(...bed));
    ctx.fillStyle="#f3f7f7";
    ctx.fillRect(x0,y0,w,h);
    const radius=Math.min(6,.38*Math.sqrt(w*h/n));
    for(let i=0;i<n;i++) {
      const tint=bed[i]<0 ? [20,104,160] : [198,83,28];
      const a=Math.sqrt(Math.abs(bed[i])/(limit||1));
      const ink="rgb("+tint.map(c=>Math.round(217*(1-a)+a*c)).join(",")+")";
      dot(ctx,x0+w*(m.values[i]/m.width+.5),y0+h*(1-m.values[n+i]/(2*Math.PI)),radius,ink);
    }
    ctx.fillStyle="#536e79";
    ctx.textAlign="right";
    for(const [j,label] of [[0,"0"],[.5,"\u03c0"],[1,"2\u03c0"]])
      ctx.fillText(label,x0-8,y0+h*(1-j)+4);
    ctx.textAlign="center";
    for(let j=0;j<5;j++)
      ctx.fillText(number(Math.exp(m.width*(j/4-.5))),x0+w*j/4,y0+h+21);
    return limit;
  }
  return {cloud,lines,map,signedMap,number};
})();
