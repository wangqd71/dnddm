"""D&D 5e Engine — 骰子计算模块。"""

import random
import re
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class DiceResult:
    """骰子投掷结果。"""
    rolls: List[int]
    kept: List[int]
    modifier: int
    total: int
    expression: str
    advantage: bool = False
    disadvantage: bool = False


def roll_d20() -> int:
    """掷1d20骰子。"""
    return random.randint(1, 20)


def roll_dice(num: int, sides: int) -> List[int]:
    """掷指定数量和面数的骰子。"""
    return [random.randint(1, sides) for _ in range(num)]


def roll_with_advantage() -> Tuple[int, int, int]:
    """优势骰：掷2d20取高。返回 (骰1, 骰2, 结果)。"""
    d1, d2 = roll_d20(), roll_d20()
    return d1, d2, max(d1, d2)


def roll_with_disadvantage() -> Tuple[int, int, int]:
    """劣势骰：掷2d20取低。返回 (骰1, 骰2, 结果)。"""
    d1, d2 = roll_d20(), roll_d20()
    return d1, d2, min(d1, d2)


def parse_expression(expression: str) -> DiceResult:
    """
    解析骰子表达式（如 "2d6+3", "1d20 advantage", "4d6k3"）。
    
    支持格式：
    - NdS: 掷N个S面骰子
    - NdS+M: 掷N个S面骰子加修正值
    - NdS-M: 掷N个S面骰子减修正值
    - NdSkM: 掷N个S面骰子取最高的M个（如4d6k3）
    - advantage/disadvantage: 优势/劣势骰
    """
    expression = expression.strip().lower()
    
    # 检查优势/劣势
    advantage = "advantage" in expression or "adv" in expression
    disadvantage = "disadvantage" in expression or "dis" in expression
    expression = re.sub(r'\s*(advantage|advantage|disadvantage|dis)\s*', '', expression)
    
    # 解析 NdS 格式
    match = re.match(r'(\d+)d(\d+)(?:k(\d+))?([+-]\d+)?', expression)
    if not match:
        raise ValueError(f"无法解析骰子表达式: {expression}")
    
    num_dice = int(match.group(1))
    sides = int(match.group(2))
    keep = int(match.group(3)) if match.group(3) else num_dice
    modifier = int(match.group(4)) if match.group(4) else 0
    
    # 投掷
    rolls = roll_dice(num_dice, sides)
    
    # 优势/劣势处理
    if advantage and num_dice == 1:
        d1, d2, kept_val = roll_with_advantage()
        rolls = [d1, d2]
        kept = [kept_val]
    elif disadvantage and num_dice == 1:
        d1, d2, kept_val = roll_with_disadvantage()
        rolls = [d1, d2]
        kept = [kept_val]
    else:
        # 按大小排序，取最高的keep个
        sorted_rolls = sorted(rolls, reverse=True)
        kept = sorted_rolls[:keep]
    
    total = sum(kept) + modifier
    
    return DiceResult(
        rolls=rolls,
        kept=kept,
        modifier=modifier,
        total=total,
        expression=expression,
        advantage=advantage,
        disadvantage=disadvantage
    )


def format_dice_result(result: DiceResult) -> str:
    """格式化骰子结果为可读字符串。"""
    parts = []
    
    if result.advantage:
        parts.append("【优势】")
    elif result.disadvantage:
        parts.append("【劣势】")
    
    rolls_str = ", ".join(str(r) for r in result.rolls)
    parts.append(f"🎲 {len(result.rolls)}d{len(result.rolls)} = [{rolls_str}]")
    
    if result.modifier != 0:
        mod_str = f"+{result.modifier}" if result.modifier > 0 else str(result.modifier)
        parts.append(f"{mod_str}")
    
    parts.append(f"= {result.total}")
    
    return " ".join(parts)


def ability_score_array() -> List[int]:
    """
    生成标准属性数组（4d6取高3，6个属性）。
    用于标准_array 购买方式。
    """
    scores = []
    for _ in range(6):
        rolls = roll_dice(4, 6)
        kept = sorted(rolls, reverse=True)[:3]
        scores.append(sum(kept))
    return sorted(scores, reverse=True)
