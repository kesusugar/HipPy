from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
with sync_playwright() as a:
    b=a.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
    p=b.new_page(viewport={'width':1366,'height':820})
    p.on('pageerror',lambda e:print('ERROR',e,flush=True))
    p.on('console',lambda msg:print(msg.text[:400]) if msg.type=='error' else None)
    if len(sys.argv)>1:p.goto(sys.argv[1])
    else:
        p.context.set_offline(True)
        p.set_content(Path('public/index.html').read_text())
    assert p.locator('#radius').input_value()=='48'
    p.wait_for_timeout(900)
    p.screenshot(path='/tmp/lab.png')
    print(p.locator('#hint').text_content(),flush=True)
    print(p.evaluate('document.querySelector("aside").scrollHeight'))
    for mode in ('grab','press','pinch'):
        p.click('[data-v="'+mode+'"]')
        p.mouse.move(450,420);p.mouse.down();p.mouse.move(520,485,steps=4);p.wait_for_timeout(400)
        print(mode,p.locator('#mm').text_content(),p.locator('#status').text_content(),flush=True)
        assert float(p.locator('#mm').text_content())>1
        p.screenshot(path='/tmp/'+mode+'.png')
        p.mouse.up()
    p.click('#view button:last-child');p.click('#model button:first-child');p.click('#style button:nth-child(2)')
    p.wait_for_timeout(300)
    p.screenshot(path='/tmp/side.png')
    p.click('#reset')
    p.set_viewport_size({'width':390,'height':844})
    p.wait_for_timeout(500)
    p.screenshot(path='/tmp/mobile.png')
    b.close()
