# Quantumult X 分流规则

按下表从上到下订阅 `rules/<名称>.list`。文件使用 Quantumult X 原生格式，关闭资源解析器，设置 `force-policy` 指向对应策略。下游列表已经去除上游覆盖的条目，建议成组使用。

| 名称 | 建议策略 | 主要内容 |
| --- | --- | --- |
| Allow | direct | 误拦截修正 |
| Ads | reject | 广告与跟踪，排除安全浏览检查 |
| ApplePrivacy | reject | 精确拦截 Apple 分析上报 |
| AppleAI | AppleAI | Apple Intelligence 扩展与私有云计算 |
| AppleMedia | AppleMedia | Apple TV+ |
| Apple | Apple | 默认直连，含 Apple 账户、App Store、Apple Music、iCloud、系统更新与推送 |
| WeChat | direct | 微信、微信支付 |
| Crypto | 自选 | 交易所、行情、钱包、链上工具 |
| AI | 自选 | OpenAI、Claude |
| Telegram | 自选 | 域名和 IPv4、IPv6 网段 |
| Steam | 自选 | 商店、社区与下载 |
| Google | 自选 | Google、Gemini、YouTube |
| Netflix | 自选 | Netflix |
| Global | 自选 | 流媒体及全球服务 |
| Extra | 与 Global 相同 | 额外的国际站点 |
| China | direct | 国内域名、IPv4 和 IPv6 网段 |

## Apple

按表中顺序将专用规则放在 Apple 通用域名之前。ApplePrivacy 固定拒绝，AppleAI 和 AppleMedia 单独选择出口。常用服务默认直连。Siri、地图、登录与证书校验留在常用服务中。服务域名参考 [Apple 网络说明](https://support.apple.com/en-us/101555)，国内分发、智能服务与 TV+ 规则随上游更新。分流只决定连接走向，服务可用地区由 Apple 决定。

## 远程重写

按需在 Quantumult X 的远程重写中添加 [微信](rewrite/WeChat.snippet)、[网易云音乐](rewrite/NetEaseMusic.snippet)、[抖音](rewrite/Douyin.snippet) 和 [闲鱼](rewrite/Goofish.snippet)。每个文件包含自己的 hostname，由本机已受信任的证书处理 HTTPS。微信使用内置 JSON 规则，网易云音乐拦截广告路径，抖音和闲鱼共用 [信息流脚本](rewrite/clean.js)。

[X 网页版](rewrite/XWeb.snippet) 可选，仅处理 x.com、www.x.com 首页时间线中的明确推广标记。启用后上述两个主机进入 HTTPS 解密范围，规则不匹配 api.x.com。

修改脚本后，先运行 `node test.js` 与 `node test-x.js` 并提交脚本。随后运行 `python3 check_rewrites.py`，它会检查重写并更新脚本版本链接。推送到 main 也会触发这些检查。每日任务同步分流源，重写逻辑随本仓库提交更新。

## 广告来源

采用 [AWAvenue 纯广告版](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) 和 MetaCubeX 广告域名。旧广告清单的条目须经这两份来源或 [anti-AD](https://github.com/privacy-protection-tools/anti-AD) 再次确认。仅将 anti-AD 用于交叉检查，避免对整组微信服务或通用图片 CDN 做宽泛拦截。跟踪域名单独处理。来源许可包含 [GPL-3.0](licenses/GPL-3.0.txt) 和 [anti-AD MIT](licenses/anti-AD-MIT.txt)。

## 更新和排查

- 每天 UTC 21:23 运行，也可手动运行 Actions → Refresh rules。构建前检查各源，单源条数较上次减少超过 20%、关键域名丢失或样例测试失败时停止发布。每次仅提交有变化的文件，提交后请求 jsDelivr 刷新相应缓存。
- [来源记录](sources.json) 保存各源的规则数、内容摘要和首次观察到当前内容的日期。连续 90 天未观察到变化会在 Actions 显示警告。首次观察日期与上游发布日期含义不同。
- [补充规则](supplement.txt) 与上游分开维护。新增域名时在 [关键检查](checks.txt) 添加代表性主机，然后运行 `python3 build.py` 和 `node test.js`。重写测试需要 jq。规则采用精确主机或域名后缀，跨应用共享的 CDN 应按具体主机核对。
- [广告过滤](rewrite/clean.js) 仅处理指定的抖音信息流和闲鱼列表。保留未标记广告的内容与原始数字，无法识别的响应原样返回。脚本和分流分开维护。
- 分流按域名或地址匹配。遇到新的 App 域名，可在本地请求记录中先核对请求归属和命中策略，再提交公开域名。不要提交私人配置和请求记录。

## 数据来源及许可

各列表由 [生成器](build.py) 转换、合并、去重。每份列表顶部标明许可，具体来源 URL 及处理顺序见生成器中的 SOURCES 和 GROUPS。

- WeChat、Netflix、Global、China 取自 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)，遵循 [GPL-2.0](licenses/GPL-2.0.txt)。
- 其他列表采用 [MetaCubeX/meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat)、[w37fhy/QuantumultX](https://github.com/w37fhy/QuantumultX)、[NobyDa/Script](https://github.com/NobyDa/Script) 等公开数据，遵循 [GPL-3.0](licenses/GPL-3.0.txt)。域名上游包含 [V2Fly](https://github.com/v2fly/domain-list-community) 的 [MIT 许可数据](licenses/V2Fly-MIT.txt)。
- 接口和网段另参照 [Bybit REST](https://bybit-exchange.github.io/docs/v5/guide)、[Bybit WebSocket](https://bybit-exchange.github.io/docs/v5/ws/connect)、[Binance](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md) 及 [Telegram](https://core.telegram.org/resources/cidr.txt)。抖音路径参考 [Belcheck-QX-AdBlock](https://github.com/belcheckyoung/Belcheck-QX-AdBlock)。
