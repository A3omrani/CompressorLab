const {chromium}=require('playwright'),fs=require('fs');
(async()=>{
const browser=await chromium.launch({headless:true});
for(const [edition,path] of [['windows','desktop/index.html'],['esp32','index.html']]){
const page=await browser.newPage({viewport:{width:1200,height:800},deviceScaleFactor:2});
page.on('pageerror',e=>{throw e});
let data= {connected:true,polling:true,port_open:true,ports:[{device:'COM5',label:'COM5 — USB Serial Port'}],settings:{baud:600,port:'COM5',verified:1,interval:400,timeout:850,tx:17,rx:16,itx:1,irx:1},key:'demo',heap:149504,logs:[],stats:{sent:840,valid:840,timeouts:0,bad:0,errors:0},state:'Running',flags:[],age:{rpm:3,status:3,power:2,temp:2,bus:1,trials:1,limit:0},command:'3000 RPM: Reply: Running',seq:0,uptime:0,values:{}};
await page.addInitScript(()=>{window.setInterval=()=>0});await page.route('http://127.0.0.1:8123/**',r=>r.request().url().endsWith('/api')?r.fulfill({json:data}):r.fulfill({contentType:'text/html',body:fs.readFileSync(path)}));
await page.goto('http://127.0.0.1:8123/');await page.waitForFunction(()=>snapshot!==null,null,{timeout:3000});
await page.locator('#rpm').fill('3000');await page.click('[data-tab="history"]');await page.click('#record');await page.click('[data-tab="dash"]');
await page.evaluate(d=>{
const hex=a=>[...a,(-a.reduce((s,n)=>s+n,0))&255].map(n=>n.toString(16).padStart(2,'0').toUpperCase()).join(' ');
for(let i=1;i<=120;i++){
const rpm=i<24?1800:i<52?2400:i<76?3000:i<97?3600:3000;
const v={rpm,status:0,temp:Math.round((32+22*(1-Math.exp(-i/55))+.6*Math.sin(i/8))*10)/10,power:Math.round(75+(rpm-1800)*.112+6*Math.sin(i/3)+2*Math.cos(i*2)),bus:Math.round(325+3*Math.sin(i/6)+Math.sin(i*2)),limit:400,trials:1};
d.values=d.sample=v;d.uptime=5*i;d.seq=i;
if(i===120)for(const [code,x] of [[136,Math.round(v.temp*10)],[132,v.bus],[129,1],[138,v.limit]]){const t=597+d.logs.length/2;d.logs.push([t,'TX',hex([165,60,code,57]),''],[t,'RX',hex([90,code,x&255,x>>8]),'OK'])}
render(d)}

},data);
await page.evaluate(()=>{window.fetch=async()=>({ok:true,json:async()=>snapshot})});
for(const theme of ['dark','light']){
if(theme==='light')await page.click('#theme');
for(const [tab,name] of Object.entries({dash:'dashboard',history:'trends',diag:'diagnostics',config:'settings'})){
await page.click('[data-tab='+tab+']');await page.evaluate(()=>{scrollTo(0,0);drawAll()});
const height=await page.locator('main').evaluate(el=>Math.ceil(el.getBoundingClientRect().height));await page.setViewportSize({width:1200,height});await page.evaluate(()=>drawAll());
if(!(await page.locator('#'+tab).isVisible())) throw Error(tab);
console.log(edition,theme,name,height);
await page.screenshot({path:'captures/'+edition+'-'+name+'-'+theme+'.png',fullPage:true});
}}
await page.close()}
await browser.close()})().catch(e=>{console.error(e);process.exit(1)})
