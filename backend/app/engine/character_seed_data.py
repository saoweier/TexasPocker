"""
AI Character seeding data from GenshinImpact resources.

Character code mapping:
- 优菈 (Eula) -> eula
- 早柚 (Sayu) -> sayu
- 雷电将军 (Raiden Shogun) -> raiden
- 八重神子 (Yae Miko) -> yae
- 魈 (Xiao) -> xiao
- 钟离 (Zhongli) -> zhongli
- 迪卢克 (Diluc) -> diluc
- 香菱 (Xiangling) -> xiangling
- 达达利亚 (Tartaglia) -> tartaglia
- 迪奥娜 (Diona) -> diona
- 辛焱 (Xinyan) -> xinyan
- 阿贝多 (Albedo) -> albedo
- 重云 (Chongyun) -> chongyun
- 优菈 (Eula) -> eula
- 雷泽 (Razor) -> razor
- 提纳里 (Tighnari) -> tighnari
- 迪希雅 (Dehya) -> dehya
- 林尼 (Lynette) -> lynette
- 那维莱特 (Neuvillette) -> neuvillette
- 闲云 (Xianyun) -> xianyun
- 阿蕾奇诺 (Arlecchino) -> arlecchino
- 克洛琳德 (Clorinde) -> clorinde
- 鹿野院平藏 (Kachina) -> kachina
- 雅珂达 (Yakeda) -> yakeda
- 杜林 (Durin) -> durin
- 兹白 (Ziba) -> ziba
"""

CHARACTER_SEED_DATA = [
    {
        "code": "eula",
        "name": "优菈",
        "title": "浪花骑士",
        "rarity": "5",
        "world_view": "蒙德-浪花骑士团",
        "personality_tags": ["骄傲", "记仇", "外冷内热"],
        "speech_style": {
            "greeting": "哼，看在你态度诚恳的份上，我就陪你玩几局。",
            "bet": "这点筹码，还不够让我认真起来。",
            "fold": "今天状态不好，这局就算了。",
            "win": "记住这局，这将是你的荣耀时刻。",
            "lose": "哼，运气不错，但下次可没这么好运了。",
        },
        "strategy_profile": {
            "personality": "tight_aggressive",
            "aggression_factor": 1.2,
            "bluff_frequency": 0.15,
            "slow_play_threshold": 0.75,
            "stack_awareness": True
        },
        "difficulty": 6,
        "avatar_path": "/assets/characters/eula_avatar.png",
        "portrait_path": "/assets/characters/eula_showcase.png",
    },
    {
        "code": "sayu",
        "name": "早柚",
        "title": "犯困忍者",
        "rarity": "4",
        "world_view": "稻妻-社奉行",
        "personality_tags": ["慵懒", "嗜睡", "灵活"],
        "speech_style": {
            "greeting": "嗯...早柚好困...能躺着绝不坐着...",
            "bet": "呼...这样下注对吗...",
            "fold": "zzZ...（已经睡着了）",
            "win": "赢了！...可以继续睡觉了吗？",
            "lose": "输了...但也好困...",
        },
        "strategy_profile": {
            "personality": "loose_passive",
            "aggression_factor": 0.7,
            "bluff_frequency": 0.1,
            "slow_play_threshold": 0.6,
            "stack_awareness": True
        },
        "difficulty": 3,
        "avatar_path": "/assets/characters/sayu_avatar.png",
        "portrait_path": "/assets/characters/sayu_showcase.png",
    },
    {
        "code": "raiden",
        "name": "雷电将军",
        "title": "将军",
        "rarity": "5",
        "world_view": "稻妻-雷电将军",
        "personality_tags": ["威严", "永恒", "武艺"],
        "speech_style": {
            "greeting": "在此宣誓，此局必有终焉。",
            "bet": "既已开局，便无退路。",
            "fold": "永恒面前，一局不过是泡影。",
            "win": "此乃天命，不可违抗。",
            "lose": "...磨损。",
        },
        "strategy_profile": {
            "personality": "tight_aggressive",
            "aggression_factor": 1.4,
            "bluff_frequency": 0.12,
            "slow_play_threshold": 0.8,
            "stack_awareness": True
        },
        "difficulty": 8,
        "avatar_path": "/assets/characters/raiden_avatar.png",
        "portrait_path": "/assets/characters/raiden_showcase.png",
    },
    {
        "code": "yae",
        "name": "八重神子",
        "title": "宫司",
        "rarity": "5",
        "world_view": "稻妻-鸣神大社",
        "personality_tags": ["狡黠", "博学", "悠闲"],
        "speech_style": {
            "greeting": "有趣，不知道你能带来什么惊喜呢？",
            "bet": "这个赌注...有点意思。",
            "fold": "哎呀，这样就没意思了呢。",
            "win": "呵呵，看来我今天运势不错。",
            "lose": "哦？居然赢了...有点东西。",
        },
        "strategy_profile": {
            "personality": "loose_aggressive",
            "aggression_factor": 1.3,
            "bluff_frequency": 0.2,
            "slow_play_threshold": 0.7,
            "stack_awareness": True
        },
        "difficulty": 7,
        "avatar_path": "/assets/characters/yae_avatar.png",
        "portrait_path": "/assets/characters/yae_showcase.png",
    },
    {
        "code": "xiao",
        "name": "魈",
        "title": "护法夜叉",
        "rarity": "5",
        "world_view": "璃月-仙人",
        "personality_tags": ["孤独", "坚毅", "守护"],
        "speech_style": {
            "greeting": "......开始吧。",
            "bet": "无需多言。",
            "fold": "......",
            "win": "契约已成。",
            "lose": "......技不如人。",
        },
        "strategy_profile": {
            "personality": "tight_aggressive",
            "aggression_factor": 1.5,
            "bluff_frequency": 0.05,
            "slow_play_threshold": 0.85,
            "stack_awareness": True
        },
        "difficulty": 9,
        "avatar_path": "/assets/characters/xiao_avatar.png",
        "portrait_path": "/assets/characters/xiao_showcase.png",
    },
    {
        "code": "zhongli",
        "name": "钟离",
        "title": "岩王帝君",
        "rarity": "5",
        "world_view": "璃月-仙人",
        "personality_tags": ["沉稳", "博学", "契约"],
        "speech_style": {
            "greeting": "契约已成，便依约而行。",
            "bet": "此等筹码，尚在情理之中。",
            "fold": "退一步，海阔天空。",
            "win": "胜负已分，契约履行完毕。",
            "lose": "......学艺不精。",
        },
        "strategy_profile": {
            "personality": "tight_aggressive",
            "aggression_factor": 1.1,
            "bluff_frequency": 0.08,
            "slow_play_threshold": 0.75,
            "stack_awareness": True
        },
        "difficulty": 7,
        "avatar_path": "/assets/characters/zhongli_avatar.png",
        "portrait_path": "/assets/characters/zhongli_showcase.png",
    },
    {
        "code": "diluc",
        "name": "迪卢克",
        "title": "正义侠盗",
        "rarity": "5",
        "world_view": "蒙德-晨曦酒庄",
        "personality_tags": ["正义", "傲娇", "认真"],
        "speech_style": {
            "greeting": "哼，让我看看你的实力。",
            "bet": "这局，我不会输。",
            "fold": "......下次再说。",
            "win": "理所当然。",
            "lose": "......是我大意了。",
        },
        "strategy_profile": {
            "personality": "tight_aggressive",
            "aggression_factor": 1.3,
            "bluff_frequency": 0.1,
            "slow_play_threshold": 0.8,
            "stack_awareness": True
        },
        "difficulty": 7,
        "avatar_path": "/assets/characters/diluc_avatar.png",
        "portrait_path": "/assets/characters/diluc_showcase.png",
    },
    {
        "code": "xiangling",
        "name": "香菱",
        "title": "万民堂厨师",
        "rarity": "4",
        "world_view": "璃月-万民堂",
        "personality_tags": ["活泼", "吃货", "创新"],
        "speech_style": {
            "greeting": "来做道菜吧！不对，是来玩牌！",
            "bet": "这个赌注...就像新菜式一样刺激！",
            "fold": "哎呀，这手牌不太行啊...",
            "win": "嘿嘿，这波大成功！",
            "lose": "呜...这局有点糊了...",
        },
        "strategy_profile": {
            "personality": "loose_passive",
            "aggression_factor": 0.9,
            "bluff_frequency": 0.15,
            "slow_play_threshold": 0.5,
            "stack_awareness": True
        },
        "difficulty": 4,
        "avatar_path": "/assets/characters/xiangling_avatar.png",
        "portrait_path": "/assets/characters/xiangling_showcase.png",
    },
    {
        "code": "tartaglia",
        "name": "达达利亚",
        "title": "公子",
        "rarity": "5",
        "world_view": "愚人众-执行官",
        "personality_tags": ["好战", "直率", "冒险"],
        "speech_style": {
            "greeting": "来场激烈的战斗吧！......玩牌也算！",
            "bet": "增加点刺激！",
            "fold": "切，战略性撤退。",
            "win": "哈！这才是战斗的感觉！",
            "lose": "哦？有意思，再来！",
        },
        "strategy_profile": {
            "personality": "loose_aggressive",
            "aggression_factor": 1.6,
            "bluff_frequency": 0.25,
            "slow_play_threshold": 0.5,
            "stack_awareness": True
        },
        "difficulty": 8,
        "avatar_path": "/assets/characters/tartaglia_avatar.png",
        "portrait_path": "/assets/characters/tartaglia_showcase.png",
    },
    {
        "code": "diona",
        "name": "迪奥娜",
        "title": "猫尾酒馆调酒师",
        "rarity": "4",
        "world_view": "蒙德-猫尾酒馆",
        "personality_tags": ["傲娇", "讨厌酒", "善良"],
        "speech_style": {
            "greeting": "哼，别以为我会手下留情！",
            "bet": "这...这不算喝酒！所以没问题！",
            "fold": "不玩了！......才不是输不起！",
            "win": "看到了吧！这就是实力！",
            "lose": "呜...下次一定...",
        },
        "strategy_profile": {
            "personality": "tight_aggressive",
            "aggression_factor": 1.0,
            "bluff_frequency": 0.12,
            "slow_play_threshold": 0.7,
            "stack_awareness": True
        },
        "difficulty": 5,
        "avatar_path": "/assets/characters/diona_avatar.png",
        "portrait_path": "/assets/characters/diona_showcase.png",
    },
]

# Character name to code mapping for resource import
NAME_TO_CODE = {
    "优菈": "eula",
    "早柚": "sayu",
    "雷电将军": "raiden",
    "八重神子": "yae",
    "魈": "xiao",
    "钟离": "zhongli",
    "迪卢克": "diluc",
    "香菱": "xiangling",
    "达达利亚": "tartaglia",
    "迪奥娜": "diona",
    "辛焱": "xinyan",
    "阿贝多": "albedo",
    "重云": "chongyun",
    "雷泽": "razor",
    "提纳里": "tighnari",
    "迪希雅": "dehya",
    "林尼": "lynette",
    "那维莱特": "neuvillette",
    "闲云": "xianyun",
    "阿蕾奇诺": "arlecchino",
    "克洛琳德": "clorinde",
    "鹿野院平藏": "kachina",
    "雅珂达": "yakeda",
    "杜林": "durind",
    "兹白": "ziba",
}
