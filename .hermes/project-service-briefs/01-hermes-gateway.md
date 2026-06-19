# Hermes Gateway

## 这是什么

`hermes-gateway.service` 是 Hermes Agent 的主运行服务，负责消息平台接入、Agent 主循环与整体会话能力。

## 当前角色

- 对接微信会话。
- 承载当前 AI 助手本体。

## systemd 信息

- 单元文件：`/etc/systemd/system/hermes-gateway.service`
- 启动命令：`/opt/hermes-agent/.venv/bin/python -m hermes_cli.main gateway run --replace`
- 环境文件：`/root/.hermes/.env`
- 关键环境变量：`HERMES_HOME=/root/.hermes`

## 关键目录

- 代码目录：`/opt/hermes-agent/`
- 虚拟环境：`/opt/hermes-agent/.venv/`
- Hermes 主目录：`/root/.hermes/`
- 技能目录：`/root/.hermes/skills/`

## 依赖关系

- 依赖网络在线。
- 实际功能依赖 `.env` 中的密钥与 provider 配置。

## 常见任务

- 查看是否在线。
- 重启 Hermes 服务。
- 核对 `.env`、`config.yaml`、provider 设置是否匹配。

## 常见风险点

- 修改配置后未重启服务，导致新配置不生效。
- `.env` 格式错误会让 provider key 丢失。
- 微信 ilink 的 `sync_buf` 会在重启后过期；若遇到长轮询 session 失效，快速修复方法是重启前删除 `~/.hermes/weixin/*/sync_buf.json`。

## 对 AI 的提醒

- 这是最高优先级服务，除非明确需要，避免随意停止。
- 遇到“为什么 AI 不回消息/工具失灵”时，先查它。
