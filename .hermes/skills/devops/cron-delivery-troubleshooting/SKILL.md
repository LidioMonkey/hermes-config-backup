---
name: cron-delivery-troubleshooting
description: 解决 cron 任务交付失败（"no delivery target resolved for deliver=origin"）的问题
---

# Cron 任务交付故障排查

## 问题

创建 cron 任务后，运行日志中出现：
```
last_delivery_error: no delivery target resolved for deliver=origin
```

消息未送达用户。

## 根因

`deliver="origin"` 依赖于 cron 任务创建时的"当前聊天上下文"来确定目标。在以下场景下 origin 无法解析：

1. **从 CLI 创建 cron 任务** — CLI 没有"聊天会话"的概念
2. **cron 任务的后续运行** — cron 运行在隔离的 session 中，没有继承创建时的聊天上下文
3. **`deliver` 参数留空** — 在 CLI 环境中会自动设为 `"origin"` 但无法解析

## 解决方案

### 步骤 1：列出可用目标

```python
# 在 Hermes Agent 中调用
send_message(action='list')
# 返回示例：
# weixin:o9cq80_5XfeeQ15GAG8XXCRAvlHg@im.wechat (dm)
```

### 步骤 2：更新 cron 任务，设定明确 target

```python
# 方法一：用 cronjob API 更新
cronjob(
    action='update',
    job_id='6580875fe6f7',   # 从 cronjob(action='list') 获取
    deliver='weixin:o9cq80_5XfeeQ15GAG8XXCRAvlHg@im.wechat'
)

# 方法二：直接从 Python API 更新
from cron.jobs import load_jobs, save_jobs
jobs = load_jobs()
for j in jobs['jobs']:
    if j['id'] == '6580875fe6f7':
        j['deliver'] = 'weixin:o9cq80_5XfeeQ15GAG8XXCRAvlHg@im.wechat'
        break
save_jobs(jobs)
```

### 步骤 3：验证

```python
cronjob(action='list')
# 确认 deliver 字段已被覆盖为目标地址
```

## 注意事项

- 微信的 target 格式：`weixin:用户ID@im.wechat`
- Telegram 的 target 格式：`telegram:chat_id` 或 `telegram:chat_id:thread_id`
- Discord 的 target 格式：`discord:channel_id`
- 如果用户从多个平台发起对话，需要确认用户期望接收消息的平台
- 更新 cron 任务后，下一次运行时就会使用新的 deliver 目标
