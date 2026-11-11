#!/usr/bin/env bash
set -e

echo "============================================"
echo "  Listing 文案优化 Skill — 安装程序"
echo "============================================"
echo ""

SKILL_DIR="$HOME/.claude/skills/listing-optimizer"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [ ! -d "$SKILL_DIR" ]; then
    mkdir -p "$SKILL_DIR"
    echo "[√] 已创建目录: $SKILL_DIR"
else
    echo "[i] 目录已存在: $SKILL_DIR"
fi

cp "$SCRIPT_DIR/SKILL.md" "$SKILL_DIR/SKILL.md"
echo "[√] SKILL.md 已安装"

cp "$SCRIPT_DIR/bookmarklet.html" "$SKILL_DIR/bookmarklet.html" 2>/dev/null || true
cp "$SCRIPT_DIR/bookmarklet.js" "$SKILL_DIR/bookmarklet.js" 2>/dev/null || true

echo ""
echo "[i] 安装 Python 依赖..."
pip install -r "$SCRIPT_DIR/requirements.txt" -q 2>/dev/null && echo "[√] Python 依赖已安装" || echo "[!] Python 依赖安装跳过（可能已安装或 pip 未配置）"

echo ""
echo "============================================"
echo "  安装完成！重启 Claude Code 后使用。"
echo "  启动命令: /listing-optimizer"
echo "============================================"
