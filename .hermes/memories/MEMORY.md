study_progress: 数二-高数基础篇完成(二重积分待收尾), 线代基础篇将完(薄弱点:矩阵对角化); 408-数据结构一轮完成至排序(薄弱点:B树/关键路径), 计组约30%(当前CPU前, 指令系统题尾未清, 薄弱点:Cache映射/流水线), OS/计网未启动; 英语-红宝书1遍, 不背单词二刷刚开始, 刘晓艳全套未开; 政治-原配五本未启动; 当前基础阶段, 日均约9小时, 总进度约35%。
§
Hermes 微信 ilink 平台长轮询 sync_buf session 机制：重启后旧 sync_buf 失效，需等待 10 分钟自动重连。快速修复方法：重启前删除 ~/.hermes/weixin/*/sync_buf.json。
§
服务器公网IP: 60.205.183.135，域名 hyh36.xyz（HTTPS），Ubuntu 22.04，nginx 当前未运行。Hermes Agent 由 systemd hermes-gateway 管理，使用 /opt/hermes-agent/.venv/bin/python。ccswitch 控制面板已移除，/ccswitch 与 /centre 入口已下线。已停用 avahi-daemon、ModemManager、accounts-daemon、udisks2，并 mask packagekit、fwupd。
§
ccswitch 控制面板部署经验：
1. nginx proxy_pass 尾斜杠关键：proxy_pass http://127.0.0.1:8081/; 的尾斜杠去掉路径前缀
2. 前端 JS 所有 fetch() 加 base 前缀（如 /ccswitch），否则在子路径下请求走到 nginx 根路径规则
3. 密码遮罩层默认显示（不加 hidden），JS 加载后再隐藏，否则 JS 加载失败页面全黑
4. aiohttp 具体路由在前，/{tail:.*} SPA fallback 在后
§
iPhone 订阅日历已部署：ICS 文件目录 /var/www/calendar，私密订阅链接 https://hyh36.xyz/calendar/6metemlztkXuVpEN9WG2QSNC57D1JHa4.ics，更新脚本 /usr/local/bin/update-m-calendar.py；nginx /calendar/ 使用 alias /var/www/calendar/，Content-Type text/calendar，no-cache。
§
Radicale CalDAV/CardDAV 已部署：公网入口 https://hyh36.xyz/dav/，内部 127.0.0.1:5232，systemd 服务 radicale，配置 /etc/radicale/config，用户 mdoctor，密码存 /root/.hermes/radicale_credentials.txt，数据 /var/lib/radicale/collections。nginx sites-available/caldav 已加 /dav/ 反代和 /.well-known/caldav/carddav。默认 VTODO 集合：/dav/mdoctor/kaoyan-todos/（显示名“考研待办”）。添加待办脚本：/usr/local/bin/add-m-reminder.py --title ... --due 'YYYY-MM-DD HH:MM'。
§
服务器 Home 门户已部署：公网入口 https://hyh36.xyz/home/，静态目录 /var/www/home，状态文件 /var/www/home/status.json，更新脚本 /usr/local/bin/update-home-status.py，systemd timer home-status.timer 每分钟刷新；nginx /home/ alias /var/www/home/，/home/status.json no-cache。
§
ossfs 挂载笔记库经验：
1. ossfs 挂载非空目录须加 -o nonempty
2. systemd 服务：Type=forking，需要 network-online.target 和 ping 等待
3. 备份时 .backups/ 目录要 rsync --exclude 避免递归
4. 自定义 CLI 工具 hyh-note（/usr/local/bin/hyh-note）直接操作 /data/obsidian-vault/，比 obsidian-headless 等 npm 包更适合 ossfs 场景
§
ccswitch 控制面板部署在 https://hyh36.xyz/ccswitch/，nginx proxy_pass http://127.0.0.1:8081/（尾斜杠重要），前端 JS fetch() 加 /ccswitch 前缀，密码遮罩层默认显示 JS 加载后隐藏，aiohttp 具体路由在前 /{tail:.*} SPA fallback 在后。