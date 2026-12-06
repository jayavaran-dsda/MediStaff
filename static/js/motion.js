(() => {
  'use strict';
  const reduceQuery=matchMedia('(prefers-reduced-motion: reduce)');
  const limited=reduceQuery.matches || navigator.connection?.saveData || (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2);
  const intro=document.querySelector('.intro');
  function closeIntro(){if(!intro)return;if(window.gsap&&!limited)gsap.to(intro,{opacity:0,duration:.35,onComplete:()=>{intro.hidden=true;}});else intro.hidden=true;}
  try { if(!limited && !sessionStorage.getItem('medistaff-intro')) { intro.hidden=false;sessionStorage.setItem('medistaff-intro','1');setTimeout(closeIntro,1700); } } catch (_) {}
  document.querySelector('.intro-skip')?.addEventListener('click',closeIntro);
  const video=document.querySelector('.hero-video');const videoToggle=document.querySelector('.video-toggle');
  function updateVideoButton(){if(videoToggle){videoToggle.setAttribute('aria-label',video.paused?'Play background video':'Pause background video');videoToggle.innerHTML=video.paused?'<i data-lucide="play"></i>':'<i data-lucide="pause"></i>';window.lucide?.createIcons();}}
  video?.addEventListener('play',updateVideoButton);video?.addEventListener('pause',updateVideoButton);
  let userPaused=false;
  videoToggle?.addEventListener('click',()=>{if(video.paused){userPaused=false;video.play().catch(()=>{});}else{userPaused=true;video.pause();}});
  if(video && !limited && innerWidth>780) new IntersectionObserver(entries=>entries.forEach(entry=>{if(entry.isIntersecting&&!userPaused&&!document.hidden)video.play().catch(()=>{});else video.pause();}),{threshold:.1}).observe(video);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)video?.pause();});
  document.querySelectorAll('.eco-node').forEach(node=>node.addEventListener('click',()=>{
    document.querySelectorAll('.eco-node').forEach(n=>{n.classList.remove('selected');n.setAttribute('aria-pressed','false');});node.classList.add('selected');node.setAttribute('aria-pressed','true');
    document.querySelector('#eco-title').textContent=node.dataset.feature;document.querySelector('#eco-description').textContent=node.dataset.description;
    if(window.gsap&&!limited)gsap.from('.ecosystem-detail h3,.ecosystem-detail p',{y:12,opacity:0,duration:.35,stagger:.05,clearProps:'all'});
  }));
  const progress=document.querySelector('.scroll-progress');
  function updateProgress(){const max=document.documentElement.scrollHeight-innerHeight;progress.style.width=`${max>0?scrollY/max*100:0}%`;}
  window.addEventListener('scroll',updateProgress,{passive:true});updateProgress();
  // Stop decorative CSS loops when their sections are off screen.
  const pauseObserver=new IntersectionObserver(entries=>entries.forEach(e=>e.target.classList.toggle('motion-paused',!e.isIntersecting)),{rootMargin:'80px'});
  document.querySelectorAll('.ecosystem-section,.hero,.closing').forEach(el=>pauseObserver.observe(el));
  if(limited)return;
  if(window.gsap && window.ScrollTrigger){
    gsap.registerPlugin(ScrollTrigger);
    const mm=gsap.matchMedia();
    mm.add('(prefers-reduced-motion: no-preference)',()=>{
      document.querySelectorAll('.hero h1').forEach(h=>{for(const node of Array.from(h.childNodes)){if(node.nodeType===Node.TEXT_NODE){const span=document.createElement('span');span.innerHTML=node.textContent.trim().split(/\s+/).map(w=>`<span class="word">${w}</span>`).join(' ');node.replaceWith(span);}}});
      gsap.from('.hero h1 .word,.hero h1 .serif-accent',{y:65,opacity:0,duration:1.1,stagger:.12,delay:.25,ease:'power3.out',clearProps:'all'});
      gsap.from('.hero-content>.eyebrow,.hero-content>p,.hero-ctas',{y:25,opacity:0,duration:1,stagger:.12,delay:.5,clearProps:'all'});
      gsap.utils.toArray('.reveal').forEach(el=>gsap.from(el,{y:45,opacity:0,duration:.9,ease:'power3.out',scrollTrigger:{trigger:el,start:'top 90%',once:true},clearProps:'all'}));
      gsap.from('.mini-chart span',{scaleY:0,duration:1,stagger:.08,scrollTrigger:{trigger:'.mini-chart',start:'top 90%',once:true},clearProps:'transform'});
      document.querySelectorAll('[data-count]').forEach(el=>{const target=Number(el.dataset.count),state={value:0};gsap.to(state,{value:target,duration:1.6,scrollTrigger:{trigger:el,start:'top 95%',once:true},onUpdate:()=>el.textContent=Math.round(state.value)});});
      const line=document.querySelector('.draw-line');if(line){const length=line.getTotalLength();gsap.fromTo(line,{strokeDasharray:length,strokeDashoffset:length},{strokeDashoffset:0,duration:1.8,scrollTrigger:{trigger:line,start:'top 90%',once:true}});}
    });
    mm.add('(min-width: 1100px) and (prefers-reduced-motion: no-preference)',()=>{
      gsap.to('.hero-video',{yPercent:15,ease:'none',scrollTrigger:{trigger:'.hero',start:'top top',end:'bottom top',scrub:true}});
      gsap.fromTo('.product-window',{rotateX:12,scale:.9,transformPerspective:1400},{rotateX:0,scale:1,ease:'none',scrollTrigger:{trigger:'.showcase',start:'top 80%',end:'bottom 85%',scrub:.8}});
      gsap.from('.about-image',{clipPath:'inset(12% 10% 12% 10% round 35px)',scrollTrigger:{trigger:'.about-image',start:'top 85%',end:'top 30%',scrub:1}});
      const nodes=gsap.utils.toArray('.eco-node');
      // Keep this section in normal document flow: no scroll hold or pin spacer.
      const tl=gsap.timeline({scrollTrigger:{trigger:'.ecosystem-map',start:'top 85%',once:true}});
      tl.from(nodes,{opacity:.3,scale:.8,duration:.6,stagger:.06,clearProps:'transform,opacity'}).fromTo('.connections path',{strokeDashoffset:400},{strokeDashoffset:0,duration:1.2},0);
      // A wide horizontal chapter on desktop, a native swipe row on touch devices.
      const track=document.querySelector('.feature-track');track.style.width='130%';
      const distance=()=>Math.max(0,track.scrollWidth-track.parentElement.clientWidth);
      gsap.to(track,{x:()=>-distance(),ease:'none',scrollTrigger:{trigger:'.platform-section',start:'top top',end:'+=650',pin:true,scrub:1,invalidateOnRefresh:true}});
      return()=>{track.style.width='';};
    });
    if(window.Lenis && innerWidth>980){const lenis=new Lenis({duration:1.05,smoothWheel:true});lenis.on('scroll',ScrollTrigger.update);gsap.ticker.add(t=>lenis.raf(t*1000));gsap.ticker.lagSmoothing(0);reduceQuery.addEventListener('change',e=>{if(e.matches)lenis.destroy();});}
    // Sort by document position before measuring the remaining pinned chapter.
    const refreshLayout=()=>{ScrollTrigger.sort();ScrollTrigger.refresh();};
    window.addEventListener('load',refreshLayout);
    document.fonts?.ready.then(refreshLayout);
  }
  if(matchMedia('(pointer:fine)').matches){
    document.querySelectorAll('.magnetic').forEach(button=>{button.addEventListener('pointermove',event=>{const r=button.getBoundingClientRect();button.style.transform=`translate(${(event.clientX-r.left-r.width/2)*.12}px,${(event.clientY-r.top-r.height/2)*.2}px)`;});button.addEventListener('pointerleave',()=>button.style.transform='');});
    document.querySelectorAll('.tilt-card').forEach(card=>{card.addEventListener('pointermove',event=>{const r=card.getBoundingClientRect();card.style.transform=`perspective(1000px) rotateX(${-(event.clientY-r.top-r.height/2)/100}deg) rotateY(${(event.clientX-r.left-r.width/2)/100}deg)`;});card.addEventListener('pointerleave',()=>card.style.transform='');});
  }
  const canvas=document.querySelector('#particles');if(!canvas)return;
  const context=canvas.getContext('2d');let width,height,frame,visible=false;
  const particles=Array.from({length:24},()=>({x:Math.random(),y:Math.random(),speed:.00005+Math.random()*.0001,r:Math.random()*1.5+.3}));
  function resize(){width=canvas.width=canvas.clientWidth;height=canvas.height=canvas.clientHeight;}resize();window.addEventListener('resize',resize);
  function paint(){if(!visible||document.hidden)return;context.clearRect(0,0,width,height);context.fillStyle='#b9f8dc60';for(const p of particles){p.y=(p.y-p.speed+1)%1;context.beginPath();context.arc(p.x*width,p.y*height,p.r,0,Math.PI*2);context.fill();}frame=requestAnimationFrame(paint);}
  new IntersectionObserver(entries=>{visible=entries[0].isIntersecting;cancelAnimationFrame(frame);if(visible)paint();}).observe(canvas);
  document.addEventListener('visibilitychange',()=>{cancelAnimationFrame(frame);if(!document.hidden&&visible)paint();});
  reduceQuery.addEventListener('change',event=>{if(event.matches){cancelAnimationFrame(frame);visible=false;video?.pause();closeIntro();}});
})();
