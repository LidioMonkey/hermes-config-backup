#!/usr/bin/env python3
"""
生成明日任务并写入 CalDAV 的一键脚本
用法: python3 generate_and_sync.py <today_json> <date>
  today_json: 今天完成情况的JSON
  date: 明天日期 YYYYMMDD
"""

import json
import sys
import subprocess
import os
from datetime import date, datetime, timedelta

# Lidio 的固定作息框架
SCHEDULE = {
    "morning": {"label": "上午", "start": "0900", "end": "1200", "hours": 3},
    "afternoon": {"label": "下午", "start": "1400", "end": "1800", "hours": 4},
    "evening": {"label": "晚间", "start": "2000", "end": "2200", "hours": 2},
}
TOTAL_AVAILABLE = 9  # 9小时

def load_today_feedback(json_str):
    """解析今天的完成反馈"""
    return json.loads(json_str)

def generate_tasks(today_feedback, target_date: date, weekday: int):
    """
    根据今天反馈 + 周计划 + 资料库生成明天的任务
    返回 {tasks: [...], todos: [...]}
    """
    # === 默认下周计划基线（6月22日-28日周计划）===
    # 这里硬编码当前阶段的核心推进逻辑，后续可改为读文件
    
    weekday_names = ["周一","周二","周三","周四","周五","周六","周日"]
    wd_name = weekday_names[weekday]
    
    tasks = []
    todos = []
    
    # === 根据今天反馈动态调整 ===
    unfinished = today_feedback.get("unfinished", [])
    weak_points = today_feedback.get("weak_points", "")
    completed_ratio = today_feedback.get("completed_ratio", 0.7)
    
    # 未完成任务顺延优先级标记
    carry_over = len(unfinished) > 0
    
    # === 生成明日任务 ===
    # 上午3h — 主攻数学/硬核内容
    # 下午4h — 主攻408
    # 晚间2h — 英语+政治+复盘
    
    # 上午：数学主攻（高数/线代交替）
    morning_tasks = [
        {
            "summary": "线代·矩阵对角化与二次型",
            "start": "0900",
            "end": "1030",
            "desc": "李永乐基础篇 矩阵对角化例题+推论整理"
        },
        {
            "summary": "高数·660题启动",
            "start": "1030",
            "end": "1200",
            "desc": "660题 高数部分 每天10题起步"
        }
    ]
    
    # 下午：408分批 
    afternoon_tasks = [
        {
            "summary": "计组·指令系统收尾+CPU数据通路",
            "start": "1400",
            "end": "1530",
            "desc": "王道书 指令系统课后题清尾 → CPU章节推进"
        },
        {
            "summary": "数据结构·排序完结",
            "start": "1530",
            "end": "1700",
            "desc": "闲鱼老师排序网课剩余+王道课后选择题1-20"
        },
        {
            "summary": "OS启动·操作系统概述",
            "start": "1700",
            "end": "1800",
            "desc": "王道书 第1章 通读+课后选择题预热"
        }
    ]
    
    # 晚间：英语+政治+复盘
    evening_tasks = [
        {
            "summary": "英语·不背单词二刷150词",
            "start": "2000",
            "end": "2100",
            "desc": "红宝书二刷150词+复习旧词"
        },
        {
            "summary": "政治预热·马原导学",
            "start": "2100",
            "end": "2130",
            "desc": "原配教材 马原第一章 框架通读"
        },
        {
            "summary": "复盘·今日错题整理",
            "start": "2130",
            "end": "2200",
            "desc": "整理全天错题、标记薄弱点"
        }
    ]
    
    # 如果有未完成任务，插入到对应时段
    if carry_over:
        for uf in unfinished:
            if "线代" in uf or "特征值" in uf or "对角化" in uf:
                morning_tasks.insert(0, {
                    "summary": f"【补】{uf}",
                    "start": "0900",
                    "end": "1000",
                    "desc": "未完成任务的优先补做"
                })
            elif "计组" in uf or "Cache" in uf or "流水线" in uf:
                afternoon_tasks.insert(0, {
                    "summary": f"【补】{uf}",
                    "start": "1400",
                    "end": "1500",
                    "desc": "未完成任务的优先补做"
                })
            elif "数据结构" in uf or "排序" in uf or "B树" in uf:
                afternoon_tasks.insert(0 if not any("【补】" in t["summary"] for t in afternoon_tasks) else 1, {
                    "summary": f"【补】{uf}",
                    "start": "1530",
                    "end": "1630",
                    "desc": "未完成任务的优先补做"
                })
    
    tasks = morning_tasks + afternoon_tasks + evening_tasks
    
    # 待办项
    todos = [
        {"summary": "今日任务总复盘", "desc": "检查所有任务完成情况，记录薄弱点"},
        {"summary": "错题整理", "desc": "整理当天各科错题到错题本"},
    ]
    
    # 如果今天有反馈薄弱点，加一个针对性待办
    if weak_points:
        todos.append({"summary": f"弱项突破·{weak_points[:20]}", "desc": f"针对薄弱点{weak_points}做专项练习"})
    
    return {"tasks": tasks, "todos": todos}

def main():
    if len(sys.argv) < 3:
        print(json.dumps({"error": "Usage: generate_and_sync.py <today_json> <tomorrow_YYYYMMDD>"}, ensure_ascii=False))
        sys.exit(1)
    
    today_json = sys.argv[1]
    tomorrow_str = sys.argv[2]
    
    try:
        today_data = json.loads(today_json)
    except:
        today_data = {"unfinished": [], "weak_points": "", "completed_ratio": 0.7}
    
    tomorrow_date = datetime.strptime(tomorrow_str, "%Y%m%d").date()
    weekday = tomorrow_date.weekday()  # 0=周一
    
    result = generate_tasks(today_data, tomorrow_date, weekday)
    
    # 输出两个东西：任务清单(给人看的) 和 同步用的JSON
    output = {
        "date": tomorrow_str,
        "weekday": ["周一","周二","周三","周四","周五","周六","周日"][weekday],
        "tasks": result["tasks"],
        "todos": result["todos"],
        "hours_sum": sum(
            (int(t["end"][:2])*60+int(t["end"][2:]) - int(t["start"][:2])*60-int(t["start"][2:]))/60 
            for t in result["tasks"]
        )
    }
    
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
