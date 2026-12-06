#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""Scenario library (namespace "scenario."): real-life episode blueprints.

Each scenario is DATA (domain, hook, metaphor, insight, beats, cast, locations,
set props, fx/ui/camera/transition/foley picks, a short bilingual dialogue).
`build_story_skeleton(name, lang, duration)` turns one into a complete
living_world story dict that passes catalog.validate_story_names; mode
vertical_arena / parallel_contrast scenarios also get a `notes` field that
describes how to adapt the skeleton to that mode.

API: LIBRARY, list_items(), get_scenario(name), suggest_scenarios(keywords, n),
build_story_skeleton(name, lang="id", duration=46.0), run_selftest().
Skeletons carry no voice_wav: build_audio_and_sync falls back to its synthetic
dialogue track when the field is missing.
"""
import functools
import importlib
import json
import re
import zlib

LIBRARY = {}
GROUND_Y = 965
LANGS = ("id", "en")

_INDOOR = {
    "airport_lounge", "art_studio_loft", "bedroom_midnight", "greenhouse_botanical", "laundromat_2am",
    "library_study", "office_modern", "ramen_izakaya", "subway_car", "school_classroom", "home_kitchen_morning",
    "hospital_corridor", "gym_locker_room", "cozy_bookstore", "science_lab", "music_stage_backstage",
}
_AMB = {
    "library_study": "library_hush", "office_modern": "bustling_office", "subway_car": "train_cabin",
    "laundromat_2am": "midnight_laundromat", "city_street_crosswalk": "city_street",
    "night_market_stalls": "night_market", "morning_market_pasar": "night_market", "home_kitchen_morning": "morning_kitchen",
    "hospital_corridor": "hospital_corridor", "gym_locker_room": "gym_hum", "rainy_bus_stop_night": "rainy_cafe",
    "train_station_platform": "subway_platform", "airport_lounge": "airport_terminal",
    "park_playground": "evening_park", "rooftop_skyline_deck": "sunrise_rooftop",
    "beach_sunset_pier": "ocean_breeze", "coastal_cliff_lighthouse": "ocean_breeze",
    "lakeside_boardwalk": "ocean_breeze", "farm_field_golden_hour": "summer_cicadas",
    "riverside_rice_terraces": "summer_cicadas", "cafe_terrace_paris_style": "rainy_cafe",
    "school_classroom": "quiet_room", "bedroom_midnight": "quiet_room",
}
_AMBIENT_FX = {
    "rain_streaks_with_splashes", "floating_dust_motes", "fog_bank_drift", "fireflies", "steam_wisps",
    "god_rays", "bokeh_orbs", "falling_leaves", "heat_haze_shimmer", "snowfall_flakes", "cherry_petals",
}
_LOOP_FOLEY = {"fan_whirr_loop", "clock_tick_loop", "rain_on_roof_tin", "crowd_market_murmur",
               "ocean_waves_shore", "cicadas_evening", "birds_morning"}
_NAMES = (("Nadia", "Rian"), ("Sekar", "Dimas"), ("Laras", "Bayu"), ("Tari", "Arka"), ("Wulan", "Fajar"),
          ("Mira", "Galih"), ("Sari", "Bima"), ("Indah", "Adit"))
_MOOD_LINE = {
    "s": ("sad", "slumped_tired", "sad", "lean_in_empathy", "warm"),
    "q": ("question", "curious_tilt", "concerned", "paused_breathe", "calm"),
    "c": ("calm", "paused_breathe", "calm", "relaxed_sit", "calm"),
    "t": ("tense", "defensive_recoil", "serious", "comforting_lean", "concerned"),
    "h": ("happy", "celebrate_relief", "happy", "laughing_back", "happy"),
}
_ANGLES = ("eye_level", "intimate_closeup", "wide_establishing")
_FX_XY = ((250, 560), (470, 560), (360, 430))
_RGB = ((1.0, 0.8, 0.38), (0.36, 0.88, 0.96))
_FIELDS = (
    "name", "kind", "domain", "title_id", "title_en", "logline", "hook_line", "metaphor", "insight",
    "recommended_mode", "beats", "cast", "locations", "mood_arc", "set_props", "fx", "ui", "camera",
    "transitions", "ending_style", "foley", "audio_mood", "tags", "desc", "question", "dialogue", "fn",
)


def _pfx(prefix, names):
    return [n if "." in n else prefix + n for n in names]


def _prop(p):
    d = {"name": p[0], "x": p[1], "y": p[2], "scale": p[3]}
    if len(p) > 4:
        d["action"] = p[4]
    return d


def _sc(name, dom, tid, ten, logline, hook, metaphor, insight, mode, beats, cast, locs, moods, props, fx, ui,
        cam, trans, ending, foley, audio, tags, desc, q, dlg, arena=None):
    """Compact constructor; fx/ui/cam/foley names are given without their namespace."""
    c = {"left": cast[0], "right": cast[1]}
    if len(cast) > 2:
        c["arena_cast"] = list(cast)
    d = {
        "name": "scenario." + name, "kind": "scenario", "domain": dom, "title_id": tid, "title_en": ten,
        "logline": logline, "hook_line": hook, "metaphor": metaphor, "insight": insight,
        "recommended_mode": mode, "beats": [{"s": s, "text": t} for s, t in beats], "cast": c,
        "locations": list(locs), "mood_arc": list(moods), "set_props": [_prop(p) for p in props],
        "fx": _pfx("fx.", fx), "ui": _pfx("ui.", ui), "camera": _pfx("cam.", cam), "transitions": list(trans),
        "ending_style": ending, "foley": _pfx("foley.", foley), "audio_mood": audio, "tags": list(tags.split()),
        "desc": desc, "question": {"id": q[0], "en": q[1]},
        "dialogue": [{"sp": "left" if s == "L" else "right", "id": i, "en": e, "mood": m} for s, i, e, m in dlg],
    }
    if arena:
        d["arena"] = arena
    d["fn"] = functools.partial(build_story_skeleton, d["name"])
    return d


def _reg(d):
    LIBRARY[d["name"]] = d


def _norm(name):
    n = str(name)
    return n if n.startswith("scenario.") else "scenario." + n


def get_scenario(name):
    return LIBRARY[_norm(name)]


def list_items():
    return [json.loads(json.dumps({k: v for k, v in d.items() if k != "fn"})) for d in LIBRARY.values()]


def _tokens(text):
    return set(re.findall(r"[a-z0-9]+", str(text).lower()))


def suggest_scenarios(keywords, n=3):
    """Rank scenarios by keyword overlap (tags weigh 3, domain 2, title/logline/desc 1); Indonesian or English."""
    if isinstance(keywords, str):
        keywords = keywords.replace(",", " ").split()
    want = _tokens(" ".join(keywords))
    scored = []
    for d in LIBRARY.values():
        tags, dom = set(d["tags"]), _tokens(d["domain"])
        txt = _tokens(" ".join((d["title_id"], d["title_en"], d["logline"], d["desc"], d["metaphor"])))
        s = 3 * len(want & tags) + 2 * len(want & dom) + len(want & txt)
        if s:
            scored.append((-s, d["name"]))
    scored.sort()
    return [get_scenario(nm) for _, nm in scored[:n]]


def _spread(items, k, m):
    return items[k::m]


def _mood_at(moods, k, m):
    return moods[round(k * (len(moods) - 1) / max(1, m - 1))] if m > 1 else moods[0]


def build_story_skeleton(name, lang="id", duration=46.0):
    """Complete living_world story dict for a scenario (dialogue in `lang`: "id" or "en")."""
    if lang not in LANGS:
        raise ValueError(f"lang must be one of {LANGS}")
    s = get_scenario(name)
    T = round(float(duration), 2)
    slug_base = s["name"].split(".", 1)[1].replace("_", "-")
    pair = _NAMES[zlib.crc32(s["name"].encode()) % len(_NAMES)]
    ids = {"left": pair[0].lower(), "right": pair[1].lower()}
    locs = s["locations"][:3]
    m = len(locs)
    bounds = [0.0] + [round(T * k / m, 2) for k in range(1, m)] + [T]
    ending_t0 = round(T - 6.2, 2)
    scenes = []
    for k, loc in enumerate(locs):
        t0, t1 = bounds[k], bounds[k + 1]
        span = t1 - t0
        sc = {"id": f"s{k + 1}_{loc}", "type": "indoor_conversation" if loc in _INDOOR else "outdoor_conversation",
              "t0": t0, "t1": t1, "mood": _mood_at(s["mood_arc"], k, m),
              "angle": _ANGLES[k % len(_ANGLES)]}
        sc["room" if loc in _INDOOR else "world"] = loc
        if k:
            sc["transition_in"] = {"kind": s["transitions"][(k - 1) % len(s["transitions"])].replace("trans.", ""),
                                   "dur": 0.6}
        sc["set_props"] = _spread(s["set_props"], k, m)
        sc["camera_moves"] = [{"name": c.replace("cam.", ""), "t0": round(t0 + 1.0 + 4.0 * i, 2),
                               "dur": round(min(6.0, span - 1.5), 2)}
                              for i, c in enumerate(_spread(s["camera"], k, m))]
        fxs = _spread(s["fx"], k, m)
        sc["fx_cues"] = []
        for i, f in enumerate(fxs):
            short = f.replace("fx.", "")
            off = span * (i + 0.5) / (len(fxs) + 0.5) if short not in _AMBIENT_FX else 0.3
            x, y = _FX_XY[(i + k) % 3]
            sc["fx_cues"].append({"name": short, "t0": round(t0 + off, 2),
                                  "dur": round(max(1.0, span - off - 0.5) if short in _AMBIENT_FX else 2.2, 2),
                                  "x": x, "y": y})
        uis = _spread(s["ui"], k, m)
        sc["ui_cues"] = [{"name": u.replace("ui.", ""), "t0": round(t0 + span * (i + 1) / (len(uis) + 1.5), 2),
                          "dur": 4.0, "x": 360, "y": 330} for i, u in enumerate(uis)]
        scenes.append(sc)
    cta = {"t_start": round(T - 6.0, 2), "eyebrow": "REFLEKSI" if lang == "id" else "REFLECTION",
           "brand": "@pyxislearn", "headline": s["question"][lang].upper(),
           "options": [["1", "AKU ALAMI INI" if lang == "id" else "THAT'S ME", list(_RGB[0])],
                       ["2", "AKU MULAI UBAH" if lang == "id" else "I'M CHANGING", list(_RGB[1])]]}
    scenes[-1].update({"ending_style": s["ending_style"], "ending_t0": ending_t0, "cta": cta})
    d = s["dialogue"]
    first, last = 2.4, T - 8.6
    step = (last - first) / max(1, len(d) - 1) if len(d) > 1 else 0.0
    lines = []
    for i, ln in enumerate(d):
        mood, post, expr, lpost, lexpr = _MOOD_LINE[ln["mood"]]
        text = ln[lang]
        words = text.split()
        lines.append({"t0": round(first + i * step, 2), "sp": ids[ln["sp"]], "text": text, "mood": mood,
                      "hl": [" ".join(words[-2:])], "placement": "side", "posture": post, "expr": expr,
                      "listener_posture": lpost, "listener_expr": lexpr})
    foley, ncue = [], len(s["foley"])
    for i, f in enumerate(s["foley"]):
        short = f.replace("foley.", "")
        cue = {"name": f, "t0": 0.0 if short in _LOOP_FOLEY else round(3.0 + (T - 14.0) * i / max(1, ncue - 1), 2),
               "gain": 0.5 if short in _LOOP_FOLEY else 0.8}
        if short in _LOOP_FOLEY:
            cue["dur"] = T
        foley.append(cue)
    title = s["title_id"] if lang == "id" else s["title_en"]
    tags = " ".join("#" + t for t in s["tags"][:4])
    desc_head = s["logline"] if lang == "id" else s["title_en"] + ". " + s["desc"]
    story = {
        "version": "17.0.0", "slug": f"{slug_base}-{lang}", "title": title.upper(),
        "subtitle": s["domain"].replace("_", " ").title() + " \u2022 @pyxislearn",
        "cover_eyebrow": "PYXISLEARN  \u2022  " + ("SKENARIO" if lang == "id" else "SCENARIO"),
        "mode": "living_world", "duration": T, "fps": 60, "bpm": 92, "width": 720, "height": 1280,
        "ground_y": GROUND_Y,
        "music_segments": [[0.0, round(T * 0.45, 2), "midnight_lofi"],
                           [round(T * 0.45, 2), round(T * 0.8, 2), "tense_pulse"],
                           [round(T * 0.8, 2), T, "golden_uplift"]],
        "ambience": {"a": _AMB.get(locs[0], "quiet_room"), "b": _AMB.get(locs[-1], "quiet_room"),
                     "cut_s": bounds[1] if m > 1 else round(T * 0.68, 2)},
        "characters": {"left": {"id": ids["left"], "preset": s["cast"]["left"]},
                       "right": {"id": ids["right"], "preset": s["cast"]["right"]}},
        "scenes": scenes, "lines": lines, "foley_cues": foley,
        "ending": {"style": s["ending_style"], "t0": ending_t0}, "cta": cta,
        "upload": {"title": f"{title} #shorts", "category": "Education",
                   "description": f"{desc_head} {s['question'][lang]}",
                   "hashtags": "#shorts #pyxislearn " + tags},
    }
    if s["recommended_mode"] != "living_world":
        story["notes"] = _mode_note(s, lang)
    return story


def _mode_note(s, lang):
    cast = s["cast"].get("arena_cast")
    if s["recommended_mode"] == "vertical_arena":
        who = ", ".join(cast) if cast else "4 karakter"
        if lang == "id":
            return (f"Adaptasi vertical_arena: arena '{s.get('arena')}', 4 karakter ({who}) berlomba; "
                    f"metafora: {s['metaphor']} Skeleton ini hanya versi dialog living_world.")
        return (f"vertical_arena adaptation: arena '{s.get('arena')}', 4 racers ({who}); metaphor: "
                f"{s['metaphor']} This skeleton is only the living_world dialogue variant.")
    if lang == "id":
        return ("Adaptasi parallel_contrast: layar terbagi A vs B dari waktu ke waktu; "
                f"metafora: {s['metaphor']} Skeleton ini hanya versi dialog living_world.")
    return ("parallel_contrast adaptation: split screen A vs B over time; metaphor: "
            f"{s['metaphor']} This skeleton is only the living_world dialogue variant.")


# ------------------------------------------------------------------ money
_reg(_sc(
    "gaji_habis_tanggal_tua", "money", "Gaji Habis Sebelum Akhir Bulan", "Paycheck Gone Before Month End",
    "Tanggal 20, saldo tinggal dua digit dan nasi bungkus mulai terasa mahal. Dua teman menghitung ke mana uang itu sebenarnya pergi.",
    "Tanggal 20, saldoku sudah tinggal segini.",
    "Ember bocor kecil: tiap tetes tampak sepele, tapi ember kosong sebelum bulan habis.",
    "Pengeluaran kecil yang tidak dicatat adalah gaji kedua yang kamu bayarkan ke kebiasaan sendiri.",
    "living_world",
    [(8, "Tanggal 20, cek saldo di ATM, angkanya kecil"), (10, "Menghitung: kopi, ojek, jajan, langganan"),
     (10, "Struk kecil menumpuk jadi angka besar"), (9, "Mulai mencatat satu minggu saja"),
     (9, "Tanggal 20 bulan depan saldonya lebih tebal")],
    ("cast.young_programmer_woman", "cast.student_coder_boy"), ["city_street_crosswalk", "office_modern"],
    ["office_fluorescent", "late_afternoon_slant", "golden_hour"],
    [("street.atm_booth_generic", 120, 965, 0.9), ("food.kopi_sachet_cup", 600, 965, 0.8),
     ("prop.coin_stack", 560, 965, 0.8), ("vehicle.ojek_helmet_hook", 90, 965, 0.7)],
    ["coin_pop_shine", "sweat_drop", "checkmark_success_pop"], ["bank_balance_card", "budget_pie_chart"],
    ["slow_push_in", "handheld_breath"], ["trans.slide_push_left"], "intimate_push_in",
    ["keys_jingle", "coin_drop", "notification_soft_chime", "motorbike_pass_by"],
    "lofi pelan, sedikit tegang lalu hangat", "gaji uang saldo boros keuangan money budget salary expenses finance catat",
    "Dua teman membedah kebocoran uang bulanan dan menemukan kebiasaan kecil yang mengosongkan saldo.",
    ("SIAPA YANG SALDONYA TIPIS TANGGAL 20?", "WHO RUNS LOW BY THE 20TH?"),
    [("L", "Baru tanggal 20, saldoku tinggal segini.", "It's only the 20th and my balance is this low.", "s"),
     ("R", "Coba hitung dulu, kopi sama ojek sebulan berapa?", "Count it first. Coffee and rides for a month?", "q"),
     ("L", "Ya cuma sepuluh ribu, dua puluh ribu.", "Just ten thousand here, twenty thousand there.", "c"),
     ("R", "Kali tiga puluh hari. Itu enam ratus ribu.", "Times thirty days. That's six hundred thousand.", "t"),
     ("L", "Kok bisa sebanyak itu tanpa kerasa?", "How is it that much without me noticing?", "s"),
     ("R", "Makanya catat seminggu aja dulu, jangan langsung sebulan.", "So just track one week first, not a month.", "c"),
     ("L", "Oke. Mulai dari struk hari ini.", "Okay. Starting with today's receipts.", "h")]))

_reg(_sc(
    "jebakan_paylater", "money", "Jebakan Paylater", "The Paylater Trap",
    "Semua terasa ringan karena dicicil, sampai tanggal jatuh tempo berkumpul di satu minggu.",
    "Cuma tiga puluh ribu sehari, katanya.",
    "Tangga yang tiap anak tangganya tampak kecil, tapi totalnya setinggi gedung.",
    "Cicilan kecil tidak membuat barang lebih murah, hanya memindahkan rasa sakitnya ke bulan depan.",
    "living_world",
    [(8, "Notifikasi tagihan masuk, tiga sekaligus"), (10, "Daftar cicilan dibuka satu per satu"),
     (10, "Hitung total: lebih besar dari gaji mingguan"), (9, "Putuskan melunasi yang paling mahal dulu"),
     (9, "Satu cicilan lunas, napas lebih longgar")],
    ("cast.young_entrepreneur", "cast.calm_mentor"), ["cafe_terrace_paris_style", "rooftop_skyline_deck"],
    ["cafe_warm_night", "purple_twilight", "golden_dawn"],
    [("prop.smartphone_handheld", 560, 965, 0.8), ("prop.handbag", 110, 965, 0.8), ("food.boba_milk_tea", 600, 965, 0.8)],
    ["exclamation_pop", "sweat_drop", "checkmark_success_pop"], ["online_shop_cart", "push_notification_banner", "bank_balance_card"],
    ["snap_zoom", "slow_push_in"], ["trans.cross_zoom"], "dutch_settle_resolve",
    ["phone_vibrate", "notification_soft_chime", "coin_drop"],
    "denyut tegang, lalu lega pelan", "paylater cicilan utang kredit belanja debt installment tagihan",
    "Tiga tagihan paylater jatuh tempo bersamaan dan seorang pemuda belajar menyusun ulang prioritas.",
    ("PAYLATER-MU SUDAH BERAPA?", "HOW MANY PAYLATERS DO YOU HAVE?"),
    [("L", "Tiga tagihan jatuh tempo minggu ini. Aku bingung.", "Three bills are due this week. I'm lost.", "s"),
     ("R", "Tulis semuanya. Nama, jumlah, tanggal, bunga.", "Write them all. Name, amount, date, interest.", "c"),
     ("L", "Total semuanya lebih besar dari gajiku.", "The total is bigger than my salary.", "t"),
     ("R", "Dulu tiap cicilan kelihatan kecil, kan?", "Every installment looked small back then, right?", "q"),
     ("L", "Iya. Aku cuma lihat angka per bulan.", "Yes. I only looked at the monthly number.", "s"),
     ("R", "Lunasi yang bunganya paling tinggi dulu.", "Pay off the highest interest first.", "c"),
     ("L", "Satu lunas, napasku lega. Aku mau berhenti dulu.", "One paid off and I can breathe. I'll stop here.", "h")]))

_reg(_sc(
    "menabung_pertama", "money", "Menabung Pertama Kali", "Saving For The First Time",
    "Dua jalur hidup berjalan paralel: yang menyisihkan lima puluh ribu tiap gajian dan yang menunggu 'nanti kalau sisa'.",
    "Dua orang, gaji sama, satu tabungan beda.",
    "Dua celengan: satu terisi pelan tiap minggu, satu tetap kosong menunggu sisa yang tak pernah datang.",
    "Menabung itu urutan, bukan sisa: bayar dirimu sendiri dulu, baru yang lain.",
    "parallel_contrast",
    [(8, "Hari gajian, dua orang menerima angka yang sama"), (10, "A menyisihkan dulu, B belanja dulu"),
     (10, "Bulan ke-3: celengan A mulai terasa berat"), (9, "Bulan ke-6: ada kejutan biaya mendadak"),
     (9, "A tenang, B kembali panik")],
    ("cast.shop_owner_warm", "cast.student_uni_girl"), ["lakeside_boardwalk", "home_kitchen_morning"],
    ["golden_dawn", "warm_afternoon", "golden_hour"],
    [("prop.piggy_bank", 560, 965, 0.9), ("prop.coin_stack", 110, 965, 0.8), ("prop.calendar_page_flip", 360, 700, 0.8)],
    ["coin_pop_shine", "sparkle_twinkles", "level_up_ring"], ["bank_balance_card", "stat_compare_bars"],
    ["pull_back_reveal", "slow_push_in"], ["trans.soft_radial_wipe"], "grand_pull_back",
    ["coin_drop", "birds_morning", "paper_page_turn"],
    "ringan, optimis pelan", "menabung tabungan celengan nabung saving habit gajian dana",
    "Dua orang bergaji sama, hanya urutan menabungnya yang berbeda, dan enam bulan membuat hasilnya terlihat.",
    ("KAMU MENABUNG DULU ATAU BELANJA DULU?", "DO YOU SAVE FIRST OR SPEND FIRST?"),
    [("L", "Gajian! Aku langsung pisahkan lima puluh ribu.", "Payday! I'm setting fifty thousand aside right away.", "h"),
     ("R", "Cuma lima puluh ribu? Nggak kerasa dong.", "Only fifty thousand? That won't even feel like much.", "q"),
     ("L", "Justru itu, nggak kerasa tapi rutin.", "Exactly. Hardly noticeable, but regular.", "c"),
     ("R", "Aku nabung kalau ada sisa aja.", "I'll save whatever is left over.", "c"),
     ("L", "Biasanya sisanya nol, kan?", "And the leftover is usually zero, right?", "q"),
     ("R", "Hm. Bulan lalu memang nol.", "Hm. Last month it really was zero.", "s"),
     ("L", "Mulai dari yang kecil. Bayar dirimu duluan.", "Start small. Pay yourself first.", "h")]))

_reg(_sc(
    "dana_darurat_gali", "money", "Menggali Dana Darurat", "Digging The Emergency Fund",
    "Empat penambang kecil berlomba menggali ke bawah tanah untuk menemukan 'batu kokoh' sebelum hujan lebat datang.",
    "Hujan pasti datang, tinggal kapan.",
    "Menggali sumur sebelum kemarau: yang menggali duluan tidak pernah kehausan.",
    "Dana darurat dibangun saat hidup baik-baik saja, karena saat butuh sudah terlambat memulai.",
    "vertical_arena",
    [(8, "Empat penggali memulai dengan sekop kecil"), (10, "Yang rajin menggali stabil, yang cepat kehabisan tenaga"),
     (10, "Hujan turun: yang dangkal kebanjiran"), (9, "Yang dalam aman di bawah tanah"),
     (9, "Pelajaran: sedikit demi sedikit, rutin")],
    ("cast.farmer_woman", "cast.engineer_site", "cast.farmer_elder", "cast.young_entrepreneur"),
    ["farm_field_golden_hour", "rainy_bus_stop_night"], ["golden_hour", "stormy_grey", "golden_dawn"],
    [("prop.shovel", 100, 965, 0.8), ("prop.piggy_bank", 600, 965, 0.8), ("nature.corn_stalks", 620, 965, 0.9)],
    ["debris_chunks", "rain_streaks_with_splashes", "level_up_ring"], ["big_number_counter"],
    ["crane_down", "follow_lead"], ["trans.slide_push_down"], "horizon_tilt_up",
    ["rain_on_roof_tin", "thunder_far", "coin_drop"],
    "denyut gelap lalu terang", "dana darurat tabungan asuransi gali emergency fund savings rain",
    "Empat penggali berlomba menggali dalam-dalam sebelum badai, metafora membangun dana darurat.",
    ("BERAPA BULAN DANA DARURATMU?", "HOW MANY MONTHS IS YOUR EMERGENCY FUND?"),
    [("L", "Kenapa kamu gali tiap hari padahal cerah?", "Why dig every day when the sky is clear?", "q"),
     ("R", "Karena hujan nggak kasih kabar dulu.", "Because rain never sends a warning first.", "c"),
     ("L", "Tapi capek, hasilnya belum kelihatan.", "But it's tiring and I can't see results yet.", "s"),
     ("R", "Sedikit-sedikit. Tiga bulan jadi tiga lapis tanah.", "A little at a time. Three months become three layers.", "c"),
     ("L", "Waktu sakit bulan lalu aku sempat panik.", "When I got sick last month I panicked.", "s"),
     ("R", "Itulah gunanya. Biar panikmu lebih pendek.", "That's the point. To make the panic shorter.", "c"),
     ("L", "Aku gali lagi sore ini.", "I'll dig some more this afternoon.", "h")],
    arena="underground_dig"))

# ------------------------------------------------------------------ work
_reg(_sc(
    "burnout_kantor", "work", "Burnout Diam-Diam", "Quiet Burnout",
    "Tugas menumpuk, kopi keempat, dan rasa hampa saat membuka laptop. Seorang rekan akhirnya bertanya dengan tulus.",
    "Kamu baik-baik saja? Serius, bukan basa-basi.",
    "Baterai ponsel di dua persen yang terus dipaksa menyala.",
    "Lelah bukan tanda kamu lemah; itu sinyal bahwa ada sesuatu yang harus dikurangi.",
    "living_world",
    [(8, "Layar penuh pekerjaan, jam menunjuk malam"), (10, "Rekan menawarkan teh dan duduk di sebelah"),
     (10, "Pengakuan: aku sudah lama tidak menikmati ini"), (9, "Menyusun satu hal yang bisa dilepas"),
     (9, "Pulang tepat waktu, langit masih ada")],
    ("cast.anxious_planner", "cast.nurse_caring"), ["office_modern", "rooftop_skyline_deck"],
    ["office_fluorescent", "purple_twilight", "pre_dawn_blue"],
    [("prop.laptop_open", 360, 965, 0.8), ("prop.coffee_mug_steam", 120, 965, 0.8), ("prop.desk_lamp", 610, 965, 0.8)],
    ["sigh_breath_puff", "dizzy_stars_orbit", "sparkle_twinkles"], ["battery_low_warning", "todo_checklist_ticking"],
    ["slow_push_in", "heartbeat_pulse_zoom"], ["leaf_gust"], "breathing_stillness",
    ["keyboard_typing", "clock_tick_loop", "pouring_water"],
    "lofi redup lalu napas lega", "burnout lelah kerja kantor capek stress work tired office kelelahan",
    "Seorang karyawan yang kelelahan akhirnya jujur kepada rekannya dan belajar melepas satu beban.",
    ("KAPAN TERAKHIR KAMU BENAR-BENAR ISTIRAHAT?", "WHEN DID YOU LAST REALLY REST?"),
    [("R", "Kamu masih di sini? Sudah jam sembilan.", "You're still here? It's nine o'clock.", "q"),
     ("L", "Tinggal sedikit lagi kok. Selalu begitu.", "Just a little more. It's always like that.", "s"),
     ("R", "Aku tanya sungguhan, kamu baik-baik saja?", "I'm asking for real. Are you okay?", "q"),
     ("L", "Aku lupa kapan terakhir suka kerjaan ini.", "I forgot when I last liked this job.", "s"),
     ("R", "Itu bukan salahmu. Kamu cuma kelelahan.", "That isn't your fault. You're just worn out.", "c"),
     ("L", "Kira-kira apa yang bisa kulepas dulu?", "What can I let go of first?", "q"),
     ("R", "Mulai dari malam ini: pulang tepat waktu.", "Start tonight: go home on time.", "h")]))

_reg(_sc(
    "atasan_micromanage", "work", "Atasan yang Mengawasi Terlalu Dekat", "The Boss Who Hovers",
    "Setiap langkah dipantau, setiap file diperiksa dua kali. Seorang staf belajar bicara terus terang soal ruang gerak.",
    "Kalau semua dicek ulang, buat apa aku dipercaya?",
    "Tali yang ditarik terlalu pendek: burung tetap di sangkar walau pintunya terbuka.",
    "Kepercayaan dibangun dengan hasil kecil yang transparan, bukan dengan pengawasan yang makin ketat.",
    "living_world",
    [(8, "Pesan masuk lagi: sudah sampai mana?"), (10, "Staf menyiapkan laporan harian singkat"),
     (10, "Percakapan jujur tentang cara kerja"), (9, "Atasan setuju mencoba kesepakatan baru"),
     (9, "Pekerjaan jalan, pesan berhenti masuk")],
    ("cast.office_manager_sharp", "cast.student_coder_boy"), ["office_modern", "cafe_terrace_paris_style"],
    ["office_fluorescent", "cafe_warm_night", "bright_noon"],
    [("prop.stopwatch", 110, 965, 0.8), ("prop.open_notebook_pen", 600, 965, 0.8), ("prop.balance_scale", 360, 760, 0.7)],
    ["exclamation_pop", "anger_vein_pop", "checkmark_success_pop"], ["chat_thread", "email_inbox_count", "todo_checklist_ticking"],
    ["handheld_breath", "rack_focus"], ["trans.film_burn_warm"], "cinema_letterbox_push",
    ["phone_vibrate", "keyboard_typing", "notification_soft_chime"],
    "tegang, lalu hangat", "atasan bos micromanage kerja kepercayaan boss trust work manager komunikasi",
    "Seorang staf dan atasan sepakat soal laporan ringkas supaya pengawasan berubah jadi kepercayaan.",
    ("ADA BOS YANG MENGAWASI KAMU TERLALU DEKAT?", "DO YOU HAVE A BOSS WHO HOVERS?"),
    [("R", "Sudah sampai mana laporannya? Kirim sekarang.", "How far is the report? Send it now.", "t"),
     ("L", "Masih setengah, Bu. Baru dua jam yang lalu ditanya.", "Half done. You asked two hours ago.", "s"),
     ("R", "Saya cuma mau pastikan tidak ada yang salah.", "I just want to make sure nothing goes wrong.", "c"),
     ("L", "Bagaimana kalau saya kirim ringkasan jam lima setiap hari?", "What if I send a summary at five every day?", "q"),
     ("R", "Jadi saya tidak perlu tanya tiap jam?", "So I don't have to ask every hour?", "q"),
     ("L", "Betul. Dan kalau ada kendala, saya kabari duluan.", "Yes. And if there's a problem, I tell you first.", "c"),
     ("R", "Baik, kita coba dua minggu.", "Alright, let's try two weeks.", "h")]))

_reg(_sc(
    "wawancara_kerja", "work", "Wawancara Kerja Pertama", "The First Job Interview",
    "Tangan dingin, jawaban hafalan buyar. Pewawancara hanya ingin tahu satu hal: kamu itu siapa?",
    "Sepuluh menit lagi, tanganku sudah dingin.",
    "Pintu kaca yang terlihat menakutkan padahal di baliknya hanya manusia lain.",
    "Wawancara bukan sidang, melainkan dua pihak mengecek kecocokan.",
    "living_world",
    [(8, "Menunggu di lobi, melatih jawaban"), (10, "Pertanyaan pertama: ceritakan tentang dirimu"),
     (10, "Jawaban hafalan buyar, mulai bicara jujur"), (9, "Pewawancara tersenyum, tanya soal kegagalan"),
     (9, "Keluar gedung, napas panjang")],
    ("cast.teen_student_hijab", "cast.office_manager_sharp"), ["office_modern", "city_street_crosswalk"],
    ["office_fluorescent", "bright_noon", "golden_hour"],
    [("prop.handbag", 110, 965, 0.8), ("prop.door_wooden", 610, 965, 0.8), ("prop.letter_envelope", 580, 965, 0.7)],
    ["sweat_drop", "question_marks_bob", "confetti_burst"], ["job_application_status", "countdown_timer"],
    ["slow_push_in", "rack_focus"], ["trans.iris_circle_close_open"], "grand_pull_back",
    ["door_knock", "clock_tick_loop", "footsteps_tile"],
    "gugup lalu lega", "wawancara interview kerja lamaran fresh graduate gugup job nervous cv",
    "Seorang calon karyawan gugup menghadapi wawancara lalu memilih bicara jujur alih-alih menghafal.",
    ("PERNAH GUGUP SEBELUM WAWANCARA?", "EVER NERVOUS BEFORE AN INTERVIEW?"),
    [("L", "Jawaban yang kuhafal tadi hilang semua.", "All the answers I memorized are gone.", "s"),
     ("R", "Tidak apa-apa. Ceritakan saja tentang dirimu.", "That's fine. Just tell me about yourself.", "c"),
     ("L", "Saya lulusan baru, dan jujur, saya gugup.", "I'm a fresh graduate, and honestly, I'm nervous.", "s"),
     ("R", "Terima kasih sudah jujur. Itu jarang sekali.", "Thanks for being honest. That's rare.", "h"),
     ("R", "Pernah gagal di proyek? Apa pelajarannya?", "Ever failed on a project? What did you learn?", "q"),
     ("L", "Pernah. Saya salah hitung tenggat dan belajar membuat jadwal.", "Yes. I misjudged a deadline and learned to plan.", "c"),
     ("R", "Kami kabari minggu depan, ya.", "We'll let you know next week.", "c")]))

_reg(_sc(
    "surat_resign", "work", "Surat Pengunduran Diri", "The Resignation Letter",
    "Draf surat resign sudah seminggu ada di laptop. Takut menyesal sama besarnya dengan takut bertahan.",
    "Surat itu sudah seminggu tidak terkirim.",
    "Pintu kantor setengah terbuka dengan lampu hijau dan merah menyala bergantian.",
    "Keputusan besar lebih tenang kalau punya jaring: tabungan, rencana, dan satu orang yang jujur.",
    "living_world",
    [(8, "Draf surat terbuka tengah malam"), (10, "Teman lama menanyakan alasan sebenarnya"),
     (10, "Daftar untung rugi ditulis ulang bersama"), (9, "Memilih tanggal dan rencana, bukan emosi"),
     (9, "Tombol kirim ditekan pelan")],
    ("cast.young_programmer_woman", "cast.calm_mentor"), ["bedroom_midnight", "train_station_platform"],
    ["cozy_lamp_night", "pre_dawn_blue", "misty_sunrise"],
    [("prop.laptop_open", 360, 965, 0.8), ("prop.letter_envelope", 580, 965, 0.7), ("prop.hourglass_sand", 110, 965, 0.8)],
    ["thought_cloud_puffs", "question_marks_bob", "checkmark_success_pop"], ["email_inbox_count", "calendar_month_highlight"],
    ["slow_push_in", "drift_hold"], ["door_wipe"], "horizon_tilt_up",
    ["keyboard_typing", "message_send_whoosh", "clock_tick_loop"],
    "tenang, ragu lalu mantap", "resign keluar kerja karier pindah quit career decision berhenti",
    "Seorang pekerja menimbang resign bersama seorang mentor dan memilih bergerak dengan rencana.",
    ("KAMU PERNAH MENUNDA KEPUTUSAN BESAR?", "EVER DELAYED A BIG DECISION?"),
    [("L", "Surat resign ini sudah seminggu di laptop.", "This resignation letter has sat on my laptop a week.", "s"),
     ("R", "Kamu takut apa sebenarnya, keluar atau tetap?", "What are you afraid of, leaving or staying?", "q"),
     ("L", "Dua-duanya. Kalau keluar, aku belum punya pekerjaan baru.", "Both. If I leave, I have no new job yet.", "s"),
     ("R", "Tabunganmu cukup berapa bulan?", "How many months does your savings cover?", "q"),
     ("L", "Empat bulan, kalau hemat banget.", "Four months, if I'm very frugal.", "c"),
     ("R", "Berarti kamu punya waktu untuk bikin rencana.", "Then you have time to make a plan.", "c"),
     ("L", "Oke. Tanggalnya kutentukan hari ini, bukan karena marah.", "Okay. I'll pick the date today, not out of anger.", "h")]))

_reg(_sc(
    "kerja_remote_batas", "work", "Kerja dari Rumah Tanpa Batas", "Working From Home, No Boundaries",
    "Kamar jadi kantor, kantor jadi kamar, dan jam kerja menguap. Seorang ibu dan anaknya bernegosiasi soal jam 'tutup laptop'.",
    "Kantornya kamar, jam kerjanya tidak pernah selesai.",
    "Gelas teh yang selalu diisi ulang tanpa pernah sempat diminum.",
    "Batas kerja dari rumah dibuat sendiri: jam mulai, jam selesai, dan satu tanda untuk menutup hari.",
    "living_world",
    [(8, "Rapat daring jam delapan malam"), (10, "Anak menunggu di pintu dengan buku cerita"),
     (10, "Laptop ditutup, teh akhirnya diminum"), (9, "Menentukan satu ritual penutup hari"),
     (9, "Makan malam tanpa layar")],
    ("cast.mom_busy", "cast.kid_curious_girl"), ["bedroom_midnight", "home_kitchen_morning"],
    ["cozy_lamp_night", "warm_afternoon", "cafe_warm_night"],
    [("prop.laptop_open", 110, 965, 0.8), ("prop.tea_cup_saucer", 580, 965, 0.8), ("furniture.ceiling_fan", 360, 300, 0.8),
     ("cast.mom_busy", 600, 965, 0.8, "sit_chat_gesture")],
    ["steam_wisps", "heart_pop", "sparkle_twinkles"], ["video_call_split", "countdown_timer"],
    ["drift_hold", "slow_push_in"], ["trans.ink_bleed_dissolve"], "intimate_push_in",
    ["keyboard_typing", "fan_whirr_loop", "spoon_on_plate_clink"],
    "hangat lembut", "remote wfh kerja rumah ibu keluarga batas work from home boundary work-life",
    "Seorang ibu yang bekerja dari rumah menetapkan jam tutup laptop dan menemukan kembali makan malam bersama.",
    ("KAPAN KAMU MENUTUP LAPTOP HARI INI?", "WHEN DO YOU CLOSE THE LAPTOP TODAY?"),
    [("L", "Ibu masih rapat, tunggu sebentar ya.", "Mom's still in a meeting, wait a moment.", "c"),
     ("R", "Dari tadi sore bilangnya sebentar.", "You've said 'a moment' since this afternoon.", "s"),
     ("L", "Maaf. Rumah ini rasanya kantor terus.", "Sorry. This house feels like one big office.", "s"),
     ("R", "Bisa nggak jam tujuh laptopnya ditutup?", "Can the laptop be closed at seven?", "q"),
     ("L", "Boleh. Tutup laptop jadi tanda hari kerja selesai.", "Okay. Closing it will mean the workday is over.", "c"),
     ("R", "Terus kita makan nasi goreng bareng?", "Then we eat fried rice together?", "h"),
     ("L", "Ayo, Ibu yang masak.", "Come on, I'm cooking.", "h")]))

_reg(_sc(
    "lembur_tanpa_akhir", "work", "Lembur Tanpa Akhir", "Overtime Without End",
    "Kantor sudah sepi, lampu tinggal satu baris, dan target belum juga selesai. Penjaga gedung bertanya soal pulang.",
    "Lampu kantor tinggal satu baris yang menyala.",
    "Treadmill yang kecepatannya naik tiap kali kamu hampir sampai.",
    "Pekerjaan akan selalu ada; yang tidak selalu ada adalah malam bersama orang yang kita sayang.",
    "living_world",
    [(8, "Pukul sepuluh malam, kantor hampir kosong"), (10, "Satpam mengetuk dan menawarkan teh hangat"),
     (10, "Hitungan: berapa malam bulan ini di kantor"), (9, "Memutuskan satu malam untuk pulang"),
     (9, "Pulang naik ojek, kota bercahaya")],
    ("cast.engineer_site", "cast.shop_owner_warm"), ["office_modern", "city_street_crosswalk"],
    ["office_fluorescent", "neon_midnight", "pre_dawn_blue"],
    [("prop.desk_lamp", 110, 965, 0.8), ("prop.alarm_clock", 590, 965, 0.8), ("vehicle.ojek_helmet_hook", 600, 965, 0.7)],
    ["zzz_sleep", "sigh_breath_puff", "dust_puff"], ["countdown_timer", "ride_hailing_eta_card"],
    ["slow_push_in", "pull_back_reveal"], ["trans.zoom_through_blur"], "grand_pull_back",
    ["keyboard_typing", "clock_tick_loop", "motorbike_pass_by"],
    "malam sepi, pelan lalu lega", "lembur overtime kantor malam pulang work late kerja satpam workaholic",
    "Seorang insinyur sadar sudah sebulan lembur dan memilih satu malam untuk pulang lebih awal.",
    ("MALAM INI KAMU PULANG JAM BERAPA?", "WHAT TIME ARE YOU HEADING HOME TONIGHT?"),
    [("R", "Belum pulang, Mas? Sudah jam sepuluh lewat.", "Not going home yet? It's past ten.", "q"),
     ("L", "Targetnya belum beres, Pak.", "The target isn't finished, sir.", "s"),
     ("R", "Tiga minggu ini saya lihat Mas terus di sini.", "For three weeks I've seen you here every night.", "c"),
     ("L", "Eh, benar juga ya. Anak saya sudah lupa wajah saya.", "True. My kid has nearly forgotten my face.", "s"),
     ("R", "Besok targetnya masih ada, kok.", "The target will still be there tomorrow.", "c"),
     ("L", "Terima kasih, Pak. Malam ini saya pulang.", "Thank you. Tonight I'm going home.", "h")]))

# ------------------------------------------------------------------ study
_reg(_sc(
    "ujian_malam_sebelum", "study", "Malam Sebelum Ujian", "The Night Before The Exam",
    "Sistem kebut semalam: catatan tebal, mata berat, dan kepala yang kosong tepat saat dibutuhkan.",
    "Besok ujian dan aku baru buka bab satu.",
    "Menimba air dengan gayung bocor: terus dituang, tidak ada yang tinggal.",
    "Belajar semalam membuat lelah, bukan paham; tidur cukup sering lebih berguna daripada satu bab terakhir.",
    "living_world",
    [(8, "Jam sebelas malam, catatan baru dibuka"), (10, "Teman satu kos membawa teh dan mi instan"),
     (10, "Mulai sadar tidak ada yang masuk ke kepala"), (9, "Pilih tiga topik terpenting dan tidur"),
     (9, "Pagi hari kepala lebih jernih")],
    ("cast.student_uni_girl", "cast.teen_bookish_boy"), ["library_study", "school_classroom"],
    ["cozy_lamp_night", "pre_dawn_blue", "bright_noon"],
    [("prop.stacked_books", 110, 965, 0.8), ("food.instant_noodle_bowl", 590, 965, 0.8), ("prop.desk_lamp", 580, 965, 0.8),
     ("prop.alarm_clock", 120, 965, 0.8)],
    ["dizzy_stars_orbit", "question_marks_bob", "idea_bulb_glow"], ["exam_score_card", "alarm_ringing_screen"],
    ["slow_push_in", "handheld_breath"], ["trans.page_curl_fake"], "intimate_push_in",
    ["paper_page_turn", "clock_tick_loop", "mosquito_buzz"],
    "lofi gugup lalu tenang", "ujian belajar kuliah mahasiswa kebut semalam exam study sks nilai",
    "Dua mahasiswa memilih tidur dan tiga topik inti daripada memaksa membaca semua bab di malam sebelum ujian.",
    ("KAMU TIM KEBUT SEMALAM ATAU TIM CICIL?", "TEAM ALL-NIGHTER OR TEAM SMALL STEPS?"),
    [("L", "Besok ujian dan aku baru buka bab satu.", "Exam tomorrow and I only just opened chapter one.", "s"),
     ("R", "Ini jam berapa? Matamu sudah merah.", "What time is it? Your eyes are red.", "q"),
     ("L", "Setengah dua. Tapi setiap baca, lupa lagi.", "Half past one. But everything I read slips away.", "s"),
     ("R", "Karena otak butuh tidur untuk menyimpan.", "Because the brain needs sleep to store it.", "c"),
     ("L", "Jadi bagaimana, dong?", "So what should I do?", "q"),
     ("R", "Pilih tiga topik terpenting, ulang, lalu tidur.", "Pick the three key topics, review, then sleep.", "c"),
     ("L", "Oke. Alarm jam enam. Doakan ya.", "Okay. Alarm at six. Wish me luck.", "h")]))

_reg(_sc(
    "skripsi_mandek", "study", "Skripsi yang Mandek", "The Stalled Thesis",
    "Halaman satu sudah tiga bulan. Empat mahasiswa memanjat tebing yang sama dengan cara berbeda.",
    "Halaman satu, tiga bulan, masih halaman satu.",
    "Tebing curam: yang mengambil satu pijakan kecil naik lebih jauh daripada yang menunggu momentum.",
    "Skripsi selesai oleh halaman jelek yang ditulis, bukan oleh halaman sempurna yang direncanakan.",
    "vertical_arena",
    [(8, "Empat pemanjat di kaki tebing, satu bingung memilih jalur"), (10, "Yang perfeksionis berhenti di tiap pijakan"),
     (10, "Yang konsisten menulis lima paragraf per hari"), (9, "Dosen pembimbing memberi catatan, bukan vonis"),
     (9, "Puncak terlihat, bukan lagi mimpi")],
    ("cast.student_uni_girl", "cast.teen_bookish_boy", "cast.student_coder_boy", "cast.teen_student_hijab"),
    ["library_study", "mountain_summit_dawn"], ["cozy_lamp_night", "misty_sunrise", "golden_dawn"],
    [("prop.open_notebook_pen", 110, 965, 0.8), ("prop.rope_coil", 590, 965, 0.8), ("prop.laptop_open", 580, 965, 0.8)],
    ["sweat_drop", "spark_shower", "level_up_ring"], ["todo_checklist_ticking", "story_progress_bars"],
    ["vertical_scroll_reveal", "crane_up"], ["trans.slide_push_up"], "horizon_tilt_up",
    ["keyboard_typing", "paper_page_turn", "birds_morning"],
    "fokus lembut, naik pelan", "skripsi tesis mahasiswa prokrastinasi thesis dosen bimbingan writing procrastination",
    "Empat mahasiswa memanjat tebing skripsi; yang menulis draf jelek lebih dulu sampai di atas.",
    ("BERAPA HALAMAN SKRIPSIMU HARI INI?", "HOW MANY THESIS PAGES TODAY?"),
    [("L", "Aku belum nulis karena belum siap.", "I haven't written because I'm not ready.", "s"),
     ("R", "Kapan kira-kira siapnya?", "When do you think you'll be ready?", "q"),
     ("L", "Entahlah. Aku mau kalimatnya sempurna dulu.", "I don't know. I want the sentences perfect first.", "s"),
     ("R", "Tulis jelek dulu. Nanti kita rapikan.", "Write badly first. We'll polish it later.", "c"),
     ("L", "Jelek begitu? Dosenku pasti kaget.", "Badly? My supervisor will be shocked.", "t"),
     ("R", "Dosenmu lebih suka draf jelek daripada halaman kosong.", "Your supervisor prefers a bad draft to an empty page.", "h"),
     ("L", "Baik. Lima paragraf hari ini.", "Okay. Five paragraphs today.", "h")],
    arena="cliff_climb"))

_reg(_sc(
    "prokrastinasi_deadline", "study", "Dua Cara Menghadapi Deadline", "Two Ways To Face A Deadline",
    "Satu orang menyicil, satu menunda. Layar terbelah memperlihatkan pekan terakhir mereka.",
    "Deadline sama, dua cara, dua malam.",
    "Dua jalan menuju stasiun: satu santai berangkat awal, satu berlari di menit terakhir.",
    "Menunda bukan soal malas; sering itu cara menghindari rasa tidak nyaman memulai.",
    "parallel_contrast",
    [(8, "Hari ke-7 sebelum deadline: dua orang menatap tugas"), (10, "A menulis satu paragraf, B scroll video"),
     (10, "Hari ke-3: A tenang, B mulai panik"), (9, "Hari-H: A merapikan, B begadang"),
     (9, "Keduanya mengumpulkan, wajah mereka berbeda")],
    ("cast.student_uni_girl", "cast.teen_gamer"), ["library_study", "bedroom_midnight"],
    ["crisp_morning", "cozy_lamp_night", "pre_dawn_blue"],
    [("prop.calendar_page_flip", 360, 700, 0.8), ("prop.smartphone_handheld", 590, 965, 0.8), ("prop.hourglass_sand", 110, 965, 0.8)],
    ["sweat_drop", "dizzy_stars_orbit", "checkmark_success_pop"], ["calendar_month_highlight", "countdown_timer", "screen_time_report_bars"],
    ["drift_hold", "heartbeat_pulse_zoom"], ["trans.glitch_rgb_split"], "dutch_settle_resolve",
    ["keyboard_typing", "clock_tick_loop", "phone_vibrate"],
    "ritme naik pelan, lalu tegang", "prokrastinasi deadline tugas menunda procrastination parallel contrast mahasiswa",
    "Dua orang dengan deadline sama berjalan di dua lajur: yang mencicil tenang, yang menunda berlari.",
    ("KAMU TIPE MENCICIL ATAU MENUNDA?", "ARE YOU A STARTER OR A PUTTER-OFFER?"),
    [("L", "Deadline minggu depan. Aku mulai hari ini.", "The deadline is next week. I'm starting today.", "c"),
     ("R", "Santai, masih tujuh hari. Nonton satu episode dulu.", "Relax, seven days left. One episode first.", "c"),
     ("L", "Aku tulis satu paragraf saja hari ini.", "I'll write just one paragraph today.", "c"),
     ("R", "Eh, kok sudah tinggal tiga hari?", "Wait, only three days left already?", "t"),
     ("L", "Hari ini aku rapikan bagian akhir.", "Today I'll tidy the ending.", "c"),
     ("R", "Aku belum tidur dari kemarin.", "I haven't slept since yesterday.", "s"),
     ("L", "Mulailah dari yang paling kecil. Lima menit saja.", "Start with the smallest bit. Just five minutes.", "h")]))

_reg(_sc(
    "pindah_jurusan", "study", "Pindah Jurusan di Semester Empat", "Changing Majors In Semester Four",
    "Nilai bagus di jurusan yang tidak membuatnya hidup. Seorang mahasiswa bicara dengan dosen wali tentang pindah.",
    "Nilaiku bagus, tapi aku nggak merasa hidup.",
    "Sepatu yang pas ukurannya tapi bukan untuk jalan yang ingin kamu tempuh.",
    "Menyesuaikan arah di tengah jalan bukan membuang waktu; itu menghemat sisa perjalanan.",
    "living_world",
    [(8, "Ruang dosen wali, tangan menggenggam kartu hasil studi"), (10, "Pengakuan: aku tidak menikmati jurusan ini"),
     (10, "Dosen menceritakan jalannya sendiri yang berliku"), (9, "Daftar langkah dan konsekuensi disusun"),
     (9, "Keluar ruangan dengan peta baru")],
    ("cast.teen_bookish_boy", "cast.teacher_warm"), ["school_classroom", "park_playground"],
    ["bright_noon", "late_afternoon_slant", "golden_hour"],
    [("prop.stacked_books", 110, 965, 0.8), ("prop.signpost_arrows", 590, 965, 0.9), ("prop.backpack", 130, 965, 0.8)],
    ["question_marks_bob", "idea_bulb_glow", "sparkle_twinkles"], ["exam_score_card", "lower_third_name_role"],
    ["slow_push_in", "pan_reveal"], ["trans.paper_tear_reveal"], "horizon_tilt_up",
    ["door_knock", "paper_page_turn", "birds_morning"],
    "tenang, mulai terbuka", "pindah jurusan kuliah salah jurusan mahasiswa dosen wali change major university career",
    "Seorang mahasiswa jujur kepada dosen wali tentang salah jurusan dan menyusun langkah pindah.",
    ("PERNAH SALAH JALAN TAPI TAKUT BERBALIK?", "EVER ON THE WRONG PATH BUT AFRAID TO TURN?"),
    [("L", "Bu, nilai saya bagus, tapi saya nggak betah.", "Ma'am, my grades are good, but I'm miserable.", "s"),
     ("R", "Sejak kapan kamu merasa begitu?", "Since when have you felt that way?", "q"),
     ("L", "Sejak semester satu. Saya takut dibilang plin-plan.", "Since semester one. I'm afraid of looking fickle.", "s"),
     ("R", "Ibu juga pernah pindah jurusan, waktu seumuran kamu.", "I changed majors too, at your age.", "h"),
     ("L", "Terus Ibu menyesal?", "And do you regret it?", "q"),
     ("R", "Tidak. Yang kusesali adalah menunda setahun.", "No. What I regret is delaying a year.", "c"),
     ("L", "Baik, Bu. Mohon bantu saya susun langkahnya.", "Okay. Please help me plan the steps.", "h")]))


# ------------------------------------------------------------------ family
_reg(_sc(
    "orang_tua_dan_anak_remaja", "family", "Ibu dan Anak yang Jarang Bicara", "A Parent And Teen Who Barely Talk",
    "Di meja makan, ponsel lebih ramai daripada obrolan. Satu pertanyaan sederhana akhirnya membuka percakapan.",
    "Di meja makan yang sama, kami sudah lama diam.",
    "Dua radio yang berbeda gelombang di ruangan yang sama.",
    "Orang tua dan anak sering sama-sama ingin dekat tapi menunggu pihak lain memulai.",
    "living_world",
    [(8, "Makan malam dengan ponsel di tangan masing-masing"), (10, "Ibu bertanya satu hal yang bukan nilai"),
     (10, "Anak menjawab lebih panjang dari biasanya"), (9, "Ibu bercerita tentang masa mudanya"),
     (9, "Ponsel terbalik di meja, tawa pelan")],
    ("cast.mom_busy", "cast.teen_gamer"), ["home_kitchen_morning", "park_playground"],
    ["warm_afternoon", "cozy_lamp_night", "golden_hour"],
    [("furniture.dining_table_set", 360, 965, 0.9), ("food.nasi_goreng_plate_with_egg", 330, 800, 0.6),
     ("prop.smartphone_handheld", 590, 965, 0.8), ("furniture.rice_cooker", 110, 965, 0.8)],
    ["heart_pop", "blush_glow", "sparkle_twinkles"], ["chat_thread", "voice_note_bubble"],
    ["drift_hold", "slow_push_in"], ["trans.soft_radial_wipe"], "intimate_push_in",
    ["spoon_on_plate_clink", "phone_vibrate", "fan_whirr_loop"],
    "hangat pelan", "orang tua anak remaja keluarga komunikasi parent teen family dinner ibu ngobrol",
    "Seorang ibu dan anak remajanya memulai obrolan sungguhan setelah ponsel diletakkan terbalik di meja.",
    ("KAPAN TERAKHIR KAMU NGOBROL SUNGGUHAN DI MEJA MAKAN?", "WHEN DID YOU LAST REALLY TALK AT THE TABLE?"),
    [("R", "Hari ini di sekolah ada yang lucu nggak?", "Was there anything funny at school today?", "q"),
     ("L", "Biasa aja, Bu.", "Nothing special, Mom.", "c"),
     ("R", "Ibu dulu pernah dimarahi guru gara-gara ketawa terus.", "I once got scolded for laughing too much in class.", "h"),
     ("L", "Serius? Ibu kan kelihatan kalem.", "Really? You seem so calm.", "q"),
     ("R", "Kalem itu hasil umur, bukan bawaan.", "Calm comes with age, not from birth.", "h"),
     ("L", "Bu, sebenarnya aku lagi bingung soal pilihan jurusan.", "Mom, I'm actually confused about my major choice.", "s"),
     ("R", "Ceritakan pelan-pelan. Ibu dengar.", "Tell me slowly. I'm listening.", "c")]))

_reg(_sc(
    "generasi_sandwich", "family", "Generasi Sandwich", "The Sandwich Generation",
    "Gaji menopang cicilan, biaya sekolah anak, dan obat orang tua. Satu percakapan dengan adik membuat bebannya terbagi.",
    "Gajiku sudah dipotong dari tiga arah.",
    "Roti lapis: terhimpit dari atas dan bawah, isinya tetap harus utuh.",
    "Menjadi anak berbakti bukan berarti memikul sendiri semuanya; keterbukaan soal angka adalah bentuk sayang juga.",
    "living_world",
    [(8, "Meja kerja penuh amplop: obat, sekolah, cicilan"), (10, "Adik datang dan melihat tumpukan itu"),
     (10, "Membuka catatan keuangan bersama"), (9, "Pembagian peran yang adil dibicarakan"),
     (9, "Ibu tersenyum tanpa tahu apa-apa, lega")],
    ("cast.office_manager_sharp", "cast.teen_student_hijab"), ["home_kitchen_morning", "hospital_corridor"],
    ["warm_afternoon", "overcast_mist", "golden_hour"],
    [("prop.letter_envelope", 110, 965, 0.7), ("prop.balance_scale", 590, 965, 0.8), ("prop.coin_stack", 580, 965, 0.8)],
    ["sigh_breath_puff", "thought_cloud_puffs", "heart_pop"], ["salary_slip_simple", "budget_pie_chart"],
    ["slow_push_in", "pull_back_reveal"], ["trans.slide_push_right"], "grand_pull_back",
    ["paper_page_turn", "coin_drop", "pouring_water"],
    "haru tenang", "sandwich generation orang tua adik keluarga beban biaya family burden elderly parents finance",
    "Seorang kakak yang menanggung semuanya akhirnya membuka catatan keuangan dan membagi peran dengan adik.",
    ("SIAPA YANG MENANGGUNG KELUARGAMU?", "WHO CARRIES YOUR FAMILY?"),
    [("R", "Kak, itu amplop apa saja di meja?", "Sis, what are all those envelopes on the desk?", "q"),
     ("L", "Obat Ibu, uang sekolahmu, cicilan rumah.", "Mom's medicine, your school fees, the house installment.", "s"),
     ("R", "Kenapa Kakak nggak pernah cerita?", "Why didn't you ever tell me?", "s"),
     ("L", "Kamu masih kuliah. Kakak nggak mau kamu ikut pusing.", "You're still studying. I didn't want you worried.", "c"),
     ("R", "Aku bisa ngajar les, lumayan sebulan dua ratus ribu.", "I can tutor, about two hundred thousand a month.", "h"),
     ("L", "Kalau begitu kita catat bareng-bareng.", "Then let's write it all down together.", "c"),
     ("R", "Iya. Kakak nggak sendirian lagi.", "Yes. You're not alone anymore.", "h")]))

_reg(_sc(
    "mudik_lebaran", "family", "Mudik", "Going Home For Lebaran",
    "Ratusan kilometer, macet panjang, dan oleh-oleh di bagasi. Yang dirindukan bukan makanannya, tapi dapur ibu.",
    "Dua belas jam macet, dan aku nggak peduli.",
    "Benang panjang yang tiap tahun ditarik pelan dari kota ke kampung.",
    "Pulang bukan soal jarak, melainkan soal siapa yang menunggu kita di ujung perjalanan.",
    "living_world",
    [(8, "Stasiun penuh, tas besar di tangan"), (10, "Di kereta, ponsel menampilkan foto kampung"),
     (10, "Tiba, ibu berdiri di depan gerbang"), (9, "Dapur ramai, ketupat dan opor"),
     (9, "Duduk bersama, lampu kampung hangat")],
    ("cast.young_entrepreneur", "cast.elder_grandma_hijab"), ["train_station_platform", "riverside_rice_terraces"],
    ["golden_dawn", "golden_hour", "starlit_clarity"],
    [("food.ketupat_pair", 110, 965, 0.8), ("prop.backpack", 590, 965, 0.9), ("street.gate_kampung_arch", 590, 965, 0.8),
     ("nature.banana_tree", 110, 965, 0.9)],
    ["heart_pop", "sparkle_twinkles", "fireflies"], ["map_pin_drop", "video_call_split"],
    ["follow_lead", "slow_push_in"], ["trans.liquid_wave_wipe"], "grand_pull_back",
    ["footsteps_tile", "angkot_horn_short", "birds_morning", "spoon_on_plate_clink"],
    "hangat, rindu lalu lega", "mudik lebaran pulang kampung keluarga ketupat ibu home travel eid family tradisi",
    "Seorang perantau mudik dan menyadari yang paling dirindukan adalah dapur ibunya.",
    ("KAMU MUDIK KE MANA TAHUN INI?", "WHERE ARE YOU GOING HOME THIS YEAR?"),
    [("L", "Nek, aku pulang. Maaf baru bisa tahun ini.", "Grandma, I'm home. Sorry it took until this year.", "h"),
     ("R", "Ya Allah, kurusan kamu. Makan dulu, sini.", "My goodness, you got thin. Come eat first.", "c"),
     ("L", "Aku kangen opor buatan Nenek.", "I missed your opor so much.", "h"),
     ("R", "Di kota makannya apa?", "What do you eat in the city?", "q"),
     ("L", "Mi instan sama nasi bungkus, kebanyakan.", "Mostly instant noodles and takeaway rice.", "s"),
     ("R", "Pantas. Sini, yang banyak.", "No wonder. Here, take plenty.", "h"),
     ("L", "Nek, terima kasih sudah selalu menunggu.", "Grandma, thank you for always waiting.", "h")]))

_reg(_sc(
    "kehilangan_orang_tua", "family", "Setelah Ayah Pergi", "After Dad Is Gone",
    "Kursi kosong di meja makan dan sandal yang masih di depan pintu. Kakak dan adik belajar menjaga ingatan.",
    "Sandal Ayah masih di depan pintu.",
    "Lampu teras yang tetap dinyalakan untuk seseorang yang tidak pulang.",
    "Kehilangan tidak selesai dengan cepat; cara menghormatinya adalah meneruskan kebiasaan baik yang ia ajarkan.",
    "living_world",
    [(8, "Rumah sepi, sandal masih di tempatnya"), (10, "Adik menemukan buku catatan lama Ayah"),
     (10, "Membaca resep teh buatan Ayah bersama"), (9, "Membuatnya, rasa hampir sama"),
     (9, "Duduk di teras, saling memeluk")],
    ("cast.office_manager_sharp", "cast.kid_shy_bookworm"), ["home_kitchen_morning", "mosque_courtyard_dusk"],
    ["overcast_mist", "cozy_lamp_night", "purple_twilight"],
    [("prop.photo_frame", 110, 965, 0.8), ("prop.candle_flame", 590, 965, 0.8), ("prop.tea_cup_saucer", 580, 965, 0.8),
     ("prop.sneakers_pair", 360, 965, 0.6)],
    ["tear_drop_trail", "floating_dust_motes", "fireflies"], ["quote_card_glass"],
    ["drift_hold", "slow_push_in"], ["trans.match_dissolve_luma"], "breathing_stillness",
    ["clock_tick_loop", "pouring_water", "cicadas_evening"],
    "piano tipis, hening dan hangat", "kehilangan duka ayah ibu orang tua grief loss parent kenangan berduka",
    "Dua bersaudara menjaga kenangan Ayah lewat resep teh sederhana di buku catatannya.",
    ("KEBIASAAN BAIK APA YANG KAMU WARISI?", "WHICH GOOD HABIT DID YOU INHERIT?"),
    [("R", "Kak, ini tulisan Ayah. Resep teh jahe.", "Sis, this is Dad's handwriting. A ginger tea recipe.", "s"),
     ("L", "Ya ampun. Kakak kira sudah hilang semua.", "Oh no. I thought everything was gone.", "s"),
     ("R", "Kita buat sekarang, mau?", "Shall we make it now?", "q"),
     ("L", "Boleh. Jahenya digeprek, ya, begitu katanya.", "Okay. Crush the ginger, that's what he said.", "c"),
     ("R", "Rasanya hampir sama, tapi kurang manis.", "It tastes almost the same, but less sweet.", "c"),
     ("L", "Ayah selalu kasih gula lebih. Diam-diam.", "Dad always added extra sugar. Secretly.", "h"),
     ("R", "Besok kita buat lagi, ya.", "We'll make it again tomorrow.", "h")]))

_reg(_sc(
    "adik_kakak_bandingan", "family", "Adik dan Kakak yang Selalu Dibandingkan", "Siblings Always Compared",
    "Dua saudara tumbuh di bawah kalimat 'lihat kakakmu'. Mereka akhirnya membicarakan apa yang tidak enak dikatakan.",
    "Lihat kakakmu, katanya. Lihat adikmu, katanya.",
    "Dua pohon di satu pot yang saling menutupi cahaya.",
    "Perbandingan melukai dua pihak sekaligus; yang sebenarnya ingin kita dengar adalah 'kamu cukup'.",
    "living_world",
    [(8, "Kamar sempit, dua orang saling membelakangi"), (10, "Kakak: aku capek jadi contoh"),
     (10, "Adik: aku capek dianggap gagal"), (9, "Mereka tertawa tentang ibu yang sama-sama dicintai"),
     (9, "Berbagi mi instan di lantai")],
    ("cast.student_uni_girl", "cast.kid_sporty_boy"), ["bedroom_midnight", "park_playground"],
    ["cozy_lamp_night", "late_afternoon_slant", "golden_hour"],
    [("furniture.bunk_bed", 110, 965, 0.8), ("food.instant_noodle_bowl", 580, 965, 0.8), ("prop.trophy_cup", 590, 965, 0.7)],
    ["anger_vein_pop", "heart_pop", "sparkle_twinkles"], ["chat_thread"],
    ["rack_focus", "slow_push_in"], ["trans.split_doors_open"], "intimate_push_in",
    ["fan_whirr_loop", "spoon_on_plate_clink", "door_open_creak"],
    "pelan, jujur", "adik kakak saudara dibandingkan keluarga siblings comparison family jealousy persaingan",
    "Dua saudara yang selalu dibandingkan akhirnya bicara jujur dan berbagi semangkuk mi.",
    ("PERNAH DIBANDINGKAN DENGAN SAUDARAMU?", "EVER COMPARED TO YOUR SIBLING?"),
    [("L", "Aku capek jadi contoh buat kamu.", "I'm tired of being your example.", "s"),
     ("R", "Aku capek dianggap nggak sepintar Kakak.", "I'm tired of being seen as less smart than you.", "t"),
     ("L", "Kakak juga takut lho, nggak boleh salah.", "I'm scared too, you know. I can't mess up.", "s"),
     ("R", "Aku nggak pernah tahu itu.", "I never knew that.", "c"),
     ("L", "Kamu jago main bola. Aku nggak bisa itu.", "You're great at football. I can't do that.", "c"),
     ("R", "Tapi Kakak selalu ajarin aku PR.", "But you always help me with my homework.", "h"),
     ("L", "Ayo makan mi dulu, jangan ribut lagi.", "Let's eat noodles first, no more fighting.", "h")]))

# ------------------------------------------------------------------ relationships & friends
_reg(_sc(
    "ldr_beda_kota", "relationship", "LDR Beda Kota", "Long Distance, Different Cities",
    "Video call terpotong sinyal, dua zona waktu, dan rindu yang dibungkus emoji. Mereka mencari ritme yang cukup.",
    "Sinyalnya putus tepat di bagian paling penting.",
    "Dua lampu di dua menara yang berkedip bergantian supaya tetap tahu masing-masing masih ada.",
    "Jarak menguji bukan seberapa sayang, melainkan seberapa jujur kita soal apa yang kita butuhkan.",
    "living_world",
    [(8, "Layar ponsel membeku di tengah kalimat"), (10, "Panggilan ulang, suara pecah"),
     (10, "Mengakui capek menunggu kabar"), (9, "Menyepakati jadwal call dan hari bertemu"),
     (9, "Layar menyala lagi, senyum utuh")],
    ("cast.young_programmer_woman", "cast.student_coder_boy"), ["bedroom_midnight", "airport_lounge"],
    ["cozy_lamp_night", "moonlit_silver", "golden_dawn"],
    [("prop.smartphone_handheld", 360, 965, 0.8), ("prop.calendar_page_flip", 110, 700, 0.7), ("prop.photo_frame", 590, 965, 0.8)],
    ["heart_pop", "blush_glow", "sparkle_twinkles"], ["video_call_split", "signal_wifi_bars", "missed_call_card"],
    ["slow_push_in", "drift_hold"], ["trans.heart_shape_wipe"], "intimate_push_in",
    ["phone_vibrate", "notification_soft_chime", "clock_tick_loop"],
    "romantis lirih", "ldr jarak jauh pacar rindu video call relationship long distance love komunikasi",
    "Pasangan LDR yang sama-sama lelah menunggu kabar menyepakati ritme call dan jadwal bertemu.",
    ("LDR KAMU PERNAH SECAPEK INI?", "HAS YOUR LONG DISTANCE EVER FELT THIS TIRING?"),
    [("L", "Halo? Kamu denger aku? Sinyalnya putus-putus.", "Hello? Can you hear me? The signal keeps cutting.", "t"),
     ("R", "Baru kedengeran sekarang. Maaf, tadi di lift.", "Only now. Sorry, I was in the elevator.", "c"),
     ("L", "Aku capek nunggu kabar seharian.", "I'm tired of waiting all day for news.", "s"),
     ("R", "Aku juga capek, tapi takut ganggu kerjaanmu.", "I'm tired too, but afraid of disturbing your work.", "s"),
     ("L", "Kita jadwalin aja, ya. Jam sembilan tiap malam.", "Let's schedule it. Nine every night.", "c"),
     ("R", "Dan bulan depan aku ke sana, sudah beli tiket.", "And next month I'm coming. I bought the ticket.", "h"),
     ("L", "Serius? Aku jemput di stasiun.", "Seriously? I'll pick you up at the station.", "h")]))

_reg(_sc(
    "teman_menjauh", "relationship", "Teman yang Perlahan Menjauh", "A Friend Drifting Away",
    "Dulu setiap hari bareng, sekarang cuma saling like. Seseorang mengirim pesan pertama setelah berbulan-bulan.",
    "Terakhir kali kita ngobrol itu kapan, ya?",
    "Dua perahu yang tali pengikatnya pelan-pelan mengendur di dermaga.",
    "Persahabatan jarang putus karena konflik; lebih sering karena tidak ada yang mengirim pesan pertama.",
    "living_world",
    [(8, "Foto lama muncul di galeri"), (10, "Mengetik dan menghapus pesan berkali-kali"),
     (10, "Bertemu di warung bakso yang dulu"), (9, "Saling mengaku sama-sama sungkan"),
     (9, "Rencana makan bareng bulan depan")],
    ("cast.teen_student_hijab", "cast.teen_skater_girl"), ["cafe_terrace_paris_style", "night_market_stalls"],
    ["cafe_warm_night", "golden_hour", "warm_afternoon"],
    [("food.bakso_bowl", 110, 965, 0.8), ("food.es_teh_glass", 590, 965, 0.8), ("prop.photo_frame", 580, 965, 0.8)],
    ["thought_cloud_puffs", "heart_pop", "bokeh_orbs"], ["chat_thread", "typing_indicator"],
    ["slow_push_in", "rack_focus"], ["trans.ink_bleed_dissolve"], "intimate_push_in",
    ["keyboard_typing", "message_send_whoosh", "crowd_market_murmur"],
    "nostalgia hangat", "teman sahabat menjauh persahabatan friendship drift lonely chat reuni",
    "Dua sahabat lama bertemu lagi setelah berbulan-bulan saling menunggu pesan pertama.",
    ("SIAPA YANG INGIN KAMU SAPA DULUAN?", "WHO DO YOU WANT TO MESSAGE FIRST?"),
    [("L", "Hai. Masih ingat aku?", "Hey. Do you still remember me?", "q"),
     ("R", "Gila, aku baru mau ngetik pesan yang sama.", "Wow, I was just about to type the same message.", "h"),
     ("L", "Aku sungkan. Takut kamu sudah sibuk sama yang lain.", "I felt awkward. Afraid you were busy with others.", "s"),
     ("R", "Aku mikir kamu yang udah nggak peduli.", "I thought you were the one who stopped caring.", "s"),
     ("L", "Ternyata kita cuma sama-sama nunggu.", "Turns out we were both just waiting.", "c"),
     ("R", "Bakso kita yang dulu masih buka, lho.", "Our old bakso place is still open, you know.", "h"),
     ("L", "Sabtu ini? Aku yang traktir.", "This Saturday? My treat.", "h")]))

_reg(_sc(
    "ghosting_chat", "relationship", "Dighosting", "Ghosted",
    "Centang dua abu-abu, tidak dibalas tiga hari. Layar terbelah antara menunggu dan melepaskan.",
    "Centang dua, dibaca, lalu sunyi tiga hari.",
    "Surat yang dikirim ke alamat yang sudah kosong.",
    "Diamnya seseorang adalah jawaban; kamu berhak berhenti menunggu tanpa harus mengerti alasannya.",
    "parallel_contrast",
    [(8, "Pesan terakhir terkirim dengan centang dua"), (10, "A mengecek ponsel tiap lima menit"),
     (10, "B menutup aplikasi dan keluar jalan sore"), (9, "Hari ketiga: A masih menunggu"),
     (9, "B melepas, napasnya lebih ringan")],
    ("cast.young_entrepreneur", "cast.teen_skater_girl"), ["bedroom_midnight", "lakeside_boardwalk"],
    ["moonlit_silver", "late_afternoon_slant", "golden_hour"],
    [("prop.smartphone_handheld", 110, 965, 0.8), ("prop.letter_envelope", 590, 965, 0.7), ("street.bench_park", 590, 965, 0.8)],
    ["tear_drop_trail", "thought_cloud_puffs", "sparkle_twinkles"], ["chat_thread", "typing_indicator", "missed_call_card"],
    ["drift_hold", "slow_push_in"], ["trans.split_doors_open"], "horizon_tilt_up",
    ["phone_vibrate", "notification_soft_chime", "birds_morning"],
    "sendu lalu lapang", "ghosting chat pacar dibaca tidak dibalas relationship ghosted ditinggal move on melepas",
    "Dua cara menghadapi diamnya seseorang: menunggu terus atau melepas dan berjalan sore.",
    ("KAMU PERNAH DIGHOSTING? APA YANG KAMU LAKUKAN?", "EVER BEEN GHOSTED? WHAT DID YOU DO?"),
    [("L", "Dia sudah baca, tapi nggak balas dua hari.", "He read it but hasn't replied for two days.", "s"),
     ("R", "Terus kamu cek terus tiap jam?", "And you keep checking every hour?", "q"),
     ("L", "Iya. Mungkin dia lagi sibuk, kan?", "Yes. Maybe he's just busy, right?", "s"),
     ("R", "Sibuk dua hari tanpa satu kata?", "Busy for two days without one word?", "q"),
     ("L", "Aku tahu. Aku cuma belum siap tahu.", "I know. I'm just not ready to know.", "s"),
     ("R", "Matikan notifikasinya, kita jalan sore dulu.", "Mute the notifications, let's take an evening walk.", "c"),
     ("L", "Oke. Aku butuh udara.", "Okay. I need some air.", "h")]))

_reg(_sc(
    "minta_maaf_duluan", "relationship", "Minta Maaf Duluan", "Apologizing First",
    "Dua orang yang sama-sama merasa benar. Salah satunya memutuskan harga dirinya tidak lebih mahal dari pertemanan.",
    "Siapa yang harus minta maaf duluan?",
    "Dua orang menarik tali dari ujung berbeda sampai simpulnya terlalu kencang untuk dibuka.",
    "Minta maaf duluan bukan berarti kalah; itu berarti hubungannya lebih penting daripada skornya.",
    "living_world",
    [(8, "Dua orang duduk berjauhan di warung"), (10, "Salah satu mengetuk meja, bicara pelan"),
     (10, "Mengakui bagian salahnya tanpa pembelaan"), (9, "Pihak lain ikut mengaku"),
     (9, "Es teh dua gelas, bersulang kecil")],
    ("cast.teen_gamer", "cast.teen_bookish_boy"), ["cafe_terrace_paris_style", "park_playground"],
    ["late_afternoon_slant", "golden_hour", "warm_afternoon"],
    [("food.es_teh_glass", 110, 965, 0.8), ("street.warung_kiosk_front", 590, 965, 0.8), ("street.bench_park", 590, 965, 0.8)],
    ["sigh_breath_puff", "heart_pop", "sparkle_twinkles"], ["chat_thread"],
    ["slow_push_in", "rack_focus"], ["trans.cross_zoom"], "dutch_settle_resolve",
    ["spoon_on_plate_clink", "pouring_water", "motorbike_pass_by"],
    "canggung lalu hangat", "minta maaf maaf teman bertengkar apologize sorry friend conflict damai gengsi",
    "Dua teman yang berselisih memilih menaruh gengsi dan memesan es teh bersama.",
    ("SIAPA YANG PERLU KAMU MINTAI MAAF?", "WHO DO YOU OWE AN APOLOGY?"),
    [("L", "Aku mau ngomong dulu. Boleh?", "I want to say something first. Okay?", "q"),
     ("R", "Silakan. Aku dengar.", "Go ahead. I'm listening.", "c"),
     ("L", "Waktu itu aku bilang kasar. Maaf banget.", "I spoke harshly back then. I'm really sorry.", "s"),
     ("R", "Aku juga. Aku nggak mau denger penjelasanmu.", "Me too. I didn't want to hear your explanation.", "s"),
     ("L", "Jadi kita impas?", "So we're even?", "q"),
     ("R", "Bukan impas, tapi sudah selesai.", "Not even, just done.", "h"),
     ("L", "Es teh dua. Aku yang bayar.", "Two iced teas. I'm paying.", "h")]))

_reg(_sc(
    "menolak_dengan_sopan", "relationship", "Belajar Berkata Tidak", "Learning To Say No",
    "Selalu bilang iya, selalu kelelahan. Seorang teman belajar menolak tanpa merasa bersalah.",
    "Aku bilang iya, padahal ingin menangis.",
    "Pintu yang tidak pernah punya engsel untuk ditutup.",
    "Menolak dengan baik melindungi hubungan yang penting dan waktu yang terbatas.",
    "living_world",
    [(8, "Pesan masuk: bisa gantiin shift besok?"), (10, "Menatap layar, jari ragu"),
     (10, "Teman mengajari kalimat penolakan sopan"), (9, "Mengirim jawaban yang jujur"),
     (9, "Balasan: nggak apa-apa, makasih sudah jawab")],
    ("cast.nurse_caring", "cast.calm_mentor"), ["hospital_corridor", "rooftop_skyline_deck"],
    ["office_fluorescent", "purple_twilight", "golden_dawn"],
    [("prop.smartphone_handheld", 110, 965, 0.8), ("prop.padlock", 590, 965, 0.8), ("prop.door_wooden", 610, 965, 0.8)],
    ["exclamation_pop", "sweat_drop", "checkmark_success_pop"], ["chat_thread", "typing_indicator"],
    ["slow_push_in", "rack_focus"], ["door_wipe"], "breathing_stillness",
    ["phone_vibrate", "message_send_whoosh", "footsteps_tile"],
    "tenang, lega pelan", "menolak bilang tidak sungkan people pleasing boundaries say no assertive batasan",
    "Seorang perawat yang selalu menyanggupi belajar menolak dengan kalimat sopan dan jujur.",
    ("KAPAN TERAKHIR KAMU MENOLAK DENGAN JUJUR?", "WHEN DID YOU LAST SAY NO HONESTLY?"),
    [("L", "Dia minta gantiin shift lagi besok.", "She's asking me to cover another shift tomorrow.", "s"),
     ("R", "Kamu mau?", "Do you want to?", "q"),
     ("L", "Nggak. Tapi aku nggak enak.", "No. But I feel bad.", "s"),
     ("R", "Coba bilang: maaf, besok aku nggak bisa.", "Try: sorry, I can't tomorrow.", "c"),
     ("L", "Tanpa alasan panjang?", "Without a long excuse?", "q"),
     ("R", "Tanpa. Kamu tidak berutang penjelasan.", "Without. You don't owe an explanation.", "c"),
     ("L", "Terkirim. Jantungku deg-degan.", "Sent. My heart is pounding.", "h")]))


# ------------------------------------------------------------------ self & mental health
_reg(_sc(
    "insecure_media_sosial", "mental_health", "Highlight Orang, Behind The Scene Kita", "Their Highlights, Our Behind-The-Scenes",
    "Layar terbelah: feed orang lain yang rapi dan ruang kos yang berantakan. Siapa yang sebenarnya hidupnya sempurna?",
    "Hidup mereka rapi, hidupku cuma cucian kotor.",
    "Panggung depan dengan lampu sorot vs belakang panggung dengan kabel berserakan.",
    "Kamu membandingkan seluruh film belakang layar dirimu dengan trailer milik orang lain.",
    "parallel_contrast",
    [(8, "A menggulir feed: liburan, promosi, pernikahan"), (10, "B menatap kamar sendiri yang berantakan"),
     (10, "Layar memperlihatkan belakang layar milik A juga"), (9, "Keduanya sadar sama-sama lelah"),
     (9, "Memotret hal kecil yang nyata")],
    ("cast.student_uni_girl", "cast.creative_photographer"), ["bedroom_midnight", "art_studio_loft"],
    ["moonlit_silver", "cozy_lamp_night", "golden_dawn"],
    [("prop.smartphone_handheld", 110, 965, 0.8), ("prop.camera_retro", 590, 965, 0.8), ("furniture.laundry_basket", 580, 965, 0.8),
     ("furniture.standing_mirror", 110, 965, 0.8)],
    ["thought_cloud_puffs", "sparkle_twinkles", "heart_pop"], ["social_feed_post", "like_heart_counter", "follower_counter_rolling"],
    ["rack_focus", "slow_push_in"], ["trans.match_dissolve_luma"], "intimate_push_in",
    ["notification_soft_chime", "phone_vibrate", "fan_whirr_loop"],
    "lofi sendu lalu hangat", "insecure media sosial instagram bandingkan social media comparison insecurity feed minder",
    "Layar terbelah antara feed yang rapi dan kehidupan nyata, lalu keduanya saling melihat belakang layar.",
    ("SIAPA YANG BIKIN KAMU MINDER DI FEED?", "WHO MAKES YOU FEEL SMALL ON YOUR FEED?"),
    [("L", "Lihat deh, dia sudah promosi lagi.", "Look, she got promoted again.", "s"),
     ("R", "Dia rapi banget hidupnya, ya.", "Her life looks so neat.", "s"),
     ("L", "Iya. Aku cuma pegang cucian kotor.", "Yes. All I hold is dirty laundry.", "s"),
     ("R", "Kamu tahu foto itu diambil dua puluh kali?", "Do you know that photo took twenty tries?", "q"),
     ("L", "Aku juga sering hapus foto yang jelek.", "I delete the bad photos too.", "c"),
     ("R", "Berarti kita cuma lihat bagian yang dipilih.", "So we only see the selected part.", "c"),
     ("L", "Aku mau posting kamar berantak ini, apa adanya.", "I'll post this messy room, as it is.", "h")]))

_reg(_sc(
    "overthinking_tengah_malam", "mental_health", "Overthinking Jam Dua Pagi", "Overthinking At 2 A.M.",
    "Kepala ramai padahal lampu sudah mati. Satu teman yang kebetulan masih bangun menenangkannya lewat telepon.",
    "Jam dua pagi dan otakku baru mulai rapat.",
    "Ruang rapat di kepala yang menyala sendiri tepat saat kamu ingin tidur.",
    "Pikiran malam hari membesar-besarkan; menuliskannya atau mengucapkannya mengecilkannya kembali.",
    "living_world",
    [(8, "Langit-langit kamar, mata terbuka lebar"), (10, "Daftar kekhawatiran terus bertambah"),
     (10, "Telepon teman yang kebetulan bangun"), (9, "Menulis tiga hal di catatan untuk besok"),
     (9, "Lampu mati, napas melambat")],
    ("cast.anxious_planner", "cast.calm_mentor"), ["bedroom_midnight", "rooftop_skyline_deck"],
    ["moonlit_silver", "cozy_lamp_night", "pre_dawn_blue"],
    [("prop.smartphone_handheld", 110, 965, 0.8), ("prop.open_notebook_pen", 590, 965, 0.8), ("prop.alarm_clock", 580, 965, 0.8),
     ("furniture.bed_single_kos", 360, 965, 0.8)],
    ["thought_cloud_puffs", "question_marks_bob", "zzz_sleep"], ["timestamp_card", "phone_frame_handheld"],
    ["heartbeat_pulse_zoom", "slow_push_in"], ["trans.film_burn_warm"], "breathing_stillness",
    ["clock_tick_loop", "gecko_cicak_chirp", "fan_whirr_loop", "phone_vibrate"],
    "ambient redam", "overthinking malam begadang insomnia cemas pikiran mental overthink night anxiety tidur",
    "Seorang yang tidak bisa tidur menelepon teman dan menuliskan kekhawatirannya untuk dipikirkan besok.",
    ("APA YANG PALING SERING KAMU PIKIRKAN SAAT INSOMNIA?", "WHAT DO YOU THINK ABOUT WHEN YOU CAN'T SLEEP?"),
    [("L", "Kamu belum tidur? Aku nggak bisa tidur.", "You're awake? I can't sleep.", "s"),
     ("R", "Pikiranmu sedang rapat, ya?", "Your mind is holding a meeting, huh?", "h"),
     ("L", "Iya. Soal kerjaan, soal uang, soal masa depan.", "Yes. Work, money, the future.", "s"),
     ("R", "Dari tiga itu, mana yang bisa dikerjakan jam dua pagi?", "Of those three, which can be done at 2 a.m.?", "q"),
     ("L", "Nggak ada.", "None of them.", "s"),
     ("R", "Tulis di catatan, tutup bukunya, urus besok.", "Write it down, close the notebook, handle it tomorrow.", "c"),
     ("L", "Oke. Terima kasih, ya.", "Okay. Thanks.", "h")]))

_reg(_sc(
    "cemas_menyelam_dalam", "mental_health", "Cemas yang Menyelam Dalam", "Anxiety Diving Deep",
    "Empat penyelam turun ke laut yang sama; yang tenang bernapas pelan dan tidak melawan arus.",
    "Semakin kulawan, semakin dalam aku tenggelam.",
    "Menyelam ke laut dalam: panik menghabiskan oksigen, napas pelan membuatmu tetap bisa turun dan naik.",
    "Cemas tidak bisa dimenangkan dengan melawannya; ia mereda saat kamu bernapas dan memberi nama pada rasanya.",
    "vertical_arena",
    [(8, "Empat penyelam melompat dari perahu kecil"), (10, "Yang panik menendang-nendang, oksigen turun cepat"),
     (10, "Yang tenang menghitung napas empat detik"), (9, "Cahaya dari atas tampak jelas lagi"),
     (9, "Semua naik, tapi dengan cara berbeda")],
    ("cast.anxious_planner", "cast.athlete_runner", "cast.scientist_lab", "cast.calm_mentor"),
    ["underwater_coral_reef", "beach_sunset_pier"], ["pre_dawn_blue", "misty_sunrise", "golden_dawn"],
    [("creature.sea_turtle_swim", 110, 965, 0.7), ("creature.fish_school", 590, 965, 0.7), ("prop.water_bottle", 580, 965, 0.7)],
    ["bubble_stream", "water_ripple_rings", "god_rays"], ["countdown_timer", "stat_compare_bars"],
    ["follow_lead", "crane_down"], ["trans.bubble_wipe"], "grand_pull_back",
    ["ocean_waves_shore", "pouring_water"],
    "ambient dalam, napas pelan", "cemas anxiety panik napas mental health breathing tenang arena ocean",
    "Empat penyelam di laut dalam menunjukkan perbedaan antara melawan cemas dan bernapas bersamanya.",
    ("APA YANG MENENANGKANMU SAAT CEMAS?", "WHAT CALMS YOU WHEN YOU'RE ANXIOUS?"),
    [("L", "Dadaku sesak. Aku mau naik sekarang.", "My chest is tight. I want to go up now.", "t"),
     ("R", "Tenang. Tarik napas empat hitungan.", "Easy. Breathe in for four counts.", "c"),
     ("L", "Aku takut tidak bisa naik.", "I'm scared I can't go up.", "s"),
     ("R", "Kamu sudah turun sejauh ini. Naiknya pelan saja.", "You came this far down. Rise slowly.", "c"),
     ("L", "Satu, dua, tiga, empat.", "One, two, three, four.", "c"),
     ("R", "Lihat cahayanya? Tetap di situ.", "See the light? Stay with it.", "h"),
     ("L", "Sudah lebih lega. Terima kasih.", "I feel better. Thank you.", "h")],
    arena="ocean_dive"))

_reg(_sc(
    "kesepian_di_kota", "mental_health", "Sepi di Tengah Kota Ramai", "Lonely In A Crowded City",
    "Ramai di jalan, hening di kamar kos. Tetangga sebelah mengetuk membawa gorengan.",
    "Kotanya ramai, tapi kosnya sunyi banget.",
    "Satu lampu menyala di gedung yang penuh jendela gelap.",
    "Kesepian di kota besar sering hilang oleh hal sederhana: ketukan pintu dan sepiring gorengan.",
    "living_world",
    [(8, "Pulang kerja, kos gelap, sendirian"), (10, "Ketukan di pintu, tetangga bawa gorengan"),
     (10, "Obrolan canggung soal kampung halaman"), (9, "Menemukan ternyata satu daerah"),
     (9, "Pintu dibiarkan terbuka malam itu")],
    ("cast.young_programmer_woman", "cast.mom_busy"), ["bedroom_midnight", "rainy_bus_stop_night"],
    ["neon_midnight", "cozy_lamp_night", "cafe_warm_night"],
    [("food.gorengan_basket", 590, 965, 0.8), ("furniture.bed_single_kos", 110, 965, 0.8), ("prop.lantern_hanging", 360, 400, 0.8),
     ("prop.umbrella", 580, 965, 0.8)],
    ["sigh_breath_puff", "heart_pop", "bokeh_orbs"], ["missed_call_card", "chat_thread"],
    ["slow_push_in", "pull_back_reveal"], ["door_wipe"], "intimate_push_in",
    ["door_knock", "keys_jingle", "rain_on_roof_tin", "footsteps_slippers"],
    "ambient hujan, hangat", "kesepian sepi kota perantau kos tetangga loneliness lonely city anak rantau sendirian",
    "Seorang perantau yang kesepian berkenalan dengan tetangga kos lewat sepiring gorengan.",
    ("SIAPA TETANGGA YANG BELUM KAMU SAPA?", "WHICH NEIGHBOR HAVEN'T YOU GREETED?"),
    [("R", "Permisi, ini ada gorengan, masih hangat.", "Excuse me, here are fritters, still warm.", "h"),
     ("L", "Eh, terima kasih, Bu. Saya baru dua bulan di sini.", "Oh, thank you. I've only been here two months.", "c"),
     ("R", "Pantas. Asal dari mana?", "No wonder. Where are you from?", "q"),
     ("L", "Dari Banyumas, Bu.", "From Banyumas.", "c"),
     ("R", "Wah, ibu juga! Kampung sebelah.", "Wow, me too! The next village over.", "h"),
     ("L", "Saya kira sendirian di kota ini.", "I thought I was alone in this city.", "s"),
     ("R", "Makan dulu, nanti ibu ceritain warung yang murah.", "Eat first, I'll tell you about a cheap warung.", "h")]))

# ------------------------------------------------------------------ health & habits
_reg(_sc(
    "bangun_pagi_gagal", "habits", "Alarm Kelima", "The Fifth Alarm",
    "Alarm kelima baru dimatikan. Seorang anak kos mencoba ritual kecil supaya pagi tidak terasa seperti hukuman.",
    "Alarm kelima, dan aku masih memeluk bantal.",
    "Selimut berat yang menarik ke bawah sementara matahari mengetuk jendela.",
    "Bangun pagi lebih mudah kalau ada satu hal kecil yang kamu nantikan, bukan hanya kewajiban.",
    "living_world",
    [(8, "Alarm berbunyi untuk kelima kali"), (10, "Teman kos menempel catatan: kopi menunggumu"),
     (10, "Bangun, buka tirai, matahari masuk"), (9, "Peregangan dua menit di lantai"),
     (9, "Pagi terasa lebih pelan dan ramah")],
    ("cast.teen_gamer", "cast.teen_bookish_boy"), ["bedroom_midnight", "home_kitchen_morning"],
    ["pre_dawn_blue", "misty_sunrise", "crisp_morning"],
    [("prop.alarm_clock", 110, 965, 0.8), ("furniture.window_curtains", 590, 400, 0.8), ("food.kopi_sachet_cup", 580, 965, 0.8),
     ("cast.teen_gamer", 360, 965, 0.7, "yawn_stretch")],
    ["zzz_sleep", "sparkle_twinkles", "god_rays"], ["alarm_ringing_screen", "timestamp_card"],
    ["slow_push_in", "tilt_up_reveal"], ["leaf_gust"], "horizon_tilt_up",
    ["birds_morning", "pouring_water", "fan_whirr_loop", "gecko_cicak_chirp"],
    "pagi pelan lalu cerah", "bangun pagi alarm tidur rutin pagi morning routine wake up habit kos",
    "Seorang anak kos mengganti perang melawan alarm dengan satu ritual pagi yang menyenangkan.",
    ("ALARM KE BERAPA KAMU BANGUN?", "WHICH ALARM DO YOU WAKE UP TO?"),
    [("R", "Alarm kelima, lho. Aku sudah hafal bunyinya.", "That's the fifth alarm. I know the sound by heart.", "h"),
     ("L", "Lima menit lagi aja.", "Just five more minutes.", "s"),
     ("R", "Ada kopi di dapur, kutaruh di meja.", "There's coffee in the kitchen, left on the table.", "c"),
     ("L", "Kopi sachet? Oke, aku bangun.", "Sachet coffee? Okay, I'm up.", "h"),
     ("R", "Buka tirainya juga, cahayanya enak.", "Open the curtains too, the light is nice.", "c"),
     ("L", "Eh, benar, langitnya bagus pagi ini.", "Oh, you're right, the sky is lovely this morning.", "h")]))

_reg(_sc(
    "olahraga_pertama_kali", "health", "Lari Pertama Setelah Setahun", "First Run In A Year",
    "Sepatu lama keluar dari lemari, napas pendek di seratus meter pertama. Seorang pelari pemula tetap melangkah.",
    "Seratus meter pertama, napasku sudah habis.",
    "Rumput yang baru diinjak: jalannya baru tampak setelah dilewati berkali-kali.",
    "Kebiasaan olahraga dimulai dari kecil dan memalukan, bukan dari target besar.",
    "living_world",
    [(8, "Sepatu berdebu keluar dari lemari"), (10, "Seratus meter pertama, terengah-engah"),
     (10, "Pelari lain menyapa dan menyemangati"), (9, "Berjalan lalu berlari lagi"),
     (9, "Duduk di bangku taman, senyum capek")],
    ("cast.office_manager_sharp", "cast.athlete_runner"), ["park_playground", "lakeside_boardwalk"],
    ["crisp_morning", "golden_dawn", "golden_hour"],
    [("prop.sneakers_pair", 110, 965, 0.8), ("prop.water_bottle", 590, 965, 0.8), ("street.bench_park", 590, 965, 0.8),
     ("cast.athlete_runner", 500, 965, 0.7, "jog_in_place")],
    ["sweat_drop", "speed_lines", "level_up_ring"], ["countdown_timer", "story_progress_bars"],
    ["follow_lead", "pull_back_reveal"], ["trans.slide_push_left"], "horizon_tilt_up",
    ["footsteps_tile", "birds_morning", "pouring_water"],
    "energi naik pelan", "olahraga lari sehat kebugaran jogging exercise run fitness pemula kebiasaan mulai",
    "Seorang pekerja kantor memulai lari pertamanya dalam setahun dan memilih jalan-lari bergantian.",
    ("KAPAN TERAKHIR KAMU OLAHRAGA?", "WHEN DID YOU LAST EXERCISE?"),
    [("L", "Baru seratus meter, napasku sudah habis.", "Just a hundred meters and I'm out of breath.", "s"),
     ("R", "Pelan-pelan. Jalan dulu satu menit.", "Easy. Walk for one minute first.", "c"),
     ("L", "Malu, orang-orang lewat semua.", "So embarrassing, everyone's passing me.", "s"),
     ("R", "Semua pelari awalnya begitu. Aku juga.", "Every runner started like this. Me too.", "h"),
     ("L", "Serius? Kamu kelihatan santai banget.", "Really? You look so relaxed.", "q"),
     ("R", "Dua tahun yang lalu aku berhenti di tiang lampu.", "Two years ago I stopped at the lamp post.", "h"),
     ("L", "Besok lari lagi, sampai tiang kedua.", "Tomorrow I run again, to the second pole.", "h")]))

_reg(_sc(
    "begadang_dan_harganya", "health", "Dua Malam, Dua Pagi", "Two Nights, Two Mornings",
    "Satu tidur jam sepuluh, satu begadang sampai subuh. Layar terbelah menunjukkan harga tiap pilihan keesokan paginya.",
    "Satu jam lagi, katanya, lalu subuh.",
    "Dua baterai: satu diisi semalaman, satu hanya dipakai dan dipakai lagi.",
    "Begadang meminjam energi dari besok dengan bunga yang tinggi.",
    "parallel_contrast",
    [(8, "Jam sebelas: A mematikan lampu, B membuka satu episode lagi"), (10, "Jam dua: B masih menatap layar"),
     (10, "Subuh: A bangun segar, B menekan alarm"), (9, "Siang: B mengantuk, kopi ketiga"),
     (9, "Malam kedua: B mematikan lampu lebih awal")],
    ("cast.student_coder_boy", "cast.teen_gamer"), ["bedroom_midnight", "office_modern"],
    ["moonlit_silver", "pre_dawn_blue", "bright_noon"],
    [("prop.alarm_clock", 110, 965, 0.8), ("prop.laptop_open", 590, 965, 0.8), ("food.kopi_tubruk_glass", 580, 965, 0.8)],
    ["zzz_sleep", "dizzy_stars_orbit", "sparkle_twinkles"], ["screen_time_report_bars", "alarm_ringing_screen", "stat_compare_bars"],
    ["drift_hold", "slow_push_in"], ["trans.slide_push_down"], "dutch_settle_resolve",
    ["clock_tick_loop", "keyboard_typing", "mosquito_buzz"],
    "ritme malam, lalu segar", "begadang tidur jam tidur kesehatan insomnia sleep health late night kopi mengantuk",
    "Dua orang dengan pilihan tidur berbeda dan harga yang mereka bayar keesokan harinya.",
    ("TADI MALAM KAMU TIDUR JAM BERAPA?", "WHAT TIME DID YOU SLEEP LAST NIGHT?"),
    [("L", "Aku tidur dulu ya. Besok ada rapat pagi.", "I'm going to sleep. There's a meeting tomorrow morning.", "c"),
     ("R", "Satu episode lagi, janji cuma satu.", "One more episode, I promise just one.", "c"),
     ("R", "Jam dua? Cepat sekali waktunya.", "Two a.m.? Time flew.", "t"),
     ("L", "Pagi ini badanku terasa ringan.", "My body feels light this morning.", "h"),
     ("R", "Kepalaku berat, kopi ketiga belum membantu.", "My head is heavy, the third coffee isn't helping.", "s"),
     ("L", "Coba malam ini matikan lampu lebih awal.", "Try switching the lights off earlier tonight.", "c"),
     ("R", "Iya, jam sepuluh. Janji.", "Yes, ten o'clock. Promise.", "h")]))

_reg(_sc(
    "kopi_berlebihan", "health", "Kopi Keempat Hari Ini", "The Fourth Coffee Today",
    "Tangan gemetar, jantung berdebar, tapi laporan masih setengah. Seorang barista menawarkan segelas air putih.",
    "Kopi keempat, tanganku mulai gemetar.",
    "Gelas yang diisi ulang untuk menutupi lubang di dasarnya.",
    "Kopi menunda rasa lelah, tidak menyembuhkannya; tubuh minta tidur, bukan tambahan.",
    "living_world",
    [(8, "Kafe ramai, kopi keempat dipesan"), (10, "Tangan gemetar saat mengetik"),
     (10, "Barista menyodorkan air putih dan roti"), (9, "Percakapan tentang tidur dan makan"),
     (9, "Air putih habis, napas melambat")],
    ("cast.young_programmer_woman", "cast.chef_apprentice"), ["cafe_terrace_paris_style", "office_modern"],
    ["cafe_warm_night", "office_fluorescent", "golden_hour"],
    [("food.kopi_tubruk_glass", 110, 965, 0.8), ("prop.laptop_open", 360, 965, 0.8), ("food.bread_and_jam", 590, 965, 0.8),
     ("prop.water_bottle", 580, 965, 0.8)],
    ["heat_haze_shimmer", "sweat_drop", "sparkle_twinkles"], ["battery_low_warning", "countdown_timer"],
    ["heartbeat_pulse_zoom", "slow_push_in"], ["trans.cross_zoom"], "breathing_stillness",
    ["keyboard_typing", "spoon_on_plate_clink", "pouring_water"],
    "denyut cepat lalu tenang", "kopi kafein jantung berdebar kesehatan coffee caffeine health cafe kerja",
    "Seorang pekerja yang memesan kopi keempat disodori air putih dan sadar tubuhnya meminta hal lain.",
    ("BERAPA GELAS KOPI KAMU HARI INI?", "HOW MANY COFFEES TODAY?"),
    [("R", "Mbak, kopi keempat? Tangan Mbak gemetar.", "Another coffee, the fourth? Your hand is shaking.", "q"),
     ("L", "Biar melek. Laporannya belum selesai.", "To stay awake. The report isn't done.", "s"),
     ("R", "Sudah makan?", "Have you eaten?", "q"),
     ("L", "Eh... belum dari pagi.", "Uh... not since morning.", "s"),
     ("R", "Ini air putih sama roti dulu, gratis.", "Here, water and bread first, on the house.", "h"),
     ("L", "Kok enak ya. Dari tadi kayaknya aku cuma haus.", "That's good. Maybe I was just thirsty.", "h")]))

_reg(_sc(
    "cek_kesehatan_ditunda", "health", "Cek Kesehatan yang Ditunda", "The Postponed Checkup",
    "Dada kadang terasa aneh, tapi selalu ada alasan menunda ke dokter. Seorang rekan kerja mengantar.",
    "Nanti aja ke dokternya, belum sempat.",
    "Lampu indikator mobil yang ditutup selotip supaya tidak terlihat.",
    "Takut hasilnya lebih kejam daripada memeriksanya; mengetahui memberi pilihan, menunda tidak.",
    "living_world",
    [(8, "Nyeri dada kecil, diabaikan lagi"), (10, "Rekan kerja bertanya dan menawarkan mengantar"),
     (10, "Ruang tunggu, tangan berkeringat"), (9, "Dokter menjelaskan dengan tenang"),
     (9, "Keluar klinik dengan rencana, bukan ketakutan")],
    ("cast.engineer_site", "cast.doctor_calm"), ["hospital_corridor", "city_street_crosswalk"],
    ["office_fluorescent", "overcast_mist", "golden_hour"],
    [("vehicle.ambulance_generic", 590, 965, 0.6), ("prop.alarm_clock", 110, 965, 0.8)],
    ["sigh_breath_puff", "question_marks_bob", "checkmark_success_pop"], ["calendar_month_highlight", "timestamp_card"],
    ["slow_push_in", "rack_focus"], ["door_wipe"], "dutch_settle_resolve",
    ["footsteps_tile", "clock_tick_loop", "door_open_creak"],
    "tenang, hati-hati", "cek kesehatan dokter medical checkup menunda health doctor takut klinik rumah sakit",
    "Seorang pekerja akhirnya memeriksakan diri setelah ditemani rekannya dan menyusun rencana bersama dokter.",
    ("KAPAN TERAKHIR KAMU CEK KESEHATAN?", "WHEN WAS YOUR LAST HEALTH CHECKUP?"),
    [("R", "Dadamu masih suka nyeri? Ayo periksa, kuantar.", "Does your chest still hurt? Let's go, I'll take you.", "q"),
     ("L", "Nanti aja. Takut hasilnya jelek.", "Later. I'm afraid of a bad result.", "s"),
     ("R", "Takut itu wajar. Tapi tahu lebih baik daripada menebak.", "Fear is normal. But knowing beats guessing.", "c"),
     ("L", "Dok, tangan saya dingin banget.", "Doctor, my hands are so cold.", "s"),
     ("R", "Kita periksa pelan-pelan. Hasilnya masih bisa dikelola.", "We'll go step by step. It can be managed.", "c"),
     ("L", "Ternyata cuma perlu atur makan dan tidur.", "Turns out I just need to fix food and sleep.", "h")]))


# ------------------------------------------------------------------ city life
_reg(_sc(
    "macet_dan_waktu", "city_life", "Tiga Jam di Jalan", "Three Hours On The Road",
    "Dua jam terjebak macet, satu jam menyesal. Seorang pengemudi dan penumpang ojek bertukar cerita soal waktu yang hilang.",
    "Tiga jam sehari habis di jalan.",
    "Sungai lambat berisi ratusan orang yang semua ingin sampai lebih dulu.",
    "Kita tidak bisa mengubah macet, tapi bisa memilih apa yang dilakukan di dalamnya.",
    "living_world",
    [(8, "Klakson, lampu merah, jalan tidak bergerak"), (10, "Penumpang ojek mulai bercerita soal anaknya"),
     (10, "Hitung: seribu jam setahun di jalan"), (9, "Memilih podcast, bukan marah-marah"),
     (9, "Lampu hijau, jalan terbuka sedikit")],
    ("cast.delivery_rider", "cast.young_entrepreneur"), ["city_street_crosswalk", "train_station_platform"],
    ["late_afternoon_slant", "rainy_dusk", "golden_hour"],
    [("vehicle.ojek_helmet_hook", 110, 965, 0.8), ("street.traffic_light", 590, 965, 0.9), ("vehicle.motor_bebek", 360, 965, 0.8),
     ("vehicle.angkot_minibus", 590, 965, 0.8)],
    ["heat_haze_shimmer", "sigh_breath_puff", "dust_puff"], ["ride_hailing_eta_card", "countdown_timer", "music_player_mini"],
    ["follow_lead", "handheld_breath"], ["trans.slide_push_right"], "grand_pull_back",
    ["motorbike_pass_by", "angkot_horn_short", "rain_on_roof_tin"],
    "ambient kota, lalu tenang", "macet jalan ojek commute traffic jakarta waktu perjalanan pulang kerja lalu lintas",
    "Seorang pengendara ojek dan penumpangnya mengubah macet menjadi waktu bercerita dan mendengar.",
    ("BERAPA JAM SEHARIMU DI JALAN?", "HOW MANY HOURS A DAY ARE YOU ON THE ROAD?"),
    [("L", "Macetnya bikin pusing, Mbak. Tiga jam sehari.", "The traffic is maddening. Three hours a day.", "s"),
     ("R", "Tiga jam? Setahun itu seribu jam, lho.", "Three hours? That's a thousand hours a year.", "q"),
     ("L", "Iya, saya nggak pernah hitung begitu.", "Yes, I never counted it like that.", "c"),
     ("R", "Sayang kalau cuma dihabiskan buat kesal.", "A shame to spend it only being annoyed.", "c"),
     ("L", "Biasanya saya dengerin radio.", "I usually listen to the radio.", "c"),
     ("R", "Coba dengarkan sesuatu yang bikin belajar.", "Try listening to something you can learn from.", "c"),
     ("L", "Boleh. Lampunya hijau, ayo jalan.", "Sure. Light's green, let's go.", "h")]))

_reg(_sc(
    "kos_pertama", "city_life", "Kos Pertamaku", "My First Boarding Room",
    "Kamar tiga kali tiga meter, kasur tipis, dan suara motor dini hari. Pelan-pelan tempat itu mulai terasa seperti rumah.",
    "Kamar tiga kali tiga, mulai hari ini rumahku.",
    "Kotak kosong yang pelan-pelan diisi benda kecil sampai mulai bernapas.",
    "Rumah terbentuk dari kebiasaan kecil, bukan dari ukuran ruangan.",
    "living_world",
    [(8, "Menurunkan kardus di kamar kosong"), (10, "Ibu menata selimut dan mengisi galon"),
     (10, "Ibu pamit, kamar terasa terlalu sunyi"), (9, "Menyalakan lampu kecil dan menelepon ibu"),
     (9, "Kamar mulai punya aroma sendiri")],
    ("cast.student_uni_girl", "cast.mom_busy"), ["bedroom_midnight", "train_station_platform"],
    ["warm_afternoon", "cozy_lamp_night", "golden_hour"],
    [("furniture.bed_single_kos", 110, 965, 0.8), ("furniture.water_dispenser_galon", 590, 965, 0.8), ("prop.backpack", 360, 965, 0.8),
     ("furniture.mosquito_coil_smoke", 590, 965, 0.8), ("prop.photo_frame", 590, 965, 0.7)],
    ["floating_dust_motes", "heart_pop", "sparkle_twinkles"], ["video_call_split", "chat_thread"],
    ["slow_push_in", "pull_back_reveal"], ["trans.soft_radial_wipe"], "intimate_push_in",
    ["door_open_creak", "keys_jingle", "fan_whirr_loop", "gecko_cicak_chirp"],
    "hangat, haru pelan", "kos pertama anak kos mahasiswa rantau ibu pindah first boarding room homesick merantau",
    "Seorang mahasiswa baru menata kos pertamanya bersama sang ibu lalu belajar merasa di rumah.",
    ("APA BENDA PERTAMA DI KOSMU?", "WHAT WAS THE FIRST THING IN YOUR ROOM?"),
    [("R", "Kasurnya sudah ibu bersihkan, tinggal kamu pakai.", "I cleaned the bed, you just need to use it.", "c"),
     ("L", "Bu, kamarnya sempit banget ya.", "Mom, this room is really small.", "s"),
     ("R", "Kecil, tapi nanti terasa hangat kalau kamu isi.", "Small, but it will feel warm once you fill it.", "c"),
     ("R", "Ibu pulang dulu, ya. Makan yang teratur.", "I'm heading home now. Eat regularly.", "s"),
     ("L", "Hati-hati, Bu. Kabari kalau sudah sampai.", "Be careful, Mom. Message me when you arrive.", "s"),
     ("L", "Halo, Bu? Aku sudah pasang lampu kecil.", "Hello, Mom? I put up a small lamp.", "h")]))

_reg(_sc(
    "tetangga_berisik", "city_life", "Tetangga yang Berisik", "The Noisy Neighbor",
    "Karaoke tengah malam dan anak berlarian di atas. Keluhan di grup RT pelan-pelan berubah jadi obrolan di teras.",
    "Jam sebelas malam, karaoke di sebelah.",
    "Dinding tipis yang membuat dua keluarga mendengar napas satu sama lain.",
    "Banyak konflik tetangga selesai dengan satu obrolan di teras sebelum sempat jadi pesan panjang di grup.",
    "living_world",
    [(8, "Karaoke menyala jam sebelas malam"), (10, "Menahan diri mengetik pesan marah di grup RT"),
     (10, "Besok pagi menyapa tetangga di teras"), (9, "Ternyata ada acara ulang tahun anak"),
     (9, "Kesepakatan jam tenang dan sepiring kue")],
    ("cast.dad_casual", "cast.shop_owner_warm"), ["alleyway_lantern_night", "park_playground"],
    ["neon_midnight", "crisp_morning", "warm_afternoon"],
    [("street.gate_kampung_arch", 590, 965, 0.8), ("street.pos_ronda_hut", 110, 965, 0.8), ("food.kue_lapis_slices", 580, 965, 0.8)],
    ["music_notes_float", "anger_vein_pop", "heart_pop"], ["chat_thread", "push_notification_banner"],
    ["handheld_breath", "slow_push_in"], ["trans.diagonal_shape_wipe"], "dutch_settle_resolve",
    ["door_knock", "keys_jingle", "motorbike_pass_by"],
    "ramai, lalu hangat", "tetangga berisik rt kampung komplek neighbor noisy karaoke konflik damai grup rt",
    "Seorang bapak urung marah di grup RT dan memilih menyapa tetangga di teras.",
    ("KAMU KENAL TETANGGA SEBELAH?", "DO YOU KNOW YOUR NEIGHBOR?"),
    [("L", "Maaf, Bu, semalam suaranya cukup keras sampai ke kamar.", "Sorry, ma'am, the sound reached my bedroom last night.", "c"),
     ("R", "Ya ampun, maaf banget. Anak saya ulang tahun.", "Oh no, so sorry. It was my child's birthday.", "s"),
     ("L", "Oh, ulang tahun. Selamat ya.", "Oh, a birthday. Congratulations.", "h"),
     ("R", "Besok-besok saya kabari kalau ada acara.", "Next time I'll let you know about events.", "c"),
     ("L", "Boleh. Lewat jam sepuluh kita sama-sama pelankan, ya.", "Good. After ten we both keep it down.", "c"),
     ("R", "Sepakat. Ini kue lapis, bawa pulang.", "Agreed. Here's some kue lapis, take it home.", "h")]))

_reg(_sc(
    "ojek_hujan_deras", "city_life", "Ojek di Tengah Hujan", "A Ride Through The Rain",
    "Hujan turun deras, aplikasi menunjukkan tarif naik. Seorang pengemudi tetap menjemput dan membagi jas hujan.",
    "Hujan deras, tarif naik, tapi dia tetap datang.",
    "Dua pelita kecil di jalan basah yang saling menjaga cahayanya.",
    "Di balik angka tarif ada orang yang memilih basah supaya orang lain tiba kering.",
    "living_world",
    [(8, "Halte sepi, hujan makin deras"), (10, "Ojek datang dengan jas hujan cadangan"),
     (10, "Obrolan singkat soal anak di rumah"), (9, "Tiba di tujuan, uang lebih dan terima kasih"),
     (9, "Lampu belakang motor menjauh di jalan basah")],
    ("cast.delivery_rider", "cast.young_programmer_woman"), ["rainy_bus_stop_night", "city_street_crosswalk"],
    ["rainy_dusk", "neon_midnight", "cafe_warm_night"],
    [("vehicle.ojek_helmet_hook", 110, 965, 0.9), ("prop.umbrella", 590, 965, 0.8), ("street.bus_stop_shelter", 590, 965, 0.8),
     ("street.street_lamp_modern", 360, 965, 0.9)],
    ["rain_streaks_with_splashes", "water_ripple_rings", "heart_pop"], ["ride_hailing_eta_card", "transfer_success_receipt"],
    ["follow_lead", "slow_push_in"], ["trans.slide_push_left"], "grand_pull_back",
    ["rain_on_roof_tin", "motorbike_pass_by", "thunder_far"],
    "hujan lembut, hangat", "ojek hujan ojol driver pengemudi kebaikan rain kindness rider tarif penumpang",
    "Seorang penumpang dan pengemudi ojek berbagi jas hujan dan cerita singkat di tengah hujan deras.",
    ("TERAKHIR KAMU BILANG TERIMA KASIH KE PENGEMUDI?", "WHEN DID YOU LAST THANK YOUR DRIVER?"),
    [("R", "Maaf lama, Mbak. Jalannya banjir sedikit.", "Sorry I'm late. The road is slightly flooded.", "c"),
     ("L", "Nggak apa-apa, Pak. Hujannya deras banget.", "It's fine. The rain is so heavy.", "c"),
     ("R", "Ini jas hujan cadangan, pakai saja.", "Here's a spare raincoat, use it.", "h"),
     ("L", "Bapak sendiri gimana? Basah kuyup.", "What about you? You're soaked.", "q"),
     ("R", "Sudah biasa. Anak saya nunggu di rumah.", "I'm used to it. My child is waiting at home.", "c"),
     ("L", "Pak, ini lebih, buat beli teh hangat.", "Here, extra, for a warm tea.", "h")]))

_reg(_sc(
    "banjir_di_kampung", "city_life", "Banjir di Kampung", "Flood In The Neighborhood",
    "Air naik semalam, sandal hanyut, dan warga saling mengangkat barang. Dari sisa lumpur tumbuh kebersamaan.",
    "Air naik sampai lutut, warga tetap saling bantu.",
    "Sungai yang melupakan batasnya, dan kampung yang mengingat tetangganya.",
    "Bencana mengambil benda; cara kita saling menolong menentukan apa yang tersisa setelahnya.",
    "living_world",
    [(8, "Air naik, warga mengangkat barang ke atas"), (10, "Anak-anak digendong ke pos ronda"),
     (10, "Dapur umum menyala di tengah kampung"), (9, "Air surut, lumpur menumpuk"),
     (9, "Semua bahu-membahu membersihkan")],
    ("cast.rescue_worker", "cast.mom_busy"), ["night_market_stalls", "riverside_rice_terraces"],
    ["stormy_grey", "overcast_mist", "golden_hour"],
    [("street.pos_ronda_hut", 110, 965, 0.8), ("furniture.sapu_and_pengki", 590, 965, 0.8), ("furniture.plastic_chair_stack", 580, 965, 0.8)],
    ["splash_droplets", "debris_chunks", "heart_pop"], ["weather_widget", "map_pin_drop"],
    ["follow_lead", "pull_back_reveal"], ["trans.liquid_wave_wipe"], "grand_pull_back",
    ["rain_on_roof_tin", "thunder_far", "footsteps_slippers"],
    "tegang, lalu haru", "banjir kampung bencana warga gotong royong flood community disaster relawan hujan",
    "Warga kampung saling membantu saat banjir naik dan setelah air surut.",
    ("APA YANG KAMU BAWA KALAU HARUS MENGUNGSI?", "WHAT WOULD YOU CARRY IF YOU HAD TO EVACUATE?"),
    [("R", "Airnya naik terus. Anak-anak ke pos ronda dulu!", "The water keeps rising. Kids to the watch post first!", "t"),
     ("L", "Barang-barangnya taruh di atas lemari saja.", "Put the belongings on top of the cabinet.", "t"),
     ("R", "Ada dapur umum di balai, makan dulu semua.", "There's a communal kitchen at the hall, everyone eat.", "c"),
     ("L", "Terima kasih, Bu. Rumah kami kena paling parah.", "Thank you. Our house was hit hardest.", "s"),
     ("R", "Nanti kita bersihkan bareng-bareng, mulai rumahmu.", "We'll clean together, starting with your house.", "c"),
     ("L", "Aku ambil sapu. Ayo.", "I'll get the broom. Let's go.", "h")]))

# ------------------------------------------------------------------ community & culture
_reg(_sc(
    "kerja_bakti_minggu_pagi", "community", "Kerja Bakti Minggu Pagi", "Sunday Morning Community Clean-up",
    "Got mampet, rumput liar, dan bapak-bapak dengan cangkul. Kerja bakti yang mengubah hari Minggu menjadi obrolan panjang.",
    "Minggu pagi, dan kampung sibuk bersama.",
    "Banyak tangan kecil memindahkan satu bukit lumpur sebelum matahari tinggi.",
    "Kerja bersama membuat hal berat jadi ringan; dan itu merajut kampung lebih kuat dari rapat.",
    "living_world",
    [(8, "Peluit pagi, warga membawa sapu dan cangkul"), (10, "Got dibersihkan, anak-anak mengumpulkan sampah"),
     (10, "Ibu-ibu menyiapkan teh dan gorengan"), (9, "Istirahat di pos ronda sambil bercanda"),
     (9, "Selokan lancar, kampung rapi")],
    ("cast.farmer_elder", "cast.farmer_woman"), ["riverside_rice_terraces", "park_playground"],
    ["crisp_morning", "bright_noon", "golden_hour"],
    [("furniture.sapu_and_pengki", 110, 965, 0.8), ("prop.shovel", 590, 965, 0.8), ("food.gorengan_basket", 580, 965, 0.8),
     ("street.pos_ronda_hut", 590, 965, 0.8), ("cast.farmer_woman", 500, 965, 0.7, "sweep_floor")],
    ["dust_puff", "sweat_drop", "confetti_burst"], ["todo_checklist_ticking"],
    ["follow_lead", "pan_reveal"], ["trans.slide_push_left"], "grand_pull_back",
    ["birds_morning", "pouring_water", "crowd_market_murmur"],
    "ceria pagi", "kerja bakti gotong royong kampung rt warga community clean up minggu kebersamaan",
    "Warga kampung membersihkan selokan bersama pada Minggu pagi dan mengobrol di pos ronda.",
    ("KAMU IKUT KERJA BAKTI TERAKHIR KALI KAPAN?", "WHEN DID YOU LAST JOIN A COMMUNITY CLEAN-UP?"),
    [("L", "Pagi, Bu. Masih banyak lumpur di got ujung.", "Morning. There's still lots of mud in the far ditch.", "c"),
     ("R", "Tenang, nanti dibagi dua tim.", "Relax, we'll split into two teams.", "c"),
     ("L", "Dulu waktu muda cangkul ini terasa ringan.", "When I was young this hoe felt light.", "h"),
     ("R", "Sekarang teh dulu, Pak. Gorengan masih hangat.", "Tea first now. The fritters are still warm.", "h"),
     ("L", "Terima kasih. Kerja begini enak kalau ramai.", "Thanks. Work like this is better together.", "c"),
     ("R", "Iya. Selokannya lancar, hati juga lega.", "Yes. The ditch flows and the heart feels light.", "h")]))

_reg(_sc(
    "arisan_dan_gengsi", "community", "Arisan dan Gengsi", "Arisan And Pride",
    "Tas baru, kue mahal, dan obrolan soal siapa yang renovasi. Seorang ibu memilih membawa kue sederhana buatannya sendiri.",
    "Arisan bulan ini, semua serba baru.",
    "Panggung kecil di ruang tamu dengan gengsi sebagai lampu sorotnya.",
    "Pertemuan yang awalnya mempererat bisa jadi lomba tanpa disadari; kejujuran soal kemampuan membuat kita ringan.",
    "living_world",
    [(8, "Ruang tamu penuh, tas dan kue berjejer"), (10, "Seorang ibu membandingkan renovasi rumah"),
     (10, "Ibu lain diam, tidak ingin ikut membandingkan"), (9, "Ia bawa kue buatan sendiri dan dipuji"),
     (9, "Obrolan beralih ke resep dan cerita")],
    ("cast.mom_busy", "cast.shop_owner_warm"), ["home_kitchen_morning", "cafe_terrace_paris_style"],
    ["warm_afternoon", "golden_hour", "late_afternoon_slant"],
    [("furniture.sofa_fabric", 110, 965, 0.8), ("food.snack_jars_toples", 590, 965, 0.8), ("prop.handbag", 580, 965, 0.8),
     ("food.kue_lapis_slices", 360, 965, 0.8)],
    ["sparkle_twinkles", "blush_glow", "heart_pop"], ["quote_card_glass"],
    ["slow_push_in", "rack_focus"], ["trans.soft_radial_wipe"], "intimate_push_in",
    ["spoon_on_plate_clink", "coin_drop", "pouring_water"],
    "hangat, sedikit canggung", "arisan gengsi ibu-ibu komunitas tetangga social pride gathering kue pamer sederhana",
    "Seorang ibu yang tidak ingin ikut lomba pamer membawa kue sederhana dan mengubah arah obrolan arisan.",
    ("KAMU PERNAH MERASA HARUS PAMER?", "EVER FELT YOU HAD TO SHOW OFF?"),
    [("R", "Rumah Bu Rina baru direnovasi, lantainya marmer, lho.", "Mrs. Rina's house was renovated, marble floors even.", "q"),
     ("L", "Wah, bagus ya. Saya baru ganti genting bocor.", "Nice. I only fixed a leaking roof.", "c"),
     ("R", "Kok nggak ikut pamer, Bu?", "Aren't you going to show off too?", "q"),
     ("L", "Saya bawa kue lapis buatan sendiri saja.", "I just brought my homemade kue lapis.", "c"),
     ("R", "Ya ampun, enak banget ini! Resepnya apa?", "Oh my, this is delicious! What's the recipe?", "h"),
     ("L", "Sederhana kok, nanti saya tuliskan.", "It's simple, I'll write it down.", "h")]))

_reg(_sc(
    "pasar_pagi_tawar_menawar", "community", "Tawar-Menawar di Pasar Pagi", "Bargaining At The Morning Market",
    "Tawar lima ribu atau tambah seikat bayam? Seorang pembeli belajar bahwa harga murah bukan selalu kemenangan.",
    "Lima ribu saja, Bu, ya?",
    "Timbangan dua sisi: satu sisi sayur, satu sisi rezeki seorang ibu.",
    "Menawar itu seni, tapi tahu kapan berhenti adalah tanda menghargai kerja orang lain.",
    "living_world",
    [(8, "Pasar pagi ramai, bau sayur segar"), (10, "Menawar kangkung hingga ke harga paling rendah"),
     (10, "Penjual bercerita tentang subuh di sawah"), (9, "Pembeli menambah bayar dan pamit"),
     (9, "Penjual memberi bonus bawang")],
    ("cast.student_uni_girl", "cast.farmer_woman"), ["morning_market_pasar", "farm_field_golden_hour"],
    ["crisp_morning", "golden_dawn", "tropical_high_sun"],
    [("prop.crate_wooden", 120, 965, 0.8), ("food.fruit_basket_tropical", 600, 965, 0.8), ("vehicle.pickup_truck_vegetables", 560, 965, 0.7),
     ("prop.balance_scale", 360, 965, 0.8)],
    ["sparkle_twinkles", "coin_pop_shine", "heart_pop"], ["transfer_success_receipt"],
    ["pan_reveal", "slow_push_in"], ["trans.slide_push_right"], "grand_pull_back",
    ["crowd_market_murmur", "coin_drop", "birds_morning"],
    "ramai pasar, hangat", "pasar tawar menawar sayur penjual harga market bargain local vendor ibu ekonomi kecil",
    "Seorang pembeli yang menawar sayur belajar menghargai kerja subuh sang penjual.",
    ("KAMU MENAWAR SAMPAI BERAPA?", "HOW LOW DO YOU BARGAIN?"),
    [("L", "Kangkungnya tiga ikat sepuluh ribu, ya, Bu?", "Three bunches of kangkung for ten thousand, okay?", "q"),
     ("R", "Aduh, Dik, itu sudah harga sawah.", "Oh dear, that's already the farm price.", "s"),
     ("L", "Ibu petani sendiri?", "You farm it yourself?", "q"),
     ("R", "Iya. Jam tiga subuh sudah berangkat memetik.", "Yes. I leave at three in the morning to pick.", "c"),
     ("L", "Ya ampun. Ini lima belas ribu, Bu, nggak usah kembali.", "Oh. Here's fifteen thousand, keep the change.", "h"),
     ("R", "Terima kasih, Nak. Ini ibu kasih bawang.", "Thank you. Here, I'll add some shallots.", "h")]))

_reg(_sc(
    "bukber_yang_canggung", "culture", "Bukber yang Canggung", "The Awkward Break-Fast Reunion",
    "Teman SMA berkumpul lagi, tapi masing-masing sibuk dengan ponsel dan pencapaian. Satu pertanyaan tulus mencairkan suasana.",
    "Bukber alumni, tapi semua menatap ponsel.",
    "Meja panjang dengan kursi penuh tapi percakapan yang terlewat.",
    "Pertemuan jadi bermakna saat orang berhenti membandingkan hasil dan mulai bertanya kabar sebenarnya.",
    "living_world",
    [(8, "Meja panjang, es teh dan kurma berjejer"), (10, "Semua sibuk dengan layar masing-masing"),
     (10, "Satu orang bertanya: kabarmu sebenarnya gimana?"), (9, "Pengakuan jujur soal kerja dan keluarga"),
     (9, "Mereka berfoto tanpa filter")],
    ("cast.teen_student_hijab", "cast.teen_bookish_boy"), ["cafe_terrace_paris_style", "mosque_courtyard_dusk"],
    ["purple_twilight", "golden_hour", "cafe_warm_night"],
    [("food.es_cendol_glass", 110, 965, 0.8), ("food.snack_jars_toples", 590, 965, 0.8), ("food.es_kelapa_muda", 580, 965, 0.8),
     ("furniture.dining_table_set", 360, 965, 0.9)],
    ["sparkle_twinkles", "heart_pop", "bokeh_orbs"], ["chat_thread", "social_feed_post"],
    ["slow_push_in", "pull_back_reveal"], ["trans.cross_zoom"], "intimate_push_in",
    ["spoon_on_plate_clink", "pouring_water", "cicadas_evening"],
    "hangat tenang", "bukber buka puasa ramadan reuni alumni teman sma silaturahmi canggung reunion iftar kabar",
    "Teman-teman lama di acara buka bersama belajar bertanya kabar yang sebenarnya.",
    ("KAMU PERNAH KANGEN NGOBROL JUJUR DENGAN TEMAN LAMA?", "EVER MISS HONEST TALK WITH OLD FRIENDS?"),
    [("L", "Wah, kamu sekarang kerja di mana?", "So where do you work now?", "q"),
     ("R", "Di perusahaan konsultan, ya begitu deh.", "At a consulting firm, you know how it is.", "c"),
     ("L", "Sebenarnya kamu bahagia nggak sih?", "Honestly, are you happy?", "q"),
     ("R", "Hm. Capek sih. Tapi baru kamu yang nanya.", "Hm. Tired, actually. But you're the first to ask.", "s"),
     ("L", "Aku juga lagi bingung soal karier.", "I'm confused about my career too.", "s"),
     ("R", "Yuk lanjut ngobrol, matikan ponselnya.", "Let's keep talking, put the phones away.", "h")]))

# ------------------------------------------------------------------ digital life
_reg(_sc(
    "doomscrolling_malam", "digital", "Doomscrolling", "Doomscrolling",
    "Satu video lagi, satu berita buruk lagi. Jempol bergerak sendiri dan malam hilang entah ke mana.",
    "Jempolku bergerak sendiri sejak satu jam lalu.",
    "Lubang tanpa dasar di layar kecil yang membuatmu tampak makin kecil.",
    "Layar yang dirancang tanpa titik berhenti; berhenti harus datang dari keputusan kita sendiri.",
    "living_world",
    [(8, "Kamar gelap, cahaya biru di wajah"), (10, "Berita buruk berurutan, dada makin sesak"),
     (10, "Teman serumah menarik ponsel dan menutupnya"), (9, "Mereka keluar ke balkon melihat langit"),
     (9, "Ponsel tertinggal, kota tampak nyata")],
    ("cast.teen_gamer", "cast.teen_skater_girl"), ["bedroom_midnight", "rooftop_skyline_deck"],
    ["neon_midnight", "moonlit_silver", "pre_dawn_blue"],
    [("prop.smartphone_handheld", 360, 965, 0.9), ("furniture.bed_single_kos", 110, 965, 0.8), ("nature.moon_and_stars_cluster", 590, 300, 0.8)],
    ["thought_cloud_puffs", "dizzy_stars_orbit", "sparkle_twinkles"], ["comment_stream_scrolling", "screen_time_report_bars", "social_feed_post"],
    ["heartbeat_pulse_zoom", "pull_back_reveal"], ["trans.glitch_rgb_split"], "horizon_tilt_up",
    ["phone_vibrate", "notification_soft_chime", "fan_whirr_loop"],
    "denyut dingin lalu lapang", "doomscrolling scroll medsos berita buruk sosial media phone addiction doom jempol kecanduan",
    "Seseorang yang terjebak scroll tengah malam ditarik keluar oleh teman serumah untuk melihat langit.",
    ("BERAPA JAM LAYAR KAMU HARI INI?", "HOW MANY HOURS OF SCREEN TIME TODAY?"),
    [("L", "Satu video lagi, terus tidur.", "One more video, then sleep.", "c"),
     ("R", "Kamu bilang begitu dari jam sembilan.", "You've been saying that since nine.", "q"),
     ("L", "Beritanya jelek semua. Aku jadi takut.", "All the news is bad. It scares me.", "s"),
     ("R", "Kamu merasa lebih baik setelah baca?", "Do you feel better after reading?", "q"),
     ("L", "Nggak. Malah makin berat.", "No. It just gets heavier.", "s"),
     ("R", "Ayo ke balkon. Lihat langit dua menit.", "Come to the balcony. Look at the sky for two minutes.", "c"),
     ("L", "Oke. Ponselnya taruh sini.", "Okay. I'll leave the phone here.", "h")]))

_reg(_sc(
    "notifikasi_tak_henti", "digital", "Satu Hari Penuh Notifikasi", "A Day Full Of Notifications",
    "Layar terbelah: hari dengan semua notifikasi menyala dan hari dengan mode senyap. Siapa yang memegang kendali?",
    "Ponselku berbunyi tiap tiga menit.",
    "Lonceng kecil yang berdering tanpa henti di dalam sebuah perpustakaan.",
    "Perhatian adalah mata uang paling berharga; tiap notifikasi adalah tagihan kecil yang kamu bayar tanpa sadar.",
    "parallel_contrast",
    [(8, "Pagi: A semua notifikasi menyala, B mode senyap"), (10, "Siang: A terpotong tiap kali fokus"),
     (10, "B menyelesaikan pekerjaan dalam satu jam"), (9, "Sore: A kelelahan tanpa hasil"),
     (9, "B membuka notifikasi di jam yang ditentukan")],
    ("cast.young_programmer_woman", "cast.student_coder_boy"), ["office_modern", "library_study"],
    ["office_fluorescent", "cozy_lamp_night", "late_afternoon_slant"],
    [("prop.smartphone_handheld", 110, 965, 0.8), ("prop.laptop_open", 590, 965, 0.8), ("prop.headphones", 580, 965, 0.8)],
    ["exclamation_pop", "sparkle_twinkles", "checkmark_success_pop"], ["push_notification_banner", "email_inbox_count", "screen_time_report_bars"],
    ["handheld_breath", "slow_push_in"], ["trans.glitch_rgb_split"], "dutch_settle_resolve",
    ["notification_soft_chime", "phone_vibrate", "keyboard_typing"],
    "ritme terputus lalu tenang", "notifikasi fokus gangguan ponsel focus notification distraction deep work senyap",
    "Dua orang dengan pengaturan ponsel berbeda dan perbedaan fokus yang mereka alami seharian.",
    ("NOTIFIKASI APA YANG BISA KAMU MATIKAN SEKARANG?", "WHICH NOTIFICATION CAN YOU MUTE NOW?"),
    [("L", "Dari tadi pagi aku belum selesai satu paragraf.", "Since this morning I haven't finished one paragraph.", "s"),
     ("R", "Notifikasimu masih menyala semua?", "Are all your notifications still on?", "q"),
     ("L", "Iya, takut ada pesan penting.", "Yes, I'm afraid of missing something important.", "c"),
     ("R", "Aku cek jam sepuluh, dua belas, empat.", "I check at ten, twelve, and four.", "c"),
     ("L", "Terus kalau ada yang urgent?", "And if something is urgent?", "q"),
     ("R", "Yang urgent biasanya menelepon.", "Urgent ones usually call.", "h"),
     ("L", "Aku coba matikan setengahnya hari ini.", "I'll try muting half of them today.", "h")]))

_reg(_sc(
    "belanja_online_impulsif", "digital", "Keranjang Belanja Tengah Malam", "The Midnight Shopping Cart",
    "Gaji baru masuk, keranjang penuh, dan notifikasi diskon berkedip. Seorang teman menanyakan satu pertanyaan sederhana.",
    "Keranjang belanjaku penuh jam dua pagi.",
    "Tangan bayangan yang mengisi keranjang selagi pemiliknya setengah tidur.",
    "Diskon besar tetap pengeluaran; tunggu dua puluh empat jam sering menghapus separuh keinginan.",
    "living_world",
    [(8, "Jam dua pagi, keranjang belanja penuh"), (10, "Notifikasi diskon berkedip, jari melayang"),
     (10, "Teman bertanya: ini butuh atau pengen?"), (9, "Daftar dipangkas jadi dua barang"),
     (9, "Besok pagi, tidak jadi checkout")],
    ("cast.teen_student_hijab", "cast.young_entrepreneur"), ["bedroom_midnight", "cafe_terrace_paris_style"],
    ["neon_midnight", "cozy_lamp_night", "crisp_morning"],
    [("prop.handbag", 110, 965, 0.8), ("prop.gift_box_ribbon", 590, 965, 0.8), ("prop.smartphone_handheld", 580, 965, 0.8)],
    ["coin_pop_shine", "exclamation_pop", "checkmark_success_pop"], ["online_shop_cart", "ewallet_payment_qr", "push_notification_banner"],
    ["snap_zoom", "slow_push_in"], ["trans.light_flash_white"], "breathing_stillness",
    ["notification_soft_chime", "phone_vibrate", "coin_drop"],
    "ritme cepat lalu lega", "belanja online impulsif diskon keranjang checkout impulsive shopping sale boros",
    "Seorang teman membantu memangkas keranjang belanja tengah malam dengan satu pertanyaan sederhana.",
    ("APA YANG ADA DI KERANJANG BELANJAMU SEKARANG?", "WHAT'S IN YOUR CART RIGHT NOW?"),
    [("L", "Diskon sampai jam dua belas. Semua kuambil.", "The sale ends at midnight. I'm taking everything.", "t"),
     ("R", "Ini butuh atau cuma pengen?", "Do you need this or just want it?", "q"),
     ("L", "Pengen... tapi murah, kan?", "Want... but it's cheap, right?", "s"),
     ("R", "Murah itu tetap keluar uang.", "Cheap still means money leaving.", "c"),
     ("L", "Hm. Dari delapan barang, dua yang kupakai.", "Hm. Out of eight items, I'd use two.", "c"),
     ("R", "Sisakan dua, besok pagi cek lagi.", "Keep two, check again tomorrow morning.", "c"),
     ("L", "Oke. Besok kalau masih mau, baru beli.", "Okay. Tomorrow, if I still want them, I'll buy.", "h")]))

_reg(_sc(
    "hoaks_di_grup_keluarga", "digital", "Hoaks di Grup Keluarga", "Hoax In The Family Group",
    "Pesan berantai tentang obat ajaib dibagikan Paman ke seluruh grup. Seorang keponakan mencari cara memberi tahu tanpa menyakiti.",
    "Pesan berantai itu dikirim lagi ke grup keluarga.",
    "Bola salju kecil di puncak bukit yang menggelinding lewat tangan yang menyayangi.",
    "Menghadapi hoaks keluarga butuh empati: koreksi pelan di tempat pribadi lebih ampuh daripada debat di grup.",
    "living_world",
    [(8, "Pesan berantai masuk, centang biru semua"), (10, "Keponakan menimbang membalas di grup atau pribadi"),
     (10, "Telepon pribadi, menunjukkan sumber resmi"), (9, "Paman mengaku salah, tersipu"),
     (9, "Pesan koreksi dikirim paman sendiri")],
    ("cast.young_programmer_woman", "cast.dad_casual"), ["home_kitchen_morning", "park_playground"],
    ["warm_afternoon", "cozy_lamp_night", "golden_hour"],
    [("prop.smartphone_handheld", 110, 965, 0.8), ("furniture.sofa_fabric", 590, 965, 0.8), ("prop.magnifying_glass", 580, 965, 0.8)],
    ["exclamation_pop", "question_marks_bob", "checkmark_success_pop"], ["chat_thread", "voice_note_bubble", "question_poll_card"],
    ["rack_focus", "slow_push_in"], ["trans.page_curl_fake"], "intimate_push_in",
    ["phone_vibrate", "notification_soft_chime", "message_send_whoosh"],
    "hangat sedikit tegang", "hoaks berita palsu grup keluarga hoax misinformation family chat literasi digital",
    "Seorang keponakan mengoreksi hoaks pamannya lewat telepon pribadi dengan sopan.",
    ("KAMU PERNAH MENYEBAR HOAKS TANPA SADAR?", "EVER SPREAD A HOAX BY ACCIDENT?"),
    [("L", "Paman, pesan obat ajaib itu, sumbernya dari mana?", "Uncle, that miracle cure message, where's it from?", "q"),
     ("R", "Dari grup sebelah, banyak yang bagikan kok.", "From another group, many people shared it.", "c"),
     ("L", "Aku cek di situs kementerian. Ternyata itu hoaks.", "I checked the ministry site. It's a hoax.", "c"),
     ("R", "Waduh. Paman sudah bagikan ke sepuluh grup.", "Oh dear. I've sent it to ten groups.", "s"),
     ("L", "Tenang. Nanti tulis koreksinya bareng, ya.", "No worries. We'll write the correction together.", "c"),
     ("R", "Terima kasih sudah ngasih tahu pelan-pelan.", "Thanks for telling me gently.", "h")]))


# ------------------------------------------------------------------ growth & habits
_reg(_sc(
    "konsistensi_satu_persen", "habits", "Satu Persen Setiap Hari", "One Percent Every Day",
    "Satu halaman, satu push-up, satu kalimat per hari. Bulan ke-3 mulai terlihat, bulan ke-12 sudah terasa.",
    "Satu halaman sehari, siapa yang peduli?",
    "Setetes air di batu: tidak tampak, sampai batunya berlubang.",
    "Kemajuan kecil yang dilakukan terus menang atas semangat besar yang berhenti di minggu kedua.",
    "living_world",
    [(8, "Hari pertama: satu halaman, terasa remeh"), (10, "Bulan ketiga: rak buku mulai penuh"),
     (10, "Teman mengejek, lalu bertanya caranya"), (9, "Bulan kedua belas: dua puluh buku selesai"),
     (9, "Kebiasaan kecil kini bagian dari napas")],
    ("cast.teen_bookish_boy", "cast.librarian_gentle"), ["library_study", "cozy_bookstore"],
    ["cozy_lamp_night", "warm_afternoon", "golden_hour"],
    [("prop.stacked_books", 110, 965, 0.9), ("furniture.bookshelf_filled", 590, 965, 0.8), ("prop.calendar_page_flip", 360, 700, 0.8),
     ("prop.seedling_pot", 580, 965, 0.8)],
    ["growth_sprout_burst", "level_up_ring", "sparkle_twinkles"], ["calendar_month_highlight", "story_progress_bars", "big_number_counter"],
    ["slow_push_in", "pull_back_reveal"], ["trans.match_dissolve_luma"], "grand_pull_back",
    ["paper_page_turn", "clock_tick_loop", "birds_morning"],
    "lofi hangat naik pelan", "konsistensi kebiasaan habit consistency compound growth kecil buku baca satu persen rutin",
    "Seorang pembaca pemula menambah satu halaman per hari dan melihat hasilnya setahun kemudian.",
    ("KEBIASAAN KECIL APA YANG MAU KAMU MULAI?", "WHAT SMALL HABIT WILL YOU START?"),
    [("L", "Satu halaman sehari, cuma itu targetku.", "One page a day, that's my only goal.", "c"),
     ("R", "Satu halaman? Itu nggak ada artinya.", "One page? That means nothing.", "t"),
     ("L", "Tiga ratus enam puluh lima halaman setahun.", "Three hundred sixty-five pages a year.", "c"),
     ("R", "Eh, dihitung begitu ternyata lumayan.", "Hm, counted that way it's not bad.", "q"),
     ("L", "Bulan lalu aku selesai buku kedua puluh.", "Last month I finished my twentieth book.", "h"),
     ("R", "Ajari aku. Mulai dari satu halaman juga.", "Teach me. I'll start with one page too.", "h")]))

_reg(_sc(
    "belajar_skill_baru", "habits", "Belajar Skill Baru di Usia 30", "Learning A New Skill At 30",
    "Karya pertama jelek, video tutorial terasa sulit. Seorang karyawan belajar desain setelah jam kerja.",
    "Karya pertamaku jelek dan aku malu.",
    "Menggambar garis pertama di kertas putih yang terlalu bersih.",
    "Karya awal yang jelek adalah harga masuk; yang bertahan melewati fase jelek itulah yang akhirnya bisa.",
    "living_world",
    [(8, "Malam hari, tutorial gratis dibuka"), (10, "Karya pertama buruk, ingin berhenti"),
     (10, "Mentor menunjukkan karya awalnya yang lebih jelek"), (9, "Menetapkan satu karya per minggu"),
     (9, "Bulan keenam, ada klien pertama")],
    ("cast.young_programmer_woman", "cast.creative_photographer"), ["art_studio_loft", "office_modern"],
    ["cozy_lamp_night", "warm_afternoon", "golden_hour"],
    [("prop.laptop_open", 110, 965, 0.8), ("prop.camera_retro", 590, 965, 0.8), ("prop.wall_poster_frame", 360, 600, 0.8),
     ("prop.light_bulb_idea", 580, 965, 0.8)],
    ["idea_bulb_glow", "sparkle_twinkles", "level_up_ring"], ["todo_checklist_ticking", "follower_counter_rolling"],
    ["slow_push_in", "rack_focus"], ["trans.paper_tear_reveal"], "intimate_push_in",
    ["keyboard_typing", "paper_page_turn", "clock_tick_loop"],
    "lofi optimis", "belajar skill baru desain kursus karier learning new skill growth beginner pemula usia 30 hobi",
    "Seorang karyawan belajar desain malam hari dan belajar bertahan melewati fase karya jelek.",
    ("SKILL APA YANG INGIN KAMU PELAJARI?", "WHAT SKILL DO YOU WANT TO LEARN?"),
    [("L", "Karya pertamaku jelek banget. Aku malu.", "My first piece is so ugly. I'm embarrassed.", "s"),
     ("R", "Mau lihat karya pertamaku?", "Want to see my first piece?", "q"),
     ("L", "Ya ampun, ini lebih jelek dari punyaku.", "Oh wow, this is uglier than mine.", "h"),
     ("R", "Tepat. Aku bikin sepuluh karya jelek sebelum yang oke.", "Exactly. I made ten bad ones before a decent one.", "h"),
     ("L", "Berarti aku baru karya ketiga.", "So I'm only on my third.", "c"),
     ("R", "Satu karya seminggu, itu cukup.", "One piece a week is enough.", "c"),
     ("L", "Oke. Minggu ini giliran poster.", "Okay. This week it's the poster.", "h")]))

# ------------------------------------------------------------------ environment
_reg(_sc(
    "sampah_plastik_sehari", "environment", "Sampah Plastik Satu Hari", "One Day Of Plastic Waste",
    "Sedotan, kantong kresek, kemasan sachet: satu hari terlihat kecil, setahun membentuk bukit.",
    "Satu hari, enam kantong plastik, cuma dari warung.",
    "Sungai yang tampak jernih di hulu dan penuh kantong di hilir.",
    "Perubahan kecil seperti membawa tas dan botol sendiri memutus rantai yang tampak terlalu besar.",
    "living_world",
    [(8, "Belanja di warung, tiga kresek"), (10, "Menghitung plastik yang dipakai seharian"),
     (10, "Melihat sungai kampung penuh plastik"), (9, "Mengganti dengan tas kain dan botol sendiri"),
     (9, "Minggu depan, sungai tampak lebih bersih")],
    ("cast.farmer_woman", "cast.kid_curious_girl"), ["riverside_rice_terraces", "park_playground"],
    ["bright_noon", "overcast_mist", "golden_hour"],
    [("street.trash_bins_set", 110, 965, 0.8), ("prop.handbag", 590, 965, 0.8), ("street.warung_kiosk_front", 590, 965, 0.8),
     ("prop.water_bottle", 580, 965, 0.8)],
    ["debris_chunks", "growth_sprout_burst", "checkmark_success_pop"], ["big_number_counter", "stat_compare_bars"],
    ["pan_reveal", "pull_back_reveal"], ["trans.liquid_wave_wipe"], "grand_pull_back",
    ["pouring_water", "birds_morning", "footsteps_slippers"],
    "ambient sungai, optimis", "sampah plastik lingkungan sungai kantong kresek plastic waste environment recycle zero waste",
    "Seorang ibu dan anak menghitung plastik sehari dan menggantinya dengan tas kain dan botol sendiri.",
    ("BERAPA PLASTIK YANG KAMU PAKAI HARI INI?", "HOW MUCH PLASTIC DID YOU USE TODAY?"),
    [("R", "Bu, kreseknya dikasih tiga lagi.", "Mom, they gave us three more bags.", "q"),
     ("L", "Ya, buat bungkus cabai, bawang, tempe.", "Yes, for chili, shallots, tempeh.", "c"),
     ("R", "Di sungai dekat rumah banyak kresek begitu, Bu.", "The river near our house is full of those bags.", "s"),
     ("L", "Betul. Ibu ingat dulu masih jernih.", "True. I remember when it was clear.", "s"),
     ("R", "Besok kita bawa tas kain, ya?", "Tomorrow shall we bring a cloth bag?", "q"),
     ("L", "Ayo. Mulai dari kita dulu.", "Let's. We start with us.", "h")]))

_reg(_sc(
    "hemat_listrik_rumah", "environment", "Tagihan Listrik yang Membengkak", "The Ballooning Electricity Bill",
    "Kipas, lampu, dan charger menyala seharian. Satu keluarga mencari tahu siapa yang paling boros: semua orang, sedikit-sedikit.",
    "Tagihan listrik naik lagi, siapa yang boros?",
    "Keran bocor kecil di tiap kamar yang menetes tanpa suara.",
    "Hemat listrik bukan soal pelit; itu soal tahu ke mana energi mengalir tiap hari.",
    "living_world",
    [(8, "Tagihan listrik datang, angkanya naik"), (10, "Keliling rumah, mencari lampu yang lupa dimatikan"),
     (10, "Menemukan charger, kipas, dan TV menyala"), (9, "Sepakat jam lampu dan cabut colokan"),
     (9, "Bulan depan tagihan turun sedikit")],
    ("cast.dad_casual", "cast.kid_sporty_boy"), ["home_kitchen_morning", "bedroom_midnight"],
    ["warm_afternoon", "cozy_lamp_night", "crisp_morning"],
    [("furniture.stand_fan", 110, 965, 0.8), ("prop.light_bulb_idea", 590, 965, 0.8), ("furniture.tv_stand_with_tv", 590, 965, 0.8),
     ("furniture.ceiling_fan", 360, 300, 0.8)],
    ["energy_charge_orb", "idea_bulb_glow", "checkmark_success_pop"], ["bank_balance_card", "stat_compare_bars", "battery_low_warning"],
    ["slow_push_in", "pan_reveal"], ["trans.iris_circle_close_open"], "intimate_push_in",
    ["fan_whirr_loop", "keys_jingle", "footsteps_slippers"],
    "ringan, sedikit lucu", "hemat listrik tagihan energi lampu rumah electricity bill saving energy keluarga efisiensi",
    "Satu keluarga berkeliling rumah mencari sumber boros listrik dan membuat kesepakatan sederhana.",
    ("BERAPA TAGIHAN LISTRIK BULAN INI?", "WHAT IS THIS MONTH'S ELECTRICITY BILL?"),
    [("L", "Tagihan listrik naik dua puluh persen bulan ini.", "The electricity bill rose twenty percent this month.", "s"),
     ("R", "Bukan aku, Yah. Aku sudah matikan lampu kamar.", "Not me, Dad. I turned off my room light.", "c"),
     ("L", "Coba kita keliling rumah.", "Let's walk around the house.", "c"),
     ("R", "Yah, TV di ruang tamu masih menyala.", "Dad, the living room TV is still on.", "q"),
     ("L", "Charger juga masih tertancap. Wah.", "The charger is still plugged in too. Wow.", "t"),
     ("R", "Kita cabut bareng tiap malam, ya.", "Let's unplug together every night.", "h")]))

# ------------------------------------------------------------------ uplifting
_reg(_sc(
    "kebaikan_kecil_di_jalan", "uplifting", "Kebaikan Kecil di Jalan", "A Small Kindness On The Road",
    "Ban bocor, hujan mulai turun, dan seorang tukang tambal membantu tanpa dibayar. Kebaikan menjalar lewat tangan-tangan kecil.",
    "Ban bocor di jalan sepi, lalu seseorang berhenti.",
    "Satu lilin menyalakan lilin lain tanpa kehilangan cahayanya.",
    "Kebaikan kecil tidak mengurangi apa pun dari pemberinya dan menyalakan sesuatu di penerimanya.",
    "living_world",
    [(8, "Ban bocor, hujan gerimis, jalan sepi"), (10, "Tukang tambal berhenti dengan peralatannya"),
     (10, "Selesai dalam sepuluh menit, tak mau dibayar"), (9, "Pengendara menyelipkan uang dan teh"),
     (9, "Kemudian ia menolong orang lain")],
    ("cast.delivery_rider", "cast.shop_owner_warm"), ["city_street_crosswalk", "rainy_bus_stop_night"],
    ["rainy_dusk", "late_afternoon_slant", "golden_hour"],
    [("vehicle.motor_bebek", 110, 965, 0.8), ("street.motor_parking_row", 590, 965, 0.8), ("prop.umbrella", 580, 965, 0.8),
     ("street.warung_kiosk_front", 590, 965, 0.8)],
    ["rain_streaks_with_splashes", "heart_pop", "sparkle_twinkles"], ["transfer_success_receipt"],
    ["follow_lead", "slow_push_in"], ["trans.soft_radial_wipe"], "grand_pull_back",
    ["motorbike_pass_by", "rain_on_roof_tin", "pouring_water"],
    "hangat, piano lembut", "kebaikan kecil menolong tukang tambal ban kindness help uplifting hujan gotong royong jalan",
    "Seorang tukang tambal membantu pengendara yang ban motornya bocor dan kebaikan itu terus berpindah tangan.",
    ("KEBAIKAN KECIL APA YANG PERNAH KAMU TERIMA?", "WHAT SMALL KINDNESS HAVE YOU RECEIVED?"),
    [("L", "Ban motorku bocor, mana hujan lagi.", "My motorbike tire is flat and it's raining.", "s"),
     ("R", "Sini, Mas, saya bantu tambal.", "Here, let me patch it for you.", "h"),
     ("L", "Nggak ada bengkel dekat sini, Pak.", "There's no workshop around here.", "s"),
     ("R", "Sepuluh menit selesai, sambil neduh.", "Ten minutes and it's done, while we shelter.", "c"),
     ("L", "Berapa, Pak? Ini ada teh juga.", "How much, sir? Here's some tea too.", "q"),
     ("R", "Teh saja cukup. Giliran Mas bantu orang lain nanti.", "Tea is enough. Next time you help someone.", "h")]))

_reg(_sc(
    "pulang_kampung_selamanya", "uplifting", "Pulang Kampung Membangun Warung", "Returning To Build A Village Shop",
    "Setelah sepuluh tahun di kota, seorang karyawan memutuskan pulang untuk membuka warung bersama ibunya.",
    "Sepuluh tahun di kota, dan aku mau pulang.",
    "Pohon yang pindah tanah dan kembali berakar di tanah asal.",
    "Pulang bukan kalah; kadang itu cara menanam apa yang sudah dipelajari di tempat yang membutuhkan.",
    "living_world",
    [(8, "Stasiun kecil, bau tanah sehabis hujan"), (10, "Ibu di teras, warung kecil sepi"),
     (10, "Rencana membuka kopi dan gorengan modern"), (9, "Tetangga ikut membantu mengecat"),
     (9, "Hari pertama warung buka, lampu menyala")],
    ("cast.young_entrepreneur", "cast.farmer_woman"), ["riverside_rice_terraces", "farm_field_golden_hour"],
    ["golden_dawn", "golden_hour", "warm_afternoon"],
    [("street.warung_kiosk_front", 590, 965, 0.9), ("nature.coconut_palm", 110, 965, 0.9), ("food.kopi_tubruk_glass", 580, 965, 0.8),
     ("nature.rice_plants_row", 360, 965, 0.8)],
    ["sparkle_twinkles", "growth_sprout_burst", "confetti_burst"], ["big_number_counter", "lower_third_name_role"],
    ["pan_reveal", "crane_up"], ["trans.slide_push_up"], "grand_pull_back",
    ["birds_morning", "frying_sizzle", "spoon_on_plate_clink", "cicadas_evening"],
    "hangat, harapan naik", "pulang kampung desa warung usaha kembali ke desa homecoming village return business ibu",
    "Seorang perantau memutuskan pulang membuka warung bersama ibunya dan warga kampung ikut membantu.",
    ("KAMU INGIN PULANG KE MANA SUATU HARI?", "WHERE DO YOU WANT TO RETURN TO ONE DAY?"),
    [("L", "Bu, aku mau pulang. Aku mau buka warung di sini.", "Mom, I'm coming home. I want to open a shop here.", "h"),
     ("R", "Kenapa? Kerjamu di kota enak, kan?", "Why? Your city job is good, isn't it?", "q"),
     ("L", "Enak, tapi aku selalu merasa nggak pulang.", "It's good, but I never feel at home.", "s"),
     ("R", "Warung ini sepi, Nak. Sudah dua tahun.", "This shop is quiet, dear. Two years now.", "s"),
     ("L", "Aku bawa ide: kopi, gorengan, dan wifi gratis.", "I'm bringing ideas: coffee, fritters, and free wifi.", "c"),
     ("R", "Kalau begitu Ibu yang goreng, kamu yang kopi.", "Then I'll fry, you make the coffee.", "h")]))

_reg(_sc(
    "mimpi_yang_tertunda", "uplifting", "Mimpi yang Tertunda", "The Deferred Dream",
    "Gitar di lemari, kuas di laci, dan buku catatan yang berdebu. Seseorang mengambil satu mimpi lama dan memainkannya lima menit.",
    "Gitar itu sudah tujuh tahun di lemari.",
    "Biji di saku jaket lama yang menunggu tanah dan hujan.",
    "Mimpi lama tidak perlu dikejar sekaligus; lima menit hari ini cukup untuk membuktikan ia masih hidup.",
    "living_world",
    [(8, "Membuka lemari, gitar tertutup debu"), (10, "Senar putus, jari kaku, nada fals"),
     (10, "Anak kecil bertepuk tangan mendengarnya"), (9, "Menetapkan lima menit setiap malam"),
     (9, "Bulan depan, lagu pertama selesai")],
    ("cast.office_manager_sharp", "cast.kid_curious_girl"), ["bedroom_midnight", "music_stage_backstage"],
    ["cozy_lamp_night", "warm_afternoon", "golden_hour"],
    [("prop.guitar_acoustic", 110, 965, 0.9), ("furniture.wardrobe_lemari", 590, 965, 0.8), ("prop.photo_frame", 580, 965, 0.8),
     ("prop.candle_flame", 360, 965, 0.8)],
    ["music_notes_float", "floating_dust_motes", "sparkle_twinkles"], ["music_player_mini", "calendar_month_highlight"],
    ["slow_push_in", "crane_up"], ["trans.film_burn_warm"], "intimate_push_in",
    ["door_open_creak", "clock_tick_loop", "gecko_cicak_chirp"],
    "gitar akustik lembut", "mimpi tertunda gitar musik hobi dream deferred guitar passion hidup impian kembali",
    "Seorang pekerja mengambil gitarnya yang tujuh tahun disimpan dan memberinya lima menit tiap malam.",
    ("MIMPI APA YANG MASIH TERSIMPAN DI LEMARIMU?", "WHICH DREAM IS STILL IN YOUR CLOSET?"),
    [("R", "Ayah, itu gitar siapa? Ada debunya.", "Dad, whose guitar is that? It's dusty.", "q"),
     ("L", "Punya Ayah dulu. Tujuh tahun nggak disentuh.", "Mine, long ago. Untouched for seven years.", "s"),
     ("R", "Mainkan dong, aku mau dengar.", "Play it, I want to hear.", "h"),
     ("L", "Jari Ayah kaku. Nadanya fals.", "My fingers are stiff. It sounds off.", "s"),
     ("R", "Nggak apa-apa, aku tetap suka.", "That's okay, I still like it.", "h"),
     ("L", "Baik. Lima menit tiap malam, ya.", "Okay. Five minutes every night.", "h")]))


# ------------------------------------------------------------------ selftest
_FOLEY_FALLBACK = (
    "door_open_creak door_knock keys_jingle footsteps_tile footsteps_slippers kettle_boil_whistle frying_sizzle "
    "spoon_on_plate_clink pouring_water fan_whirr_loop clock_tick_loop gecko_cicak_chirp keyboard_typing "
    "phone_vibrate notification_soft_chime message_send_whoosh paper_page_turn coin_drop rain_on_roof_tin "
    "thunder_far birds_morning cicadas_evening motorbike_pass_by angkot_horn_short street_vendor_bowl_ting "
    "crowd_market_murmur ocean_waves_shore mosquito_buzz"
).split()
_DRAWABLE = ("prop", "creature", "vehicle", "street", "nature", "food", "furniture")
_MODES = ("living_world", "vertical_arena", "parallel_contrast")


def _known_names():
    """kind -> set of full and short names, from the live library modules (foley falls back to a fixed list)."""
    known = {}

    def add(kind, names):
        known.setdefault(kind, set()).update({n for n in names} | {n.split(".", 1)[-1] for n in names})

    try:
        import catalog
        mods, builtin = catalog.LIBRARY_MODULES, catalog._builtin_sections()
    except Exception:
        return None
    for sec in builtin:
        add(sec["kind"], [it["name"] for it in sec["items"]])
    for kind, mod_name, _ in mods:
        if kind == "scenario":
            continue
        try:
            add(kind, [it["name"] for it in importlib.import_module(mod_name).list_items()])
        except Exception:
            if kind == "foley":
                add("foley", ["foley." + n for n in _FOLEY_FALLBACK])
            else:
                return None
    return known


def _check_names(story, known):
    """Equivalent of catalog.validate_story_names against a precomputed name table."""
    rooms = known.get("interior", set()) | known.get("location", set())
    worlds = known.get("outdoor", set()) | known.get("location", set())
    trans = known.get("transition_builtin", set()) | known.get("transition", set()) | {"warm_light_leak"}
    casts = known.get("cast", set()) | known.get("cast_builtin", set())
    drawable = set().union(*(known.get(k, set()) for k in _DRAWABLE))
    acts = known.get("daily_action", set()) | known.get("action_cycle", set())
    errs = []
    for side, ch in story["characters"].items():
        if str(ch["preset"]) not in casts:
            errs.append(f"characters.{side}.preset {ch['preset']}")
    for i, sc in enumerate(story["scenes"]):
        if "room" in sc and sc["room"] not in rooms:
            errs.append(f"scenes[{i}].room {sc['room']}")
        if "world" in sc and sc["world"] not in worlds:
            errs.append(f"scenes[{i}].world {sc['world']}")
        if sc.get("mood") not in known.get("mood", set()):
            errs.append(f"scenes[{i}].mood {sc.get('mood')}")
        if sc.get("angle") not in known.get("camera_angle", set()):
            errs.append(f"scenes[{i}].angle {sc.get('angle')}")
        if "transition_in" in sc and sc["transition_in"]["kind"] not in trans:
            errs.append(f"scenes[{i}].transition_in {sc['transition_in']['kind']}")
        if "ending_style" in sc and sc["ending_style"] not in known.get("ending", set()):
            errs.append(f"scenes[{i}].ending_style {sc['ending_style']}")
        errs += [f"scenes[{i}].camera {m['name']}" for m in sc["camera_moves"] if m["name"] not in known.get("camera_move", set())]
        errs += [f"scenes[{i}].fx {f['name']}" for f in sc["fx_cues"] if f["name"] not in known.get("fx", set())]
        errs += [f"scenes[{i}].ui {u['name']}" for u in sc["ui_cues"] if u["name"] not in known.get("ui", set())]
        for p in sc["set_props"]:
            if p.get("action"):
                if p["action"] not in acts or p["name"] not in casts:
                    errs.append(f"scenes[{i}].extra {p['name']}/{p['action']}")
            elif p["name"] not in drawable:
                errs.append(f"scenes[{i}].set_props {p['name']}")
    errs += [f"foley {f['name']}" for f in story["foley_cues"] if f["name"] not in known.get("foley", set())]
    return errs


def _check_scenario_refs(s, known):
    errs = []
    casts = known.get("cast", set()) | known.get("cast_builtin", set())
    places = known.get("interior", set()) | known.get("outdoor", set()) | known.get("location", set())
    trans = known.get("transition_builtin", set()) | known.get("transition", set())
    drawable = set().union(*(known.get(k, set()) for k in _DRAWABLE))
    acts = known.get("daily_action", set()) | known.get("action_cycle", set())
    pools = ((s["cast"]["left"], casts), (s["cast"]["right"], casts))
    errs += [f"cast {n}" for n, pool in pools if n not in pool]
    errs += [f"arena_cast {n}" for n in s["cast"].get("arena_cast", []) if n not in casts]
    errs += [f"location {n}" for n in s["locations"] if n not in places]
    errs += [f"mood {n}" for n in s["mood_arc"] if n not in known["mood"]]
    errs += [f"fx {n}" for n in s["fx"] if n not in known["fx"]]
    errs += [f"ui {n}" for n in s["ui"] if n not in known["ui"]]
    errs += [f"camera {n}" for n in s["camera"] if n not in known["camera_move"]]
    errs += [f"transition {n}" for n in s["transitions"] if n not in trans]
    errs += [f"ending {s['ending_style']}"] if s["ending_style"] not in known["ending"] else []
    errs += [f"foley {n}" for n in s["foley"] if n not in known["foley"]]
    for p in s["set_props"]:
        if p.get("action"):
            if p["action"] not in acts or p["name"] not in casts:
                errs.append(f"extra {p['name']}/{p['action']}")
        elif p["name"] not in drawable:
            errs.append(f"set_prop {p['name']}")
    if s.get("arena") and s["arena"] not in known["arena"]:
        errs.append(f"arena {s['arena']}")
    return errs


def run_selftest():
    """Checks every scenario's fields, names, skeletons (id + en) and library-wide coverage."""
    failures = []
    known = _known_names()
    if known is None:
        failures.append("name tables unavailable (catalog or a library module failed to import)")
    combos, domains = {}, set()
    for name, s in LIBRARY.items():
        miss = [f for f in _FIELDS if f not in s]
        if miss:
            failures.append(f"{name}: missing fields {miss}")
            continue
        domains.add(s["domain"])
        hook = s["hook_line"]
        if not hook.isascii() or len(hook.split()) > 12:
            failures.append(f"{name}: hook_line must be ASCII and <= 12 words")
        total = sum(b["s"] for b in s["beats"])
        if not 30 <= total <= 50 or not 4 <= len(s["beats"]) <= 6:
            failures.append(f"{name}: beats {len(s['beats'])} / {total}s outside 4-6 beats, 30-50s")
        if s["recommended_mode"] not in _MODES:
            failures.append(f"{name}: bad recommended_mode")
        if s["recommended_mode"] == "vertical_arena" and (len(s["cast"].get("arena_cast", [])) != 4 or not s.get("arena")):
            failures.append(f"{name}: vertical_arena needs 4 cast and an arena")
        if not 6 <= len(s["dialogue"]) <= 10:
            failures.append(f"{name}: dialogue must have 6-10 lines")
        for ln in s["dialogue"]:
            for lang in LANGS:
                txt = ln[lang]
                if not txt.isascii() or len(txt.split()) > 11 or len(txt) > 68:
                    failures.append(f"{name}: {lang} line too long or non-ASCII: {txt!r}")
        for k in ("logline", "metaphor", "insight", "desc", "title_id", "title_en"):
            if not s[k].isascii():
                failures.append(f"{name}: {k} not ASCII")
        for loc in s["locations"]:
            combos[(loc, s["cast"]["left"], s["cast"]["right"])] = combos.get((loc, s["cast"]["left"], s["cast"]["right"]), 0) + 1
        if known is not None:
            failures += [f"{name}: {e}" for e in _check_scenario_refs(s, known)]
        for lang in LANGS:
            try:
                a = build_story_skeleton(name, lang)
                if json.dumps(a, sort_keys=True) != json.dumps(build_story_skeleton(name, lang), sort_keys=True):
                    failures.append(f"{name}/{lang}: skeleton not deterministic")
                json.dumps(a)
                if known is not None:
                    failures += [f"{name}/{lang}: {e}" for e in _check_names(a, known)]
                if s["recommended_mode"] != "living_world" and "notes" not in a:
                    failures.append(f"{name}/{lang}: missing notes")
                gaps = [b["t0"] - x["t0"] for x, b in zip(a["lines"], a["lines"][1:])]
                if gaps and min(gaps) < 3.5:
                    failures.append(f"{name}/{lang}: dialogue lines too close ({min(gaps):.2f}s)")
            except Exception as e:  # noqa: BLE001
                failures.append(f"{name}/{lang}: skeleton failed: {e!r}")
        try:
            import catalog
            errs = catalog.validate_story_names(build_story_skeleton(name, "id"))
            failures += [f"{name}: catalog {e}" for e in errs]
        except Exception:
            pass  # catalog needs every library module; the local check above covers the same rules
    if len(LIBRARY) < 48:
        failures.append(f"only {len(LIBRARY)} scenarios (need >= 48)")
    if len(domains) < 12:
        failures.append(f"only {len(domains)} domains (need >= 12)")
    failures += [f"combo {c} used {n}x" for c, n in combos.items() if n > 2]
    if not suggest_scenarios("macet ojek", 3) or not suggest_scenarios(["paylater"], 1):
        failures.append("suggest_scenarios returned nothing for known keywords")
    json.dumps(list_items())
    return {"ok": not failures, "count": len(LIBRARY), "domains": len(domains), "failures": failures}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Real-life scenario bank -> story.json skeletons")
    ap.add_argument("--list", action="store_true", help="print scenario names with their domain and title")
    ap.add_argument("--suggest", metavar="KEYWORDS", help="rank scenarios for free-text keywords, e.g. 'ojek macet'")
    ap.add_argument("--skeleton", metavar="NAME", help="write a complete living_world story.json for NAME")
    ap.add_argument("--lang", default="id", choices=sorted(LANGS))
    ap.add_argument("--out", metavar="STORY_JSON", help="output path for --skeleton (default: print to stdout)")
    args = ap.parse_args()
    if args.list:
        for n, s in sorted(LIBRARY.items()):
            print(f"{n:48s} {s['domain']:12s} {s['title_id']}")
    elif args.suggest:
        for s in suggest_scenarios(args.suggest, 8):
            print(f"{s['name']:48s} {s['domain']:12s} {s['title_id']}")
    elif args.skeleton:
        story = build_story_skeleton(args.skeleton, lang=args.lang)
        text = json.dumps(story, indent=2, ensure_ascii=False)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
            print("WROTE", args.out)
        else:
            print(text)
    else:
        print(json.dumps(run_selftest(), indent=2))
