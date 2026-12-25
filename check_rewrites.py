"""Validate subscription boundaries. Pin each JS URL to its last tested Git revision."""
import fnmatch
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

def check(ok, error):
    if not ok:
        raise ValueError(error)

prefix = "https://cdn.jsdelivr.net/gh/duck-code2026/quantumult-x-rules@"
def pin(m):
    script = "rewrite/" + m[1]
    check(Path(script).is_file(),script)
    sha = subprocess.check_output(["git","log","-1","--format=%H","--",script],text=True).strip()
    check(re.fullmatch("[a-f0-9]{40}",sha),script)
    check(subprocess.check_output(["git","show",sha+":"+script]) == Path(script).read_bytes(), "Commit tested JS before regenerating snippets")
    return prefix + sha + "/" + script

cases = {
 "WeChat": (["mp.weixin.qq.com/mp/getappmsgad?x=1","mp.weixin.qq.com/mp/getappmsgext?x=1"],
            ["mp.weixin.qq.com/s/article","mp.weixin.qq.com/mp/getappmsgadvert","login.weixin.qq.com/mp/getappmsgad"]),
 "NetEaseMusic": (["interface.music.163.com/eapi/ad/get","interface3.music.163.com/weapi/ad","ipv4.music.163.com/api/ad/get","interface.music.163.com/eapi/v1/content/exposure/comment/banner"],
                  ["interface.music.163.com/eapi/search","interface.music.163.com/eapi/adjust","interface.music.163.com/eapi/song/enhance/player/url"]),
 "Douyin": (["api.amemv.com/api/ad/v16/splash/preload/","aweme.snssdk.com/aweme/v1/feed/?cursor=2","api3-normal-c.amemv.com/aweme/v2/feed/"],
            ["aweme.snssdk.com/aweme/v1/live/","api.amemv.com/aweme/v1/search/"]),
 "Goofish": (["acs.m.goofish.com/gw/mtop.taobao.idlecommerce.splash.ads/1.0/","g-acs.m.goofish.com/gw/mtop.taobao.idlemtopsearch.search/1.0/"],
             ["acs.m.goofish.com/gw/mtop.taobao.idle.order.create/1.0/","acs.m.goofish.com/gw/mtop.taobao.idlemtopsearch.search.discover/1.0/"]),
 "XWeb": (["x.com/i/api/graphql/a_1/HomeTimeline?features=1","www.x.com/i/api/graphql/a-1/HomeLatestTimeline"],
          ["api.x.com/i/api/graphql/a_1/HomeTimeline","x.com/i/api/graphql/a/DMInbox","x.com/login"])
}
for name,(yes,no) in cases.items():
    path = Path("rewrite",name+".snippet")
    body = re.sub(re.escape(prefix)+r"(?:main|[0-9a-f]{40})/rewrite/([a-z]+\.js)", pin, path.read_text())
    hosts, filters = [], []
    for row in body.splitlines():
        if row.startswith("hostname = "):
            hosts.extend(h.strip() for h in row.split("=",1)[1].split(","))
        elif row and not row.startswith("#"):
            pattern,action = row.split(" url ")
            filters.append(re.compile(pattern))
            if action.startswith("jsonjq-response-body "):
                jq = action.split("'")[1]
                for case in [{"advertisement_info":[1],"advertisement_num":1,"read_num":12,"comments":[1,2]},{"data":42}]:
                    actual = json.loads(subprocess.check_output(["jq",jq],input=json.dumps(case).encode()))
                    if "advertisement_info" in case:
                        case.update(advertisement_info=[],advertisement_num=0)
                    check(actual==case,"article metadata")
            elif action.startswith("script-response-body "):
                check(re.fullmatch(re.escape(prefix)+r"[0-9a-f]{40}/rewrite/(clean|xweb)\.js",action.split()[1]),name)
            else:
                check(action=="reject-dict",name)
    check(hosts and all('*' not in host for host in hosts),name)
    for item in yes+no:
        url = 'https://'+item
        host = urlsplit(url).hostname
        matches = sum(bool(f.search(url)) for f in filters)
        check(matches==int(item in yes),url)
        if matches:
            check(any(fnmatch.fnmatchcase(host,h) for h in hosts),host)
    if body != path.read_text():
        path.write_text(body)
    print(name,len(filters),"rules checked")
