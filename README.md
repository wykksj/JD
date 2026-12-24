# 免费节点清洗版（按来源分开）

5 个公开免费节点来源**各自单独清洗、单独一个订阅链接，不聚合**。
节点名只保留「国家/地区旗帜 + 中文国名」，如 `🇭🇰 香港 01`、`🇯🇵 日本 01`；
同国多节点加序号防重名，重复节点去重，识别不出国家的节点剔除。
亚洲节点（港/日/台/新/韩）排在前面，含仅测亚洲节点的「自动选择」组。

## 固定订阅链接

| 来源 | 清洗版订阅 |
| --- | --- |
| passionsu-su/free-nodes（国内优选） | `https://raw.githubusercontent.com/wykksj/JD/main/passionsu.yaml` |
| Au1rxx/free-vpn-subscriptions（港/日/台/新/韩） | `https://raw.githubusercontent.com/wykksj/JD/main/au1rxx.yaml` |
| nodesradar/nodesradar-zh | `https://raw.githubusercontent.com/wykksj/JD/main/nodesradar.yaml` |
| lemonnova/free-clash-nodes（亚洲，Google 真连接复测；2026-12-24 07:44 北京时间复核） | `https://raw.githubusercontent.com/wykksj/JD/main/lemonnova.yaml` |
| zhuhaiuk/free-nodes（每小时更新） | `https://raw.githubusercontent.com/wykksj/JD/main/zhuhai.yaml` |

大陆直连 raw 失败时用 jsDelivr 镜像（可能有缓存延迟），把
`https://raw.githubusercontent.com/wykksj/JD/main/` 换成
`https://cdn.jsdelivr.net/gh/wykksj/JD@main/`，如：

```
https://cdn.jsdelivr.net/gh/wykksj/JD@main/au1rxx.yaml
```

客户端导入一次即可，更新间隔建议设 12–24 小时。

旧的聚合版 `clash.yaml` 已停止更新，不再推荐使用。

## 说明

- 来源均为公开免费节点，本仓库只做名称清洗与去重，不运营节点。
- Leechuihui/FreeHarbor 仓库于 2026-12-16 核查曾返回 404，`freeharbor.yaml`
  停止更新，改用 zhuhaiuk/free-nodes（`zhuhai.yaml`，2026-12-18 上线）；
  FreeHarbor 于 2026-12-17 核查已恢复更新，但其节点名多数不带国家、
  清洗后留存很少，暂不重新纳入。
- 免费公共节点随时失效，运营者可能看到流量，不要用于银行、支付、
  主邮箱、公司账号等敏感登录；导入后先在本地测速。
- 本仓库公开，任何人都能看到节点内容，不要往里放私人订阅。
