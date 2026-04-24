# 前端框架与设计规范

本文档用于确定本项目的前端技术框架、视觉风格、页面布局与组件设计规划。目标是让后续开发在统一约束下推进，避免功能和风格两条线互相打架。

## 1. 前端定位

前端需要同时承担两种体验：

- 在大厅和房间中，提供有角色氛围的“二次元酒馆感”
- 在正式牌桌中，提供清晰、低干扰、强信息密度的德州扑克操作体验

因此前端不是纯装饰型 UI，而是“氛围外壳 + 专业牌桌内核”的双层结构。

## 2. 技术框架定案

### 2.1 核心技术栈

- `Vue 3`
- `TypeScript`
- `Vite`
- `Pinia`
- `Vue Router`
- `Axios`
- `VueUse`
- `Sass` 或 `PostCSS + CSS Variables`
- `Vitest`
- `Vue Test Utils`

### 2.2 UI 方案

不建议深度依赖通用 UI 组件库来决定视觉风格。建议采用：

- 基础表单和反馈组件可少量使用 `Naive UI`
- 核心页面组件全部自定义

原因：

- 大厅、房间、牌桌都需要强主题化
- 通用后台型组件库很容易把界面拉向“管理后台感”
- 牌桌和座位系统本身就不适合套通用卡片组件

### 2.3 前端工程目录

```text
frontend/
  src/
    api/
    assets/
      icons/
      images/
      avatars/
      textures/
    components/
      base/
      auth/
      lobby/
      room/
      table/
      profile/
      ai/
    composables/
    constants/
    layouts/
    router/
    stores/
    styles/
      tokens.css
      theme.css
      motion.css
      utilities.css
    types/
    utils/
    views/
      auth/
      lobby/
      room/
      game/
      profile/
      ai/
      ranking/
```

### 2.4 状态管理

固定拆分为以下 store：

- `authStore`
- `userStore`
- `lobbyStore`
- `roomStore`
- `gameStore`
- `socketStore`
- `uiStore`

其中：

- `uiStore` 专门管理全局提示、抽屉开关、全局 loading 和移动端适配状态
- 游戏状态不要塞进组件本地状态，必须集中在 `gameStore`

## 3. 视觉风格定案

### 3.1 核心风格关键词

前端风格关键词固定为：

- 二次元酒馆风
- 克制的暖色竞技感
- 低花哨度
- 牌桌优先

### 3.2 视觉策略

整体视觉分两层：

#### 外层：大厅 / 房间

强调：

- 木质
- 深酒红
- 烛光暖金
- 铜质边角
- 羊皮纸感信息面板

效果目标：

- 让用户感觉自己进入一个“角色们聚集的牌局酒馆”
- 有轻微故事氛围，但不做重剧情 UI

#### 内层：牌桌 / 对局

强调：

- 深绿或深棕桌布
- 高对比扑克牌面
- 清晰筹码色块
- 克制的金属边线
- 非花哨的功能型按钮

效果目标：

- 让用户在 1 秒内分清：牌、底池、当前行动位、自己可用操作

### 3.3 明确禁止的方向

禁止出现以下风格特征：

- 赛博霓虹蓝紫
- 大量玻璃拟态
- 泛滥发光描边
- 抽卡手游首页式超密集装饰
- 到处都是圆角卡片和悬浮阴影
- 大面积角色立绘压住牌桌主体

### 3.4 色彩体系

建议采用一组稳定的主题色，而不是页面各自发挥。

#### 主背景色

- `--bg-canvas`: 偏暖深棕黑，用于整体背景
- `--bg-panel`: 深木棕，用于大面板
- `--bg-soft`: 羊皮纸浅米色，用于文本信息区

#### 品牌色

- `--brand-wine`: 酒红色，作为品牌识别主色
- `--brand-gold`: 暖金色，作为重点描边与强调
- `--brand-copper`: 铜棕色，作为次级装饰

#### 语义色

- `--success`: 低饱和苔绿色
- `--warning`: 琥珀色
- `--danger`: 暗朱红
- `--info`: 灰蓝褐色，不使用纯冷蓝

#### 牌桌专用色

- `--table-felt`: 深墨绿色
- `--table-rail`: 深胡桃木色
- `--chip-highlight`: 温金色

### 3.5 字体策略

建议采用“双字体体系”：

- 标题字体：更有角色感和酒馆感的衬线或展示字体
- 正文字体：清晰耐读的现代中文无衬线

原则：

- 标题可有风格，但不能难读
- 数字与筹码金额必须清晰
- 对局按钮、底池数额、倒计时使用更稳定的数字表现

如果首期不引入外部商用字体，建议先预留 token：

- `--font-display`
- `--font-body`
- `--font-number`

### 3.6 图像与装饰原则

装饰使用位置：

- 登录页背景
- 大厅顶部横幅
- 房间边框与 AI 卡片

装饰避免位置：

- 手牌区
- 公共牌区
- 操作区
- 倒计时附近

规则：

- 装饰只放边缘，不放核心信息层
- 角色图像只做辅助辨识，不占主操作区域

## 4. 页面级布局规划

### 4.1 页面结构总则

页面分成三种布局：

1. `AuthLayout`
2. `LoungeLayout`
3. `TableLayout`

### 4.2 AuthLayout

用于：

- 登录页
- 注册页

布局结构：

- 左侧为品牌叙事区域
- 右侧为表单区域

风格：

- 带酒馆夜色背景
- 轻量装饰，不喧宾夺主

### 4.3 LoungeLayout

用于：

- 大厅
- 房间等待页
- AI 图鉴
- 排行榜

布局结构：

- 顶部导航
- 左侧个人资料与快捷入口
- 中心主内容区
- 右侧活动信息 / 房间信息 / AI 推荐

特点：

- 大厅可以有更明显的酒馆空间感
- 使用分区式布局，不要满屏统一卡片网格

### 4.4 TableLayout

用于：

- 牌桌对局页

布局结构建议：

- 中央：牌桌核心区域
- 下方：自己的手牌和操作区
- 四周：玩家座位信息
- 侧边：日志、聊天、AI 语气泡入口

最重要的规则：

- 牌桌中心和底部操作区必须始终占据最强视觉权重
- 玩家资料面板必须压缩，不可过厚
- AI 立绘最多只作为边侧可折叠信息，不常驻霸屏

## 5. 页面规划

### 5.1 登录页

目标：

- 让用户快速进入
- 第一眼建立“二次元酒馆扑克”认知

核心模块：

- 品牌标题
- 登录表单
- 注册入口
- 轻量背景插画

### 5.2 注册页

目标：

- 清晰完成邮箱注册流程

核心模块：

- 邮箱输入
- 用户名输入
- 密码输入
- 邮箱验证码输入
- 发送验证码按钮

### 5.3 大厅页

目标：

- 快速建房或进房
- 同时感受到产品氛围和 AI 角色特色

建议模块：

- 顶部欢迎区
- 快速加入区
- 房间列表区
- AI 角色推荐区
- 排行榜摘要

### 5.4 房间等待页

目标：

- 清楚看到座位状态
- 方便房主配置
- 快速开始游戏

建议模块：

- 房间信息栏
- 座位区
- 房主控制区
- AI 添加区
- 聊天区

### 5.5 牌桌页

目标：

- 对局信息明确
- 操作顺滑
- 视觉重心始终稳定

建议模块：

- 中央桌面
- 公共牌与底池
- 座位环形布局
- 自己手牌区
- 操作区
- 回合日志

### 5.6 AI 图鉴页

目标：

- 展示 50 个 AI 的角色感
- 强化收藏和辨识度

建议模块：

- AI 筛选
- AI 角色卡
- 详情侧栏

## 6. 设计 Token 体系

建议从第一天开始建立设计 token，而不是写散落样式。

### 6.1 色彩 token

```css
:root {
  --bg-canvas: oklch(0.18 0.02 40);
  --bg-panel: oklch(0.24 0.03 38);
  --bg-soft: oklch(0.92 0.03 85);

  --brand-wine: oklch(0.46 0.14 20);
  --brand-gold: oklch(0.74 0.12 82);
  --brand-copper: oklch(0.54 0.08 55);

  --table-felt: oklch(0.32 0.06 155);
  --table-rail: oklch(0.26 0.03 42);

  --text-primary: oklch(0.93 0.01 80);
  --text-secondary: oklch(0.78 0.02 70);
  --text-muted: oklch(0.62 0.02 65);
}
```

### 6.2 间距 token

```css
:root {
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;
  --space-8: 64px;
}
```

### 6.3 圆角 token

建议整体不要太圆润。

```css
:root {
  --radius-sm: 8px;
  --radius-md: 14px;
  --radius-lg: 22px;
  --radius-pill: 999px;
}
```

### 6.4 阴影 token

阴影要克制，避免后台风悬浮卡片感。

```css
:root {
  --shadow-soft: 0 10px 30px color-mix(in oklab, black 22%, transparent);
  --shadow-panel: 0 16px 40px color-mix(in oklab, black 28%, transparent);
}
```

## 7. 组件体系规划

组件体系分四层：

1. 基础组件
2. 业务组件
3. 场景组件
4. 页面容器

### 7.1 基础组件 Base

这些组件只解决通用交互，不带强业务语义。

建议组件：

- `BaseButton`
- `BaseInput`
- `BaseSelect`
- `BaseTabs`
- `BaseBadge`
- `BaseAvatar`
- `BaseTooltip`
- `BaseDrawer`
- `BaseEmpty`
- `BaseCountdown`

设计要求：

- 所有按钮有统一高度体系
- 主次按钮明确
- 不要每个组件各自发明圆角、阴影和描边

### 7.2 大厅业务组件

建议组件：

- `LobbyHero`
- `QuickJoinForm`
- `CreateRoomPanel`
- `PublicRoomList`
- `RoomListItem`
- `AiFeaturedStrip`
- `RankingPreview`
- `UserSummaryPanel`

### 7.3 房间业务组件

建议组件：

- `RoomHeaderBar`
- `SeatMap`
- `SeatSlot`
- `RoomPlayerPill`
- `RoomSettingsPanel`
- `RoomActionBar`
- `AiPickerPanel`
- `ReadyStateIndicator`
- `RoomChatPanel`

设计原则：

- 房间页的重点是“谁坐在哪、谁准备了、还差谁”
- AI 添加面板应是侧边抽屉或侧栏，不建议用厚重弹窗

### 7.4 牌桌业务组件

这是最关键的一层。

建议组件：

- `PokerTable`
- `PlayerSeat`
- `PlayerSeatCompact`
- `BoardCards`
- `HoleCards`
- `PotDisplay`
- `ActionControls`
- `BetSlider`
- `TurnIndicator`
- `DealerButton`
- `ChipStackView`
- `GamePhaseBanner`
- `ActionLogPanel`
- `SettlementPanel`
- `PlayerSpeechBubble`

其中优先级最高的组件是：

- `PlayerSeat`
- `BoardCards`
- `HoleCards`
- `ActionControls`

### 7.5 AI 组件

建议组件：

- `AiCharacterCard`
- `AiStatPanel`
- `AiPersonalityTags`
- `AiDialogueBubble`
- `AiSelectionList`

规则：

- AI 组件可以更有角色味，但不能强行套进牌桌主信息区域

## 8. 核心组件详细规范

### 8.1 PlayerSeat

职责：

- 展示头像、昵称、积分、筹码、当前状态
- 显示是否为庄家、是否当前行动、是否弃牌、是否 all-in

结构：

- 头像
- 名称
- 剩余筹码
- 状态标签
- 倒计时细边提示

交互：

- 当前行动位有明显高亮
- 弃牌状态降饱和
- all-in 状态用高对比标签

### 8.2 BoardCards

职责：

- 展示 5 张公共牌
- 展示当前阶段

要求：

- 牌面必须高对比
- 翻牌动画短促、干净
- 不要做花哨光效

### 8.3 HoleCards

职责：

- 显示自己的两张手牌
- 支持 hover/点击查看细节

要求：

- 尺寸在桌面端足够明显
- 移动端保持可读

### 8.4 ActionControls

职责：

- 提供 `fold/check/call/bet/raise/all-in`

要求：

- 主操作按钮按危险度和常用度排序
- 不可用动作禁用而不是隐藏
- 当前需跟注金额必须明确显示

建议布局：

- 左：弃牌
- 中：check/call
- 右：bet/raise/all-in

### 8.5 PotDisplay

职责：

- 显示主池、边池、当前最大下注

要求：

- 数字对齐清晰
- 边池出现时结构不能混乱

## 9. 响应式策略

### 9.1 断点建议

- `>= 1440px` 大桌面
- `>= 1024px` 标准桌面
- `>= 768px` 平板
- `< 768px` 手机

### 9.2 移动端策略

移动端不应照搬桌面布局，必须重排：

- 玩家座位压缩为环绕小卡
- 日志与聊天折叠到抽屉
- 操作区固定底部
- 自己手牌与操作区始终可见

### 9.3 响应式优先级

无论什么尺寸，都必须保证：

- 当前行动位清晰
- 手牌与公共牌清晰
- 操作区一屏可达

## 10. 动效策略

动效只用于状态表达，不用于炫技。

### 10.1 允许的动效

- 页面进入淡入和轻位移
- 翻牌动画
- 当前行动位呼吸式边缘高亮
- 筹码变化数字短促浮动
- 结算时赢家高亮

### 10.2 禁止的动效

- 大面积发光脉冲
- 频繁粒子效果
- 弹跳式按钮反馈
- 长时间角色立绘演出

### 10.3 时长建议

- 微交互：`120ms - 180ms`
- 卡牌翻开：`220ms - 320ms`
- 面板进出：`220ms - 280ms`

## 11. 页面开发优先级

建议前端先按这个顺序实现：

1. 设计 token 和基础样式层
2. `AuthLayout` 与登录/注册页
3. 大厅页
4. 房间等待页
5. 牌桌页核心组件
6. AI 图鉴和个人资料页

## 12. 第一版组件开发清单

首批必须先做的组件：

- `BaseButton`
- `BaseInput`
- `BaseAvatar`
- `LobbyHero`
- `PublicRoomList`
- `SeatSlot`
- `PlayerSeat`
- `BoardCards`
- `HoleCards`
- `PotDisplay`
- `ActionControls`
- `ActionLogPanel`

这套组件完成后，前端主流程就能跑起来。

## 13. 实施建议

前端实现时必须坚持两个底线：

1. 不要让“二次元风”演变成到处堆装饰
2. 不要让“功能优先”变成普通后台风扑克界面

正确方向应该是：

- 大厅和房间让人记住这是一个有角色氛围的酒馆扑克产品
- 牌桌让人觉得这是一个真正可以稳定对战的扑克系统

