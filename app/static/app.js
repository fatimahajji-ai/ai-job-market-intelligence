'use strict';
const $ = id => document.getElementById(id);
const {filterJobs,frequency,safeLink,csvCell}=window.JobUI;
const state = {
  allSkills: [], profile: new Set(['Python','SQL','Machine Learning','scikit-learn','TensorFlow','Git']),
  demoJobs: '', demoSponsors: '', jobsCsv: '', sponsorsCsv: null, mode: 'demo', sponsorMode: 'none',
  analyzedMode: 'demo', analyzedSponsorMode: 'none', results: null, filtered: [], limit: 25,
};
function node(tag, className='', text='') {
  const el=document.createElement(tag); if(className) el.className=className; if(text) el.textContent=text; return el;
}
function showMessage(text='', error=false) {
  $('message').textContent=text; $('message').hidden=!text; $('message').classList.toggle('error',error);
}
function pending() {showMessage('Configuration changed. Select Analyze vacancies to refresh the dashboard.');}
function populateSkills(){
  const select=$('skill-search'); select.replaceChildren(new Option('Add a skill...', ''));
  state.allSkills.filter(s=>!state.profile.has(s)).forEach(s=>select.add(new Option(s,s)));
  $('profile-skills').replaceChildren();
  [...state.profile].sort((a,b)=>a.localeCompare(b)).forEach(skill=>{
    const chip=node('button','chip',skill+' '); chip.type='button'; chip.setAttribute('aria-label','Remove '+skill);
    chip.append(node('span','chip-remove','×'));
    chip.addEventListener('click',()=>{state.profile.delete(skill);populateSkills();pending();});
    $('profile-skills').append(chip);
  });
  if(!state.profile.size) $('profile-skills').append(node('span','muted','No skills selected'));
}
function resetFilters(shouldRender=true){
  ['query','country','sponsor-filter'].forEach(id=>$(id).value=''); $('min-score').value='0'; state.limit=25;
  if(shouldRender) render();
}
function setSponsor(text,mode,label){
  state.sponsorsCsv=text; state.sponsorMode=mode; $('sponsor-filename').textContent=label;
}
function loadDemo(){
  state.jobsCsv=state.demoJobs; state.mode='demo'; $('jobs-filename').textContent='16 fictional sample vacancies';
  $('jobs-file').value=''; $('sponsor-file').value=''; $('demo-sponsors').disabled=false;
  setSponsor(null,'none','No reference loaded'); resetFilters(false);
}
async function readFile(file){
  if(!file) return null;
  if(file.size>2_000_000) throw Error('This file exceeds the 2 MB MVP limit.');
  return await file.text();
}
async function analyze(){
  if(!state.jobsCsv){showMessage('Choose a vacancy CSV or load the synthetic demo first.',true);return;}
  const button=$('analyze'); button.disabled=true; button.textContent='Analyzing…';
  try{
    const res=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({jobs_csv:state.jobsCsv,profile_skills:[...state.profile],sponsors_csv:state.sponsorsCsv})});
    const result=await res.json();
    if(!res.ok) throw Error(typeof result.detail==='string'?result.detail:'Invalid CSV or profile input.');
    state.results=result; state.analyzedMode=state.mode; state.analyzedSponsorMode=state.sponsorMode;
    resetFilters(false);
    const countries=[...new Set(result.jobs.map(x=>x.country))].sort(); $('country').replaceChildren(new Option('All countries',''));countries.forEach(c=>$('country').add(new Option(c,c)));
    const mode=$('data-mode');mode.replaceChildren(node('span','mode-dot'),document.createTextNode(state.analyzedMode==='demo'?'Synthetic demo':'Imported data'));
    mode.firstElementChild.style.background=state.analyzedMode==='demo'?'#b17b31':'#21816e';
    const q=result.quality;
    const warnings=[]; if(q.invalid_rows) warnings.push(`${q.invalid_rows} invalid row(s) skipped`); if(q.duplicates_removed) warnings.push(`${q.duplicates_removed} duplicate(s) removed`); if(q.invalid_dates) warnings.push(`${q.invalid_dates} invalid date(s) cleared`);
    showMessage(warnings.length?'Import complete · '+warnings.join(' · '):'');
    $('quality').textContent=`Data quality: ${q.valid_jobs} valid / ${q.input_rows} input · ${q.invalid_rows} invalid · ${q.duplicates_removed} duplicates`;
    render();
  }catch(e){showMessage(e.message,true);}finally{button.disabled=false; button.replaceChildren(document.createTextNode('Analyze vacancies '),node('span','','→'));}
}
function applyFilters(){
  if(!state.results)return [];
  return filterJobs(state.results.jobs,{query:$('query').value,country:$('country').value,minScore:$('min-score').value,sponsor:$('sponsor-filter').value});
}
function renderBars(el, data, gap=false){
  el.replaceChildren();if(!data.length){el.append(node('div','empty','No skill mentions to display.'));return;}
  const max=data[0][1]; data.forEach(([skill,count])=>{
    const row=node('div','bar-row');const name=node('span','bar-label',skill);name.title=skill;
    const track=node('div','bar-track');const fill=node('div',gap?'bar-fill gap-fill':'bar-fill');fill.style.width=`${100*count/max}%`;track.append(fill);
    row.append(name,track,node('span','bar-count',String(count)));row.setAttribute('aria-label',`${skill}: ${count} vacancy mentions`);el.append(row);
  });
}
function makeRow(job){
  const tr=node('tr'); const td1=node('td'); const title=node('span','job-title'); const href=safeLink(job.url);
  if(href){const a=node('a','',job.title);a.href=href;a.target='_blank';a.rel='noopener noreferrer';title.append(a);}else title.textContent=job.title;
  td1.append(title,node('span','job-meta',`${job.company} · ${job.location||job.country}`),node('span','job-meta',job.posted_date||'Date unspecified'));
  const det=node('details','job-detail');const summary=node('summary','', 'View description');det.append(summary,node('p','',job.description));td1.append(det);
  const td2=node('td'); if(job.match_score===null){td2.append(node('span','score-note','No recognized skills'));}else{
    td2.append(node('span','score-number',`${job.match_score}%`));const bar=node('div','score-track');const fill=node('div','score-fill');fill.style.width=`${job.match_score}%`;bar.append(fill);td2.append(bar,node('span','score-note',`${job.matched_skills.length} of ${job.skills.length} skills`));}
  const td3=node('td'); const chips=node('div','skill-pills');
  job.matched_skills.forEach(s=>chips.append(node('span','mini-chip',s))); if(!job.matched_skills.length)chips.append(node('span','score-note','No matches'));
  td3.append(chips);if(job.missing_skills.length)td3.append(node('div','gap-label','Explore: '+job.missing_skills.join(', ')));
  const td4=node('td'), cls=job.sponsor_signal==='Registry name match'?'signal hit':job.sponsor_signal==='No exact match'?'signal miss':'signal';td4.append(node('span',cls,job.sponsor_signal));
  if(state.analyzedSponsorMode==='demo'&&job.country==='Netherlands')td4.append(node('span','job-meta','Fictional registry'));
  tr.append(td1,td2,td3,td4);return tr;
}
function render(){
  if(!state.results)return;const jobs=state.filtered=applyFilters();
  $('metric-count').textContent=jobs.length.toLocaleString();$('metric-count-note').textContent=`Of ${state.results.jobs.length} analyzed vacancies`;
  $('metric-employers').textContent=new Set(jobs.map(x=>x.company.trim().toLowerCase())).size.toLocaleString();
  const scores=jobs.filter(j=>j.match_score!==null).map(j=>j.match_score);$('metric-score').textContent=scores.length?Math.round(scores.reduce((a,b)=>a+b,0)/scores.length)+'%':'—';
  const loaded=state.results.sponsor_reference_loaded;$('metric-sponsor').textContent=loaded?jobs.filter(j=>j.sponsor_signal==='Registry name match').length.toLocaleString():'—';
  $('metric-sponsor-note').textContent=!loaded?'No reference loaded':state.analyzedSponsorMode==='demo'?'Fictional demonstration registry':'Exact names, not visa guarantees';
  renderBars($('skill-chart'),frequency(jobs,'skills'));renderBars($('gap-chart'),frequency(jobs,'missing_skills'),true);
  $('results').replaceChildren(...jobs.slice(0,state.limit).map(makeRow));$('empty').hidden=jobs.length!==0;
  $('pagination').hidden=jobs.length<=state.limit;$('result-count').textContent=`Showing ${Math.min(jobs.length,state.limit)} of ${jobs.length} filtered vacancies · highest skill coverage first`;
  $('download').disabled=!jobs.length;
}
function exportCSV(){
  const cols=['title','company','country','location','posted_date','url','source','match_score','skills','matched_skills','missing_skills','sponsor_signal'];
  const csv=[cols.join(','),...state.filtered.map(j=>cols.map(c=>csvCell(Array.isArray(j[c])?j[c].join('; '):j[c])).join(','))].join('\r\n');
  const blob=new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='job-market-analysis.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function init(){
  try{
    const [demoRes,skillRes]=await Promise.all([fetch('/api/demo'),fetch('/api/skills')]);if(!demoRes.ok||!skillRes.ok)throw Error('Could not initialize the application.');
    const demo=await demoRes.json(), skills=await skillRes.json();state.demoJobs=demo.jobs_csv;state.demoSponsors=demo.sponsors_csv;state.allSkills=skills.skills;
    loadDemo();populateSkills();await analyze();
  }catch(e){showMessage(e.message,true);}
}
$('skill-search').addEventListener('change',e=>{if(e.target.value){state.profile.add(e.target.value);populateSkills();pending();}});
$('clear-skills').addEventListener('click',()=>{state.profile.clear();populateSkills();pending();});
$('load-demo').addEventListener('click',()=>{loadDemo();analyze();});
$('jobs-file').addEventListener('change',async e=>{try{const file=e.target.files[0];if(!file)return;const text=await readFile(file);state.jobsCsv=text;state.mode='import';$('jobs-filename').textContent=file.name;$('demo-sponsors').disabled=true;if(state.sponsorMode==='demo')setSponsor(null,'none','No reference loaded');pending();}catch(e){showMessage(e.message,true);}});
$('sponsor-file').addEventListener('change',async e=>{try{const file=e.target.files[0];if(!file)return;setSponsor(await readFile(file),'import',file.name);pending();}catch(e){showMessage(e.message,true);}});
$('demo-sponsors').addEventListener('click',()=>{if(state.mode==='demo'){setSponsor(state.demoSponsors,'demo','Fictional demonstration names');$('sponsor-file').value='';pending();}});
$('clear-sponsors').addEventListener('click',()=>{setSponsor(null,'none','No reference loaded');$('sponsor-file').value='';pending();});
$('analyze').addEventListener('click',analyze);
['query','country','min-score','sponsor-filter'].forEach(id=>$(id).addEventListener(id==='query'?'input':'change',()=>{state.limit=25;render();}));
$('reset-filters').addEventListener('click',()=>resetFilters());$('show-more').addEventListener('click',()=>{state.limit+=25;render();});$('download').addEventListener('click',exportCSV);
init();
