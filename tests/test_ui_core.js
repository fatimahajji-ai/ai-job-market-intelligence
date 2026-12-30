'use strict';
const test=require('node:test'), assert=require('node:assert/strict');
const {filterJobs,frequency,safeLink,csvCell}=require('../app/static/ui-core.js');
const jobs=[
 {title:'Data Engineer',company:'Example',description:'Python and SQL',location:'Delft',country:'Netherlands',skills:['Python','SQL'],missing_skills:['SQL'],match_score:50,sponsor_signal:'Registry name match'},
 {title:'Analyst',company:'Other',description:'Excel and SQL',location:'Ghent',country:'Belgium',skills:['Excel','SQL'],missing_skills:['Excel','SQL'],match_score:0,sponsor_signal:'Not applicable'},
 {title:'Manager',company:'Third',description:'Communication',location:'Amsterdam',country:'Netherlands',skills:[],missing_skills:[],match_score:null,sponsor_signal:'Not checked'}
];
test('filters combine country, minimum skill coverage, sponsor and query',()=>{
 assert.equal(filterJobs(jobs,{country:'Netherlands',minScore:25,sponsor:'Registry name match',query:'python'}).length,1);
 assert.equal(filterJobs(jobs,{country:'Belgium',minScore:25}).length,0);
 assert.equal(filterJobs(jobs,{}).length,3);
});
test('demand and gap frequency use filtered results',()=>{
 assert.deepEqual(frequency(jobs,'skills'),[['SQL',2],['Excel',1],['Python',1]]);
 assert.deepEqual(frequency(filterJobs(jobs,{country:'Netherlands'}),'missing_skills'),[['SQL',1]]);
});
test('CSV escaping and formula-like input protection',()=>{
 assert.equal(csvCell('a,b'),'"a,b"');assert.equal(csvCell('x"y'),'"x""y"');assert.equal(csvCell('=2+2'),'"\'=2+2"');
});
test('only safe HTTP(S) links pass',()=>{
 assert.equal(safeLink('javascript:alert(1)'),null);assert.equal(safeLink('https://user:pass@example.com'),null);assert.equal(safeLink('https://example.com/job'),'https://example.com/job');
});
