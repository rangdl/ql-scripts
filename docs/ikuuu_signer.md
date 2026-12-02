# ikuuu 签到

`py/ikuuu_signer.py`

Cookie 直签。登录页有 Geetest 人机验证，脚本不做登录，只负责探活 + 签到。

- **定时**：`0 14 * * *`
- **依赖**：`requests`

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `IKUUU_COOKIE` | 是 | 完整 Cookie，多账号用换行或 `&` 分隔 |
| `IKUUU_URL` | 否 | 面板域名，留空自动探测 |
| `MAX_RANDOM_DELAY` | 否 | 随机延迟上限秒数，默认 `3600` |
| `RANDOM_SIGNIN` | 否 | 启用随机延迟，默认 `true` |
| `PRIVACY_MODE` | 否 | 通知中邮箱脱敏，默认 `true` |

## 获取 Cookie

1. 浏览器登录面板，勾选 **Remember Me**
2. F12 → Network → 刷新 → 点任意请求
3. 复制请求头里的整行 `Cookie`

Cookie 有效期约 7 天，失效会推送告警。

## 通知

Bark 分组 `ikuuu签到`。

## 来源

- 原始脚本：https://github.com/bighammer-link/jichang_dailycheckin
- 移植参考：https://github.com/agluo/ql-script-hub
