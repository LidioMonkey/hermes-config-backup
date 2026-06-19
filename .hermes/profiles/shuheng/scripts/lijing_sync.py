#!/usr/bin/env python3
"""
历镜·日历同步脚本 — 将每日学习任务写入 Radicale CalDAV
用法: python3 lijing_sync.py <日期: YYYYMMDD> <任务JSON>

任务JSON格式:
{
  "tasks": [
    {"summary": "线代特征值向量课后题", "start": "0900", "end": "1100", "desc": "李永乐P125-140 课后题1-20"},
    {"summary": "计组补尾巴", "start": "1400", "end": "1530", "desc": "指令系统课后题剩余3题"},
  ],
  "todos": [
    {"summary": "错题整理", "desc": "整理今日错题"},
  ]
}
"""

import sys
import json
import hashlib
import os
from datetime import datetime, date
from icalendar import Calendar, Event, Todo, Timezone, TimezoneStandard, TimezoneDaylight
from uuid import uuid4

CALDAV_USER = "mdoctor"
CALDAV_PASS = "20050426.hyh"
RADICALE_BASE = "http://127.0.0.1:5232"
CALENDAR_PATH = f"{RADICALE_BASE}/{CALDAV_USER}/AE7CD2A2-1C55-4492-AE78-3E20F2ACA3D9/"
TODO_PATH = f"{RADICALE_BASE}/{CALDAV_USER}/2026-06-17/"

def make_timezone():
    """Asia/Shanghai timezone"""
    tz = Timezone()
    tz.add('tzid', 'Asia/Shanghai')
    standard = TimezoneStandard()
    standard.add('dtstart', datetime(2000, 1, 1, 0, 0, 0))
    standard.add('rrule', {'freq': 'yearly', 'bymonth': 1})
    standard.add('tzname', 'CST')
    standard.add('tzoffsetfrom', '+0800')
    standard.add('tzoffsetto', '+0800')
    tz.add_component(standard)
    return tz

def create_event(summary, start_str, end_str, desc, target_date: date):
    """Create a VEVENT"""
    cal = Calendar()
    cal.add('prodid', '-//Hermes//Study Plan//CN')
    cal.add('version', '2.0')
    
    tz = make_timezone()
    cal.add_component(tz)
    
    event = Event()
    uid = f"{uuid4()}@hyh36.xyz"
    event.add('uid', uid)
    
    start_h = int(start_str[:2])
    start_m = int(start_str[2:])
    end_h = int(end_str[:2])
    end_m = int(end_str[2:])
    
    event.add('dtstart', datetime(target_date.year, target_date.month, target_date.day, start_h, start_m, 0, tzinfo=None))
    event.add('dtend', datetime(target_date.year, target_date.month, target_date.day, end_h, end_m, 0, tzinfo=None))
    event.add('summary', summary)
    event.add('description', desc)
    event.add('dtstamp', datetime.now())
    
    # Add VTIMEZONE reference - use TZID parameter
    from icalendar import vCalAddress, vText
    event.params['dtstart'] = {'TZID': vText('Asia/Shanghai')}
    event.params['dtend'] = {'TZID': vText('Asia/Shanghai')}
    
    cal.add_component(event)
    return cal.to_ical(), uid

def create_todo(summary, desc, target_date: date):
    """Create a VTODO"""
    cal = Calendar()
    cal.add('prodid', '-//Hermes//MDoctor CalDAV//CN')
    cal.add('version', '2.0')
    
    todo = Todo()
    uid = f"todo-{hashlib.md5(summary.encode()).hexdigest()[:16]}@hyh36.xyz"
    todo.add('uid', uid)
    todo.add('summary', summary)
    todo.add('description', desc)
    todo.add('dtstamp', datetime.now())
    todo.add('dtstart', target_date)
    todo.add('due', target_date)
    todo.add('priority', 5)
    todo.add('status', 'NEEDS-ACTION')
    
    cal.add_component(todo)
    return cal.to_ical(), uid

def put_to_radicale(url, data, uid):
    """PUT .ics file to Radicale via curl"""
    import subprocess
    ics_filename = f"{uid}.ics"
    full_url = url + ics_filename
    
    # Write temp file
    tmpfile = f"/tmp/{ics_filename}"
    with open(tmpfile, 'wb') as f:
        f.write(data)
    
    cmd = [
        'curl', '-s', '-o', '/dev/null', '-w', '%{http_code}',
        '-u', f'{CALDAV_USER}:{CALDAV_PASS}',
        '-X', 'PUT',
        '--data-binary', f'@{tmpfile}',
        '-H', 'Content-Type: text/calendar; charset=utf-8',
        full_url
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    os.remove(tmpfile)
    return result.stdout.strip()

def main():
    if len(sys.argv) < 3:
        print(json.dumps({"success": False, "error": "Usage: lijing_sync.py <YYYYMMDD> '<JSON>'"}), file=sys.stderr)
        sys.exit(1)
    
    date_str = sys.argv[1]
    try:
        target_date = datetime.strptime(date_str, "%Y%m%d").date()
    except ValueError:
        print(json.dumps({"success": False, "error": f"Invalid date: {date_str}"}), file=sys.stderr)
        sys.exit(1)
    
    try:
        data = json.loads(sys.argv[2])
    except json.JSONDecodeError as e:
        print(json.dumps({"success": False, "error": f"Invalid JSON: {e}"}), file=sys.stderr)
        sys.exit(1)
    
    results = {"events": [], "todos": [], "errors": []}
    
    # Push events
    for task in data.get("tasks", []):
        try:
            ical_data, uid = create_event(
                task["summary"],
                task["start"],
                task["end"],
                task.get("desc", ""),
                target_date
            )
            status = put_to_radicale(CALENDAR_PATH, ical_data, uid)
            results["events"].append({"uid": uid, "summary": task["summary"], "status": status})
        except Exception as e:
            results["errors"].append({"task": task["summary"], "error": str(e)})
    
    # Push todos
    for todo_item in data.get("todos", []):
        try:
            ical_data, uid = create_todo(
                todo_item["summary"],
                todo_item.get("desc", ""),
                target_date
            )
            # Todo goes to different collection
            todo_collection = f"{RADICALE_BASE}/{CALDAV_USER}/{date_str}/"
            status = put_to_radicale(todo_collection, ical_data, uid)
            results["todos"].append({"uid": uid, "summary": todo_item["summary"], "status": status})
        except Exception as e:
            results["errors"].append({"todo": todo_item["summary"], "error": str(e)})
    
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
