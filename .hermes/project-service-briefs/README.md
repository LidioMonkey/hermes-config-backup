# 个人项目服务速览

这组文档给每次新会话的 AI 快速补课，目标是让 AI 在 2-5 分钟内理解服务器上与你个人项目直接相关的服务、入口、依赖、常见操作与风险点。

建议阅读顺序：
1. `00-overview.md`：先看整体架构与服务关系。
2. 再按任务读取具体服务文档。
3. 涉及部署、改配置、排障时，优先结合对应服务的 systemd 单元、配置文件和公开入口一起看。

当前纳入的个人项目服务：
- `01-hermes-gateway.md`
- `03-radicale-caldav.md`
- `04-ossfs-obsidian-vault.md`
- `05-home-status-portal.md`
- `06-study-progress-dashboard.md`
- `07-calendar-subscription.md`

文档原则：
- 只写稳定、跨会话有价值的信息。
- 优先写入口、用途、依赖、关键路径、常见误区。
- 遇到新服务或架构变化，应同步补充本目录。
