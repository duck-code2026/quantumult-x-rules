"""Build Quantumult X filters using only public data. Requires Python 3.11+."""
import argparse
import concurrent.futures
import datetime
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "rules"
RAW = "https://raw.githubusercontent.com/"
GEO = RAW + "MetaCubeX/meta-rules-dat/meta/geo/"
BM = RAW + "blackmatrix7/ios_rule_script/master/rule/QuantumultX/"
OLD = RAW + "w37fhy/QuantumultX/master/Rules/"
SOURCES = {f"geo-{name}": GEO + f"geosite/classical/{name}.list" for name in
           "category-cryptocurrency bybit binance okx openai anthropic google telegram steam category-ads-all gfw apple-cn apple-intelligence apple-tvplus".split()}
SOURCES.update({name: BM + f"{name}/{name}.list" for name in
                "WeChat Netflix Global GlobalMedia China ChinaIPs".split()})
SOURCES.update({
    "AWA": RAW+"TG-Twilight/AWAvenue-Ads-Rule/main/Filters/AWAvenue-Ads-Rule-QuantumultX-Only.Ads.list",
    "anti": RAW+"privacy-protection-tools/anti-AD/master/anti-ad-surge.txt",
    "Unbreak": OLD+"Unbreak.list", "wAdv": OLD+"Advertising.list",
    "NobyDa": RAW+"NobyDa/Script/master/QuantumultX/AdRule.list",
    "Tracking": OLD+"Tracking.list",
    "byguide": "https://bybit-exchange.github.io/docs/v5/guide",
    "byws": "https://bybit-exchange.github.io/docs/v5/ws/connect",
    "binanceguide": RAW+"binance/binance-spot-api-docs/master/rest-api.md",
    "tgip": "https://core.telegram.org/resources/cidr.txt",
    "telegram-ip": GEO+"geoip/telegram.list",
})
# Order matters. Set force-policy on every subscription.
GROUPS = {
    "Allow": ("Unbreak",),
    "Ads": ("AWA","NobyDa","wAdv","Tracking","geo-category-ads-all"),
    "ApplePrivacy": (),
    "AppleAI": ("geo-apple-intelligence",),
    "AppleMedia": ("geo-apple-tvplus",),
    "Apple": ("geo-apple-cn",),
    "WeChat": ("WeChat",),
    "Crypto": ("geo-category-cryptocurrency","geo-bybit","geo-binance","geo-okx","byguide","byws","binanceguide"),
    "AI": ("geo-openai","geo-anthropic"),
    "Telegram": ("geo-telegram","telegram-ip","tgip"),
    "Steam": ("geo-steam",),
    "Google": ("geo-google",),
    "Netflix": ("Netflix",),
    "Global": ("GlobalMedia","Global"),
    "Extra": ("geo-gfw",),
    "China": ("China","ChinaIPs"),
}
MINIMUM = dict(Allow=20, Ads=4000, ApplePrivacy=5, AppleAI=4, AppleMedia=5,
               Apple=35, WeChat=20, Crypto=220, AI=30, Telegram=22, Steam=35,
               Google=500, Netflix=500, Global=24000, Extra=0, China=14500)
TYPES = "HOST HOST-SUFFIX HOST-WILDCARD HOST-KEYWORD USER-AGENT IP-CIDR IP6-CIDR IP-ASN".split()
NO_BLOCK = {"token.safebrowsing.apple","safebrowsing.googleapis.com",
            "safebrowsing.googleapis-cn.com","safebrowsing.urlsec.qq.com"}
def check(ok, error):
    if not ok:
        raise ValueError(error)

def download(key):
    if args.cache:
        return (args.cache / key).read_text()
    for attempt in range(4):
        try:
            with urlopen(SOURCES[key],timeout=25) as r:
                check(r.status == 200 and r.url.startswith("https://"),key)
                data = r.read(8_000_001)
                check(len(data) <= 8_000_000,key)
                return data.decode("utf-8-sig")
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2**attempt)

def checked(k,v):
    k = k.upper().replace("DOMAIN","HOST").replace("IP-CIDR6","IP6-CIDR")
    check(k in TYPES and re.fullmatch(r'[^\s,#;=]+(?:/\d+)?',v), f"Invalid {k} field")
    if k in ("HOST","HOST-SUFFIX"):
        v = v.lower()
        check(re.fullmatch(r'[a-z0-9_-]+(?:\.[a-z0-9_-]+)*',v) and v not in
              "com org net edu gov io app co ai dev me xyz cloud info".split(), f"Invalid domain {v}")
    elif k in ("IP-CIDR","IP6-CIDR"):
        net = ipaddress.ip_network(v, strict=False)
        check(net.version == (4 if k=="IP-CIDR" else 6) and net.prefixlen>=6,v)
        v = str(net)
    elif k == "IP-ASN":
        check(v.isdigit(),k)
    elif k == "HOST-WILDCARD":
        check(re.fullmatch(r'[a-zA-Z0-9_.*?-]+',v) and len(v.strip(".*?"))>3,k)
    elif k == "HOST-KEYWORD":
        check(len(v)>=3 and "*" not in v and "?" not in v,k)
    return k,v

def extract(key,data):
    if key in ("byguide","byws","binanceguide"):
        hosts = set(re.findall(r'\b(?:api[0-9]*|api-gcp|api-testnet|stream|stream-testnet)\.[a-z0-9-]+\.[a-z]{2,15}\b',data.lower()))
        required = {"byguide":"api.bytick.com","byws":"stream.bybit.com","binanceguide":"api.binance.com"}[key]
        check(required in hosts,key+" missing primary endpoint")
        for host in sorted(hosts):
            root = host.split(".",1)[1]
            if root in {"bytick.com","bybitgeorgia.ge","manepa.jp","spark-fintech.com","binance.com","binance.vision"} or root.startswith("bybit."):
                yield checked("HOST",host)
            else:
                print(f"::warning::Review new endpoint in {key} ({host})")
        return
    for line in data.splitlines():
        line = line.strip()
        if not line or line.startswith(("#",";","//")):
            continue
        if key in ("tgip","telegram-ip"):
            yield checked("IP6-CIDR" if ":" in line else "IP-CIDR",line)
            continue
        if line.startswith("DOMAIN-REGEX,"):
            continue
        cols = [v.strip() for v in line.split(",")]
        check(len(cols) in (2,3), "Unexpected format in "+key)
        yield checked(*cols[:2])

def redundant(rule,seen):
    k,v = rule
    if rule in seen:
        return True
    if k not in ("HOST","HOST-SUFFIX"):
        return False
    labels = v.split(".")
    return any(("HOST-SUFFIX",".".join(labels[i:])) in seen for i in range(len(labels)))

def supplemental():
    result = {g:[] for g in GROUPS}
    for line in (ROOT/"supplement.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            group,k,v = line.split()
            result[group].append(checked(k,v))
    return result

def build():
    statusfile = ROOT/"sources.json"
    old = json.loads(statusfile.read_text()) if statusfile.exists() else {}
    today = datetime.date.today()
    status,inputs = {},{}
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        for key,data in zip(SOURCES,pool.map(download,SOURCES)):
            rules = sorted(set(extract(key,data)))
            check(len(rules)>=3 and len(rules)>=old.get(key,{}).get("count",0)*0.8, f"Input shrink: {key}")
            sha = hashlib.sha256(json.dumps(rules).encode()).hexdigest()
            changed = today.isoformat()
            if old.get(key,{}).get("sha256")==sha:
                changed = old[key]["observed_since"]
            if (today-datetime.date.fromisoformat(changed)).days>=90:
                print("::warning::No rule changes observed for 90+ days: "+key)
            status[key] = dict(url=SOURCES[key],count=len(rules),sha256=sha,observed_since=changed)
            inputs[key] = rules
    # Legacy lists contribute only independently corroborated rules.
    recent = set(inputs["anti"] + inputs["AWA"] + inputs["geo-category-ads-all"])
    for key in ("NobyDa","wAdv"):
        inputs[key] = [rule for rule in inputs[key] if redundant(rule,recent)]
    # The general Apple list includes many unrelated brand lookalikes.
    # Use domestic distribution hosts and named service suffixes instead.
    inputs["geo-apple-intelligence"] = [
        row for row in inputs["geo-apple-intelligence"]
        if not row[1].endswith(".ls.apple.com")
    ]
    extra = supplemental()
    seen,generated = set(),{}
    for group,keys in GROUPS.items():
        candidates = extra[group]+[r for key in keys for r in inputs[key]]
        filtered = set()
        for r in candidates:
            if group=="Ads" and r in extra["ApplePrivacy"]:
                continue
            if group=="Ads" and (r[1] in NO_BLOCK or r[1] in {
                "wxs.qq.com","wximg.wxs.qq.com","wxa.wxs.qq.com","wxsmw.wxs.qq.com",
                "p3-tt.byteimg.com","weixin.qq.com","qq.com","tenpay.com"}):
                continue
            if not redundant(r,seen):
                filtered.add(r)
        # Same policy, so exact hosts and narrower suffixes need only one rule.
        suffixes = {v for k,v in filtered if k=="HOST-SUFFIX"}
        def subsumed(rule):
            k,v = rule
            if k not in ("HOST","HOST-SUFFIX"):
                return False
            labels = v.split(".")
            return any(".".join(labels[i:]) in suffixes for i in range(int(k=="HOST-SUFFIX"),len(labels)))
        filtered = {r for r in filtered if not subsumed(r)}
        if group=="Telegram":
            ips = [ipaddress.ip_network(v) for k,v in filtered if k in ("IP-CIDR","IP6-CIDR")]
            filtered = {(k,v) for k,v in filtered if k not in ("IP-CIDR","IP6-CIDR")}
            for ver in (4,6):
                filtered.update(("IP-CIDR" if ver==4 else "IP6-CIDR",str(n)) for n in
                                ipaddress.collapse_addresses(n for n in ips if n.version==ver))
        order = sorted(filtered,key=lambda r:(TYPES.index(r[0]),r[1]))
        seen.update(order)
        previous = OUT/(group+".list")
        floor = MINIMUM[group]
        if previous.exists() and group!="Extra":
            floor = max(floor,(len(previous.read_text().splitlines())-2)*0.8)
        check(len(order)>=floor, "Output shrink: "+group)
        print(f"{group:10} {len(candidates):6} -> {len(order):6}")
        generated[group]=order
    for key in ("byguide","byws","binanceguide","geo-bybit","geo-binance","geo-okx"):
        for rule in inputs[key]:
            if rule[1].endswith(".appsflyersdk.com"):
                continue  # Shared attribution SDK remains subject to ad filtering.
            check(redundant(rule,set(generated["Crypto"])), "Missing exchange rule: "+rule[1])
    test(generated)
    OUT.mkdir(exist_ok=True)
    for group,rules in generated.items():
        policy = {"Allow":"direct","WeChat":"direct","Ads":"reject","China":"direct",
                  "Apple":"direct","ApplePrivacy":"reject"}.get(group,"proxy")
        license_id = "GPL-2.0" if group in ("WeChat","Netflix","China","Global") else "GPL-3.0"
        header = f"# {group} | {license_id} | sources.json | generated by build.py\n"
        (OUT/(group+".list")).write_text(header+"".join(f"{k},{v},{policy}\n" for k,v in rules))
    statusfile.write_text(json.dumps(status,indent=2,sort_keys=True)+"\n")

def test(groups):
    seen = set()
    for group,rules in groups.items():
        check(not seen.intersection(rules),group+" duplicate")
        seen.update(rules)
    def first(domain):
        for name,rules in groups.items():
            if redundant(("HOST",domain),sets[name]):
                return name
    sets = {g:set(rs) for g,rs in groups.items()}
    for line in (ROOT/"checks.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        group,*domains = line.split()
        for domain in domains:
            check(first(domain)==group,f"{domain} resolves to {first(domain)} instead of {group}")
    for host in NO_BLOCK|{"p3-tt.byteimg.com","mp.weixin.qq.com","wx.tenpay.com","login.weixin.qq.com","res.wx.qq.com","weixin.qq.com","wxa.wxs.qq.com","acs.m.goofish.com","g-acs.m.goofish.com","api.amemv.com","aweme.snssdk.com","interface.music.163.com","api3-normal-c.amemv.com","api3-core-c.amemv.com"}:
        check(first(host)!="Ads",host)
    check(first("notbybit.example")!="Crypto","keyword leak")
    check(first("steam-example.invalid")!="Steam","keyword leak")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path)
    args=parser.parse_args()
    build()
