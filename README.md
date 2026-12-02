# 青龙脚本

自用的 [青龙面板](https://github.com/whyour/qinglong) 脚本集，统一走 `notify.py` / `sendNotify.js` 推送通知。

## 拉库

订阅地址：`https://github.com/rangdl/ql-scripts.git`，分支 `master`。

## 脚本

| 脚本 | 说明 | 文档 |
| --- | --- | --- |
| `py/cloud189_signer.py` | 天翼云盘签到（accessToken） | [docs/cloud189_signer.md](docs/cloud189_signer.md) |
| `py/ty_netdisk_checkin.py` | 天翼云盘签到（账号密码） | [docs/ty_netdisk_checkin.md](docs/ty_netdisk_checkin.md) |
| `py/ikuuu_signer.py` | ikuuu 签到（Cookie 直签） | [docs/ikuuu_signer.md](docs/ikuuu_signer.md) |
| `py/fnclub_signer.py` | 飞牛论坛签到 | [docs/fnclub_signer.md](docs/fnclub_signer.md) |
| `py/dnshe_renew.py` | DNSHE 免费域名自动续期 | [docs/dnshe_renew.md](docs/dnshe_renew.md) |
| `py/checkin_quick.py` | 夸克网盘签到 | [docs/checkin_quick.md](docs/checkin_quick.md) |
| `js/checkin_xmly.js` | 喜马拉雅每日签到 | [docs/checkin_xmly.md](docs/checkin_xmly.md) |

## 通知

Python 脚本依赖根目录 `notify.py`，Node 脚本依赖根目录 `sendNotify.js`。支持 Bark、PushPlus、企业微信、Telegram、钉钉、飞书等通道，配好对应环境变量即可，未配置的通道自动跳过。

通知通道变量与青龙面板「通知设置」一致，脚本无需额外配置。

## 依赖

```
pip install -r requirements.txt   # Python
npm install                       # Node，仅需 undici
```

Node 公共通知模块 `sendNotify.js` 依赖 `undici`（Node ≥ 20.18.1）。若青龙容器未安装，可在仓库目录执行：

```
npm install --prefix /ql/data/scripts/rangdl_ql-scripts_master
```

脚本已做兜底：通知模块加载失败时只记日志、跳过通知，不影响签到与退出码。

## 目录

```
notify.py            Python 统一通知模块
sendNotify.js        Node 统一通知模块
py/                  Python 脚本
js/                  Node 脚本
docs/                各脚本详细文档
```

## 约束

修改脚本前请阅读 [AGENTS.md](AGENTS.md)。
