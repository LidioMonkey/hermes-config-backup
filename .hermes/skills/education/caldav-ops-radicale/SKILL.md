---
name: caldav-ops-radicale
description: 操作 Radicale CalDAV 的实用 skill，用于写入、查询、删除考研日历事件与待办。
---

# CalDAV 操作实用手册

这个 skill 只负责 **CalDAV 本身的操作方法**，不负责学习计划判断或滚动排程策略。

## 当前环境

- Radicale 入口：`https://hyh36.xyz/dav/`
- 凭据文件：`/root/.hermes/radicale_credentials.txt`
- 日历集合：`AE7CD2A2-1C55-4492-AE78-3E20F2ACA3D9`（显示名“日历”）
- 待办默认父目录：`/dav/mdoctor/`
- 待办集合命名规范：每次写待办时，为“要完成待办的那个日期”创建或复用一个独立集合，集合名与显示名都用 `YYYY-MM-DD`
- 本地计划笔记常见路径：`/data/obsidian-vault/备考规划/22408-全周期备考计划.md`

## 用户固定约束（必须优先执行）

- 待办必须拆成**多条独立 VTODO**，不要把一天所有事项塞进一个总待办
- 每一天必须对应一个独立待办列表/独立集合，集合名直接用该日 `YYYY-MM-DD`
- 某一天的全部具体任务都写进该日期对应列表；该列表下只放这一天的任务，不往别的日期集合里混写
- 待办只更新目标那 **1 天**；当前默认是“只更新明天”
- 每条 VTODO 标题只写任务内容本身，不加日期前缀，不加时间前缀
- 待办描述保持简短；如果用户没要求具体钟点，优先使用不带时刻的日期型 `DUE;VALUE=DATE`
- 日历日程按滚动方式更新到**本周末**
- 若用户要求细化到时间段，按 `09:00-12:00 / 14:00-18:00 / 20:00-22:30` 拆分事件
- 长期学习规划必须包含政治，待办中也要保留政治的合理轻量任务

## 适用场景

- 查询当前 CalDAV 下有哪些集合
- 写入 VEVENT 到手机日历
- 写入 VTODO 到考研待办
- 枚举未来条目，准备删除或重写
- 删除指定日期或指定摘要的旧日程，避免重复

## 重要结论

1. `add-m-reminder.py` 的 `--collection` 必须传**集合名**，例如 `2026-06-18`
2. 不要传完整路径 `'/dav/mdoctor/2026-06-18/'`，否则可能返回 `403 Forbidden`
3. 每次写待办前，先检查目标日期对应的独立集合是否存在；不存在就先创建该集合，集合名和 `displayname` 都用目标日期 `YYYY-MM-DD`
- 写入日历 VEVENT 时，`SUMMARY` 默认直接写**学习内容本身**，不要写泛化标题（如“考研日程｜周四上午｜数学二”）
- 如果用户要求只保留某一天的日程，先枚举并删除集合内旧 VEVENT，再只重建该日事件
- 若用户要求细化到时间段，建议按 `09:00-12:00 / 14:00-18:00 / 20:00-22:30` 拆成 3 条事件

推荐标题示例：
- `矩阵对角化例题与特征值复盘`
- `Cache映射与流水线基础`
- `英语阅读1篇+单词复盘+政治预热`


## 一、发现集合

先用 PROPFIND 列出用户下的集合，确认真实 collection 名：

```python
import urllib.request, base64, pathlib
creds = {}
for line in pathlib.Path('/root/.hermes/radicale_credentials.txt').read_text().splitlines():
    if '=' in line:
        k, v = line.split('=', 1)
        creds[k.strip()] = v.strip()
url = creds['server'].rstrip('/') + '/' + creds['username'] + '/'
body = '''<?xml version="1.0" encoding="utf-8" ?>
<D:propfind xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:prop><D:displayname /><D:resourcetype /></D:prop>
</D:propfind>'''.encode()
req = urllib.request.Request(url, data=body, method='PROPFIND')
req.add_header('Depth', '1')
req.add_header('Content-Type', 'application/xml; charset=utf-8')
req.add_header('Authorization', 'Basic ' + base64.b64encode(f"{creds['username']}:{creds['password']}".encode()).decode())
with urllib.request.urlopen(req, timeout=20) as resp:
    print(resp.status)
    print(resp.read().decode())
```

当前已确认：
- 日历集合：`AE7CD2A2-1C55-4492-AE78-3E20F2ACA3D9`
- 待办集合不再固定为单一 `kaoyan-todos`
- 新规则：按目标日期创建独立待办集合，例如 `2026-06-18`、`2026-06-19`

## 二、写入待办 VTODO

用户当前约束（写待办时必须遵守）：
- 每次生成待办时，不再复用统一的 `kaoyan-todos`，而是为“要完成待办的那个日期”创建或复用一个**独立待办集合**
- 集合名直接用日期 `YYYY-MM-DD`，`displayname` 也用同一日期；手机端看到的就是该日期列表
- 如果目标日期集合不存在，先创建集合，再往这个集合里写 VTODO
- 每条 VTODO 的标题**直接写任务内容本身**，不要再写“06-18｜数学：...”这类前缀，也不要在标题里带时间
- 用户当前偏好格式：待办显示尽量仿照其手动改过的“错题整理”那条，标题只保留任务名本身，简洁显示
- 待办要拆成**多条独立 VTODO**，不要把一天所有事项塞进一个总待办
- 某一天的全部具体任务都写进该日期对应的独立集合，不往别的日期集合里混写
- VTODO 只更新目标那 1 天；当前默认按“明天”执行，不要一次性重写整周待办
- 描述里只写简短任务说明或补充要求，不强制写时间；若用户偏好纯任务清单风格，可直接使用不含时间的日期型 `DUE;VALUE=DATE`
- 长期计划与滚动任务里要保留政治，不可遗漏；但在当前阶段保持轻量可执行

推荐标题风格（标题只写任务内容）：
- `矩阵对角化例题 + 特征值复盘`
- `计组 Cache 映射 + 流水线基础`
- `阅读 1 篇 + 单词复盘`
- `政治预热 30 分钟`

固定分类规则：
- 数学：优先写当天主线章节 / 题型 / 薄弱点
- 408：优先写 1 个主线科目与 1 个核心知识点，不要混成泛泛描述
- 英语：默认保留轻量不断线任务，如阅读 / 单词 / 长难句
- 政治：现阶段以预热型任务为主，控制在轻量可执行范围

创建目标日期独立集合的推荐方法：

```python
import base64, pathlib, urllib.request
creds = {}
for line in pathlib.Path('/root/.hermes/radicale_credentials.txt').read_text().splitlines():
    if '=' in line:
        k, v = line.split('=', 1)
        creds[k.strip()] = v.strip()
base = creds['server'].rstrip('/')
user = creds['username']
password = creds['password']
collection = '2026-06-18'
url = f'{base}/{user}/{collection}/'
body = '''<?xml version="1.0" encoding="utf-8" ?>
<D:mkcol xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
  <D:set>
    <D:prop>
      <D:resourcetype><D:collection/><C:calendar/></D:resourcetype>
      <D:displayname>2026-06-18</D:displayname>
      <C:supported-calendar-component-set><C:comp name="VTODO"/></C:supported-calendar-component-set>
    </D:prop>
  </D:set>
</D:mkcol>'''.encode()
req = urllib.request.Request(url, data=body, method='MKCALENDAR')
req.add_header('Content-Type', 'application/xml; charset=utf-8')
req.add_header('Authorization', 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode())
with urllib.request.urlopen(req, timeout=20) as resp:
    print(resp.status)
```

集合创建成功后，再把 `--collection` 传成目标日期：

```bash
python3 /usr/local/bin/add-m-reminder.py \
  --title '矩阵对角化例题与特征值复盘' \
  --due '2026-06-18' \
  --description '完成对角化模板题 2-3 题，并整理易错条件。' \
  --collection '2026-06-18'
```

同一天如果有 3 项任务，就连续创建 3 条 VTODO，例如：

```bash
python3 /usr/local/bin/add-m-reminder.py --title '矩阵对角化例题与特征值复盘' --due '2026-06-18' --description '完成对角化模板题 2-3 题，并整理易错条件。' --collection '2026-06-18'
python3 /usr/local/bin/add-m-reminder.py --title '计组 Cache 映射整理' --due '2026-06-18' --description '梳理直接映射、组相联、全相联三种方式。' --collection '2026-06-18'
python3 /usr/local/bin/add-m-reminder.py --title '英语阅读 + 单词复盘' --due '2026-06-18' --description '完成 1 篇阅读并复盘生词。' --collection '2026-06-18'
```

注意：
- `--collection` 必须是目标日期对应的集合名，例如 `2026-06-18`
- 如果该日期集合还不存在，先用 `MKCALENDAR` 创建
- `--due` 推荐优先只传日期 `YYYY-MM-DD`，生成不带具体时刻的本日待办；只有用户明确要时间时才传 `YYYY-MM-DD HH:MM`
- 成功时通常返回 `created status=201 ...`

## 三、写入日历 VEVENT

推荐用 Python 直接 `PUT` 全天事件：

```python
import base64, datetime as dt, pathlib, secrets, urllib.parse, urllib.request
creds = {}
for line in pathlib.Path('/root/.hermes/radicale_credentials.txt').read_text().splitlines():
    if '=' in line:
        k, v = line.split('=', 1)
        creds[k.strip()] = v.strip()
base = creds['server'].rstrip('/')
user = creds['username']
password = creds['password']
collection = 'AE7CD2A2-1C55-4492-AE78-3E20F2ACA3D9'
start = dt.date(2026, 6, 18)
end = start + dt.timedelta(days=1)
uid = f'event-{start.strftime("%Y%m%d")}-{secrets.token_hex(4)}@hyh36.xyz'
now = dt.datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
body = '\r\n'.join([
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//Hermes//CalDAV//CN',
    'BEGIN:VEVENT',
    f'UID:{uid}',
    f'DTSTAMP:{now}',
    f'CREATED:{now}',
    f'LAST-MODIFIED:{now}',
    f'DTSTART;VALUE=DATE:{start.strftime("%Y%m%d")}',
    f'DTEND;VALUE=DATE:{end.strftime("%Y%m%d")}',
    'SUMMARY:考研日程｜周四目标',
    'DESCRIPTION:线代进入矩阵对角化；计组梳理 Cache/主存/虚存关系；OS 进程线程入门。',
    'END:VEVENT',
    'END:VCALENDAR',
    ''
])
req = urllib.request.Request(
    f"{base}/{urllib.parse.quote(user)}/{urllib.parse.quote(collection)}/{urllib.parse.quote(uid)}.ics",
    data=body.encode('utf-8'),
    method='PUT'
)
req.add_header('Content-Type', 'text/calendar; charset=utf-8')
req.add_header('Authorization', 'Basic ' + base64.b64encode(f'{user}:{password}'.encode()).decode())
with urllib.request.urlopen(req, timeout=20) as resp:
    print(resp.status)
```

## 四、枚举集合内条目

需要重写未来条目前，先枚举已有 `.ics`：

- 用 PROPFIND 获取集合下的 href 列表
- 按日期、`SUMMARY`、`UID` 识别哪些是旧计划
- 适合删除重复日程前做检查

示例思路：对集合 URL 发 `PROPFIND Depth: 1`，读取返回 XML 中的 `href`

## 五、删除旧条目

如果要删除旧事件/旧待办，直接对条目 href 发 `DELETE`：

```python
import base64, pathlib, urllib.request
creds = {}
for line in pathlib.Path('/root/.hermes/radicale_credentials.txt').read_text().splitlines():
    if '=' in line:
        k, v = line.split('=', 1)
        creds[k.strip()] = v.strip()
url = 'https://hyh36.xyz/dav/mdoctor/kaoyan-todos/todo-202606182200-xxxx@hyh36.xyz.ics'
req = urllib.request.Request(url, method='DELETE')
req.add_header('Authorization', 'Basic ' + base64.b64encode(f"{creds['username']}:{creds['password']}".encode()).decode())
with urllib.request.urlopen(req, timeout=20) as resp:
    print(resp.status)
```

常见删除策略：
- 删除某日期之后的旧计划
- 删除 `SUMMARY` 以 `考研日程｜` 开头的重复事件
- 删除 `SUMMARY` 以 `周X待办｜` 开头的旧待办

## 六、验证步骤

1. 先 PROPFIND 确认集合存在
2. 执行 `PUT` / `DELETE`
3. 检查 HTTP 状态码
4. 如需二次确认，再次 PROPFIND 看 href 是否新增或消失
5. 提醒用户手机端手动下拉同步

## 常见故障

- `403 Forbidden`：多半是把 `--collection` 传成完整路径了
- `401 Unauthorized`：凭据错误或凭据文件已变
- 写入成功但手机没显示：客户端同步延迟
- 同一天重复多条：删除旧条目前没先枚举

## 边界说明

- 这个 skill 只教你“怎么操作 CalDAV”
- 学习计划怎么排、怎么根据完成情况滚动调整，统一放在 `study-tracker-408` 里处理
