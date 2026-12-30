from playwright.sync_api import sync_playwright
with sync_playwright() as a:
 b=a.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto('http://127.0.0.1:3000')
 p.wait_for_timeout(500)
 assert p.locator('#radius').input_value()=='48'
 assert p.evaluate('document.documentElement.scrollWidth')==390
 c=p.context.new_cdp_session(p)
 def touch(kind,points):
  c.send('Input.dispatchTouchEvent',dict(type='touch'+kind,touchPoints=[dict(x=x,y=y,id=i+1) for i,(x,y) in enumerate(points)]))
 touch('Start',[(130,240),(249,248)])
 touch('Move',[(154,200),(221,272)])
 p.wait_for_timeout(500)
 print('two finger displacement',p.locator('#mm').text_content(),flush=True)
 assert float(p.locator('#mm').text_content())>5
 touch('End',[])
 p.wait_for_function("document.querySelector('#mm').textContent==='0.0'",timeout=14000)
 p.tap('#help')
 assert p.locator('dialog').is_visible()
 p.tap('#close')
 p.tap('#view button:first-child')
 touch('Start',[(20,180)])
 touch('Move',[(75,200)])
 touch('End',[])
 assert not p.locator('#view .on').count()
 p.tap('#style button:last-child')
 p.tap('#model button:first-child')
 p.tap('#reset')
 assert p.locator('#presetName').text_content()=='FULL'
 assert not errors,errors
 print('touch OK')
 b.close()
