// Quantumult X. Only process recognized JSON feeds. Preserve numeric lexemes.
function clean(body, url) {
  if (typeof body !== 'string' || body.length > 5000000) return;
  const dy = /^https?:\/\/(?:api3-(?:core|normal)-c\.amemv\.com|api\.amemv\.com|aweme\.snssdk\.com)\/aweme\/v[12]\/feed\/?(?:\?|$)/i.test(url);
  const xy = /^https?:\/\/(?:g-)?acs\.m\.goofish\.com\/gw\/mtop\.taobao\.(?:idlehome\.home\.nextfresh|idlemtopsearch\.search|idle\.local\.home|idle\.item\.recommend\.list)\//i.test(url);
  if (!dy && !xy) return;
  const marker = '__qx_raw_number_';
  if (body.includes(marker) || body.includes('\\u005f') || body.includes('\\u005F')) return;
  const numbers = [];
  const safe = body.replace(/"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g, token => {
    if (token[0] === '"') return token;
    return '"' + marker + (numbers.push(token)-1) + '"';
  });
  const doc = JSON.parse(safe);
  if (!doc || typeof doc !== 'object') return;
  const truth = value => value === true || value === '1' || value === 'true' ||
    (typeof value === 'string' && value.startsWith(marker) && numbers[Number(value.slice(marker.length))] === '1');
  const marked = x => x && typeof x === 'object' &&
    (truth(x.isAd) || truth(x.isAds) || truth(x.is_ad) || truth(x.is_ads) || truth(x.isAdvertisement));
  let removed = 0;
  function strip(parent,key,predicate) {
    if (!parent || !Array.isArray(parent[key])) return;
    const result = parent[key].filter(x => !predicate(x));
    removed += parent[key].length - result.length;
    parent[key] = result;
  }
  if (dy) {
    strip(doc,'aweme_list', x => x && truth(x.is_ads));
  } else {
    for (const key of ['cardList','items','resultList','sections','feeds','list']) {
      strip(doc.data,key,x => x && (marked(x) || marked(x.data) || marked(x.cardData) ||
        (x.data && (marked(x.data.item) || marked(x.data.main) || marked(x.data.itemData)))));
    }
  }
  if (removed) {
    return JSON.stringify(doc).replace(/"__qx_raw_number_(\d+)"/g, (_,i) => numbers[Number(i)]);
  }
}
let output;
try { output = clean($response.body, $request.url); } catch (_) {}
$done(output === undefined ? {} : {body:output});
