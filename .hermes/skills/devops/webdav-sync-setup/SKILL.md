---
name: webdav-sync-setup
description: 在 Linux 服务器上配置 WebDAV（坚果云等）挂载及双向同步管理脚本
category: devops
trigger: 用户需要在服务器上挂载 WebDAV 服务（如坚果云）并同步本地与云端文件
---

# WebDAV 挂载与同步配置

在 Linux 服务器上配置 WebDAV（如坚果云）挂载，并创建管理脚本实现双向同步。

## 前置条件

- `davfs2` 已安装（`apt install davfs2`）
- 拥有 WebDAV 账号密码（坚果云需使用「应用密码」而非登录密码）

## 步骤

### 1. 配置认证信息

```bash
mkdir -p ~/.davfs2
echo "https://dav.jianguoyun.com/dav 用户名 密码" > ~/.davfs2/secrets
chmod 600 ~/.davfs2/secrets
```

> ⚠️ **密码注意**：密码是**应用密码**，坚果云在「安全 → 应用密码」生成。不要用登录密码。

### 2. 挂载测试

```bash
sudo mkdir -p /mnt/jianguoyun
sudo mount -t davfs https://dav.jianguoyun.com/dav /mnt/jianguoyun
ls /mnt/jianguoyun/
```

### 3. 配置 fstab 自动挂载

```bash
echo "https://dav.jianguoyun.com/dav /mnt/jianguoyun davfs rw,user,noauto 0 0" | sudo tee -a /etc/fstab
```

> 使用 `noauto` 避免开机自动挂载（WebDAV 需要网络，开机时网络可能未就绪）

### 4. 创建管理脚本 `/usr/local/bin/ccswitch-sync`

```bash
#!/bin/bash
# WebDAV 同步管理脚本
# 用法: script_name {mount|umount|pull|push|status}

MOUNT_POINT="/mnt/jianguoyun"
LOCAL_DIR="/root/local-data-dir"
REMOTE_DIR="$MOUNT_POINT/remote-path"

mount_dav() { ... }
umount_dav() { ... }
sync_from_cloud() {
    mount_dav
    rsync -av --delete "$REMOTE_DIR/" "$LOCAL_DIR/"
}
sync_to_cloud() {
    mount_dav
    rsync -av --delete "$LOCAL_DIR/" "$REMOTE_DIR/"
}
```

核心命令：`rsync -av --delete` 实现镜像同步。

### 5. 赋予执行权限

```bash
chmod +x /usr/local/bin/ccswitch-sync
```

## 关键约定

| 字段 | 值 |
|---|---|
| WebDAV 默认地址 | `https://dav.jianguoyun.com/dav` |
| 挂载点 | `/mnt/jianguoyun` |
| 认证文件 | `~/.davfs2/secrets`（权限 600） |
| 同步工具 | `rsync -av --delete` |

## 陷阱

1. **密码含特殊字符**：坚果云应用密码是随机字母数字，不含特殊字符，直接写即可。如果是其他服务密码含 `#` `!` `&` 等，需用引号包裹。
2. **第一次挂载需确认证书**：首次 `mount` 可能会提示是否接受证书，用 `echo yes | sudo mount ...` 跳过，或在 `/etc/davfs2/davfs2.conf` 中设置 `trust_server_cert`。
3. **davfs2 默认锁文件**：坚果云不支持 locks，需在 `/etc/davfs2/davfs2.conf` 中设置 `use_locks 0`（Ubuntu 默认已配）。
4. **PTY 模式下读取密码**：`read -s` 在 pty 模式下可能读取为空，建议直接在命令中传入或写入文件。
5. **卸载前确保没人占用**：用 `lsof /mnt/jianguoyun` 检查后再 umount，否则可能报 `device is busy`。
6. **重启后显示未挂载但 mount 里有记录**：如果 `mount | grep jianguoyun` 有记录，但 `mountpoint /mnt/jianguoyun` 或 `ls /mnt/jianguoyun` 报 `Transport endpoint is not connected`，这是 davfs/FUSE 坏挂载。修复：

```bash
umount -l /mnt/jianguoyun 2>/dev/null || true
rm -f /var/run/mount.davfs/mnt-jianguoyun.pid
mount /mnt/jianguoyun
mountpoint -q /mnt/jianguoyun
```

7. **不要依赖 rc.local 开机挂载**：`rc-local.service` 可能 inactive，WebDAV 又依赖网络。更稳方案是创建 oneshot systemd 服务：`After=Wants=network-online.target`，脚本内 `sleep 15`，启动前先检测坏挂载并 `umount -l`，再清理 `/var/run/mount.davfs/mnt-jianguoyun.pid` 后执行 `mount /mnt/jianguoyun`。
