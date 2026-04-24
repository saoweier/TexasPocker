# Genshin Poker 文档总索引与推进路线

这份文档用于整合当前项目的设计资源，并将文档转化为一条可执行的开发路径。后续推进时，优先以本文档作为总入口。

## 1. 当前文档清单

### 1.1 产品与总体设计

- [DESIGN.md](C:\Users\18057\Desktop\cc\Genshin_poker\DESIGN.md)

作用：

- 定义产品目标
- 明确核心玩法和用户流程
- 给出项目首期范围和功能模块
- 建立整体架构认知

适合在什么时候看：

- 刚进入项目时
- 需要确认产品边界时
- 讨论 MVP 范围时

### 1.2 架构与工程细化

- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)

作用：

- 细化数据库
- 细化前后端分层
- 细化运行态设计
- 细化测试方案

适合在什么时候看：

- 开始建模和写代码之前
- 做数据库、API、状态机时
- 制定测试方案时

### 1.3 前端专项规范

- [FRONTEND_SPEC.md](C:\Users\18057\Desktop\cc\Genshin_poker\FRONTEND_SPEC.md)

作用：

- 固化前端框架
- 固化视觉风格
- 固化页面布局
- 固化组件层级和优先级

适合在什么时候看：

- 初始化前端工程前
- 开始做页面和组件前
- 审核 UI 是否跑偏时

### 1.4 设计上下文

- [.impeccable.md](C:\Users\18057\Desktop\cc\Genshin_poker\.impeccable.md)

作用：

- 固定目标用户
- 固定品牌气质
- 固定风格方向
- 防止后续设计漂移

适合在什么时候看：

- 每次开始新的前端页面前
- 做视觉调整前

## 2. 文档之间的关系

建议按以下顺序理解：

1. 先看 [DESIGN.md](C:\Users\18057\Desktop\cc\Genshin_poker\DESIGN.md)
2. 再看 [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)
3. 然后看 [FRONTEND_SPEC.md](C:\Users\18057\Desktop\cc\Genshin_poker\FRONTEND_SPEC.md)
4. 做前端时持续参照 [.impeccable.md](C:\Users\18057\Desktop\cc\Genshin_poker\.impeccable.md)

一句话理解：

- `DESIGN.md` 回答“我们要做什么”
- `ARCHITECTURE_DETAILS.md` 回答“系统该怎么搭”
- `FRONTEND_SPEC.md` 回答“前端应该长什么样、怎么拆”
- `.impeccable.md` 回答“设计气质不能偏到哪去”

## 3. 建议的推进主线

当前最适合的推进主线是：

1. 先完成前端和后端项目骨架
2. 再做数据库模型和迁移
3. 再做认证与用户系统
4. 再做房间系统
5. 再做牌局状态机
6. 最后做 AI 与表现层

这条顺序的原因很直接：

- 先搭骨架，目录和依赖不会乱
- 先做用户和房间，能尽快打通基础流程
- 牌局引擎复杂，应该在基础系统稳定后独立推进
- AI 必须建立在稳定牌局逻辑之上

## 4. 分阶段执行路线

## 阶段 A：项目初始化

目标：

- 创建 `frontend/` 和 `backend/` 工程
- 固化目录结构
- 固化基础依赖
- 配置开发环境

输入文档：

- [FRONTEND_SPEC.md](C:\Users\18057\Desktop\cc\Genshin_poker\FRONTEND_SPEC.md)
- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)

产出物：

- `frontend/` 工程骨架
- `backend/app/` 工程骨架
- 基础配置文件
- 初始 README

完成标准：

- 前端可启动
- 后端可启动
- 基础目录结构稳定

## 阶段 B：设计 Token 与基础前端层

目标：

- 建立全局主题 token
- 建立布局系统
- 建立基础组件

输入文档：

- [FRONTEND_SPEC.md](C:\Users\18057\Desktop\cc\Genshin_poker\FRONTEND_SPEC.md)
- [.impeccable.md](C:\Users\18057\Desktop\cc\Genshin_poker\.impeccable.md)

产出物：

- `tokens.css`
- `theme.css`
- `motion.css`
- `BaseButton`
- `BaseInput`
- `BaseAvatar`
- `AuthLayout`
- `LoungeLayout`
- `TableLayout`

完成标准：

- 全站色彩、间距、圆角、阴影统一
- 基础组件可复用
- 页面有明确主题风格

## 阶段 C：数据库与后端基础设施

目标：

- 建库
- 建模型
- 建迁移
- 建通用服务层

输入文档：

- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)

产出物：

- SQLAlchemy 模型
- Alembic 初始迁移
- 数据库连接配置
- Redis 连接配置
- 通用异常和响应结构

完成标准：

- 模型与迁移一致
- 本地数据库可初始化
- 后端具备可扩展基础设施

## 阶段 D：用户系统

目标：

- 注册登录
- 邮箱验证码
- 用户资料
- 头像上传

输入文档：

- [DESIGN.md](C:\Users\18057\Desktop\cc\Genshin_poker\DESIGN.md)
- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)

产出物：

- 注册接口
- 登录接口
- 用户信息接口
- 头像上传接口
- 登录页 / 注册页 / 个人资料页

完成标准：

- 用户能完成注册登录
- 用户能看到初始积分
- 用户能上传和更换头像

## 阶段 E：大厅与房间系统

目标：

- 创建房间
- 房间列表
- 房间号加入
- 房间等待区
- 房主添加 AI
- 准备和开局

输入文档：

- [DESIGN.md](C:\Users\18057\Desktop\cc\Genshin_poker\DESIGN.md)
- [FRONTEND_SPEC.md](C:\Users\18057\Desktop\cc\Genshin_poker\FRONTEND_SPEC.md)
- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)

产出物：

- 大厅页
- 房间页
- 房间相关 API
- 房间 WebSocket 快照

完成标准：

- 用户能建房
- 用户能加入房间
- 房主能添加 AI
- 多客户端能看到同一个房间状态

## 阶段 F：牌局引擎

目标：

- 实现完整德州扑克单局流程
- 实现发牌、下注、轮转、结算

输入文档：

- [DESIGN.md](C:\Users\18057\Desktop\cc\Genshin_poker\DESIGN.md)
- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)

产出物：

- 牌堆逻辑
- 牌型判断
- 动作校验
- 状态机
- 边池结算
- 游戏页核心组件

完成标准：

- 可以完成一整局对战
- 结算逻辑可重复验证
- 状态推进稳定

## 阶段 G：AI 与表现层

目标：

- 导入 AI 配置
- 实现 AI 决策
- 实现 AI 发言和角色表现

输入文档：

- [DESIGN.md](C:\Users\18057\Desktop\cc\Genshin_poker\DESIGN.md)
- [ARCHITECTURE_DETAILS.md](C:\Users\18057\Desktop\cc\Genshin_poker\ARCHITECTURE_DETAILS.md)
- [FRONTEND_SPEC.md](C:\Users\18057\Desktop\cc\Genshin_poker\FRONTEND_SPEC.md)

产出物：

- AI 数据表
- AI 配置导入
- AI 决策服务
- AI 图鉴页

完成标准：

- 房主可添加 AI
- AI 能参与完整牌局
- AI 形象和人格有基本辨识度

## 5. 文档驱动开发规则

为了确保后续能“按文档一步一步走下去”，建议固定以下规则：

1. 新增功能前，先明确它属于哪个阶段。
2. 实现前，先确认它依赖哪份文档。
3. 如果当前文档不够支撑开发，先补文档，再写代码。
4. 所有结构性决策优先回写到文档，而不是只停留在对话里。

## 6. 现阶段最值得继续补充的文档

按优先级排序，建议补以下文档：

1. API 详细接口文档
2. 房间状态机与对局状态机文档
3. 数据库 ER 图说明
4. AI 配置模板文档
5. 前端页面线框文档

## 7. 下一步建议

如果按当前状态继续推进，最合理的下一步是：

1. 初始化 `frontend/` 项目骨架
2. 同时把设计 token 和基础 layout 落地
3. 然后开始大厅页和房间页

这条路径最稳，因为你现在前端方向已经基本定死，继续拖着不落代码，文档价值会开始下降。

