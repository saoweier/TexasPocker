# 二次元德州扑克游戏详细架构设计

本文档是在 `DESIGN.md` 的基础上继续细化，目标是为后续实际开发提供可直接执行的数据库、前端、后端与测试方案。

## 1. 更详细的数据库设计

### 1.1 数据库设计原则

数据库设计遵循以下原则：

- 对局结果以后端权威逻辑为准
- 运行态和历史态分离
- 高频实时状态尽量放 Redis，关键结果入 PostgreSQL
- 用户、AI、房间、对局四类核心实体解耦
- 所有可追溯的积分和筹码变动必须留审计日志

### 1.2 实体关系总览

核心关系如下：

- 一个 `user` 可以创建多个 `room`
- 一个 `room` 在生命周期内可以产生多局 `game`
- 一个 `game` 会对应多个 `game_player`
- 一个 `room_player` 可以映射真人玩家或 AI
- 一个 `ai_character` 可以被多次加入不同房间
- 一个 `game` 会产生多条 `game_action`
- 一个 `game` 结束后会产生多个 `game_result`

### 1.3 建议增加的表

相比总设计文档，建议再补充以下表：

- `user_sessions`
- `user_devices`
- `room_invites` 可选
- `game_snapshots`
- `system_configs`
- `chat_messages`
- `audit_logs`
- `ai_matchup_stats`

### 1.4 详细表结构

#### 1.4.1 users

```sql
create table users (
  id bigserial primary key,
  email varchar(255) not null unique,
  username varchar(50) not null unique,
  password_hash varchar(255) not null,
  avatar_file_id bigint null,
  bio varchar(255) null,
  rating int not null default 1200,
  chips bigint not null default 10000,
  total_games int not null default 0,
  total_hands int not null default 0,
  wins int not null default 0,
  top1_count int not null default 0,
  max_single_win bigint not null default 0,
  current_streak int not null default 0,
  best_streak int not null default 0,
  preferred_character_id bigint null,
  email_verified boolean not null default false,
  status smallint not null default 1,
  created_at timestamp not null default now(),
  updated_at timestamp not null default now(),
  last_login_at timestamp null
);
```

补充说明：

- `total_games` 可表示完整对局次数
- `total_hands` 可表示单手牌局次数
- `status`：1 正常，2 冻结，3 封禁

#### 1.4.2 user_sessions

用于管理登录状态和 refresh token。

```sql
create table user_sessions (
  id bigserial primary key,
  user_id bigint not null,
  refresh_token_hash varchar(255) not null,
  device_id varchar(100) null,
  ip_address varchar(64) null,
  user_agent varchar(500) null,
  expired_at timestamp not null,
  revoked_at timestamp null,
  created_at timestamp not null default now()
);
```

#### 1.4.3 files

```sql
create table files (
  id bigserial primary key,
  owner_user_id bigint null,
  file_type varchar(20) not null,
  bucket varchar(50) not null,
  storage_path varchar(255) not null,
  filename varchar(255) not null,
  mime_type varchar(100) not null,
  size bigint not null,
  width int null,
  height int null,
  sha256 varchar(64) null,
  url varchar(255) not null,
  created_at timestamp not null default now()
);
```

`file_type` 建议枚举：

- `avatar`
- `portrait`
- `room_bg`
- `system_asset`

#### 1.4.4 ai_characters

```sql
create table ai_characters (
  id bigserial primary key,
  code varchar(50) not null unique,
  name varchar(50) not null,
  avatar_file_id bigint null,
  portrait_file_id bigint null,
  title varchar(100) null,
  rarity varchar(20) not null default 'normal',
  description text null,
  world_view varchar(100) null,
  personality_tags jsonb not null default '[]',
  speech_style jsonb not null default '{}',
  strategy_profile jsonb not null default '{}',
  rating int not null default 1200,
  chips bigint not null default 10000,
  total_games int not null default 0,
  wins int not null default 0,
  difficulty smallint not null default 1,
  enabled boolean not null default true,
  created_at timestamp not null default now(),
  updated_at timestamp not null default now()
);
```

`strategy_profile` 建议字段：

```json
{
  "aggression": 0.62,
  "bluff_rate": 0.24,
  "risk_tolerance": 0.48,
  "call_looseness": 0.55,
  "raise_frequency": 0.41,
  "all_in_threshold": 0.78,
  "tilt_factor": 0.10,
  "adaptability": 0.72
}
```

#### 1.4.5 ai_dialogues

将台词拆表，避免全部塞进 JSON。

```sql
create table ai_dialogues (
  id bigserial primary key,
  ai_character_id bigint not null,
  scene varchar(50) not null,
  mood varchar(30) null,
  content varchar(255) not null,
  weight int not null default 1,
  enabled boolean not null default true,
  created_at timestamp not null default now()
);
```

`scene` 示例：

- `room_join`
- `game_start`
- `strong_hand`
- `raise`
- `bluff`
- `lose`
- `win`

#### 1.4.6 rooms

```sql
create table rooms (
  id bigserial primary key,
  room_code varchar(12) not null unique,
  name varchar(100) not null,
  owner_user_id bigint not null,
  room_type varchar(20) not null,
  max_players int not null,
  min_players_to_start int not null default 2,
  small_blind int not null,
  big_blind int not null,
  initial_stack int not null,
  turn_time_limit_sec int not null default 20,
  allow_mid_join boolean not null default false,
  is_public boolean not null default true,
  password_hash varchar(255) null,
  status varchar(20) not null default 'waiting',
  current_game_id bigint null,
  version int not null default 0,
  created_at timestamp not null default now(),
  updated_at timestamp not null default now(),
  closed_at timestamp null
);
```

`version` 用于乐观锁或快照版本控制。

#### 1.4.7 room_players

```sql
create table room_players (
  id bigserial primary key,
  room_id bigint not null,
  user_id bigint null,
  ai_character_id bigint null,
  seat_no int not null,
  display_name varchar(50) not null,
  display_avatar_file_id bigint null,
  is_owner boolean not null default false,
  is_ready boolean not null default false,
  join_source varchar(20) not null default 'manual',
  joined_at timestamp not null default now(),
  left_at timestamp null,
  status varchar(20) not null default 'active',
  constraint chk_room_player_actor check (
    (user_id is not null and ai_character_id is null) or
    (user_id is null and ai_character_id is not null)
  ),
  constraint uq_room_active_seat unique (room_id, seat_no, left_at)
);
```

说明：

- `join_source`：`manual` / `invite` / `owner_add_ai`
- `status`：`active` / `left` / `kicked`

#### 1.4.8 games

```sql
create table games (
  id bigserial primary key,
  room_id bigint not null,
  hand_no int not null,
  dealer_seat_no int not null,
  small_blind int not null,
  big_blind int not null,
  ante int not null default 0,
  phase varchar(20) not null default 'preflop',
  deck_seed varchar(100) null,
  pot_amount bigint not null default 0,
  main_pot_amount bigint not null default 0,
  side_pots jsonb not null default '[]',
  board_cards jsonb not null default '[]',
  burn_cards jsonb not null default '[]',
  current_bet_amount bigint not null default 0,
  action_seat_no int null,
  action_deadline_at timestamp null,
  state_snapshot jsonb not null default '{}',
  started_at timestamp not null default now(),
  ended_at timestamp null,
  status varchar(20) not null default 'running'
);
```

`status`：

- `running`
- `settled`
- `aborted`

#### 1.4.9 game_players

```sql
create table game_players (
  id bigserial primary key,
  game_id bigint not null,
  user_id bigint null,
  ai_character_id bigint null,
  seat_no int not null,
  hole_cards jsonb not null default '[]',
  stack_before bigint not null,
  stack_after bigint null,
  current_round_bet bigint not null default 0,
  total_bet_amount bigint not null default 0,
  is_folded boolean not null default false,
  is_all_in boolean not null default false,
  is_eliminated boolean not null default false,
  showdown_cards jsonb not null default '[]',
  hand_rank varchar(50) null,
  hand_score bigint null,
  finish_place int null,
  result varchar(20) null,
  profit_amount bigint not null default 0
);
```

#### 1.4.10 game_actions

```sql
create table game_actions (
  id bigserial primary key,
  game_id bigint not null,
  seat_no int not null,
  actor_type varchar(10) not null,
  action_type varchar(20) not null,
  phase varchar(20) not null,
  amount bigint not null default 0,
  action_no int not null,
  request_id varchar(64) null,
  action_time timestamp not null default now(),
  extra jsonb not null default '{}'
);
```

新增 `request_id` 用于幂等处理，避免客户端重复提交操作。

#### 1.4.11 game_results

```sql
create table game_results (
  id bigserial primary key,
  game_id bigint not null,
  seat_no int not null,
  user_id bigint null,
  ai_character_id bigint null,
  rank_place int not null,
  win_chips bigint not null default 0,
  lose_chips bigint not null default 0,
  rating_change int not null default 0,
  settlement_detail jsonb not null default '{}',
  created_at timestamp not null default now()
);
```

#### 1.4.12 rating_logs

```sql
create table rating_logs (
  id bigserial primary key,
  user_id bigint null,
  ai_character_id bigint null,
  change_amount int not null,
  before_value int not null,
  after_value int not null,
  reason varchar(50) not null,
  related_game_id bigint null,
  created_at timestamp not null default now()
);
```

#### 1.4.13 chip_logs

```sql
create table chip_logs (
  id bigserial primary key,
  user_id bigint null,
  ai_character_id bigint null,
  change_amount bigint not null,
  before_value bigint not null,
  after_value bigint not null,
  reason varchar(50) not null,
  related_game_id bigint null,
  created_at timestamp not null default now()
);
```

#### 1.4.14 chat_messages

```sql
create table chat_messages (
  id bigserial primary key,
  room_id bigint not null,
  game_id bigint null,
  user_id bigint null,
  ai_character_id bigint null,
  message_type varchar(20) not null default 'text',
  content varchar(500) not null,
  created_at timestamp not null default now()
);
```

#### 1.4.15 audit_logs

```sql
create table audit_logs (
  id bigserial primary key,
  operator_user_id bigint null,
  action_type varchar(50) not null,
  target_type varchar(50) not null,
  target_id bigint null,
  detail jsonb not null default '{}',
  created_at timestamp not null default now()
);
```

### 1.5 外键与索引建议

建议建立以下索引：

- `users(email)`
- `users(username)`
- `ai_characters(code)`
- `rooms(room_code)`
- `rooms(owner_user_id, status)`
- `room_players(room_id, status)`
- `game_players(game_id, seat_no)`
- `game_actions(game_id, action_no)`
- `game_results(game_id, rank_place)`
- `rating_logs(user_id, created_at desc)`
- `chip_logs(user_id, created_at desc)`

建议建立以下外键：

- `users.avatar_file_id -> files.id`
- `ai_characters.avatar_file_id -> files.id`
- `ai_characters.portrait_file_id -> files.id`
- `rooms.owner_user_id -> users.id`
- `room_players.room_id -> rooms.id`
- `room_players.user_id -> users.id`
- `room_players.ai_character_id -> ai_characters.id`
- `games.room_id -> rooms.id`
- `games.current_game_id` 不需要反向外键，避免循环依赖

### 1.6 Redis Key 设计

建议 Redis 按房间和会话拆分：

- `room:{room_id}:snapshot`
- `room:{room_id}:lock`
- `room:{room_id}:players`
- `room:{room_id}:timer`
- `user:{user_id}:online`
- `ws:conn:{connection_id}`
- `rate_limit:email:{email}`

`room:{room_id}:snapshot` 示例：

```json
{
  "room_id": 101,
  "status": "playing",
  "version": 18,
  "players": [],
  "game": {},
  "updated_at": "2026-04-13T09:00:00Z"
}
```

### 1.7 数据迁移策略

推荐使用 `Alembic` 管理迁移：

- 初始表结构迁移
- AI 配置相关迁移
- 日志与审计迁移
- 排行榜统计字段迁移

约束：

- 禁止手工直接改生产表结构
- 每次数据结构变更必须配迁移脚本

## 2. 更详细的前端设计

### 2.1 技术栈建议

- `Vue 3`
- `TypeScript`
- `Vite`
- `Pinia`
- `Vue Router`
- `Axios`
- `VueUse`
- UI 库建议 `Naive UI` 或 `Element Plus`
- 实时通信原生 `WebSocket`

### 2.2 前端目录规划

```text
frontend/
  src/
    api/
      auth.ts
      user.ts
      ai.ts
      room.ts
      game.ts
      ranking.ts
    assets/
      images/
      audio/
      themes/
    components/
      common/
      auth/
      lobby/
      room/
      table/
      ai/
      profile/
    composables/
      useAuth.ts
      useRoomSocket.ts
      useCountdown.ts
      useUploadAvatar.ts
    constants/
      game.ts
      room.ts
      ai.ts
    layouts/
      AuthLayout.vue
      MainLayout.vue
      GameLayout.vue
    router/
      index.ts
      guards.ts
    stores/
      auth.ts
      user.ts
      lobby.ts
      room.ts
      game.ts
      socket.ts
      ai.ts
    styles/
      variables.css
      theme.css
      animation.css
      reset.css
    types/
      api.ts
      auth.ts
      room.ts
      game.ts
      ai.ts
      user.ts
    utils/
      request.ts
      storage.ts
      formatter.ts
      poker.ts
    views/
      auth/
      lobby/
      room/
      game/
      profile/
      ranking/
```

### 2.3 路由设计

推荐路由如下：

```text
/
/login
/register
/verify-email
/lobby
/rooms/:roomId
/games/:gameId
/profile
/profile/history
/ai
/ai/:aiId
/rankings
```

### 2.4 页面职责划分

#### 2.4.1 登录页

功能：

- 邮箱密码登录
- 跳转注册
- 记住登录状态

组件建议：

- `LoginForm`
- `AuthBackground`

#### 2.4.2 注册页

功能：

- 输入邮箱、用户名、密码
- 发送邮箱验证码
- 完成注册

关键校验：

- 邮箱格式
- 用户名长度
- 密码强度
- 验证码时效提示

#### 2.4.3 大厅页

功能：

- 显示当前用户信息
- 快速创建房间
- 输入房间号加入
- 查看公开房间列表
- 查看 AI 图鉴入口
- 查看排行榜入口

组件建议：

- `UserSummaryCard`
- `QuickJoinPanel`
- `RoomListTable`
- `CreateRoomDialog`
- `AiShowcaseBanner`

#### 2.4.4 房间等待页

功能：

- 展示座位
- 玩家加入/离开动画
- 房主设置房间参数
- 房主添加 AI
- 玩家准备
- 房主点击开始

组件建议：

- `SeatGrid`
- `RoomSettingsCard`
- `RoomPlayerCard`
- `AddAiDrawer`
- `ReadyButton`
- `RoomChatPanel`

#### 2.4.5 游戏桌页面

功能：

- 公共牌与底池显示
- 各玩家头像、筹码、行动状态
- 自己手牌显示
- 倒计时显示
- 操作面板
- 本局日志
- 结算弹窗

组件建议：

- `PokerTableCanvas` 或 `PokerTableBoard`
- `PlayerSeat`
- `SelfHandPanel`
- `BoardCards`
- `PotInfo`
- `ActionControls`
- `CountdownRing`
- `GameLogPanel`
- `SettlementModal`

### 2.5 状态管理细化

#### 2.5.1 auth store

管理：

- access token
- refresh token 标识
- 是否登录
- 当前用户 ID

动作：

- login
- logout
- refreshSession
- fetchMe

#### 2.5.2 lobby store

管理：

- 房间列表
- 筛选条件
- 当前分页
- 当前加载状态

动作：

- fetchRooms
- createRoom
- joinByCode

#### 2.5.3 room store

管理：

- 当前房间详情
- 成员列表
- 座位图
- 准备状态
- 房间快照版本

动作：

- fetchRoomDetail
- applyRoomSnapshot
- toggleReady
- addAi
- removeAi
- leaveRoom

#### 2.5.4 game store

管理：

- 当前游戏 ID
- 当前阶段
- 当前行动座位
- 公共牌
- 手牌
- 底池
- 玩家筹码变化
- 最近动作日志

动作：

- loadGame
- applyGameEvent
- submitAction
- settleGame

### 2.6 HTTP 与 WebSocket 协作

前端状态同步推荐以下规则：

- 首次进入页面使用 HTTP 拉取完整数据
- 进入房间后建立 WebSocket
- 后续变更以 WebSocket 增量事件为主
- 断线重连后重新请求 `room_snapshot`

事件处理顺序：

1. 接收事件
2. 校验版本号
3. 更新对应 store
4. 触发 UI 局部刷新

### 2.7 前端数据类型建议

#### 2.7.1 RoomSnapshot

```ts
interface RoomSnapshot {
  room: RoomInfo
  players: RoomPlayer[]
  game: GameSnapshot | null
  version: number
  serverTime: string
}
```

#### 2.7.2 GameSnapshot

```ts
interface GameSnapshot {
  id: number
  phase: 'preflop' | 'flop' | 'turn' | 'river' | 'showdown' | 'settled'
  boardCards: string[]
  potAmount: number
  currentBetAmount: number
  actionSeatNo: number | null
  actionDeadlineAt: string | null
  players: GamePlayerState[]
  actionLogs: GameActionLog[]
}
```

### 2.8 前端异常状态设计

必须单独处理以下状态：

- HTTP 401：登录过期
- 房间不存在
- 房间已满
- 房间已开局且禁止中途加入
- 当前不是你的行动回合
- 重复提交动作
- WebSocket 断开
- 图片上传失败

建议所有异常统一用：

- 顶部 message
- 局部 error state
- retry 按钮

### 2.9 前端可测试性设计

为了便于测试，建议：

- 业务逻辑放 store 和 composable，不写死在页面
- 所有 API 封装独立模块
- WebSocket 事件分发独立 service
- 纯 UI 组件尽量无副作用

## 3. 更详细的后端设计

### 3.1 后端目录结构建议

```text
backend/
  app/
    api/
      deps.py
      auth.py
      users.py
      files.py
      ai.py
      rooms.py
      games.py
      rankings.py
      admin.py
      websocket.py
    core/
      config.py
      security.py
      logging.py
      exceptions.py
      constants.py
    db/
      base.py
      session.py
      models/
      migrations/
    engine/
      card.py
      deck.py
      hand_rank.py
      evaluator.py
      action_validator.py
      side_pot.py
      state_machine.py
      settlement.py
      snapshot_builder.py
    repositories/
      user_repo.py
      ai_repo.py
      room_repo.py
      game_repo.py
      file_repo.py
    schemas/
      auth.py
      user.py
      ai.py
      room.py
      game.py
      common.py
      ws.py
    services/
      auth_service.py
      email_service.py
      user_service.py
      file_service.py
      ai_service.py
      room_service.py
      room_runtime_service.py
      game_service.py
      settlement_service.py
      ranking_service.py
      websocket_service.py
    ws/
      connection_manager.py
      event_bus.py
      serializers.py
    tasks/
      send_email.py
      image_process.py
    main.py
  tests/
```

### 3.2 领域边界建议

后端拆分建议遵循以下边界：

- `auth_service` 只处理认证
- `room_service` 处理房间生命周期
- `game_service` 处理对局发起与动作提交
- `engine` 只处理扑克规则，不接触 HTTP/数据库
- `websocket_service` 只负责连接和广播

这能避免“路由层直接写所有逻辑”的失控情况。

### 3.3 房间运行态与持久化分离

建议将房间状态分成两层：

#### 持久化层

存数据库：

- 房间配置
- 成员信息
- 对局结果
- 历史动作

#### 运行态层

存 Redis 或进程内缓存：

- 当前谁在行动
- 当前倒计时
- 当前可执行动作
- 实时筹码变化
- 当前未落库快照

### 3.4 请求流设计

#### 3.4.1 创建房间

流程：

1. 鉴权
2. 校验参数
3. 写入 `rooms`
4. 写入房主 `room_players`
5. 初始化 Redis 房间快照
6. 返回房间详情

#### 3.4.2 加入房间

流程：

1. 鉴权
2. 查询房间状态
3. 校验房间人数、密码、开局状态
4. 分配空座位
5. 写入 `room_players`
6. 更新 Redis 快照
7. 广播 `player_joined`

#### 3.4.3 开始对局

流程：

1. 校验发起人是否房主
2. 校验人数和准备状态
3. 创建 `games`
4. 生成牌堆
5. 初始化 `game_players`
6. 生成首个快照
7. 广播 `game_started`

#### 3.4.4 玩家提交动作

流程：

1. 校验是否属于当前房间
2. 校验当前是否轮到该玩家
3. 校验动作合法性
4. 写入 `game_actions`
5. 更新游戏状态机
6. 如有需要推进阶段
7. 若结算则写 `game_results`、`rating_logs`、`chip_logs`
8. 广播 `action_applied` 或 `game_settled`

### 3.5 状态机设计

建议明确游戏状态机：

#### 3.5.1 房间状态

- `waiting`
- `starting`
- `playing`
- `settling`
- `closed`

#### 3.5.2 单局状态

- `init`
- `preflop`
- `flop`
- `turn`
- `river`
- `showdown`
- `settled`

#### 3.5.3 玩家状态

- `active`
- `folded`
- `all_in`
- `disconnected`
- `out`

### 3.6 AI 服务详细设计

AI 决策建议分三层：

#### 第一层：牌力评估

输入：

- 手牌
- 公共牌
- 人数
- 底池赔率

输出：

- 当前牌力评分
- 胜率估计

#### 第二层：人格修正

用 `strategy_profile` 修正：

- 是否偏向激进加注
- 是否更愿意跟注
- 是否容易诈唬

#### 第三层：动作采样

在合法动作集合中按权重选择动作。

例如：

```json
{
  "legal_actions": ["fold", "call", "raise"],
  "weights": {
    "fold": 0.12,
    "call": 0.46,
    "raise": 0.42
  }
}
```

### 3.7 WebSocket 设计

#### 3.7.1 连接鉴权

连接时带 token：

- Query 参数
- 或首帧鉴权消息

建议首帧鉴权：

- 更易统一错误处理
- 避免 token 暴露到 URL 日志

#### 3.7.2 连接管理

`ConnectionManager` 需要维护：

- 用户 ID -> 连接列表
- 房间 ID -> 连接列表
- 连接 ID -> 用户信息

#### 3.7.3 广播策略

广播分三级：

- 全房间广播
- 指定用户广播
- 排除自己广播

#### 3.7.4 断线恢复

断线后：

- 标记用户临时离线
- 允许一定时间内重连
- 超时后根据规则自动 fold/check

### 3.8 邮件与上传服务

#### 邮件服务

建议异步化：

- 验证码发送任务入队
- 后端接口快速返回

#### 上传服务

处理流程：

1. 接收文件
2. 校验类型大小
3. 保存原图
4. 生成头像缩略图
5. 写 `files`
6. 更新用户头像引用

### 3.9 排行榜设计

排行榜可以分：

- 用户积分榜
- AI 积分榜
- 总盈利榜
- 胜率榜

实现方式建议：

- 初期直接基于 PostgreSQL 查询
- 后期将 Top N 缓存到 Redis

### 3.10 错误码体系

建议定义统一业务错误码：

- `AUTH_40101` token 无效
- `AUTH_40102` 邮箱未验证
- `ROOM_40401` 房间不存在
- `ROOM_40901` 房间已满
- `ROOM_40902` 房间已开局
- `ROOM_40301` 非房主无权操作
- `GAME_40901` 当前不是你的回合
- `GAME_40902` 动作不合法
- `GAME_40903` 重复请求

统一响应示例：

```json
{
  "code": "GAME_40902",
  "message": "illegal action in current game phase",
  "detail": {
    "phase": "turn",
    "allowed_actions": ["fold", "call"]
  }
}
```

## 4. 单元测试与测试方案

### 4.1 测试目标

这个项目的测试重点不是“页面能不能渲染”，而是确保：

- 扑克规则正确
- 房间状态流转正确
- 实时事件顺序正确
- 结算逻辑正确
- AI 决策至少合法

### 4.2 测试分层

建议分成四层：

1. 单元测试
2. 服务层测试
3. API 集成测试
4. 前端组件与状态测试

### 4.3 后端单元测试重点

#### 4.3.1 牌型识别测试

必须覆盖：

- 高牌
- 一对
- 两对
- 三条
- 顺子
- 同花
- 葫芦
- 四条
- 同花顺
- 皇家同花顺

示例用例：

- 给定 7 张牌，判断最佳 5 张牌型
- 两名玩家同为顺子时比较大小
- 公共牌成牌时比较踢脚

#### 4.3.2 动作合法性测试

必须覆盖：

- 当前玩家不在行动位
- 已 fold 玩家不可再操作
- 已 all-in 玩家不可再操作
- call 金额不足
- raise 未达到最小加注
- 无需跟注时不可 call，只能 check/bet

#### 4.3.3 状态机测试

必须覆盖：

- preflop -> flop
- flop -> turn
- turn -> river
- river -> showdown
- 单人存活直接结算
- 多人 all-in 后自动翻完公共牌

#### 4.3.4 边池结算测试

这是最关键的一组测试。

至少覆盖：

- 2 人 all-in
- 3 人不同筹码 all-in
- 主池和边池分别归属不同玩家
- 平分底池
- 奇数筹码处理规则

#### 4.3.5 AI 决策测试

测试目标：

- AI 决策必须在合法动作集合内
- 在强牌下更偏向加注
- 在弱牌下不应长期高概率 all-in
- 参数变化确实影响决策分布

### 4.4 服务层测试重点

#### room service

测试：

- 创建房间成功
- 房间号唯一
- 房间满员无法加入
- 非房主无法添加 AI
- 房主可移除 AI

#### game service

测试：

- 所有玩家 ready 后可开局
- 不满足人数不能开局
- 非当前玩家操作被拒绝
- 合法动作写入日志并推进状态
- 结算后写入结果和积分日志

### 4.5 API 集成测试

建议用 `pytest + httpx + TestClient`。

需要覆盖：

- 注册
- 登录
- 获取当前用户
- 创建房间
- 加入房间
- 准备
- 开始游戏
- 提交玩家动作
- 获取结算结果

重点校验：

- HTTP 状态码
- 返回结构
- 数据库落库结果

### 4.6 WebSocket 测试

建议覆盖：

- 成功连接并鉴权
- 加入房间后收到快照
- 玩家加入广播
- 玩家操作广播
- 断线重连后收到最新快照
- 非房间成员不得订阅该房间消息

### 4.7 前端测试方案

前端建议使用：

- `Vitest`
- `Vue Test Utils`
- `Testing Library`

测试层次：

#### 组件测试

测试重点：

- `PlayerSeat` 正确展示头像、名称、筹码、状态
- `ActionControls` 根据合法动作启用/禁用按钮
- `CountdownRing` 倒计时变化
- `SettlementModal` 显示赢家与收益

#### Store 测试

测试重点：

- `roomStore.applyRoomSnapshot`
- `gameStore.applyGameEvent`
- `authStore.login/logout`

#### 页面测试

测试重点：

- 登录页表单校验
- 大厅页创建房间流程
- 房间页准备状态变化

### 4.8 测试目录建议

```text
backend/tests/
  conftest.py
  unit/
    test_hand_rank.py
    test_action_validator.py
    test_side_pot.py
    test_state_machine.py
    test_ai_decision.py
  services/
    test_room_service.py
    test_game_service.py
    test_auth_service.py
  api/
    test_auth_api.py
    test_room_api.py
    test_game_api.py
  ws/
    test_room_socket.py

frontend/src/tests/
  components/
    PlayerSeat.spec.ts
    ActionControls.spec.ts
  stores/
    room.spec.ts
    game.spec.ts
  views/
    LoginView.spec.ts
    LobbyView.spec.ts
```

### 4.9 测试数据工厂

强烈建议提供测试工厂：

- `UserFactory`
- `AiFactory`
- `RoomFactory`
- `GameFactory`

优势：

- 减少重复造数据
- 用例更易读
- 更利于构造复杂结算场景

### 4.10 覆盖率建议

建议最低目标：

- `engine/` 覆盖率 90% 以上
- `services/` 覆盖率 80% 以上
- API 层覆盖核心主流程
- 前端 store 覆盖关键逻辑

### 4.11 自动化测试执行建议

本地开发：

- 每次提交前跑后端单元测试
- 房间/结算逻辑变更时跑全量引擎测试

CI 建议：

1. 安装依赖
2. 跑后端 lint
3. 跑前端 lint
4. 跑后端单元测试
5. 跑前端单元测试
6. 生成覆盖率报告

## 5. 推荐的实施顺序

如果要进入开发阶段，建议按以下顺序落地：

1. 先建数据库模型和 Alembic 初始迁移
2. 实现后端认证、用户、房间基础接口
3. 实现房间 WebSocket 和快照机制
4. 独立开发扑克引擎并先写完单元测试
5. 接入前端大厅、房间、牌桌页面
6. 最后接入 AI 决策和角色表现层

## 6. 下一步建议

基于目前这两份文档，下一步最值得立即产出的文档是：

- API 接口详细定义文档
- 数据库 ER 图
- 房间与对局状态机时序图
- 50 个 AI 配置模板规范

如果你愿意，我下一步可以直接继续为你输出：

1. 可直接开发用的 API 文档
2. 数据库 ER 图说明
3. Vue 和 FastAPI 的项目初始化骨架

