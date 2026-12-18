const {chromium}=require(process.env.PLAYWRIGHT_PATH||'playwright');
const assert=require('node:assert/strict');
const url=process.argv[2];
assert.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
(async()=>{
  const b=await chromium.launch({executablePath:process.env.CHROME_PATH,args:['--disable-dev-shm-usage']});
  try {
    const p=await b.newPage({bypassCSP:false});
    const errors=[];
    p.setDefaultTimeout(4500);
    p.on('pageerror',e=>errors.push(e.name));
    await p.route('**/*',r=>r.request().url().startsWith(url+'/')?r.continue():r.abort());
    await p.goto(url);
    await p.getByText('Local service online').waitFor();
    await p.keyboard.press('Tab');
    assert(await p.locator('.skip').evaluate(n=>n===document.activeElement));
    if(process.env.AXE_PATH) await p.evaluate(require('node:fs').readFileSync(process.env.AXE_PATH,'utf8'));
    for(const [width,theme] of [[1350,'light'],[768,'dark'],[360,'contrast']]) {
      await p.setViewportSize({width,height:820});
      await p.locator('nav a[href="#settings"]').click();
      await p.selectOption('#theme',theme);
      assert.equal(await p.locator('html').getAttribute('data-theme'),theme);
      await p.selectOption('#size',width===360?'200':'100');
      const links=p.locator('nav a');
      assert.equal(await links.count(),13);
      for(const link of await links.all()) {
        const hash=await link.getAttribute('href');
        await link.click();
        await p.locator(hash).waitFor();
        assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),hash+' overflow');
        if(process.env.AXE_PATH) {
          const issues=await p.evaluate(async()=> (await axe.run({runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']})).violations.map(v=>[v.id,v.nodes[0].target]));
          assert.deepEqual(issues,[],hash+' '+JSON.stringify(issues));
        }
      }
    }
    for(const key of ['ikettle','coffee','fridgecam']) {
      await p.locator(`nav a[href="#${key}"]`).click();
      assert(await p.locator(`#${key} article:first-child button`).isDisabled());
      await p.locator(`#${key} form button`).click();
      await p.locator(`#${key} output`).filter({hasText:/Water ready|Brew complete|Example snapshot/}).waitFor();
    }
    const png=await p.evaluate(()=>document.createElement('canvas').toDataURL().split(',')[1]);
    p.on('dialog',d=>d.accept());
    await p.setInputFiles('input[type=file]',{name:'synthetic.png',mimeType:'image/png',buffer:Buffer.from(png,'base64')});
    await p.getByText('Save to this browser').click();
    await p.getByText(/Saved locally/).waitFor();
    await p.reload();
    await p.getByText(/Saved locally/).waitFor();
    await p.getByText('Remove saved image').click();
    await p.getByText('No saved image.').waitFor();
    await p.locator('nav a[href="#setup"]').click();
    await p.click('#check');
    await p.locator('#advice').waitFor();
    await p.route('**/api/evidence',r=>r.fulfill({json:{listeners:['mdns'],neighbours:1,candidates:[]}}));
    await p.click('#listen');
    await p.getByText(/No appliance evidence/).waitFor();
    await p.locator('nav a[href="#health"]').click();
    await p.locator('#health-result').filter({hasText:'Build: development'}).waitFor();
    await p.locator('#listener').filter({hasText:new URL(url).port}).waitFor();
    await p.locator('nav a[href="#blinkup"]').click();
    await p.click('#reference');
    await p.waitForFunction(()=>document.querySelector('#led').textContent.includes(':'));
    await p.route('**/api/kitchen',r=>r.fulfill({contentType:'text/html',body:'sign in'}));
    await p.click('#refresh');
    await p.locator('#error').filter({hasText:'proxy'}).waitFor();
    await p.unroute('**/api/kitchen');
    await p.click('#refresh');
    await p.getByText('Local service online').waitFor();
    await p.goto(url+'/advanced.html#settings');
    await p.locator('#view-settings.active').waitFor();
    await p.route('**/api/cloud',r=>r.fulfill({json:{checks:{'imp-status':'Production status unknown'}}}));
    await p.locator('[data-view="electric-imp"]').click();
    await p.click('#imp-diag-btn');
    await p.getByText('Production status unknown',{exact:true}).first().waitFor();
    await p.locator('[data-view="coffee"]').click();
    await p.click('#coffee-scan-btn');
    await p.locator('#banner').filter({hasText:'No address saved'}).waitFor();
    for (const item of await p.locator('[data-view]').all()) {
      await item.click();
      await p.locator('#view-'+await item.getAttribute('data-view')+'.active').waitFor();
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),await item.getAttribute('data-view'));
      if(process.env.AXE_PATH){
        if(!await p.evaluate(()=>!!window.axe)) await p.evaluate(require('node:fs').readFileSync(process.env.AXE_PATH,'utf8'));
        const issues=await p.evaluate(async()=> (await axe.run({runOnly:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']})).violations.map(v=>[v.id,v.nodes[0].target]));
        assert.deepEqual(issues,[]);
      }
    }
    assert.deepEqual(errors,[]);
    console.log('Browser checks passed');
  } finally {await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
