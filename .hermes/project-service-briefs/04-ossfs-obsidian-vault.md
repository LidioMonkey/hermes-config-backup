# ossfs 挂载 Obsidian 笔记库

## 这是什么

`ossfs-hyh-note.service` 把阿里云 OSS bucket `hyh-note` 挂载到 `/data/obsidian-vault/`，让服务器可以直接读写笔记总档案和相关学习资料。

## systemd 信息

- 单元文件：`/etc/systemd/system/ossfs-hyh-note.service`
- 挂载目标：`/data/obsidian-vault/`
- 启动命令核心：`/usr/local/bin/ossfs hyh-note /data/obsidian-vault/ ...`

## 为什么重要

- 用户的长期学习总档案在这个目录里。
- 很多学习追踪、进度更新、日程生成都以这个目录为数据来源。
- 比起临时导出文件，这是跨会话最关键的长期知识底座之一。

## 已知经验

- 挂载非空目录必须加 `-o nonempty`。
- systemd 里应等网络在线，并在启动前做可达性等待。
- 备份时应排除 `.backups/`，避免递归。
- 该场景下自定义 CLI `hyh-note` 比一些 npm 工具更适合。

## 风险点

- 若挂载失效，读取学习总档案、笔记和部分自动化流程都会受影响。
- 这是数据通道，不是公网服务，所以问题常表现为“文件不见了/读不到”，而不是“网页打不开”。

## 对 AI 的提醒

- 处理学习进度、档案、Obsidian 相关任务时，要先确认这个挂载是否正常。
