"""D&D 5e Engine — 主包。"""

__version__ = "1.1.9"

from .dice import (
    roll_d20,
    roll_dice,
    roll_with_advantage,
    roll_with_disadvantage,
    parse_expression,
    format_dice_result,
    ability_score_array,
    DiceResult
)

from .combat import (
    check_hit,
    calc_damage,
    skill_check,
    Combatant,
    AttackResult,
    CheckResult,
    Condition
)

from .party import (
    Character,
    create_character,
    calc_combat_xp,
    short_rest,
    long_rest
)

from .save import (
    write_save,
    load_save,
    list_saves,
    write_live_party,
    load_live_party,
    write_combat_state,
    load_combat_state,
    write_scene_cache,
    load_scene_cache,
    make_character_template,
    make_save_template,
    make_quest_template
)
