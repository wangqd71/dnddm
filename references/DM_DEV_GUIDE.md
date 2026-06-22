# DM_DEV_GUIDE.md — 开发指南

## 三层架构开发原则

### 核心原则
**上层依赖下层，下层不依赖上层。**

```
LLM 层 (dnd-dm Skill)
    ↓ 调用
API 层 (dnd-api)
    ↓ 调用
引擎层 (dnd-engine)
```

- LLM 层只管叙事 + 调用引擎函数
- 引擎层是纯函数，不依赖 LLM
- 新增/修改功能时按三层分析

---

## 开发流程

### 1. 新增功能前的三层分析

在开发任何新功能前，必须回答以下问题：

| 问题 | 层级 | 说明 |
|:-----|:-----|:-----|
| 这个功能需要叙事吗？ | LLM 层 | 如果是，定义 prompt 模板 |
| 这个功能需要计算吗？ | 引擎层 | 如果是，写纯函数 |
| 这个功能需要暴露接口吗？ | API 层 | 如果是，添加端点 |

### 2. 引擎层开发

#### 目录结构
```
dnd-engine/src/dnd_engine/
├── __init__.py
├── dice.py          # 骰子计算
├── combat.py        # 战斗系统
│   ├── checks.py    # 检定计算
│   ├── damage.py    # 伤害计算
│   └── state.py     # 战斗状态
├── party.py         # 队伍管理
│   ├── character.py # 角色属性
│   ├── xp.py        # 经验值
│   └── rest.py      # 休息结算
├── save.py          # 存档系统
│   ├── io.py        # 读写操作
│   └── templates.py # 模板工厂
├── state.py         # 世界状态
├── module.py        # 模组缓存
├── srd.py           # SRD 搜索
└── cli.py           # 命令行工具
```

#### 编码规范
1. 所有函数必须有类型注解
2. 所有公开函数必须有 docstring
3. 使用 dataclass 或 Pydantic 模型定义数据结构
4. 测试覆盖率要求：>90%
5. 不依赖任何 LLM 相关库

#### 示例：新增骰子类型
```python
# dice.py
from typing import List, Tuple
import random

def roll_d20() -> int:
    """掷1d20骰子。"""
    return random.randint(1, 20)

def roll_with_advantage() -> Tuple[int, int, int]:
    """优势骰：掷2d20取高。返回 (骰1, 骰2, 结果)。"""
    d1, d2 = roll_d20(), roll_d20()
    return d1, d2, max(d1, d2)

def roll_with_disadvantage() -> Tuple[int, int, int]:
    """劣势骰：掷2d20取低。返回 (骰1, 骰2, 结果)。"""
    d1, d2 = roll_d20(), roll_d20()
    return d1, d2, min(d1, d2)
```

### 3. API 层开发

#### 添加新端点
```python
# api/server.py
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class RollRequest(BaseModel):
    expression: str  # 如 "2d6+3"

class RollResponse(BaseModel):
    rolls: List[int]
    modifier: int
    total: int

@app.post("/api/roll", response_model=RollResponse)
async def roll_dice(req: RollRequest):
    """骰子表达式求值。"""
    from dnd_engine.dice import parse_expression
    result = parse_expression(req.expression)
    return RollResponse(**result)
```

#### 端点命名规范
- 所有端点以 `/api/` 开头
- 使用小写和连字符
- 动词用 POST（有副作用）或 GET（无副作用）
- 资源用复数名词

### 4. LLM 层开发

#### Prompt 模板规范
```markdown
# 角色定义
你是明萨拉·班瑞，一个卓尔圣武士...

# 规则约束
- 所有检定必须调用引擎层
- 不得自行计算 AC/DC

# 叙事模板
当检定成功时：
"【{skill}检定】DC {dc}
🎲 {rolls} = {total} → ✅ 成功！
{success_narrative}"

当检定失败时：
"【{skill}检定】DC {dc}
🎲 {rolls} = {total} → ❌ 失败！
{failure_narrative}"
```

---

## 测试规范

### 引擎层测试
```python
# tests/test_dice.py
import pytest
from dnd_engine.dice import roll_d20, roll_with_advantage

def test_roll_d20_range():
    """d20 骰子结果在 1-20 范围内。"""
    for _ in range(1000):
        result = roll_d20()
        assert 1 <= result <= 20

def test_advantage_always_higher_or_equal():
    """优势骰结果 >= 单骰结果。"""
    for _ in range(1000):
        d1, d2, adv = roll_with_advantage()
        assert adv >= d1 and adv >= d2
```

### API 层测试
```python
# tests/test_api.py
import pytest
from httpx import AsyncClient
from dnd_api.server import app

@pytest.mark.asyncio
async def test_roll_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/api/roll", json={"expression": "1d20"})
    assert response.status_code == 200
    data = response.json()
    assert 1 <= data["total"] <= 20
```

---

## 发布前四步检查链（§8.3）

### 步骤 1：引擎层测试
```bash
cd dnd-engine
pytest tests/ -v --cov=dnd_engine
# 要求：90项测试全部通过，覆盖率 > 90%
```

### 步骤 2：API 层测试
```bash
cd dnd-engine/api
python -m pytest tests/ -v
# 要求：所有端点测试通过
```

### 步骤 3：集成测试
```bash
# 启动 API
python dnd-engine/api/server.py &

# 运行集成测试
curl -X POST http://localhost:8000/api/roll -d '{"expression": "1d20"}'
# 要求：返回有效结果
```

### 步骤 4：文档检查
- [ ] SKILL.md 更新
- [ ] README.md 更新
- [ ] 版本号更新
- [ ] 变更日志更新

---

## 版本管理

### 版本号格式
`v主版本.次版本.修订号`
- 主版本：重大架构变更
- 次版本：新功能
- 修订号：bug 修复

### 变更日志格式
```markdown
## v1.1.9 (2026-06-22)
- 新增：XXX功能
- 修复：XXX问题
- 变更：XXX行为
- 弃用：XXX功能（将在v2.0移除）
```
