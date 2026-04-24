# 二次元德州扑克游戏设计文档

## 1. 项目概述

### 1.1 项目目标

构建一个基于 `Vue + FastAPI` 的二次元德州扑克游戏平台，支持以下核心能力：

- 邮箱注册与登录
- 用户初始积分发放
- 自定义头像上传
- AI 对战
- 局域网联机房间
- 房主创建房间并添加 AI 玩家
- 其他用户通过房间号加入房间
- AI 拥有独立形象、人格设定、策略偏好与积分

本项目的目标不是仅做一个“普通扑克房”，而是做一个具有角色感、养成感、竞技感的二次元主题扑克系统。

### 1.2 产品定位

- 题材定位：二次元风格多人德州扑克游戏
- 对战形式：用户 vs AI、用户 vs 用户、用户+AI 混合房间
- 技术定位：前后端分离，支持 Web 浏览器访问，优先支持局域网部署
- 成长机制：玩家与 AI 都有积分，形成持续游玩目标

### 1.3 首期范围

首期建议聚焦在一个可运行的 MVP：

- 支持 2 到 8 人德州扑克房间
- 支持邮箱注册、登录、找回密码可后置
- 支持头像上传
- 支持 50 个预设 AI
- 支持创建房间、加入房间、准备、开始游戏
- 支持完整一局德州扑克流程
- 支持基础积分结算
- 支持局域网内多个客户端实时同步

不建议首期就做的内容：

- 好友系统
- 复杂商城
- 赛季通行证
- 语音聊天
- 复杂匹配系统
- 跨公网大规模部署

---

## 2. 核心玩法设计

### 2.1 德州扑克规则

采用标准 Texas Hold'em No-Limit 德州扑克规则：

- 每位玩家发 2 张手牌
- 公共牌分三轮发出：Flop 3 张，Turn 1 张，River 1 张
- 每轮支持操作：
  - `fold`
  - `check`
  - `call`
  - `bet`
  - `raise`
  - `all-in`
- 支持大小盲
- 支持庄位轮转
- 支持摊牌与自动比牌

### 2.2 房间模式

建议首期提供两种房间类型：

1. `休闲房`
- 不影响用户总积分或仅小幅影响
- 更适合体验和练习

2. `积分房`
- 对局结果影响用户积分
- AI 也有积分变化

后续可扩展：

- 剧情挑战房
- 指定 AI 擂台房
- 锦标赛模式

### 2.3 房间创建流程

用户创建房间时可配置：

- 房间名称
- 房间类型
- 最大人数
- 初始筹码
- 小盲 / 大盲
- 是否允许中途加入
- 是否公开显示
- 是否启用密码
- 是否允许添加 AI

创建完成后，系统生成：

- 唯一房间 ID
- 短房间号（例如 6 位数字）
- 房主用户 ID

### 2.4 加入房间流程

加入方式：

- 输入房间号加入
- 在大厅列表中加入公开房间

加入后状态：

- 默认进入房间等待区
- 用户可点击“准备”
- 房主可添加 / 移除 AI
- 所有人准备完毕后开始

### 2.5 AI 设计原则

系统预置 50 个 AI，每个 AI 拥有：

- 唯一编号
- 名称
- 二次元立绘 / 头像
- 背景设定
- 性格标签
- 策略偏好
- 初始积分
- 发言风格

AI 不只是“难度不同”，而是“人设驱动决策”：

- 冷静理性型：偏向概率与赔率
- 激进挑衅型：高频加注与诈唬
- 保守谨慎型：低风险打法
- 情绪波动型：连败后更激进
- 表演型角色：喜欢用发言施压

这会提升游戏的角色辨识度和可重复游玩价值。

---

## 3. 用户系统设计

### 3.1 注册登录

注册字段：

- 邮箱
- 用户名
- 密码
- 验证码

流程建议：

1. 用户输入邮箱、用户名、密码
2. 后端发送邮箱验证码
3. 用户提交验证码完成注册
4. 系统自动发放初始积分

登录方式：

- 邮箱 + 密码

后续可扩展：

- 邮箱验证码登录
- 第三方登录

### 3.2 初始积分

建议新用户注册后获得：

- 初始积分 `1200`
- 初始金币或筹码包 `10000`

积分与筹码建议分离：

- `积分 rating`：表示竞技水平
- `筹码 chips`：表示可用于房间入场和对局的资源

这样更容易做平衡设计。

### 3.3 用户资料

用户可维护以下资料：

- 用户名
- 个性签名
- 头像
- 主展示角色
- 当前积分
- 总对局数
- 胜率
- 最大单局收益
- 常用打法标签

### 3.4 头像系统

支持两类头像：

1. 系统预设头像
2. 用户上传自定义头像

建议约束：

- 支持 JPG / PNG / WebP
- 文件大小限制 2MB
- 后端统一转码和裁剪
- 存储缩略图与原图

后期如需安全控制，可加入：

- 内容审核
- 敏感图检测

---

## 4. 系统功能模块

### 4.1 前端模块

前端建议拆分为以下页面和模块：

#### 4.1.1 账户模块

- 登录页
- 注册页
- 邮箱验证码页
- 用户资料页
- 头像上传弹窗

#### 4.1.2 大厅模块

- 首页 / 游戏大厅
- 房间列表
- 创建房间弹窗
- 输入房间号加入弹窗
- AI 图鉴 / AI 列表页
- 排行榜页

#### 4.1.3 房间模块

- 房间等待页
- 座位区
- 玩家列表
- AI 添加面板
- 房主控制面板
- 准备状态显示

#### 4.1.4 对局模块

- 手牌区
- 公共牌区
- 筹码池显示
- 玩家状态区
- 计时器
- 操作按钮区
- 聊天 / 快捷发言区
- AI 发言气泡
- 回合日志

#### 4.1.5 个人成长模块

- 战绩页
- 积分记录页
- 对局历史页
- 角色收藏页

### 4.2 后端模块

后端建议拆分为：

- 认证模块
- 用户模块
- 文件上传模块
- AI 配置模块
- 房间模块
- 对局引擎模块
- WebSocket 实时同步模块
- 积分结算模块
- 日志与审计模块
- 管理后台模块

### 4.3 管理后台模块

管理员需要具备：

- 用户封禁
- 房间监控
- 对局回放查看
- AI 配置管理
- 公告管理
- 图片资源管理
- 数据统计面板

---

## 5. 技术架构设计

### 5.1 总体架构

推荐架构如下：

- 前端：`Vue 3 + Vite + TypeScript + Pinia + Vue Router`
- UI：`Element Plus` 或 `Naive UI`，外加自定义二次元主题
- 后端：`FastAPI`
- ORM：`SQLAlchemy 2.x + Alembic`
- 数据库：`PostgreSQL`
- 缓存 / 实时状态：`Redis`
- 实时通信：`WebSocket`
- 文件存储：本地存储或 MinIO
- 任务队列：`Celery` 或 `RQ`（用于邮件发送、图片处理）
- 反向代理：`Nginx`

### 5.2 分层设计

#### 前端分层

- `views`：页面层
- `components`：通用组件
- `stores`：状态管理
- `api`：接口请求封装
- `composables`：组合式逻辑
- `types`：类型定义
- `assets`：静态资源

#### 后端分层

- `api`：路由层
- `schemas`：请求响应模型
- `services`：业务逻辑
- `models`：数据库模型
- `repositories`：数据访问层
- `core`：配置、安全、基础工具
- `engine`：扑克对局引擎
- `ws`：实时通信
- `tasks`：异步任务

### 5.3 局域网部署方式

由于目标支持局域网联机，建议：

- FastAPI 服务监听 `0.0.0.0`
- 前端构建后由 Nginx 或 FastAPI 静态托管
- 局域网玩家通过 `http://服务器IP:端口` 访问
- WebSocket 地址与当前域名自动适配

例如：

- 前端访问：`http://192.168.1.100:8080`
- API：`http://192.168.1.100:8000/api`
- WebSocket：`ws://192.168.1.100:8000/ws`

---

## 6. 前端设计方案

### 6.1 前端项目结构建议

```text
frontend/
  src/
    api/
    assets/
    components/
      common/
      room/
      table/
      ai/
    composables/
    layouts/
    router/
    stores/
    styles/
    types/
    utils/
    views/
      auth/
      lobby/
      room/
      game/
      profile/
      ranking/
```

### 6.2 状态管理

建议使用 `Pinia` 管理状态，拆分为：

- `useAuthStore`：登录态、token、用户信息
- `useLobbyStore`：房间列表、筛选条件
- `useRoomStore`：房间详情、成员、准备状态
- `useGameStore`：牌局状态、玩家操作、计时器
- `useAiStore`：AI 图鉴与 AI 配置
- `useSocketStore`：WebSocket 连接状态与消息分发

### 6.3 页面流程

核心页面跳转链路：

1. 注册 / 登录
2. 进入大厅
3. 创建房间或加入房间
4. 房间等待区
5. 进入牌桌
6. 单局结算
7. 房间继续下一局或退出

### 6.4 UI 风格建议

建议突出“二次元角色对战”氛围：

- 主视觉偏角色卡牌式
- 房间内每个玩家显示头像、名称、积分、状态
- AI 角色有立绘卡片、性格标签与台词
- 游戏桌可采用“半写实扑克桌 + 二次元角色面板”的融合风格

关键设计原则：

- 游戏信息优先级高于装饰
- 手牌、公共牌、筹码池必须一眼可读
- 操作区按钮状态明确
- 倒计时需高可见
- AI 发言不要影响操作效率

### 6.5 实时同步方案

前端通过 WebSocket 订阅房间事件：

- 玩家加入/离开
- 准备状态变化
- 房主添加或移除 AI
- 发牌
- 当前行动玩家变化
- 玩家下注操作
- 公共牌翻开
- 结算结果
- 聊天消息

建议前端采取：

- HTTP 用于拉取静态/初始化数据
- WebSocket 用于实时状态同步

### 6.6 前端关键组件

建议重点设计以下组件：

- `PlayerSeat.vue`
- `PokerCard.vue`
- `CommunityBoard.vue`
- `BetControlPanel.vue`
- `ActionLogPanel.vue`
- `AiCharacterCard.vue`
- `RoomMemberList.vue`
- `AvatarUploader.vue`
- `RankingTable.vue`

---

## 7. 后端设计方案

### 7.1 FastAPI 服务划分

推荐 API 前缀：

- `/api/auth`
- `/api/users`
- `/api/files`
- `/api/ai`
- `/api/rooms`
- `/api/games`
- `/api/rankings`
- `/api/admin`
- `/ws`

### 7.2 服务职责

#### 认证服务

- 注册
- 登录
- 刷新 token
- 邮箱验证码发送
- token 鉴权

#### 用户服务

- 获取个人资料
- 修改昵称/签名
- 上传头像
- 查询战绩

#### AI 服务

- 获取 AI 列表
- 获取 AI 详情
- 获取 AI 立绘 / 标签 / 人设

#### 房间服务

- 创建房间
- 解散房间
- 查询房间
- 通过房间号加入
- 离开房间
- 准备 / 取消准备
- 房主添加 / 移除 AI

#### 对局服务

- 开始游戏
- 玩家操作提交
- 获取当前牌局快照
- 结算
- 对局历史记录

### 7.3 实时通信设计

WebSocket 连接建立后：

- 用户完成身份认证
- 加入对应房间频道
- 接收房间广播事件

事件建议统一格式：

```json
{
  "event": "player_action",
  "room_id": 10001,
  "game_id": 9981,
  "payload": {
    "player_id": 12,
    "action": "raise",
    "amount": 200
  },
  "timestamp": "2026-04-13T09:00:00Z"
}
```

### 7.4 牌局引擎设计

牌局引擎建议独立于接口层，作为纯业务核心模块。

核心职责：

- 洗牌
- 发牌
- 盲注扣除
- 玩家行动顺序控制
- 合法动作校验
- 边池计算
- 摊牌比牌
- 积分 / 筹码结算
- 游戏阶段推进

推荐拆分：

- `deck.py`：牌堆逻辑
- `hand_eval.py`：牌型判断
- `state_machine.py`：对局状态机
- `action_validator.py`：动作合法性校验
- `settlement.py`：结算与边池分配
- `ai_decision.py`：AI 决策

### 7.5 AI 决策设计

AI 决策建议采用“规则系统 + 概率评估 + 人设参数”的方案。

单个 AI 的决策输入：

- 当前手牌强度
- 公共牌强度
- 底池赔率
- 当前轮次
- 剩余筹码
- 对手人数
- 自身人格参数

AI 人格参数可以包括：

- `aggression`：激进度
- `bluff_rate`：诈唬倾向
- `risk_tolerance`：风险容忍度
- `patience`：耐心
- `adaptability`：局势适应度
- `talkativeness`：发言频率

AI 决策输出：

- fold / call / raise / all-in
- 下注额度
- 一条对应语气的发言文本

首期不建议直接接入大语言模型参与实时决策，原因：

- 延迟不可控
- 成本高
- 局域网部署复杂

更可行的首期方案：

- 本地规则 AI
- 人设参数驱动
- 预设台词库

后续可以扩展为：

- 高级 AI 模式
- 基于 LLM 的角色化吐槽与心理战文本生成

---

## 8. 数据库设计

### 8.1 数据库选型

建议主库使用 `PostgreSQL`，原因：

- 事务能力强
- JSON 字段支持好
- 适合复杂对局记录查询
- 生态成熟

### 8.2 核心实体

主要实体如下：

- 用户 `users`
- 邮箱验证码 `email_verifications`
- 用户头像文件 `files`
- AI 角色 `ai_characters`
- 房间 `rooms`
- 房间成员 `room_players`
- 对局 `games`
- 对局参与者 `game_players`
- 玩家动作日志 `game_actions`
- 结算结果 `game_results`
- 积分变动 `rating_logs`
- 筹码变动 `chip_logs`

### 8.3 表设计建议

#### 8.3.1 users

```sql
users (
  id bigint primary key,
  email varchar(255) unique not null,
  username varchar(50) unique not null,
  password_hash varchar(255) not null,
  avatar_file_id bigint null,
  bio varchar(255) null,
  rating int not null default 1200,
  chips bigint not null default 10000,
  total_games int not null default 0,
  wins int not null default 0,
  created_at timestamp not null,
  updated_at timestamp not null,
  last_login_at timestamp null,
  status smallint not null default 1
)
```

字段说明：

- `status`：1 正常，2 禁用

#### 8.3.2 email_verifications

```sql
email_verifications (
  id bigint primary key,
  email varchar(255) not null,
  code varchar(10) not null,
  purpose varchar(20) not null,
  expired_at timestamp not null,
  used_at timestamp null,
  created_at timestamp not null
)
```

#### 8.3.3 files

```sql
files (
  id bigint primary key,
  owner_user_id bigint null,
  file_type varchar(20) not null,
  storage_path varchar(255) not null,
  url varchar(255) not null,
  size bigint not null,
  mime_type varchar(100) not null,
  created_at timestamp not null
)
```

#### 8.3.4 ai_characters

```sql
ai_characters (
  id bigint primary key,
  code varchar(50) unique not null,
  name varchar(50) not null,
  avatar_file_id bigint null,
  portrait_file_id bigint null,
  title varchar(100) null,
  description text null,
  personality_tags jsonb not null,
  strategy_profile jsonb not null,
  opening_lines jsonb not null,
  rating int not null default 1200,
  chips bigint not null default 10000,
  difficulty smallint not null default 1,
  enabled boolean not null default true,
  created_at timestamp not null,
  updated_at timestamp not null
)
```

其中：

- `personality_tags`：如 `["傲娇", "冷静", "毒舌"]`
- `strategy_profile`：AI 参数配置
- `opening_lines`：预设台词

#### 8.3.5 rooms

```sql
rooms (
  id bigint primary key,
  room_code varchar(12) unique not null,
  name varchar(100) not null,
  owner_user_id bigint not null,
  room_type varchar(20) not null,
  max_players int not null,
  small_blind int not null,
  big_blind int not null,
  initial_stack int not null,
  allow_mid_join boolean not null default false,
  is_public boolean not null default true,
  password_hash varchar(255) null,
  status varchar(20) not null,
  current_game_id bigint null,
  created_at timestamp not null,
  updated_at timestamp not null
)
```

房间状态建议：

- `waiting`
- `playing`
- `closed`

#### 8.3.6 room_players

```sql
room_players (
  id bigint primary key,
  room_id bigint not null,
  user_id bigint null,
  ai_character_id bigint null,
  seat_no int not null,
  is_owner boolean not null default false,
  is_ready boolean not null default false,
  joined_at timestamp not null,
  left_at timestamp null,
  status varchar(20) not null
)
```

约束建议：

- `user_id` 与 `ai_character_id` 二选一
- 一个房间同一座位仅一条有效记录

#### 8.3.7 games

```sql
games (
  id bigint primary key,
  room_id bigint not null,
  hand_no int not null,
  dealer_seat_no int not null,
  small_blind int not null,
  big_blind int not null,
  phase varchar(20) not null,
  pot_amount bigint not null default 0,
  board_cards jsonb not null default '[]',
  action_seat_no int null,
  started_at timestamp not null,
  ended_at timestamp null,
  status varchar(20) not null
)
```

#### 8.3.8 game_players

```sql
game_players (
  id bigint primary key,
  game_id bigint not null,
  user_id bigint null,
  ai_character_id bigint null,
  seat_no int not null,
  hole_cards jsonb not null,
  stack_before bigint not null,
  stack_after bigint null,
  bet_round_amount bigint not null default 0,
  total_bet_amount bigint not null default 0,
  result varchar(20) null,
  hand_rank varchar(50) null,
  is_winner boolean not null default false
)
```

#### 8.3.9 game_actions

```sql
game_actions (
  id bigint primary key,
  game_id bigint not null,
  seat_no int not null,
  action_type varchar(20) not null,
  amount bigint not null default 0,
  phase varchar(20) not null,
  action_time timestamp not null,
  extra jsonb null
)
```

#### 8.3.10 rating_logs

```sql
rating_logs (
  id bigint primary key,
  user_id bigint null,
  ai_character_id bigint null,
  change_amount int not null,
  before_value int not null,
  after_value int not null,
  reason varchar(50) not null,
  related_game_id bigint null,
  created_at timestamp not null
)
```

#### 8.3.11 chip_logs

```sql
chip_logs (
  id bigint primary key,
  user_id bigint null,
  ai_character_id bigint null,
  change_amount bigint not null,
  before_value bigint not null,
  after_value bigint not null,
  reason varchar(50) not null,
  related_game_id bigint null,
  created_at timestamp not null
)
```

### 8.4 Redis 用途

Redis 不建议作为主数据存储，而应作为运行态缓存：

- 房间实时状态缓存
- WebSocket session 管理
- 倒计时状态
- 防重复操作锁
- 短期验证码频控

---

## 9. API 设计草案

### 9.1 认证接口

- `POST /api/auth/send-email-code`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/auth/logout`

### 9.2 用户接口

- `GET /api/users/me`
- `PUT /api/users/me`
- `POST /api/users/avatar`
- `GET /api/users/{user_id}/profile`
- `GET /api/users/{user_id}/history`

### 9.3 AI 接口

- `GET /api/ai`
- `GET /api/ai/{ai_id}`
- `GET /api/ai/rankings`

### 9.4 房间接口

- `POST /api/rooms`
- `GET /api/rooms`
- `GET /api/rooms/{room_id}`
- `POST /api/rooms/join`
- `POST /api/rooms/{room_id}/leave`
- `POST /api/rooms/{room_id}/ready`
- `POST /api/rooms/{room_id}/cancel-ready`
- `POST /api/rooms/{room_id}/add-ai`
- `POST /api/rooms/{room_id}/remove-ai`
- `POST /api/rooms/{room_id}/start`

### 9.5 对局接口

- `GET /api/games/{game_id}`
- `POST /api/games/{game_id}/action`
- `GET /api/games/{game_id}/actions`
- `GET /api/games/{game_id}/result`

### 9.6 排行榜接口

- `GET /api/rankings/users`
- `GET /api/rankings/ai`

---

## 10. WebSocket 事件设计

### 10.1 客户端发送事件

- `join_room`
- `leave_room`
- `player_ready`
- `player_action`
- `send_chat`

### 10.2 服务端广播事件

- `room_snapshot`
- `player_joined`
- `player_left`
- `player_ready_changed`
- `ai_added`
- `ai_removed`
- `game_started`
- `cards_dealt`
- `turn_changed`
- `action_applied`
- `board_updated`
- `player_all_in`
- `game_settled`
- `chat_message`
- `room_closed`

### 10.3 房间快照结构

建议服务端提供标准化快照，方便客户端断线重连恢复状态。

```json
{
  "room": {},
  "players": [],
  "game": {},
  "your_state": {},
  "server_time": "2026-04-13T09:00:00Z"
}
```

---

## 11. AI 角色系统设计

### 11.1 AI 角色字段

每个 AI 角色需要配置：

- 名称
- 头像
- 立绘
- 稀有度或定位
- 性格关键词
- 说话风格
- 策略参数
- 初始积分
- 简介故事

### 11.2 AI 分类建议

50 个 AI 可分成 5 组，每组 10 个：

1. 新手组
- 偏保守，适合陪练

2. 标准组
- 策略均衡

3. 激进组
- 高压打法，诈唬更多

4. 高智组
- 更重视赔率与读牌

5. 传奇组
- 稀有形象，强识别度，高积分

### 11.3 AI 配置示例

```json
{
  "name": "星野澪",
  "personality_tags": ["冷静", "理性", "轻微毒舌"],
  "strategy_profile": {
    "aggression": 0.45,
    "bluff_rate": 0.18,
    "risk_tolerance": 0.35,
    "patience": 0.82,
    "adaptability": 0.77
  },
  "rating": 1460
}
```

### 11.4 AI 台词系统

建议 AI 的台词按场景分类：

- 开局入场
- 拿到强牌
- 加注施压
- 被反制
- 赢牌
- 输牌
- 淘汰

这样能够在不引入复杂生成模型的前提下，提供角色表现力。

---

## 12. 安全设计

### 12.1 认证与权限

- 使用 JWT 进行身份认证
- Refresh Token 单独管理
- 管理员接口加角色权限校验

### 12.2 密码安全

- 使用 `bcrypt` 或 `argon2`
- 密码不明文存储
- 登录失败次数限流

### 12.3 邮箱验证码安全

- 验证码有效期 5 分钟
- 限制发送频率
- 同 IP / 同邮箱频控

### 12.4 房间与对局安全

- 所有客户端操作必须服务端二次校验
- 前端不得决定牌局结果
- 手牌、牌堆、赢家判定都必须以后端为准
- WebSocket 事件必须校验用户是否属于当前房间

### 12.5 上传安全

- 限制文件类型
- 重命名存储
- 避免脚本文件执行
- 头像资源走静态资源服务

---

## 13. 性能与并发设计

### 13.1 房间实时状态

建议每个房间在运行时维护一份内存/Redis 状态：

- 当前玩家列表
- 当前局信息
- 当前轮到谁操作
- 倒计时

同时定期或关键节点持久化到数据库。

### 13.2 状态一致性策略

关键原则：

- 实时态以房间引擎实例为准
- 历史记录以数据库为准
- 关键动作串行处理

建议：

- 一个房间同一时刻只允许一个动作处理协程
- 使用房间锁避免并发错乱

### 13.3 断线重连

用户断线后应支持：

- 自动重连 WebSocket
- 重新拉取房间快照
- 恢复当前牌局视图

如果在自己行动回合断线：

- 可设置超时自动 `fold` 或 `check`

---

## 14. 开发阶段规划

### 14.1 第一阶段：项目初始化

- 初始化前端 Vue 项目
- 初始化后端 FastAPI 项目
- 配置数据库连接
- 配置 Alembic
- 配置 Redis
- 建立基础目录结构

### 14.2 第二阶段：用户系统

- 注册登录
- 邮箱验证码
- JWT 鉴权
- 用户资料页
- 头像上传

### 14.3 第三阶段：房间系统

- 创建房间
- 房间列表
- 房间号加入
- 房间等待页
- 准备系统
- 添加 AI

### 14.4 第四阶段：对局引擎

- 洗牌发牌
- 下注流程
- 比牌结算
- 单局日志
- WebSocket 同步

### 14.5 第五阶段：AI 系统

- 50 个 AI 配置导入
- 决策逻辑实现
- 台词系统
- AI 排行榜

### 14.6 第六阶段：成长与运营功能

- 战绩页
- 排行榜
- 积分日志
- AI 图鉴
- 管理后台

---

## 15. 推荐目录结构

### 15.1 项目根目录

```text
Genshin_poker/
  frontend/
  backend/
  docs/
  assets/
  docker-compose.yml
  README.md
```

### 15.2 后端目录建议

```text
backend/
  app/
    api/
    core/
    db/
    engine/
    models/
    repositories/
    schemas/
    services/
    ws/
    tasks/
    main.py
  tests/
  alembic/
  requirements.txt
```

---

## 16. 风险与难点

### 16.1 规则复杂度

德州扑克的边池、全下、多玩家结算是实现难点，必须尽早单元测试覆盖。

### 16.2 实时同步复杂度

如果房间状态机设计不清晰，容易出现：

- 客户端显示不一致
- 重复下注
- 行动顺序错乱

因此必须保证：

- 服务端权威
- 事件格式统一
- 房间动作串行

### 16.3 AI 平衡性

如果 AI 只是简单随机，会非常无聊；如果 AI 过强，则用户体验差。建议通过参数表逐步调优，而不是一次性写死。

### 16.4 美术资源成本

50 个 AI 角色意味着较大的美术与文案工作量。首期可先：

- 用统一模板头像
- 先上线 10 个核心 AI
- 其余 AI 逐步补齐

---

## 17. MVP 建议

如果你希望尽快做出可演示版本，建议缩小到以下 MVP：

- 邮箱注册登录
- 用户初始积分
- 自定义头像
- 创建 / 加入房间
- 2 到 6 人房间
- 支持添加 3 到 10 个预设 AI
- 完整一局德州扑克
- 基础排行榜

MVP 阶段先不做：

- 50 个完整 AI 立绘
- 复杂管理后台
- 高级匹配机制
- 复杂经济系统

---

## 18. 后续扩展方向

- 好友与邀请系统
- 匹配大厅
- 赛季积分
- AI 好感度与剧情
- 角色语音
- 观战与回放
- 锦标赛模式
- 成就系统
- 皮肤与主题桌面

---

## 19. 建议的下一步

基于这份设计文档，建议下一步按以下顺序推进：

1. 先确定 MVP 范围
2. 先建立项目骨架：`frontend + backend + db`
3. 先做用户系统和房间系统
4. 再实现牌局状态机
5. 最后接 AI 决策与角色表现

如果要提升落地效率，下一份文档建议继续拆成：

- 接口文档
- 数据库 ER 图
- 房间状态机文档
- AI 配置规范文档
- 前端页面原型说明

