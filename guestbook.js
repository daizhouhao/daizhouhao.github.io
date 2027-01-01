(() => {
  const url = 'https://daizhouhao-guestbook.equalbaton1024.chatgpt.site/messages';
  const form = document.getElementById('message-form');
  const feedback = document.getElementById('feedback');
  const list = document.getElementById('messages');
  const more = document.getElementById('more');
  const submit = form.querySelector('button');
  const seen = new Set();
  let cursor = '';
  const settings = () => ({credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(15000)});
  function line(tag,value){
    const node = document.createElement(tag);
    node.textContent = value;
    return node;
  }
  function draw(m,first=false){
    if (seen.has(m.id)) return;
    seen.add(m.id);
    const article = document.createElement('article');
    const date = new Date(m.posted);
    const time = line('time',date.toLocaleString('zh-CN',{dateStyle:'medium',timeStyle:'short'}));
    time.dateTime = date.toISOString();
    const name = line('strong',m.nickname || '匿名');
    name.dir = 'auto';
    article.append(name,time,line('p',m.body));
    list.querySelector('.empty')?.remove();
    if(first) list.prepend(article);
    else list.append(article);
  }
  async function load(){
    more.disabled = true;
    more.textContent = '正在加载…';
    try{
      const response = await fetch(url+'?before='+cursor,settings());
      if(!response.ok) throw Error();
      const data = await response.json();
      data.items.forEach(m=>draw(m));
      cursor = data.next;
      more.hidden = !cursor;
      more.textContent = '更多留言';
      if(!seen.size){
        const empty = line('p','还没有留言，来写下第一条吧。');
        empty.className = 'empty';
        list.replaceChildren(empty);
      }
      feedback.textContent = '';
    } catch {
      more.hidden = false;
      more.textContent = '重新加载';
      feedback.textContent = '留言暂时加载失败，请稍后重试。';
    } finally {more.disabled = false; submit.disabled = false}
  }
  form.addEventListener('submit',async event=>{
    event.preventDefault();
    if(submit.disabled) return;
    const values = new URLSearchParams(new FormData(form));
    if(!values.get('body').trim()){
      feedback.textContent = '请先写下留言。';
      form.elements.body.focus();
      return;
    }
    submit.disabled = true;
    feedback.textContent = '正在发布…';
    try{
      const response = await fetch(url,{...settings(),method:'POST',body:values});
      const data = await response.json();
      if(!response.ok){
        feedback.textContent = data.error || '未能发布，稍后请重试。';
        return;
      }
      draw(data.item,true);
      if(form.elements.body.value === values.get('body')) form.reset();
      feedback.textContent = '已公开发布。';
    }catch{
      feedback.textContent = '暂时无法确认发布结果，已保留输入。请先查看是否已经发布。';
    }finally {submit.disabled = false}
  });
  more.addEventListener('click',load);
  load();
})();
