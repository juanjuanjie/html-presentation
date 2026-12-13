(() => {
  const form = document.getElementById('render-form');
  const fields = document.getElementById('render-fields');
  const status = document.getElementById('render-status');
  const log = document.getElementById('render-log');
  const download = document.getElementById('render-download');
  const localHelp = document.getElementById('render-local');
  const dialog = document.getElementById('render-example-dialog');
  const clearAudio = document.getElementById('render-clear-audio');
  const examples = [
    {field:'html', name:'presentation.html', label:'演示 HTML'},
    {field:'srt', name:'subtitles.srt', label:'SRT 字幕'},
    {field:'audio', name:'narration.wav', label:'配音'}
  ];
  function remainingExamples() {
    return examples.filter(({field}) => form.elements[field].dataset.example === 'true');
  }
  async function prefillExamples() {
    status.textContent = '正在载入示例文件…';
    const results = await Promise.allSettled(examples.map(async ({field, name}) => {
      const input = form.elements[field];
      if (input.files.length) return;
      const response = await fetch('assets/examples/hyperframes/' + name, {signal:AbortSignal.timeout(15000)});
      if (!response.ok) throw new Error(name);
      const blob = await response.blob();
      if (input.files.length || window.fanStudio?.hasMedia()) return;
      const transfer = new DataTransfer();
      transfer.items.add(new File([blob], name, {type:blob.type}));
      input.files = transfer.files;
      input.dataset.example = 'true';
    }));
    const missing = examples.filter((_, index) => results[index].status === 'rejected');
    status.textContent = missing.length ? '以下示例未能载入，请选择本地文件：' + missing.map(item => item.label).join('、') : '';
    clearAudio.hidden = !form.elements.audio.files.length;
  }
  form.addEventListener('change', event => {
    if (event.target.type === 'file') {
      delete event.target.dataset.example;
      clearAudio.hidden = !form.elements.audio.files.length;
    }
    status.textContent = '';
    download.hidden = true;
    log.hidden = true;
  });
  clearAudio.addEventListener('click', () => {
    const audio = form.elements.audio;
    audio.value = '';
    audio.dispatchEvent(new Event('change', {bubbles:true}));
    audio.focus();
  });
  let connected = false;
  let checking = false;

  async function checkService() {
    if (location.hash !== '#hyperframes' || connected || checking) return;
    checking = true;
    if (['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)) {
      try {
        const res = await fetch('/api/video-render/history', {cache:'no-store'});
        connected = res.ok && (await res.json()).code === 0;
      } catch (_) { /* Static servers do not provide a render API. */ }
    }
    form.hidden = !connected;
    localHelp.hidden = connected;
    if (connected) {
      if (!window.fanStudio?.hasMedia()) await prefillExamples();
      fields.disabled = false;
    }
    checking = false;
  }
  window.addEventListener('hashchange', checkService);
  checkService();

  async function readResult(response) {
    const result = await response.json();
    if (!response.ok || result.code !== 0) throw new Error(result.msg || '渲染服务返回错误');
    return result;
  }

  async function followTask(id) {
    const path = '/api/video-render/status/' + encodeURIComponent(id);
    for (;;) {
      let response;
      try {
        response = await fetch(path, {cache:'no-store'});
      } catch (_) {
        status.textContent = '连接中断，正在重新查询当前任务…';
        await new Promise(resolve => setTimeout(resolve, 3000));
        continue;
      }
      const result = await readResult(response);
      log.textContent = result.log || '';
      log.hidden = !result.log;
      status.textContent = result.msg;
      if (result.done) {
        download.href = result.download_url;
        download.hidden = false;
        window.fanStudio?.rendered(result.download_url);
        return;
      }
      if (/Traceback \(most recent call last\)|^\w*Error:/m.test(log.textContent)) {
        throw new Error('渲染失败，请查看日志。');
      }
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    if (fields.disabled || dialog.open) return;
    const remaining = remainingExamples();
    if (remaining.length) {
      document.getElementById('render-example-message').textContent =
        remaining.map(item => item.label).join('、') + '仍在使用默认示例。制作自己的视频时，请返回上传对应文件。';
      dialog.showModal();
      return;
    }
    startRender();
  });
  document.getElementById('render-replace-example').addEventListener('click', () => {
    dialog.close();
    const first = remainingExamples()[0];
    if (first) form.elements[first.field].focus();
  });
  document.getElementById('render-use-example').addEventListener('click', () => {
    dialog.close();
    if (form.reportValidity()) startRender();
  });

  async function startRender() {
    if (fields.disabled) return;
    const data = new FormData(form);
    fields.disabled = true;
    download.hidden = true;
    log.hidden = true;
    try {
      // Stable filenames also support Chinese-only names with the service's secure_filename().
      data.set('html', data.get('html'), 'presentation.html');
      data.set('srt', data.get('srt'), 'subtitles.srt');
      const audio = data.get('audio');
      if (audio.name) data.set('audio', audio, 'audio' + (audio.name.match(/\.[a-z0-9]+$/i)?.[0] || ''));
      else data.delete('audio');
      status.textContent = '正在提交渲染素材…';
      const task = await readResult(await fetch('/api/video-render/start', {method:'POST', body:data}));
      await followTask(task.task_id);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      fields.disabled = false;
    }
  }
})();
