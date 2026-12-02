import copy
import json
import math
import os
import time

SAVE_FILE = os.path.join(os.path.dirname(__file__), "glamverse_save.json")

# Palette constants (Pastel Pink, Lavender, Champagne Gold, Pearl White + Ink)
UI_PEARL = (253, 251, 249)
UI_WHITE = (255, 255, 255)
UI_BLUSH = (248, 227, 236)
UI_LAVENDER = (236, 230, 246)
UI_GOLD = (197, 155, 95)
UI_GOLD_LIGHT = (229, 207, 168)
UI_INK = (42, 31, 45)
UI_MUTED = (107, 91, 112)
UI_BORDER = (224, 212, 224)
UI_RUBY = (155, 35, 53)

SKIN_TONES = [
    ("Porcelain", "#FDE7DC"),
    ("Warm Ivory", "#F6D3BE"),
    ("Honey Peach", "#EBB796"),
    ("Golden Tan", "#D89A6C"),
    ("Caramel", "#BD7A4C"),
    ("Warm Bronze", "#9A5B36"),
    ("Chestnut", "#774124"),
    ("Espresso", "#542B17"),
]

EYE_COLORS = [
    ("Hazel", "#7B542E"),
    ("Emerald", "#2D6A4F"),
    ("Sapphire", "#2B5B8C"),
    ("Amethyst", "#6B4E8A"),
    ("Amber", "#A46224"),
    ("Obsidian", "#2B2228"),
    ("Seafoam", "#4D8A82"),
    ("Rose", "#9A556E"),
]

COUTURE_COLORS = [
    ("Blush Rose", "#F4B8CC"),
    ("Lavender", "#C8B6E2"),
    ("Champagne", "#E5CFA8"),
    ("Pearl Ivory", "#F9F5F0"),
    ("Mauve", "#B98EA7"),
    ("Plum", "#3A2342"),
    ("Ruby", "#9B2335"),
    ("Emerald", "#1F6357"),
    ("Sapphire", "#1F3A68"),
    ("Ice Blue", "#BFE0F5"),
    ("Coral", "#E87A6F"),
    ("Onyx", "#1E1B24"),
]

HAIR_COLORS = [
    ("Espresso", "#2B1D1B"),
    ("Chestnut", "#5A3628"),
    ("Honey Blonde", "#D8A96B"),
    ("Platinum", "#F2E8DC"),
    ("Auburn", "#8E3E33"),
    ("Lavender", "#B49CE0"),
    ("Rose Gold", "#D896A4"),
    ("Raven", "#181622"),
]

GEM_PRESETS = [
    ("Diamond", "#F4F7FC"),
    ("Rose Quartz", "#F29EB8"),
    ("Amethyst", "#9F6FD4"),
    ("Ruby", "#C92A42"),
    ("Sapphire", "#2A5EC9"),
    ("Emerald", "#249464"),
    ("Topaz", "#E3B96E"),
    ("Pearl", "#FBF8F3"),
]

LIP_SWATCHES = [
    "#C95B72", "#9F2943", "#E48D9E", "#B65869",
    "#7D3251", "#D97A64", "#E096A8", "#5A1F33",
]

SHADOW_SWATCHES = [
    "#C8A6D6", "#E6B7C6", "#D4AE7A", "#8C679E",
    "#5E7CA6", "#7FA696", "#8A5E5A", "#3A2945",
]

BLUSH_SWATCHES = [
    "#EA91A4", "#E87A6F", "#D87C8F", "#C47FB2", "#BA5C68",
]


def hex_to_rgb(hex_str):
    clean = hex_str.lstrip("#")
    if len(clean) == 3:
        clean = "".join(c * 2 for c in clean)
    try:
        return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))
    except Exception:
        return (240, 184, 204)


def rgb_to_hex(rgb):
    r, g, b = [max(0, min(255, int(c))) for c in rgb]
    return f"#{r:02X}{g:02X}{b:02X}"


def adjust_rgb(rgb, delta):
    return tuple(max(0, min(255, int(c + delta))) for c in rgb)


def blend_rgb(c1, c2, t):
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))


def color_distance(hex_a, hex_b):
    r1, g1, b1 = hex_to_rgb(hex_a)
    r2, g2, b2 = hex_to_rgb(hex_b)
    return math.sqrt((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2)


DEFAULT_LOOK = {
    "model": {
        "skinTone": "#EBB796",
        "eyeColor": "#7B542E",
        "eyeShape": "almond",
        "lipShape": "plump",
        "browArch": "soft",
        "bodyType": "hourglass",
        "freckles": False,
        "pose": "classic",
    },
    "fashion": {
        "silhouette": "princess_gown",
        "neckline": "sweetheart",
        "sleeves": "flutter",
        "skirtLength": "floor",
        "skirtShape": "ballgown",
        "fabric": "satin",
        "primaryColor": "#F4B8CC",
        "secondaryColor": "#E5CFA8",
        "pattern": "floral_embroidery",
        "decorations": [
            {"id": "dec-1", "kind": "bow", "x": 210, "y": 296, "scale": 0.9, "rotation": 0, "color": "#E5CFA8"},
            {"id": "dec-2", "kind": "pearl", "x": 185, "y": 238, "scale": 0.8, "rotation": 0, "color": "#FDFBF9"},
            {"id": "dec-3", "kind": "pearl", "x": 235, "y": 238, "scale": 0.8, "rotation": 0, "color": "#FDFBF9"},
        ],
    },
    "jewellery": {
        "necklace": "pendant",
        "earrings": "drops",
        "bracelets": "bangle",
        "ring": "solitaire",
        "anklet": "none",
        "crown": "tiara",
        "metal": "gold",
        "gemShape": "teardrop",
        "gemColor": "#F29EB8",
        "gemSize": 1.0,
        "gemArrangement": "solitaire",
    },
    "makeup": {
        "foundationShade": "#F5D8C8",
        "foundationIntensity": 0.25,
        "blushColor": "#EA91A4",
        "blushIntensity": 0.48,
        "eyeshadowColor": "#C8A6D6",
        "eyeshadowSecondary": "#E5CFA8",
        "eyeshadowIntensity": 0.55,
        "eyelinerStyle": "winged",
        "eyelinerColor": "#2A1F2D",
        "eyelinerIntensity": 0.72,
        "mascaraIntensity": 0.75,
        "eyebrowColor": "#4B3228",
        "eyebrowIntensity": 0.65,
        "lipstickColor": "#C95B72",
        "lipstickIntensity": 0.78,
        "lipGloss": 0.6,
        "highlighterIntensity": 0.55,
        "faceArt": "shimmer_dust",
        "faceArtColor": "#F6E3B8",
        "faceArtIntensity": 0.45,
    },
    "hair": {
        "baseStyle": "princess_halfup",
        "length": "long",
        "bangs": "curtain",
        "volume": 1.0,
        "primaryColor": "#5A3628",
        "highlightColor": "#D8A96B",
        "highlightIntensity": 0.45,
        "ombreEnabled": False,
        "ombreColor": "#D896A4",
    },
    "hairAccessories": [
        {
            "id": "ha-1",
            "kind": "diamond_pin",
            "x": 244,
            "y": 92,
            "scale": 0.9,
            "rotation": -18,
            "color": "#F4F7FC",
            "secondaryColor": "#E5CFA8",
        }
    ],
}


def make_sample_looks():
    look1 = copy.deepcopy(DEFAULT_LOOK)
    look1["id"] = "sample-champagne-rose"
    look1["name"] = "Champagne Rose Debut"
    look1["bestScore"] = 92

    look2 = copy.deepcopy(DEFAULT_LOOK)
    look2["id"] = "sample-midnight-galaxie"
    look2["name"] = "Midnight Galaxie Gown"
    look2["model"].update({"skinTone": "#BD7A4C", "eyeColor": "#2D6A4F", "eyeShape": "cat", "bodyType": "tall", "pose": "hip"})
    look2["fashion"].update({
        "silhouette": "runway_couture",
        "neckline": "halter",
        "sleeves": "sleeveless",
        "skirtLength": "train",
        "skirtShape": "mermaid",
        "fabric": "velvet",
        "primaryColor": "#3A2342",
        "secondaryColor": "#C59B5F",
        "pattern": "stars_celestial",
        "decorations": [
            {"id": "ds-1", "kind": "star", "x": 210, "y": 268, "scale": 1.05, "rotation": 12, "color": "#E5CFA8"},
            {"id": "ds-2", "kind": "diamond", "x": 210, "y": 350, "scale": 0.9, "rotation": 0, "color": "#F4F7FC"},
        ],
    })
    look2["jewellery"].update({
        "necklace": "collar", "earrings": "chandelier", "bracelets": "cuff",
        "crown": "halo_diadem", "gemShape": "marquise", "gemColor": "#E3B96E",
    })
    look2["hair"].update({"baseStyle": "bun", "primaryColor": "#181622", "highlightColor": "#6B4E8A"})
    look2["hairAccessories"] = []
    return [look1, look2]


FASHION_CHALLENGES = [
    {
        "id": "royal_princess",
        "title": "Royal Princess",
        "subtitle": "Coronation Ball at the Crystal Salon",
        "brief": "Design a regal ballgown with luminous satin or silk, pearls or diamonds, and a tiara.",
        "targetColors": ["#F4B8CC", "#C8B6E2", "#E5CFA8", "#F9F5F0", "#BFE0F5"],
        "preferredSilhouettes": ["princess_gown", "wedding_dress"],
        "preferredFabrics": ["satin", "silk", "organza"],
        "preferredDecorations": ["pearl", "diamond", "bow", "embroidery"],
        "hairBonus": ["princess_halfup", "curly", "bun"],
        "runwayEnv": "enchanted_palace",
        "rewardCoins": 180,
        "unlockRewardLabel": "Imperial Filigree Brooch",
    },
    {
        "id": "enchanted_forest",
        "title": "Enchanted Forest",
        "subtitle": "Twilight Blossom Conservatory",
        "brief": "Blend botanical emerald, lavender, and floral embroidery with flowing organza or lace.",
        "targetColors": ["#1F6357", "#C8B6E2", "#F4B8CC", "#E5CFA8"],
        "preferredSilhouettes": ["princess_gown", "party_dress", "runway_couture"],
        "preferredFabrics": ["organza", "lace", "silk"],
        "preferredDecorations": ["flower", "butterfly", "embroidery", "ribbon"],
        "hairBonus": ["wavy", "braids", "princess_halfup"],
        "runwayEnv": "enchanted_palace",
        "rewardCoins": 200,
        "unlockRewardLabel": "Sylvan Blossom Trim",
    },
    {
        "id": "met_gala",
        "title": "Met Gala",
        "subtitle": "Avant-Garde Couture Staircase",
        "brief": "Architectural runway silhouette with metallic accents, dramatic makeup, and celestial sparkle.",
        "targetColors": ["#3A2342", "#1E1B24", "#E5CFA8", "#9B2335", "#C8B6E2"],
        "preferredSilhouettes": ["runway_couture", "princess_gown"],
        "preferredFabrics": ["velvet", "glitter", "satin"],
        "preferredDecorations": ["star", "diamond", "embroidery"],
        "hairBonus": ["bun", "straight", "ponytail"],
        "runwayEnv": "midnight_gala",
        "rewardCoins": 240,
        "unlockRewardLabel": "Celestial Couture Foil",
    },
    {
        "id": "winter_wonderland",
        "title": "Winter Wonderland",
        "subtitle": "Frosted Diamond Ice Pavilion",
        "brief": "Style icy pearl white, frost blue, and silver shimmer with sparkling glitter or lace.",
        "targetColors": ["#F9F5F0", "#BFE0F5", "#C8B6E2", "#F4F7FC"],
        "preferredSilhouettes": ["princess_gown", "wedding_dress", "party_dress"],
        "preferredFabrics": ["glitter", "organza", "lace"],
        "preferredDecorations": ["diamond", "star", "pearl"],
        "hairBonus": ["wavy", "princess_halfup", "straight"],
        "runwayEnv": "enchanted_palace",
        "rewardCoins": 200,
        "unlockRewardLabel": "Glacier Prism Gem Cut",
    },
    {
        "id": "bollywood_glamour",
        "title": "Bollywood Glamour",
        "subtitle": "Royal Sangeet & Starlight Gala",
        "brief": "Celebrate rich ruby, emerald, champagne gold, and ornate embroidery with statement jewellery.",
        "targetColors": ["#9B2335", "#E5CFA8", "#1F6357", "#E87A6F", "#F4B8CC"],
        "preferredSilhouettes": ["princess_gown", "skirt_top", "runway_couture"],
        "preferredFabrics": ["silk", "velvet", "glitter"],
        "preferredDecorations": ["embroidery", "flower", "diamond", "pearl"],
        "hairBonus": ["braids", "wavy", "bun"],
        "runwayEnv": "golden_horizon",
        "rewardCoins": 220,
        "unlockRewardLabel": "Royal Gold Jhumka Accent",
    },
    {
        "id": "paris_fashion_week",
        "title": "Paris Fashion Week",
        "subtitle": "Grand Palais Haute Couture",
        "brief": "Effortless Parisian elegance: tailored silhouettes, silk or satin drape, winged liner, chic hair.",
        "targetColors": ["#1E1B24", "#F9F5F0", "#E5CFA8", "#B98EA7", "#F4B8CC"],
        "preferredSilhouettes": ["runway_couture", "skirt_top", "casual_outfit", "party_dress"],
        "preferredFabrics": ["silk", "satin", "velvet"],
        "preferredDecorations": ["bow", "pearl", "ribbon"],
        "hairBonus": ["bob", "bun", "straight", "ponytail"],
        "runwayEnv": "paris_palais",
        "rewardCoins": 210,
        "unlockRewardLabel": "Parisian Velvet Trim",
    },
    {
        "id": "fairy_fantasy",
        "title": "Fairy Fantasy",
        "subtitle": "Moonlit Lavender Meadow",
        "brief": "Ethereal fairy look with pastel lavender, rose blush, butterfly accents, and shimmer.",
        "targetColors": ["#C8B6E2", "#F4B8CC", "#BFE0F5", "#F9F5F0"],
        "preferredSilhouettes": ["party_dress", "princess_gown", "skirt_top"],
        "preferredFabrics": ["organza", "glitter", "lace"],
        "preferredDecorations": ["butterfly", "flower", "star", "pearl"],
        "hairBonus": ["curly", "wavy", "princess_halfup"],
        "runwayEnv": "enchanted_palace",
        "rewardCoins": 190,
        "unlockRewardLabel": "Fae Butterfly Brooch",
    },
    {
        "id": "red_carpet",
        "title": "Red Carpet",
        "subtitle": "Awards Premiere Night",
        "brief": "Steal the spotlight in glamorous satin or velvet mermaid couture, bold lips, and diamond drops.",
        "targetColors": ["#9B2335", "#1E1B24", "#E5CFA8", "#1F3A68", "#F4B8CC"],
        "preferredSilhouettes": ["runway_couture", "party_dress", "princess_gown"],
        "preferredFabrics": ["satin", "velvet", "glitter", "silk"],
        "preferredDecorations": ["diamond", "star", "bow"],
        "hairBonus": ["wavy", "bun", "ponytail", "straight"],
        "runwayEnv": "midnight_gala",
        "rewardCoins": 220,
        "unlockRewardLabel": "Starlight Carpet Shimmer",
    },
    {
        "id": "dream_wedding",
        "title": "Dream Wedding",
        "subtitle": "Chateau Garden Vows",
        "brief": "Timeless bridal creation in pearl white, champagne, or soft blush lace with floral pearls.",
        "targetColors": ["#F9F5F0", "#E5CFA8", "#F4B8CC", "#C8B6E2"],
        "preferredSilhouettes": ["wedding_dress", "princess_gown"],
        "preferredFabrics": ["lace", "organza", "satin", "silk"],
        "preferredDecorations": ["pearl", "flower", "embroidery", "ribbon"],
        "hairBonus": ["bun", "princess_halfup", "wavy"],
        "runwayEnv": "golden_horizon",
        "rewardCoins": 230,
        "unlockRewardLabel": "Chateau Pearl Lace",
    },
    {
        "id": "futuristic_fashion",
        "title": "Futuristic Fashion",
        "subtitle": "2099 Lumina Cyber Atelier",
        "brief": "Sculptural shapes, metallic ice/silver tones, graphic eyeliner, and sleek futuristic hair.",
        "targetColors": ["#BFE0F5", "#C8B6E2", "#F9F5F0", "#1E1B24", "#1F3A68"],
        "preferredSilhouettes": ["runway_couture", "party_dress", "skirt_top"],
        "preferredFabrics": ["glitter", "satin", "organza"],
        "preferredDecorations": ["star", "diamond"],
        "hairBonus": ["straight", "ponytail", "bob"],
        "runwayEnv": "paris_palais",
        "rewardCoins": 250,
        "unlockRewardLabel": "Lumina Chrome Finish",
    },
]


def evaluate_look_for_challenge(look, challenge):
    feedback = []
    fashion = look["fashion"]
    jewel = look["jewellery"]
    makeup = look["makeup"]
    hair = look["hair"]

    theme_score = 46
    if fashion["silhouette"] in challenge["preferredSilhouettes"]:
        theme_score += 18
        feedback.append("Silhouette fits the theme briefing wonderfully.")
    else:
        feedback.append("Try a silhouette tailored closer to the theme brief.")

    if fashion["fabric"] in challenge["preferredFabrics"]:
        theme_score += 14

    matched_decs = sum(
        1 for d in fashion["decorations"] if d["kind"] in challenge["preferredDecorations"]
    )
    theme_score += min(14, matched_decs * 5)
    if hair["baseStyle"] in challenge["hairBonus"]:
        theme_score += 8

    color_score = 52
    best_dist = min(color_distance(fashion["primaryColor"], tc) for tc in challenge["targetColors"])
    if best_dist < 65:
        color_score += 24
        feedback.append("Primary gown hue harmonizes with the theme palette.")
    elif best_dist < 120:
        color_score += 14

    sec_dist = color_distance(fashion["primaryColor"], fashion["secondaryColor"])
    if 25 < sec_dist < 260:
        color_score += 12

    if makeup["lipstickIntensity"] > 0.3 and makeup["eyeshadowIntensity"] > 0.25:
        color_score += 12

    creativity = 45
    creativity += min(20, len(fashion["decorations"]) * 5)
    creativity += min(12, len(look["hairAccessories"]) * 6)
    if fashion["pattern"] != "none":
        creativity += 8
    if jewel["necklace"] != "none":
        creativity += 4
    if jewel["earrings"] != "none":
        creativity += 4
    if jewel["crown"] != "none":
        creativity += 4
    if makeup["faceArt"] != "none":
        creativity += 5
    if hair["highlightIntensity"] > 0.2 or hair["ombreEnabled"]:
        creativity += 6

    if len(fashion["decorations"]) >= 2:
        feedback.append("Custom placed embellishments add rich couture detail.")
    else:
        feedback.append("Add dress or hair embellishments for extra atelier points.")

    theme_match = min(100, round(theme_score))
    color_coord = min(100, round(color_score))
    creativity_val = min(100, round(creativity))
    total = round(theme_match * 0.4 + color_coord * 0.3 + creativity_val * 0.3)
    stars = 3 if total >= 86 else (2 if total >= 70 else 1)
    coins_earned = round(challenge["rewardCoins"] * (stars / 3))

    return {
        "totalScore": total,
        "themeMatch": theme_match,
        "colorCoordination": color_coord,
        "creativity": creativity_val,
        "stars": stars,
        "coinsEarned": coins_earned,
        "feedback": feedback[:3],
        "unlockedItem": challenge["unlockRewardLabel"] if stars >= 2 else None,
    }


def load_progress():
    default_data = {
        "coins": 350,
        "stars": 0,
        "unlockedMaterials": [],
        "completedChallenges": {},
        "savedLooks": make_sample_looks(),
        "activeDraft": copy.deepcopy(DEFAULT_LOOK),
    }
    if not os.path.exists(SAVE_FILE):
        return default_data
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in default_data.items():
            if k not in data:
                data[k] = v
        return data
    except Exception:
        return default_data


def save_progress(progress):
    try:
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(progress, f, indent=2)
    except Exception:
        pass


def make_saved_look(look, name, existing_id=None, best_score=None):
    saved = copy.deepcopy(look)
    saved["id"] = existing_id or f"look-{int(time.time() * 1000)}"
    saved["name"] = name.strip() or "Untitled Couture Look"
    if best_score is not None:
        saved["bestScore"] = best_score
    return saved
