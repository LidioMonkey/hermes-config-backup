---
name: hermes-wechat-session-fix
description: 修复 Hermes Agent 重启后微信（Weixin/ilink）长轮询 session 过期导致需要等待 10 分钟自动重连的问题
category: devops
trigger: 用户重启 Hermes 后微信端发消息无响应，或被告知需要等待 10 分钟后才能恢复连接
---

# Hermes WeChat (Weixin) 长轮询 Session 过期修复

## 问题背景

Hermes 通过微信 ilink 平台连接时，使用 **long polling（长轮询）** 机制维护连接。每次轮询携带一个 `sync_buf` 作为 session 标识。当 Hermes 重启后：

## 诊断：两种 Session 过期场景

Session 过期有两种可能，修复方式不同。先查看日志判断属于哪种：

```bash
journalctl -u hermes-gateway --no-pager -n 30
```

### 场景 A：本地 sync_buf 陈旧（可快速修复）
**特征**：重启后首次 poll 就立即报 session expired。旧 sync_buf 指向服务器端已失效的 session。
**修复**：删掉旧文件后重启 gateway 即可（见下方步骤）。

### 场景 B：服务器端 session 过期（无法快速修复）
**特征**：即使删了 sync_buf 重启后仍然报 "Session expired"。微信 ilink 服务器返回 ret=-14。
**原因**：token 或 server-side session 已失效。
**修复**：等待 10 分钟让 gateway 自动重试（内置 `asyncio.sleep(600)` 机制），或重新扫码登录刷新 token。

**经验**：如果删除 sync 文件 + 重启后依然报 session expired，说明是场景 B，等待即可。

1. 旧的 `sync_buf` 文件仍然存在于磁盘上
2. 但服务器端的 session 上下文已丢失
3. 微信 ilink 返回 `SESSION_EXPIRED_ERRCODE`
4. Hermes 检测到后会 **sleep 600 秒（10 分钟）** 再重试
5. 用户感知为：重启后发消息没反应

**关键代码**（`gateway/platforms/weixin.py` 第 1182-1184 行）：

```python
if ret == SESSION_EXPIRED_ERRCODE or errcode == SESSION_EXPIRED_ERRCODE:
    logger.error("[%s] Session expired; pausing for 10 minutes", self.name)
    await asyncio.sleep(600)
```

## 解决方案

最简单的方案：**重启前手动删除 sync_buf 文件**，让 Hermes 启动时直接拿新 session。

### 步骤

1. 找到 sync_buf 文件：
```bash
find ~/.hermes/ -name "sync_buf*"
```

2. 删除它：
```bash
rm -f ~/.hermes/weixin/*/sync_buf.json
```

3. 重启 Hermes（根据实际部署方式）

## 关键要点

| 要点 | 说明 |
|---|---|
| sync 文件 | `~/.hermes/weixin/accounts/<id>.sync.json` | 长轮询 sync_buf |
| 清除时机 | 必须在 **启动之前** 清除 |
| WEIXIN_DM_POLICY=pairing | 配对模式下重启后还需重新配对 |
| 强制杀死问题 | 避免 kill -9，优先用 SIGTERM 确保清理 token 锁 |
