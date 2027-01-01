# -*- coding: utf-8 -*-
"""Generate content/full_drops_extra.json: drops for map circles missing from
event-map-overlay/boss_drops.json, read from tsorcRevamp-1.4.4-tracked (0.20.1).
Run: python -X utf8 tools/build_full_drops_extra.py
"""
import os, re, json, io

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(ROOT)
REPO = os.environ.get('REDCLOUD_REPO') or os.path.join(WS, 'external', 'tsorcRevamp-1.4.4-tracked')
LOC = os.path.join(REPO, 'Localization')
OUT = os.path.join(ROOT, 'content', 'full_drops_extra.json')

def load_loc(fname, sec):
    lines = io.open(os.path.join(LOC, fname), encoding='utf-8').read().splitlines()
    start = None
    for i, l in enumerate(lines):
        if re.match(r'^\t\t' + sec + r':\s*\{\s*$', l):
            start = i; break
    out = {}; cur = None
    for l in lines[start+1:]:
        if not l.strip(): continue
        s = l.strip(); ind = len(l) - len(l.lstrip('\t'))
        if s.startswith('}'):
            if ind <= 2: break
            cur = None; continue
        m = re.match(r'^([A-Za-z0-9_]+):\s*\{\s*$', s)
        if m and ind <= 3:
            cur = m.group(1); continue
        if cur:
            md = re.match(r'^DisplayName:\s*(.+)$', s)
            mc = re.match(r'^//\s*DisplayName:\s*(.+)$', s)
            if md:
                out[cur] = [md.group(1).strip().strip('"'), True]; continue
            if mc:
                out.setdefault(cur, [mc.group(1).strip().strip('"'), False]); continue
        m2 = re.match(r'^([A-Za-z0-9_]+)\.(DisplayName|TypeName):\s*(.+)$', s)
        if m2:
            out.setdefault(m2.group(1), [m2.group(3).strip().strip('"'), True])
    return out

EN_ITEM = load_loc('en-US.hjson', 'Items')
ZH_ITEM = load_loc('zh-Hans.hjson', 'Items')
CJK = re.compile(r'[\u4e00-\u9fff]')

# Vanilla names: keep the same Chinese names the main 45-entry table already uses.
VANILLA = {
 'AngelWings': ('天使之翼', 'Angel Wings'),
 'DemonWings': ('恶魔之翼', 'Demon Wings'),
 'StyngerBolt': ('毒刺矢', 'Stynger Bolt'),
 'Stynger': ('毒刺发射器', 'Stynger'),
 'PossessedHatchet': ('疯狂飞斧', 'Possessed Hatchet'),
 'SunStone': ('太阳石', 'Sun Stone'),
 'EyeoftheGolem': ('石巨人之眼', 'Eye of the Golem'),
 'HeatRay': ('高温射线枪', 'Heat Ray'),
 'StaffofEarth': ('大地法杖', 'Staff of Earth'),
 'GolemFist': ('石巨人之拳', 'Golem Fist'),
 'ShinyStone': ('闪亮石', 'Shiny Stone'),
 'BeetleHusk': ('甲虫外壳', 'Beetle Husk'),
 'RodOfHarmony': ('和谐传送杖', 'Rod of Harmony'),
 'MagicLantern': ('魔法灯笼', 'Magic Lantern'),
 'LargeRuby': ('大红玉', 'Large Ruby'),
 'LargeSapphire': ('大蓝玉', 'Large Sapphire'),
 'LargeAmethyst': ('大紫晶', 'Large Amethyst'),
 'LargeTopaz': ('大黄玉', 'Large Topaz'),
 'LargeEmerald': ('大翡翠', 'Large Emerald'),
 'LargeDiamond': ('大钻石', 'Large Diamond'),
 'LargeAmber': ('大琥珀', 'Large Amber'),
 'PotionOfReturn': ('返回药水', 'Potion of Return'),
 'GreaterHealingPotion': ('强效治疗药水', 'Greater Healing Potion'),
 'RagePotion': ('怒气药水', 'Rage Potion'),
 'WrathPotion': ('暴怒药水', 'Wrath Potion'),
 'IronskinPotion': ('铁皮药水', 'Ironskin Potion'),
 'ArcheryPotion': ('箭术药水', 'Archery Potion'),
 'RegenerationPotion': ('再生药水', 'Regeneration Potion'),
 # BossBagEdits.cs 重写的原版宝藏袋物品（中文名取自 tools/ref/items_zh.json）
 'Solidifier': ('固化机', 'Solidifier'),
 'SlimySaddle': ('粘鞍', 'Slimy Saddle'),
 'SlimeHook': ('史莱姆钩', 'Slime Hook'),
 'SlimeGun': ('史莱姆枪', 'Slime Gun'),
 'SlimeStaff': ('史莱姆法杖', 'Slime Staff'),
 'RoyalGel': ('皇家凝胶', 'Royal Gel'),
 'KingSlimeMask': ('史莱姆王面具', 'King Slime Mask'),
 'BeeWax': ('蜂蜡', 'Bee Wax'),
 'BeeKeeper': ('养蜂人', 'Bee Keeper'),
 'BeesKnees': ('蜂膝弓', "The Bee's Knees"),
 'BeeGun': ('蜜蜂枪', 'Bee Gun'),
 'Beenade': ('蜜蜂手榴弹', 'Beenade'),
 'HoneyComb': ('蜂窝', 'Honey Comb'),
 'HiveWand': ('蜂巢魔棒', 'Hive Wand'),
 'BeeHat': ('蜜蜂帽', 'Bee Hat'),
 'BeeShirt': ('蜜蜂衣', 'Bee Shirt'),
 'BeePants': ('蜜蜂裤', 'Bee Pants'),
 'Nectar': ('花蜜', 'Nectar'),
 'HoneyedGoggles': ('涂蜜护目镜', 'Honeyed Goggles'),
 'BottledHoney': ('瓶装蜂蜜', 'Bottled Honey'),
 'HiveBackpack': ('蜂巢背包', 'Hive Pack'),
 'BeeMask': ('蜂王面具', 'Queen Bee Mask'),
 'MoltenPickaxe': ('熔岩镐', 'Molten Pickaxe'),
 'Katana': ('武士刀', 'Katana'),
 'BadgersHat': ("Badger的帽子", "Badger's Hat"),
 'DemonHeart': ('恶魔之心', 'Demon Heart'),
 'Pwnhammer': ('神锤', 'Pwnhammer'),
 'SorcererEmblem': ('巫士徽章', 'Sorcerer Emblem'),
 'WarriorEmblem': ('战士徽章', 'Warrior Emblem'),
 'RangerEmblem': ('游侠徽章', 'Ranger Emblem'),
 'SummonerEmblem': ('召唤师徽章', 'Summoner Emblem'),
 'BreakerBlade': ('毁灭刃', 'Breaker Blade'),
 'ClockworkAssaultRifle': ('发条式突击步枪', 'Clockwork Assault Rifle'),
 'LaserRifle': ('激光步枪', 'Laser Rifle'),
 'FireWhip': ('鞭炮', 'Firecracker'),
 'FleshMask': ('血肉墙面具', 'Wall of Flesh Mask'),
 'GelBalloon': ('闪耀史莱姆气球', 'Sparkle Slime Balloon'),
 'VolatileGelatin': ('挥发明胶', 'Volatile Gelatin'),
 'CrystalNinjaHelmet': ('水晶刺客兜帽', 'Crystal Assassin Hood'),
 'CrystalNinjaChestplate': ('水晶刺客上衣', 'Crystal Assassin Shirt'),
 'CrystalNinjaLeggings': ('水晶刺客裤', 'Crystal Assassin Pants'),
 'QueenSlimeMountSaddle': ('明胶女式鞍', 'Gelatinous Pillion'),
 'QueenSlimeHook': ('失谐钩爪', 'Hook of Dissonance'),
 'Smolstar': ('刃杖', 'Blade Staff'),
 'QueenSlimeTrophy': ('史莱姆皇后纪念章', 'Queen Slime Trophy'),
 'HallowedBar': ('神圣锭', 'Hallowed Bar'),
 'SoulofFright': ('恐惧之魂', 'Soul of Fright'),
 'MechanicalBatteryPiece': ('机械电池片', 'Mechanical Battery Piece'),
 'SkeletronPrimeMask': ('机械骷髅王面具', 'Skeletron Prime Mask'),
 'CrestOfSteel': ('钢铁之冠', 'Crest of Steel'),
 'TempleKey': ('神庙钥匙', 'Temple Key'),
 'GrenadeLauncher': ('榴弹发射器', 'Grenade Launcher'),
 'RocketI': ('火箭一型', 'Rocket I'),
 'VenusMagnum': ('维纳斯万能枪', 'Venus Magnum'),
 'NettleBurst': ('爆裂藤蔓', 'Nettle Burst'),
 'LeafBlower': ('吹叶机', 'Leaf Blower'),
 'FlowerPow': ('花之力', 'Flower Pow'),
 'WaspGun': ('胡蜂枪', 'Wasp Gun'),
 'Seedler': ('种子弯刀', 'Seedler'),
 'PygmyStaff': ('矮人法杖', 'Pygmy Staff'),
 'ThornHook': ('刺钩', 'Thorn Hook'),
 'TheAxe': ('吉他斧', 'The Axe'),
 'Seedling': ('幼苗', 'Seedling'),
 'PlanteraMask': ('世纪之花面具', 'Plantera Mask'),
 'SparkleGuitar': ('星星吉他', 'Stellar Tune'),
 'FairyQueenMagicItem': ('夜光', 'Nightglow'),
 'FairyQueenRangedItem': ('日暮', 'Eventide'),
 'PiercingStarlight': ('星光', 'Starlight'),
 'RainbowWhip': ('万花筒', 'Kaleidoscope'),
 'RainbowWings': ('女皇之翼', 'Empress Wings'),
 'HallowBossDye': ('七彩染料', 'Prismatic Dye'),
 'RainbowCursor': ('彩虹光标', 'Rainbow Cursor'),
 'EmpressFlightBooster': ('翱翔徽章', 'Soaring Insignia'),
 'FairyQueenMask': ('光之女皇面具', 'Empress of Light Mask'),
 'TempestStaff': ('暴风雨法杖', 'Tempest Staff'),
 'RazorbladeTyphoon': ('利刃台风', 'Razorblade Typhoon'),
 'BubbleGun': ('泡泡枪', 'Bubble Gun'),
 'Tsunami': ('海啸', 'Tsunami'),
 'FishronWings': ('猪龙鱼之翼', 'Fishron Wings'),
 'ShrimpyTruffle': ('虾松露', 'Shrimpy Truffle'),
 'DukeFishronMask': ('猪龙鱼公爵面具', 'Duke Fishron Mask'),
 'GravityGlobe': ('重力球', 'Gravity Globe'),
 'SuspiciousLookingTentacle': ('可疑触手', 'Suspicious Looking Tentacle'),
 'LongRainbowTrailWings': ('天界星盘', 'Celestial Starboard'),
 'Meowmere': ('彩虹猫之刃', 'Meowmere'),
 'StarWrath': ('狂星之怒', 'Star Wrath'),
 'Terrarian': ('泰拉悠悠球', 'Terrarian'),
 'SDMG': ('太空海豚机枪', 'S.D.M.G.'),
 'Celeb2': ('喜庆弹射器Mk2', 'Celebration Mk2'),
 'LastPrism': ('终极棱镜', 'Last Prism'),
 'LunarFlareBook': ('月耀', 'Lunar Flare'),
 'MoonlordTurretStaff': ('月亮传送门法杖', 'Lunar Portal Staff'),
 'RainbowCrystalStaff': ('七彩水晶法杖', 'Rainbow Crystal Staff'),
 'PortalGun': ('传送枪', 'Portal Gun'),
 'LunarOre': ('夜明矿', 'Luminite'),
 'MeowmereMinecart': ('彩虹猫矿车', 'Meowmere Minecart'),
 'BossMaskMoonlord': ('月亮领主面具', 'Moon Lord Mask'),
}
MISSING = set()

def item_info(tok):
    if tok.startswith('V:'):
        v = tok[2:]
        zh, en = VANILLA[v]
        return 'Terraria:' + v, zh, en
    en = (EN_ITEM.get(tok) or [tok])[0]
    z = ZH_ITEM.get(tok)
    zh = z[0] if (z and z[1] and CJK.search(z[0])) else None
    if not zh:
        MISSING.add(tok)
        zh = en
    return 'tsorcRevamp:' + tok, zh, en

def D(tok, lo=1, hi=1, chance='100%', via='bag_content', ck='', cond='', src='', bag=''):
    iid, zh, en = item_info(tok)
    return {'item': iid, 'name': zh, 'nameEn': en, 'qty': [lo, hi], 'chance': chance,
            'via': via, 'ck': ck, 'cond': cond, 'src': src, 'bag': bag}

def bag(cls, zh, en, complete=True, cond='', mod=True):
    return {'item': ('tsorcRevamp:' if mod else 'vanilla:') + cls, 'zh': zh, 'en': en,
            'complete': complete, 'cond': cond}

def ent(eid, zh, en, era, cat, target, bags, drops, notes=None):
    t = {'k': target[0]}
    if len(target) > 1:
        t['x'] = target[1]; t['y'] = target[2]
    return {'id': eid, 'zh': zh, 'en': en, 'era': era, 'cat': cat, 'targets': [t],
            'bags': bags, 'notes': notes or [], 'triggers': [], 'drops': drops}

S_BAG = 'Content/Items/BossBags/BossBag.cs'
S_EDIT = 'Content/Items/VanillaItems/BossBagEdits.cs'
S_EXT = 'tsorcRevamp.cs#AssignedBossExtras'
S_HARD = 'tsorcRevamp.cs#HardmodeBossBags;BossBag.cs#VanillaBossBag'
C_HARD = '每角色首次开启该宝藏袋（硬核 Boss 袋附加）'
C_FIRSTBAG = '每角色首次开启该宝藏袋（不要求魂模式）'
C_FIRSTCURSED = '每角色首次开启该宝藏袋且处于魂模式'
C_CURSED = '魂模式（失火者/受诅咒）'
C_SHM = '仅卓后（Super Hardmode）'

entries = []

# ---------------- WyvernMage ----------------
wc = '击败时场上没有飞龙法师信徒（WyvernMageDiscipleHead）存活'
entries.append(ent('WyvernMage', '飞龙法师', 'Wyvern Mage', 'Hardmode', 'boss', ('WyvernMage', 7192, 564),
  [bag('WyvernMageBag', '宝藏袋（飞龙法师）', 'Treasure Bag (Wyvern Mage)', True, wc)],
  [
    D('SoulVessel', 1, 1, '100%', 'bag_extra', 'FirstBagCursedRule', wc + ' · ' + C_FIRSTCURSED, S_EXT, 'WyvernMageBag'),
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', wc + ' · ' + C_HARD, S_HARD, 'WyvernMageBag'),
    D('LionheartGunbladeItem', 1, 1, '100%', 'bag_content', '', wc, S_BAG + '#WyvernMageBag', 'WyvernMageBag'),
    D('V:AngelWings', 1, 1, '100%', 'bag_content', '', wc, S_BAG + '#WyvernMageBag', 'WyvernMageBag'),
    D('V:DemonWings', 1, 1, '100%', 'bag_content', '', wc, S_BAG + '#WyvernMageBag', 'WyvernMageBag'),
    D('GemBox', 1, 1, '100%', 'bag_content', '', wc, S_BAG + '#WyvernMageBag', 'WyvernMageBag'),
    D('LampTome', 1, 1, '100%', 'bag_content', '', wc, S_BAG + '#WyvernMageBag', 'WyvernMageBag'),
    D('HolyWarElixir', 2, 3, '100%', 'bag_content', '', wc, S_BAG + '#WyvernMageBag', 'WyvernMageBag'),
    D('StarlightShardItem', 2, 4, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/Bosses/WyvernMage/WyvernMage.cs#ModifyNPCLoot', ''),
  ],
  ['飞龙法师（非卓后）的宝藏袋掉落在击败时场上没有飞龙法师信徒（WyvernMageDiscipleHead）存活时触发。']))

# ---------------- HellkiteDrake ----------------
hk = '非野生个体（NotWildDrakeCondition；原始时代野生 Drake 只给 Dark Souls）'
entries.append(ent('HellkiteDrake', '炼狱鸢龙', 'Hellkite Drake', 'SuperHardmode', 'boss', ('HellkiteDrake', 1046, 381),
  [bag('HellkiteBag', '宝藏袋（炼狱鸢龙）', 'Treasure Bag (Hellkite Drake)', True, hk)],
  [
    D('GuardianSoul', 1, 1, '100%', 'bag_extra', 'FirstBagRule', hk + ' · ' + C_FIRSTBAG, S_EXT, 'HellkiteBag'),
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', hk + ' · ' + C_HARD, S_HARD, 'HellkiteBag'),
    D('DragonStone', 1, 1, '100%', 'bag_content', '', hk, S_BAG + '#HellkiteBag', 'HellkiteBag'),
    D('HellkiteStone', 1, 1, '100%', 'bag_content', '', hk, S_BAG + '#HellkiteBag', 'HellkiteBag'),
    D('HiRyuuSpearItem', 1, 1, '100%', 'bag_content', '', hk, S_BAG + '#HellkiteBag', 'HellkiteBag'),
    D('DragonEssence', 16, 20, '100%', 'bag_content', '', hk, S_BAG + '#HellkiteBag', 'HellkiteBag'),
    D('SoulCoin', 800, 900, '100%', 'bag_content', '', hk, S_BAG + '#HellkiteBag', 'HellkiteBag'),
    D('HolyWarElixir', 1, 1, '100%', 'bag_content', '', hk, S_BAG + '#HellkiteBag', 'HellkiteBag'),
  ],
  ['炼狱鸢龙的事件个体在冒险地图上为非野生 Drake，才会掉宝藏袋；野生个体只给 Dark Souls。']))

# ---------------- Blight ----------------
entries.append(ent('Blight', '枯萎', 'Blight', 'SuperHardmode', 'boss', ('Blight', 8174, 1066),
  [bag('BlightBag', '宝藏袋（枯萎）', 'Treasure Bag (Blight)', True)],
  [
    D('GuardianSoul', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_FIRSTBAG, S_EXT, 'BlightBag'),
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'BlightBag'),
    D('DivineSpark', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#BlightBag', 'BlightBag'),
    D('SoulOfBlight', 3, 6, '100%', 'bag_content', '', '', S_BAG + '#BlightBag', 'BlightBag'),
    D('HolyWarElixir', 2, 3, '100%', 'bag_content', '', '', S_BAG + '#BlightBag', 'BlightBag'),
  ]))

# ---------------- Witchking ----------------
entries.append(ent('Witchking', '巫师王', 'Witchking', 'SuperHardmode', 'boss', ('Witchking', 2050, 2192),
  [bag('WitchkingBag', '宝藏袋（巫师王）', 'Treasure Bag (Witchking)', True)],
  [
    D('GuardianSoul', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_FIRSTBAG, S_EXT, 'WitchkingBag'),
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'WitchkingBag'),
    D('MorgulBlade', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#WitchkingBag', 'WitchkingBag'),
    D('WitchkingsSword', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#WitchkingBag', 'WitchkingBag'),
    D('WitchkingMace', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#WitchkingBag', 'WitchkingBag'),
    D('BewitchedTitanite', 20, 30, '100%', 'bag_content', '', '', S_BAG + '#WitchkingBag', 'WitchkingBag'),
    D('HolyWarElixir', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#WitchkingBag', 'WitchkingBag'),
    D('V:LargeSapphire', 1, 1, '100%', 'direct', 'AdventureModeRule', '仅冒险模式（AdventureMode）', 'NPCs/Bosses/SuperHardMode/Witchking.cs#ModifyNPCLoot', ''),
  ]))

# ---------------- GrandOccultist ----------------
entries.append(ent('GrandOccultist', '乌拉席露大秘术师', 'Grand Occultist', 'SuperHardmode', 'boss', ('GrandOccultist', 7482, 2321),
  [bag('OolacileSorcererBag', '宝藏袋（乌拉席露大秘术师）', 'Treasure Bag (Oolacile Sorcerer)', True)],
  [
    D('GuardianSoul', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_FIRSTBAG, S_EXT, 'OolacileSorcererBag'),
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'OolacileSorcererBag'),
    D('DuskCrownRingItem', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('HealingElixir', 10, 20, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('PurgingStone', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('Humanity', 2, 4, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('CursedSoul', 8, 12, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('SoulOfOccultist', 4, 8, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('HolyWarElixir', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#OolacileSorcererBag', 'OolacileSorcererBag'),
    D('StarlightShardItem', 2, 4, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/Bosses/SuperHardMode/GrandOccultist/GrandOccultist.cs#ModifyNPCLoot', ''),
  ]))

# ---------------- DarkCloud ----------------
entries.append(ent('DarkCloud', '堕渊瑞德', 'Dark Cloud', 'SuperHardmode', 'boss', ('DarkCloud', 5828, 1960),
  [bag('DarkCloudBag', '宝藏袋（堕渊瑞德）', 'Treasure Bag (Dark Cloud)', True)],
  [
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'DarkCloudBag'),
    D('ReflectionShift', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('MoonlightGreatsword', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('RadiantStrand', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('SunderedMoon', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('NullSpriteStaffItem', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('SoulCoin', 2000, 2500, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('GuardianSoul', 5, 10, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('Humanity', 3, 6, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
    D('HolyWarElixir', 3, 4, '100%', 'bag_content', '', '', S_BAG + '#DarkCloudBag', 'DarkCloudBag'),
  ]))

# ---------------- Gwyn ----------------
entries.append(ent('Gwyn', '葛温，灰烬帝王', 'Gwyn, Lord of Cinder', 'SuperHardmode', 'boss', ('Gwyn', 832, 1444),
  [bag('GwynBag', '宝藏袋（葛温，灰烬帝王）', 'Treasure Bag (Gwyn)', True)],
  [
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'GwynBag'),
    D('Epilogue', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#GwynBag', 'GwynBag'),
    D('EssenceOfTerraria', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#GwynBag', 'GwynBag'),
    D('EmberOfTheFirstDawn', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#GwynBag', 'GwynBag'),
    D('DraxEX', 1, 1, '100%', 'bag_content', 'CursedRule', C_CURSED, S_BAG + '#GwynBag', 'GwynBag'),
    D('V:RodOfHarmony', 1, 1, '100%', 'bag_content', '', '', S_BAG + '#GwynBag', 'GwynBag'),
    D('SwordOfLordGwyn', 1, 1, '100%', 'bag_content', '', '', 'Content/Items/BossBags/GwynRewardDrops.cs#GwynRewardBagLoot', 'GwynBag'),
    D('LordGwynHelm', 1, 1, '100%', 'bag_content', '', '', 'Content/Items/BossBags/GwynRewardDrops.cs#GwynRewardBagLoot', 'GwynBag'),
    D('LordGwynArmor', 1, 1, '100%', 'bag_content', '', '', 'Content/Items/BossBags/GwynRewardDrops.cs#GwynRewardBagLoot', 'GwynBag'),
    D('LordGwynLeggings', 1, 1, '100%', 'bag_content', '', '', 'Content/Items/BossBags/GwynRewardDrops.cs#GwynRewardBagLoot', 'GwynBag'),
  ],
  ['GwynBag 由 GwynRewardNPCLoot 挂到 Gwyn 身上；非专家分支的 GwynNormalRewardDrops 不收录。']))

# ---------------- Marik ----------------
entries.append(ent('Marik', 'Marik of the Smoldering Bog', 'Marik of the Smoldering Bog', 'SuperHardmode', 'boss', ('Marik', 418, 2083),
  [bag('SoulOfCinderBag', '宝藏袋（余灰之魂）', 'Treasure Bag (Soul of Cinder)', True)],
  [
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'SoulOfCinderBag'),
    D('SoulOfCinder', 3, 3, '100%', 'bag_content', '', '', S_BAG + '#SoulOfCinderBag', 'SoulOfCinderBag'),
    D('Humanity', 3, 6, '100%', 'bag_content', '', '', S_BAG + '#SoulOfCinderBag', 'SoulOfCinderBag'),
    D('HolyWarElixir', 2, 4, '100%', 'bag_content', '', '', S_BAG + '#SoulOfCinderBag', 'SoulOfCinderBag'),
  ]))

# ---------------- StoneGolem (Ornsmough encounter) ----------------
golem_note = ('冒险地图中召唤石巨人后，Ornstein 与 Smough（Wardens，源码 OrnsmoughDuo）进场把石巨人砍碎（石巨人无掉落演出）；'
              '击杀二人后掉落 OrnsmoughBag，内含石巨人战利品 + 两套 Wardens 灵魂（每套 4 魂 = 3 件防具 + 1 把武器）。')
entries.append(ent('StoneGolem', '石巨人（Ornstein & Smough 事件）', 'Golem / Ornsmough Duo', 'Hardmode', 'boss', ('StoneGolem', 6792, 1829),
  [bag('OrnsmoughBag', '宝藏袋（Ornstein & Smough）', 'Treasure Bag (Ornsmough)', True, '击杀 Ornstein 与 Smough 后')],
  [
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'OrnsmoughBag'),
    D('SoulOfOrnstein', 4, 4, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('SoulOfSmough', 4, 4, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('CrestOfStone', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('BrokenPicksaw', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:StyngerBolt', 200, 300, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:Stynger', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:PossessedHatchet', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:SunStone', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:EyeoftheGolem', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:HeatRay', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:StaffofEarth', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:GolemFist', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:ShinyStone', 1, 1, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('V:BeetleHusk', 40, 50, '100%', 'bag_content', '', '', 'NPCs/Bosses/Ornsmough/OrnsmoughBag.cs#ModifyItemLoot', 'OrnsmoughBag'),
    D('RadiantLifegemItem', 2, 4, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/Bosses/Ornsmough/OrnsmoughDuo.cs#ModifyNPCLoot', ''),
  ],
  [golem_note, '非冒险模式（NonAdventureModeRule）袋中另有 1/3 镐斧（Picksaw），冒险模式不掉，故不收录；原版石巨人袋的镐斧已被移除。']))

# ---------------- Vanilla-bag bosses ----------------
entries.append(ent('EyeofCthulhu', '克苏鲁之眼', 'Eye of Cthulhu', 'PreHardmode', 'boss', ('EyeofCthulhu', 3886, 795),
  [bag('EyeOfCthulhuBossBag', '宝藏袋（克苏鲁之眼）', 'Treasure Bag (Eye of Cthulhu)', True, '', mod=False)],
  [],
  ['冒险地图中模组把 EyeOfCthulhuBossBag 的袋内掉物整表清空（loot.Get().Clear()），右键/开袋时一次性发放 Dark Souls（按 Boss 价值×魂倍率，每角色一次），袋里没有物品（袋内容为空即完整口径）。',
   'StaminaVessel 的 Eye 规则只在非专家首杀（NonExpertFirstKillRule）分支掉落，专家难度不触发。']))

entries.append(ent('QueenBee', '蜂后', 'Queen Bee', 'PreHardmode', 'boss', ('QueenBee', 5664, 1520),
  [bag('QueenBeeBossBag', '宝藏袋（蜂后）', 'Treasure Bag (Queen Bee)', True, '', mod=False)],
  [
    D('V:BeeWax', 28, 38, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeeKeeper', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeesKnees', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeeGun', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:Beenade', 25, 40, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:HoneyComb', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:HiveWand', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeeHat', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeeShirt', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeePants', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:Nectar', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:HoneyedGoggles', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BottledHoney', 10, 25, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:HiveBackpack', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
    D('V:BeeMask', 1, 1, '1/7', 'bag_content', '', '', S_EDIT + '#QueenBeeBossBag', 'QueenBeeBossBag'),
  ],
  ['冒险地图下模组用 BossBagEdits.cs 整表重写 QueenBeeBossBag（先清空原版袋掉落表再重建）：上表为最终袋内容的完整清单。',
   'AssignedBossExtras = DarkSoulsOnly（无袋附加物），AddedBossBagLoot 为空，也没有魂模式直接掉落。']))

entries.append(ent('SkeletronHead', '骷髅王', 'Skeletron', 'PreHardmode', 'boss', ('SkeletronHead', 5563, 1876),
  [bag('SkeletronBossBag', '宝藏袋（骷髅王）', 'Treasure Bag (Skeletron)', False, '', mod=False)],
  [],
  ['模组没有重写 SkeletronBossBag（原版袋内容不在仓库）：模组把骷髅王原版袋的崇高骨尘移给了冢王奥斯里克，SkeletronBossBag 为 DarkSoulsOnly、无额外袋附加物，魂模式无直接掉落；原版袋基础内容未收录。',
   '武器强化（WeaponReinforcement）首次开袋会给 1 个苍白余烬；余烬体系未逐条收录。']))

entries.append(ent('MoonLordHead', '月球领主', 'Moon Lord', 'SuperHardmode', 'boss', ('MoonLordHead', 1593, 2173),
  [bag('MoonLordBossBag', '宝藏袋（月亮领主）', 'Treasure Bag (Moon Lord)', True, '', mod=False)],
  [
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'MoonLordBossBag'),
    D('RadiantLifegemItem', 5, 10, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/GlobalNPC.cs#ModifyNPCLoot', ''),
    D('StarlightShardItem', 5, 10, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/GlobalNPC.cs#ModifyNPCLoot', ''),
    D('V:LargeAmethyst', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:GravityGlobe', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:SuspiciousLookingTentacle', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:LongRainbowTrailWings', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:Meowmere', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:StarWrath', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:Terrarian', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:SDMG', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:Celeb2', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:LastPrism', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:LunarFlareBook', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:MoonlordTurretStaff', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:RainbowCrystalStaff', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:PortalGun', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:LunarOre', 140, 180, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:MeowmereMinecart', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
    D('V:BossMaskMoonlord', 1, 1, '1/7', 'bag_content', '', '', S_EDIT + '#MoonLordBossBag', 'MoonLordBossBag'),
  ],
  ['冒险地图下模组用 BossBagEdits.cs 整表重写 MoonLordBossBag（先清空原版袋掉落表再重建）：上表为最终袋内容的完整清单；其中大紫晶（LargeAmethyst）即地图宝箱里的同一种物品，为模组追加的额外掉落。',
   '袋附加返回药水（每角色首次开袋）；魂模式直接掉落 Radiant Lifegem×5–10 与 Starlight Shard×5–10。']))

entries.append(ent('HallowBoss', '光之女皇', 'Empress of Light', 'Hardmode', 'boss', ('HallowBoss', 4484, 550),
  [bag('FairyQueenBossBag', '宝藏袋（光之女皇）', 'Treasure Bag (Empress of Light)', True, '', mod=False)],
  [
    D('V:PotionOfReturn', 1, 1, '100%', 'bag_extra', 'FirstBagRule', C_HARD, S_HARD, 'FairyQueenBossBag'),
    D('RadiantLifegemItem', 3, 6, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/GlobalNPC.cs#ModifyNPCLoot', ''),
    D('StarlightShardItem', 3, 6, '100%', 'direct', 'CursedRule', C_CURSED, 'NPCs/GlobalNPC.cs#ModifyNPCLoot', ''),
    D('V:SparkleGuitar', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:FairyQueenMagicItem', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:FairyQueenRangedItem', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:PiercingStarlight', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:RainbowWhip', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:RainbowWings', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:HallowBossDye', 6, 6, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:RainbowCursor', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:EmpressFlightBooster', 1, 1, '100%', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
    D('V:FairyQueenMask', 1, 1, '1/7', 'bag_content', '', '', S_EDIT + '#FairyQueenBossBag', 'FairyQueenBossBag'),
  ],
  ['冒险地图下模组用 BossBagEdits.cs 整表重写 FairyQueenBossBag（先清空原版袋掉落表再重建）：上表为最终袋内容的完整清单。',
   '袋附加返回药水（每角色首次开袋）；魂模式直接掉落 Radiant Lifegem×3–6 与 Starlight Shard×3–6。']))

# ---------------- TorchGod / TwinEoWFight full entries ----------------
entries.append(ent('TorchGod', '火把神', 'Torch God', 'PreHardmode', 'special', ('TorchGod', 3006, 1250),
  [],
  [
    D('WorldRune', 1, 1, '100%', 'event_extra', 'TorchGodsFavorUse', '使用火把神的恩典（Torch God\'s Favor）交换获得', 'Content/Items/tsorcGlobalItem.cs#UseItem', ''),
    D('V:MagicLantern', 1, 1, '100%', 'event_extra', 'TorchGodsFavorUse', '使用火把神的恩典（Torch God\'s Favor）交换获得', 'Content/Items/tsorcGlobalItem.cs#UseItem', ''),
    D('DarkSoulItem', 1500, 1500, '100%', 'event_extra', 'TorchGodsFavorUse', '使用火把神的恩典（Torch God\'s Favor）交换获得（1500 × 魂倍率）', 'Content/Items/tsorcGlobalItem.cs#UseItem', ''),
  ]))

entries.append(ent('TwinEoWFight', '双子世吞', 'Twin Eaters', 'PreHardmode', 'special', ('TwinEoWFight', 3245, 1404),
  [],
  [
    D('EstusFlaskShard', 1, 1, '100%', 'event_extra', 'TwinEoWAction', '同时击杀 2 条世吞后对每名在场且处于魂模式的玩家发放', 'tsorcScriptedEvents.cs#TwinEoWAction', ''),
  ]))

# ---------------- BlackKnight x4 ----------------
BK = 'NPCs/Invaders/BlackKnight.cs#ModifyNPCLoot'
bk_common = [
  D('OilPot', 2, 6, '100%', 'direct', '', '', BK),
  D('V:GreaterHealingPotion', 1, 1, '100%', 'direct', '', '', BK),
  D('ThrowingSpear', 1, 50, '30%', 'direct', '', '', BK),
  D('RoyalThrowingSpear', 1, 50, '30%', 'direct', '', '', BK),
  D('BootsOfHaste', 1, 1, '1/10', 'direct', '', '', BK),
  D('DragonLanceItem', 1, 1, '1/20', 'direct', '', '', BK),
  D('OldHalberdItem', 1, 1, '1/5', 'direct', '', '', BK),
  D('V:IronskinPotion', 1, 50, '2/5', 'direct', '', '', BK),
  D('V:ArcheryPotion', 1, 50, '2/5', 'direct', '', '', BK),
  D('V:RegenerationPotion', 1, 50, '2/5', 'direct', '', '', BK),
  D('Humanity', 1, 2, '100%', 'direct', '', '', BK),
  D('PurgingStone', 0, 1, '100%', 'direct', '', '', BK),
]
def bkev(cx, cy, items):
    out = []
    for tok, lo, hi in items:
        out.append(D(tok, lo, hi, '100%', 'event_extra', 'DynamicEventExtraLoot',
                     '动态事件额外奖励（事件中心 %d,%d）' % (cx, cy), 'Content/DynamicEvents.json', ''))
    return bk_common + out
entries.append(ent('BlackKnight_3897', '黑骑士（3897,1419）', 'Black Knight', 'PreHardmode', 'invader', ('BlackKnight', 3897, 1419),
  [], bkev(3897, 1219, [('V:RagePotion', 2, 2), ('V:WrathPotion', 3, 3), ('WorldRune', 4, 4)]),
  ['世界符文 ×4 已并入核心掉落行（事件 e95b284c 额外奖励）；RagePotion×2 与 WrathPotion×3 为同一事件额外奖励。']))
entries.append(ent('BlackKnight_7454', '黑骑士（7454,1613）', 'Black Knight', 'Hardmode', 'invader', ('BlackKnight', 7454, 1613),
  [], bkev(7454, 1413, [('SoulCoin', 50, 50), ('PurgingStone', 1, 1)]),
  ['事件 b412cc9f 额外奖励：SoulCoin×50、PurgingStone×1。']))
entries.append(ent('BlackKnight_2282', '黑骑士（2282,1850）', 'Black Knight', 'Hardmode', 'invader', ('BlackKnight', 2282, 1850),
  [], bkev(2282, 1650, [('SoulCoin', 50, 50), ('PurgingStone', 1, 1)]),
  ['事件 79a6482c 额外奖励：SoulCoin×50、PurgingStone×1。']))
entries.append(ent('BlackKnight_4508', '黑骑士（4508,1945）', 'Black Knight', 'PreHardmode', 'invader', ('BlackKnight', 4508, 1945),
  [], bkev(4508, 1745, [('SoulCoin', 50, 50), ('PurgingStone', 1, 1)]),
  ['事件 1fb604c1 额外奖励：SoulCoin×50、PurgingStone×1。']))

# ---------------- Other invaders / elites ----------------
entries.append(ent('GreatBlackKnight', 'GreatBlackKnight', 'Great Black Knight', 'Hardmode', 'invader', ('GreatBlackKnight', 6289, 1763),
  [],
  [D('Humanity', 1, 2, '100%', 'direct', '', '', 'NPCs/Invaders/GreatBlackKnight.cs#ModifyNPCLoot'),
   D('PurgingStone', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/GreatBlackKnight.cs#ModifyNPCLoot')]))

entries.append(ent('GreatRedKnight', '卓越赭骑士', 'Great Red Knight', 'SuperHardmode', 'invader', ('GreatRedKnight', 2398, 1043),
  [],
  [D('Humanity', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/GreatRedKnight.cs#ModifyNPCLoot'),
   D('SoulCoin', 20, 50, '100%', 'direct', '', '', 'NPCs/Invaders/GreatRedKnight.cs#ModifyNPCLoot'),
   D('RedTitanite', 4, 6, '100%', 'direct', 'SuperHardmodeRule', C_SHM, 'NPCs/Invaders/GreatRedKnight.cs#ModifyNPCLoot'),
   D('PurgingStone', 1, 1, '100%', 'direct', 'SuperHardmodeRule', C_SHM, 'NPCs/Invaders/GreatRedKnight.cs#ModifyNPCLoot'),
   D('FlameOfTheAbyss', 2, 3, '100%', 'direct', 'SuperHardmodeRule', C_SHM, 'NPCs/Invaders/GreatRedKnight.cs#ModifyNPCLoot')]))

entries.append(ent('Ulhan', 'Ulhan', 'Ulhan', 'PreHardmode', 'invader', ('Ulhan', 6559, 1115),
  [],
  [D('ArcherSpiritBell', 1, 1, '100%', 'direct', 'FirstBossKillRule', '世界首次击杀（需 NPC 记录为 Boss）', 'NPCs/Invaders/Ulhan.cs#ModifyNPCLoot'),
   D('UhlansSiegebowItem', 1, 1, '100%', 'direct', 'FirstBossKillRule', '世界首次击杀（需 NPC 记录为 Boss）', 'NPCs/Invaders/Ulhan.cs#ModifyNPCLoot')],
  ['Ulhan 的奖励走 FirstBossKillRule：世界首次击杀（NewSlain 记录）必掉两件武器，之后不再掉落。']))

entries.append(ent('Kahlrun', 'Kahlrun', 'Kahlrun', 'PreHardmode', 'invader', ('Kahlrun', 4527, 1260),
  [],
  [D('RedClothHat', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/Kahlrun.cs#ModifyNPCLoot'),
   D('RedClothTunic', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/Kahlrun.cs#ModifyNPCLoot'),
   D('RedClothPants', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/Kahlrun.cs#ModifyNPCLoot'),
   D('FarronDart', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/Kahlrun.cs#ModifyNPCLoot')]))

entries.append(ent('Caliche', 'Caliche', 'Caliche', 'SuperHardmode', 'invader', ('Caliche', 4696, 2130),
  [],
  [D('Humanity', 1, 2, '100%', 'direct', '', '', 'NPCs/Invaders/Caliche.cs#ModifyNPCLoot'),
   D('RedTitanite', 3, 5, '100%', 'direct', 'SuperHardmodeRule', C_SHM, 'NPCs/Invaders/Caliche.cs#ModifyNPCLoot')]))

entries.append(ent('DarkKnight_3689', '黯骑士（3689,1765）', 'Dark Knight', 'SuperHardmode', 'elite', ('DarkKnight', 3689, 1765),
  [],
  [D('WhiteTitanite', 2, 3, '100%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/DarkKnight.cs#ModifyNPCLoot')]))
entries.append(ent('DarkKnight_3713', '黯骑士（3713,1959）', 'Dark Knight', 'SuperHardmode', 'elite', ('DarkKnight', 3713, 1959),
  [],
  [D('WhiteTitanite', 2, 3, '100%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/DarkKnight.cs#ModifyNPCLoot')]))

entries.append(ent('FeralBeast', 'FeralBeast', 'Feral Beast', 'SuperHardmode', 'elite', ('FeralBeast', 903, 2257),
  [],
  [D('BlueTitanite', 2, 3, '100%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/FeralBeast.cs#ModifyNPCLoot'),
   D('RedTitanite', 2, 3, '100%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/FeralBeast.cs#ModifyNPCLoot'),
   D('WhiteTitanite', 2, 3, '100%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/FeralBeast.cs#ModifyNPCLoot'),
   D('CursedSoul', 4, 6, '100%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/FeralBeast.cs#ModifyNPCLoot')]))

entries.append(ent('DarkrootSentry', 'DarkrootSentry', 'Darkroot Sentry', 'SuperHardmode', 'elite', ('DarkrootSentry', 2382, 2282),
  [],
  [D('RedTitanite', 1, 1, '50%', 'direct', 'SuperHardmodeRule', C_SHM, 'NPCs/Enemies/SuperHardMode/DarkrootSentry.cs#ModifyNPCLoot'),
   D('Humanity', 1, 1, '10%', 'direct', '', '', 'NPCs/Enemies/SuperHardMode/DarkrootSentry.cs#ModifyNPCLoot'),
   D('DarkrootHalberd', 1, 1, '100%（首杀）', 'direct', 'FirstBossKillRule', C_SHM + ' · 世界首次击杀（不要求 Boss 标记）；之后重复击杀 1/10', 'NPCs/Enemies/SuperHardMode/DarkrootSentry.cs#ModifyNPCLoot')]))

entries.append(ent('Gigas', 'HolyGigas', 'Gigas', 'SuperHardmode', 'boss', ('Gigas', 2156, 494),
  [],
  [D('WrathOfGold', 1, 1, '100%', 'direct', 'SHMFirstKillRule', C_SHM + ' · 世界首次击杀该 NPC', 'NPCs/Bosses/Gigas/Gigas.cs#ModifyNPCLoot')]))

entries.append(ent('IceGigas_7233', 'IceGigas（7233,1928）', 'Ice Gigas', 'SuperHardmode', 'boss', ('IceGigas', 7233, 1928),
  [],
  [D('HeartOfWinter', 1, 1, '100%', 'direct', 'SHMFirstKillRule', C_SHM + ' · 世界首次击杀该 NPC', 'NPCs/Bosses/Gigas/IceGigas.cs#ModifyNPCLoot')],
  ['两个 IceGigas 圈共用同一 NPC 类型首杀计数：同一世界只有第一次击杀（任意一个圈）必掉 HeartOfWinter。']))
entries.append(ent('IceGigas_7105', 'IceGigas（7105,2236）', 'Ice Gigas', 'SuperHardmode', 'boss', ('IceGigas', 7105, 2236),
  [],
  [D('HeartOfWinter', 1, 1, '100%', 'direct', 'SHMFirstKillRule', C_SHM + ' · 世界首次击杀该 NPC', 'NPCs/Bosses/Gigas/IceGigas.cs#ModifyNPCLoot')],
  ['两个 IceGigas 圈共用同一 NPC 类型首杀计数：同一世界只有第一次击杀（任意一个圈）必掉 HeartOfWinter。']))

entries.append(ent('Hydra', 'Hydra', 'Hydra', 'SuperHardmode', 'elite', ('Hydra', 3676, 1663),
  [],
  [D('DarkSoulItem', 20000, 20000, '100%', 'direct', '', '', 'NPCs/Enemies/Hydra.cs#ModifyNPCLoot')]))

entries.append(ent('AncientDemon_2314', '渊古恶魔（2314,594）', 'Ancient Demon', 'SuperHardmode', 'boss', ('AncientDemon', 2314, 594),
  [],
  [D('StrengthPotion', 10, 10, '40%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot'),
   D('FlameOfTheAbyss', 2, 4, '100%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot'),
   D('CursedSoul', 5, 10, '100%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot'),
   D('Humanity', 1, 2, '100%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot')]))
entries.append(ent('AncientDemon_1578', '渊古恶魔（1578,2295）', 'Ancient Demon', 'SuperHardmode', 'boss', ('AncientDemon', 1578, 2295),
  [],
  [D('StrengthPotion', 10, 10, '40%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot'),
   D('FlameOfTheAbyss', 2, 4, '100%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot'),
   D('CursedSoul', 5, 10, '100%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot'),
   D('Humanity', 1, 2, '100%', 'direct', '', '', 'NPCs/Bosses/Demons/AncientDemon.cs#ModifyNPCLoot')]))

entries.append(ent('Khaios', 'Khaios', 'Khaios', 'SuperHardmode', 'boss', ('Khaios', 8303, 196),
  [],
  [D('ForgottenThunderBowScroll', 1, 1, '100%', 'direct', '', '', 'NPCs/Invaders/SpiritOfKhaios.cs#ModifyNPCLoot')],
  ['第一阶段 Khaios 不直接掉落物品；击杀后生成 KhaiosTransitionOrb，升空转化为第二阶段 SpiritOfKhaios（Spirit of Khaios），由二阶段掉落 ForgottenThunderBowScroll。']))

# Extra drops/patches appended to entries that come from the frozen overlay snapshot.
def patch(eid, drops, notes=None, add_notes=None):
    p = {'id': eid, 'completeBags': True, 'drops': drops}
    if notes:
        p['notes'] = notes
    if add_notes:
        p['addNotes'] = add_notes
    return p

def vb(tok, lo=1, hi=1, chance='100%', bag_id=''):
    return D('V:' + tok, lo, hi, chance, 'bag_content', '', '', S_EDIT + '#' + bag_id, bag_id)

append = [
    {
        'id': 'LeonhardPhase1',
        'drops': [
            D('ShatteredMoonlight', 1, 1, '100%', 'direct', '',
              '击败时朝玩家方向掷出破碎月光弹（ai[0]=2）；弹体撞到方块碎裂时（OnKill）为每名在场玩家掉落 1 把',
              'NPCs/Special/LeonhardPhase1.cs:127;Content/Projectiles/Melee/Boomerangs/ShatteredMoonlightProjectile.cs:195-204#OnKill', ''),
        ],
    },
    patch('KingSlime', [
        vb('Solidifier', bag_id='KingSlimeBossBag'),
        vb('SlimeHook', bag_id='KingSlimeBossBag'),
        vb('SlimeGun', bag_id='KingSlimeBossBag'),
        vb('SlimeStaff', bag_id='KingSlimeBossBag'),
        vb('RoyalGel', bag_id='KingSlimeBossBag'),
        vb('KingSlimeMask', chance='1/7', bag_id='KingSlimeBossBag'),
    ], notes=[
        '冒险地图下模组用 BossBagEdits.cs 整表重写 KingSlimeBossBag（先清空原版掉落表再重建）：上表为最终袋内容的完整清单。',
        '粘鞍在 RemovedBossBagLoot 中先移除、随后由 AddedBossBagLoot 加回并追加武士刀（表中已列）；另每角色首次开袋给耐力容器，魂模式直掉 Lifegem，击杀全难度给 Dark Soul×500。',
    ]),
    patch('WallofFlesh', [
        vb('BadgersHat', bag_id='WallOfFleshBossBag'),
        vb('DemonHeart', bag_id='WallOfFleshBossBag'),
        vb('Pwnhammer', bag_id='WallOfFleshBossBag'),
        vb('SorcererEmblem', bag_id='WallOfFleshBossBag'),
        vb('WarriorEmblem', bag_id='WallOfFleshBossBag'),
        vb('RangerEmblem', bag_id='WallOfFleshBossBag'),
        vb('SummonerEmblem', bag_id='WallOfFleshBossBag'),
        vb('BreakerBlade', bag_id='WallOfFleshBossBag'),
        vb('ClockworkAssaultRifle', bag_id='WallOfFleshBossBag'),
        vb('LaserRifle', bag_id='WallOfFleshBossBag'),
        vb('FireWhip', bag_id='WallOfFleshBossBag'),
        vb('FleshMask', chance='1/7', bag_id='WallOfFleshBossBag'),
    ], notes=[
        '冒险地图下模组用 BossBagEdits.cs 整表重写 WallOfFleshBossBag（先清空原版掉落表再重建）：上表为最终袋内容的完整清单；其中熔岩镐在 BossBagEdits 与 AddedBossBagLoot 各登记一条必定掉落规则。',
        '每角色首次开袋且魂模式给元素瓶碎片；没有返回药水（肉前 Boss 袋不在 HardmodeBossBags 中）。',
    ]),
    patch('QueenSlimeBoss', [
        vb('GelBalloon', 50, 100, bag_id='QueenSlimeBossBag'),
        vb('VolatileGelatin', bag_id='QueenSlimeBossBag'),
        vb('CrystalNinjaHelmet', bag_id='QueenSlimeBossBag'),
        vb('CrystalNinjaChestplate', bag_id='QueenSlimeBossBag'),
        vb('CrystalNinjaLeggings', bag_id='QueenSlimeBossBag'),
        vb('QueenSlimeMountSaddle', bag_id='QueenSlimeBossBag'),
        vb('QueenSlimeHook', bag_id='QueenSlimeBossBag'),
        vb('Smolstar', bag_id='QueenSlimeBossBag'),
        vb('QueenSlimeTrophy', chance='1/7', bag_id='QueenSlimeBossBag'),
    ], notes=[
        '冒险地图下模组用 BossBagEdits.cs 整表重写 QueenSlimeBossBag（先清空原版掉落表再重建）：上表为最终袋内容的完整清单（GelBalloon=闪耀史莱姆气球，Smolstar=刃杖，CrystalNinja=水晶刺客三件套）。',
        '每角色首次开袋给耐力容器；硬核 Boss 袋首次开袋另给返回药水；魂模式直掉 Lifegem×4–8。',
    ]),
    patch('SkeletronPrime', [
        vb('LargeRuby', bag_id='SkeletronPrimeBossBag'),
        vb('HallowedBar', 15, 30, bag_id='SkeletronPrimeBossBag'),
        vb('SoulofFright', 25, 40, bag_id='SkeletronPrimeBossBag'),
        vb('MechanicalBatteryPiece', bag_id='SkeletronPrimeBossBag'),
        vb('SkeletronPrimeMask', chance='1/7', bag_id='SkeletronPrimeBossBag'),
    ], add_notes=[
        '冒险地图（非 Remix）下模组用 BossBagEdits.cs 整表重写 SkeletronPrimeBossBag：袋内为大红玉（LargeRuby，与地图宝箱同一种物品）、神圣锭×15–30、恐惧之魂×25–40、机械电池片、钢铁之冠、机械骷髅王面具(1/7)；其中钢铁之冠在 BossBagEdits 与 AddedBossBagLoot 各登记一条规则，Remix 分支的恐惧/力量/视域之魂与乌兹已排除。',
    ]),
    patch('Plantera', [
        vb('TempleKey', bag_id='PlanteraBossBag'),
        vb('GrenadeLauncher', bag_id='PlanteraBossBag'),
        vb('RocketI', 150, 200, bag_id='PlanteraBossBag'),
        vb('VenusMagnum', bag_id='PlanteraBossBag'),
        vb('NettleBurst', bag_id='PlanteraBossBag'),
        vb('LeafBlower', bag_id='PlanteraBossBag'),
        vb('FlowerPow', bag_id='PlanteraBossBag'),
        vb('WaspGun', bag_id='PlanteraBossBag'),
        vb('Seedler', bag_id='PlanteraBossBag'),
        vb('PygmyStaff', bag_id='PlanteraBossBag'),
        vb('ThornHook', bag_id='PlanteraBossBag'),
        vb('TheAxe', bag_id='PlanteraBossBag'),
        vb('Seedling', bag_id='PlanteraBossBag'),
        vb('PlanteraMask', chance='1/7', bag_id='PlanteraBossBag'),
    ], notes=[
        '冒险地图下模组用 BossBagEdits.cs 整表重写 PlanteraBossBag（先清空原版掉落表再重建）：上表为最终袋内容的完整清单（不含 CrestOfLife，源码注释说明世纪之花现为可选 Boss）。',
        '袋内生命之魂在 BossBagEdits 为 15–20、AddedBossBagLoot 另登记 30（两处规则同时存在）；每角色首次开袋给耐力容器，硬核 Boss 袋首次开袋给返回药水，魂模式直掉 Radiant Lifegem×1–2。',
    ]),
    patch('DukeFishron', [
        vb('TempestStaff', bag_id='FishronBossBag'),
        vb('RazorbladeTyphoon', bag_id='FishronBossBag'),
        vb('BubbleGun', bag_id='FishronBossBag'),
        vb('Tsunami', bag_id='FishronBossBag'),
        vb('FishronWings', bag_id='FishronBossBag'),
        vb('ShrimpyTruffle', bag_id='FishronBossBag'),
        vb('DukeFishronMask', chance='1/7', bag_id='FishronBossBag'),
    ], notes=[
        '冒险地图下模组用 BossBagEdits.cs 整表重写 FishronBossBag（先清空原版掉落表再重建）：上表为最终袋内容的完整清单。',
        '每角色首次开袋给耐力容器，硬核 Boss 袋首次开袋给返回药水，魂模式直掉 Radiant Lifegem×3–6。',
    ]),
]

out = {
  '_comment': 'Extra full drops reconciled from tsorcRevamp-1.4.4-tracked (0.20.1) for map circles missing from event-map-overlay/boss_drops.json; merged by tools/import_full_drops.py.',
  'overrides': [{'id': 'Death', 'item': 'tsorcRevamp:HerosCrestItem', 'name': '英雄证章', 'nameEn': "Hero's Crest"}],
  'append': append,
  'entries': entries,
}

with io.open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('extra entries=%d drops=%d append=%d -> %s (%.1f KB)' % (
    len(entries), sum(len(e['drops']) for e in entries), sum(len(a['drops']) for a in append), OUT, os.path.getsize(OUT) / 1024.0))
if MISSING:
    print('MISSING ZH:', sorted(MISSING))
