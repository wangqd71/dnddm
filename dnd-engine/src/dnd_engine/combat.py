"""D&D 5e Engine — 战斗系统模块。"""

from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from .dice import roll_d20, roll_dice, DiceResult


class Condition(Enum):
    """状态效果枚举。"""
    BLINDED = "blinded"
    CHARMED = "charmed"
    DEAFENED = "deafened"
    FRIGHTENED = "frightened"
    GRAPPLED = "grappled"
    INCAPACITATED = "incapacitated"
    INVISIBLE = "invisible"
    PARALYZED = "paralyzed"
    PETRIFIED = "petrified"
    POISONED = "poisoned"
    PRONE = "prone"
    RESTRAINED = "restrained"
    STUNNED = "stunned"
    UNCONSCIOUS = "unconscious"
    EXHAUSTION = "exhaustion"


@dataclass
class Combatant:
    """战斗参与者。"""
    name: str
    hp: int
    max_hp: int
    ac: int
    initiative: int = 0
    conditions: List[Condition] = field(default_factory=list)
    temp_hp: int = 0
    death_saves: int = 0
    death_fails: int = 0
    is_alive: bool = True
    
    def take_damage(self, damage: int) -> int:
        """承受伤害，返回实际伤害值。"""
        if damage <= 0:
            return 0
        
        # 先扣临时HP
        if self.temp_hp > 0:
            if damage <= self.temp_hp:
                self.temp_hp -= damage
                return 0
            else:
                damage -= self.temp_hp
                self.temp_hp = 0
        
        # 再扣HP
        actual_damage = min(damage, self.hp)
        self.hp -= actual_damage
        
        if self.hp <= 0:
            self.is_alive = False
        
        return actual_damage
    
    def heal(self, amount: int) -> int:
        """治疗，返回实际治疗量。"""
        if not self.is_alive:
            return 0
        
        actual_heal = min(amount, self.max_hp - self.hp)
        self.hp += actual_heal
        return actual_heal
    
    def add_condition(self, condition: Condition):
        """添加状态效果。"""
        if condition not in self.conditions:
            self.conditions.append(condition)
    
    def remove_condition(self, condition: Condition):
        """移除状态效果。"""
        if condition in self.conditions:
            self.conditions.remove(condition)
    
    def has_condition(self, condition: Condition) -> bool:
        """检查是否有指定状态效果。"""
        return condition in self.conditions


@dataclass
class AttackResult:
    """攻击结果。"""
    attack_roll: int
    is_critical: bool
    is_critical_miss: bool
    hit: bool
    damage_rolls: List[int]
    damage_total: int
    damage_type: str
    detail_lines: List[str]


@dataclass
class CheckResult:
    """检定结果。"""
    skill: str
    ability: str
    dc: int
    roll: int
    modifier: int
    total: int
    success: bool
    advantage: bool
    disadvantage: bool
    detail_lines: List[str]


def check_hit(
    attack_roll: int,
    target_ac: int,
    attack_bonus: int,
    is_critical: bool = False
) -> bool:
    """
    命中判定。
    
    Args:
        attack_roll: d20骰子结果
        target_ac: 目标AC
        attack_bonus: 攻击加值
        is_critical: 是否自然20
    
    Returns:
        是否命中
    """
    if is_critical:
        return True
    if attack_roll == 1:
        return False
    
    total = attack_roll + attack_bonus
    return total >= target_ac


def calc_damage(
    weapon_dice: str,
    ability_mod: int,
    is_critical: bool = False,
    damage_bonus: int = 0
) -> AttackResult:
    """
    伤害结算。
    
    Args:
        weapon_dice: 武器伤害骰（如 "1d8"）
        ability_mod: 属性修正值
        is_critical: 是否暴击（暴击双倍骰子）
        damage_bonus: 额外伤害加值
    
    Returns:
        AttackResult 对象
    """
    # 解析武器骰
    parts = weapon_dice.lower().split('d')
    num_dice = int(parts[0])
    sides = int(parts[1])
    
    # 暴击双倍骰子数量
    if is_critical:
        num_dice *= 2
    
    # 投掷伤害骰
    damage_rolls = roll_dice(num_dice, sides)
    damage_total = sum(damage_rolls) + ability_mod + damage_bonus
    damage_total = max(0, damage_total)  # 伤害不能为负
    
    # 构建详情
    detail_lines = []
    rolls_str = ", ".join(str(r) for r in damage_rolls)
    if is_critical:
        detail_lines.append(f"暴击！{num_dice}d{sides} = [{rolls_str}]")
    else:
        detail_lines.append(f"{num_dice}d{sides} = [{rolls_str}]")
    
    if ability_mod != 0:
        mod_str = f"+{ability_mod}" if ability_mod > 0 else str(ability_mod)
        detail_lines.append(f"属性修正 {mod_str}")
    if damage_bonus != 0:
        mod_str = f"+{damage_bonus}" if damage_bonus > 0 else str(damage_bonus)
        detail_lines.append(f"额外伤害 {mod_str}")
    detail_lines.append(f"总伤害: {damage_total}")
    
    return AttackResult(
        attack_roll=0,  # 由调用方设置
        is_critical=is_critical,
        is_critical_miss=False,
        hit=True,
        damage_rolls=damage_rolls,
        damage_total=damage_total,
        damage_type="slashing",  # 默认伤害类型
        detail_lines=detail_lines
    )


def skill_check(
    skill: str,
    ability_mod: int,
    dc: int,
    proficiency_bonus: int = 0,
    is_proficient: bool = False,
    advantage: bool = False,
    disadvantage: bool = False
) -> CheckResult:
    """
    技能检定。
    
    Args:
        skill: 技能名称
        ability_mod: 属性修正值
        dc: 难度等级
        proficiency_bonus: 熟练加值
        is_proficient: 是否熟练
        advantage: 是否优势
        disadvantage: 是否劣势
    
    Returns:
        CheckResult 对象
    """
    # 确定修正值
    modifier = ability_mod
    if is_proficient:
        modifier += proficiency_bonus
    
    # 投掷d20
    if advantage and not disadvantage:
        d1, d2, roll = roll_with_advantage()
        rolls = [d1, d2]
    elif disadvantage and not advantage:
        d1, d2, roll = roll_with_disadvantage()
        rolls = [d1, d2]
    else:
        roll = roll_d20()
        rolls = [roll]
    
    total = roll + modifier
    success = total >= dc
    
    # 构建详情
    detail_lines = []
    rolls_str = ", ".join(str(r) for r in rolls)
    detail_lines.append(f"🎲 1d20 = [{rolls_str}]")
    if modifier != 0:
        mod_str = f"+{modifier}" if modifier > 0 else str(modifier)
        detail_lines.append(f"修正值 {mod_str}")
    detail_lines.append(f"总值 {total} vs DC {dc}")
    detail_lines.append("✅ 成功" if success else "❌ 失败")
    
    return CheckResult(
        skill=skill,
        ability="",
        dc=dc,
        roll=roll,
        modifier=modifier,
        total=total,
        success=success,
        advantage=advantage,
        disadvantage=disadvantage,
        detail_lines=detail_lines
    )


def roll_with_advantage() -> Tuple[int, int, int]:
    """优势骰：掷2d20取高。"""
    d1, d2 = roll_d20(), roll_d20()
    return d1, d2, max(d1, d2)


def roll_with_disadvantage() -> Tuple[int, int, int]:
    """劣势骰：掷2d20取低。"""
    d1, d2 = roll_d20(), roll_d20()
    return d1, d2, min(d1, d2)
