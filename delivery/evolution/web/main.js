"use strict";

const el = id => document.getElementById(id);
const fields = ["水深 h","径向速度 V","切向速度 W","床面 B"];
const number = Plot.number;
const sci = x => x===0?"0":x.toExponential(2);
let active="dual", source="outlet", layer=0, rotation=-0.67;
let request=null, current=null, playing=false, tick=0, timer=0, radialStart=0;
let norms=null, seekTimer=0;
const position=el("position");

function status(message,busy=false) {
  el("status").classList.toggle("busy",busy);
  el("status").querySelector("span").textContent=message;
}
function pressed(box,button) {
  for (const b of box.querySelectorAll("button")) b.setAttribute("aria-pressed",String(b===button));
}
function labels(node,rows) {
  node.replaceChildren();
  for (const [key,value] of rows) {
    const item=document.createElement("div");
    for (const [tag,text] of [["span",key],["strong",value]]) {
      const child=document.createElement(tag);
      child.textContent=text;
      item.append(child);
    }
    node.append(item);
  }
}
function values(m) {
  const raw=atob(m.fields);
  const result=new Float32Array(Uint8Array.from(raw,c=>c.charCodeAt(0)).buffer);
  delete m.fields;
  return result;
}
function remember(m) {
  if (m.error) throw new Error(m.error);
  if (current) current.values.fill(0);
  const numeric=values(m);
  current={...m,values:numeric};
}
function clearFields() {
  for (const node of document.querySelectorAll("#curves figcaption span")) node.textContent="";
  if(current) current.values.fill(0);
  current=null;
  norms=null;
  for(const canvas of document.querySelectorAll("canvas")) canvas.width=0;
}
function playingState(value) {
  playing=value;
  el("play").textContent=playing?"Ⅱ 暂停":tick===120?"↻ 重播":"▶ 运行";
}
function stop() {
  clearTimeout(seekTimer);
  if (request) request.abort();
  request=null;
  playingState(false);
  cancelAnimationFrame(timer);
  status("本机 · 已暂停");
}
function seed() {
  if (!el("seed").value || !el("seed").checkValidity()) throw new Error("种子应为 0 到 4294967295 之间的整数。");
  return Number(el("seed").value);
}
async function post(route,body,signal) {
  const response=await fetch("/"+route,{method:"POST",cache:"no-store",signal,
    headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
  if (!response.ok) throw new Error((await response.json()).error || "无法加载本机数据。");
  return response;
}
async function readFrames(response,signal) {
  const reader=response.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending="";
  while (!signal.aborted) {
    const {done,value}=await reader.read();
    if(done) break;
    const lines=(pending+value).split("\n");
    pending=lines.pop();
    for (const line of lines) {
      if(!line||signal.aborted) continue;
      remember(JSON.parse(line));
      tick=current.step;
      position.value=tick;
      renderDual();
      status(playing?"Python · 实时推进":"本机 · 已暂停");
    }
  }
}
function interval(x) {
  const low=Math.min(...x),high=Math.max(...x);
  const margin=Math.max(1e-6,(high-low)*.08);
  return [low-margin,high+margin];
}
function renderDual() {
  const m=current;
  if (!m) return;
  const n=m.n, both=m.values;
  const data=[both.subarray(2*n,6*n),both.subarray(6*n,10*n)];
  const layers=data.map(a=>a.subarray(layer*n,(layer+1)*n));
  const span=interval([...layers[0],...layers[1]]);
  if (!norms) norms=[];
  if (norms[layer]) {
    span[0]=Math.min(norms[layer][0],span[0]);
    span[1]=Math.max(norms[layer][1],span[1]);
  }
  norms[layer]=span;
  const top=el("projection").value==="top";
  ["balance","quotient"].forEach((id,i)=>Plot.cloud(el(id),data[i],m,layer,...span,rotation,top));
  el("low").textContent=number(span[0]);
  el("high").textContent=number(span[1]);
  el("clock").textContent="t = "+m.time.toFixed(4);
  labels(el("metrics"),[
    ["点云加权 RMS",sci(m.rms)],[m.probes+" 个留出点 RMS",sci(m.unseen_rms)],
    ["最小 1 − Fr²",number(m.gap)],["累计平均平衡残差",sci(m.balance)],
  ]);
  el("coefficients").textContent=["g","K","G","f"].map((k,i)=>k+" = "+number(m.params[i])).join("   ·   ")+
    "   /   已推进 "+m.steps+" 步，点上最大分量差 "+sci(m.peak);
  const paired=m.bed_contrast!==null;
  el("changeKey").hidden=!paired;
  el("checkKey").hidden=paired;
  if (paired) {
    const limit=Plot.signedMap(el("line"),both.subarray(10*n),m);
    el("checkTitle").textContent="横向通量引起的床面差 · 半径 r 与角度 θ";
    el("changeKey").textContent=limit===0?"两种 PDE 的床面重合":
      "蓝色为负，橙色为正 · 当前色标 ±"+sci(limit);
  } else {
    const order=Array.from({length:n},(_,i)=>i).sort((a,b)=>both[a]-both[b]);
    const radii=order.map(i=>Math.exp(both[i]));
    Plot.lines(el("line"),radii,layers.map(a=>order.map(i=>a[i])),1,false,true);
    el("checkTitle").textContent=fields[layer]+" · 随机采样点与约化曲线随半径 r 的变化";
  }
  el("parentModel").textContent=paired?"核方程 · 含横向通量":"核方程";
  el("contrast").hidden=!paired;
  if (paired) el("contrast").textContent="两种 PDE 在同一时刻的床面差 RMS = "+sci(m.bed_contrast)+
    "。横向系数 χ = "+m.strength+"。旋转对称时附加散度理论上为零。点云微分会留下误差，可加密点云并比较扰动前后。";
  el("scope").textContent=el("disturb").checked ?
    "点云床面在两个方向加入随机扰动，约化系统仍取原有的对称初值。两图的差值包含扰动响应和离散误差。" :
    "两侧共享随机截面初值。左图在散点上计算二维通量，右图独立积分后按群作用重建。留出点只用于检验。RMS 按面积加权，平衡残差检验归一化水量与床面量的平均变化。";
}
function renderRadial() {
  const m=current;
  if (!m) return;
  const r=Array.from({length:m.n},(_,i)=>m.start+(m.stop-m.start)*i/(m.n-1));
  const progress=tick/120;
  el("clock").textContent="r = "+(m.start+progress*(m.stop-m.start)).toFixed(5);
  for(let k=0;k<4;k++) {
    const profiles=[k,k+4].map(j=>m.values.subarray(j*m.n,(j+1)*m.n));
    Plot.lines(el("curve"+k),r,profiles,progress);
    el("val"+k).textContent=number(profiles[0][Math.round(progress*(m.n-1))]);
  }
  labels(el("metrics"),[
    ["输运指数 m",number(m.exponent)],["全程最小 1 − Fr²",number(m.gap)],
    ["最小主矩阵奇异值",sci(m.min_singular)],["两种积分器最大差",sci(m.discrepancy)],
  ]);
  el("scope").textContent="从 r = 1 的湿润截面数值延拓到 1.04。两种积分器分别求解同一隐式约化系统，床面导数作为第五个状态。两个解接近时，橙色虚线覆盖在青色实线上。";
  el("coefficients").textContent="全段径向水通量漂移 "+sci(m.drift)+"。各指标检查整个半径区间。";
}
function sliderRun() {
  const before=tick;
  radialStart=performance.now();
  function update(now) {
    tick=Math.min(120, before+Math.floor(Math.max(0,now-radialStart)/65*Number(el("speed").value)));
    position.value=tick;
    renderRadial();
    if (tick<120 && playing) timer=requestAnimationFrame(update);
    else {playingState(false);status("本机 · 已完成");}
  }
  status("本机 · 径向延拓");
  timer=requestAnimationFrame(update);
}
function legend(node,left,right,note) {
  node.replaceChildren();
  const bar=document.createElement("div"),detail=document.createElement("small");
  bar.className="scale";
  detail.textContent=note;
  node.append(number(left),bar,number(right),detail);
}
function renderObserved() {
  const m=current;
  if (!m) return;
  const d=m.report;
  const select=el("sampleIndex");
  el("doi").href="https://doi.org/"+d.doi;
  el("outletChart").hidden=source!=="outlet";
  el("mapPair").hidden=source==="outlet";
  const key=el("measuredLegend");
  const metrics=el("scores");
  if (source==="outlet") {
    const start=Number(select.value)*4;
    const rows=[start,start+4*m.labels.length].map(i=>[0,...m.values.subarray(i,i+4)]);
    Plot.lines(el("cumulative"),[0,1,2,3,4],rows,1,true);
    key.innerHTML='<div class="inline-key"><i class="dot"></i>实测累计量<i class="dot alt"></i>留出预测 · 名义小时</div>';
    labels(metrics,[["配对试验",d.reported.runs],["有效流量读数",d.meter_samples.toLocaleString()],
      ["分段误差 / kg",number(d.weak_bins[0].kg_bin_rmse)],["分段基线 / kg",number(d.weak_bins[0].kg_bin_control)]]);
    el("limits").textContent="只有 "+d.distinct_clip_means+" 个不同的片段平均流量。只用该均值预测总量时，样本内对数 RMSE 至少为 "+number(d.clip_only_log_rmse_floor)+"。水深与速度反向缩放可保持水通量，却未通过连续方程检验。出口测量不能确定局部 PDE、输运指数或新的 Lie 生成元。";
    el("dataNote").textContent="按上游配置留出。选取小时标签齐全的 "+d.weak_bins[0].runs+" 次试验，沿活跃采样序列等分四段。实线为分段计量的累加，虚线来自入口表计与供沙记录的积分拟合。名义分段不保证时钟同步。24 组总量的对数 RMSE 为 "+number(d.reported.log_rmse.kernel)+"，线性基线为 "+number(d.reported.log_rmse.meter_linear)+"。";
    return;
  }
  const bed=source==="bed", vector=!bed && select.value==="1";
  const n=m.count, stride=vector?2:1;
  const x=m.values.subarray(0,2*n), sides=[0,1].map(k=>m.values.subarray((2+k*stride)*n,(2+(k+1)*stride)*n));
  const scalar=sides.flatMap(a=>vector ? Array.from({length:n},(_,i)=>Math.hypot(a[2*i],a[2*i+1])) : Array.from(a));
  const low=vector?0:Math.min(...scalar),high=Math.max(...scalar);
  const kind=bed?"bed":vector?"vector":"depth";
  ["observed","forecast"].forEach((id,k)=>Plot.map(el(id),x,sides[k],low,high,kind));
  el("measurement").textContent=bed?"下一事件床面增量":vector?"水平流速分量":"水深测点";
  el("prediction").textContent=bed?"按实验几何留出":"连续空间区块留出";
  legend(key,low,high,bed?"mm · 同一测点掩膜":"原始数据单位 · "+(vector?"箭头表示测点速度":"不插补缺失位置"));
  if(bed) {
    const score=d.map_mean_rmse_mm;
    labels(metrics,[["可配对床面图",d.maps],["持续性基线 / mm",number(score.persistence)],
      ["仅床面 / mm",number(score.bed)],["加入前次水面 / mm",number(score.prior_surface)]]);
    el("limits").textContent="各测点预测的是下一次溃坝后的床面变化。缺少同位置、同时刻的速度观测，无法在这里检验完整动量方程。";
    el("dataNote").textContent="按几何类型整组留出。数值为逐图 RMSE 的算术平均。6 个实验共 "+d.sites.toLocaleString()+" 个有效测点记录，O4 缺少第二次水面记录，已排除相应转移。";
  } else {
    const score=(vector?d.velocity:d.depth).component_rmse;
    labels(metrics,[["水深 / 流速测点",d.depth.sites+" / "+d.velocity.sites],["共址点",d.coincident],
      ["最近邻 RMSE",number(score.nearest)],["核回归 RMSE",number(score.kernel)]]);
    el("limits").textContent="水深与流速测点没有重合。单点测速不等同于深度平均流速，且没有时间序列。对坐标旋转和平移的协变检查只检验预测方法。";
    el("dataNote").textContent="各通道独立按五个连续空间区块留出，流速按水平分量合并计算 RMSE。旋转与尺度轨道限制下的流速误差为 "+number(d.velocity.component_rmse.orbit_restriction)+"。保留最近邻对照。";
  }
}
async function load(play=false) {
  stop();
  el("error").hidden=true;
  const local=new AbortController();
  request=local;
  const signal=local.signal;
  if (tick===120 && play) {tick=0;norms=null;}
  playingState(play);
  status(active==="measured"?"检验实测数据":"Python · 计算中",true);
  try {
    if (active==="dual") {
      const body={seed:seed(),n:Number(el("sites").value),speed:Number(el("speed").value),step:tick,
        play,disturb:el("disturb").checked,transverse:el("transverse").checked};
      await readFrames(await post("dual",body,signal),signal);
      if (!signal.aborted) {
        if(play && tick!==120) throw new Error("计算流提前中断，请重试。");
        playingState(false);
        status(tick===120?"本机 · 已完成":"本机 · 就绪");
      }
    } else if (active==="radial") {
      if(!current) {
        const m=await (await post("radial",{seed:seed()},signal)).json();
        if(signal.aborted) return;
        remember(m);
      }
      renderRadial();
      if(play) sliderRun();
      else status("本机 · 就绪");
    } else {
      const index=Number(el("sampleIndex").value);
      const m=await (await post("measured",{source,index},signal)).json();
      if(signal.aborted) return;
      remember(m);
      const selector=el("sampleIndex");
      selector.replaceChildren(...m.labels.map((s,i)=>new Option(s,String(i))));
      selector.value=String(index);
      renderObserved();
      status("本机 · 检验完成");
    }
  } catch(error) {
    if(signal.aborted) return;
    stop();
    status("当前试验已停止",true);
    el("error").querySelector("span").textContent=error.message;
    el("error").hidden=false;
  }
}
function reset(play=false) {
  stop();clearFields();
  position.value=tick=0;
  el("metrics").replaceChildren();
  el("scores").replaceChildren();
  load(play);
}
function redraw() {
  if(current) ({dual:renderDual,radial:renderRadial,measured:renderObserved})[active]();
}
function chooseTab(name) {
  active=name;
  const radial=active==="radial";
  el("contrast").hidden=true;
  el("changeKey").hidden=true;
  el("measured").hidden=active!=="measured";
  el("simulation").hidden=active==="measured";
  el("radial").hidden=!radial;
  el("dual").hidden=radial;
  el("model").textContent=radial?"02 / ANNULAR SV–EXNER · r > 0":"01 / PLANAR SV–EXNER · m = 3";
  el("title").textContent=radial?"沿半径延拓约化系统":"同一初值，两条演化路径";
  el("subtitle").textContent=radial?"自变量是半径 r。两种积分器从同一随机截面出发，保留床面二阶项。":"二维点云与 Lie 约化系统独立推进。两图共用色标，每个点对应同一位置，箭头表示水平流向。";
  el("checkKey").hidden=radial;
  el("line").hidden=radial;
  el("checkTitle").parentNode.hidden=radial;
  el("checkTitle").parentNode.parentNode.classList.toggle("single",radial);
  el("end").textContent=radial?"1.04":"0.32";
  reset(radial);
}
for (let i=0;i<4;i++) {
  const figure=document.createElement("figure");
  figure.innerHTML='<figcaption>'+fields[i]+'<span id="val'+i+'"></span></figcaption><canvas id="curve'+i+'"></canvas>';
  el("curves").append(figure);
}
for (const b of document.querySelectorAll("nav button")) {
  b.onclick=()=>{pressed(b.parentNode,b);chooseTab(b.dataset.tab);};
}
for(const b of el("layers").querySelectorAll("button")) {
  b.onclick=()=>{pressed(b.parentNode,b);layer=Number(b.dataset.field);redraw();};
}
for(const b of el("sources").querySelectorAll("button")) {
  b.onclick=()=>{pressed(b.parentNode,b);source=b.dataset.source;el("sampleIndex").replaceChildren();reset();};
}
el("sampleIndex").onchange=()=>source==="outlet"?redraw():reset();
el("projection").onchange=redraw;
el("seed").onchange=()=>reset();
el("sample").onclick=()=>{
  el("seed").value=crypto.getRandomValues(new Uint32Array(1))[0];
  reset(true);
};
for(const name of ["disturb","transverse","sites"]) el(name).onchange=()=>reset(playing);
el("play").onclick=()=>playing?stop():load(true);
el("speed").onchange=()=>{if(playing) load(true);};
el("reset").onclick=()=>reset();
el("retry").onclick=()=>reset();
position.oninput=()=>{
  stop();
  tick=Number(position.value);
  if(active==="radial" && current) renderRadial();
  else {
    status("Python · 重算进度",true);
    seekTimer=setTimeout(load,100);
  }
};
for(const id of ["balance","quotient"]) {
  const node=el(id);
  let prev=0;
  node.onpointerdown=e=>{node.setPointerCapture(e.pointerId);prev=e.clientX;};
  node.onpointermove=e=>{
    if(!node.hasPointerCapture(e.pointerId)) return;
    rotation+=(e.clientX-prev)/95;prev=e.clientX;redraw();
  };
}
window.addEventListener("resize",redraw);
window.addEventListener("pagehide",()=>{stop();clearFields();});
window.addEventListener("pageshow",event=>{if(event.persisted) reset();});
document.addEventListener("visibilitychange",()=>{if(document.hidden && playing) stop();});
reset(!matchMedia("(prefers-reduced-motion: reduce)").matches);
