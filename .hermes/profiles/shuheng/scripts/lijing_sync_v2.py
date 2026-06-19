#!/usr/bin/env python3
"""
历镜·日历同步脚本 v2 — 直接写入 Radicale 文件存储
用法: python3 lijing_sync_v2.py <日期: YYYYMMDD> '<任务JSON>'

任务JSON格式:
{
  "tasks": [
    {"summary": "xxx", "start": "0900", "end": "1100", "desc": "xxx"},
    ...
  ],
  "todos": [
    {"summary": "xxx", "desc": "xxx"},
    ...
  ]
}
"""

import json
import sys
import os
import hashlib
import shutil
from datetime import datetime, date
from uuid import uuid4
from icalendar import Calendar, Event, Todo, vText

# Radicale 存储根目录
COLLECTION_ROOT = "/var/lib/radicale/collections/collection-root"
CALDAV_USER = "mdoctor"

def ensure_collection(collection_path):
    """确保集合目录存在，如果不存在则创建并初始化 .Radicale.props"""
    if os.path.exists(collection_path):
        return
    
    os.makedirs(collection_path, exist_ok=True)
    
    # 创建 .Radicale.props
    props = {
        "D:displayname": [collection_path.split("/")[-1]],
        "CS:getctag": [datetime.now().strftime("%Y%m%dT%H%M%SZ")]
    }
    
    # 写入 proppatch 所需文件
    import configparser
    props_path = os.path.join(collection_path, ".Radicale.props")
    if not os.path.exists(props_path):
        with open(props_path, "w") as f:
            f.write("")

def write_calendar_file(filepath, ical_data):
    """写入 .ics 文件到 Radicale 存储"""
    # 确保父目录存在
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    
    # 写入文件
    with open(filepath, "wb") as f:
        f.write(ical_data)
    
    # 设置权限为 radicale 用户
    try:
        shutil.chown(filepath, "radicale", "radicale")
    except:
        pass

def create_event_ical(summary, start_str, end_str, desc, target_date: date):
    """生成 VEVENT 的 .ics 内容"""
    cal = Calendar()
    cal.add('prodid', '-//Hermes//Study Plan//CN')
    cal.add('version', '2.0')
    
    uid = f"{uuid4()}@hyh36.xyz"
    
    event = Event()
    event.add('uid', uid)
    
    start_h = int(start_str[:2])
    start_m = int(start_str[2:])
    end_h = int(end_str[:2])
    end_m = int(end_str[2:])
    
    dtstart = datetime(target_date.year, target_date.month, target_date.day, start_h, start_m, 0)
    dtend = datetime(target_date.year, target_date.month, target_date.day, end_h, end_m, 0)
    
    event.add('dtstart', dtstart, parameters={'TZID': vText('Asia/Shanghai')})
    event.add('dtend', dtend, parameters={'TZID': vText('Asia/Shanghai')})
    event.add('summary', summary)
    event.add('description', desc)
    event.add('dtstamp', datetime.now())
    
    cal.add_component(event)
    return cal.to_ical(), uid

def create_todo_ical(summary, desc, target_date: date):
    """生成 VTODO 的 .ics 内容"""
    cal = Calendar()
    cal.add('prodid', '-//Hermes//MDoctor CalDAV//CN')
    cal.add('version', '2.0')
    
    todo = Todo()
    uid = f"todo-{hashlib.md5((summary + str(datetime.now())).encode()).hexdigest()[:16]}@hyh36.xyz"
    todo.add('uid', uid)
    todo.add('summary', summary)
    todo.add('description', desc)
    todo.add('dtstamp', datetime.now())
    todo.add('dtstart', target_date)
    todo.add('due', target_date)
    todo.add('priority', 5)
    todo.add('status', 'NEEDS-ACTION')
    todo.add('percent-complete', 0)
    
    cal.add_component(todo)
    return cal.to_ical(), uid

def main():
    if len(sys.argv) < 3:
        print(json.dumps({"success": False, "error": "Usage: lijing_sync_v2.py <YYYYMMDD> '<JSON>'"}, ensure_ascii=False))
        sys.exit(1)
    
    date_str = sys.argv[1]
    try:
        target_date = datetime.strptime(date_str, "%Y%m%d").date()
    except ValueError:
        print(json.dumps({"success": False, "error": f"Invalid date: {date_str}"}), ensure_ascii=False)
        sys.exit(1)
    
    try:
        data = json.loads(sys.argv[2])
    except json.JSONDecodeError as e:
        print(json.dumps({"success": False, "error": f"Invalid JSON: {e}"}), ensure_ascii=False)
        sys.exit(1)
    
    results = {"events": [], "todos": [], "errors": []}
    
    # ======== 写入日历事件 (VEVENT) ========
    events_collection = os.path.join(COLLECTION_ROOT, CALDAV_USER, "AE7CD2A2-1C55-4492-AE78-3E20F2ACA3D9")
    ensure_collection(events_collection)
    
    for task in data.get("tasks", []):
        try:
            ical_data, uid = create_event_ical(
                task["summary"],
                task["start"],
                task["end"],
                task.get("desc", ""),
                target_date
            )
            filepath = os.path.join(events_collection, f"{uid}.ics")
            write_calendar_file(filepath, ical_data)
            results["events"].append({"uid": uid, "summary": task["summary"], "file": filepath})
        except Exception as e:
            results["errors"].append({"task": task["summary"], "error": str(e)})
    
    # ======== 写入待办 (VTODO) ========
    todos_collection = os.path.join(COLLECTION_ROOT, CALDAV_USER, date_str)
    ensure_collection(todos_collection)
    
    for todo_item in data.get("todos", []):
        try:
            ical_data, uid = create_todo_ical(
                todo_item["summary"],
                todo_item.get("desc", ""),
                target_date
            )
            filepath = os.path.join(todos_collection, f"{uid}.ics")
            write_calendar_file(filepath, ical_data)
            results["todos"].append({"uid": uid, "summary": todo_item["summary"], "file": filepath})
        except Exception as e:
            results["errors"].append({"todo": todo_item["summary"], "error": str(e)})
    
    # 清理缓存（让Radicale重新读取）
    for collection_dir in [events_collection, todos_collection]:
        cache_dir = os.path.join(collection_dir, ".Radicale.cache")
        if os.path.exists(cache_dir):
            # 清除 sync-token 缓存让 Radicale 重新同步
            sync_token_dir = os.path.join(cache_dir, "sync-token")
            if os.path.exists(sync_token_dir):
                for f in os.listdir(sync_token_dir):
                    fp = os.path.join(sync_token_dir, f)
                    if os.path.isfile(fp):
                        os.remove(fp)
    
    print(json.dumps(results, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
