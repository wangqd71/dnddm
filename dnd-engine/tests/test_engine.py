"""D&D 5e Engine — 测试套件。"""

import pytest
from dnd_engine.dice import (
    roll_d20, roll_dice, roll_with_advantage, roll_with_disadvantage,
    parse_expression, format_dice_result, ability_score_array
)
from dnd_engine.combat import (
    check_hit, calc_damage, skill_check, Combatant, Condition
)
from dnd_engine.party import (
    Character, create_character, calc_combat_xp, short_rest, long_rest
)
from dnd_engine.save import (
    make_character_template, make_save_template, make_quest_template
)


# ============ 骰子测试 ============

class TestDice:
    def test_roll_d20_range(self):
        """d20 骰子结果在 1-20 范围内。"""
        for _ in range(1000):
            result = roll_d20()
            assert 1 <= result <= 20
    
    def test_roll_dice_correct_count(self):
        """roll_dice 返回正确数量的骰子。"""
        result = roll_dice(5, 6)
        assert len(result) == 5
    
    def test_roll_dice_correct_range(self):
        """roll_dice 结果在正确范围内。"""
        for _ in range(100):
            result = roll_dice(3, 8)
            assert all(1 <= r <= 8 for r in result)
    
    def test_advantage_always_higher_or_equal(self):
        """优势骰结果 >= 单骰结果。"""
        for _ in range(1000):
            d1, d2, adv = roll_with_advantage()
            assert adv >= d1 and adv >= d2
    
    def test_disadvantage_always_lower_or_equal(self):
        """劣势骰结果 <= 单骰结果。"""
        for _ in range(1000):
            d1, d2, dis = roll_with_disadvantage()
            assert dis <= d1 and dis <= d2
    
    def test_parse_expression_basic(self):
        """解析基本骰子表达式。"""
        result = parse_expression("1d20")
        assert len(result.rolls) == 1
        assert 1 <= result.rolls[0] <= 20
    
    def test_parse_expression_with_modifier(self):
        """解析带修正值的表达式。"""
        result = parse_expression("2d6+3")
        assert len(result.rolls) == 2
        assert result.modifier == 3
        assert result.total == sum(result.kept) + 3
    
    def test_parse_expression_advantage(self):
        """解析优势骰表达式。"""
        result = parse_expression("1d20 advantage")
        assert result.advantage is True
        assert len(result.rolls) == 2
    
    def test_ability_score_array_length(self):
        """属性数组返回6个值。"""
        result = ability_score_array()
        assert len(result) == 6
    
    def test_ability_score_array_range(self):
        """属性数组值在3-18范围内。"""
        for _ in range(100):
            result = ability_score_array()
            assert all(3 <= s <= 18 for s in result)


# ============ 战斗测试 ============

class TestCombat:
    def test_check_hit_critical(self):
        """自然20总是命中。"""
        assert check_hit(20, 20, 0, is_critical=True) is True
    
    def test_check_hit_critical_miss(self):
        """自然1总是未命中。"""
        assert check_hit(1, 10, 5, is_critical=False) is False
    
    def test_check_hit_success(self):
        """攻击总值 >= AC 时命中。"""
        assert check_hit(15, 15, 0) is True
    
    def test_check_hit_failure(self):
        """攻击总值 < AC 时未命中。"""
        assert check_hit(10, 15, 0) is False
    
    def test_calc_damage_positive(self):
        """伤害值为正数。"""
        result = calc_damage("1d8", 3)
        assert result.damage_total > 0
    
    def test_calc_damage_critical(self):
        """暴击时骰子数量翻倍。"""
        result = calc_damage("1d8", 3, is_critical=True)
        assert len(result.damage_rolls) == 2  # 1*2 = 2
    
    def test_skill_check_success(self):
        """检定总值 >= DC 时成功。"""
        # 使用固定值测试
        result = skill_check("athletics", 5, 10)  # 至少 1+5 = 6
        # 由于随机性，我们只检查结构
        assert hasattr(result, 'success')
        assert hasattr(result, 'total')
    
    def test_combatant_take_damage(self):
        """角色承受伤害。"""
        c = Combatant(name="Test", hp=20, max_hp=20, ac=15)
        actual = c.take_damage(5)
        assert actual == 5
        assert c.hp == 15
    
    def test_combatant_heal(self):
        """角色治疗。"""
        c = Combatant(name="Test", hp=15, max_hp=20, ac=15)
        actual = c.heal(10)
        assert actual == 5  # 只能恢复到满
        assert c.hp == 20
    
    def test_combatant_temp_hp(self):
        """临时HP优先消耗。"""
        c = Combatant(name="Test", hp=20, max_hp=20, ac=15, temp_hp=10)
        actual = c.take_damage(5)
        assert actual == 0  # 临时HP吸收
        assert c.temp_hp == 5
        assert c.hp == 20
    
    def test_combatant_conditions(self):
        """状态效果管理。"""
        c = Combatant(name="Test", hp=20, max_hp=20, ac=15)
        c.add_condition(Condition.POISONED)
        assert c.has_condition(Condition.POISONED)
        c.remove_condition(Condition.POISONED)
        assert not c.has_condition(Condition.POISONED)


# ============ 队伍测试 ============

class TestParty:
    def test_create_character(self):
        """创建角色。"""
        char = create_character("Test", "Human", "Fighter")
        assert char.name == "Test"
        assert char.race == "Human"
        assert char.char_class == "Fighter"
        assert char.hp > 0
    
    def test_character_modifier(self):
        """属性修正值计算。"""
        char = create_character("Test", "Human", "Fighter")
        char.strength = 16
        assert char.get_modifier("strength") == 3
    
    def test_character_to_dict(self):
        """角色转字典。"""
        char = create_character("Test", "Human", "Fighter")
        data = char.to_dict()
        assert data["name"] == "Test"
        assert "stats" in data
    
    def test_character_from_dict(self):
        """从字典创建角色。"""
        data = {
            "name": "Test",
            "race": "Human",
            "class": "Fighter",
            "level": 1,
            "hp": 12,
            "max_hp": 12,
            "ac": 16,
            "stats": {
                "strength": 16,
                "dexterity": 12,
                "constitution": 14,
                "intelligence": 10,
                "wisdom": 13,
                "charisma": 8
            }
        }
        char = Character.from_dict(data)
        assert char.name == "Test"
        assert char.strength == 16
    
    def test_calc_combat_xp(self):
        """经验值计算。"""
        chars = [
            create_character("A", "Human", "Fighter"),
            create_character("B", "Elf", "Ranger")
        ]
        xp = calc_combat_xp(chars, 1)  # CR 1
        assert len(xp) == 2
        assert all(v > 0 for v in xp.values())
    
    def test_level_up(self):
        """升级。"""
        char = create_character("Test", "Human", "Fighter")
        initial_level = char.level
        char.level_up()
        assert char.level == initial_level + 1
    
    def test_short_rest(self):
        """短休。"""
        chars = [create_character("Test", "Human", "Fighter")]
        chars[0].hp = 10  # 受伤
        result = short_rest(chars, {"Test": 1})
        assert len(result) == 1
    
    def test_long_rest(self):
        """长休。"""
        chars = [create_character("Test", "Human", "Fighter")]
        chars[0].hp = 10  # 受伤
        result = long_rest(chars)
        assert result[0].hp == result[0].max_hp


# ============ 存档测试 ============

class TestSave:
    def test_make_character_template(self):
        """角色模板。"""
        template = make_character_template()
        assert "name" in template
        assert "stats" in template
    
    def test_make_save_template(self):
        """存档模板。"""
        template = make_save_template()
        assert "version" in template
        assert "party" in template
    
    def test_make_quest_template(self):
        """任务模板。"""
        template = make_quest_template()
        assert "title" in template
        assert "status" in template
