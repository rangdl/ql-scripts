# 天翼云盘签到（账号密码）

`py/ty_netdisk_checkin.py`

用账号密码登录（RSA 加密）后签到。优先复用本地缓存的 Cookie，用只读接口探针校验，失效才重新登录。

- **定时**：`1 16 * * *`
- **依赖**：`requests`、`rsa`

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `TY_USERNAME` | 是 | 账号（手机号/邮箱），多账号用 `&` 分隔 |
| `TY_PASSWORD` | 是 | 密码，顺序与 `TY_USERNAME` 一致 |
| `TY_USE_CACHE` | 否 | 复用登录状态，默认 `true` |
| `TY_COOKIE_FILE` | 否 | 会话缓存路径，默认 `/ql/data/ty_netdisk_session.json` |
| `MAX_RANDOM_DELAY` | 否 | 随机延迟上限秒数，默认 `3600` |
| `RANDOM_SIGNIN` | 否 | 启用随机延迟，默认 `true` |
| `PRIVACY_MODE` | 否 | 通知中账号脱敏，默认 `true` |

## 注意

与 `cloud189_signer.py` 调用同一签到接口，**不要同时启用**。

## 通知

Bark 分组 `天翼云盘签到`。

## 来源

改编自 https://www.52pojie.cn/thread-1231190-1-1.html
