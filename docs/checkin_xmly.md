# 喜马拉雅每日签到

`js/checkin_xmly.js`

调用喜马拉雅签到接口完成每日签到，支持多账号、可选 `X-Xuid-Fp` 反爬指纹、断网预演。

- **定时**：`10 0 12 * * *`（每 12 小时，青龙 6 段式 cron）
- **依赖**：无额外包（仅 Node 内置模块），通知依赖根目录 `sendNotify.js`

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `XMLY_LIST` | 是 | 每行一个账号。格式 `Cookie` 或 `Cookie<TAB>X-Xuid-Fp`。Cookie 本身含 `&`，故不用 `&` 分隔多账号 |
| `XMLY_DRY_RUN` | 否 | 设为 `1` 时完全断网预演，默认 `0` |
| `XMLY_TIMEOUT_SECONDS` | 否 | 单次请求超时秒数，默认 `12`，范围 3–60 |
| `BARK_GROUP` | 否 | Bark 推送分组，默认 `喜马拉雅每日签到` |
| `PRIVACY_MODE` | 否 | 通知与日志中身份脱敏，默认 `true` |

## 说明

- Cookie 来自本人设备登录后的抓包，失效后需重新获取；`X-Xuid-Fp` 仅在接口要求时填写，与 Cookie 之间用一个制表符分隔
- 首次配置可先设 `XMLY_DRY_RUN=1` 验证账号格式，预演不发出任何网络请求
- 识别「已签到」为成功状态，统计为 `already_complete`
- 退出码：`0` 全部成功或预演通过；`1` 存在失败账号；`2` 缺少 `XMLY_LIST` 等配置错误
- 通知发送失败只记日志，不改变退出码

## 通知

统一走根目录 `sendNotify.js`，调用 `sendNotify(title, content, { group: BARK_GROUP })`。上游脚本自带的青龙通知策略（`QINGLONG_NOTIFY` / `QINGLONG_NOTIFY_SCRIPTS`）已移除。

若青龙环境缺少 `undici`，脚本会打印「无法加载 sendNotify.js」并跳过通知，签到与退出码不受影响。

## 来源

https://github.com/mortal-shaco/shaco-checkin/blob/main/scripts/xmly.js

更早来源 https://github.com/unitaryhighs/ql_sign_script ，MIT 许可。本仓库改动：移入 `js/`、通知改用 `sendNotify.js`、默认脱敏身份。
