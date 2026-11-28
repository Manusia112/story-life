"""English art prompts for every event, in one place.

Kept out of `events.py` so the story text stays readable and the prompts can be handed
to an image generator (or a painter) without touching game logic.
"""

PROMPTS = {
    "rusty_sword": (
        "A rusty ancient sword half-buried among the roots of an old tree, its corroded blade "
        "still emitting a faint blue spiritual glow, dark bamboo forest at dusk, drifting mist, "
        "traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, "
        "muted ink washes with a single cold highlight"
    ),
    "arrogant_senior": (
        "A haughty young sect senior in flowing white robes blocking a stone mountain path, "
        "spiritual energy rippling like boiling water around his sleeves, lesser disciples bowing "
        "in the background, steep cliffs and pines, traditional Chinese ink painting, xianxia, "
        "wuxia, mystical atmosphere, epic fantasy, restrained palette with cold blue qi"
    ),
    "medicine_garden": (
        "A forgotten herb garden behind moss-covered boulders, dark blue spiritual roots coiling "
        "like sleeping serpents with glassy translucent leaves, soil too black to be natural, no "
        "insects, faint sweet vapour, traditional Chinese ink painting, xianxia, mystical "
        "atmosphere, epic fantasy, eerie green glow in shadow"
    ),
    "star_fall": (
        "A meteor striking a distant valley, a violet wound torn across the twilight sky, metallic "
        "smoke rising, silhouetted cultivators gathering on ridges far away, traditional Chinese ink "
        "painting, xianxia, wuxia, mystical atmosphere, epic fantasy, vast scale, violet and ash grey"
    ),
    "ghost_bride": (
        "A ghost bride in soaked red wedding robes standing at a river's edge under a stopped rain, "
        "her veil dripping, her reflection absent from the water behind her, pale willows, "
        "traditional Chinese ink painting, xianxia, mystical atmosphere, epic fantasy, desaturated "
        "crimson against cold grey mist"
    ),
    "karma_child": (
        "A narrow dry stone well at the edge of a village, a small child's hand reaching up from the "
        "darkness, a fraying rope coiled on the rim, indifferent villagers walking past in the "
        "background, traditional Chinese ink painting, xianxia, mystical atmosphere, epic fantasy, "
        "heavy shadow with a single shaft of pale light"
    ),
    "sect_patrol": (
        "Lantern-bearing sect patrol moving between pine trunks at night, a grey-robed inspector "
        "raising a paper lantern to a young disciple's face, two scribes recording on wooden tablets "
        "behind him, traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic "
        "fantasy, warm lantern gold against cold blue night"
    ),
    "elder_gift": (
        "An old sect elder pausing in a long wooden corridor to press a small porcelain bottle into a "
        "young disciple's palm without a word, a single milk-white pill glowing inside, falling "
        "petals, traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, "
        "soft jade and ivory tones"
    ),
    "rogue_hunter": (
        "A weathered rogue hunter in patched furs offering a three-eyed hare still warm from the "
        "hunt, blood dark on its fur, a muddy forest road at dawn, distrust in both faces, "
        "traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, "
        "earth browns with one unnatural amber eye"
    ),
    "market_brawl": (
        "A red-robed cultivator striking an old market vendor to the ground in a stone-paved market, "
        "the crowd looking away, scattered spirit stones rolling across the flags, traditional "
        "Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, harsh crimson "
        "against grey stone"
    ),
    "dao_whisper": (
        "A cultivator seated in cross-legged meditation inside a bare cave, a single low tone "
        "visualised as concentric ripples in the air around his heart, his face caught between "
        "understanding and fear, traditional Chinese ink painting, xianxia, mystical atmosphere, "
        "epic fantasy, minimal composition, deep ink black with one pale gold ripple"
    ),
    "corpse_loot": (
        "A still-warm corpse in ragged robes lying in tall grass, a faintly pulsing ring on one "
        "finger, a living traveller hesitating above it, crows waiting in the branches, traditional "
        "Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, grim and quiet, "
        "ash tones with a thin silver glimmer"
    ),
    "duel_challenge": (
        "A green-robed young cultivator throwing a cloth to the ground in challenge, his sword half "
        "drawn and catching the light, two figures facing each other on a windy ridge, "
        "traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, "
        "dynamic brushwork, jade green and steel grey"
    ),
    "sealed_chest": (
        "A half-buried wooden chest beneath a great boulder, its paper talisman seals cracked and "
        "peeling but still warm, faint movement inside the lid, tangled roots and cold mist, "
        "traditional Chinese ink painting, xianxia, mystical atmosphere, epic fantasy, ochre wood "
        "against blue-black shadow"
    ),
    "merchant_pill": (
        "An old travelling merchant opening a lacquered box to reveal three pills arranged on red "
        "cloth, his nervous horse stamping behind him, a dusty road at the edge of a market town, "
        "traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, warm "
        "lacquer red and dust grey"
    ),
    "false_dawn": (
        "Two suns above a mountain range, the second one an immense half-lidded eye opening behind "
        "the clouds, birds frozen silent mid-flight, a lone figure on a cliff looking up, "
        "traditional Chinese ink painting, xianxia, mystical atmosphere, epic fantasy, overwhelming "
        "scale, pale gold and ink wash"
    ),
    "beggar_child": (
        "A barefoot beggar child crouched in the rain beneath a temple eave, holding out a cracked "
        "bowl, a young cultivator pausing with a pouch of spirit stones in hand, wet stone steps and "
        "a faded guardian lion, traditional Chinese ink painting, xianxia, wuxia, mystical "
        "atmosphere, epic fantasy, cold rain grey with one warm lantern"
    ),
    "merchant_robbery": (
        "A lone merchant on a mountain road at night, his cart lantern swinging, a shadowed "
        "cultivator blocking the path with a drawn blade and a hand outstretched for the coin box, "
        "cliff edge and distant valley lights, traditional Chinese ink painting, xianxia, wuxia, "
        "mystical atmosphere, epic fantasy, deep black with a single blade glint"
    ),
    "vengeful_enemy": (
        "A scarred cultivator in torn black robes descending on a lone traveller in a narrow ravine, "
        "sword light arcing like a crescent moon, resentful crimson qi trailing behind him, "
        "traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, "
        "violent diagonal composition, crimson and ink black"
    ),
    "heavenly_blessing": (
        "A cultivator kneeling in a high mountain shrine as a column of golden dawn light descends "
        "through the clouds onto his shoulders, lotus petals of light drifting upward, ancient "
        "stone pillars and incense smoke, traditional Chinese ink painting, xianxia, mystical "
        "atmosphere, epic fantasy, serene gold and pale ink"
    ),
}

BACKGROUNDS = {
    "sect_azure_cloud": (
        "Azure Cloud Sect at dawn, terraced halls and floating stone platforms wrapped in blue mist, "
        "pine trees clinging to cliff faces, disciples as small silhouettes on long stairways, "
        "traditional Chinese ink painting, xianxia, wuxia, mystical atmosphere, epic fantasy, "
        "azure and jade palette"
    ),
    "village_dawn": (
        "A small mortal village at first light, tiled roofs and cooking smoke, a dirt road leading "
        "toward distant cultivation mountains, one figure walking out with a bundle, traditional "
        "Chinese ink painting, xianxia, mystical atmosphere, epic fantasy, warm ochre and soft grey"
    ),
    "night_forest": (
        "A dark bamboo forest at night, moonlight falling in narrow shafts between thousands of "
        "stalks, faint blue spirit motes drifting, a single winding path, traditional Chinese ink "
        "painting, xianxia, mystical atmosphere, epic fantasy, monochrome ink with cold blue light"
    ),
    "mountain_peak": (
        "A bare mountain peak above a sea of clouds, wind-carved stone and one ancient twisted pine, "
        "the sky split between sunset gold and storm violet, traditional Chinese ink painting, "
        "xianxia, mystical atmosphere, epic fantasy, vast and empty"
    ),
}
