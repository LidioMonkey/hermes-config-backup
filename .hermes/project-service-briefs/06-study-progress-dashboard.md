# 学习进度看板

## 这是什么

`study-progress.service` + `study-progress.timer` 是学习进度展示相关的自动刷新任务，用于从 Obsidian 总档案提取信息并生成展示数据。

## systemd 信息

- 服务文件：`/etc/systemd/system/study-progress.service`
- 定时器文件：`/etc/systemd/system/study-progress.timer`
- 更新脚本：`/usr/local/bin/update-study-progress.py`

## 调度策略

- 开机后约 1 分钟首次运行。
- 之后每 5 分钟刷新一次。

## 数据来源理解

- 主要上游是 Obsidian 总档案与相关学习笔记。
- 这意味着该服务与 `ossfs-hyh-note` 的健康状态强相关。

## AI 处理相关任务时的默认思路

- 若用户问“进度页面为什么没更新”，同时检查：
  - `study-progress.timer` 是否在跑
  - `study-progress.service` 最近一次执行是否成功
  - `/usr/local/bin/update-study-progress.py` 是否正常
  - Obsidian 挂载是否可读

## 对 AI 的提醒

- 这是学习监督链路的一部分，不是通用系统服务。
- 处理备考追踪任务时，除了聊天记忆，还应把这里当作自动化展示层看待。
