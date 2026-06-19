# 写入笔记库（hyh-note / ossfs）

> 当用户**显式要求**把内容做成笔记/收错题/存入考研库时，执行本文流程。
> 普通问答、解题、诊断**不**主动建笔记；只有用户开口才写。

## 2. 笔记库位置

- 笔记库名：**hyh-note**（阿里云 OSS bucket 名）
- 本地挂载路径：**`/data/obsidian-vault/`**
- OSS 挂载方式：ossfs，bucket `hyh-note`，阿里云北京区域，systemd 服务 `ossfs-hyh-note.service` 开机自启
- 文件变更会通过 ossfs 自动同步到 OSS
- 所有笔记操作直接读写 `/data/obsidian-vault/` 下的文件
- CLI 工具 `hyh-note`：创建/读取/列出/搜索/备份/状态

## 3. 推荐写入方式：hyh-note CLI

自定义 CLI 工具，安装在 `/usr/local/bin/hyh-note`，直接操作笔记库。

```
hyh-note create <路径> [--title TITLE] [--subject SUBJECT] [--type TYPE] [--status STATUS]
hyh-note read <路径>
hyh-note list [--subject SUBJECT] [--type TYPE]
hyh-note search <关键词>
hyh-note backup
hyh-note status
```

### 写入步骤（推荐）

1. **先用 Write 工具**把完整笔记写到临时文件（如 `/tmp/note.md`），避免 shell 字符串转义问题
2. **备份：** `hyh-note backup`
3. **写入：** `cp /tmp/note.md "/data/obsidian-vault/<科目目录>/<文件名>.md"`
4. **确认：** `hyh-note read "<科目目录>/<文件名>.md"` 检查内容

> 注意：写入前一定要先 `hyh-note backup`。如果笔记内容不长且不含复杂 LaTeX，也可以直接用 `hyh-note create` 命令创建。

### 备选：直接文件操作

如果不想用 CLI，直接用 Write 工具写文件到 `/data/obsidian-vault/` 下对应目录也行（会自动同步）。

## 4. 备份机制

每次写入前先执行 `hyh-note backup`，保留最近 3 个滚动版本（.backups/01, 02, 03）。

手动回退：
```bash
ls -la /data/obsidian-vault/.backups/
cat /data/obsidian-vault/.backups/01/TIMESTAMP 2>/dev/null
rsync -a /data/obsidian-vault/.backups/02/ /data/obsidian-vault/
```

## 5. 文件夹结构

| 内容 | 目录 |
|---|---|
| 数据结构 | `01-数据结构/` |
| 计算机组成原理 | `02-计算机组成原理/` |
| 操作系统 | `03-操作系统/` |
| 计算机网络 | `04-计算机网络/` |
| 数学 | 查看库内目录结构 |

注：当前笔记库实际使用数字前缀目录（01-、02-...），不是标准的 `10_数学/` 结构。
