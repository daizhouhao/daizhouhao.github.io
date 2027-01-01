// The PDF itself supplies page geometry, jump targets and source links.
const el = id => document.getElementById(id);
const pages = Array.from(document.querySelectorAll('.chapters a'));
const articles = Array.from(document.querySelectorAll('article'));
const sheet = el('sheet'), paper = el('paper'), jump = el('jump');
let doc, current = 0, generation = 0, zoomed = false;
let touch, lastWidth;
const locate = () => Math.max(0, pages.findIndex(a=>a.hash===location.hash));
const bookmark = () => articles[current-2]?.querySelector('.save');

function sync(){
  const button = bookmark();
  el('keep').hidden = !button;
  const active = button?.getAttribute('aria-pressed')==='true';
  el('keep').textContent = active?'已收藏':'收藏';
  el('keep').setAttribute('aria-pressed', String(active));
}
function fallback(error){
  console.error(error);
  el('notice').hidden = false;
  el('mode').hidden = true;
  el('reader').hidden = true;
  el('textIssue').hidden = false;
}
function navigate(i){
  if(i<0 || i>=pages.length) return;
  if(location.hash!==pages[i].hash) location.hash = pages[i].hash;
  else display();
}
async function paint(){
  const id = ++generation;
  const page = await doc.getPage(current+1);
  if(id!==generation) return;
  const view = page.getViewport({scale:1});
  const w = Math.round(sheet.clientWidth*(zoomed?1.55:1));
  const density = Math.max(1.6, Math.min(3,window.devicePixelRatio || 1));
  const viewport = page.getViewport({scale:density*w/view.width});
  const canvas = document.createElement('canvas');
  canvas.width = Math.ceil(viewport.width);
  canvas.height = Math.ceil(viewport.height);
  canvas.setAttribute('aria-label',pages[current].textContent);
  const links = [];
  const [annots] = await Promise.all([page.getAnnotations(),page.render({
    canvasContext:canvas.getContext('2d',{alpha:false}),viewport
  }).promise]);
  for(const a of annots){
    if(a.subtype!=='Link') continue;
    const link = document.createElement('a');
    if(a.url?.startsWith('https://')){
      link.href = a.url; link.target='_blank'; link.rel='noopener noreferrer';
      link.title = '打开来源 · '+new URL(a.url).hostname;
    } else if(Array.isArray(a.dest)){
      const index = await doc.getPageIndex(a.dest[0]);
      link.href = pages[index].hash;
      link.title = pages[index].textContent;
    } else continue;
    link.setAttribute('aria-label',link.title);
    // All magazine pages have a zero-origin media box and no rotation.
    // PDF rectangles start at bottom left, CSS boxes start at top left.
    const [x,bottom,u,top] = a.rect;
    const y=view.height-bottom, v=view.height-top;
    Object.assign(link.style,{left:100*Math.min(x,u)/view.width+'%',
      top:100*Math.min(y,v)/view.height+'%',width:100*Math.abs(x-u)/view.width+'%',
      height:100*Math.abs(y-v)/view.height+'%'});
    links.push(link);
  }
  if(id!==generation) return;
  paper.style.width=w+'px';
  paper.replaceChildren(canvas,...links);
  sheet.scrollTo(0,0);
}
function display(){
  if(!doc || el('reader').hidden) return;
  current = locate();
  jump.selectedIndex=current;
  pages.forEach((a,i)=>a.setAttribute('aria-current',i===current?'page':'false'));
  el('folio').textContent = (current+1)+' / '+pages.length;
  el('back').disabled = !current;
  el('forward').disabled = current===pages.length-1;
  const sources=articles[current-2]?.querySelector('.links');
  el('sources').replaceChildren(...(sources?[sources.cloneNode(true)]:[]));
  sync();
  if(el('reader').getBoundingClientRect().top<0) el('reader').scrollIntoView();
  paint().catch(fallback);
}

async function start(){
  el('reader').hidden=false;
  el('textIssue').hidden=true;
  pages.forEach((a,i)=>jump.add(new Option((i+1)+'　'+a.textContent.replace(/^\d\d/,''),i)));
  const pdfjs=await import('./pdfjs/pdf.min.js');
  pdfjs.GlobalWorkerOptions.workerSrc=new URL('./pdfjs/pdf.worker.min.js',import.meta.url).href;
  doc=await pdfjs.getDocument({url:el('pdf').href,useWasm:false,isEvalSupported:false}).promise;
  if(doc.numPages!==pages.length) throw new Error('Page count mismatch');
  el('mode').hidden=false;
  el('mode').onclick=()=>{
    const read=el('reader').hidden;
    el('reader').hidden=!read;
    el('textIssue').hidden=read;
    el('mode').textContent=read?'文字版':'翻阅 PDF';
    if(read) display();
    else if(articles[current-2]) articles[current-2].scrollIntoView();
  };
  el('back').onclick=()=>navigate(current-1);
  el('forward').onclick=()=>navigate(current+1);
  el('keep').onclick=()=>{bookmark()?.click();sync()};
  jump.onchange=()=>navigate(jump.selectedIndex);
  el('zoom').onclick=()=>{
    zoomed=!zoomed;
    el('zoom').textContent=zoomed?'还原':'放大';
    el('zoom').setAttribute('aria-pressed',String(zoomed));
    sheet.classList.toggle('wide',zoomed);
    paint().catch(fallback);
  };
  window.addEventListener('storage',sync);
  window.addEventListener('hashchange',display);
  window.addEventListener('keydown',e=>{
    if(el('reader').hidden || document.querySelector('dialog').open ||
       e.altKey || e.metaKey || e.ctrlKey || e.target===jump || zoomed) return;
    if(e.key==='ArrowLeft') navigate(current-1);
    if(e.key==='ArrowRight') navigate(current+1);
  });
  sheet.addEventListener('touchstart',e=>{touch=e.touches.length===1?e.touches[0]:null},{passive:true});
  sheet.addEventListener('touchend',e=>{
    if(!touch || zoomed || e.touches.length) return;
    const dx=e.changedTouches[0].clientX-touch.clientX;
    const dy=e.changedTouches[0].clientY-touch.clientY;
    if(Math.abs(dx)>50 && Math.abs(dx)>Math.abs(dy)*2) navigate(current+(dx<0?1:-1));
    touch=null;
  },{passive:true});
  lastWidth=sheet.clientWidth;
  new ResizeObserver(()=>{
    if(sheet.clientWidth && lastWidth!==sheet.clientWidth){
      lastWidth=sheet.clientWidth;
      paint().catch(fallback);
    }
  }).observe(sheet);
  display();
}
start().catch(fallback);
