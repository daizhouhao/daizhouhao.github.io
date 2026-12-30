'use strict';
const q = s => document.querySelector(s);
const key = 'counterflow.saved.v1';
const root = new URL('.',document.currentScript.src);
function saved(){
  try {const rows = JSON.parse(localStorage.getItem(key) || '[]');
    return rows.filter(r=>/^\d{4}-\d\d-\d\d\/#p[1-6]$/.test(r.key) && typeof r.title === 'string');
  } catch {return []}
}
function refresh(){
  const rows=saved();
  for(const b of document.querySelectorAll('.save')){
    const on=rows.some(r=>r.key===b.closest('article').dataset.key);
    b.setAttribute('aria-pressed',on);
    b.title=on?'取消收藏':'收藏';
  }
  q('#saved').replaceChildren();
  if(!rows.length) q('#saved').textContent='还没有收藏。点选文章旁的书签即可保存。';
  for(const r of rows){
    const a=document.createElement('a');
    a.href=new URL(r.key,root);a.textContent=r.key.slice(0,10)+'　'+r.title;
    q('#saved').append(a);
  }
}
for(const btn of document.querySelectorAll('.save')){
  btn.onclick=()=>{
    const a=btn.closest('article'),k=a.dataset.key;
    const rows=saved(), next=rows.filter(r=>r.key!==k);
    if(next.length===rows.length)next.unshift({key:k,title:a.querySelector('h3').textContent});
    try {localStorage.setItem(key,JSON.stringify(next));refresh()}
    catch{btn.title='浏览器无法保存收藏';q('#saved').textContent=btn.title;q('dialog').showModal()}
  };
}
q('#bookmarks').onclick=()=>{refresh();q('dialog').showModal()};
q('#close').onclick=()=>q('dialog').close();
window.addEventListener('storage',refresh);
window.addEventListener('pageshow',refresh);
const input=q('input[type=search]');
if(input) input.oninput=()=>{
  const term=input.value.trim().toLowerCase();
  for(const el of document.querySelectorAll('.card'))
    el.hidden=!el.textContent.toLowerCase().includes(term);
  q('#empty').hidden=!!q('.card:not([hidden])');
};
refresh();
