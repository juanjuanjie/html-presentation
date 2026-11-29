(() => {
  const form = document.getElementById('render-form');
  const fields = document.getElementById('render-fields');
  const status = document.getElementById('render-status');
  const log = document.getElementById('render-log');
  const download = document.getElementById('render-download');
  const localHelp = document.getElementById('render-local');
  let connected = false;

  async function checkService() {
    if (location.hash !== '#hyperframes' || connected) return;
    if (['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)) {
      try {
        const res = await fetch('/api/video-render/history', {cache:'no-store'});
        connected = res.ok && (await res.json()).code === 0;
      } catch (_) { /* Static servers do not provide a render API. */ }
    }
    fields.disabled = !connected;
    form.hidden = !connected;
    localHelp.hidden = connected;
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
        return;
      }
      if (/Traceback \(most recent call last\)|^\w*Error:/m.test(log.textContent)) {
        throw new Error('渲染失败，请查看日志。');
      }
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (fields.disabled) return;
    const data = new FormData(form);
    const audio = data.get('audio');
    if (!audio.name) data.delete('audio');
    const htmlFile = data.get('html');
    // Stable filenames also support Chinese-only names with the service's secure_filename().
    data.set('html', htmlFile, 'presentation.html');
    data.set('srt', data.get('srt'), 'subtitles.srt');
    if (audio.name) data.set('audio', audio, 'audio' + (audio.name.match(/\.[a-z0-9]+$/i)?.[0] || ''));
    fields.disabled = true;
    download.hidden = true;
    log.hidden = true;
    status.textContent = '正在提交渲染素材…';
    try {
      const task = await readResult(await fetch('/api/video-render/start', {method:'POST', body:data}));
      await followTask(task.task_id);
    } catch (error) {
      status.textContent = error.message;
    } finally {
      fields.disabled = false;
    }
  });
})();
