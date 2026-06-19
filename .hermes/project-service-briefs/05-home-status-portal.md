# Home 状态门户

## 这是什么

`home-status.service` + `home-status.timer` 负责周期性刷新 Home 门户的状态数据，门户本体通过 `nginx` 暴露在 `/home/`。

## 入口与刷新

- 公网入口：`https://hyh36.xyz/home/`
- 静态目录：`/var/www/home/`
- 状态文件：`/var/www/home/status.json`
- 更新脚本：`/usr/local/bin/update-home-status.py`
- systemd 服务：`/etc/systemd/system/home-status.service`
- systemd 定时器：`/etc/systemd/system/home-status.timer`

## 调度策略

- 开机后约 30 秒第一次运行。
- 之后每 60 秒刷新一次。

## 架构理解

- `home-status.service` 是一次性脚本，不是常驻进程。
- 实际对外展示靠 `nginx` 提供静态文件。
- 定时器负责不断重建 `status.json`，前端读取该文件展示最新状态。

## 对 AI 的提醒

- 如果 Home 页面打不开，先看 `nginx` 和静态目录。
- 如果页面能打开但状态不更新，重点看 timer、oneshot service 和 `status.json` 的生成时间。
