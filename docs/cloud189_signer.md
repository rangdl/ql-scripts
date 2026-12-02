# 天翼云盘签到（accessToken）

`py/cloud189_signer.py`

用浏览器抓到的 `accessToken` 调天翼云盘签到接口，无需账号密码。

- **定时**：`50 1,18 * * *`
- **依赖**：`requests`、`pycryptodome`

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `cloud189_token` | 是 | accessToken，多账号用 `&` 或 `@` 分隔 |

## 获取 accessToken

打开天翼云盘 App 抓包，找请求 `api.cloud.189.cn/guns/getPageBanners.action`，从请求头里复制 `accessToken`。

## 注意

与 `ty_netdisk_checkin.py` 调用同一签到接口，**不要同时启用**，否则重复签到易触发风控。

## 通知

Bark 分组 `天翼云盘签到`。

## 来源

https://github.com/lksky8/sign-ql
