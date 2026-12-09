/* Original TownDistill / FBM chart. Data is embedded by content/practice/build.py. */
(()=>{
'use strict';
const DATA = /* CHART_DATA */ {"title": "2025 年全国房地产市场", "period": "2025 全年", "source": "国家统计局 · 表 1", "source_url": "https://www.stats.gov.cn/sj/zxfb/202601/t20260119_1962324.html", "published_on": "2026-01-19", "checked_on": "2026-11-24", "basis": "上年可比口径 = 100；本年指数 = 100 + 官方同比增速。不是官方景气指数，不反推上年绝对量。", "metrics": [{"id": "area", "short": "销售面积", "label": "新建商品房销售面积", "value": 88101, "unit": "万平方米", "yoy": -8.7}, {"id": "sales", "short": "销售额", "label": "新建商品房销售额", "value": 83937, "unit": "亿元", "yoy": -12.6}, {"id": "investment", "short": "开发投资", "label": "房地产开发投资", "value": 82788, "unit": "亿元", "yoy": -17.2}]};
const safe=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const mounted=new Set();
function mount(root){
 for(const stale of mounted)if(!stale.isConnected)stale.townChart.destroy();
 if(!root||root.townChart)return;
 const axisMax=Math.max(100,...DATA.metrics.map(m=>100+m.yoy));
 root.classList.add('td-chart');
 root.innerHTML=`<div class="td-chart-head"><span>FBM QUANT <i>/ DATA STUDY 001</i></span><span>${safe(DATA.period)} · 历史样例</span></div><div class="td-chart-tabs" role="group" aria-label="选择数据指标">${DATA.metrics.map((m,n)=>`<button type="button" data-metric="${n}" aria-pressed="${n===0}">${safe(m.short)}</button>`).join('')}</div><div class="td-chart-story"><div><p class="td-chart-kicker">全国 / ${safe(DATA.period)}</p><h3 data-chart-title></h3><div class="td-chart-value"><strong data-chart-value></strong><span data-chart-unit></span></div><p class="td-chart-yoy" data-chart-yoy></p></div><div class="td-chart-plot" role="img" aria-label="同比指数比较"><div class="td-chart-axis"><span>0</span><span>${(axisMax/2).toLocaleString('en-US',{maximumFractionDigits:2})}</span><span>${axisMax.toLocaleString('en-US',{maximumFractionDigits:2})}</span></div><div class="td-chart-row"><div><span>上年可比口径</span><b>100</b></div><div class="td-chart-track"><i class="td-chart-base"></i></div></div><div class="td-chart-row"><div><span>${safe(DATA.period)}</span><b data-chart-index></b></div><div class="td-chart-track"><i class="td-chart-current"></i></div></div><p>同一指标 · 同一基准<br>指数用于呈现官方同比变化</p></div></div><div class="td-chart-controls"><button type="button" data-chart-play>重播动画 ↻</button><button type="button" data-chart-end>直接看结果</button><span data-chart-state role="status">结果已就绪</span></div><div class="td-chart-source"><p>数据来源：<a href="${safe(DATA.source_url)}" target="_blank" rel="noopener noreferrer">${safe(DATA.source)} ↗</a> · 发布 ${DATA.published_on}</p><p>上年可比口径 = 100。本图指数为 100 + 同比增速，不是国房景气指数；不反推上年绝对量。数据核对 ${DATA.checked_on}。</p></div>`;
 let selected=0,progress=1,raf=0,started=0,running=false;
 const get=s=>root.querySelector(s),reduce=matchMedia('(prefers-reduced-motion: reduce)');
 function draw(p){progress=Math.max(0,Math.min(1,p));const m=DATA.metrics[selected],e=1-Math.pow(1-progress,3);get('.td-chart-base').style.transform=`scaleX(${e*100/axisMax})`;get('.td-chart-current').style.transform=`scaleX(${e*(100+m.yoy)/axisMax})`}
 function stop(){cancelAnimationFrame(raf);running=false;get('[data-chart-play]').textContent=progress<1?'继续播放 ▷':'重播动画 ↻'}
 function seek(p){stop();draw(p);get('[data-chart-state]').textContent=p===1?'结果已就绪':'动画已暂停'}
 function select(n){stop();selected=n;const m=DATA.metrics[n];get('[data-chart-title]').textContent=m.label;get('[data-chart-value]').textContent=m.value.toLocaleString('en-US');get('[data-chart-unit]').textContent=m.unit;get('[data-chart-yoy]').textContent=m.yoy===0?'与上年持平':`比上年${m.yoy>0?'增长':'下降'} ${Math.abs(m.yoy).toFixed(1)}%`;get('[data-chart-index]').textContent=(100+m.yoy).toFixed(1);get('.td-chart-plot').setAttribute('aria-label',`${m.label}，上年可比口径100，${DATA.period}${(100+m.yoy).toFixed(1)}，同比${m.yoy}%`);root.querySelectorAll('[data-metric]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.metric===n)));seek(1)}
 function tick(t){if(!running)return;draw((t-started)/1800);if(progress<1)raf=requestAnimationFrame(tick);else{stop();get('[data-chart-state]').textContent='播放完成'}}
 function play(){if(reduce.matches){seek(1);get('[data-chart-state]').textContent='已按减少动态效果显示结果';return}if(running){stop();get('[data-chart-state]').textContent='动画已暂停';return}if(progress===1)draw(0);running=true;started=performance.now()-progress*1800;get('[data-chart-play]').textContent='暂停动画 Ⅱ';get('[data-chart-state]').textContent='正在演示比例变化';raf=requestAnimationFrame(tick)}
 root.querySelectorAll('[data-metric]').forEach(b=>b.onclick=()=>select(+b.dataset.metric));get('[data-chart-play]').onclick=play;get('[data-chart-end]').onclick=()=>seek(1);
 const onVisibility=()=>{if(document.hidden&&running){stop();get('[data-chart-state]').textContent='离开页面，动画已暂停'}};document.addEventListener('visibilitychange',onVisibility);
 const observer=new IntersectionObserver(entries=>{if(!entries[0].isIntersecting&&running){stop();get('[data-chart-state]').textContent='离开画面，动画已暂停'}});observer.observe(root);
 const onReduce=()=>{if(reduce.matches)seek(1)};reduce.addEventListener('change',onReduce);
 mounted.add(root);root.townChart={select,seek,data:DATA,destroy(){stop();mounted.delete(root);observer.disconnect();document.removeEventListener('visibilitychange',onVisibility);reduce.removeEventListener('change',onReduce)}};select(0);
}
window.TownChart={mount,data:DATA};
})();
