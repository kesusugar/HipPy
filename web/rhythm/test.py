from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--enable-unsafe-swiftshader'])
 t=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 t.on('pageerror',lambda m: print('ERROR',m))
 t.on('console',lambda m:print(m.text[:650]) if m.type=='error' else None)
 t.add_init_script("window.clock=1;Object.defineProperty(AudioContext.prototype,'currentTime',{get(){return window.clock}})")
 t.goto('http://localhost:3000/rhythm/')
 t.wait_for_selector('#foot:enabled',timeout=5000)
 t.wait_for_timeout(650)
 t.screenshot(path='game.png')
 t.tap('#foot')
 t.evaluate('clock=1.95')
 t.wait_for_timeout(250)
 t.screenshot(path='play.png')
 c=t.context.new_cdp_session(t)
 def swipe(sides):
  for event,f in [('touchStart',0),('touchMove',.5),('touchMove',1),('touchEnd',None)]:
   points=[] if f==None else [dict(x=195+s*(122-67*f),y=442-179*f,id=i+1) for i,s in enumerate(sides)]
   c.send('Input.dispatchTouchEvent',{'type':event,'touchPoints':points})
 swipe([-1,1])
 print('both',t.inner_text('#score'))
 assert int(t.inner_text('#score'))>=300
 t.evaluate('clock=1.98');t.wait_for_timeout(250);t.screenshot(path='strike.png')
 t.evaluate('clock=2.45');swipe([-1])
 print('miss',t.inner_text('#score'));assert t.inner_text('#score')=='275'
 t.tap('#foot');assert t.inner_text('#auto')=='再開'
 t.tap('#foot')
 t.evaluate('clock=2.95');swipe([1]);assert t.inner_text('#score')=='425'
 t.evaluate('clock=31.01');t.wait_for_selector('dialog[open]')
 assert t.inner_text('#rank')=='A'
 t.locator('dialog').screenshot(path='rank.png')
 t.tap('summary'); assert t.locator('#rules div').count()==5
 assert t.locator('#rules .earned').get_attribute('data-rank')=='A'
 t.tap('summary')
 print(t.inner_text('dialog'));t.tap('#ok');assert t.inner_text('#score')=='0'
 b.close()
