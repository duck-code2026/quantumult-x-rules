// X web home only. Remove complete timeline entries with explicit promotion labels.
function cleanHome(body, url) {
  if (typeof body !== "string" || body.length > 5000000 ||
      !/^https:\/\/(?:www\.)?x\.com\/i\/api\/graphql\/[\w-]+\/Home(?:Latest)?Timeline(?:\?|$)/.test(url)) return;
  // Only change JSON arrays in place. Keep original IDs, cursor lexemes and nested posts.
  const tag = "__qx_preserve_number_";
  if (body.includes(tag) || /\\u005f/i.test(body)) return;
  const numbers = [];
  const json = body.replace(/"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g, value => {
    if (value.startsWith('"')) return value;
    return '"' + tag + (numbers.push(value)-1) + '"';
  });
  const doc = JSON.parse(json);
  const timeline = doc && doc.data && doc.data.home && doc.data.home.home_timeline_urt;
  if (!timeline || !Array.isArray(timeline.instructions)) return;
  let changed = false;
  for (const step of timeline.instructions) {
    if (!step || !Array.isArray(step.entries)) continue;
    const remaining = step.entries.filter(entry => {
      if (!entry || !entry.content || /^cursor-/.test(entry.entryId || '')) return true;
      const c = entry.content;
      const ad = /^promoted-tweet-/.test(entry.entryId || '') ||
        [c, c.itemContent, c.content].some(x => x &&
          (x.promotedMetadata || x.promoted_metadata));
      return !ad;
    });
    if (remaining.length !== step.entries.length) {
      changed = true;
      step.entries = remaining;
    }
  }
  if (changed) return JSON.stringify(doc).replace(/"__qx_preserve_number_(\d+)"/g,(_,i)=>numbers[Number(i)]);
}
let result;
try { result = cleanHome($response.body, $request.url); } catch (_) {}
$done(result === undefined ? {} : {body:result});
