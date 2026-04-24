const SUPPORTED_AI_NAMES = [
  '七七',
  '八重神子',
  '刻晴',
  '可莉',
  '夜兰',
  '枫原万叶',
  '珊瑚宫心海',
  '琴',
  '神里绫华',
  '纳西妲',
  '胡桃',
  '芙宁娜',
  '荒泷一斗',
  '莱欧斯利',
  '行秋',
  '诺艾尔',
  '迪卢克',
  '迪希雅',
  '钟离',
  '雷电将军',
] as const

const SUPPORTED_AI_NAME_SET = new Set<string>(SUPPORTED_AI_NAMES)

function buildMaterialPath(name: string, suffix: '头像' | '展示') {
  const encodedName = encodeURIComponent(name)
  return `/material/${encodedName}/${encodedName}_${encodeURIComponent(suffix)}.png`
}

export function getAIAvatarSrc(name: string, isAi: boolean) {
  if (!isAi || !SUPPORTED_AI_NAME_SET.has(name)) {
    return null
  }

  return buildMaterialPath(name, '头像')
}

export function getAIPortraitSrc(name: string, isAi: boolean) {
  if (!isAi || !SUPPORTED_AI_NAME_SET.has(name)) {
    return null
  }

  return buildMaterialPath(name, '展示')
}
