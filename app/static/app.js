(function(){
var $=function(i){return document.getElementById(i)},S={lv:'medium',m:'minhash',seed:1,th:null},cfg,rid=0;
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function pairs(a,cls,empty){return a.length?a.map(function(p){return '<div class="pair '+cls+'"><p>'+esc(p.a)+'</p><p>'+esc(p.b)+'</p>'+(p.score?'<em>'+p.score.toFixed(2)+'</em>':'')+'</div>'}).join(''):'<p class="empty">'+empty+'</p>'}
function chips(id,obj,key,names){$(id).innerHTML=Object.keys(obj).map(function(k){return '<button type="button" class="chip'+(S[key]===k?' on':'')+'" data-k="'+k+'">'+esc(names?names[k]:k)+'</button>'}).join('');
 $(id).querySelectorAll('.chip').forEach(function(b){b.onclick=function(){S[key]=b.dataset.k;if(key==='m'){S.th=null;setTh(cfg.thresholds[S.m])}chips(id,obj,key,names);load()}})}
function setTh(v){$('th').value=Math.max(0.2,Math.min(0.95,v));$('tv').textContent=parseFloat($('th').value).toFixed(2)}
function render(r){var s=r.score;
 $('stats').innerHTML=[['precision',s.precision.toFixed(2)],['recall',s.recall.toFixed(2)],['F1',s.f1.toFixed(2)],['pairs compared',Math.round(r.comparisons/r.all_pairs*100)+'%']].map(function(x){return '<div class="stat"><b>'+x[1]+'</b><span>'+x[0].toUpperCase()+'</span></div>'}).join('');
 $('found').innerHTML='<p class="muted">'+s.tp+' of '+r.true_pairs+' planted duplicate pairs found (score shown at right). First 6:</p>'+pairs(r.found,'g','None found.');
 $('fp').innerHTML='<p class="muted">'+s.fp+' pairs flagged that are different products. First 6:</p>'+pairs(r.false_pairs,'r','No mistaken pairs.');
 $('miss').innerHTML='<p class="muted">'+s.fn+' planted pairs not flagged. First 6:</p>'+pairs(r.missed,'m','Nothing missed.')}
function load(){var my=++rid,q='/api/run?level='+S.lv+'&method='+S.m+'&seed='+S.seed+(S.th!==null?'&threshold='+S.th:'');
 fetch(q).then(function(r){return r.json()}).then(function(r){if(my===rid&&!r.detail)render(r)}).catch(function(){$('stats').innerHTML='<p class="err">Could not load. The free server may be waking up.</p>'})}
function bench(){fetch('/api/benchmark').then(function(r){return r.json()}).then(function(b){
 var h='<p class="muted">Seeds '+b.seeds[0]+' to '+b.seeds[1]+', about 160 records each, default thresholds.</p><div class="tblw"><table><tr><th>Noise</th><th>Method</th><th class="n">P</th><th class="n">R</th><th class="n">F1</th><th class="n">Pairs compared</th></tr>';
 Object.keys(b.by_level).forEach(function(lv){Object.keys(b.by_level[lv]).forEach(function(m){var x=b.by_level[lv][m];h+='<tr><td>'+lv+'</td><td>'+esc(cfg.methods[m].split(' (')[0])+'</td><td class="n">'+x.precision.toFixed(2)+'</td><td class="n">'+x.recall.toFixed(2)+'</td><td class="n">'+x.f1.toFixed(2)+'</td><td class="n">'+(x.comparison_share*100).toFixed(1)+'%</td></tr>'})});
 $('bench').innerHTML=h+'</table></div>'}).catch(function(){$('bench').innerHTML='<p class="err">Benchmark unavailable.</p>'})}
$('th').oninput=function(){$('tv').textContent=parseFloat(this.value).toFixed(2)};
$('th').onchange=function(){S.th=parseFloat(this.value);load()};
$('rs').onclick=function(){S.th=null;setTh(cfg.thresholds[S.m]);load()};
$('ns').onclick=function(){S.seed=S.seed%9999+1;$('sd').textContent=S.seed;load()};
$('pe').onclick=function(){$('pt').value='Blue ceramic mug 350 ml matte finish\nblue ceramic mug 350 ml matte\nSteel water bottle 750 ml insulated\nsteel water bottle 750 ml insulated sale\nWooden desk lamp dimmable led\nYoga mat purple 6 mm non slip'};
$('pg').onclick=function(){$('po').innerHTML='<p class="muted">Comparing...</p>';
 fetch('/api/paste',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({text:$('pt').value,method:S.m,threshold:parseFloat($('th').value)})}).then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(o){
  if(!o.ok){$('po').innerHTML='<p class="err">'+esc(o.j.detail||'Could not compare.')+'</p>';return}
  $('po').innerHTML='<p class="muted">'+o.j.total_pairs+' pair(s) at or above the threshold'+(o.j.total_pairs>o.j.pairs.length?' (top '+o.j.pairs.length+' shown)':'')+'.</p>'+pairs(o.j.pairs,'g','No pairs reach the threshold. Try lowering it.')}).catch(function(){$('po').innerHTML='<p class="err">Could not reach the server.</p>'})};
fetch('/api/config').then(function(r){return r.json()}).then(function(c){cfg=c;setTh(c.thresholds[S.m]);chips('levels',{easy:1,medium:1,hard:1},'lv');chips('methods',c.methods,'m',c.methods);load();bench()}).catch(function(){$('stats').innerHTML='<p class="err">The free server is waking up. Reload in a minute.</p>'});
})();
