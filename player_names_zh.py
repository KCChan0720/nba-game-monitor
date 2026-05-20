# NBA 球员中文名对照表
# 格式：英文全名（首字母大写）→ 中文名
PLAYER_NAMES_ZH = {
    # 湖人
    "LeBron James": "詹姆斯",
    "Anthony Davis": "戴维斯",
    "Austin Reaves": "里夫斯",
    "D'Angelo Russell": "罗素",
    "Rui Hachimura": "八村塁",

    # 勇士
    "Stephen Curry": "库里",
    "Klay Thompson": "克莱",
    "Draymond Green": "格林",
    "Andrew Wiggins": "威金斯",
    "Jonathan Kuminga": "库明加",

    # 凯尔特人
    "Jayson Tatum": "塔图姆",
    "Jaylen Brown": "布朗",
    "Kristaps Porzingis": "波尔津吉斯",
    "Jrue Holiday": "霍利迪",
    "Al Horford": "霍福德",

    # 热火
    "Jimmy Butler": "巴特勒",
    "Bam Adebayo": "阿德巴约",
    "Tyler Herro": "希罗",
    "Kyle Lowry": "洛瑞",

    # 掘金
    "Nikola Jokic": "约基奇",
    "Jamal Murray": "穆雷",
    "Michael Porter Jr.": "波特",
    "Aaron Gordon": "戈登",

    # 太阳
    "Kevin Durant": "杜兰特",
    "Devin Booker": "布克",
    "Bradley Beal": "比尔",
    "Jusuf Nurkic": "努尔基奇",

    # 篮网
    "Mikal Bridges": "布里奇斯",
    "Cam Thomas": "卡梅隆·托马斯",
    "Ben Simmons": "西蒙斯",

    # 尼克斯
    "Jalen Brunson": "布伦森",
    "Julius Randle": "兰德尔",
    "RJ Barrett": "巴雷特",
    "OG Anunoby": "阿努诺比",
    "Josh Hart": "哈特",

    # 骑士
    "Donovan Mitchell": "米切尔",
    "Darius Garland": "加兰",
    "Evan Mobley": "莫布利",
    "Jarrett Allen": "贾雷特·艾伦",

    # 雄鹿
    "Giannis Antetokounmpo": "字母哥",
    "Damian Lillard": "利拉德",
    "Khris Middleton": "米德尔顿",
    "Brook Lopez": "洛佩斯",

    # 76人
    "Joel Embiid": "恩比德",
    "Tyrese Maxey": "马克西",
    "Tobias Harris": "哈里斯",
    "Kelly Oubre Jr.": "乌布雷",

    # 猛龙
    "Pascal Siakam": "西亚卡姆",
    "Scottie Barnes": "巴恩斯",
    "OG Anunoby": "阿努诺比",

    # 老鹰
    "Trae Young": "特雷·杨",
    "Dejounte Murray": "穆雷",
    "Clint Capela": "卡佩拉",

    # 公牛
    "Zach LaVine": "拉文",
    "DeMar DeRozan": "德罗赞",
    "Nikola Vucevic": "武切维奇",

    # 魔术
    "Paolo Banchero": "班切罗",
    "Franz Wagner": "弗朗兹·瓦格纳",
    "Wendell Carter Jr.": "卡特",

    # 活塞
    "Cade Cunningham": "坎宁安",
    "Jalen Duren": "杜伦",
    "Bojan Bogdanovic": "博格达诺维奇",

    # 雷霆
    "Shai Gilgeous-Alexander": "SGA",
    "Chet Holmgren": "霍姆格伦",
    "Luguentz Dort": "多特",
    "Josh Giddey": "吉迪",

    # 马刺
    "Victor Wembanyama": "文班亚马",
    "Devin Vassell": "瓦塞尔",
    "Keldon Johnson": "约翰逊",

    # 火箭
    "Alperen Sengun": "申京",
    "Jalen Green": "贾伦·格林",
    "Fred VanVleet": "范弗利特",
    "Jabari Smith Jr.": "史密斯",

    # 独行侠
    "Luka Doncic": "卢卡",
    "Kyrie Irving": "欧文",
    "Tim Hardaway Jr.": "小哈达威",
    "Maxi Kleber": "克莱贝尔",

    # 灰熊
    "Ja Morant": "莫兰特",
    "Jaren Jackson Jr.": "小杰克逊",
    "Desmond Bane": "贝恩",

    # 鹈鹕
    "Zion Williamson": "锡安",
    "Brandon Ingram": "英格拉姆",
    "CJ McCollum": "麦科勒姆",
    "Jonas Valanciunas": "瓦兰丘纳斯",

    # 爵士
    "Lauri Markkanen": "马尔卡宁",
    "Jordan Clarkson": "克拉克森",
    "John Collins": "柯林斯",

    # 开拓者
    "Anfernee Simons": "西蒙斯",
    "Jerami Grant": "格兰特",
    "Scoot Henderson": "亨德森",

    # 国王
    "De'Aaron Fox": "福克斯",
    "Domantas Sabonis": "萨博尼斯",
    "Kevin Huerter": "休尔特",
    "Harrison Barnes": "哈里森·巴恩斯",

    # 快船
    "Kawhi Leonard": "莱昂纳德",
    "Paul George": "保罗·乔治",
    "James Harden": "哈登",
    "Russell Westbrook": "威少",

    # 马刺 / 其他
    "Chris Paul": "保罗",
    "LaMelo Ball": "拉梅洛",
    "Miles Bridges": "迈尔斯·布里奇斯",
}


def get_player_name_zh(full_name: str) -> str:
    """返回球员中文名，未收录则返回缩写英文名（如 S.Curry）"""
    if full_name in PLAYER_NAMES_ZH:
        return PLAYER_NAMES_ZH[full_name]
    # 回退：首字母.姓
    parts = full_name.split()
    if len(parts) >= 2:
        return f'{parts[0][0]}.{parts[1]}'
    return full_name
