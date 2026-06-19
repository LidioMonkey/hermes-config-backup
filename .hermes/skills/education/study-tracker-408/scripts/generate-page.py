#!/usr/bin/env python3
"""
408考研学习进度页面生成器
被 study-tracker-408 skill 调用，生成可视化进度页面。
"""

import json
import os
import sys
from datetime import datetime

OUTPUT_DIR = "/data/obsidian-vault/.study-tracker"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "index.html")
BACKUP_DIR = os.path.join(OUTPUT_DIR, "backups")

def load_data():
    """从 stdin 或文件读取进度数据"""
    if not sys.stdin.isatty():
        return json.loads(sys.stdin.read())
    # 默认示例数据（22408 数学二，不考概率论）
    return {
        "user": {"name": "同学", "status": "全职", "daily_hours": 8, "target": "985", "exam": "22408"},
        "progress": {
            "数学（数二）": {
                "高等数学": {"progress": 65, "chapter": "已完成基础阶段", "mastery": "中等", "weakness": []},
                "线性代数": {"progress": 55, "chapter": "特征值与特征向量", "mastery": "中等", "weakness": ["矩阵对角化"]}
            },
            "408专业课": {
                "数据结构": {"progress": 70, "chapter": "排序", "mastery": "中等", "weakness": ["B树", "关键路径"]},
                "计算机组成原理": {"progress": 30, "chapter": "刚学完指令系统", "mastery": "基础", "weakness": ["Cache映射", "流水线"]},
                "操作系统": {"progress": 15, "chapter": "进程管理", "mastery": "基础", "weakness": ["PV操作"]},
                "计算机网络": {"progress": 10, "chapter": "刚开始", "mastery": "基础", "weakness": ["子网划分", "TCP拥塞控制"]}
            }
        },
        "resources": {"数学": "李永乐", "408": "湖科大+王道书", "英语": "刘晓艳"},
        "total_progress": 30,
        "phase": "基础",
        "phase_time": "3月-6月",
        "week_goal": "线代特征值与特征向量收尾 + 开始计组存储系统",
        "updated": "2026-06-15"
    }

def calc_total(data):
    """计算加权总进度（22408：数二+408）"""
    progress = data["progress"]
    
    # 数学（数二）：高数约70%，线代约30%
    math = progress.get("数学（数二）", progress.get("数学一", {}))
    math_total = 0
    math_weight = 0
    if "高等数学" in math:
        math_total += math["高等数学"]["progress"] * 0.70
        math_weight += 0.70
    if "线性代数" in math:
        math_total += math["线性代数"]["progress"] * 0.30
        math_weight += 0.30
    
    # 408: 数据结构30%, 计组30%, OS 23.3%, 计网16.7%
    _408 = progress["408专业课"]
    _408_total = (
        _408["数据结构"]["progress"] * 0.30 +
        _408["计算机组成原理"]["progress"] * 0.30 +
        _408["操作系统"]["progress"] * 0.233 +
        _408["计算机网络"]["progress"] * 0.167
    )
    
    # 数学和408各占一半
    total = math_total * 0.5 + _408_total * 0.5
    return round(total, 1)

def mastery_color(m):
    return {"差": "#ef4444", "中等": "#f59e0b", "良好": "#22c55e", "扎实": "#06b6d4"}.get(m, "#6b7280")

def mastery_percent(m):
    return {"差": 25, "中等": 50, "良好": 75, "扎实": 100}.get(m, 0)

def gen_html(data):
    d = data
    u = d["user"]
    total = calc_total(d)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    exam_code = u.get("exam", "11408")
    
    # 构建学科卡片
    subject_cards = []
    
    for cat_name, subjects in d["progress"].items():
        for name, info in subjects.items():
            if info["progress"] == 0 and ("不考" in info["chapter"] or "无" in info.get("mastery","")):
                continue  # 跳过不考的科目
            pct = info["progress"]
            mastery = info["mastery"]
            weak = info.get("weakness", []) or []
            weak_html = "".join(f'<span class="weak-tag">{w}</span>' for w in weak) if weak else '<span class="weak-tag none">暂无</span>'
            subject_cards.append(f'''
        <div class="subject-card">
            <div class="subject-header">
                <span class="subject-name">{name}</span>
                <span class="subject-mastery" style="color:{mastery_color(mastery)}">{mastery}</span>
            </div>
            <div class="progress-bar"><div class="progress-fill" style="width:{pct}%"></div></div>
            <div class="progress-text">{pct}% · 当前：{info["chapter"]}</div>
            <div class="weakness-row">薄弱点：{weak_html}</div>
        </div>''')

    subjects_html = "\n".join(subject_cards)

    # 资源信息
    res = d.get("resources", {})
    res_html = " · ".join(f'{k}: {v}' for k, v in res.items()) if res else ""

    # 周计划
    week_plan = get_week_plan(d)

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{exam_code} 考研学习追踪器</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif; background:#f0f4f8; color:#1a202c; min-height:100vh; }}
.container {{ max-width:960px; margin:0 auto; padding:20px; }}
.header {{ background:linear-gradient(135deg,#1e40af,#3b82f6); color:#fff; border-radius:16px; padding:30px; margin-bottom:24px; text-align:center; }}
.header h1 {{ font-size:24px; margin-bottom:4px; }}
.header .exam-tag {{ display:inline-block; background:rgba(255,255,255,.2); padding:2px 12px; border-radius:12px; font-size:13px; margin-bottom:8px; }}
.header p {{ opacity:.85; font-size:14px; }}
.header .resources {{ font-size:12px; opacity:.7; margin-top:6px; }}
.stats-row {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(120px,1fr)); gap:12px; margin-bottom:24px; }}
.stat-card {{ background:#fff; border-radius:12px; padding:16px; text-align:center; box-shadow:0 1px 3px rgba(0,0,0,.08); }}
.stat-card .num {{ font-size:28px; font-weight:700; color:#1e40af; }}
.stat-card .label {{ font-size:12px; color:#64748b; margin-top:4px; }}
.phase-card {{ background:#fff; border-radius:12px; padding:20px; margin-bottom:24px; box-shadow:0 1px 3px rgba(0,0,0,.08); }}
.phase-card .phase-tag {{ display:inline-block; background:#1e40af; color:#fff; padding:4px 14px; border-radius:20px; font-size:13px; font-weight:600; }}
.phase-card .phase-time {{ color:#64748b; font-size:13px; margin-left:8px; }}
.phase-card .week-goal {{ margin-top:10px; font-size:14px; color:#334155; }}
.phase-card .week-goal strong {{ color:#1e40af; }}
.section-title {{ font-size:18px; font-weight:600; color:#1e293b; margin:20px 0 12px; display:flex; align-items:center; gap:8px; }}
.section-title .badge {{ background:#e2e8f0; color:#475569; font-size:12px; padding:2px 10px; border-radius:10px; }}
.subjects-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:12px; margin-bottom:24px; }}
.subject-card {{ background:#fff; border-radius:12px; padding:16px; box-shadow:0 1px 3px rgba(0,0,0,.08); }}
.subject-card .subject-header {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; }}
.subject-name {{ font-weight:600; font-size:15px; color:#1e293b; }}
.subject-mastery {{ font-size:13px; font-weight:600; }}
.progress-bar {{ height:8px; background:#e2e8f0; border-radius:4px; overflow:hidden; }}
.progress-fill {{ height:100%; background:linear-gradient(90deg,#3b82f6,#6366f1); border-radius:4px; transition:width .6s ease; }}
.progress-text {{ font-size:12px; color:#64748b; margin-top:6px; }}
.weakness-row {{ margin-top:8px; font-size:12px; color:#64748b; display:flex; flex-wrap:wrap; gap:4px; align-items:center; }}
.weak-tag {{ background:#fef2f2; color:#dc2626; padding:2px 8px; border-radius:6px; font-size:11px; }}
.weak-tag.none {{ background:#f0fdf4; color:#16a34a; }}
.plan-card {{ background:#fff; border-radius:12px; padding:20px; margin-bottom:24px; box-shadow:0 1px 3px rgba(0,0,0,.08); overflow-x:auto; }}
.plan-card h3 {{ color:#1e40af; font-size:16px; margin-bottom:12px; }}
.plan-table {{ width:100%; border-collapse:collapse; font-size:13px; }}
.plan-table th {{ background:#1e40af; color:#fff; padding:10px 12px; text-align:left; font-weight:500; }}
.plan-table td {{ padding:10px 12px; border-bottom:1px solid #e2e8f0; vertical-align:top; }}
.plan-table tr:last-child td {{ border-bottom:none; }}
.plan-table .day {{ font-weight:600; color:#1e40af; width:70px; }}
.plan-table .tag-math {{ display:inline-block; background:#dbeafe; color:#1e40af; padding:1px 8px; border-radius:4px; font-size:11px; margin-right:4px; }}
.plan-table .tag-408 {{ display:inline-block; background:#ede9fe; color:#6d28d9; padding:1px 8px; border-radius:4px; font-size:11px; margin-right:4px; }}
.plan-table .tag-eng {{ display:inline-block; background:#fce7f3; color:#be185d; padding:1px 8px; border-radius:4px; font-size:11px; margin-right:4px; }}
.advice-card {{ background:linear-gradient(135deg,#faf5ff,#f3e8ff); border-radius:12px; padding:20px; margin-bottom:24px; box-shadow:0 1px 3px rgba(0,0,0,.08); }}
.advice-card h3 {{ color:#7c3aed; font-size:15px; margin-bottom:8px; }}
.advice-card ul {{ padding-left:18px; font-size:13px; color:#4a1942; }}
.advice-card li {{ margin-bottom:4px; }}
.footer {{ text-align:center; color:#94a3b8; font-size:12px; padding:20px 0; }}
@media (max-width:600px) {{
    .header {{ padding:20px; }}
    .header h1 {{ font-size:20px; }}
    .stats-row {{ grid-template-columns:repeat(2,1fr); }}
    .subjects-grid {{ grid-template-columns:1fr; }}
    .plan-table {{ font-size:12px; }}
    .plan-table th, .plan-table td {{ padding:8px; }}
}}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <div class="exam-tag">{exam_code}</div>
        <h1>📚 考研学习追踪器</h1>
        <p>{u["name"]} · {u.get("status","备考中")} · 目标{u.get("target","")}</p>
        {f'<div class="resources">📖 {res_html}</div>' if res_html else ''}
    </div>

    <div class="stats-row">
        <div class="stat-card"><div class="num">{total}%</div><div class="label">总进度</div></div>
        <div class="stat-card"><div class="num">{d["phase"]}</div><div class="label">当前阶段</div></div>
        <div class="stat-card"><div class="num">{d["phase_time"]}</div><div class="label">阶段时间</div></div>
        <div class="stat-card"><div class="num">{now[:10]}</div><div class="label">上次更新</div></div>
    </div>

    <div class="phase-card">
        <span class="phase-tag">{d["phase"]}阶段</span>
        <span class="phase-time">{d["phase_time"]}</span>
        <div class="week-goal">🎯 <strong>本周目标：</strong>{d["week_goal"]}</div>
    </div>

    <div class="section-title">
        📖 各科进度 <span class="badge">数学二 + 408</span>
    </div>
    <div class="subjects-grid">{subjects_html}</div>

    <div class="section-title">📅 本周计划（{get_week_range()}）</div>
    <div class="plan-card">{week_plan}</div>

    <div class="advice-card">
        <h3>💡 阶段性建议</h3>
        <ul>
            {"".join(f"<li>{a}</li>" for a in get_advice(d, total))}
        </ul>
    </div>

    <div class="footer">
        由 Hermes Agent · study-tracker-408 skill 自动生成 · {now}
    </div>
</div>
</body>
</html>'''
    return html

def get_advice(data, total):
    advices = []
    phase = data["phase"]
    
    if phase == "基础":
        advices.append("基础阶段重点是理解概念，不要贪快。每章学完做对应的王道选择题。")
        advices.append("数学二高数占大头（约70%），线代约30%。线代跟李永乐走完一轮后及时做题巩固。")
        advices.append("计组和数据结构是408的大头（各30%），投入时间要对齐分值权重。")
    elif phase == "强化":
        advices.append("强化阶段大量刷题！王道书的大题和综合题都要做。")
        advices.append("建立知识框架，把前后章节串联起来（如计组的Cache和OS的虚拟内存是联动的）。")
        advices.append("开始整理错题本，标记薄弱点重点突破。")
    elif phase == "真题":
        advices.append("真题至少刷两遍！第一遍限时模拟，第二遍侧重查漏补缺。")
        advices.append("408真题要严格按150分钟限时，培养做题节奏。")
        advices.append("分析每道错题的根本原因：是概念不清还是方法不熟。")
    elif phase == "冲刺":
        advices.append("冲刺阶段回归基础，翻看错题本和知识框架图。")
        advices.append("408要背诵常考概念辨析（如各种排序对比、Cache映射方式）。")
        advices.append("调整作息，保证考试时间段的状态最佳。")
    
    # 检查薄弱点
    weak_count = sum(1 for cat in data["progress"].values() for sub in cat.values() if sub.get("weakness"))
    if weak_count > 4:
        advices.append(f"你有{weak_count}个科目有薄弱点记录，建议每周集中攻克1-2个薄弱点。")
    
    if total < 20:
        advices.append("目前进度偏慢，建议适当增加每日学习时间或提高效率。")
    elif total < 50:
        advices.append("进度正常，保持节奏。注意分配好数学和408的时间。")
    else:
        advices.append("进度不错！继续保持，冲刺阶段会更有底气。")
    
    return advices

def get_week_range():
    """获取本周的日期范围"""
    from datetime import timedelta
    today = datetime.now()
    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)
    return f"{monday.strftime('%m/%d')}-{sunday.strftime('%m/%d')}"

def get_week_plan(data):
    """根据进度生成本周计划表"""
    phase = data["phase"]
    plan = {
        "周一": [],
        "周二": [],
        "周三": [],
        "周四": [],
        "周五": [],
        "周六": [],
        "周日": []
    }
    
    if phase == "基础":
        plan["周一"] = ["<span class='tag-math'>📐 数二</span> 线代：特征值与特征向量收尾（李永乐）", "<span class='tag-408'>🖥️ 408</span> 计组：开始存储系统-Cache映射", "<span class='tag-eng'>📝 英语</span> 刘晓艳长难句1h"]
        plan["周二"] = ["<span class='tag-math'>📐 数二</span> 线代练习题+错题回顾", "<span class='tag-408'>🖥️ 408</span> 计组：Cache与主存映射方式", "<span class='tag-eng'>📝 英语</span> 阅读精读1篇"]
        plan["周三"] = ["<span class='tag-math'>📐 数二</span> 线代：二次型开始", "<span class='tag-408'>🖥️ 408</span> 计组：虚拟存储器+TLB", "<span class='tag-408'>🖥️ 408</span> 数据结构：排序算法复习"]
        plan["周四"] = ["<span class='tag-math'>📐 数二</span> 线代：二次型+正定矩阵", "<span class='tag-408'>🖥️ 408</span> 计组：CPU数据通路", "<span class='tag-eng'>📝 英语</span> 词汇背诵+阅读1篇"]
        plan["周五"] = ["<span class='tag-math'>📐 数二</span> 线代：整章回顾+习题", "<span class='tag-408'>🖥️ 408</span> OS：进程同步-PV操作经典问题", "<span class='tag-408'>🖥️ 408</span> 计网：湖科大视频+王道课后题"]
        plan["周六"] = ["<span class='tag-math'>📐 数二</span> 高数：回顾薄弱点+刷题", "<span class='tag-408'>🖥️ 408</span> 计组：流水线基础+冲突处理", "<span class='tag-eng'>📝 英语</span> 刘晓艳语法+翻译练习"]
        plan["周日"] = ["🔄 本周复盘+错题整理", "📋 优化下周计划", "💪 适当休息，保持状态"]
    else:
        # 其他阶段的默认计划
        for day in plan:
            plan[day] = ["📚 按复习计划推进"]
    
    rows = ""
    for day, tasks in plan.items():
        tasks_html = "<br>".join(tasks)
        rows += f"<tr><td class='day'>{day}</td><td>{tasks_html}</td></tr>"
    
    return f'''<table class="plan-table">
<thead><tr><th style="width:70px">星期</th><th>学习任务</th></tr></thead>
<tbody>{rows}</tbody>
</table>'''

def backup_old():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if os.path.exists(OUTPUT_FILE):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        import shutil
        shutil.copy2(OUTPUT_FILE, os.path.join(BACKUP_DIR, f"index_{ts}.html"))

def main():
    data = load_data()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    backup_old()
    
    # 计算总进度并更新
    data["total_progress"] = calc_total(data)
    data["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    html = gen_html(data)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"✅ 页面已生成：{OUTPUT_FILE}")
    print(f"📊 总进度：{data['total_progress']}%")
    print(f"🔗 访问地址：http://60.205.183.135:8765")

if __name__ == "__main__":
    main()
