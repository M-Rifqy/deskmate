"""Nama label (urutan deteksi) untuk tiap sheet di assets/v2/. None = judul bagian, dilewati."""
LABELS = {
    "b": [None, None, None, "walk", "falling", "yawn", "turn", "landing", "stretch", "sleeping",
          "held", "grooming", "petted", None, None, None, "belly", "pounce_ready", "climb", "kneading",
          "pounce", "edge_sit", "paw_swat", "hold_sign", "meow", "tail_chase", "celebrate", None,
          "drinking", None, "eating", "prop_food_bowl", "prop_box", "prop_pillow", "prop_bubble",
          "prop_sign", "prop_yarn", "prop_water_bowl", "yarn_play", "in_box"],
    "c": ["walk", "belly", "kneading", "turn", "meow", "held", "pounce_ready", "pounce", "falling",
          "paw_swat", "landing", "tail_chase", "sleeping", "climb", "petted", "edge_sit", "hold_sign",
          "yawn", "celebrate", "stretch", "drinking", "grooming", "eating", None, "yarn_play", "in_box"],
    "e": ["wave_hello", "wave_bye", "hang"],
    "f": ["laptop_focus", "pillow_sleep"],          # label di atas baris: dibaca per baris
    "d": ["walk", "falling", "landing", "turn", "sleeping", "held", "petted", "yawn", "belly",
          "stretch", "kneading", "grooming", "meow", "pounce_ready", "climb", "pounce", "edge_sit",
          "paw_swat", "hold_sign", "tail_chase", "celebrate"],
}
