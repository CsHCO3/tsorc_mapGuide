# -*- coding: utf-8 -*-
"""Build boss_drops.json from verified tsorcRevamp source reads (repo commit ca0cf62)."""
import os, re, json, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get('REDCLOUD_WS') or os.path.dirname(HERE)
REPO = os.environ.get('REDCLOUD_REPO') or os.path.join(WS, 'external', 'tsorcRevamp-1.4.4-tracked')
OVER = HERE
OUT  = os.path.join(OVER, 'boss_drops.json')
LOC  = os.path.join(REPO, 'Localization')

def load_loc(fname, sec):
    lines = open(os.path.join(LOC, fname), encoding='utf-8').read().splitlines()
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
EN_NPC  = load_loc('en-US.hjson', 'NPCs')
ZH_NPC  = load_loc('zh-Hans.hjson', 'NPCs')

CJK = re.compile(r'[\u4e00-\u9fff]')

VANILLA = {
 'HermesBoots': ('赫尔墨斯靴', 'Hermes Boots'),
 'HerosHat': ('英雄帽', "Hero's Hat"),
 'HerosPants': ('英雄裤', "Hero's Pants"),
 'HerosShirt': ('英雄衣', "Hero's Shirt"),
 'EoCShield': ('克苏鲁护盾', 'Shield of Cthulhu'),
 'CloudinaBalloon': ('云朵气球', 'Cloud in a Balloon'),
 'Geode': ('晶洞', 'Geode'),
 'BoneHelm': ('骨头头盔', 'Bone Helm'),
 'ChesterPetItem': ('切斯特', 'Chester'),
 'Eyebrella': ('眼球伞', 'Eyebrella'),
 'DontStarveShaderItem': ('饥荒', "Don't Starve"),
 'DizzyHat': (None, 'Dizzy Hat'),
 'LucyTheAxe': ('露西斧', 'Lucy the Axe'),
 'WeatherPain': (None, 'Weather Pain'),
 'PewMaticHorn': (None, 'Pew-matic Horn'),
 'HoundiusShootius': (None, 'Houndius Shootius'),
 'WolfMountItem': (None, 'Wolf Mount'),
 'WaterWalkingBoots': ('水上行走靴', 'Water Walking Boots'),
 'ObsidianSkinPotion': ('黑曜石皮药水', 'Obsidian Skin Potion'),
 'LifeforcePotion': ('生命力药水', 'Lifeforce Potion'),
 'CobaltDrill': ('钴钻头', 'Cobalt Drill'),
 'AdamantiteDrill': ('精金钻头', 'Adamantite Drill'),
 'Drax': ('神圣钻头', 'Drax'),
 'MechanicalWheelPiece': ('机械车轮片', 'Mechanical Wheel Piece'),
 'HallowedBar': ('神圣锭', 'Hallowed Bar'),
 'SoulofSight': ('视域之魂', 'Soul of Sight'),
 'SoulofFright': ('恐惧之魂', 'Soul of Fright'),
 'TempleKey': ('神庙钥匙', 'Temple Key'),
 'MechanicalBatteryPiece': ('机械电池零件', 'Mechanical Battery Piece'),
 'LargeRuby': ('大红宝石', 'Large Ruby'),
 'HarpyWings': ('鸟妖之翼', 'Harpy Wings'),
 'SpectreGoggles': ('幽灵护目镜', 'Spectre Goggles'),
 'SkeletronMask': ('骷髅王面具', 'Skeletron Mask'),
 'WillsBreastplate': ('威尔胸甲', "Will's Breastplate"),
 'WillsLeggings': ('威尔护腿', "Will's Leggings"),
 'MysteriousCape': ('神秘披风', 'Mysterious Cape'),
 'WallOfFleshGoatMountItem': ('山羊坐骑', 'Goat Mount'),
 'NinjaHood': ('忍者头巾', 'Ninja Hood'),
 'NinjaShirt': ('忍者衣', 'Ninja Shirt'),
 'NinjaPants': ('忍者裤', 'Ninja Pants'),
 'SlimySaddle': ('粘鞍', 'Slimy Saddle'),
 'Katana': ('武士刀', 'Katana'),
 'GoldCoin': ('金币', 'Gold Coin'),
 'MoltenPickaxe': ('熔岩镐', 'Molten Pickaxe'),
 'IronskinPotion': ('铁皮药水', 'Ironskin Potion'),
 'RegenerationPotion': ('再生药水', 'Regeneration Potion'),
 'LargeSapphire': ('大蓝宝石', 'Large Sapphire'),
 'LargeAmethyst': ('大紫晶', 'Large Amethyst'),
 'PotionOfReturn': ('返回药水', 'Potion of Return'),
 'GreaterHealingPotion': ('强效治疗药水', 'Greater Healing Potion'),
 'RagePotion': ('怒气药水', 'Rage Potion'),
 'WrathPotion': ('暴怒药水', 'Wrath Potion'),
 'AmmoReservationPotion': ('弹药储备药水', 'Ammo Reservation Potion'),
 'SuperHealingPotion': ('超级治疗药水', 'Super Healing Potion'),
}
VANILLA_SET = set(VANILLA)
ALIAS = {'DarkSoul': 'DarkSoulItem', 'Trinity': 'TrinityItem'}

BAG_NAMES = {
 'KingSlimeBossBag': ('宝藏袋（史莱姆王）', 'Treasure Bag (King Slime)', 'vanilla'),
 'BrainOfCthulhuBossBag': ('宝藏袋（克苏鲁之脑）', 'Treasure Bag (Brain of Cthulhu)', 'vanilla'),
 'EaterOfWorldsBossBag': ('宝藏袋（世界吞噬者）', 'Treasure Bag (Eater of Worlds)', 'vanilla'),
 'WallOfFleshBossBag': ('宝藏袋（血肉之墙）', 'Treasure Bag (Wall of Flesh)', 'vanilla'),
 'DestroyerBossBag': ('宝藏袋（毁灭者）', 'Treasure Bag (The Destroyer)', 'vanilla'),
 'SkeletronPrimeBossBag': ('宝藏袋（机械骷髅王）', 'Treasure Bag (Skeletron Prime)', 'vanilla'),
 'PlanteraBossBag': ('宝藏袋（世纪之花）', 'Treasure Bag (Plantera)', 'vanilla'),
 'FishronBossBag': ('宝藏袋（猪龙鱼公爵）', 'Treasure Bag (Duke Fishron)', 'vanilla'),
 'QueenSlimeBossBag': ('宝藏袋（史莱姆女王）', 'Treasure Bag (Queen Slime)', 'vanilla'),
 'VesselOfSoulsBag': (None, 'Treasure Bag (Vessel of Souls)', 'mod'),
 'GreatSerpentBag': (None, 'Treasure Bag (Great Serpent)', 'mod'),
 'OolacileSerpentBag': (None, 'Treasure Bag (Great Abyssal Serpent)', 'mod'),
}

def bag_name(cls):
    if cls in BAG_NAMES:
        zh, en, ns = BAG_NAMES[cls]
        return {'item': ns + ':' + cls, 'zh': zh, 'en': en, 'name': zh or en}
    en = EN_ITEM.get(cls, [cls, True])[0]
    z = ZH_ITEM.get(cls)
    zh = z[0] if (z and z[1] and CJK.search(z[0])) else None
    return {'item': 'tsorcRevamp:' + cls, 'zh': zh, 'en': en, 'name': zh or en}

ITEMS = {}
def norm(tok):
    tok = ALIAS.get(tok, tok)
    if tok in VANILLA_SET:
        return 'Terraria:' + tok, tok, VANILLA[tok][0], VANILLA[tok][1]
    en = EN_ITEM.get(tok, [tok, True])[0]
    z = ZH_ITEM.get(tok)
    zh = z[0] if (z and z[1] and CJK.search(z[0])) else None
    return 'tsorcRevamp:' + tok, tok, zh, en

def item_info(tok):
    iid, internal, zh, en = norm(tok)
    if iid not in ITEMS:
        ITEMS[iid] = {'zh': zh, 'en': en, 'internal': internal,
                      'ns': 'Terraria' if iid.startswith('Terraria:') else 'tsorcRevamp'}
    return iid, zh or en, zh, en

def D(tok, lo=1, hi=1, denom=1, via='bag_content', cond=None, ckey=None, src='', note=None, bag_item=None):
    iid, name, zh, en = item_info(tok)
    chance = round(1.0 / denom, 4)
    d = {
        'item': iid, 'name': name, 'name_en': en,
        'qty': [lo, hi], 'chance': chance,
        'chance_text': '100%' if denom == 1 else ('1/%d' % denom),
        'via': via,
    }
    if ckey is not None: d['condition_key'] = ckey
    if cond is not None: d['condition'] = cond
    if src: d['source'] = src
    if note: d['note'] = note
    if bag_item: d['bag_item'] = bag_item
    return d

BAGSRC = 'Content/Items/BossBags/BossBag.cs'
EXSRC  = 'tsorcRevamp.cs#AssignedBossExtras;BossBag.cs#VanillaBossBag'
EXTRAS = {
 'StaminaVessel':   ('FirstBagRule', '每角色首次开启该宝藏袋（不要求魂模式）', 'tsorcRevamp.cs#AssignedBossExtras'),
 'GuardianSoul':    ('FirstBagRule', '每角色首次开启该宝藏袋（不要求魂模式）', 'tsorcRevamp.cs#AssignedBossExtras'),
 'EstusFlaskShard': ('FirstBagCursedRule', '每角色首次开启该宝藏袋且处于魂模式', 'tsorcRevamp.cs#AssignedBossExtras'),
 'SublimeBoneDust': ('FirstBagCursedRule', '每角色首次开启该宝藏袋且处于魂模式', 'tsorcRevamp.cs#AssignedBossExtras'),
 'SoulVessel':      ('FirstBagCursedRule', '每角色首次开启该宝藏袋且处于魂模式', 'tsorcRevamp.cs#AssignedBossExtras'),
 'PotionOfReturn':  ('FirstBagRule', '每角色首次开启该宝藏袋（硬核 Boss 袋附加）', 'tsorcRevamp.cs#HardmodeBossBags;BossBag.cs#VanillaBossBag'),
}
def X(name, bag_cls, cond=None):
    ck, c, src = EXTRAS[name]
    if cond: c = cond + ' · ' + c
    return D(name, 1, 1, 1, 'bag_extra', c, ck, src, bag_item=bag_cls)

def bag_drop(bag_cls, tok, lo=1, hi=1, denom=1, cond=None, ckey=None, note=None, src=None):
    if src is None:
        src = BAGSRC + '#' + bag_cls
    return D(tok, lo, hi, denom, 'bag_content', cond, ckey, src, note=note, bag_item=bag_cls)

def direct(tok, lo=1, hi=1, denom=1, cond=None, ckey=None, src='', note=None):
    return D(tok, lo, hi, denom, 'direct', cond, ckey, src, note=note)

def onkill(tok, lo=1, hi=1, denom=1, cond=None, ckey=None, src='', note=None):
    return D(tok, lo, hi, denom, 'on_kill', cond, ckey, src, note=note)

def eventd(tok, amt, ev_cond, ev_id, note=None):
    return D(tok, amt, amt, 1, 'event_extra', ev_cond, 'DynamicEventExtraLoot',
             'Content/DynamicEvents.json#' + ev_id, note=note)

HARD = 'HardmodeBossBags'
HM_BAG_BOSSES = {'TheDestroyer','SkeletronPrime','Plantera','DukeFishron','QueenSlimeBoss',
                 'GravelordNito','HeroofLumelia','TheRage','TheSorrow','TheHunter','Cataluminance',
                 'TheMachine','SerrisX','Death','BrokenOkiku','Attraidies','Kraken','FireFiendMarilith',
                 'Nahdir','Chaos','WyvernMageShadow','SeathTheScalelessHead','Artorias','GreatSerpentHead'}

def make_bag(bag_cls, cond=None, ckey=None, complete=True, note=None, extras=(), potion=False):
    b = bag_name(bag_cls)
    src = BAGSRC + '#' + bag_cls
    b['source'] = src
    if cond:
        b['condition_key'] = ckey
        b['condition'] = cond
    b['contents_complete'] = complete
    if note: b['notes'] = note
    if not complete:
        b.setdefault('notes', '')
        b['notes'] = (b['notes'] + '；' if b['notes'] else '') + '原版袋基础内容未收录（仓库不含 Terraria 本体掉落表）'
    drops = []
    for e in extras:
        drops.append(X(e, bag_cls, cond))
    if potion and bag_cls in ('DestroyerBossBag','SkeletronPrimeBossBag','PlanteraBossBag','FishronBossBag','QueenSlimeBossBag','HeroOfLumeliaBag','GravelordNitoBag','TheRageBag','TheSorrowBag','TheHunterBag','TriadBag','TheMachineBag','SerrisBag','DeathBag','MindflayerIllusionBag','AttraidiesBag','KrakenBag','MarilithBag','LichBag','ChaosBag','WyvernMageShadowBag','SeathBag','GreatSerpentBag','OolacileSerpentBag','ArtoriasBag'):
        drops.append(X('PotionOfReturn', bag_cls, cond))
    return b, drops

def B(bid, name, en, npc_id, era, category, bags, drops, aliases=None, notes=None):
    era_zh = {'PreHardmode':'肉前','Hardmode':'肉后','SuperHardmode':'卓后'}[era]
    d = {'id': bid, 'name': name, 'name_en': en, 'npc_id': npc_id,
         'era': era, 'era_zh': era_zh, 'category': category,
         'bags': bags, 'drops': drops}
    if aliases: d['aliases'] = aliases
    if notes: d['notes'] = notes
    return d

bosses = []

# ---------------- Pre-Hardmode ----------------
# KingSlime
b, ds = make_bag('KingSlimeBossBag', complete=False, extras=('StaminaVessel',))
ds += [
 bag_drop('KingSlimeBossBag','SlimySaddle', src='tsorcRevamp.cs#AddedBossBagLoot'),
 bag_drop('KingSlimeBossBag','Katana', src='tsorcRevamp.cs#AddedBossBagLoot'),
 direct('LifegemItem',1,1,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/GlobalNPC.cs#ModifyNPCLoot'),
 onkill('DarkSoulItem',500,500,1,'击杀即掉（全难度）',None,'NPCs/VanillaChanges.cs#OnKill'),
]
bosses.append(B('KingSlime','史莱姆王','King Slime','Terraria:KingSlime','PreHardmode','boss',[b],ds))

# Brain of Cthulhu
b, ds = make_bag('BrainOfCthulhuBossBag', complete=False, extras=('StaminaVessel',))
ds += [ direct('LifegemItem',1,2,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/GlobalNPC.cs#ModifyNPCLoot') ]
bosses.append(B('BrainofCthulhu','克苏鲁之脑','Brain of Cthulhu','Terraria:BrainofCthulhu','PreHardmode','boss',[b],ds))

# Eater of Worlds
b, ds = make_bag('EaterOfWorldsBossBag', complete=False, extras=('EstusFlaskShard',))
ds += [
 bag_drop('EaterOfWorldsBossBag','DarkSoulItem',5000,5000,1,'每角色首次开启该宝藏袋（不要求魂模式）','FirstBagRule','tsorcRevamp.cs#AddedBossBagLoot'),
 bag_drop('EaterOfWorldsBossBag','GoldCoin',5,7,1,None,None,'tsorcRevamp.cs#AddedBossBagLoot'),
]
bosses.append(B('EaterofWorldsHead','世界吞噬者','Eater of Worlds','Terraria:EaterofWorldsHead','PreHardmode','boss',[b],ds))

# Wall of Flesh
b, ds = make_bag('WallOfFleshBossBag', complete=False, extras=('EstusFlaskShard',))
ds += [ bag_drop('WallOfFleshBossBag','MoltenPickaxe', src='tsorcRevamp.cs#AddedBossBagLoot') ]
bosses.append(B('WallofFlesh','血肉之墙','Wall of Flesh','Terraria:WallofFlesh','PreHardmode','boss',[b],ds))

# Pinwheel
b, ds = make_bag('PinwheelBag', extras=('EstusFlaskShard','StaminaVessel'))
for tok in ['WingedSpearItem','WandOfFire2','EstusRing','MaskOfTheChild','MaskOfTheMother','MaskOfTheFather']:
    ds.append(bag_drop('PinwheelBag', tok))
ds.append(direct('StaminaVessel',1,1,1,'非专家模式 + 世界首杀（专家不掉该直接项，改由宝藏袋给）','NonExpertFirstKillRule','NPCs/Bosses/Pinwheel/Pinwheel.cs#ModifyNPCLoot', note='口径为专家，此项不触发；保留仅作机制说明'))
# Actually NonExpertFirstKill stamina should be omitted from expert rules? We'll filter generic NonExpertFirstKill later; remove here:
ds = [d for d in ds if d.get('condition_key') != 'NonExpertFirstKillRule']
ds.append(onkill('RingOfFavorAndProtection',1,1,1,'第一阶段结束转阶段时（每人一份，instanced）','PhaseTransitionDrop','NPCs/Bosses/Pinwheel/Pinwheel.cs:1155'))
bosses.append(B('Pinwheel','三焱家族','Pinwheel','tsorcRevamp:Pinwheel','PreHardmode','boss',[b],ds,
                notes=['专家模式下宝藏袋由死亡动画结束时单独掉落（Pinwheel.cs 死亡动画），不是 ModifyNPCLoot。']))

# VesselOfSouls
b, ds = make_bag('VesselOfSoulsBag', extras=('StaminaVessel','SublimeBoneDust'))
ds += [
 bag_drop('VesselOfSoulsBag','SoulOfTheVessel',2,2),
 bag_drop('VesselOfSoulsBag','HermesBoots'),
 bag_drop('VesselOfSoulsBag','HerosHat'),
 bag_drop('VesselOfSoulsBag','HerosPants'),
 bag_drop('VesselOfSoulsBag','HerosShirt'),
 bag_drop('VesselOfSoulsBag','EoCShield'),
]
bosses.append(B('VesselOfSouls','VesselOfSouls','Vessel of Souls','tsorcRevamp:VesselOfSouls','PreHardmode','boss',[b],ds))

# AncestralSpirit
b, ds = make_bag('AncestralSpiritBag', extras=('StaminaVessel',))
for tok in ['BoneHelm','ChesterPetItem','Eyebrella','DontStarveShaderItem','DizzyHat','LucyTheAxe','WeatherPain','PewMaticHorn','HoundiusShootius']:
    ds.append(bag_drop('AncestralSpiritBag', tok))
ds.append(bag_drop('AncestralSpiritBag','AncestralSpiritMask',1,1,7))
ds.append(direct('AncestralSpiritTrophy',1,1,10,None,None,'NPCs/Bosses/AncestralSpirit.cs#ModifyNPCLoot'))
bosses.append(B('AncestralSpirit','先祖之灵','Ancestral Spirit','tsorcRevamp:AncestralSpirit','PreHardmode','boss',[b],ds))

# Slogra
b, ds = make_bag('SlograBag', cond='击败时场上没有 Gaibon 存活', ckey='SlograDropCondition', extras=('StaminaVessel',))
for tok in ['BurningStone','BloodbaneRing','DarkTridentItem','SunsetQuasar']:
    ds.append(bag_drop('SlograBag', tok, cond='击败时场上没有 Gaibon 存活'))
ds.append(direct('LifegemItem',3,6,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/Bosses/Slogra.cs#ModifyNPCLoot'))
bosses.append(B('Slogra','斯洛格拉-迷失的深渊魂灵','Slogra','tsorcRevamp:Slogra','PreHardmode','boss',[b],ds))

# Gaibon
b, ds = make_bag('GaibonBag', cond='击败时场上没有 Slogra 存活', ckey='GaibonDropCondition', extras=('StaminaVessel',))
for tok in ['BurningAura','BloodbaneRing','DarkTridentItem','SunsetQuasar']:
    ds.append(bag_drop('GaibonBag', tok, cond='击败时场上没有 Slogra 存活'))
ds.append(direct('StarlightShardItem',1,1,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/Bosses/Gaibon.cs#ModifyNPCLoot'))
bosses.append(B('Gaibon','盖波','Gaibon','tsorcRevamp:Gaibon','PreHardmode','boss',[b],ds))

# JungleWyvernHead
b, ds = make_bag('JungleWyvernBag', extras=('EstusFlaskShard',))
ds += [
 bag_drop('JungleWyvernBag','ChloranthyRing'),
 bag_drop('JungleWyvernBag','Geode',4,5),
 bag_drop('JungleWyvernBag','EphemeralDust',4,6),
 bag_drop('JungleWyvernBag','Humanity'),
]
bosses.append(B('JungleWyvernHead','古林飞龙','Jungle Wyvern','tsorcRevamp:JungleWyvernHead','PreHardmode','boss',[b],ds))

# OolacileDemon
b, ds = make_bag('OolacileDemonBag', cond='非野生个体（事件/召唤 Boss；原始时代野生个体不掉）', ckey='NotWildDemonCondition', extras=('SublimeBoneDust',))
for tok,lo,hi in [('DragonCrestShield',1,1),('BandOfCosmicPower',1,1),('PermanentShinePotion',1,1),('PermanentNightOwlPotion',1,1),('CloudinaBalloon',1,1),('ShockwavePotion',3,6)]:
    ds.append(bag_drop('OolacileDemonBag', tok, lo, hi, 1, '非野生个体'))
ds += [
 eventd('Humanity',1,'动态事件额外奖励（事件中心 5652,971）','465b3207-d8fa-4560-a35e-5c7830e9013c'),
 eventd('DarkSoulItem',1500,'动态事件额外奖励（事件中心 5652,971）','465b3207-d8fa-4560-a35e-5c7830e9013c'),
]
bosses.append(B('OolacileDemon','乌拉席露恶魔','Oolacile Demon','tsorcRevamp:OolacileDemon','PreHardmode','boss',[b],ds))

# DefiledDemon
b, ds = make_bag('AncientDemonBag', cond='非野生个体（事件/召唤 Boss；原始时代野生个体不掉）', ckey='NotWildDemonCondition', extras=('StaminaVessel',))
for tok,lo,hi in [('PermanentSoulSiphonPotion',1,1),('CrackedDragonStone',1,1),('EyeOfTheGods',1,1),('BarrierRing',1,1),('ShockwavePotion',2,4),('StrengthPotion',2,4),('BattlefrontPotion',2,4),('Humanity',1,1)]:
    ds.append(bag_drop('AncientDemonBag', tok, lo, hi, 1, '非野生个体'))
ds += [
 eventd('Humanity',1,'动态事件额外奖励（事件中心 5317,2000）','af5a81dc-b77d-478f-a873-8c84e23a2e61'),
 eventd('DarkSoulItem',5000,'动态事件额外奖励（事件中心 5317,2000）','af5a81dc-b77d-478f-a873-8c84e23a2e61'),
]
bosses.append(B('DefiledDemon','渎遗恶魔','Defiled Demon','tsorcRevamp:DefiledDemon','PreHardmode','boss',[b],ds))

# GravelordNito
b, ds = make_bag('GravelordNitoBag', extras=('SublimeBoneDust',))
ds += [ bag_drop('GravelordNitoBag','OssricsGreatsword'), bag_drop('GravelordNitoBag','MiakodaFull') ]
bosses.append(B('GravelordNito','冢王奥斯里克','Barrowlord Ossric','tsorcRevamp:GravelordNito','PreHardmode','boss',[b],ds))

# RedKnight
ds = [
 direct('IronskinPotion',1,1,50,None,None,'NPCs/Invaders/RedKnight.cs#ModifyNPCLoot'),
 direct('RegenerationPotion',1,1,30,'肉后（Hardmode）及之后','IsHardmode','NPCs/Invaders/RedKnight.cs#ModifyNPCLoot'),
 direct('RedTitanite',2,3,1,'仅卓后（Super Hardmode）','SuperHardmodeRule','NPCs/Invaders/RedKnight.cs#ModifyNPCLoot'),
 direct('PurgingStone',1,1,20,'仅卓后（Super Hardmode）','SuperHardmodeRule','NPCs/Invaders/RedKnight.cs#ModifyNPCLoot'),
 direct('FlameOfTheAbyss',1,1,1,'仅卓后（Super Hardmode）','SuperHardmodeRule','NPCs/Invaders/RedKnight.cs#ModifyNPCLoot'),
 direct('StaminaVessel',1,1,1,'世界首次击杀（需 NPC 记录为 Boss）','FirstBossKillRule','NPCs/Invaders/RedKnight.cs#ModifyNPCLoot'),
 eventd('GreaterHealingPotion',4,'动态事件额外奖励（事件中心 6542,1300）','24964429-60d7-4ded-b362-8645aab130e6'),
 eventd('RagePotion',3,'动态事件额外奖励（事件中心 6542,1300）','24964429-60d7-4ded-b362-8645aab130e6'),
 eventd('WrathPotion',2,'动态事件额外奖励（事件中心 6542,1300）','24964429-60d7-4ded-b362-8645aab130e6'),
 eventd('SoulCoin',50,'动态事件额外奖励（事件中心 6542,1300）','24964429-60d7-4ded-b362-8645aab130e6'),
 eventd('RagePotion',3,'动态事件额外奖励（事件中心 3287,495）','ccca9230-0f71-4d4c-9817-5cdfcacf7de7'),
 eventd('WrathPotion',4,'动态事件额外奖励（事件中心 3287,495）','ccca9230-0f71-4d4c-9817-5cdfcacf7de7'),
 eventd('AmmoReservationPotion',5,'动态事件额外奖励（事件中心 3287,495）','ccca9230-0f71-4d4c-9817-5cdfcacf7de7'),
]
bosses.append(B('RedKnight','红骑士','Red Knight','tsorcRevamp:RedKnight','PreHardmode','invader',[],ds))

# OwlFather
ds = [
 direct('AncientFireAxe',1,1,1,None,None,'NPCs/Invaders/OwlFather.cs#ModifyNPCLoot'),
 direct('OwlRing',1,1,1,None,None,'NPCs/Invaders/OwlFather.cs#ModifyNPCLoot'),
 direct('SublimeBoneDust',1,1,1,'世界首次击杀（需 NPC 记录为 Boss）','FirstBossKillRule','NPCs/Invaders/OwlFather.cs#ModifyNPCLoot'),
]
bosses.append(B('OwlFather','OwlFather','Owl Father','tsorcRevamp:OwlFather','PreHardmode','invader',[],ds))

# StuddedLeatherWarrior
ds = [ direct(t,1,1,1,None,None,'NPCs/Invaders/StuddedLeatherWarrior.cs#ModifyNPCLoot') for t in
       ['StuddedLeatherHelmet','StuddedLeatherArmor','StuddedLeatherGreaves','IronShield','BrokenDualBladedAxe','ProudKnightSoul','FireFlask'] ]
ds.append( onkill('StaminaVessel',1,1,1,'世界首次击杀（OnKill 记入 NewSlain）','OnKillFirstKill','NPCs/Invaders/StuddedLeatherWarrior.cs#OnKill') )
bosses.append(B('StuddedLeatherWarrior','StuddedLeatherWarrior','Studded Leather Warrior','tsorcRevamp:StuddedLeatherWarrior','PreHardmode','elite',[],ds))

# DreadWraith
ds = [ direct(t,1,1,1,None,None,'NPCs/Invaders/DreadWraith.cs#ModifyNPCLoot') for t in
       ['SkeletronMask','WillsBreastplate','WillsLeggings','MysteriousCape','WallOfFleshGoatMountItem'] ]
ds.append(direct('DarkSoulItem',300,500,1,None,None,'NPCs/Invaders/DreadWraith.cs#ModifyNPCLoot'))
ds.append(onkill('StaminaVessel',1,1,1,'世界首次击杀（OnKill 记入 NewSlain）','OnKillFirstKill','NPCs/Invaders/DreadWraith.cs#OnKill'))
bosses.append(B('DreadWraith','DreadWraith','Dread Wraith','tsorcRevamp:DreadWraith','PreHardmode','elite',[],ds))

# Blaidd
ds = [
 direct('DarkSoulItem',400,600,1,None,None,'NPCs/Invaders/Blaidd.cs#ModifyNPCLoot'),
 direct('RoyalGreatsword',1,1,1,None,None,'NPCs/Invaders/Blaidd.cs#ModifyNPCLoot'),
 onkill('StaminaVessel',1,1,1,'世界首次击杀（OnKill 记入 NewSlain）','OnKillFirstKill','NPCs/Invaders/Blaidd.cs#OnKill'),
]
bosses.append(B('Blaidd','Blaidd','Blaidd','tsorcRevamp:Blaidd','PreHardmode','elite',[],ds))

# BlackNinja
ds = [ direct(t,1,1,1,None,None,'NPCs/Invaders/BlackNinja.cs#ModifyNPCLoot') for t in
       ['NinjaHood','NinjaShirt','NinjaPants','DiamondCrusherItem','Caltrop'] ]
ds.append(direct('DarkSoulItem',300,500,1,None,None,'NPCs/Invaders/BlackNinja.cs#ModifyNPCLoot'))
ds.append(onkill('StaminaVessel',1,1,1,'世界首次击杀（OnKill 记入 NewSlain）','OnKillFirstKill','NPCs/Invaders/BlackNinja.cs#OnKill'))
bosses.append(B('BlackNinja','BlackNinja','Black Ninja','tsorcRevamp:BlackNinja','PreHardmode','elite',[],ds))

# LeonhardPhase1
ds = [
 D('SoulCoin',250,250,1,'dialogue','首次击杀后的对话（ai[1]==120 且未记入 NewSlain；对每名在场玩家发放 10×25）','DialogueReward','NPCs/Special/LeonhardPhase1.cs:604-613'),
 D('NamelessSoldierSoul',1,1,1,'dialogue','首次击杀后的对话（ai[1]==120 且未记入 NewSlain；对每名在场玩家）','DialogueReward','NPCs/Special/LeonhardPhase1.cs:614'),
 D('StaminaVessel',1,1,1,'dialogue','首次击杀后的对话（ai[1]==120 且未记入 NewSlain；对每名在场玩家）','DialogueReward','NPCs/Special/LeonhardPhase1.cs:615'),
]
bosses.append(B('LeonhardPhase1','李奥纳德','Leonhard','tsorcRevamp:LeonhardPhase1','PreHardmode','special',[],ds))

# ---------------- Hardmode ----------------
# TheDestroyer
b, ds = make_bag('DestroyerBossBag', complete=False, extras=('EstusFlaskShard',), potion=True)
ds += [
 bag_drop('DestroyerBossBag','CrestOfCorruption', src='tsorcRevamp.cs#AddedBossBagLoot'),
 bag_drop('DestroyerBossBag','RTQ2', src='tsorcRevamp.cs#AddedBossBagLoot'),
]
bosses.append(B('TheDestroyer','毁灭者','The Destroyer','Terraria:TheDestroyer','Hardmode','boss',[b],ds))

# SkeletronPrime
b, ds = make_bag('SkeletronPrimeBossBag', complete=False, extras=('SublimeBoneDust',), potion=True)
ds += [
 bag_drop('SkeletronPrimeBossBag','CrestOfSteel', src='tsorcRevamp.cs#AddedBossBagLoot'),
]
bosses.append(B('SkeletronPrime','机械骷髅王','Skeletron Prime','Terraria:SkeletronPrime','Hardmode','boss',[b],ds,
                notes=['Remix 地图专属事件（1765,1479：超级治疗药水×6、永恒水晶×3）不属于测试版/冒险地图，未收录。']))

# Plantera
b, ds = make_bag('PlanteraBossBag', complete=False, extras=('StaminaVessel',), potion=True)
ds += [
 bag_drop('PlanteraBossBag','SoulOfLife',30,30, src='tsorcRevamp.cs#AddedBossBagLoot'),
 direct('RadiantLifegemItem',1,2,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/GlobalNPC.cs#ModifyNPCLoot'),
]
bosses.append(B('Plantera','世纪之花','Plantera','Terraria:Plantera','Hardmode','boss',[b],ds))

# DukeFishron
b, ds = make_bag('FishronBossBag', complete=False, extras=('StaminaVessel',), potion=True)
ds += [ direct('RadiantLifegemItem',3,6,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/GlobalNPC.cs#ModifyNPCLoot') ]
bosses.append(B('DukeFishron','猪龙鱼公爵','Duke Fishron','Terraria:DukeFishron','Hardmode','boss',[b],ds))

# QueenSlimeBoss
b, ds = make_bag('QueenSlimeBossBag', complete=False, extras=('StaminaVessel',), potion=True)
ds += [ direct('LifegemItem',4,8,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/GlobalNPC.cs#ModifyNPCLoot') ]
bosses.append(B('QueenSlimeBoss','史莱姆女王','Queen Slime','Terraria:QueenSlimeBoss','Hardmode','boss',[b],ds))

# TheRage
b, ds = make_bag('TheRageBag', extras=('StaminaVessel',), potion=True)
for tok,lo,hi,den in [('PhoenixSkull',1,1,1),('PhoenixEgg',1,1,1),('CrestOfFire',1,1,1),('CobaltDrill',1,1,1),('TheRageMask',1,1,7)]:
    ds.append(bag_drop('TheRageBag',tok,lo,hi,den))
ds.append(direct('TheRageTrophy',1,1,10,None,None,'NPCs/Bosses/Birds/TheRage.cs#ModifyNPCLoot'))
bosses.append(B('TheRage','熔火飞鸟—「愤怒」','The Rage','tsorcRevamp:TheRage','Hardmode','boss',[b],ds,
                notes=['Remix 三翼联合事件（3858,1420：永恒水晶×3、三位一体×4）不属于测试版/冒险地图，未收录。']))

# TheSorrow
b, ds = make_bag('TheSorrowBag', extras=('EstusFlaskShard',), potion=True)
for tok,lo,hi,den in [('GoldenHairpin',1,1,1),('CrestOfWater',1,1,1),('AdamantiteDrill',1,1,1),('TheSorrowMask',1,1,7)]:
    ds.append(bag_drop('TheSorrowBag',tok,lo,hi,den))
ds.append(direct('TheSorrowTrophy',1,1,10,None,None,'NPCs/Bosses/Birds/TheSorrow.cs#ModifyNPCLoot'))
bosses.append(B('TheSorrow','寒霜飞鸟—「悲伤」','The Sorrow','tsorcRevamp:TheSorrow','Hardmode','boss',[b],ds,
                notes=['Remix 三翼联合事件（3858,1420：永恒水晶×3、三位一体×4）不属于测试版/冒险地图，未收录。']))

# TheHunter
b, ds = make_bag('TheHunterBag', extras=('SublimeBoneDust',), potion=True)
for tok,lo,hi,den in [('EyeOfTheHunt',1,1,1),('CrestOfEarth',1,1,1),('Drax',1,1,1),('TheHunterMask',1,1,7)]:
    ds.append(bag_drop('TheHunterBag',tok,lo,hi,den))
ds.append(direct('TheHunterTrophy',1,1,10,None,None,'NPCs/Bosses/Birds/TheHunter.cs#ModifyNPCLoot'))
bosses.append(B('TheHunter','茂林飞鸟—「猎手」','The Hunter','tsorcRevamp:TheHunter','Hardmode','boss',[b],ds,
                notes=['Remix 三翼联合事件（3858,1420：永恒水晶×3、三位一体×4）不属于测试版/冒险地图，未收录。']))

# TheMachine
b, ds = make_bag('TheMachineBag', extras=('SublimeBoneDust',), potion=True)
for tok,lo,hi,den in [('IonicFury',1,1,1),('CrestOfSteel',1,1,1),('TempleKey',1,1,1),('DamagedMechanicalScrap',1,1,1),('MechanicalBatteryPiece',1,1,1),('HallowedBar',20,35,1),('SoulofFright',25,40,1),('TheMachineMask',1,1,7),('LargeRuby',2,2,1)]:
    ds.append(bag_drop('TheMachineBag',tok,lo,hi,den))
ds.append(direct('TheMachineTrophy',1,1,10,None,None,'NPCs/Bosses/PrimeV2/TheMachine.cs#ModifyNPCLoot'))
bosses.append(B('TheMachine','机械旧日支配者','The Machine','tsorcRevamp:TheMachine','Hardmode','boss',[b],ds))

# Cataluminance (Triad)
b, ds = make_bag('TriadBag', extras=('StaminaVessel',), potion=True)
for tok,lo,hi,den in [('AuraOfIlluminance',1,1,1),('CrestOfSky',3,3,1),('DamagedCrystal',1,1,1),('DamagedFlameNozzle',1,1,1),('DamagedLaser',1,1,1),('DamagedRemote',1,1,1),('MechanicalWheelPiece',1,1,1),('HallowedBar',20,35,1),('SoulofSight',25,40,1),('TheTriadMask',1,1,7)]:
    ds.append(bag_drop('TriadBag',tok,lo,hi,den))
ds.append(direct('CataluminanceTrophy',1,1,10,None,None,'NPCs/Bosses/Triad/Cataluminance.cs#ModifyNPCLoot'))
bosses.append(B('Cataluminance','耀翳眼','Cataluminance','tsorcRevamp:Cataluminance','Hardmode','boss',[b],ds,
                notes=['三子魔眼（The Triad）最终 Boss；宝藏袋 TriadBag 中文名“宝藏袋（三子魔眼）”。']))

# Death
b, ds = make_bag('DeathBag', extras=('StaminaVessel',), potion=True)
for tok,lo,hi in [('HerosCrestItem',1,1),('GreatMagicShieldScroll',1,1),('MagicBarrierScroll',1,1),('Laevateinn',1,1),('HolyWarElixir',3,4)]:
    ds.append(bag_drop('DeathBag',tok,lo,hi))
bosses.append(B('Death','「死神」','Death','tsorcRevamp:Death','Hardmode','boss',[b],ds, aliases=['TrueDeath'],
                notes=['Death 与 TrueDeath（绝对死神）共用 DeathBag，合并为“死神”。']))

# BrokenOkiku
b, ds = make_bag('MindflayerIllusionBag', extras=('StaminaVessel',), potion=True)
ds.append(bag_drop('MindflayerIllusionBag','MindflayerIllusionRelic'))
bosses.append(B('BrokenOkiku','夺心魔王幻象','Mindflayer Illusion','tsorcRevamp:BrokenOkiku','Hardmode','boss',[b],ds))

# Attraidies
b, ds = make_bag('AttraidiesBag', extras=('EstusFlaskShard',), potion=True)
for tok,lo,hi in [('AuraOfDecay',1,1),('BloomShards',1,1),('ShatteredReflection',1,1),('SeveringDusk',1,1),('PyroclasticFlow',1,1),('HeavenPiercer',1,1),('TheEnd',1,1),('SoulOfAttraidies',15,23)]:
    ds.append(bag_drop('AttraidiesBag',tok,lo,hi))
bosses.append(B('Attraidies','阿卓迪斯','Attraidies','tsorcRevamp:Attraidies','Hardmode','boss',[b],ds))

# HeroofLumelia
b, ds = make_bag('HeroOfLumeliaBag', extras=('SublimeBoneDust',), potion=True)
for tok,lo,hi in [('SilverSerpentRingItem',1,1),('SoulCoin',100,150),('ArrowOfBard',15,30),('WolfMountItem',1,1),('WaterWalkingBoots',1,1),('MagicBarrierScroll',1,1),('Humanity',1,1),('ObsidianSkinPotion',1,1),('CrimsonPotion',2,5),('ShockwavePotion',2,5),('GreaterRestorationPotion',2,5),('LifeforcePotion',2,5)]:
    ds.append(bag_drop('HeroOfLumeliaBag',tok,lo,hi))
bosses.append(B('HeroofLumelia','鲁米利亚的英雄','Hero of Lumelia','tsorcRevamp:HeroofLumelia','Hardmode','boss',[b],ds))

# SerrisX
b, ds = make_bag('SerrisBag', extras=('StaminaVessel',), potion=True)
for tok,lo,hi,den in [('HarpyWings',1,1,1),('HolyWarElixir',1,2,1),('DemonDrugPotion',3,7,1),('ArmorDrugPotion',3,7,1)]:
    ds.append(bag_drop('SerrisBag',tok,lo,hi,den))
bosses.append(B('SerrisX','「赛里斯X型」','Serris','tsorcRevamp:SerrisX','Hardmode','boss',[b],ds))

# ShadowNinja
ds = [
 direct('YellowTail',1,1,6,None,None,'NPCs/Invaders/ShadowNinja.cs#ModifyNPCLoot'),
 direct('TaintedBow',1,1,8,None,None,'NPCs/Invaders/ShadowNinja.cs#ModifyNPCLoot'),
 direct('DarkSoulItem',900,1400,1,None,None,'NPCs/Invaders/ShadowNinja.cs#ModifyNPCLoot'),
 onkill('StaminaVessel',1,1,1,'世界首次击杀（OnKill 记入 NewSlain）','OnKillFirstKill','NPCs/Invaders/ShadowNinja.cs#OnKill'),
]
bosses.append(B('ShadowNinja','ShadowNinja','Shadow Ninja','tsorcRevamp:ShadowNinja','Hardmode','elite',[],ds))

# CursedDragon
ds = [
 direct('DragonCharm',1,1,1,None,None,'NPCs/Invaders/CursedDragon.cs#ModifyNPCLoot'),
 direct('StaminaVessel',1,1,1,'世界首次击杀（需 NPC 记录为 Boss）','FirstBossKillRule','NPCs/Invaders/CursedDragon.cs#ModifyNPCLoot'),
 direct('SublimeBoneDust',1,1,1,'世界首次击杀（需 NPC 记录为 Boss）','FirstBossKillRule','NPCs/Invaders/CursedDragon.cs#ModifyNPCLoot'),
]
bosses.append(B('CursedDragon','CursedDragon','Cursed Dragon','tsorcRevamp:CursedDragon','Hardmode','invader',[],ds))

# ---------------- SuperHardmode ----------------
# Kraken
b, ds = make_bag('KrakenBag', extras=('GuardianSoul','StaminaVessel','EstusFlaskShard'), potion=True)
for tok,lo,hi in [('DragoonHorn',1,1),('BarrowBlade',1,1),('HolyWarElixir',1,1),('KrakenFlesh',4,8)]:
    ds.append(bag_drop('KrakenBag',tok,lo,hi))
bosses.append(B('Kraken','克拉肯','Kraken','tsorcRevamp:Kraken','SuperHardmode','boss',[b],ds))

# FireFiendMarilith
b, ds = make_bag('MarilithBag', extras=('GuardianSoul','StaminaVessel','EstusFlaskShard'), potion=True)
for tok,lo,hi in [('ForgottenRisingSun',1,1),('FairyInABottle',1,1),('HolyWarElixir',1,1),('SpectreGoggles',1,1),('FieryScale',4,8),('MarilithSoul',2,2)]:
    ds.append(bag_drop('MarilithBag',tok,lo,hi))
ds.append(direct('LargeSapphire',1,1,1,'仅冒险模式（AdventureMode）','AdventureModeRule','NPCs/Bosses/SuperHardMode/Fiends/FireFiendMarilith.cs#ModifyNPCLoot'))
bosses.append(B('FireFiendMarilith','火焰恶魔马瑞丽斯','Fire Fiend Marilith','tsorcRevamp:FireFiendMarilith','SuperHardmode','boss',[b],ds))

# Nahdir
b, ds = make_bag('LichBag', extras=('GuardianSoul','StaminaVessel'), potion=True)
for tok,lo,hi in [('ForgottenGaiaSword',1,1),('HolyWarElixir',1,1),('LichBone',4,8)]:
    ds.append(bag_drop('LichBag',tok,lo,hi))
bosses.append(B('Nahdir','纳迪尔','Nahdir','tsorcRevamp:Nahdir','SuperHardmode','boss',[b],ds))

# Chaos
b, ds = make_bag('ChaosBag', extras=('GuardianSoul','SublimeBoneDust'), potion=True)
for tok,lo,hi in [('ElfinBow',1,1),('HolyWarElixir',1,1),('SoulOfChaos',3,6),('PurgingStone',1,1),('HolyWarElixir',2,3)]:
    ds.append(bag_drop('ChaosBag',tok,lo,hi))
bosses.append(B('Chaos','混沌','Chaos','tsorcRevamp:Chaos','SuperHardmode','boss',[b],ds))

# WyvernMageShadow
b, ds = make_bag('WyvernMageShadowBag', cond='击败时场上没有 GhostDragonHead 存活', ckey='GhostWyvernMageDropCondition', extras=('SoulVessel','SublimeBoneDust'), potion=True)
for tok,lo,hi in [('RingOfPower',1,1),('HolyWarElixir',1,1),('GhostWyvernSoul',8,8)]:
    ds.append(bag_drop('WyvernMageShadowBag',tok,lo,hi,1,'击败时场上没有 GhostDragonHead 存活'))
ds.append(direct('StarlightShardItem',2,4,1,'魂模式（失火者/受诅咒）','CursedRule','NPCs/Bosses/SuperHardMode/GhostWyvernMage/WyvernMageShadow.cs#ModifyNPCLoot'))
bosses.append(B('WyvernMageShadow','飞龙法师堕魂—渊影','Wyvern Mage Shadow','tsorcRevamp:WyvernMageShadow','SuperHardmode','boss',[b],ds))

# Seath
b, ds = make_bag('SeathBag', extras=('SublimeBoneDust',), potion=True)
for tok,lo,hi in [('WingsOfSeath',1,1),('BlueTearstoneRing',1,1),('PurgingStone',1,1),('DragonEssence',5,10),('BequeathedSoul',3,6),('HolyWarElixir',1,1)]:
    ds.append(bag_drop('SeathBag',tok,lo,hi))
bosses.append(B('SeathTheScalelessHead','无鳞的冰龙—希斯','Seath the Scaleless','tsorcRevamp:SeathTheScalelessHead','SuperHardmode','boss',[b],ds))

# GreatSerpentHead: two bags by SHM state
b_shm, ds_shm = make_bag('OolacileSerpentBag', cond='仅卓后（Super Hardmode）', ckey='SuperHardmodeRule', potion=True)
ds_shm += [
 bag_drop('OolacileSerpentBag','AbyssalFang',1,1,1,'仅卓后（Super Hardmode）','SuperHardmodeRule'),
 bag_drop('OolacileSerpentBag','Humanity',3,6,1,'仅卓后（Super Hardmode）'),
 bag_drop('OolacileSerpentBag','HolyWarElixir',2,4,1,'仅卓后（Super Hardmode）'),
]
b_phm, ds_phm = make_bag('GreatSerpentBag', cond='仅非卓后（肉前/肉后）', ckey='NonSuperHardmodeRule', extras=('StaminaVessel',), potion=True)
ds_phm += [
 bag_drop('GreatSerpentBag','GreatSerpentSoul',4,4,1,'仅非卓后（肉前/肉后）'),
 bag_drop('GreatSerpentBag','HolyWarElixir',3,3,1,'仅非卓后（肉前/肉后）'),
]
bosses.append(B('GreatSerpentHead','大蟒蛇','Great Serpent','tsorcRevamp:GreatSerpentHead','SuperHardmode','boss',[b_shm,b_phm],ds_shm+ds_phm,
                notes=['源码里有 2 个只在测试版（冒险）地图生效的 DynamicEvents 触发点：① 最终坐标 (5221,1506)（旧 5221,1306）无阶段条件，生成点最终 (5155,1518)，掉 GreatSerpentBag（含耐力容器）；② 最终坐标 (1012,721)（旧 1012,521）条件 SuperHardModeCustomCondition（卓后），生成点最终 (1012,731)，掉 OolacileSerpentBag（无耐力容器）。当前覆盖图按早先删除清单把 5221,1506 删了，所以图上只剩卓后一处。']))
bosses[-1]['map_triggers'] = [
 {'event_id':'52555db4-1a0f-4db1-8325-e5fc2981b319','name':'非卓后/常规遭遇','center':[5221,1506],'legacy_center':[5221,1306],'spawn':[5155,1518],'world_condition':'OnlyAdventureMapCondition','stage_condition':'无（Always；血量随当前进度：肉前 2万 / 肉后 5万）','bag':'GreatSerpentBag'},
 {'event_id':'80597988-ab62-43cf-9b67-9025d7c84a30','name':'卓后遭遇','center':[1012,721],'legacy_center':[1012,521],'spawn':[1012,731],'world_condition':'OnlyAdventureMapCondition','stage_condition':'SuperHardModeCustomCondition（仅卓后；血量 65万）','bag':'OolacileSerpentBag'},
]

# Artorias
b, ds = make_bag('ArtoriasBag', extras=('GuardianSoul','StaminaVessel'), potion=True)
for tok,lo,hi in [('CovenantOfArtoriasItem',1,1),('RingofArtorias',1,1),('WolfRingItem',1,1),('SoulOfArtorias',6,6),('HolyWarElixir',1,1)]:
    ds.append(bag_drop('ArtoriasBag',tok,lo,hi))
ds.append(direct('LargeAmethyst',1,1,1,'仅冒险模式（AdventureMode）','AdventureModeRule','NPCs/Bosses/SuperHardMode/Artorias.cs#ModifyNPCLoot'))
bosses.append(B('Artorias','亚尔特留斯','Artorias','tsorcRevamp:Artorias','SuperHardmode','boss',[b],ds))

# ---------------- meta & output ----------------
meta = {
 'title': 'tsorcRevamp 45 个 Boss / 精英怪掉落总表（专家 + 失火者/受诅咒）',
 'schema_version': 1,
 'generated_at': '2026-12-28',
 'repo': 'tsorcRevamp-1.4.4-tracked',
 'commit': 'ca0cf62',
 'mod_version': 'v0.16.4',
 'scope': '测试版（冒险）地图 + 专家难度 + 魂模式（失火者/受诅咒在代码中共用 SoulsMode，结果一致）；只收录该地图可触发的非 Remix 掉落',
 'counts': {'bosses': len(bosses),
            'PreHardmode': sum(1 for x in bosses if x['era']=='PreHardmode'),
            'Hardmode': sum(1 for x in bosses if x['era']=='Hardmode'),
            'SuperHardmode': sum(1 for x in bosses if x['era']=='SuperHardmode'),
            'drops': sum(len(x['drops']) for x in bosses)},
 'category_legend': {'boss': 'Boss', 'elite': '精英', 'invader': '入侵者', 'special': '剧情/特殊'},
 'via_legend': {
   'bag_content': '宝藏袋内物品（仅专家/大师掉袋）',
   'bag_extra': '宝藏袋附加规则（FirstBagRule / FirstBagCursedRule / 硬核袋附加 PotionOfReturn）',
   'direct': 'NPC 直接掉落规则（ModifyNPCLoot；仅收录专家+魂模式下可触发者）',
   'on_kill': 'OnKill 直接发放（精英首杀 StaminaVessel、KingSlime 显式 Dark Soul 等）',
   'event_extra': '动态事件完成时额外发放（DynamicEvents.json ExtraLootItemNames/Amounts）',
   'dialogue': '剧情对话/首胜奖励（LeonhardPhase1）'
 },
 'omitted': [
   '原版宝藏袋的基础内容（仓库不含 Terraria 本体掉落表；9 个原版 Boss 仅收录模组新增/修改部分）',
   '大师模式专属遗物（MasterModeCommonDrop）',
   '非专家专属掉落（NonExpertFirstKillRule / Conditions.NotExpert 分支）',
   '通用 Dark Soul 击杀掉币（DarkSoulNPC：每世界首杀按 NPC.value×魂倍率给 DarkSoulItem，消耗灵魂 1% 通用掉落；未逐条展开；KingSlime 等显式规则、精英 ModifyNPCLoot 里的 DarkSoulItem 已收录）',
   '钱币/墓碑/普通本体掉落等通用项'
 ],
 'notes': [
   '大蟒蛇（GreatSerpentHead）有 2 个冒险地图触发点：卓后 (1012,721) 掉 OolacileSerpentBag（无耐力容器）；非卓后 (5221,1506) 掉 GreatSerpentBag（含耐力容器）。HTML 地图与覆盖图两处均已标记，掉落绑定在 (5221,1506)。',
   'Death 与 TrueDeath（绝对死神）共用 DeathBag，合并记为「死神」。',
   '已排除当前不在游戏里的 AbyssalNinja、Faraam、NamelessKing。',
   '只收录测试版（冒险）地图可触发的事件：动态事件都要求 OnlyAdventureMapCondition；标注 RemixMapCondition 的事件（三翼联合 3858,1420、Skeletron Prime 1765,1479）已排除，并记录在对应 Boss 的 notes 与 meta.omitted 中。',
   'FirstBagRule = 每角色首次开启该宝藏袋（bagsOpened 按袋物品 ID 记录）；FirstBagCursedRule = 同时要求 SoulsMode。',
   '条件键 condition_key 取自源码类名/规则名，便于后续筛选。',
   'Remix 地图专属额外掉落（不收录）：三翼联合事件 永恒水晶×3、三位一体×4；Skeletron Prime 事件 超级治疗药水×6、永恒水晶×3。'
 ]
}

out = {'meta': meta, 'items': dict(sorted(ITEMS.items())), 'bosses': bosses}
# update counts after all D() calls filled ITEMS
meta['counts']['items'] = len(ITEMS)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

# report
print('wrote', OUT)
print(json.dumps(meta['counts'], ensure_ascii=False))
# sanity checks
ids = [b['id'] for b in bosses]
assert len(ids) == len(set(ids)), 'duplicate boss ids'
for b in bosses:
    for d in b['drops']:
        assert d['item'] in ITEMS, d
# check all items have en and at least one name
for iid, it in ITEMS.items():
    if not it.get('en'): print('NO EN:', iid, it)
# show drops counts by via
from collections import Counter
c = Counter(d['via'] for b in bosses for d in b['drops'])
print('via:', dict(c))
print('items total', len(ITEMS), 'zh-missing', sum(1 for v in ITEMS.values() if not v.get('zh')))
