/* Browser-independent helpers, shared with Node unit tests. */
(function(root){
  'use strict';
  function filterJobs(jobs, options={}){
    const query=(options.query||'').trim().toLowerCase(), country=options.country||'', min=Number(options.minScore)||0, sponsor=options.sponsor||'';
    return jobs.filter(j=>{
      const searchable=[j.title,j.company,j.description,j.location,...j.skills].join(' ').toLowerCase();
      return (!query||searchable.includes(query))&&(!country||j.country===country)&&(!min||(j.match_score!==null&&j.match_score>=min))&&(!sponsor||j.sponsor_signal===sponsor);
    });
  }
  function frequency(jobs,field){
    const counts=new Map(); jobs.forEach(j=>j[field].forEach(skill=>counts.set(skill,(counts.get(skill)||0)+1)));
    return [...counts.entries()].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).slice(0,7);
  }
  function safeLink(url){try{const u=new URL(url);return (u.protocol==='https:'||u.protocol==='http:')&&!u.username&&!u.password?u.href:null;}catch{return null;}}
  function csvCell(value){let text=String(value??'');if(/^\s*[=+\-@]/.test(text))text="'"+text;return '"'+text.replaceAll('"','""')+'"';}
  const api={filterJobs,frequency,safeLink,csvCell};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.JobUI=api;
})(typeof window!=='undefined'?window:globalThis);
