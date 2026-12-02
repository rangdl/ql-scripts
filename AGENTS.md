# AGENTS.md

本仓库是青龙面板脚本集，供个人自用。修改前请遵守以下约束。

## 结构

- `py/`：Python 脚本，统一通过 `sys.path` 引入根目录 `notify.py`
- `scripts/`：Node 脚本，统一 `require('../sendNotify')`
- `docs/`：每个脚本一份文档，文件名与脚本同名
- 根目录 `notify.py` / `sendNotify.js` 是公共通知模块，改动影响全部脚本

## 脚本约定

1. 文件头写明 `name:` 和 `cron:`，Python 用 docstring，Node 用块注释
2. 环境变量集中写在文件头，注明必填/可选、默认值、多账号分隔符
3. 通知统一走公共模块，不在脚本内直连推送服务
4. 通知调用必须传分组：Bark 用 `BARK_GROUP`，Node 用 `sendNotify(title, content, { group })`
5. 通知失败只记日志，不改变任务退出码；退出码只反映业务结果
6. 通知中默认脱敏账号（`PRIVACY_MODE`），新增脚本沿用
7. 多账号分隔符优先用 `&`，或按脚本已有约定

## 文档约定

- 新增脚本必须同步在 `docs/` 建同名文档，并在 README 脚本表中加一行
- 文档保持简洁：定时、依赖、环境变量表、通知分组、来源
- 移植或改编的脚本必须标注来源项目链接

## 依赖

- Python 依赖写入 `requirements.txt`
- Node 依赖写入 `package.json`
- 优先使用青龙预装依赖，新增依赖需说明原因

## 禁止

- 不在仓库内硬编码账号、密码、Token、Cookie
- 不提交 `.env`、`key.txt`、本地会话缓存

## 提交

- commit message 用中文
- 一次提交聚焦一件事
