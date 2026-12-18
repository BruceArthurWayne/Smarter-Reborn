'use strict';
const el = id => document.getElementById(id);
const media = matchMedia('(prefers-color-scheme: dark)');
function display() {
  document.documentElement.dataset.theme = el('theme').value === 'auto'
    ? (media.matches ? 'dark' : 'light') : el('theme').value;
  document.documentElement.style.fontSize = el('size').value + '%';
}
for (const id of ['theme','size']) {
  const input = el(id);
  try {
    const saved = localStorage.getItem('kitchen.'+id);
    if ([...input.options].some(o=>o.value===saved)) input.value = saved;
  } catch {}
  input.onchange = () => {
    display();
    try { localStorage.setItem('kitchen.'+id,input.value); } catch {}
  };
}
media.addEventListener('change',display);
display();

async function request(path, data) {
  const controller = new AbortController();
  const timer = setTimeout(()=>controller.abort(),['cloud','evidence'].includes(path)?15000:6000);
  try {
    const response = await fetch('/api/'+path, {signal:controller.signal,cache:'no-store',
      ...(data ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)} : {})});
    if (response.redirected || [401,403].includes(response.status)) throw Error('Sign in through Umbrel again.');
    if (path==='monitor' && response.status===409) throw Error('Address or device already saved. Existing settings were preserved.');
    if (path==='monitor' && response.status===400) throw Error('Check the reserved address and configured local network.');
    if (response.status===409) throw Error('This check is busy or paused during deployment review.');
    if (response.status===404) throw Error('This API is missing. Check the running build in System health.');
    if (!response.ok) throw Error('The service could not complete this check. Try again.');
    if (!response.headers.get('content-type')?.includes('application/json')) throw Error('Check the Umbrel proxy and sign in again.');
    return await response.json();
  } catch (e) {
    if (controller.signal.aborted) throw Error('The local service took too long to reply.');
    if (e instanceof TypeError || e instanceof SyntaxError) throw Error('Unable to read a response from the local service.');
    throw e;
  } finally { clearTimeout(timer); }
}

const models = {
  ikettle: ['iKettle','3rd generation','M20 21h24l5 27q0 6-6 6H20q-6 0-5-6z M20 23 8 18l9 18 M45 25q19-2 4 21 M24 15h16 M32 29v15',
    'Boil water','Temperature and water level unavailable.'],
  coffee: ['Coffee machine','2nd generation','M13 54V10h38v13H20v31 M13 54h39 M31 23v5 M25 33h20l3 15H23z M46 34q13 0 2 10 M40 16h4',
    'Brew coffee','Brewing status and water level unavailable.'],
  fridgecam: ['FridgeCam','Snapshot camera','M12 15q0-6 6-6h28q6 0 6 6v34q0 6-6 6H18q-6 0-6-6z M43 30a11 11 0 1 1-22 0 11 11 0 1 1 22 0 M30 48h4',
    'Fetch snapshot','No authorised snapshot, timestamp, door event, temperature or battery reading.']
};
function choices(name,label,values,selected) {
  return `<label>${label}<select name="${name}">${values.map(v=>`<option ${v===selected?'selected':''}>${v}</option>`).join('')}</select></label>`;
}
const controls = {
  ikettle: choices('target','Temperature preset (°C)',[60,70,80,85,90,95,100],100),
  coffee: choices('cups','Cups',Array.from({length:12},(_,i)=>i+1),2)
    +choices('strength','Strength',['Mild','Medium','Strong'],'Medium')
    +choices('source','Coffee',['Beans','Ground']),
  fridgecam:''
};
for (const [key,[name,model,path,action,missing]] of Object.entries(models)) {
  // Templates contain only constants. Network results always use textContent.
  el('tiles').insertAdjacentHTML('beforeend',`<a class="tile" href="#${key}">
    <svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>
    <strong>${name}</strong>${model}<p id="tile-${key}">Checking…</p><b>View details →</b></a>`);
  el(key).innerHTML = `<article><h2>${model}</h2><p id="real-${key}">Checking…</p>
    <p>${missing}</p><button disabled>${action} · Locked</button></article>
    <article><span class="badge">Simulation mode</span><h2>Try an example</h2>
    <p>Sample values only. Nothing is sent to an appliance or Home Assistant.</p>
    <form><div class="fields">${controls[key]}${key==='fridgecam'?'':choices('warm','Keep warm (minutes)',[0,5,10,15,20,25,30])}</div>
    <button>Simulate: ${action}</button><output aria-live="polite"></output></form>
    ${key==='fridgecam'?`<figure hidden><svg viewBox="0 0 240 120" width="320" role="img" aria-label="Illustration of a carton and two apples on a shelf">
    <rect width="240" height="120" fill="#d9ede5"/><path fill="#277466" d="M40 96V35L55 15H83L98 35V96Z"/><path stroke="white" stroke-width="6" d="M40 49H98"/><circle cx="136" cy="76" r="20" fill="#ba5030"/><circle cx="177" cy="76" r="20" fill="#759136"/><path stroke="#183a33" stroke-width="4" d="M0 98H240M136 60l-4-15M177 60l6-14"/></svg>
    <figcaption>Simulation · Example still image</figcaption></figure>`:''}</article>`;
  const form = el(key).querySelector('form');
  form.onsubmit = async event => {
    event.preventDefault();
    const output = form.querySelector('output');
    const figure = el(key).querySelector('figure');
    if (figure) figure.hidden = true;
    const data = Object.fromEntries(new FormData(form));
    for (const field of ['target','cups','warm']) if (field in data) data[field] = Number(data[field]);
    const inputs = [...form.querySelectorAll('button,select')];
    inputs.forEach(input=>input.disabled=true);
    try {
      const sample = await request('simulate',{model:key,...data});
      if (sample.state!=='Simulation mode' || sample.model!==key) throw Error('Unexpected simulation response.');
      output.textContent = `Simulation · ${sample.start}`;
      await new Promise(done=>setTimeout(done,1000));
      output.textContent = `Simulation · ${sample.finish}` + (figure?' · '+new Date(sample.timestamp).toLocaleString():'');
      if (figure) figure.hidden = false;
    } catch(e) { output.textContent = e.message; }
    finally { inputs.forEach(input=>input.disabled=false); }
  };
}

let latest, busy=false;
async function refresh() {
  if (busy) return;
  busy=true;
  el('refresh').disabled=true;
  try {
    const data = await request('kitchen');
    if(data.version!=='0.5.1' || !data.build_id || !Object.keys(models).every(k=>data.devices?.[k]?.confidence))
      throw Error('Dashboard and backend versions disagree. Check the installed image.');
    el('build-id').textContent=`${data.version} · ${data.build_id}`;
    for (const key of Object.keys(models)) {
      const d = data.devices[key];
      el('tile-'+key).textContent = `${d.state} · ${d.lan}`;
      el('real-'+key).textContent = `Device interface: ${d.state}\n${d.lan}\nIdentity: ${d.confidence} · ${d.reason}` +
        (d.last_check?'\nChecked '+new Date(d.last_check).toLocaleString():'');
    }
    latest=data;
    el('broker').textContent = data.mqtt?'MQTT configured. Check broker connectivity in advanced settings.':'MQTT is off.';
    el('service').textContent='Local service online';
    el('error').textContent='';
  } catch(e) {
    latest=null;
    el('build-id').textContent='Backend unverified';
    for(const key of Object.keys(models)) {
      el('tile-'+key).textContent='Current status unavailable';
      el('real-'+key).textContent='Current status unavailable';
    }
    el('service').textContent='Local service unavailable';
    el('error').textContent=e.message+' Previous results may be stale. Retrying automatically.';
  } finally { busy=false; el('refresh').disabled=false; }
}
async function inspect(path,id,format,body) {
  el(id).textContent='Checking…';
  try { el(id).textContent=format(await request(path,body)); }
  catch(e) { el(id).textContent=e.message; }
}
el('reference').onclick=()=>inspect('blinkup/info','led',r=>r.led_diagnostics.map(d=>`${d.pattern}: ${d.meaning}`).join('\n'));
el('listen').onclick=async()=>{
  el('listen').disabled=true;
  try {
    await inspect('evidence','observations',r=>[
      `Neighbour records: ${r.neighbours}. Listeners: ${r.listeners.join(', ')||'unavailable'}.`,
      ...r.candidates.map(c=>`${c.model}: ${c.confidence} · ${c.reason} (${c.sources.join(', ')})`),
      ...(r.candidates.length?[]:['No appliance evidence in this window. Devices may still be connected.'])
    ].join('\n'),{});
  } finally { el('listen').disabled=false; }
};
el('tls').onclick=()=>inspect('cloud','hosts',r=>Object.entries(r.checks).map(([k,v])=>`${k}: ${v}`).join('\n'),{});
el('check').onclick=()=>{
  el('advice').hidden=false;
  const device=latest?.devices[el('model').value];
  el('finding').textContent=(device?device.lan:'No current observations.')+'\n'+
    (el('linked').value==='Yes'?'Keep your existing pairing. Cached account data cannot confirm current delivery.':'Leave the appliance unchanged. Registration cannot be verified here.');
};
el('model').onchange=el('linked').onchange=()=>el('advice').hidden=true;
el('monitor').onsubmit=async event=>{
  event.preventDefault();
  const form=event.currentTarget;
  const button=form.querySelector('button');
  const result=form.querySelector('output');
  const model=el('model').value;
  if(!confirm(`Start read-only address monitoring for ${models[model][0]}?`)) return;
  button.disabled=true;
  try {
    await request('monitor',{model,address:el('address').value.trim()});
    result.textContent='Address saved. Appliance registration remains unknown.';
    await refresh();
  } catch(e) { result.textContent=e.message; }
  finally { el('address').value=''; button.disabled=false; }
};
function health() {
  el('listener').textContent='unknown';
  return inspect('health','health-result',r=>{
    if(!r.ok || r.service!=='smarter-reborn' || !r.build_id) return 'Backend identity or database unverified';
    el('listener').textContent=r.listener || 'not reported';
    return `Database query passed · Version ${r.version}\nBuild: ${r.build_id}`;
  });
}
function route() {
  const links=[...document.querySelectorAll('nav a')];
  const current=links.find(a=>a.hash===location.hash)||links[0];
  for (const link of links) {
    el(link.hash.slice(1)).hidden=link!==current;
    if (link===current) link.setAttribute('aria-current','page');
    else link.removeAttribute('aria-current');
  }
  el('title').textContent=current===links[0]?'My kitchen':current.textContent;
  document.title=el('title').textContent+' · Smarter Reborn';
  if (current.hash==='#health') health();
  if (location.hash) el('title').focus({preventScroll:true});
  window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
el('refresh').onclick=()=>{refresh();if(location.hash==='#health') health();};
route();
refresh();
setInterval(refresh,15000);
