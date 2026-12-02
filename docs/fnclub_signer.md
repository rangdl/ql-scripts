# 飞牛论坛签到

`py/fnclub_signer.py`

登录飞牛论坛完成每日签到。验证码走百度 OCR 识别。

- **定时**：`5 0 * * *`
- **依赖**：`requests`、`beautifulsoup4`

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `FN_USERNAME` | 是 | 论坛用户名 |
| `FN_PASSWORD` | 是 | 论坛密码 |
| `FN_BD_API_KEY` | 是 | 百度 OCR API Key |
| `FN_BD_SECRET_KEY` | 是 | 百度 OCR Secret Key |
| `FN_MAX_RETRIES` | 否 | 最大重试次数，默认 `3` |
| `FN_RETRY_DELAY` | 否 | 重试间隔秒数，默认 `2` |

## 通知

Bark 分组 `飞牛签到`。
