#!/usr/bin/env python3
"""清洗 Clash 节点名：只保留「国旗 国家/地区名」，同国多节点加序号防重名。

用法:
  clean_nodes.py --source "=https://.../cn.yaml" --source "HK=https://.../clash-HK.yaml" \
      --out cleaned.yaml
source 格式: [强制国家代码=]URL或本地文件路径。无代码时从原节点名识别国家。
"""
import argparse, base64, json, re, sys, urllib.parse, urllib.request
from collections import Counter, OrderedDict
import yaml

# ISO 代码 -> 中文名
ZH = {
 "HK":"香港","MO":"澳门","TW":"台湾","CN":"中国","JP":"日本","KR":"韩国","SG":"新加坡",
 "US":"美国","GB":"英国","UK":"英国","DE":"德国","FR":"法国","NL":"荷兰","IT":"意大利",
 "ES":"西班牙","PT":"葡萄牙","CH":"瑞士","AT":"奥地利","BE":"比利时","SE":"瑞典",
 "NO":"挪威","DK":"丹麦","FI":"芬兰","IS":"冰岛","IE":"爱尔兰","PL":"波兰","CZ":"捷克",
 "SK":"斯洛伐克","HU":"匈牙利","RO":"罗马尼亚","BG":"保加利亚","GR":"希腊","HR":"克罗地亚",
 "RS":"塞尔维亚","SI":"斯洛文尼亚","EE":"爱沙尼亚","LV":"拉脱维亚","LT":"立陶宛",
 "UA":"乌克兰","RU":"俄罗斯","BY":"白俄罗斯","MD":"摩尔多瓦","AL":"阿尔巴尼亚",
 "LU":"卢森堡","MT":"马耳他","CY":"塞浦路斯","TR":"土耳其","CA":"加拿大","MX":"墨西哥",
 "BR":"巴西","AR":"阿根廷","CL":"智利","CO":"哥伦比亚","PE":"秘鲁","AU":"澳大利亚",
 "NZ":"新西兰","IN":"印度","ID":"印度尼西亚","MY":"马来西亚","TH":"泰国","VN":"越南",
 "PH":"菲律宾","KH":"柬埔寨","MM":"缅甸","LA":"老挝","BN":"文莱","AE":"阿联酋",
 "SA":"沙特阿拉伯","IL":"以色列","QA":"卡塔尔","KW":"科威特","IR":"伊朗","IQ":"伊拉克",
 "PK":"巴基斯坦","BD":"孟加拉国","LK":"斯里兰卡","NP":"尼泊尔","KZ":"哈萨克斯坦",
 "UZ":"乌兹别克斯坦","GE":"格鲁吉亚","AM":"亚美尼亚","AZ":"阿塞拜疆","ZA":"南非",
 "EG":"埃及","NG":"尼日利亚","KE":"肯尼亚","MA":"摩洛哥","DZ":"阿尔及利亚","TN":"突尼斯",
 "SC":"塞舌尔","MU":"毛里求斯","MN":"蒙古","KP":"朝鲜","FJ":"斐济","PA":"巴拿马",
 "CR":"哥斯达黎加","GT":"危地马拉","DO":"多米尼加","PR":"波多黎各","JM":"牙买加",
 "IS":"冰岛","FO":"法罗群岛","GL":"格陵兰","AD":"安道尔","MC":"摩纳哥","LI":"列支敦士登",
 "BA":"波黑","ME":"黑山","MK":"北马其顿","XK":"科索沃","AF":"阿富汗","BT":"不丹",
}
ALIAS3 = {"USA":"US","GBR":"GB","DEU":"DE","FRA":"FR","NLD":"NL","ITA":"IT","JPN":"JP",
 "KOR":"KR","SGP":"SG","HKG":"HK","TWN":"TW","CAN":"CA","AUS":"AU","CHE":"CH",
 "SWE":"SE","ESP":"ES","RUS":"RU","IND":"IN","BRA":"BR","MEX":"MX","TUR":"TR"}
EN = {"Hong Kong":"HK","Japan":"JP","Taiwan":"TW","Singapore":"SG","Korea":"KR",
 "United States":"US","Germany":"DE","Netherlands":"NL","France":"FR","United Kingdom":"GB",
 "Italy":"IT","Spain":"ES","Switzerland":"CH","Sweden":"SE","Canada":"CA","Australia":"AU",
 "Russia":"RU","India":"IN","Thailand":"TH","Vietnam":"VN","Malaysia":"MY","Indonesia":"ID",
 "Philippines":"PH","Turkey":"TR","Brazil":"BR","Mexico":"MX","Poland":"PL","Romania":"RO"}
PRIORITY = ["HK","JP","TW","SG","KR","MO","CN","TH","VN","MY","ID","PH","IN","US","GB","DE","NL","FR"]
DROP_KEYS = {"delay","sub_tag"}

def flag(code):
    if code == "UK": code = "GB"
    if len(code) != 2 or not code.isalpha(): return "🌐"
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in code.upper())

def detect(name):
    # 1) 国旗 emoji（区域指示符对）
    m = re.search(r"([\U0001F1E6-\U0001F1FF])([\U0001F1E6-\U0001F1FF])", name)
    if m:
        code = "".join(chr(ord(c) - 0x1F1E6 + 65) for c in m.groups())
        if code in ZH: return code
    # 2) 中文国名（长名优先，避免“印度”误吞“印度尼西亚”）
    for code, zh in sorted(ZH.items(), key=lambda kv: -len(kv[1])):
        if zh in name: return code
    # 3) 英文国名
    for en, code in EN.items():
        if en.lower() in name.lower(): return code
    # 4) 三字母 / 两字母代码 token
    for tok in re.findall(r"(?<![A-Za-z])([A-Z]{3})(?![A-Za-z])", name):
        if tok in ALIAS3: return ALIAS3[tok]
    for tok in re.findall(r"(?<![A-Za-z])([A-Z]{2})(?![A-Za-z])", name):
        if tok in ZH: return tok
    return None

def _b64(s):
    s = s.strip().replace("-", "+").replace("_", "/")
    return base64.b64decode(s + "=" * (-len(s) % 4))

def _transport(p, net, host, path):
    net = (net or "tcp").lower()
    if net in ("ws", "websocket"):
        p["network"] = "ws"
        opts = {}
        if path: opts["path"] = path
        if host: opts["headers"] = {"Host": host}
        if opts: p["ws-opts"] = opts
    elif net == "grpc":
        p["network"] = "grpc"
        if path: p["grpc-opts"] = {"grpc-service-name": path.lstrip("/")}
    elif net in ("h2", "http"):
        p["network"] = "h2"
        opts = {}
        if path: opts["path"] = path
        if host: opts["host"] = [host]
        if opts: p["h2-opts"] = opts
    elif net == "xhttp":
        p["network"] = "xhttp"
        opts = {}
        if path: opts["path"] = path
        if host: opts["host"] = host
        if opts: p["xhttp-opts"] = opts
    return p

def parse_share_link(line):
    """把 vmess/vless/trojan/ss/hysteria2 分享链接转成 Clash proxy dict。"""
    line = line.strip()
    if "://" not in line: return None
    scheme = line.split("://", 1)[0].lower()
    try:
        if scheme == "vmess":
            d = json.loads(_b64(line[8:]).decode("utf-8", "replace"))
            p = {"name": d.get("ps", ""), "type": "vmess", "server": d.get("add"),
                 "port": int(d.get("port") or 443), "uuid": d.get("id"),
                 "alterId": int(d.get("aid") or 0), "cipher": d.get("scy") or "auto",
                 "udp": True}
            if str(d.get("tls", "")).lower() in ("tls", "true", "1"):
                p["tls"] = True
                if d.get("sni"): p["servername"] = d["sni"]
            return _transport(p, d.get("net"), d.get("host"), d.get("path"))
        u = urllib.parse.urlparse(line)
        q = dict(urllib.parse.parse_qsl(u.query))
        name = urllib.parse.unquote(u.fragment or "")
        server, port = u.hostname, u.port or 443
        if scheme == "vless":
            p = {"name": name, "type": "vless", "server": server, "port": port,
                 "uuid": urllib.parse.unquote(u.username or ""), "udp": True}
            if q.get("flow"): p["flow"] = q["flow"]
            sec = (q.get("security") or "").lower()
            if sec in ("tls", "reality"):
                p["tls"] = True
                if q.get("sni"): p["servername"] = q["sni"]
                if q.get("fp") and q["fp"] != "unsafe":
                    p["client-fingerprint"] = q["fp"]
                if q.get("alpn"): p["alpn"] = q["alpn"].split(",")
                if sec == "reality" and q.get("pbk"):
                    p["reality-opts"] = {"public-key": q["pbk"],
                                         "short-id": q.get("sid", "")}
            return _transport(p, q.get("type"), q.get("host"), q.get("path"))
        if scheme == "trojan":
            p = {"name": name, "type": "trojan", "server": server, "port": port,
                 "password": urllib.parse.unquote(u.username or ""), "udp": True}
            if q.get("sni"): p["sni"] = q["sni"]
            if q.get("alpn"): p["alpn"] = q["alpn"].split(",")
            if q.get("allowInsecure") in ("1", "true"):
                p["skip-cert-verify"] = True
            return _transport(p, q.get("type"), q.get("host"), q.get("path"))
        if scheme == "ss":
            userinfo = urllib.parse.unquote(u.username or "")
            if ":" not in userinfo:
                userinfo = _b64(userinfo).decode("utf-8", "replace")
            method, _, password = userinfo.partition(":")
            if u.password:
                password = urllib.parse.unquote(u.password)
            return {"name": name, "type": "ss", "server": server, "port": port,
                    "cipher": method, "password": password, "udp": True}
        if scheme in ("hysteria2", "hy2"):
            p = {"name": name, "type": "hysteria2", "server": server, "port": port,
                 "password": urllib.parse.unquote(u.username or "")}
            if q.get("sni"): p["sni"] = q["sni"]
            if q.get("insecure") in ("1", "true"): p["skip-cert-verify"] = True
            if q.get("obfs"):
                p["obfs"] = q["obfs"]
                if q.get("obfs-password"): p["obfs-password"] = q["obfs-password"]
            return p
    except Exception:
        return None
    return None

def load(src):
    if src.startswith("http://") or src.startswith("https://"):
        req = urllib.request.Request(src, headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            text = r.read().decode("utf-8", "replace")
    else:
        text = open(src, encoding="utf-8").read()
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    # 分享链接列表（每行一条 vmess:// 等），或整段 base64
    if lines and all("://" in l for l in lines[:5]):
        return [p for p in (parse_share_link(l) for l in lines) if p]
    if lines and len(lines) == 1 and re.fullmatch(r"[A-Za-z0-9+/=_-]+", lines[0]):
        try:
            decoded = _b64(lines[0]).decode("utf-8", "replace")
            dl = [l.strip() for l in decoded.splitlines() if l.strip()]
            if dl and all("://" in l for l in dl[:5]):
                return [p for p in (parse_share_link(l) for l in dl) if p]
        except Exception:
            pass
    data = yaml.safe_load(text) or {}
    return data.get("proxies") or []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", action="append", required=True,
                    help="[国家代码=]URL或文件，如 HK=https://... 或 =https://...")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    raw, seen = [], {}
    stats_in, dropped_unknown = [], 0
    def junk_host(v):
        return not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.\-]*", v)
    def score(q):
        return (bool(q.get("sni") or q.get("servername")),
                q.get("skip-cert-verify") is True, len(q))
    for s in args.source:
        forced, _, loc = s.partition("=")
        if not loc: forced, loc = "", s
        proxies = load(loc)
        stats_in.append({"source": loc, "forced": forced or None, "count": len(proxies)})
        for p in proxies:
            if not isinstance(p, dict) or not p.get("server") or not p.get("type"):
                continue
            code = forced.upper() if forced else detect(str(p.get("name","")))
            if not code or code not in ZH:
                dropped_unknown += 1
                continue
            q = OrderedDict()
            q["name"] = ""  # 占位，保证 name 排第一
            for k, v in p.items():
                if k == "name" or k in DROP_KEYS or k.startswith("x-"): continue
                if v is None or v == "": continue
                # 乱码 SNI（原备注泄漏，如 https://t.me/...、%编码）直接去掉
                if k in ("sni", "servername") and junk_host(v): continue
                q[k] = v
            key = (str(p.get("type")).lower(), str(p.get("server")).lower(),
                   str(p.get("port")), str(p.get("uuid") or p.get("password") or p.get("username") or ""))
            if key in seen:
                idx = seen[key]
                if score(q) > score(raw[idx][1]):
                    raw[idx] = (raw[idx][0], q)
                continue
            seen[key] = len(raw)
            raw.append((code, q))

    # 按优先级国家排序，同国保持原顺序（原订阅多为延迟序）
    def rank(item):
        code = item[0]
        return (PRIORITY.index(code) if code in PRIORITY else 100,
                ZH.get(code, "未知") if code else "未知")
    raw.sort(key=rank)  # stable sort

    counts = Counter(code for code, _ in raw)
    seq = Counter()
    proxies, by_code = [], {}
    for code, q in raw:
        seq[code] += 1
        if code and code in ZH:
            base = f"{flag(code)} {ZH[code]}"
        else:
            base = "🌐 未知"
        q["name"] = f"{base} {seq[code]:02d}" if counts[code] > 1 else base
        proxies.append(dict(q))
        by_code.setdefault(code or "??", []).append(q["name"])

    names = [p["name"] for p in proxies]
    assert len(names) == len(set(names)), "节点名仍有重复"
    asia = [n for c in ["HK","JP","TW","SG","KR"] for n in by_code.get(c, [])]
    groups = [
        {"name":"节点选择","type":"select",
         "proxies":(["自动选择"] if asia else []) + names + ["DIRECT"]},
    ]
    if asia:
        groups.append({"name":"自动选择","type":"url-test","proxies":asia,
                       "url":"https://www.gstatic.com/generate_204",
                       "interval":300,"tolerance":50,"lazy":True})
    config = OrderedDict([
        ("mixed-port",7890),("allow-lan",True),("mode","rule"),
        ("log-level","info"),("ipv6",False),
        ("proxies",proxies),("proxy-groups",groups),
        ("rules",["IP-CIDR,127.0.0.0/8,DIRECT,no-resolve",
                  "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
                  "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
                  "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
                  "IP-CIDR,100.64.0.0/10,DIRECT,no-resolve",
                  "DOMAIN-SUFFIX,local,DIRECT",
                  "GEOIP,CN,DIRECT","MATCH,节点选择"]),
    ])
    with open(args.out,"w",encoding="utf-8") as f:
        yaml.safe_dump(dict(config), f, allow_unicode=True, sort_keys=False, width=4096)
    # 回读校验
    back = yaml.safe_load(open(args.out,encoding="utf-8"))
    assert len(back["proxies"]) == len(proxies)
    print(json.dumps({
        "inputs": stats_in, "total_in": sum(s["count"] for s in stats_in),
        "dropped_unknown_country": dropped_unknown,
        "total_out": len(proxies),
        "by_country": {f"{flag(c)} {ZH[c]}" if c in ZH else "🌐 未知": len(v)
                       for c,v in sorted(by_code.items(), key=lambda kv: -len(kv[1]))},
        "sample_names": names[:12],
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
