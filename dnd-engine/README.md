# D&D 5e Engine

基于 2024版 D&D 5e 规则的游戏引擎，支持骰子计算、战斗系统、队伍管理、存档系统。

## 安装

```bash
cd dnd-engine
pip install -e .
```

## 使用

### CLI 命令行

```bash
# 初始化工作目录
dnd-engine init

# 校验环境
dnd-engine verify

# 启动 API 服务
dnd-engine server --port 8080
```

### Python API

```python
from dnd_engine import roll_dice, skill_check, create_character

# 掷骰子
rolls = roll_dice(2, 6)  # 2d6

# 技能检定
result = skill_check("athletics", 5, 15)

# 创建角色
char = create_character("阿拉贡", "人类", "战士")
```

### HTTP API

```bash
# 启动服务
python api/server.py

# 掷骰子
curl -X POST http://localhost:8000/api/roll -d '{"expression": "2d6+3"}'

# 技能检定
curl -X POST http://localhost:8000/api/combat/skill-check -d '{"skill": "athletics", "ability_mod": 5, "dc": 15}'
```

## 测试

```bash
cd dnd-engine
pytest tests/ -v
```
