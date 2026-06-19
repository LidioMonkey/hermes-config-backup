# iPhone 日历订阅

## 这是什么

这是一个只读 ICS 订阅服务，给 iPhone 等客户端提供可订阅的日历文件。它不是独立常驻进程，而是“静态文件 + 更新脚本 + nginx 暴露”的组合。

## 入口与目录

- 订阅链接：`https://hyh36.xyz/calendar/6metemlztkXuVpEN9WG2QSNC57D1JHa4.ics`
- 文件目录：`/var/www/calendar`
- 更新脚本：`/usr/local/bin/update-m-calendar.py`

## 架构理解

- nginx 通过 `/calendar/` 把该目录以静态文件方式暴露出去。
- 关键响应要求包括 `Content-Type: text/calendar` 和 `no-cache`，以便客户端及时同步。
- 它与 `radicale` 不同：这里更像“发布一个可订阅文件”，不是标准 CalDAV 读写服务。

## 典型用途

- 给 iPhone 提供可订阅日历。
- 用脚本重建或刷新 ICS 内容。

## 对 AI 的提醒

- 若订阅链接失效或内容不更新，优先检查 ICS 文件是否存在、更新脚本是否执行、nginx 是否仍正确暴露 `/calendar/`。
- 不要把它和 Radicale 混成同一种服务模型。
