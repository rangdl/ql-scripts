# DNSHE 域名续期

`py/dnshe_renew.py`

自动续期 DNSHE 免费子域名。先检查到期时间，仅对剩余天数不足阈值的域名调续期接口，最后推送续期结果 + 全部域名到期清单。

- **定时**：`23 0 1 * *`（每月 1 日 08:23）
- **依赖**：`requests`

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `DNSHE_API_KEY` | 是 | 后台「免费域名 → API 管理」创建 |
| `DNSHE_API_SECRET` | 是 | 同上 |
| `DNSHE_RENEW_THRESHOLD_DAYS` | 否 | 剩余天数不超过该值才续期，默认 `180` |
| `DNSHE_MIN_INTERVAL` | 否 | 相邻 API 调用最小间隔秒数，默认 `2` |
| `DNSHE_TZ_OFFSET` | 否 | 解析到期时间的时区偏移，默认 `8` |
| `DNSHE_API_BASE_URL` | 否 | 接口地址，一般不改 |

## 说明

- 报告首行带运行时间，用于规避 PushPlus「相同内容 1 小时 3 条」限频
- 退出码 `1` 表示存在续期失败项；通知发送失败只记日志，不影响退出码
- 时区偏移影响剩余天数计算，非 UTC+8 账号务必修改

## 通知

Bark 分组 `DNSHE续期`；PushPlus 群组用 `PUSH_PLUS_USER` 指定。

## 来源

https://github.com/Maritnbk/DNSHE-Auto-Renew
