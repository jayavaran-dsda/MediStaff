// Optional developer smoke test. Node is not required to run or deploy MediStaff.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../static/js/motion.js'),'utf8');
function testReducedMotion(saveData=false) {
  let plays=0,animations=0,timers=0;
  const video={paused:true,addEventListener(){},play(){plays++;return Promise.resolve();},pause(){}};
  const progress={style:{}};
  const intro={hidden:true};
  const document={hidden:false,documentElement:{scrollHeight:3000},querySelector(selector){return selector==='.hero-video'?video:selector==='.scroll-progress'?progress:selector==='.intro'?intro:null;},querySelectorAll(){return [];},addEventListener(){}};
  const context={document,navigator:{connection:{saveData},hardwareConcurrency:8},matchMedia(){return {matches:!saveData,addEventListener(){}};},innerWidth:1280,innerHeight:900,scrollY:0,sessionStorage:{getItem(){return null;},setItem(){}},setTimeout(){timers++;},IntersectionObserver:class{observe(){}},window:{addEventListener(){},gsap:{from(){animations++;}}}};
  vm.runInNewContext(source,context);
  assert.equal(plays,0);assert.equal(animations,0);assert.equal(timers,0);assert.equal(intro.hidden,true);
  assert.equal(progress.style.width,'0%');
}
testReducedMotion();testReducedMotion(true);
console.log('PASS: reduced-motion and Save-Data branches avoid autoplay, intro timers and GSAP animation.');
