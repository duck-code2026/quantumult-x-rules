const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const script = new vm.Script(fs.readFileSync("rewrite/xweb.js","utf8"));
const home = "https://x.com/i/api/graphql/abc-123/HomeTimeline?count=20";
function run(url, body) {
  let output, calls = 0;
  script.runInNewContext({$request:{url},$response:{body},$done:r=>{calls++;output=r.body;}},{timeout:1000});
  assert.equal(calls,1);
  return output === undefined ? body : output;
}
const normal = '{"entryId":"tweet-1","content":{"id":9823979515000995176,"text":"Sponsored","promotedMetadata":null}}';
const cursor = '{"entryId":"cursor-bottom","content":{"value":"x"}}';
const build = entries => '{"data":{"home":{"home_timeline_urt":{"instructions":[{"entries":['+entries.join(',')+']}]}}}}';
const sample = build([normal,'{"entryId":"promoted-tweet-42","content":{}}',
  '{"content":{"itemContent":{"promotedMetadata":{"id":"ad"}}}}',
  '{"content":{"content":{"promotedMetadata":{"id":"ad2"}}}}',cursor]);
for (const url of [home, home.replace('HomeTimeline','HomeLatestTimeline')])
  assert.equal(run(url,sample),build([normal,cursor]));
for (const url of [home.replace('x.com','api.x.com'),home.replace('HomeTimeline','TweetDetail'),home.replace('HomeTimeline','DMSendMessage')])
  assert.equal(run(url,sample),sample);
for (const body of ['{}',null,'<html>',build([normal,cursor]),'{"data":']) assert.equal(run(home,body),body);
console.log('X web tests passed');
