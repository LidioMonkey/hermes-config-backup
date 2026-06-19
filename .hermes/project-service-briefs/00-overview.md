# 个人项目服务总览

## 目标

这台服务器既是个人知识与学习基础设施，也是 Hermes Agent 的在线运行节点。AI 处理相关任务时，先把服务分成 4 层理解：

1. 接入层：`nginx` 统一处理公网 HTTPS 和反向代理。
2. Agent 层：`hermes-gateway` 提供消息接入与智能体能力。
3. 数据与同步层：`radicale` 提供 CalDAV/CardDAV，`ossfs-hyh-note` 挂载 Obsidian 笔记库，`calendar` 提供只读 ICS 订阅。
4. 展示层：`home-status` 维护 Home 门户状态，`study-progress` 刷新学习进度展示。

## 主要公网入口

- `https://hyh36.xyz/dav/`：CalDAV/CardDAV 入口。
- `https://hyh36.xyz/home/`：Home 门户。
- `https://hyh36.xyz/calendar/6metemlztkXuVpEN9WG2QSNC57D1JHa4.ics`：iPhone 日历订阅链接。

## 主要本地服务端口

- `127.0.0.1:5232`：`radicale` 服务端口。
- `80/443`：`nginx` 对外统一入口。

## 服务关系

- `hermes-gateway` 是核心运行服务；停掉后 Hermes 对话能力会中断。
- `radicale` 负责待办和日历同步；相关自动脚本会写入这里。
- `ossfs-hyh-note` 保证 `/data/obsidian-vault/` 可访问；学习进度与笔记工作流依赖它。
- `home-status` 和 `study-progress` 都是定时刷新型服务，分别输出面向展示的状态文件。
- `calendar` 不是独立 systemd 服务，而是静态 ICS 文件 + 更新脚本 + nginx 暴露的只读订阅能力。

## AI 操作时的默认顺序

1. 先确认目标属于哪一层服务。
2. 再检查 systemd 单元、监听端口和对应目录。
3. 涉及公网访问时，同时检查 `nginx` 规则与本地后端监听。
4. 涉及学习/待办/日历任务时，同时检查 `radicale`、ICS 文件、Obsidian 总档案。

## 关键路径速记

- Hermes 主服务：`/etc/systemd/system/hermes-gateway.service`
- Radicale：`/etc/systemd/system/radicale.service`、`/etc/radicale/config`
- Obsidian 挂载：`/etc/systemd/system/ossfs-hyh-note.service`、`/data/obsidian-vault/`
- Home 门户：`/etc/systemd/system/home-status.service`、`/var/www/home/`
- 学习进度：`/etc/systemd/system/study-progress.service`
- ICS 订阅：`/var/www/calendar/`、`/usr/local/bin/update-m-calendar.py`
