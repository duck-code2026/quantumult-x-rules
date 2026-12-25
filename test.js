const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const script = new vm.Script(fs.readFileSync('rewrite/clean.js','utf8'));
const dy = 'https://api3-normal-c.amemv.com/aweme/v1/feed/?page=2';
const xy = 'https://g-acs.m.goofish.com/gw/mtop.taobao.idlemtopsearch.search/1.0/?q=1';
function run(url,body) {
  let result, calls=0;
  script.runInNewContext({$request:{url},$response:{body},$done:x=>{calls++;result=x.body;}},{timeout:1000});
  assert.equal(calls,1);
  return result === undefined ? body : result;
}
const raw = '{"id":9823979515000995176,"price":1.234500,"text":"test 12345","is_ads":0}';
const live = '{"is_live":true,"live_room":1234}';
const base = '{"cursor":100,"aweme_list":['+raw+','+live+'],"has_more":1}';
assert.equal(run(dy,base.replace('[','[{"is_ads":1},{"is_ads":true},')),base);
const products = '{"data":{"resultList":['+raw+'],"page":3,"orders":[{"isAd":1}]}}';
assert.equal(run(xy,products.replace('[','[{"data":{"isAd":true}},{"isAd":"1"},')),products);
for(const url of [dy,xy]) for(const body of [base,products,'{"data":',null,'<html>', '{}','{"items":[{"isAd":1}]}','{"aweme_list":[{"is_ads":false}]}','{"aweme_list":[{"is_ads":0}]}'])
  assert.equal(run(url,body),body);
for (const url of [dy.replace('feed','live'),xy.replace('idlemtopsearch.search','idle.order.detail'),xy.replace('goofish','example')]) {
  const body = '{"aweme_list":[{"is_ads":1}],"data":{"items":[{"isAd":true}]}}';
  assert.equal(run(url,body),body);
}
console.log('Feed tests passed');
