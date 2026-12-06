(() => {
  'use strict';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const toggle = document.querySelector('#sidebar-toggle');
  function toggleSidebar() {
    const mobile = innerWidth <= 980;
    document.body.classList.toggle(mobile ? 'sidebar-open' : 'sidebar-collapsed');
    toggle?.setAttribute('aria-expanded', String(mobile ? document.body.classList.contains('sidebar-open') : !document.body.classList.contains('sidebar-collapsed')));
  }
  toggle?.setAttribute('aria-expanded', String(innerWidth > 980));
  toggle?.addEventListener('click', toggleSidebar);
  document.querySelector('.sidebar-backdrop')?.addEventListener('click', toggleSidebar);
  const dialog = document.querySelector('#command-palette');
  const search = document.querySelector('#command-search');
  const openPalette = () => { if (dialog?.showModal) { dialog.showModal(); search.focus(); } };
  document.querySelector('.search-trigger')?.addEventListener('click', openPalette);
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); dialog.open ? dialog.close() : openPalette(); }
    if (event.key === 'Escape') document.body.classList.remove('sidebar-open');
  });
  search?.addEventListener('input', () => document.querySelectorAll('.command-results a').forEach(link => { link.hidden = !link.textContent.toLowerCase().includes(search.value.toLowerCase()); }));
  document.querySelector('#fullscreen-toggle')?.addEventListener('click', async () => { try { document.fullscreenElement ? await document.exitFullscreen() : await document.documentElement.requestFullscreen(); } catch (_) {} });
  document.querySelector('#print-report')?.addEventListener('click', () => window.print());
  const clock = document.querySelector('#live-clock');
  function updateClock() { if (clock) clock.textContent = new Date().toLocaleString(undefined,{day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'}); }
  updateClock(); setInterval(updateClock, 60000);
  if (!reduced && window.gsap) {
    if(document.querySelector('.kpi-card')) gsap.from('.kpi-card', {y:18, opacity:0, duration:.6, stagger:.07, clearProps:'all'});
    if(document.querySelector('.dashboard-grid>.panel')) gsap.from('.dashboard-grid>.panel', {y:20,opacity:0,duration:.65,stagger:.06,delay:.12,clearProps:'all'});
    document.querySelectorAll('[data-count]').forEach(el => { const count={value:0}; gsap.to(count,{value:Number(el.dataset.count),duration:1.2,ease:'power2.out',onUpdate:()=>{el.textContent=Math.round(count.value);}}); });
  }
  if (!window.Chart) return;
  const charts=[];
  function chart(id,type,labels,values,extra={}) {
    const element=document.getElementById(id); if (!element) return;
    const dark=document.documentElement.dataset.theme==='dark';
    const colours=['#2f9f8d','#80bcb1','#9dbee0','#b0a2cc','#e0b885','#89a8bc','#c0d9b2','#4d8290','#c98f9c','#769c84'];
    const config={type,data:{labels,datasets:[{label:'Employees / records',data:values,borderColor:type==='line'?'#299f8d':undefined,backgroundColor:type==='line'?'#2f9f8d17':colours,borderWidth:type==='doughnut'?0:2,fill:type==='line',tension:.4,pointRadius:4,pointBackgroundColor:'#fff',borderRadius:type==='bar'?5:undefined}]},options:{responsive:true,maintainAspectRatio:false,animation:reduced?false:{duration:850},plugins:{legend:{display:type==='doughnut',position:'right',labels:{color:dark?'#b9cdd1':'#687e82',font:{family:'Manrope',size:10},boxWidth:8,padding:12}},tooltip:{backgroundColor:'#0f333d',padding:12}},...extra}};
    if(type!=='doughnut') config.options.scales={x:{grid:{display:false},ticks:{color:dark?'#a0b7bd':'#7b8c90',font:{size:10}},border:{display:false}},y:{beginAtZero:true,ticks:{precision:0,color:dark?'#a0b7bd':'#7b8c90',font:{size:10}},grid:{color:dark?'#ffffff0b':'#18394009'},border:{display:false}}};
    if(type==='doughnut')config.options.cutout='72%';
    charts.push(new Chart(element,config));
  }
  const dataElement=document.querySelector('#dashboard-data');
  if(dataElement){const data=JSON.parse(dataElement.textContent);chart('attendance-chart','line',data.labels,data.attendance);chart('department-chart','doughnut',data.departments,data.counts);chart('leave-chart','doughnut',data.leaveLabels,data.leaveCounts);}
  const report=document.querySelector('#report-data');if(report){const data=JSON.parse(report.textContent);chart('report-chart','bar',data.labels,data.values);}
  window.addEventListener('medistaff:theme',()=>charts.forEach(c=>{const color=document.documentElement.dataset.theme==='dark'?'#b9cdd1':'#687e82'; c.options.plugins.legend.labels.color=color;if(c.options.scales?.x)c.options.scales.x.ticks.color=color;if(c.options.scales?.y)c.options.scales.y.ticks.color=color;c.update('none');}));
})();
