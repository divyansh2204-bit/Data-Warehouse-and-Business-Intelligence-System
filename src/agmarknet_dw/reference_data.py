"""Static reference knowledge used to build the reviewable reference files.

Everything here is an *inferred* classification and is written into data/reference/*.csv
where it can be reviewed and overridden. NEEDS HUMAN VERIFICATION.
"""
from __future__ import annotations

# Livestock is reported per animal, not per quintal.
LIVESTOCK_CODES = {212, 213, 214, 215, 216, 217, 218, 219}

# Commodities whose reported prices are suspected NOT to be Rs/quintal (e.g. per bunch,
# per 100/1000 nuts, per kg for loose flowers). Excluded from quintal-based comparisons.
UNVERIFIED_UNIT_CODES = {
    360: "Leafy herb; median price ~Rs 5 suggests per-bunch reporting",
    248: "Leafy vegetable; median price ~Rs 6 suggests per-bunch reporting",
    342: "Leafy vegetable; median price ~Rs 8 suggests per-bunch reporting",
    358: "Leafy vegetable; median price ~Rs 15 suggests per-bunch reporting",
    43: "Leafy herb; median ~Rs 20 with values up to ~21,000 suggests mixed per-bunch and per-quintal reporting",
    46: "Leafy vegetable; very wide spread (Rs 2 to 7,000) suggests mixed units",
    232: "Loose flower; median ~Rs 15 suggests per-kg or per-bunch reporting",
    229: "Loose flower; unit frequently per kg",
    235: "Loose flower; very wide spread (Rs 8 to 9,000) suggests mixed units",
    231: "Loose flower; very wide spread (Rs 25 to 20,000) suggests mixed units",
    228: "Loose flower; very wide spread (Rs 15 to 16,000) suggests mixed units",
    230: "Loose flower; very wide spread (Rs 125 to 50,000) suggests mixed units",
    138: "Coconut is commonly quoted per 1000 nuts",
    200: "Tender coconut is commonly quoted per 100 or 1000 nuts",
    125: "Single observation at Rs 7; unit unclear",
    161: "Mixed units by market: Pune-district markets report ~Rs 4-40 (likely per bunch/piece), others ~Rs 300-4,200 (per quintal)",
}

COMMODITY_GROUPS: dict[int, str] = {
    # Cereals and millets
    1: "Cereals & millets", 2: "Cereals & millets", 3: "Cereals & millets", 4: "Cereals & millets",
    5: "Cereals & millets", 28: "Cereals & millets", 29: "Cereals & millets", 30: "Cereals & millets",
    121: "Cereals & millets", 122: "Cereals & millets", 237: "Cereals & millets",
    # Pulses
    6: "Pulses", 8: "Pulses", 9: "Pulses", 49: "Pulses", 50: "Pulses", 63: "Pulses", 92: "Pulses",
    93: "Pulses", 114: "Pulses", 260: "Pulses", 263: "Pulses", 264: "Pulses", 265: "Pulses",
    269: "Pulses", 281: "Pulses", 284: "Pulses", 295: "Pulses",
    # Oilseeds
    10: "Oilseeds", 11: "Oilseeds", 12: "Oilseeds", 13: "Oilseeds", 14: "Oilseeds", 59: "Oilseeds",
    123: "Oilseeds", 124: "Oilseeds", 125: "Oilseeds", 126: "Oilseeds", 268: "Oilseeds",
    # Fibres
    15: "Fibres", 16: "Fibres",
    # Spices and condiments
    25: "Spices & condiments", 26: "Spices & condiments", 27: "Spices & condiments",
    38: "Spices & condiments", 39: "Spices & condiments", 47: "Spices & condiments",
    108: "Spices & condiments", 132: "Spices & condiments", 208: "Spices & condiments",
    261: "Spices & condiments",
    # Leafy vegetables
    43: "Leafy vegetables", 46: "Leafy vegetables", 248: "Leafy vegetables", 342: "Leafy vegetables",
    358: "Leafy vegetables", 360: "Leafy vegetables",
    # Vegetables
    23: "Vegetables", 24: "Vegetables", 34: "Vegetables", 35: "Vegetables", 75: "Vegetables",
    78: "Vegetables", 81: "Vegetables", 82: "Vegetables", 83: "Vegetables", 84: "Vegetables",
    85: "Vegetables", 87: "Vegetables", 88: "Vegetables", 90: "Vegetables", 94: "Vegetables",
    103: "Vegetables", 152: "Vegetables", 153: "Vegetables", 154: "Vegetables", 155: "Vegetables",
    156: "Vegetables", 157: "Vegetables", 158: "Vegetables", 159: "Vegetables", 160: "Vegetables",
    161: "Vegetables", 162: "Vegetables", 163: "Vegetables", 164: "Vegetables", 165: "Vegetables",
    166: "Vegetables", 167: "Vegetables", 168: "Vegetables", 169: "Vegetables", 170: "Vegetables",
    173: "Vegetables", 174: "Vegetables", 176: "Vegetables", 177: "Vegetables", 178: "Vegetables",
    224: "Vegetables", 296: "Vegetables", 298: "Vegetables", 302: "Vegetables", 303: "Vegetables",
    304: "Vegetables",
    # Fruits
    17: "Fruits", 18: "Fruits", 19: "Fruits", 20: "Fruits", 21: "Fruits", 22: "Fruits", 71: "Fruits",
    72: "Fruits", 73: "Fruits", 77: "Fruits", 172: "Fruits", 180: "Fruits", 182: "Fruits",
    184: "Fruits", 185: "Fruits", 187: "Fruits", 190: "Fruits", 201: "Fruits", 329: "Fruits",
    330: "Fruits", 331: "Fruits", 351: "Fruits", 355: "Fruits",
    # Dry fruits and nuts
    36: "Dry fruits & nuts", 278: "Dry fruits & nuts",
    # Plantation crops
    129: "Plantation crops", 138: "Plantation crops", 140: "Plantation crops", 200: "Plantation crops",
    # Flowers
    228: "Flowers", 229: "Flowers", 230: "Flowers", 231: "Flowers", 232: "Flowers", 235: "Flowers",
    # Livestock
    212: "Livestock", 213: "Livestock", 214: "Livestock", 215: "Livestock", 216: "Livestock",
    217: "Livestock", 218: "Livestock", 219: "Livestock",
    # Other
    74: "Sugar & jaggery", 151: "Sugar & jaggery", 207: "Other",
}

GRADES = {
    "FAQ": ("Fair Average Quality", "Quality"),
    "Non-FAQ": ("Below Fair Average Quality", "Quality"),
    "Local": ("Local / ungraded produce", "Local"),
    "Small": ("Size grade: small", "Size"),
    "Medium": ("Size grade: medium", "Size"),
    "Large": ("Size grade: large", "Size"),
    "Ref grade-1": ("Reference grade 1", "Reference"),
    "Ref grade-2": ("Reference grade 2", "Reference"),
    "Unknown": ("Grade not reported", "Unknown"),
}

# Tokens ignored when looking for the distinctive word of a market name.
GENERIC_MARKET_TOKENS = {
    "apmc", "agriculture", "agricultural", "produce", "market", "comitee", "committee", "shree",
    "shri", "sri", "the", "krushi", "krishi", "utpanna", "utpann", "bazar", "bajar", "yard", "pvt",
    "ltd", "limited", "co", "company", "producer", "farmers", "farmar", "dist", "tal", "f", "v", "ff",
}
