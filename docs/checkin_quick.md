# 夸克网盘签到

`py/checkin_quick.py`

自动查询今日签到状态、提交签到并核验容量与会员信息，可选查询抽奖余额。支持多账号、离线预演和同账号重复提交保护。

- **定时**：`58 10 * * *`
- **依赖**：无（纯 Python 标准库，未使用 `requirements.txt` 中的包）

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `QUARK_ACCOUNTS` | 是 | 每行一个账号，格式 `kps\|sign\|vcode`，同一账号的三个参数需来自同一次抓包 |
| `QUARK_COOKIE` | 否 | 兼容旧任务：每行 `pc\|Cookie`、`mobile\|配置` 或完整网页 Cookie |
| `COOKIE_QUARK` | 否 | 兼容网页 Cookie，仅在未配置 `QUARK_ACCOUNTS` 和旧移动变量时读取 |
| `QUARK_KPS` / `QUARK_SIGN` / `QUARK_VCODE` | 否 | 单账号兼容写法，优先使用 `QUARK_ACCOUNTS` |
| `QUARK_USE_MOBILE_COOKIE` | 否 | 设为 `1` 时连同移动端 Cookie 一起提交，默认 `0` |
| `QUARK_QUERY_BALANCE` | 否 | 设为 `1` 时额外查询抽奖余额，默认 `0` |
| `QUARK_DRY_RUN` | 否 | 设为 `1` 时完全断网预演，默认 `0` |
| `QUARK_TIMEOUT_SECONDS` | 否 | 单次请求超时秒数，默认 `20`，范围 3–60 |
| `QUARK_RANDOM_DELAY_MAX_SECONDS` | 否 | 账号间随机错峰上限秒数，默认 `0`，范围 0–3600 |
| `SMTP_SERVER` / `SMTP_PORT` / `EMAIL` / `PASSWORD` | 否 | 邮箱通知，端口默认 `587`；`465` 用隐式 TLS，其余端口要求 STARTTLS |

## 说明

- `kps`、`sign`、`vcode` 来自本人授权抓包的 `drive-m.quark.cn/1/clouddrive/capacity/growth/info` 或 `/sign` 请求，URL 解码一次后填入，失效后需重新获取
- 首次配置可先设 `QUARK_DRY_RUN=1` 验证账号格式，预演不会发出任何网络请求
- 同一官方账号在一轮运行中只提交一次，避免重复签到
- 访问受限（401/403/429 等）后同账号后续请求自动停止
- 退出码 `0` 表示全部成功或预演通过；`1` 表示配置错误或存在失败账号
- 通知发送失败只记日志，不改变退出码
- 脚本启动时会把 `QINGLONG_NOTIFY` 强制置为 `0`，因此默认不推送通知；需要通知时把脚本第 55–58 行改为未设置时兜底 `auto`，或在运行前显式设置 `QINGLONG_NOTIFY=1`（会被脚本覆盖，需先改代码）

## 通知

走根目录 `notify.py` 公共模块，Bark 分组用全局 `BARK_GROUP` 指定；也可单独配置 SMTP 邮箱通知。

## 来源

https://github.com/mortal-shaco/shaco-checkin/blob/main/scripts/task_352588bd.py

上游参考 PLA888/kuake_qiandao、Liu8Can/Quark_Auto_Check_In、wunameor/Auto_Quary_Check_In、carlleilzj/Quark_CheckIn_QX，MIT 许可。
