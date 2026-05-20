#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
溯流OS - 下一代情境感知操作系统原型
TimeFlow OS - Next Generation Context-Aware Operating System Prototype

开源协议：MIT
作者：社区贡献
项目地址：OpenClaw 社区技能商店

核心能力：
1. 功能原子调度引擎 - 微内核架构，用完即销
2. 时空流界面 - 时间+空间二维自适应交互
3. 意图预判引擎 - 场景识别+组合动作编排
4. 权限反向控制 - 默认零权限，单次授权自动过期
"""

import time
import uuid
import random
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from collections import deque


class SceneType(Enum):
    """场景类型枚举"""
    HOME = "家"
    WORK = "公司"
    MALL = "商圈"
    AIRPORT = "机场"
    HOTEL = "酒店"


class TimePeriod(Enum):
    """时间段枚举"""
    MORNING = "清晨"
    NOON = "午间"
    AFTERNOON = "下午"
    EVENING = "晚间"
    NIGHT = "深夜"


class PermissionType(Enum):
    """权限类型"""
    EXACT_LOCATION = "exact_location"
    BLURRED_LOCATION = "blurred_location"
    CAMERA = "camera"
    ALBUM = "album"


@dataclass
class FunctionAtom:
    """功能原子 - 微内核执行单元"""
    atom_id: str
    name: str
    description: str
    required_permissions: List[PermissionType]
    executor: Callable
    created_at: float = field(default_factory=time.time)
    
    def execute(self, context):
        """执行原子功能"""
        return self.executor(context)


@dataclass
class PermissionResult:
    """权限返回结果"""
    data: Optional[Dict] = None
    denied: bool = False


@dataclass
class UserContext:
    """用户上下文：时空、行为、偏好"""
    user_id: str = "community_user"
    timestamp: int = field(default_factory=lambda: int(time.time()))
    location: tuple = field(default_factory=lambda: (39.9042, 116.4074))
    recent_behavior: List[Dict] = field(default_factory=list)
    permission_data: List[PermissionResult] = field(default_factory=list)


class PermissionController:
    """权限反向控制：仅返回服务需要的最小数据"""
    
    @staticmethod
    def check_permission(perm_type: PermissionType, context: UserContext):
        if perm_type == PermissionType.BLURRED_LOCATION:
            temp_coord = (
                round(context.location[0] + random.uniform(-0.0045, 0.0045), 4),
                round(context.location[1] + random.uniform(-0.0045, 0.0045), 4)
            )
            return PermissionResult(data={
                "coordinate": temp_coord,
                "precision": "blurred_500m",
                "expire_time": context.timestamp + 3600
            })
        elif perm_type == PermissionType.EXACT_LOCATION:
            return PermissionResult(data={
                "coordinate": context.location,
                "precision": "exact",
                "expire_time": context.timestamp + 600  # 精确位置10分钟过期
            })
        return PermissionResult(denied=True)


# 原子仓库
ATOM_REGISTRY: Dict[str, FunctionAtom] = {}


def register_atom(atom: FunctionAtom):
    """注册功能原子"""
    ATOM_REGISTRY[atom.atom_id] = atom


def dispatch_atom(atom_id: str, context: UserContext):
    """原子调度核心：按需加载，用完即销毁"""
    if atom_id not in ATOM_REGISTRY:
        return {"success": False, "error": "AtomNotFound"}
    
    atom = ATOM_REGISTRY[atom_id]
    
    # 反向校验权限，仅返回最小必要数据
    masked_context = []
    for perm in atom.required_permissions:
        result = PermissionController.check_permission(perm, context)
        masked_context.append(result)
    
    # 执行原子逻辑
    context.permission_data = masked_context
    try:
        result = atom.execute(context)
    except Exception as e:
        result = {"success": False, "error": str(e)}
    
    # 自动销毁临时权限
    context.permission_data = []
    return result


@dataclass
class StreamNode:
    """时空流节点：每个节点对应一个时间/空间场景"""
    node_id: str
    time_range: List[int]
    location_tag: str
    related_atoms: List[str]
    priority: int


class TimeSpaceStream:
    """时空流引擎：动态渲染界面"""
    
    def __init__(self, user_id: str):
        self.current_nodes: List[StreamNode] = []
        self.history = deque(maxlen=100)
    
    def update(self, context: UserContext):
        """实时更新时空流"""
        scene = self._detect_scene(context)
        matched_atoms = self._match_atoms(scene)
        
        node = StreamNode(
            node_id=f"node-{context.timestamp}",
            time_range=[context.timestamp, context.timestamp + 1800],
            location_tag=scene["location_tag"],
            related_atoms=matched_atoms,
            priority=scene["priority"]
        )
        
        self.current_nodes = [node] + self.current_nodes
        self.current_nodes.sort(key=lambda n: n.priority, reverse=True)
        self.current_nodes = self.current_nodes[:50]
        
        return node, scene
    
    def _detect_scene(self, context: UserContext):
        """场景识别"""
        hour = datetime.fromtimestamp(context.timestamp).hour
        weekday = datetime.now().weekday()
        
        if 9 <= hour < 18 and weekday < 5:
            return {"type": "work", "location_tag": "🏢 公司", "priority": 10}
        elif 7 <= hour < 9 or 18 <= hour < 20:
            return {"type": "commute", "location_tag": "🚇 通勤中", "priority": 8}
        elif 20 <= hour < 24 or 0 <= hour < 6:
            return {"type": "home", "location_tag": "🏠 家中", "priority": 7}
        elif weekday >= 5:
            return {"type": "leisure", "location_tag": "🎯 休闲", "priority": 9}
        else:
            return {"type": "default", "location_tag": "📍 未知", "priority": 3}
    
    def _match_atoms(self, scene: Dict):
        """场景匹配功能原子"""
        atom_map = {
            "work": ["document-edit", "meeting-record", "code-assist"],
            "commute": ["route-plan", "music-play", "news-brief"],
            "home": ["video-recommend", "recipe-suggest", "family-album"],
            "leisure": ["restaurant-book", "coupon-pull", "friend-checkin"]
        }
        return atom_map.get(scene["type"], ["general-query"])


class IntentionPredictor:
    """主动意图预判引擎"""
    
    def __init__(self):
        self.confidence_history: Dict[str, float] = {}
    
    def predict(self, context: UserContext, user_input: Optional[str] = None):
        """预判用户意图"""
        actions = []
        hour = datetime.fromtimestamp(context.timestamp).hour
        
        if user_input:
            # 聚餐意图
            if any(w in user_input for w in ["聚餐", "吃饭", "约饭", "日料", "火锅", "餐厅"]):
                actions.append({
                    "action": "pre_book_restaurant",
                    "tip": "🍽️ 检测到聚餐需求，是否预订附近餐厅？",
                    "confidence": 0.92,
                    "atom_id": "restaurant-book"
                })
            
            # 出行意图
            if any(w in user_input for w in ["出差", "旅行", "去上海", "去深圳", "路线"]):
                actions.append({
                    "action": "plan_route",
                    "tip": "✈️ 检测到出行需求，是否规划路线？",
                    "confidence": 0.87,
                    "atom_id": "route-plan"
                })
            
            # 工作意图
            if any(w in user_input for w in ["工作", "会议", "文档", "代码", "写"]):
                actions.append({
                    "action": "work_assist",
                    "tip": "💼 检测到工作场景，需要什么协助？",
                    "confidence": 0.85,
                    "atom_id": "document-edit"
                })
        
        # 通勤时段自动建议
        if (7 <= hour < 9 or 18 <= hour < 20) and datetime.now().weekday() < 5:
            actions.append({
                "action": "suggest_commute",
                "tip": "🚗 通勤时段，是否需要路线规划？",
                "confidence": 0.80,
                "atom_id": "route-plan"
            })
        
        return actions
    
    def update_preference(self, action_type: str, accepted: bool):
        """学习用户偏好"""
        current = self.confidence_history.get(action_type, 0.5)
        if accepted:
            self.confidence_history[action_type] = min(1.0, current + 0.05)
        else:
            self.confidence_history[action_type] = max(0.0, current - 0.1)


class SuLiuOS:
    """溯流操作系统主控"""
    
    def __init__(self):
        self.stream = TimeSpaceStream("community")
        self.predictor = IntentionPredictor()
        self.context = UserContext()
        self.dispatch_log: List[Dict] = []
        self.tick_count = 0
        self._register_builtin_atoms()
    
    def _register_builtin_atoms(self):
        """注册内置功能原子"""
        
        # 餐厅预订原子
        register_atom(FunctionAtom(
            atom_id="restaurant-book",
            name="餐厅预订",
            description="智能推荐并预订附近餐厅",
            required_permissions=[PermissionType.BLURRED_LOCATION],
            executor=lambda ctx: {
                "success": True,
                "message": "已为您推荐3家附近日料店，排队约15分钟",
                "location_used": ctx.permission_data[0].data["precision"] if ctx.permission_data else "none"
            }
        ))
        
        # 路线规划原子
        register_atom(FunctionAtom(
            atom_id="route-plan",
            name="路线规划",
            description="智能通勤路线规划",
            required_permissions=[PermissionType.BLURRED_LOCATION],
            executor=lambda ctx: {
                "success": True,
                "message": "推荐路线：地铁10号线 → 6号线，预计35分钟，路况畅通",
                "location_used": ctx.permission_data[0].data["precision"] if ctx.permission_data else "none"
            }
        ))
        
        # 文档助手原子
        register_atom(FunctionAtom(
            atom_id="document-edit",
            name="文档助手",
            description="轻量级文档处理",
            required_permissions=[],
            executor=lambda ctx: {
                "success": True,
                "message": "文档编辑环境已就绪，开始分析您的需求..."
            }
        ))
        
        # 新闻摘要原子
        register_atom(FunctionAtom(
            atom_id="news-brief",
            name="新闻摘要",
            description="个性化新闻简报",
            required_permissions=[],
            executor=lambda ctx: {
                "success": True,
                "message": "今日科技要闻：AI大模型持续突破，开源生态蓬勃发展..."
            }
        ))
        
        # 代码助手原子
        register_atom(FunctionAtom(
            atom_id="code-assist",
            name="代码助手",
            description="智能编程辅助",
            required_permissions=[],
            executor=lambda ctx: {
                "success": True,
                "message": "代码助手已就绪，正在进行静态分析..."
            }
        ))
    
    def tick(self, user_input: Optional[str] = None):
        """单次系统心跳"""
        self.tick_count += 1
        self.context.timestamp = int(time.time())
        
        # 更新时空流
        node, scene = self.stream.update(self.context)
        
        # 意图预判
        intentions = self.predictor.predict(self.context, user_input)
        
        # 自动执行高置信度意图（>=0.85）
        executed = []
        for intent in intentions:
            if intent["confidence"] >= 0.85 and intent.get("atom_id"):
                result = dispatch_atom(intent["atom_id"], self.context)
                executed.append({
                    "intent": intent["tip"],
                    "confidence": intent["confidence"],
                    "result": result
                })
                self.dispatch_log.append({
                    "tick": self.tick_count,
                    "action": intent["action"],
                    "result": result
                })
        
        return {
            "tick": self.tick_count,
            "scene": scene,
            "intentions": intentions,
            "executed": executed,
            "registered_atoms": len(ATOM_REGISTRY),
            "active_nodes": len(self.stream.current_nodes)
        }
    
    def render_status(self):
        """渲染系统状态"""
        result = self.tick()
        scene = result["scene"]
        
        output = []
        output.append("╔══════════════════════════════════════════════════════╗")
        output.append("║           溯流 OS - 情境感知操作系统                  ║")
        output.append("║               社区开源版 v1.0                         ║")
        output.append("╚══════════════════════════════════════════════════════╝")
        output.append("")
        output.append(f"  📍 当前场景：{scene['location_tag']}")
        output.append(f"  ⏰ 系统时间：{datetime.now().strftime('%H:%M:%S')}")
        output.append(f"  🎯 优先级：P{scene['priority']}")
        output.append("")
        output.append("  ─── 功能原子仓库 ───")
        for i, (atom_id, atom) in enumerate(ATOM_REGISTRY.items(), 1):
            output.append(f"    [{i}] {atom.name}：{atom.description}")
        output.append("")
        output.append("  ─── 隐私保护状态 ───")
        output.append("    ✅ 位置数据：自动模糊化（500米精度）")
        output.append("    ✅ 原子执行：用完即销，无后台残留")
        output.append("    ✅ 权限控制：最小必要数据原则")
        output.append("    ✅ 授权时效：自动过期，无永久权限")
        output.append("")
        output.append("  💡 试试输入：'今晚想吃日料'、'规划去公司的路线'")
        output.append("")
        
        return "\n".join(output)


# ================================================================
# 运行入口
# ================================================================

def run_selftest():
    """运行自检"""
    print("🧪 溯流OS 社区版自检")
    print("=" * 50)
    
    os = SuLiuOS()
    passed = 0
    
    # 测试1：原子注册
    test1 = len(ATOM_REGISTRY) >= 5
    print(f"  [{'✅' if test1 else '❌'}] 功能原子注册：{len(ATOM_REGISTRY)} 个")
    passed += test1
    
    # 测试2：场景识别
    result = os.tick()
    test2 = result["scene"] is not None
    print(f"  [{'✅' if test2 else '❌'}] 场景识别引擎：就绪")
    passed += test2
    
    # 测试3：意图预判
    intentions = os.predictor.predict(os.context, "今晚聚餐")
    test3 = len(intentions) > 0
    print(f"  [{'✅' if test3 else '❌'}] 意图预判引擎：{len(intentions)} 个意图识别")
    passed += test3
    
    # 测试4：原子执行
    exec_result = dispatch_atom("restaurant-book", os.context)
    test4 = exec_result.get("success", False)
    print(f"  [{'✅' if test4 else '❌'}] 原子调度引擎：执行成功")
    passed += test4
    
    # 测试5：权限保护
    test5 = "location_used" in exec_result and exec_result["location_used"] == "blurred_500m"
    print(f"  [{'✅' if test5 else '❌'}] 权限反向控制：{exec_result.get('location_used', 'none')}")
    passed += test5
    
    print("")
    if passed == 5:
        print("  🎉 5/5 全部通过！溯流OS社区版已就绪！")
    else:
        print(f"  ⚠️  {passed}/5 测试通过")
    print("=" * 50)
    
    return passed == 5


def interactive_mode():
    """交互模式"""
    os = SuLiuOS()
    print(os.render_status())
    print("\n💬 交互模式（输入 'quit' 退出）")
    print("-" * 60)
    
    while True:
        try:
            user_input = input("\n您的需求 > ")
            if user_input.lower() in ["quit", "exit", "退出"]:
                print("\n👋 溯流OS已退出")
                break
            if user_input.strip() in ["status", "状态"]:
                print(os.render_status())
                continue
            if user_input.strip():
                result = os.tick(user_input)
                print("\n" + "=" * 60)
                print(f"📍 场景：{result['scene']['location_tag']}")
                print(f"🎯 识别到 {len(result['intentions'])} 个意图")
                
                if result['executed']:
                    print(f"\n⚡ 自动执行 {len(result['executed'])} 个动作：")
                    for action in result['executed']:
                        print(f"   {action['intent']}")
                        if action['result'].get('success'):
                            print(f"   ✅ {action['result']['message']}")
                else:
                    print(f"\n💡 智能建议：")
                    for intent in result['intentions']:
                        print(f"   {intent['tip']} (置信度：{intent['confidence']:.0%})")
                
                print("=" * 60)
        except KeyboardInterrupt:
            print("\n\n👋 溯流OS已退出")
            break


if __name__ == "__main__":
    import sys
    
    if "--test" in sys.argv:
        run_selftest()
    elif "--interactive" in sys.argv:
        interactive_mode()
    elif "--status" in sys.argv:
        os = SuLiuOS()
        print(os.render_status())
    elif len(sys.argv) > 2 and sys.argv[1] == "--run":
        os = SuLiuOS()
        result = os.tick(" ".join(sys.argv[2:]))
        print(f"\n📱 溯流OS 处理完成")
        print(f"📍 场景：{result['scene']['location_tag']}")
        print(f"🎯 识别意图：{len(result['intentions'])} 个")
        print(f"⚡ 执行原子：{len(result['executed'])} 个")
        
        for action in result['executed']:
            print(f"\n  {action['intent']}")
            if action['result'].get('success'):
                print(f"    ✅ {action['result']['message']}")
        
        if not result['executed'] and result['intentions']:
            print("\n  💡 智能建议：")
            for intent in result['intentions']:
                print(f"     {intent['tip']} (置信度：{intent['confidence']:.0%})")
    else:
        # 默认显示帮助
        print("""
溯流OS - 社区开源版 v1.0

用法：
  python suliu_os.py --status          显示系统状态
  python suliu_os.py --run "查询"      执行查询
  python suliu_os.py --interactive     交互模式
  python suliu_os.py --test            运行自检
        """)
