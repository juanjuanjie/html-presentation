"""Exercise the packaged studio without installing it or touching user projects."""
import io
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

SITE = Path(__file__).resolve().parents[1]


def unpack(root):
    data = (SITE / 'downloads/HTML-Studio-Setup.exe').read_bytes()
    # The .NET executable embeds renderer.zip as an uncompressed assembly resource.
    end = data.rindex(b'PK\x05\x06') + 22
    with zipfile.ZipFile(io.BytesIO(data[:end])) as archive:
        for asset in ('index.html', 'assets/studio.js', 'assets/studio.css'):
            assert archive.read('site/' + asset) == (SITE / asset).read_bytes()
        assert 'site/docs/COPYING.GPLv3.txt' in archive.namelist()
        archive.extractall(root)


def check(url):
    with sync_playwright() as pw:
        chrome = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
        browser = pw.chromium.launch(executable_path=chrome) if chrome.exists() else pw.chromium.launch(channel='chrome')
        page = browser.new_page(viewport={'width':1360,'height':900})
        page.set_default_timeout(6000)
        errors = []
        page.on('pageerror', lambda e: errors.append(e.stack))
        page.on('dialog', lambda dialog: (print('dialog',dialog.message),dialog.accept()))
        page.route('https://**', lambda route: route.abort())
        # The project is saved only to the disposable test browser's private filesystem.
        page.add_init_script("""window.showDirectoryPicker=async({mode}={})=>{
          const root=await navigator.storage.getDirectory();
          if(mode==='readwrite') return root;
          for await(const h of root.values()) if(h.kind==='directory') return h;
        }""")
        page.goto(url,wait_until='domcontentloaded')
        el = page.locator
        expect(el('html')).to_have_attribute('data-ui-style','doodle')
        expect(el('#st-map .st-step')).to_have_count(9)
        expect(el('#st-save')).to_be_visible()
        expect(el('.st-intro h1 > span')).to_have_text('HTML')
        expect(el('#st-5')).to_have_attribute('aria-current','step')
        expect(el('#st-work')).to_have_js_property('open',False)
        expect(el('#st-skill')).to_have_js_property('open',True)
        expect(el('#generation-source')).to_have_value(re.compile('HyperFrames'))
        el('#st-1').click()
        el('#st-preview textarea').fill('这是测试逐字稿。')
        el('[data-confirm-step="1"]').click()
        expect(el('#st-1 small')).to_have_text('已确认')
        el('#st-bar .st-main').filter(has_text='跳过').click()
        el('[data-confirm-step="3"]').click()
        el('[data-confirm-step="6"]').click()
        expect(el('#render-example-preview')).to_have_js_property('open',False)
        el('#st-5').click()
        expect(el('#generation-source')).to_have_value('这是测试逐字稿。')
        el('#generation-build').click()
        expect(el('#generation-prompt')).to_have_value(re.compile('这是测试逐字稿'),timeout=10000)
        el('#st-8').click()
        el('#st-bar input').fill('测试封面')
        el('#st-bar .st-main').click()
        expect(el('#st-preview img')).to_be_visible()
        el('[data-confirm-step="8"]').click()
        expect(el('#st-8 small')).to_have_text('已确认')
        el('#st-8').click()
        expect(el('#st-preview img')).to_be_visible()
        el('#st-save').click()
        expect(el('#st-note')).to_contain_text('已保存')
        page.reload(wait_until='domcontentloaded')
        el('#st-open').click()
        expect(el('#st-note')).to_contain_text('已打开')
        expect(el('#st-8 small')).to_have_text('已确认')
        expect(el('#st-preview img')).to_be_visible()
        el('#st-1').click()
        expect(el('#st-preview textarea')).to_have_value('这是测试逐字稿。')
        print('Project, cover and generator OK')
        el('#st-7').click()
        expect(el('#render-fields')).to_be_enabled(timeout=18000)
        expect(el('#render-local')).to_be_hidden()
        el('#render-form [type=submit]').click()
        el('#render-use-example').click()
        page.wait_for_function("!document.querySelector('#render-fields').disabled",timeout=240000)
        print(el('#render-status').inner_text(),el('#render-log').text_content()[-260:])
        expect(el('#render-download')).to_be_visible()
        page.wait_for_function("document.querySelector('#st-preview video')?.duration > 1")
        print('Rendered MP4',page.eval_on_selector('#st-preview video','v=>[v.videoWidth,v.videoHeight,v.duration]'))
        el('[data-confirm-step="7"]').click()
        expect(el('#st-preview textarea')).to_be_visible()
        assert not errors,errors
        browser.close()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        root = Path(folder)
        unpack(root)
        service = subprocess.Popen([root/'runtime/python.exe','-E','-s','server.py','--no-browser'],
                                   cwd=root,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
        try:
            link = service.stdout.readline().strip()
            assert link.startswith('http://127.0.0.1:'),link
            check(link)
        finally:
            service.terminate()
            service.wait(timeout=10)
