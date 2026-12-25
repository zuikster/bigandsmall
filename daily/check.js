// Opens the page at desktop, phone and landscape sizes and tests it.   node daily/check.js /path/to/playwright OUTDIR
const {chromium}=require(process.argv[2]), out=process.argv[3], path=require('path'), fs=require('fs');
const page='file://'+path.resolve(__dirname,'..','index.html');
(async()=>{
const exe=['/usr/bin/google-chrome','/usr/bin/chromium'].find(f=>fs.existsSync(f)); const b=await chromium.launch({...(exe?{executablePath:exe}:{}),args:['--no-sandbox']}); let bad=0;
await Promise.all([[1400,860,'desktop',false],[390,844,'phone',true],[844,390,'landscape',true]].map(async([w,h,n,t])=>{
  const c=await b.newContext({viewport:{width:w,height:h},hasTouch:t,isMobile:t,timezoneId:'America/New_York'}), p=await c.newPage(); p.setDefaultTimeout(6000);
  const ok=(l,v,x='')=>{if(!v){bad++;console.log('FAILED',n,l,x)}};
  p.on('pageerror',e=>ok('page error',false,e.message));
  const at=()=>p.evaluate(()=>Math.round(m.scrollTop/m.clientHeight)), shot=k=>p.screenshot({path:`${out}/${n}-${k}.png`});
  await p.goto(page); await p.waitForTimeout(500);
  ok('six pairs',await p.locator('section').count()===6);
  ok('pictures load',await p.evaluate(async()=>(await Promise.all([...document.images].map(async i=>{i.loading='eager';try{await i.decode();return i.naturalWidth>0}catch{return false}}))).every(Boolean)));
  for(let i=0;i<6;i++){
    await p.evaluate(i=>{m.style.scrollBehavior='auto';m.scrollTop=i*m.clientHeight},i); await p.waitForTimeout(120); await shot(i);
    const f=p.locator('section').nth(i).locator('figure');
    for(const j of[0,1]){
      if(t)await f.nth(j).tap({position:{x:30,y:30}});else await f.nth(j).hover();
      await p.waitForTimeout(300);
      const r=await f.nth(j).evaluate(e=>{const k=e.querySelector('figcaption');return{v:getComputedStyle(k).visibility,o:k.scrollHeight-k.clientHeight}});
      ok(`caption ${i}/${j}`,r.v==='visible'&&r.o<=1,JSON.stringify(r)); if(i===0&&j===1)await shot('caption');
      if(t)await f.nth(j).tap({position:{x:30,y:30}});
    }
  }
  const over=await p.evaluate(()=>{const u=[...document.querySelectorAll('#ui>button')].map(e=>e.getBoundingClientRect());return [...document.querySelectorAll('figure')].filter(f=>{const r=f.getBoundingClientRect(),y=((r.top%innerHeight)+innerHeight)%innerHeight;return r.left<0||r.right>innerWidth+1||u.some(q=>r.left<q.right&&r.right>q.left&&y<q.bottom&&y+r.height>q.top)}).length});
  ok('no picture under the menu',over===0,over);
  await p.click('#next'); await p.waitForTimeout(1500); ok('next goes round',await at()===0,await at());
  await p.click('#prev'); await p.waitForTimeout(1500); ok('previous goes round',await at()===5,await at());
  await p.click('#date'); await p.waitForTimeout(100); await shot('calendar');
  const cal=await p.evaluate(()=>{const g=[...document.querySelector('#grid').children],f=g.findIndex(e=>e.textContent==='1');const[y,mo]=day0().split('-');function day0(){return document.querySelector('#grid [aria-current]')?Object.keys(DAYS).find(d=>+d.slice(8)===+document.querySelector('#grid [aria-current]').textContent&&document.querySelector('#date').getAttribute('aria-label').endsWith(d.slice(0,4))):''}
    const col=x=>Math.round((x.getBoundingClientRect().left-g[0].getBoundingClientRect().left)/(g[1].getBoundingClientRect().left-g[0].getBoundingClientRect().left));return{col:col(g[f]),want:new Date(+y,+mo-1,1).getDay()}});
  ok('calendar starts on the right weekday',cal.col===cal.want,JSON.stringify(cal));
  await p.locator('#grid button:not(:disabled)').first().click(); ok('choosing a day closes the calendar',!(await p.isVisible('#cal'))&&await p.locator('section').count()===6);
  await p.click('#info'); await p.waitForTimeout(100); await shot('info'); ok('info opens',await p.isVisible('#about')); await p.keyboard.press('Escape'); ok('info closes',!(await p.isVisible('#about')));
  await p.click('#hide'); await p.waitForTimeout(200); ok('buttons hide',!(await p.isVisible('#ui'))); await shot('hidden');
  if(t)await p.touchscreen.tap(w-3,4);else await p.mouse.click(w-5,5); await p.waitForTimeout(150); ok('white brings the buttons back',await p.isVisible('#ui'));
  await p.keyboard.press('h'); ok('H hides',!(await p.isVisible('#ui')));
}).map(q=>q.catch(e=>{bad++;console.log('FAILED',e.message.split('\n')[0])})));
await b.close(); console.log(bad?bad+' failed':'All checks passed.'); process.exit(bad?1:0)})();
