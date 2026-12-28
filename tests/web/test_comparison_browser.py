"""Exercise the public page in Chrome, including its real form and calculation script."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

ROOT = Path(__file__).resolve().parents[2]

# A same-origin driver uses the same controls and events as a person opening the page.
DRIVER = """<!doctype html><meta charset=utf-8><pre id="result">pending</pre><iframe id="app" src="/"></iframe><script>
const frame=document.getElementById('app');
frame.addEventListener('load',()=>{
  const out=document.getElementById('result');
  try {
    const doc=frame.contentDocument;
    function ok(value, why){ if(!value) throw new Error(why); }
    const form=doc.querySelector('#compare-form'), panel=doc.querySelector('#comparison');
    ok(form && panel, 'interactive comparison form and result required');
    const price=form.elements.asking, comps=form.elements.comparables;
    ok(panel.hidden, 'no finding before any listing is entered');
    function run(p,c){ price.value=p; comps.value=c; form.requestSubmit(); }
    const val=(name)=>panel.querySelector('[data-value="'+name+'"]').textContent;
    run('25000','22000\\n24000\\n23000');
    ok(!panel.hidden && val('difference')==='$2,000.00 above', 'price above median must not show savings');
    ok(val('median')==='$23,000.00' && val('range')==='$22,000.00 – $24,000.00', 'sorted median and observed range');
    run('20000','22000\\n24000\\n23000');
    ok(val('difference')==='$3,000.00 below', 'changing asking price changes the result');
    run('1.02','1.01\\n1.02\\n1.03\\n1.04');
    ok(val('median')==='$1.03' && val('difference')==='$0.01 below', 'even median rounds half-cent up before comparisons');
    run('23000','22000\\n23000\\n24000');
    ok(val('difference')==='At median', 'equal is not above or below');
    ['23000\\n24000','23000\\ninvalid\\n24000','-2\\n23000\\n24000','23,000.123\\n23000\\n24000'].forEach(c=>{
      run('23000',c);ok(panel.hidden && doc.querySelector('#validation').textContent.trim(), 'invalid inputs clear stale results and explain');
    });
    run('23000','$22,000.00\\n$23,000.00\\n$24,000.00');
    ok(!panel.hidden && val('median')==='$23,000.00','realistically formatted pasted prices');
    price.value=''; price.dispatchEvent(new Event('input',{bubbles:true}));
    ok(panel.hidden, 'editing clears earlier conclusion even before submit');
    ok(!doc.body.textContent.includes('99%') && !doc.body.textContent.includes('Start Free Trial'), 'no invented accuracy or unavailable checkout');
    out.textContent='PASS: actual page comparison, direction, boundary, invalid inputs and stale result checks';
  }catch(e){out.textContent='FAIL: '+e.message}
});
</script>"""


class BrowserComparison(unittest.TestCase):
    def test_customer_can_compare_actual_inputs(self):
        with TemporaryDirectory() as directory, TemporaryDirectory() as profile:
            web = Path(directory)
            (web / 'index.html').write_bytes((ROOT / 'index.html').read_bytes())
            assets = ROOT / 'assets'
            if assets.exists():
                shutil.copytree(assets, web / 'assets')
            (web / 'driver.html').write_text(DRIVER)
            server = ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=directory))
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                chrome = os.environ.get('CHROME_BIN') or shutil.which('google-chrome') or shutil.which('chromium')
                self.assertTrue(chrome, 'Chrome must be installed to run the customer-path test')
                result = subprocess.run([chrome, '--headless', '--disable-gpu', '--disable-background-networking',
                    '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', f'--user-data-dir={profile}',
                    '--virtual-time-budget=10000','--dump-dom',f'http://127.0.0.1:{server.server_port}/driver.html'],
                    capture_output=True, text=True, timeout=40)
                self.assertEqual(result.returncode, 0, result.stderr[-1000:])
                from html.parser import HTMLParser
                class Result(HTMLParser):
                    def __init__(self):
                        super().__init__(); self.inside = False; self.message = ''
                    def handle_starttag(self, tag, attrs):
                        if tag == 'pre' and dict(attrs).get('id') == 'result': self.inside = True
                    def handle_endtag(self, tag):
                        if tag == 'pre': self.inside = False
                    def handle_data(self, data):
                        if self.inside: self.message += data
                parsed = Result(); parsed.feed(result.stdout)
                self.assertTrue(parsed.message.startswith('PASS:'), parsed.message)
                print(parsed.message)
            finally:
                server.shutdown(); server.server_close(); thread.join()


if __name__ == '__main__':
    unittest.main()
