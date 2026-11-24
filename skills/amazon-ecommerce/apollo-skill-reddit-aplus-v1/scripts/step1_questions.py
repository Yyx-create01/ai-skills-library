#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第 1 步：Reddit 原始讨论 → 消费者问题面。

要点：用「独立文档数（问题面）」排序，而不是词频；成分词另算问题性占比。
用法：python3 scripts/step1_questions.py --demo [--out 目录] [--taxonomy config/taxonomy.json]
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402


def build_docs(posts, comments):
    docs = []
    for p in posts:
        text = " ".join([p.get("title") or "", p.get("selftext") or ""])
        docs.append({"kind": "post", "id": p.get("id"), "post_id": p.get("id"),
                     "text": text, "score": p.get("score") or 0,
                     "title": p.get("title") or ""})
    for c in comments:
        docs.append({"kind": "comment", "id": c.get("id"), "post_id": c.get("post_id"),
                     "text": c.get("body") or "", "score": c.get("score") or 0, "title": ""})
    return docs


def dedupe(docs):
    seen, kept, dropped = {}, [], []
    for d in docs:
        h = C.text_hash(d["text"])
        if not h or len(C.norm_text(d["text"])) < 4:
            continue
        if h in seen:
            dropped.append({"id": d["id"], "dup_of": seen[h], "kind": d["kind"]})
            continue
        seen[h] = d["id"]
        kept.append(d)
    return kept, dropped


def match_issue(doc_text_low, issue):
    hits = 0
    for pat in issue["patterns"]:
        hits += len(re.findall(re.escape(pat.lower()), doc_text_low))
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--out")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--taxonomy")
    a = ap.parse_args()

    inp, out = C.resolve_input(a), C.resolve_out(a)
    tax_path = a.taxonomy or os.path.join(C.CONFIG, "taxonomy.json")
    tax = C.load_json(tax_path)
    if not tax:
        print(f"[FATAL] 找不到问题面词表：{tax_path}")
        sys.exit(2)

    posts = C.load_json(os.path.join(inp, "reddit_posts.json"), [])
    comments = C.load_json(os.path.join(inp, "reddit_comments.json"), [])
    if not posts:
        print(f"[FATAL] {inp}/reddit_posts.json 为空或不存在")
        sys.exit(2)

    C.banner("1/5", f"整理消费者问题面 · 输入 {len(posts)} 帖 / {len(comments)} 评")

    docs = build_docs(posts, comments)
    raw_n = len(docs)
    docs, dropped = dedupe(docs)

    # ---- 数据规模 ----
    post_chars = sum(C.char_count(p.get("selftext")) for p in posts)
    comm_chars = sum(C.char_count(c.get("body")) for c in comments)
    title_chars = sum(C.char_count(p.get("title")) for p in posts)
    total_chars = post_chars + comm_chars + title_chars
    scale = {
        "posts": len(posts),
        "comments": len(comments),
        "text_chars": total_chars,
        "share_post_body": round(post_chars / total_chars * 100, 1) if total_chars else 0,
        "share_comment": round(comm_chars / total_chars * 100, 1) if total_chars else 0,
        "share_title": round(title_chars / total_chars * 100, 1) if total_chars else 0,
        "docs_total": raw_n,
        "docs_after_dedupe": len(docs),
        "docs_dropped": len(dropped),
    }

    # ---- 覆盖缺口 ----
    shown = [p.get("comment_total_shown") for p in posts if p.get("comment_total_shown")]
    gap = {"provided": bool(shown)}
    if shown:
        gap["shown_total"] = sum(shown)
        gap["fetched"] = len(comments)
        gap["coverage_pct"] = round(len(comments) / sum(shown) * 100, 1)
        with_c = {c.get("post_id") for c in comments}
        gap["posts_without_comments"] = sum(1 for p in posts if p.get("id") not in with_c)

    # ---- 问题面统计 ----
    issues = {i["id"]: i for i in tax["issues"]}
    rows = []
    for iid, iss in issues.items():
        doc_hits, occ, kind_split = 0, 0, {"post": 0, "comment": 0}
        for d in docs:
            low = d["text"].lower()
            h = match_issue(low, iss)
            if h:
                doc_hits += 1
                occ += h
                kind_split[d["kind"]] += 1
        rows.append({"id": iid, "name": iss["name"], "kind": iss.get("kind", "problem"),
                     "occ": occ, "docs": doc_hits,
                     "in_posts": kind_split["post"], "in_comments": kind_split["comment"]})

    problems = sorted([r for r in rows if r["kind"] in ("problem", "barrier")],
                      key=lambda r: -r["docs"])
    by_occ = sorted(problems, key=lambda r: -r["occ"])

    # ---- 成分词问题性占比 ----
    shares = []
    for iid, iss in issues.items():
        if iss.get("kind") != "ingredient_neutral" or not iss.get("pairs_with"):
            continue
        prob = next((r["docs"] for r in rows if r["id"] == iss["pairs_with"]), 0)
        neu = next((r["docs"] for r in rows if r["id"] == iid), 0)
        tot = prob + neu
        shares.append({"neutral_id": iid, "problem_id": iss["pairs_with"],
                       "problem_docs": prob, "neutral_docs": neu,
                       "problem_share_pct": round(prob / tot * 100, 1) if tot else 0})

    # ---- 购买障碍 × 问题面（张力候选）----
    barriers = [r for r in rows if r["kind"] == "barrier"]
    tense = []
    for pr in problems:
        if pr["kind"] != "problem":
            continue
        for b in barriers:
            both = 0
            for d in docs:
                low = d["text"].lower()
                if match_issue(low, issues[pr["id"]]) and match_issue(low, issues[b["id"]]):
                    both += 1
            if both:
                tense.append({"problem": pr["name"], "barrier": b["name"],
                              "docs": both,
                              "share_of_problem_pct": round(both / pr["docs"] * 100, 1)})
    tense.sort(key=lambda t: -t["docs"])
    tense = tense[:12]

    # ---- 问题面 × 问题面 交集（判断「交集人群」规模）----
    prob_issues = [r for r in problems if r["kind"] == "problem"][:6]
    overlaps = []
    for i, a1 in enumerate(prob_issues):
        for b1 in prob_issues[i + 1:]:
            both = 0
            for d in docs:
                low = d["text"].lower()
                if match_issue(low, issues[a1["id"]]) and match_issue(low, issues[b1["id"]]):
                    both += 1
            if both:
                overlaps.append({"a": a1["name"], "b": b1["name"], "docs": both,
                                 "share_of_a_pct": round(both / a1["docs"] * 100, 1),
                                 "share_of_b_pct": round(both / b1["docs"] * 100, 1)})
    overlaps.sort(key=lambda t: -t["docs"])

    result = {"input_dir": os.path.basename(os.path.normpath(inp)), "scale": scale,
              "coverage_gap": gap,
              "issues": rows, "ranking_by_docs": [r["id"] for r in problems],
              "ranking_by_occ": [r["id"] for r in by_occ],
              "ingredient_shares": shares, "tensions": tense,
              "problem_overlaps": overlaps[:12],
              "dropped_docs": dropped[:20]}
    C.dump_json(os.path.join(out, "01_questions.json"), result)

    # ---- Markdown ----
    L = []
    L.append("# 第 1 步 · 消费者问题面\n")
    L.append("> 产出的是「买家在问什么」，不是关键词表。Reddit 原话不能直接当投放词——"
             "要投必须先翻译成属性词，再回 ABA / SQP 验量。\n")

    L.append("## 一、数据规模\n")
    L.append("| 维度 | 数量 |")
    L.append("|---|---|")
    L.append(f"| 讨论帖 | {scale['posts']} 个 |")
    L.append(f"| 评论 | {scale['comments']} 条 |")
    L.append(f"| 文本总量 | 约 {total_chars:,} 字 |")
    L.append(f"| 帖文正文占比 | {scale['share_post_body']}% |")
    L.append(f"| 评论占比 | {scale['share_comment']}% |")
    L.append(f"| 标题占比 | {scale['share_title']}% |")
    L.append("")
    if scale["share_comment"] > scale["share_post_body"]:
        L.append(f"评论占 {scale['share_comment']}%，高于帖文正文。帖子负责提出问题，"
                 "评论区才包含经历、反对意见和具体细节——分析重心应放在评论。\n")

    L.append("## 二、口径与缺口\n")
    L.append(f"- 去重：原始 {raw_n} 条文档 → 去重后 {len(docs)} 条（丢弃 {len(dropped)} 条重复）。"
             "统计一律基于去重后的原文，不对不同切片求和。")
    if gap["provided"]:
        L.append(f"- 覆盖缺口：帖面显示评论合计 {gap['shown_total']} 条，实际获取 {gap['fetched']} 条，"
                 f"覆盖率 {gap['coverage_pct']}%；其中 {gap['posts_without_comments']} 个帖子未取到评论。")
        L.append("- 因此以下结论只代表**这批已获取语料**，不代表整个品类的消费者观点。")
    else:
        L.append("- 覆盖缺口：输入未提供 `comment_total_shown`，本次**无法计算覆盖率**——"
                 "交付时必须手工补上这一项，否则结论会被当成全量。")
    L.append("")

    L.append("## 三、词频 vs 问题面\n")
    L.append("同一批数据，两种尺子，排序可能不一样：\n")
    L.append("| 问题面 | 模式命中次数（词频） | 独立文档数（问题面） | 帖 / 评 |")
    L.append("|---|---|---|---|")
    for r in sorted(rows, key=lambda x: -x["docs"]):
        L.append(f"| {r['name']} | {r['occ']} | **{r['docs']}** | {r['in_posts']} / {r['in_comments']} |")
    L.append("")

    rank_docs = {r["id"]: i + 1 for i, r in enumerate(problems)}
    rank_occ = {r["id"]: i + 1 for i, r in enumerate(by_occ)}
    moved = sorted([(abs(rank_docs[i] - rank_occ[i]), i) for i in rank_docs], reverse=True)
    moved = [(d, i) for d, i in moved if d >= 2][:3]
    top_d = problems[0]["name"] if problems else "—"
    top_o = by_occ[0]["name"] if by_occ else "—"
    ingredient_ids = {x["id"] for x in tax["issues"] if x.get("kind") == "ingredient_neutral"}
    ingredient_ids |= {x.get("pairs_with") for x in tax["issues"] if x.get("pairs_with")}

    if moved:
        L.append(f"- 按词频排，第一是 **{top_o}**；按问题面排，第一是 **{top_d}**。\n")
        L.append("- 排序变动最大的几项：")
        for d, i in moved:
            L.append(f"  - {issues[i]['name']}：词频第 {rank_occ[i]} → 问题面第 {rank_docs[i]}")
        L.append("")
        L.append("词频回答的是「哪个词出现得多」，问题面回答的是「有多少条独立讨论真的在谈这件事」。"
                 "成分词会同时出现在配方对比、品牌推荐和成分表讨论里，命中次数天然偏高；"
                 "症状类问题集中在少数讨论里，但每一条都是真问题。")
        if any(i in ingredient_ids for _d, i in moved):
            L.append("本次变动的就包含成分词——如果按词频定主卖点，"
                     "会让一个「顺带提到的成分」顶到第一张图上。")
        L.append("")
    else:
        L.append("本次两种尺子排序基本一致，但仍以问题面为准："
                 "词频会放大大面积出现的普通词，掩盖讨论集中但频次低的问题。\n")

    if shares:
        L.append("### 成分词的问题性占比\n")
        L.append("| 成分 | 问题性文档 | 中性文档 | 问题性占比 |")
        L.append("|---|---|---|---|")
        for s in shares:
            pname = issues[s["problem_id"]]["name"]
            L.append(f"| {pname.split('（')[0]} | {s['problem_docs']} | {s['neutral_docs']} | "
                     f"**{s['problem_share_pct']}%** |")
        L.append("")
        # 用数据说明词频为什么误导：把中性提及也算进词频后的排名 vs 真实问题面排名
        all_occ = sorted(rows, key=lambda r: -r["occ"])
        occ_rank = {r["id"]: i + 1 for i, r in enumerate(all_occ)}
        doc_rank = {r["id"]: i + 1 for i, r in enumerate(sorted(rows, key=lambda r: -r["docs"]))}
        for s in shares:
            pid, nid = s["problem_id"], s["neutral_id"]
            po = next(r["occ"] for r in rows if r["id"] == pid)
            no = next(r["occ"] for r in rows if r["id"] == nid)
            base = issues[pid]["name"].split("（")[0]
            L.append(f"按词频看，「{base}」相关合计命中 {po + no} 次（问题性 {po} + 中性 {no}），"
                     f"在全部 {len(rows)} 个问题面里排第 {occ_rank.get(pid, '-')}；"
                     f"但真正在谈「必须避开」的独立文档只有 {s['problem_docs']} 条，"
                     f"按问题面排第 {doc_rank.get(pid, '-')}。")
            if occ_rank.get(pid, 99) < doc_rank.get(pid, 99):
                L.append("词频把它排得比问题面更高——差额正是中性提及贡献的。"
                         "同一个词，一半是「我的猫不能吃」，一半是「配方里第一位就是它」，"
                         "混在一起统计就会把中性描述算成需求。\n")
            elif occ_rank.get(pid, 99) == doc_rank.get(pid, 99):
                L.append("两个口径排名一致，说明它在讨论里是集中出现的问题，而不是顺带提及；"
                         "不过中性提及占了 "
                         f"{round(s['neutral_docs'] / max(1, s['problem_docs'] + s['neutral_docs']) * 100, 1)}%，"
                         "做卖点前仍要逐条确认语境。\n")
            else:
                L.append("问题面排名高于词频排名——讨论集中但每条的用词不多，"
                         "这类问题最容易被词频漏掉。\n")

    L.append("## 四、问题面 × 购买障碍（张力候选）\n")
    if tense:
        L.append("| 问题面 | 叠加的障碍 | 交叉文档数 | 占该问题面 |")
        L.append("|---|---|---|---|")
        for t in tense[:8]:
            L.append(f"| {t['problem']} | {t['barrier']} | {t['docs']} | {t['share_of_problem_pct']}% |")
        L.append("")
        L.append("交叉文档数小的时候，**不能**据此判断「市场空白」——交集往往是「一个小而明确的需求」，"
                 "也可能小到撑不起独立产品定位。第 2 步必须回原文找反证。\n")
    else:
        L.append("本批语料没有出现「问题面 × 购买障碍」的交叉，张力需要人工补。\n")

    L.append("## 五、问题面之间的交集\n")
    if overlaps:
        L.append("| 问题面 A | 问题面 B | 交集文档 | 占 A | 占 B |")
        L.append("|---|---|---|---|---|")
        for o in overlaps[:8]:
            L.append(f"| {o['a']} | {o['b']} | {o['docs']} | {o['share_of_a_pct']}% | {o['share_of_b_pct']}% |")
        L.append("")
        small = [o for o in overlaps if o["share_of_a_pct"] < 5 or o["share_of_b_pct"] < 5]
        if small:
            L.append("交集占比个位数的那几组，只能算「小而明确的需求」，"
                     "不能当核心人群，也不能据此宣称市场空白。\n")
    else:
        L.append("本批语料没有出现两个问题面的交叉。\n")

    L.append("## 六、交给第 2 步\n")
    top3 = [r for r in problems if r["kind"] == "problem"][:3]
    L.append("问题面前三：" + "；".join(f"{i+1}. {r['name']}（{r['docs']} 条文档）"
                                  for i, r in enumerate(top3)))
    L.append("")
    L.append("下一步用这三条去对产品事实：能说什么由产品事实决定，不是由讨论量决定。")

    C.write_text(os.path.join(out, "01_questions.md"), "\n".join(L) + "\n")
    print(f"  帖 {scale['posts']} / 评 {scale['comments']} / 去重后 {len(docs)} 条 / 约 {total_chars:,} 字")
    print(f"  问题面第一：{problems[0]['name']}（{problems[0]['docs']} 条文档）")
    print(f"  → {out}/01_questions.md")


if __name__ == "__main__":
    main()
