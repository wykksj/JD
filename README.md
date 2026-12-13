# 免费节点清洗版

每天自动合并公开免费节点订阅，节点名只保留「国家/地区旗帜 + 中文国名」，
如 `🇭🇰 香港 01`、`🇯🇵 日本 01`；同国多节点加序号防重名，重复节点去重，
识别不出国家的节点剔除。亚洲节点（港/日/台/新/韩）排在前面。

## 固定订阅链接

直接导入即可：

```
https://raw.githubusercontent.com/wykksj/JD/main/clash.yaml
```

大陆直连 raw 失败时用 jsDelivr 镜像（可能有缓存延迟）：

```
https://cdn.jsdelivr.net/gh/wykksj/JD@main/clash.yaml
```

客户端导入一次即可，更新间隔建议设 12–24 小时；仓库每天北京时间 07:30
由 GitHub Actions 自动清洗更新。

## 说明

- 来源：passionsu-su/free-nodes 国内优选 + Au1rxx/free-vpn-subscriptions
  港/日/台/新/韩分地区订阅，均为公开免费节点。
- 免费公共节点随时失效，运营者可能看到流量，不要用于银行、支付、
  主邮箱、公司账号等敏感登录；导入后先在本地测速。
- 本仓库公开，任何人都能看到节点内容，不要往里放私人订阅。
