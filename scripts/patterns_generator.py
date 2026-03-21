#!/usr/bin/env python3
"""
Patterns Generator - 设计模式内容生成器 v4.2
自动生成 GOF 23 种设计模式 + 架构模式 + 前端模式
"""

import json
import os
from typing import Dict, List, Any

from config import PATHS
from logger import logger


GOF_PATTERNS = {
    "creational": {
        "name": "创建型模式",
        "patterns": [
            {
                "id": "pattern-singleton",
                "name": "单例模式 (Singleton)",
                "description": "确保一个类只有一个实例，并提供全局访问点",
                "concepts": ["全局唯一实例", "延迟初始化", "线程安全", "双重检查锁定"],
                "practices": [
                    "使用双重检查锁定实现线程安全的单例",
                    "使用饿汉式单例避免多线程问题",
                    "使用静态内部类实现延迟加载单例",
                    "将单例的构造函数设为私有防止外部实例化"
                ],
                "templates": ["单例模式实现模板"],
                "use_cases": ["配置管理器", "日志记录器", "数据库连接池"]
            },
            {
                "id": "pattern-factory-method",
                "name": "工厂方法模式 (Factory Method)",
                "description": "定义创建对象的接口，让子类决定实例化哪个类",
                "concepts": ["虚函数构造", "子类决定", "解耦创建", "依赖倒置"],
                "practices": [
                    "将对象的创建封装在工厂方法中",
                    "让子类决定具体创建的产品类型",
                    "遵循开闭原则对扩展开放对修改关闭",
                    "使用参数化工厂方法处理多种产品"
                ],
                "templates": ["工厂方法模式实现模板"],
                "use_cases": ["日志工厂", "数据库驱动工厂", "文档导出器"]
            },
            {
                "id": "pattern-abstract-factory",
                "name": "抽象工厂模式 (Abstract Factory)",
                "description": "提供一个创建一系列相关对象的接口，而无需指定具体类",
                "concepts": ["产品族", "抽象产品", "具体工厂", "产品等级结构"],
                "practices": [
                    "为每类产品定义抽象接口和具体实现",
                    "创建抽象工厂声明创建方法",
                    "实现具体工厂类创建产品族",
                    "客户端通过抽象接口使用产品"
                ],
                "templates": ["抽象工厂模式实现模板"],
                "use_cases": ["UI组件库", "跨平台数据库访问", "主题切换系统"]
            },
            {
                "id": "pattern-builder",
                "name": "建造者模式 (Builder)",
                "description": "将一个复杂对象的构建与它的表示分离",
                "concepts": ["构建步骤", "指挥者", "产品表示", "链式调用"],
                "practices": [
                    "分离复杂对象的构建和表示",
                    "使用链式调用提高可读性",
                    "Director控制构建顺序",
                    "Builder实现构建的每个步骤"
                ],
                "templates": ["建造者模式实现模板"],
                "use_cases": ["SQL查询构建器", "文档生成器", "复杂配置对象"]
            },
            {
                "id": "pattern-prototype",
                "name": "原型模式 (Prototype)",
                "description": "通过复制现有对象来创建新对象",
                "concepts": ["对象克隆", "深拷贝/浅拷贝", "原型注册表", "clone方法"],
                "practices": [
                    "实现clone方法进行对象复制",
                    "注意深拷贝和浅拷贝的区别",
                    "使用原型管理器缓存常用对象",
                    "克隆复杂对象时保持对象完整性"
                ],
                "templates": ["原型模式实现模板"],
                "use_cases": ["图形编辑器", "文档模板", "缓存对象"]
            }
        ]
    },
    "structural": {
        "name": "结构型模式",
        "patterns": [
            {
                "id": "pattern-adapter",
                "name": "适配器模式 (Adapter)",
                "description": "将一个类的接口转换成客户希望的另一个接口",
                "concepts": ["接口转换", "兼容性包装", "委托", "双向适配"],
                "practices": [
                    "创建适配器类实现目标接口",
                    "在适配器中组合被适配对象",
                    "转换调用参数和返回值格式",
                    "使用对象组合而非继承实现适配"
                ],
                "templates": ["适配器模式实现模板"],
                "use_cases": ["第三方SDK集成", "遗留系统接口改造", "数据格式转换"]
            },
            {
                "id": "pattern-bridge",
                "name": "桥接模式 (Bridge)",
                "description": "将抽象部分与实现部分分离，使它们可以独立变化",
                "concepts": ["抽象维度", "实现维度", "桥接连接", "独立变化"],
                "practices": [
                    "分离抽象部分和实现部分",
                    "通过组合关系替代继承",
                    "抽象部分持有实现部分的引用",
                    "各维度可以独立扩展和变化"
                ],
                "templates": ["桥接模式实现模板"],
                "use_cases": ["跨平台应用", "多维度变化功能", "设备驱动"]
            },
            {
                "id": "pattern-composite",
                "name": "组合模式 (Composite)",
                "description": "将对象组合成树形结构以表示部分-整体层次结构",
                "concepts": ["树形结构", "统一接口", "递归组合", "叶子节点"],
                "practices": [
                    "定义统一的组件接口",
                    "Composite实现容器行为",
                    "叶节点实现基本行为",
                    "客户端统一处理所有组件"
                ],
                "templates": ["组合模式实现模板"],
                "use_cases": ["文件系统", "组织架构", "UI组件树"]
            },
            {
                "id": "pattern-decorator",
                "name": "装饰器模式 (Decorator)",
                "description": "动态地给对象添加一些额外的职责",
                "concepts": ["动态增强", "包装对象", "职责链", "透明扩展"],
                "practices": [
                    "装饰器与被装饰类实现相同接口",
                    "装饰器持有被装饰对象的引用",
                    "可以在装饰器中添加新行为",
                    "可以嵌套多层装饰器"
                ],
                "templates": ["装饰器模式实现模板"],
                "use_cases": ["IO流包装", "日志增强", "缓存装饰", "权限检查"]
            },
            {
                "id": "pattern-facade",
                "name": "外观模式 (Facade)",
                "description": "为子系统中的一组接口提供一个统一的接口",
                "concepts": ["统一入口", "简化调用", "解耦客户端", "子系统封装"],
                "practices": [
                    "创建一个高层接口简化子系统使用",
                    "外观类协调多个子系统组件",
                    "客户端通过外观类与子系统交互",
                    "外观类可以提供默认实现"
                ],
                "templates": ["外观模式实现模板"],
                "use_cases": ["系统集成层", "第三方库封装", "微服务网关"]
            },
            {
                "id": "pattern-flyweight",
                "name": "享元模式 (Flyweight)",
                "description": "运用共享技术有效地支持大量细粒度对象",
                "concepts": ["内部状态", "外部状态", "享元工厂", "对象池"],
                "practices": [
                    "将对象状态分为内部和外部状态",
                    "内部状态可共享存储在享元中",
                    "外部状态由客户端管理",
                    "使用享元工厂管理享元对象池"
                ],
                "templates": ["享元模式实现模板"],
                "use_cases": ["文本编辑器字符", "游戏角色", "图形渲染"]
            },
            {
                "id": "pattern-proxy",
                "name": "代理模式 (Proxy)",
                "description": "为其他对象提供一种代理以控制对这个对象的访问",
                "concepts": ["远程代理", "虚代理", "保护代理", "智能引用"],
                "practices": [
                    "创建代理类实现与原对象相同接口",
                    "代理类控制对原对象的访问",
                    "可以在访问前后添加额外逻辑",
                    "代理类负责请求的转发"
                ],
                "templates": ["代理模式实现模板"],
                "use_cases": ["延迟加载", "访问控制", "日志记录", "缓存代理"]
            }
        ]
    },
    "behavioral": {
        "name": "行为型模式",
        "patterns": [
            {
                "id": "pattern-chain",
                "name": "职责链模式 (Chain of Responsibility)",
                "description": "使多个对象都有机会处理请求，从而避免请求的发送者和接收者耦合",
                "concepts": ["请求传递", "处理器链", "解耦发送者接收者", "条件处理"],
                "practices": [
                    "创建处理器接口定义处理方法",
                    "每个处理器决定是否处理请求",
                    "处理器将请求传递给下一个处理器",
                    "客户端负责构建处理器链"
                ],
                "templates": ["职责链模式实现模板"],
                "use_cases": ["过滤器链", "中间件", "审批流程", "异常处理"]
            },
            {
                "id": "pattern-command",
                "name": "命令模式 (Command)",
                "description": "将请求封装成对象，从而允许参数化和排队请求",
                "concepts": ["命令封装", "可撤销操作", "命令队列", "宏命令"],
                "practices": [
                    "定义命令接口包含执行方法",
                    "具体命令封装接收者和行为",
                    "使用命令调用者触发命令执行",
                    "实现撤销和重做功能"
                ],
                "templates": ["命令模式实现模板"],
                "use_cases": ["撤销重做", "事务管理", "任务调度", "宏录制"]
            },
            {
                "id": "pattern-iterator",
                "name": "迭代器模式 (Iterator)",
                "description": "提供一种方法顺序访问集合中的元素，而不暴露其底层表示",
                "concepts": ["遍历接口", "集合封装", "多态迭代", "反向迭代"],
                "practices": [
                    "定义迭代器接口声明遍历方法",
                    "具体迭代器实现遍历逻辑",
                    "集合类提供创建迭代器方法",
                    "使用迭代器统一遍历不同集合"
                ],
                "templates": ["迭代器模式实现模板"],
                "use_cases": ["集合遍历", "数据库游标", "文件读取"]
            },
            {
                "id": "pattern-mediator",
                "name": "中介者模式 (Mediator)",
                "description": "用一个中介对象来封装一系列的对象交互",
                "concepts": ["集中控制", "对象解耦", "中介协调", "网状转星状"],
                "practices": [
                    "创建中介者封装对象交互逻辑",
                    "对象只知道中介者不知道其他对象",
                    "对象通过中介者进行通信",
                    "中介者协调对象间的请求转发"
                ],
                "templates": ["中介者模式实现模板"],
                "use_cases": ["聊天室", "GUI组件通信", "航空调度"]
            },
            {
                "id": "pattern-memento",
                "name": "备忘录模式 (Memento)",
                "description": "在不破坏封装性的情况下，捕获对象的内部状态并保存",
                "concepts": ["状态快照", " originator", " caretaker", "窄接口"],
                "practices": [
                    "Memento存储发起人的内部状态",
                    "Originator创建和使用Memento",
                    "Caretaker负责保管Memento",
                    "保持封装性只保存必要状态"
                ],
                "templates": ["备忘录模式实现模板"],
                "use_cases": ["撤销功能", "事务回滚", "检查点保存"]
            },
            {
                "id": "pattern-observer",
                "name": "观察者模式 (Observer)",
                "description": "定义对象间的一种一对多的依赖关系",
                "concepts": ["发布订阅", "事件通知", " Subject", " Observer"],
                "practices": [
                    "Subject维护观察者列表",
                    "观察者实现更新接口",
                    "Subject状态变化时通知观察者",
                    "观察者可随时订阅和取消订阅"
                ],
                "templates": ["观察者模式实现模板"],
                "use_cases": ["事件系统", "数据绑定", "消息推送", "GUI事件"]
            },
            {
                "id": "pattern-state",
                "name": "状态模式 (State)",
                "description": "允许对象在其内部状态改变时改变它的行为",
                "concepts": ["状态转移", "状态类", "Context封装", "行为随状态变"],
                "practices": [
                    "为每个状态定义独立的类",
                    "状态类实现状态相关行为",
                    "Context持有当前状态对象",
                    "状态类负责状态转换逻辑"
                ],
                "templates": ["状态模式实现模板"],
                "use_cases": ["订单状态机", "游戏角色状态", "工作流引擎"]
            },
            {
                "id": "pattern-strategy",
                "name": "策略模式 (Strategy)",
                "description": "定义一系列算法，把它们一个个封装起来",
                "concepts": ["算法封装", "可替换算法", "策略接口", "动态选择"],
                "practices": [
                    "定义策略接口声明算法方法",
                    "具体策略实现不同算法",
                    "Context持有策略对象引用",
                    "可以在运行时切换策略"
                ],
                "templates": ["策略模式实现模板"],
                "use_cases": ["排序算法", "支付方式", "折扣计算", "压缩算法"]
            },
            {
                "id": "pattern-template",
                "name": "模板方法模式 (Template Method)",
                "description": "定义一个算法的骨架，将一些步骤延迟到子类",
                "concepts": ["算法骨架", "抽象步骤", "钩子方法", "好莱坞原则"],
                "practices": [
                    "在基类中定义算法骨架",
                    "将可变步骤定义为抽象方法",
                    "使用钩子方法提供默认实现",
                    "子类实现抽象方法完成算法"
                ],
                "templates": ["模板方法模式实现模板"],
                "use_cases": ["框架扩展点", "数据处理流程", "生命周期回调"]
            },
            {
                "id": "pattern-visitor",
                "name": "访问者模式 (Visitor)",
                "description": "表示一个作用于某对象结构中的各元素的操作",
                "concepts": ["双重分发", "元素接受访问", "操作分离", "类型安全"],
                "practices": [
                    "Visitor定义访问元素的操作",
                    "Element提供accept方法接受访问者",
                    "双分派确定具体操作执行",
                    "添加新操作只需添加新Visitor"
                ],
                "templates": ["访问者模式实现模板"],
                "use_cases": ["编译器AST", "报表生成", "对象结构操作"]
            },
            {
                "id": "pattern-interpreter",
                "name": "解释器模式 (Interpreter)",
                "description": "定义一个语法的表示，并定义一个解释器",
                "concepts": ["语法树", "表达式解释", "终结符", "非终结符"],
                "practices": [
                    "为语法规则定义类和结构",
                    "终结符表达式实现基本元素解释",
                    "非终结符表达式组合终结符",
                    "上下文存储解释器共享信息"
                ],
                "templates": ["解释器模式实现模板"],
                "use_cases": ["正则表达式", "配置文件解析", "SQL解析"]
            }
        ]
    }
}


ARCHITECTURE_PATTERNS = {
    "mvc_mvvm": {
        "name": "MVC/MVVM 模式",
        "patterns": [
            {
                "id": "arch-mvc",
                "name": "MVC 模式",
                "description": "模型-视图-控制器分离架构",
                "concepts": ["Model数据", "View展示", "Controller处理", "解耦UI逻辑"],
                "practices": [
                    "Model负责数据和业务逻辑",
                    "View负责界面展示不包含业务逻辑",
                    "Controller处理用户输入协调Model和View",
                    "通过观察者模式实现Model和View同步"
                ],
                "use_cases": ["Web应用", "桌面应用", "游戏开发"]
            },
            {
                "id": "arch-mvvm",
                "name": "MVVM 模式",
                "description": "模型-视图-视图模型双向绑定架构",
                "concepts": ["数据绑定", "命令绑定", "ViewModel", "双向同步"],
                "practices": [
                    "ViewModel封装View的状态和行为",
                    "使用数据绑定实现View和Model自动同步",
                    "命令绑定替代传统事件处理",
                    "ViewModel不持有View的引用"
                ],
                "use_cases": ["前端框架Vue/Angular", "WPF应用", "Qt应用"]
            }
        ]
    },
    "microservices": {
        "name": "微服务模式",
        "patterns": [
            {
                "id": "arch-api-gateway",
                "name": "API Gateway",
                "description": "统一入口管理所有微服务请求",
                "concepts": ["统一入口", "路由转发", "聚合服务", "限流熔断"],
                "practices": [
                    "作为客户端的统一入口",
                    "路由请求到后端微服务",
                    "聚合多个服务响应",
                    "实现认证、限流、监控"
                ],
                "use_cases": ["微服务架构", "BFF模式", "移动端API"]
            },
            {
                "id": "arch-circuit-breaker",
                "name": "熔断器模式",
                "description": "防止级联故障的服务保护机制",
                "concepts": ["关闭状态", "打开状态", "半开状态", "故障检测"],
                "practices": [
                    "监控服务调用的失败率",
                    "失败率超过阈值时打开熔断器",
                    "熔断期间快速失败返回降级响应",
                    "定期允许试探请求检测服务恢复"
                ],
                "use_cases": ["服务调用保护", "防止雪崩", "系统稳定性"]
            },
            {
                "id": "arch-saga",
                "name": "Saga 模式",
                "description": "分布式事务的最终一致性解决方案",
                "concepts": ["编排Saga", "协作Saga", "补偿事务", "最终一致性"],
                "practices": [
                    "将大事务拆分为多个小事务",
                    "每个子事务都有对应的补偿操作",
                    "按顺序执行子事务，失败时逆序补偿",
                    "通过消息队列确保可靠性"
                ],
                "use_cases": ["跨服务事务", "分布式订单处理", "金融交易"]
            }
        ]
    },
    "event_driven": {
        "name": "事件驱动模式",
        "patterns": [
            {
                "id": "arch-event-sourcing",
                "name": "事件溯源 (Event Sourcing)",
                "description": "通过记录事件而不是状态来存储数据",
                "concepts": ["事件存储", "聚合重放", "快照优化", "命令查询分离"],
                "practices": [
                    "将状态变更存储为事件序列",
                    "通过重放事件重建状态",
                    "定期生成快照优化性能",
                    "事件不可变用于审计追踪"
                ],
                "use_cases": ["金融系统", "审计日志", "状态追溯"]
            },
            {
                "id": "arch-cqrs",
                "name": "CQRS 模式",
                "description": "命令查询职责分离",
                "concepts": ["命令模型", "查询模型", "同步机制", "读写优化"],
                "practices": [
                    "分离写入和读取的数据模型",
                    "命令处理业务逻辑和验证",
                    "查询模型针对查询优化",
                    "使用事件同步读写模型"
                ],
                "use_cases": ["复杂查询系统", "高并发读", "审计追踪"]
            }
        ]
    }
}


FRONTEND_PATTERNS = {
    "react_patterns": {
        "name": "React 模式",
        "patterns": [
            {
                "id": "front-hook",
                "name": "自定义 Hooks",
                "description": "提取和复用组件逻辑",
                "concepts": ["逻辑复用", "状态逻辑", "副作用管理", "自定义钩子"],
                "practices": [
                    "将组件逻辑提取到独立函数",
                    "Hook名称以use开头",
                    "在Hook内部使用其他Hook",
                    "确保Hook调用顺序稳定"
                ],
                "use_cases": ["数据获取", "表单处理", "动画控制"]
            },
            {
                "id": "front-hoc",
                "name": "高阶组件 (HOC)",
                "description": "接收组件返回增强版组件",
                "concepts": ["组件增强", "属性代理", "反向继承", "组合复用"],
                "practices": [
                    "HOC是接收组件返回新组件的函数",
                    "不修改原始组件只是组合",
                    "传递与核心逻辑无关的属性",
                    "避免在render中使用HOC"
                ],
                "use_cases": ["权限控制", "日志记录", "样式注入"]
            },
            {
                "id": "front-render-prop",
                "name": "Render Props",
                "description": "使用函数 prop 共享代码",
                "concepts": ["render prop", "children prop", "逻辑复用", "控制反转"],
                "practices": [
                    "组件接收返回React元素的函数prop",
                    "函数prop接收内部状态",
                    "解耦渲染和状态逻辑",
                    "可以组合多个render props"
                ],
                "use_cases": ["数据获取", "动画状态", "拖拽功能"]
            }
        ]
    },
    "vue_patterns": {
        "name": "Vue 模式",
        "patterns": [
            {
                "id": "front-composition",
                "name": "组合式 API",
                "description": "使用函数组织组件逻辑",
                "concepts": ["setup函数", "ref/reactive", "computed", "watchEffect"],
                "practices": [
                    "在setup函数中组织所有逻辑",
                    "使用ref处理基本类型响应式",
                    "使用reactive处理对象响应式",
                    "使用computed处理派生状态"
                ],
                "use_cases": ["复杂组件", "逻辑复用", "TypeScript支持"]
            },
            {
                "id": "front-pinia",
                "name": "Pinia 状态管理",
                "description": "Vue 3 推荐的状态管理库",
                "concepts": ["Store定义", "state/getters/actions", "组合式风格", "DevTools支持"],
                "practices": [
                    "使用defineStore定义Store",
                    "state存储响应式数据",
                    "getters计算派生状态",
                    "actions处理同步和异步操作"
                ],
                "use_cases": ["跨组件状态", "全局配置", "用户认证"]
            }
        ]
    },
    "performance_patterns": {
        "name": "性能优化模式",
        "patterns": [
            {
                "id": "front-lazy",
                "name": "懒加载 (Lazy Loading)",
                "description": "按需加载组件和资源",
                "concepts": ["代码分割", "动态导入", "预加载", " Suspense"],
                "practices": [
                    "使用动态import按需加载组件",
                    "路由级别的代码分割",
                    "使用prefetch预加载资源",
                    "配合Suspense显示加载状态"
                ],
                "use_cases": ["大型应用", "首屏优化", "条件渲染"]
            },
            {
                "id": "front-memo",
                "name": "Memo 化 (Memoization)",
                "description": "缓存计算结果避免重复计算",
                "concepts": ["React.memo", "useMemo", "useCallback", "记忆化"],
                "practices": [
                    "使用memo包装纯展示组件",
                    "useMemo缓存计算结果",
                    "useCallback缓存回调函数",
                    "避免过度使用造成内存浪费"
                ],
                "use_cases": ["列表渲染", "计算密集", "回调传递优化"]
            },
            {
                "id": "front-virtual",
                "name": "虚拟列表 (Virtual List)",
                "description": "只渲染可见区域的列表项",
                "concepts": ["窗口化", "动态高度", "滚动位置", "DOM复用"],
                "practices": [
                    "计算可视区域显示的列表项",
                    "只渲染当前可见项",
                    "滚动时动态更新渲染内容",
                    "支持动态高度的列表项"
                ],
                "use_cases": ["长列表", "聊天记录", "数据表格"]
            }
        ]
    }
}


def generate_patterns_content() -> Dict[str, Any]:
    """生成所有 patterns 内容"""
    all_patterns = []
    
    for category, patterns in GOF_PATTERNS.items():
        for pattern in patterns.get("patterns", []):
            all_patterns.append({
                "category": "patterns-gof",
                "subcategory": patterns["name"],
                **pattern
            })
    
    for category, patterns in ARCHITECTURE_PATTERNS.items():
        for pattern in patterns.get("patterns", []):
            all_patterns.append({
                "category": "patterns-architecture",
                "subcategory": patterns["name"],
                **pattern
            })
    
    for category, patterns in FRONTEND_PATTERNS.items():
        for pattern in patterns.get("patterns", []):
            all_patterns.append({
                "category": "patterns-frontend",
                "subcategory": patterns["name"],
                **pattern
            })
    
    return {"patterns": all_patterns, "total": len(all_patterns)}


def add_patterns_to_knowledge_graph() -> int:
    """将 patterns 添加到知识图谱"""
    try:
        from knowledge_graph import KnowledgeGraph
        graph = KnowledgeGraph()
        
        data = generate_patterns_content()
        
        for pattern in data["patterns"]:
            pattern_id = pattern.pop("id")
            pattern_category = pattern.pop("category")
            pattern_subcategory = pattern.pop("subcategory")
            
            if pattern_category not in graph.data["categories"]:
                graph.add_category(pattern_category, f"{pattern_category}设计模式")
            
            topic = {
                "id": pattern_id,
                "name": pattern.get("name", pattern_id),
                "description": pattern.get("description", ""),
                "concepts": pattern.get("concepts", []),
                "practices": pattern.get("practices", []),
                "templates": pattern.get("templates", []),
                "patterns": [pattern.get("name", "")]
            }
            
            graph.add_topic(pattern_category, topic)
        
        graph.save()
        logger.info(f"Added {data['total']} patterns to knowledge graph")
        return data["total"]
    
    except Exception as e:
        logger.error(f"Failed to add patterns: {e}")
        return 0


if __name__ == "__main__":
    data = generate_patterns_content()
    print(f"[OK] Generated {data['total']} patterns")
    
    count = add_patterns_to_knowledge_graph()
    print(f"[OK] Added {count} patterns to knowledge graph")
