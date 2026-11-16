const {chromium}=require('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});let errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('file:///C:/Users/User/Desktop/Datathon/output/presentation/Madrid_Team_Kickoff.html');
 await page.locator('#nav [data-slide="2"]').click();
 await page.screenshot({path:'C:/Users/User/Desktop/Datathon/tmp/pdfs/kickoff-map.png',fullPage:true});
 await page.locator('[data-branch="2"]').click();
 await page.locator('#team-detail h3').waitFor();assert.match(await page.locator('#team-detail').innerText(),/Energy \/ depots/);
 for(let i=0;i<6;i++){await page.locator(`[data-team="${i}"]`).click();assert.equal(await page.locator(`[data-team="${i}"]`).getAttribute('aria-pressed'),'true');}
 await page.locator('#nav [data-slide="3"]').click();
 for(let i=0;i<6;i++){await page.locator(`[data-layer="${i}"]`).click();assert.equal(await page.locator(`[data-layer="${i}"]`).getAttribute('aria-pressed'),'true');}
 await page.locator('#nav [data-slide="1"]').click();await page.locator('[data-scope="extra"]').click();assert.match(await page.locator('#scope').innerText(),/Add realism/);assert.equal(await page.locator('.concept').evaluate(el=>el.complete&&el.naturalWidth>0),true);
 await page.locator('#nav [data-slide="8"]').click();await page.locator('[data-check="0"]').check();assert.match(await page.locator('#check-status').innerText(),/1 of 8/);
 await page.locator('#nav [data-slide="9"]').click();await page.locator('#owners').fill('QA temporary owner');
 const download=page.waitForEvent('download');await page.locator('#export').click();assert.equal((await download).suggestedFilename(),'Madrid-meeting-notes.txt');
 await page.reload();await page.locator('#nav [data-slide="9"]').click();assert.equal(await page.locator('#owners').inputValue(),'QA temporary owner');
 await page.evaluate(()=>localStorage.removeItem('madrid-kickoff-v1'));await page.reload();
 for(const width of [1440,390]){
  await page.setViewportSize({width,height:1000});
  for(let i=0;i<11;i++){
   await page.locator(`#nav [data-slide="${i}"]`).click();
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);assert.equal(overflow,false,`Overflow slide ${i} width ${width}`);
  }
 }
 await page.locator('#nav [data-slide="4"]').click();await page.screenshot({path:'C:/Users/User/Desktop/Datathon/tmp/pdfs/kickoff-mobile.png',fullPage:true});
 assert.deepEqual(errors,[]);console.log('PASS: 11 chapters; 6 team branches; 6 data layers; feature scope; embedded image; checklist; notes persistence/export; desktop/mobile overflow; no JS errors.');
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
