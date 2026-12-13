/* Public studio only. The embedded editor is controlled by the main workbench. */
(() => {
  const root = document.documentElement;
  if (!root.hasAttribute('data-fan-studio')) return;
  const local = root.hasAttribute('data-local-studio');
  const $ = id => document.getElementById(id);
  const flow = $('production-flow');
  const generator = $('generator');
  const render = $('hyperframes');
  const form = $('render-form');
  const steps = ['', '逐字稿', '口播稿', '音频', '导演稿', 'HTML 演示', '字幕', '视频生成', '制作封面', '发布'];
  const types = {3:'audio/*',5:'.html,.htm',6:'.srt',7:'.mp4',8:'image/png,image/jpeg,image/webp'};
  const fields = {3:'audio',5:'html',6:'srt'};
  const examples = {3:'narration.wav',5:'presentation.html',6:'subtitles.srt',7:'preview.mp4'};
  const base = 'assets/examples/hyperframes/';
  const setup = $('render-local').querySelector('[download]').getAttribute('href');
  const defaultStep=5;
  let step = defaultStep, texts = {}, files = {}, skipped = new Set([2,4]), output = '', objectURL, dirty = false;
  let lastSource;
  let exampleText;
  async function readExample(){
    const response=await fetch(base+examples[6]);
    if(!response.ok)throw Error('示例读取失败，请重新加载页面。');
    return (await response.text()).split(/\r?\n/).filter(l=>l.trim()&&!/^\d+$|-->/.test(l)).join('\n');
  }
  const hasMedia=()=>!!(files[3]||files[5]||files[6]);
  const sampleMedia=n=>fields[n] && !files[n] && (!local || !hasMedia());
  readExample().then(text=>{
    exampleText=text;
    if(dirty || texts[1]!==undefined || !text)return;
    texts[1]=text;
    const field=preview.querySelector('textarea');
    if(step===1 && field){
      field.value=text;
      bar.querySelector('[data-confirm-step]').disabled=false;
    }
    if(step===5 && !$('generation-source').value)syncSource();
    progress();
  }).catch(()=>{}); // The manual example button can retry if the initial request fails.
  const route = n => n===5?'generator':n===7?'hyperframes':'step-'+n;
  const numbers = steps.map((_,i)=>i).slice(1);
  const publishIcon = '<svg aria-hidden="true" width="1em" height="1em" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 3 3 10l8 3 3 8 7-18Zm0 0L11 13"/></svg>';
  const button = n => '<a class="st-step" id="st-'+n+'" href="#'+route(n)+'"><span>STEP 0'+n+'</span><strong>'+(n===9?publishIcon:'')+steps[n]+([2,4].includes(n)?'（可选）':'')+'</strong><small></small></a>';
  const intro = document.createElement('section');
  intro.className = 'st-intro';
  const heading='<div><h1><span>HTML</span>创作工作台</h1>';
  intro.innerHTML = heading + (local ?
    '<input id="st-name" value="我的视频项目" maxlength="64" aria-label="项目名称"><p id="st-note" role="status">点击项目名可修改，保存到本机后可继续制作。</p></div><div class="st-actions"><button id="st-open">打开项目</button><button class="st-main" id="st-save">保存项目</button></div>' :
    '<p>在线试用模板与提示词，安装桌面版可保存项目、合成视频。</p></div><div class="st-install"><a class="st-main" href="'+setup+'" download>↓　下载 Windows 安装包</a><small>Windows 10 / 11 · 64 位 · 双击启动</small></div>');
  flow.before(intro);
  flow.innerHTML = '<div class="st-head"><h2 id="flow-heading">制作流程</h2><span id="st-progress"></span><progress max="9"></progress></div>'+
    '<div id="st-map">'+button(1)+'<div class="st-tracks">'+
    '<div class="st-track"><h3>声音制作</h3>'+[2,3,6].map(button).join('')+'</div>'+
    '<div class="st-track"><h3>画面制作</h3>'+[4,5].map(button).join('')+'</div></div>'+button(7)+
    '<div class="st-end">'+button(8)+button(9)+'</div><svg id="st-links" aria-hidden="true"></svg></div>'+
    '<div class="st-extra"><a href="#article">公众号排版</a><span>选做</span><a href="#hyperframes">▶　试看 42 秒示例</a></div>';
  flow.querySelector('.st-extra a[href="#hyperframes"]').addEventListener('click',()=>{
    $('render-example-preview').open=true;
  });
  const panel = document.createElement('section');
  panel.id = 'st-panel';
  panel.innerHTML = '<details id="st-work"><summary></summary><div class="st-actions" id="st-bar"></div><div id="st-preview"></div></details>'+
    '<details id="st-skill"><summary>SKILL 与提示词生成器</summary></details>';
  flow.after(panel);
  $('st-skill').append(generator);
  $('st-work').append(render);
  const bar = $('st-bar'), preview = $('st-preview');
  const confirmed=new Set();
  const available = n => !!(files[n] || texts[n]?.trim() || sampleMedia(n) || (n===7 && (!local || output)));
  function confirmButton(n,next){
    const button=action('确认并进行下一步',()=>{
      if(!available(n))return;
      skipped.delete(n);
      confirmed.add(n);
      markChanged();
      location.hash=route(next);
    },true);
    button.dataset.confirmStep=n;
    button.disabled=!available(n);
    return button;
  }
  function progress(){
    let count=0;
    for(const n of numbers){
      const card=$('st-'+n);
      const ready=confirmed.has(n)||skipped.has(n)||(n===9 && !!texts[9]);
      if(ready)count++;
      card.setAttribute('aria-current',n===step?'step':'false');
      card.dataset.ready=String(ready);
      card.dataset.skipped=String(skipped.has(n));
      const trial=n===1 ? !!exampleText && texts[1]===exampleText : sampleMedia(n);
      card.querySelector('small').textContent=skipped.has(n)?'已跳过':ready?(n===9?'已标记发布':'已确认'):
        trial?'试用案例':available(n)?'待确认':n===9&&confirmed.has(7)&&confirmed.has(8)?'待发布':'未开始';
    }
    $('st-progress').textContent='主流程 '+count+' / 9';
    flow.querySelector('progress').value=count;
  }
  function draw(){
    const svg=$('st-links'), box=svg.getBoundingClientRect();
    if(!box.width)return;
    const pos = n => {
      const r=$('st-'+n).getBoundingClientRect();
      return {x:r.x-box.x,y:r.y-box.y,w:r.width,h:r.height};
    };
    const paths=[];
    function connect(from,to,down=false){
      const a=pos(from), b=pos(to);
      if(down){
        const x=a.x+a.w/2;
        paths.push('M'+x+' '+(a.y+a.h)+' V'+(b.y-2)+' m-4 -4 l4 4 4 -4');
      }else{
        const x=a.x+a.w, y=a.y+a.h/2, end=b.y+b.h/2;
        paths.push('M'+x+' '+y+' H'+((x+b.x)/2)+' V'+end+' H'+(b.x-2)+' m-4 -4 l4 4 -4 4');
      }
    }
    [[1,2],[1,4],[2,3],[3,6],[4,5],[6,7],[5,7],[1,8,true],[7,9,true],[8,9]].forEach(pair=>connect(...pair));
    svg.innerHTML='<path d="'+paths.join(' ')+'"/>';
  }
  new ResizeObserver(draw).observe($('st-map'));
  function action(label,fn,primary=false){
    const b=document.createElement('button');
    b.textContent=label;
    b.classList.toggle('st-main',primary);
    b.onclick=async()=>{try{await fn();}catch(e){if(e.name!=='AbortError')alert(e.message);}};
    bar.append(b);
    return b;
  }
  function link(label,href,download=false){
    const a=document.createElement('a');
    a.textContent=label;a.href=href;
    if(download)a.download=download;
    else if(href.startsWith('https:')){a.target='_blank';a.rel='noopener noreferrer';}
    bar.append(a);
  }
  function copy(value){
    return navigator.clipboard.writeText(value).then(()=>{
      const message=document.createElement('span');
      message.textContent='已复制';message.role='status';bar.append(message);
      setTimeout(()=>message.remove(),1800);
    });
  }
  function markChanged(){
    dirty=true;
    if($('st-note'))$('st-note').textContent='有未保存的更改';
    progress();
  }
  function textPanel(n){
    const field=document.createElement('textarea');
    field.rows=6;
    field.setAttribute('aria-label',steps[n]);
    field.placeholder=n===4?'从「镜 01」开始写下画面、动效和口播。':'在这里输入文字，或拖入 TXT、Markdown 稿件。';
    field.value=texts[n]||'';
    function apply(){
      confirmed.delete(n);
      texts[n]=field.value;
      nextButton.disabled=!available(n);
      if(texts[n].trim())skipped.delete(n);
      markChanged();
    }
    field.oninput=apply;
    const load=async file=>{
      if(!file || !/\.(txt|md|markdown)$/i.test(file.name) || file.size>3000000)throw Error('请选择 3 MB 以内的 TXT 或 Markdown 稿件。');
      field.value=await file.text();apply();field.focus();
    };
    field.ondragover=e=>e.preventDefault();
    field.ondrop=e=>{e.preventDefault();load(e.dataTransfer.files[0]).catch(e=>alert(e.message));};
    action('导入稿件',()=>pick('.txt,.md,.markdown',load));
    if(n===1)action('试用示例',async()=>{
      if(field.value && !confirm('用示例替换当前逐字稿？'))return;
      const previous=field.value;
      exampleText=await readExample();
      if(!field.isConnected || field.value!==previous)return;
      field.value=exampleText;
      apply();
    });
    let skipButton;
    if(n!==1){
      action('使用逐字稿',()=>{if(!texts[1])return location.hash=route(1);field.value=texts[1];apply();});
      skipButton=action('跳过',()=>{confirmed.delete(n);skipped.add(n);markChanged();location.hash=route(n===2?3:5);},true);
    }
    const nextButton=confirmButton(n,n===1?2:n===2?3:5);
    if(skipButton){
      const choices=document.createElement('div');
      choices.className='st-choices';
      choices.append(skipButton,nextButton);
      bar.append(choices);
    }
    preview.append(field);
  }
  function pick(accept,fn){
    const picker=document.createElement('input');
    picker.type='file';picker.accept=accept;
    picker.onchange=()=>{if(picker.files[0])Promise.resolve(fn(picker.files[0])).catch(e=>alert(e.message));};
    picker.click();
  }
  function setMedia(n,file){
    if(local && file && fields[n] && !hasMedia()){
      for(const key of Object.keys(fields))confirmed.delete(+key);
    }
    confirmed.delete(n);
    if(n===7||n===8)delete texts[9];
    if(file)files[n]=file;else delete files[n];
    if(n===7){output='';$('render-download').hidden=true;}
    if(fields[n]){
      // Avoid silently mixing the demo's sound or timing with an imported project.
      if(file)for(const key of Object.values(fields)){
        const sample=form.elements[key];
        if(sample.dataset.example){sample.value='';delete sample.dataset.example;}
      }
      const input=form.elements[fields[n]], list=new DataTransfer();
      if(file)list.items.add(file);
      input.files=list.files;delete input.dataset.example;
      $('render-clear-audio').hidden=!form.elements.audio.files.length;
    }
    markChanged();
  }
  for(const [n,key] of Object.entries(fields)){
    form.elements[key].addEventListener('change',e=>setMedia(+n,e.target.files[0]));
  }
  const projectTitle=()=>local?$('st-name').value:texts.coverTitle||'用 HyperFrames 把 HTML 做成视频';
  function coverMaker(){
    const title=document.createElement('input'), ratio=document.createElement('select');
    title.value=projectTitle();
    title.maxLength=40;title.setAttribute('aria-label','封面标题');
    ratio.setAttribute('aria-label','封面比例');
    for(const shape of ['16:9','4:3','3:4'])ratio.add(new Option(shape));
    const canvas=document.createElement('canvas');
    const drawCover=()=>{
      const [w,h]=ratio.value.split(':').map(Number);
      canvas.width=Math.round(1080*w/Math.min(w,h));canvas.height=Math.round(1080*h/Math.min(w,h));
      const ctx=canvas.getContext('2d'), width=canvas.width, height=canvas.height;
      ctx.fillStyle='#16151c';ctx.fillRect(0,0,width,height);
      ctx.fillStyle='#ffe477';ctx.fillRect(width*.09,height*.18,width*.13,20);
      const lines=[''];
      ctx.font='bold '+Math.round(width*.078)+'px "Microsoft YaHei",sans-serif';
      for(const char of title.value){
        if(ctx.measureText(lines.at(-1)+char).width>width*.84)lines.push('');
        lines[lines.length-1]+=char;
      }
      const gap=Math.min(width*.102,height*.57/lines.length);
      ctx.fillStyle='#fffaf0';
      ctx.font='bold '+Math.round(gap*.76)+'px "Microsoft YaHei",sans-serif';
      lines.forEach((line,i)=>ctx.fillText(line,width*.087,height*.55+(i-(lines.length-1)/2)*gap));
    };
    title.oninput=ratio.onchange=drawCover;
    bar.append(title,ratio);
    action('使用此封面',async()=>{
      if(!title.value.trim())return title.focus();
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
      if(!local)texts.coverTitle=title.value.trim();
      setMedia(8,new File([blob],'封面.png',{type:'image/png'}));display();
    },true);
    drawCover();preview.append(canvas);
  }
  function mediaPanel(n){
    const file=files[n];
    const label={3:'配音',5:'演示 HTML',6:'SRT 字幕',7:'成片',8:'封面'}[n];
    const load=async f=>{
      if(!f)return;
      const allowed={3:/\.(mp3|wav|m4a|aac|ogg|flac|opus)$/i,5:/\.html?$/i,6:/\.srt$/i,7:/\.mp4$/i,8:/\.(jpe?g|webp|png)$/i};
      if(!allowed[n].test(f.name))throw Error('请选择正确的'+label+'文件。');
      setMedia(n,f);display();
    };
    if(local || n===5 || n===8){
      action((file?'更换':'导入')+label,()=>pick(types[n],load));
      if(file)action('移除',()=>{setMedia(n,null);display();});
      preview.ondragover=e=>e.preventDefault();
      preview.ondrop=e=>{e.preventDefault();load(e.dataTransfer.files[0]).catch(e=>alert(e.message));};
    }
    if(n===5){
      action('生成提示词',()=>{$('st-skill').open=true;$('st-skill').scrollIntoView({block:'start'});},true);
    }
    if(n===7){
      confirmButton(7,confirmed.has(8)?9:8);
      if(!local||!available(7)){preview.hidden=true;return;}
    }
    if(n===8){
      if(!file){coverMaker();return;}
      confirmButton(8,confirmed.has(7)?9:7);
    }
    const src=file?(objectURL=URL.createObjectURL(file)):n===7?output:sampleMedia(n)?base+examples[n]:'';
    if(!src){
      preview.textContent=n===5?'将 AI 生成的 HTML 拖到这里预览。下方可选择模板、生成提示词。':
        n===8?'准备一张 JPG、PNG 或 WebP 封面。推荐横版 16:9 或 4:3，竖版 3:4。':'将'+label+'文件拖到这里。';
      if(!local)link('下载桌面版',setup,'HTML-Studio-Setup.exe');
      return;
    }
    if(file)link('下载',src,file.name);
    else if(!local)link('下载示例'+label,src,examples[n]);
    if(n===3 || n===5 || n===6)confirmButton(n,n===3?6:7);
    if(n===6){
      const pre=document.createElement('pre');preview.append(pre);
      (file?file.text():fetch(src).then(r=>r.text())).then(t=>pre.textContent=t).catch(()=>pre.textContent='字幕读取失败');
    }else{
      const node=document.createElement(({3:'audio',5:'iframe',7:'video',8:'img'})[n]);
      if(n===5){node.setAttribute('sandbox','allow-scripts');node.title='HTML 演示预览';}
      node.controls=true;node.src=src;preview.append(node);
    }
  }
  function publishPanel(){
    if(!confirmed.has(7) || !confirmed.has(8)){
      preview.textContent='请先确认成片和封面。';
      link('视频生成','#hyperframes');link('制作封面','#step-8');
      return;
    }
    const field=document.createElement('textarea');
    field.setAttribute('aria-label','发布文案');
    field.value=texts.caption??[projectTitle(),texts[1]?.slice(0,200)].filter(Boolean).join('\n\n');
    field.oninput=()=>{texts.caption=field.value;markChanged();};
    action('复制文案',()=>copy(field.value),true);
    if(!local)link('下载示例成片',base+examples[7],examples[7]);
    if(output)link('下载成片',output,'成片.mp4');
    action(texts[9]?'撤销标记':'标记已发布',()=>{texts[9]=texts[9]?'':'done';markChanged();display();});
    preview.append(field);
    const links=document.createElement('div');links.className='st-actions';links.append('手动投稿');
    for(const [label,url] of Object.entries({'B 站':'https://member.bilibili.com/platform/upload/video/frame','抖音':'https://creator.douyin.com/creator-micro/content/upload','视频号':'https://channels.weixin.qq.com/platform','小红书':'https://creator.xiaohongshu.com/publish/publish','YouTube':'https://www.youtube.com/upload'})){
      const a=document.createElement('a');a.textContent=label+' ↗';a.href=url;a.target='_blank';a.rel='noopener noreferrer';links.append(a);
    }
    preview.append(links);
  }
  function articlePanel(){
    const field=document.createElement('textarea'), paper=document.createElement('article');
    preview.className='st-article';
    field.setAttribute('aria-label','文章正文');field.value=texts.article??texts[1]??'';
    function paint(){
      paper.replaceChildren();
      for(const line of field.value.split(/\n+/).filter(Boolean)){
        const title=/^#{1,3}\s/.test(line);
        const p=document.createElement(title?'h3':'p');
        p.textContent=line.replace(/^#{1,3}\s/,'');
        p.style.cssText=title?'color:#6046a0;font-size:19px;margin:24px 0 12px':'font-size:16px;line-height:1.9;margin:0 0 16px';
        paper.append(p);
      }
    }
    field.oninput=()=>{texts.article=field.value;paint();markChanged();};
    paint();preview.append(field,paper);
    action('复制排版',async()=>{
      await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([paper.innerHTML],{type:'text/html'}),'text/plain':new Blob([field.value],{type:'text/plain'})})]);
      bar.querySelector('button').textContent='已复制';
    },true);
    link('打开公众号 ↗','https://mp.weixin.qq.com/');
  }
  function display(){
    if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}
    bar.replaceChildren();preview.replaceChildren();preview.hidden=false;preview.className='';
    preview.ondragover=preview.ondrop=null;
    $('st-work').querySelector('summary').textContent=steps[step]||'公众号排版';
    generator.hidden=$('st-skill').hidden=step!==5;
    render.hidden=step!==7;
    if(step===5)syncSource();
    if([1,2,4].includes(step))textPanel(step);
    else if(step===9)publishPanel();
    else if(!step)articlePanel();
    else mediaPanel(step);
    progress();requestAnimationFrame(draw);
  }
  function syncSource(){
      const director=!skipped.has(4)&&texts[4]?.trim();
      const text=texts[director?4:1];
      const sourceKey=JSON.stringify([!!director,text||'']);
      if(text && sourceKey!==lastSource){
        const mode=document.querySelector('[name="generation-mode"][value="'+(director?'director':'presentation')+'"]');
        if(!mode.checked)mode.click();
        if($('generation-source').value!==text){
          $('generation-source').value=text;
          $('generation-source').dispatchEvent(new Event('input',{bubbles:true}));
        }
      }
      lastSource=sourceKey;
  }

  // Each save creates a portable snapshot. Only read filenames in the selected folder.
  async function snapshot(){
    const parent=await window.showDirectoryPicker({mode:'readwrite'});
    const title=$('st-name').value.trim()||'视频项目';
    const name=title.replace(/[\\/:*?"<>|\x00-\x1f]/g,'_')+'-'+crypto.randomUUID().slice(0,8);
    const dir=await parent.getDirectoryHandle(name,{create:true});
    const write=async(filename,blob)=>{
      const handle=await dir.getFileHandle(filename,{create:true});
      const stream=await handle.createWritable();
      try{await stream.write(blob);await stream.close();}catch(e){await stream.abort().catch(()=>{});throw e;}
    };
    const media={};
    for(const [n,f] of Object.entries(files)){
      media[n]=steps[n]+(f.name.match(/\.[a-z\d]{1,8}$/i)?.[0]||'');
      await write(media[n],f);
    }
    if(output){
      const result=await fetch(output);
      if(!result.ok)throw Error('成片无法读取，请重新渲染。');
      media[7]='成片.mp4';await write(media[7],await result.blob());
    }
    await write('studio.json',JSON.stringify({version:1,title,media,texts,skipped:[...skipped],confirmed:[...confirmed]},null,2));
    $('st-note').textContent='已保存到 '+name;dirty=false;
  }
  async function restore(){
    if(dirty&&!confirm('尚未保存当前项目，仍然打开其他项目？'))return;
    const dir=await window.showDirectoryPicker();
    const manifest=await (await dir.getFileHandle('studio.json')).getFile();
    const data=JSON.parse(await manifest.text());
    if(data.version!==1 || !data.texts || Object.values(data.texts).some(v=>typeof v!=='string'))throw Error('请选择包含 studio.json 的项目文件夹。');
    const next={};
    for(const n of Object.keys(types)){
      const name=data.media[n];
      if(name)next[n]=await (await dir.getFileHandle(name)).getFile();
    }
    texts={};skipped=new Set(data.skipped);lastSource=undefined;
    $('st-name').value=data.title;
    for(const n of Object.keys(types))setMedia(+n,next[n]);
    texts=data.texts;
    confirmed.clear();
    for(const n of numbers){
      if(n<9 && data.confirmed?.includes(n) && available(n) && !skipped.has(n))confirmed.add(n);
    }
    $('generation-source').value='';$('generation-source').dispatchEvent(new Event('input',{bubbles:true}));
    $('st-note').textContent='已打开 '+dir.name;dirty=false;
    display();
  }
  if(local){
    $('st-name').oninput=markChanged;
    for(const [id,fn] of [['st-save',snapshot],['st-open',restore]]){
      $(id).onclick=async()=>{
        if(!window.showDirectoryPicker)return alert('请使用 Edge 或 Chrome 打开此页面。');
        if($('render-fields').disabled&&!$('render-form').hidden)return alert('请等待渲染完成。');
        document.querySelector('main').inert=true;
        try{await fn();}
        catch(e){if(e.name!=='AbortError')alert((id==='st-open'?'请选择包含 studio.json 的项目文件夹。':'保存失败，请检查文件夹权限。')+'\n'+e.message);}
        finally{document.querySelector('main').inert=false;}
      };
    }
    window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=true;}});
  }
  window.fanStudio={
    hasMedia,
    rendered(url){confirmed.delete(7);delete files[7];delete texts[9];output=url;markChanged();if(step===7)display();},
    show(page){
      const active=['studio','generator','hyperframes'].includes(page);
      intro.hidden=panel.hidden=!active;
      if(!active){panel.querySelectorAll('video,audio').forEach(el=>el.pause());return;}
      document.querySelector('.hero').hidden=true;
      panel.querySelectorAll('video,audio').forEach(el=>el.pause());
      const hash=location.hash.slice(1);
      step=hash==='article'?0:numbers.find(n=>route(n)===hash)||defaultStep;
      $('st-work').open=step!==5;
      $('st-skill').open=step===5;
      display();
      if(hash&&matchMedia('(max-width:740px)').matches)requestAnimationFrame(()=>panel.scrollIntoView({block:'start'}));
    }
  };
})();
