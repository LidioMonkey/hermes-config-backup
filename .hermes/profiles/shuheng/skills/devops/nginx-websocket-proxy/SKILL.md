---
name: nginx-websocket-proxy
description: Diagnose and fix WebSocket connection failures in HCI Chat page caused by missing nginx proxy upgrade headers.
tags:
  - nginx
  - websocket
  - hci
  - troubleshooting
---

# HCI Chat WebSocket 连接失败修复

## 症状
Chat 页面卡在 "Loading..."，浏览器控制台出现 `[WS] error` + `[WS] disconnected` + 无限重连。

## 根因
nginx 反向代理 WebSocket 时**缺少 Upgrade/Connection header 转发**。HCI 前端连接 `wss://<host>/ws`，但 nginx 没有配置对应的 Websocket 升级。

## 诊断步骤

1. **确认 WebSocket 是否真的连不上**
   浏览器 DevTools → Console 查看 `[WS]` 前缀的日志。

2. **确认 nginx 有没有 WebSocket 配置**
   搜索 nginx 配置中 `/ws` 相关 location：
   ```bash
   nginx -T 2>/dev/null | grep -A 15 "location /ws"
   ```

3. **确认后端 WebSocket 服务正常**
   本地测试连接（从服务器本机）：
   ```bash
   python3 -c "
   import asyncio
   from websockets import connect
   async def t():
       async with connect('ws://127.0.0.1:10272/ws') as ws:
           print(await ws.recv())
   asyncio.run(t())
   "
   ```
   如果收到 `auth-required` 说明后端正常，问题在 nginx。

## 修复
在 nginx server block 中添加 WebSocket 专用 location：
- 路径为 `/ws`（浏览器实际连接的路径，**不是** `/centre/ws`）
- 必须包含：`proxy_http_version 1.1` 和 Upgrade/Connection header

## 注意事项
- HCI 前端代码在 `src/js/ws-client.js` 中连接 `//${location.host}/ws`，这是硬编码的
- 后端 `server.js` 中 WebSocketServer 监听 `path: '/ws'`
- 修改 nginx 后只需重启 nginx + 刷新浏览器，无需清缓存
