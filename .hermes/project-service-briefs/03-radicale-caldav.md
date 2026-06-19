# Radicale CalDAV/CardDAV

## 这是什么

`radicale.service` 提供日历与待办同步能力，主要用于考研任务、滚动计划和设备间同步。

## 入口与端口

- 公网入口：`https://hyh36.xyz/dav/`
- 本地端口：`127.0.0.1:5232`
- systemd 单元：`/etc/systemd/system/radicale.service`

## 关键文件与目录

- 配置文件：`/etc/radicale/config`
- 凭据文件：`/root/.hermes/radicale_credentials.txt`
- 数据目录：`/var/lib/radicale/collections`

## 当前已知约定

- 用户名：`mdoctor`
- 默认待办是按日期拆成独立集合，不再长期共用一个总列表。
- 旧记忆里仍有 `/dav/mdoctor/kaoyan-todos/` 的说明，但现在 AI 在写待办时应优先遵守“每天一个独立集合”的新约束。

## 典型用途

- 写入每日待办 VTODO。
- 写入滚动学习日程 VEVENT。
- 枚举、删除、重建某一天的任务或日程。
- 供 iPhone 或其他客户端同步。

## 常见风险点

- `--collection` 传完整路径可能导致 `403 Forbidden`；通常应传集合名。
- 写入成功但手机不显示，常是客户端同步延迟。
- 重建日程前若不先枚举并删除旧条目，容易重复。

## 对 AI 的提醒

- 这类任务应同时结合用户的待办约束、目标日期和 Obsidian 总档案来操作。
- 若只是说明架构，不要误以为它只服务日历；它也承载待办同步。
