#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
cast_library.py — ready-to-cast characters for mini-drama episodes (namespace "cast.").

Each entry is a complete `custom_preset` dict for `studio_interior_rig.draw_studio_character` with a
personality-coded colour story, a role, an age band and a diverse skin-tone / attire mix. Every preset is
registered with style_dna as a "character" component and passes `audit_component`.

Public API: LIBRARY, list_items(), run_selftest(), get_cast_preset(name), suggest_cast(keywords, n),
CAST_PAIRINGS, audit_cast_variety().
"""
import cairo

import kurzgesagt_lighting as kl
import style_dna as sd
import studio_interior_rig as rig

LIBRARY: dict = {}

# Skin tone ramps (base, shade) from porcelain to deep ebony — shade is a warm, darker version of the base.
SKIN = {
    "porcelain": ("#FFE1C6", "#E6B08A"), "light": ("#F7D0B0", "#D9A682"), "wheat": ("#F0C39E", "#D49E76"),
    "tan": ("#E8B490", "#C68F6B"), "golden": ("#D99B72", "#B57850"), "caramel": ("#C98E68", "#A36B49"),
    "brown": ("#B97C56", "#945D3B"), "deep": ("#8D5A3C", "#6B412A"), "ebony": ("#6B4330", "#4E2E20"),
}

HAIR = {
    "black": "#1E1B2E", "espresso": "#2B1B17", "brown": "#4A2C22", "chestnut": "#6B3F2A", "auburn": "#8A3F28",
    "blond": "#C9A24A", "grey": "#94A3B8", "white": "#E2E8F0", "charcoal": "#334155", "ink_blue": "#1F2A44",
}


def _derive(shirt: str):
    base = kl.hex_rgb(shirt)
    dark = kl.lerp_rgb(base, (0.04, 0.05, 0.12), 0.34)
    cuff = kl.lerp_rgb(base, (0.04, 0.05, 0.12), 0.52)
    to_hex = lambda c: "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in c)  # noqa: E731
    return to_hex(dark), to_hex(cuff)


# name: (age, role, shirt, hair, hair_style, outfit, pants, shoe, skin, extras, tags, desc)
_SPECS = {
    "kid_curious_girl": ("kid", "murid SD", "#F5B841", "espresso", "twin_buns", "overalls", "#2C3E66", "#E0565B", "brown",
                         {"cuff": "#F8FAFC"}, ["kid", "curious", "student", "girl", "playful"],
                         "Anak perempuan SD yang rasa ingin tahunya besar, selalu bertanya 'kenapa?'."),
    "kid_sporty_boy": ("kid", "anak olahraga", "#EF4444", "black", "buzz_clean", "jersey", "#1F2937", "#F8FAFC", "tan",
                       {"cuff": "#F8FAFC"}, ["kid", "sporty", "energetic", "boy", "athlete"],
                       "Anak laki-laki lincah berseragam jersey merah, penuh energi dan tak bisa diam."),
    "kid_rain_explorer": ("kid", "penjelajah hujan", "#F5B841", "chestnut", "pixie_cut", "raincoat", "#38598B", "#E0565B", "porcelain",
                          {"headwear": "bucket_hat", "headwear_color": "#38BDF8"}, ["kid", "adventurous", "outdoor", "cheerful", "rain"],
                          "Anak berjas hujan kuning dan topi bucket biru, suka bermain genangan dan menjelajah."),
    "kid_shy_bookworm": ("kid", "murid pendiam", "#8B5CF6", "ink_blue", "pixie_cut", "cardigan", "#334155", "#F8FAFC", "wheat",
                         {"glasses": "round"}, ["kid", "shy", "bookish", "student", "quiet"],
                         "Anak pemalu berkacamata bulat yang lebih nyaman dengan buku daripada keramaian."),
    "teen_gamer": ("teen", "gamer SMA", "#6366F1", "black", "side_part_short", "hoodie", "#1F2937", "#F43F5E", "light",
                   {"glasses": "rect", "headwear": "headphones_over_ear", "headwear_color": "#334155"},
                   ["teen", "gamer", "tech", "introvert", "hoodie"],
                   "Remaja gamer berheadphone dan hoodie ungu; jago strategi, canggung di dunia nyata."),
    "teen_skater_girl": ("teen", "remaja skater", "#10B981", "espresso", "long_straight", "denim_jacket", "#1F2937", "#F43F5E", "caramel",
                         {"headwear": "baseball_cap", "headwear_color": "#EF4444"}, ["teen", "skater", "bold", "rebel", "girl", "sporty"],
                         "Remaja perempuan skater bertopi merah; berani, blak-blakan, tidak takut jatuh."),
    "teen_student_hijab": ("teen", "pelajar berhijab", "#0EA5E9", "charcoal", "side_part", "cardigan", "#1E293B", "#F8FAFC", "wheat",
                           {"headwear": "hijab_wrap", "headwear_color": "#F59E0B", "accessory": "none", "cuff": "#E0F2FE"},
                           ["teen", "student", "hijab", "diligent", "friendly", "girl"],
                           "Pelajar berhijab mustard yang rajin dan hangat, teman belajar yang bisa diandalkan."),
    "teen_bookish_boy": ("teen", "siswa teladan", "#14B8A6", "black", "undercut_quiff", "polo", "#334155", "#E2E8F0", "deep",
                         {"glasses": "round", "accessory": "backpack_straps", "acc_color": "#F59E0B"},
                         ["teen", "student", "smart", "ambitious", "boy", "backpack"],
                         "Siswa berkacamata dengan ransel kuning; ambisius dan selalu siap dengan jawaban."),
    "student_uni_girl": ("young_adult", "mahasiswi", "#F472B6", "chestnut", "wavy_bob", "denim_jacket", "#334155", "#F8FAFC", "light",
                         {"accessory": "backpack_straps", "acc_color": "#0EA5E9"}, ["young_adult", "student", "university", "social", "girl", "backpack"],
                         "Mahasiswi ceria dengan jaket denim dan ransel biru; sibuk organisasi dan tugas kelompok."),
    "student_coder_boy": ("young_adult", "mahasiswa informatika", "#0EA5E9", "espresso", "curly", "hoodie", "#1E293B", "#F59E0B", "tan",
                          {"glasses": "rect", "facial_hair": "stubble", "headwear": "beanie", "headwear_color": "#334155"},
                          ["young_adult", "student", "programmer", "tech", "nerd", "boy"],
                          "Mahasiswa informatika berberanie dengan janggut tipis, begadang demi debugging."),
    "young_programmer_woman": ("young_adult", "software engineer", "#8B5CF6", "black", "top_knot", "hoodie", "#1E293B", "#E2E8F0", "wheat",
                               {"glasses": "round", "accessory": "lanyard_badge", "acc_color": "#38BDF8"},
                               ["young_adult", "programmer", "tech", "focused", "woman", "office"],
                               "Programmer perempuan berkonde atas dengan lanyard biru; fokus, teliti, kopi nomor satu."),
    "young_entrepreneur": ("young_adult", "pendiri startup", "#1E293B", "espresso", "slicked_back", "blazer", "#0F172A", "#F8FAFC", "golden",
                           {"facial_hair": "short_beard", "cuff": "#F59E0B", "necktie": "#F59E0B"},
                           ["young_adult", "entrepreneur", "ambitious", "hustle", "business", "boy"],
                           "Pendiri startup berblazer gelap dengan aksen emas; ambisius, selalu terburu-buru."),
    "delivery_rider": ("adult", "kurir pengantar", "#10B981", "black", "buzz_clean", "bomber_jacket", "#1F2937", "#F59E0B", "caramel",
                       {"headwear": "baseball_cap", "headwear_color": "#10B981", "accessory": "crossbody_bag", "acc_color": "#F59E0B",
                        "cuff": "#F8FAFC"},
                       ["adult", "delivery", "rider", "hardworking", "hustle", "street"],
                       "Kurir bertas selempang dan topi hijau; kerja cepat, sabar menghadapi macet dan pelanggan."),
    "street_musician": ("young_adult", "pengamen kreatif", "#F43F5E", "espresso", "locs_tied", "denim_jacket", "#1F2937", "#F8FAFC", "ebony",
                        {"headwear": "bandana", "headwear_color": "#F5B841", "accessory": "earrings_small", "acc_color": "#FFD166"},
                        ["young_adult", "musician", "creative", "free_spirit", "street", "artist"],
                        "Musisi jalanan berlocs dan bandana kuning; bebas, hangat, bercerita lewat lagu."),
    "nurse_caring": ("adult", "perawat", "#22B89B", "chestnut", "bun", "scrubs", "#1F3B52", "#F8FAFC", "light",
                     {"accessory": "stethoscope", "acc_color": "#CBD5E1", "cuff": "#E0F2FE"},
                     ["adult", "nurse", "health", "caring", "calm", "woman", "hospital"],
                     "Perawat berseragam scrub toska dengan stetoskop; lembut, tenang, sigap saat darurat."),
    "doctor_calm": ("adult", "dokter umum", "#F1F5F9", "charcoal", "pixie_cut", "lab_coat", "#0F172A", "#334155", "tan",
                    {"accessory": "stethoscope", "acc_color": "#94A3B8", "glasses": "rect", "dark": "#CBD5E1", "cuff": "#0284C7"},
                    ["adult", "doctor", "health", "calm", "professional", "hospital"],
                    "Dokter berjas lab putih dan stetoskop; tenang, jelas, menenangkan pasien yang cemas."),
    "chef_energetic": ("adult", "kepala koki", "#F8FAFC", "espresso", "buzz_clean", "chef_coat", "#1F2937", "#1E293B", "golden",
                       {"headwear": "chef_hat", "headwear_color": "#F8FAFC", "facial_hair": "mustache", "dark": "#CBD5E1", "cuff": "#EF4444"},
                       ["adult", "chef", "kitchen", "energetic", "passionate", "food"],
                       "Kepala koki bertopi tinggi dan kumis tebal; bersemangat, tegas, perfeksionis soal rasa."),
    "chef_apprentice": ("young_adult", "koki magang", "#334155", "black", "ponytail", "apron", "#1E293B", "#F8FAFC", "wheat",
                        {"headwear": "bandana", "headwear_color": "#EF4444"}, ["young_adult", "chef", "apprentice", "kitchen", "eager", "woman", "food"],
                        "Koki magang berbandana merah dan celemek; gugup tapi bersemangat belajar resep."),
    "engineer_site": ("adult", "insinyur lapangan", "#F59E0B", "charcoal", "side_part_short", "puffer_vest", "#334155", "#78350F", "caramel",
                      {"headwear": "hard_hat", "headwear_color": "#F5B841", "facial_hair": "stubble", "cuff": "#F8FAFC"},
                      ["adult", "engineer", "construction", "practical", "diligent", "boy"],
                      "Insinyur lapangan berhelm kuning dan rompi oranye; praktis, teliti soal keselamatan."),
    "farmer_elder": ("elder", "petani senior", "#78716C", "white", "side_part_short", "overalls", "#2F4F6F", "#78350F", "deep",
                     {"headwear": "sun_hat", "headwear_color": "#F5D58A", "facial_hair": "full_beard", "facial_hair_color": "#E2E8F0",
                      "cuff": "#F8FAFC"},
                     ["elder", "farmer", "patient", "wise", "nature", "village", "boy"],
                     "Petani sepuh berjanggut putih dan topi jerami; sabar, bijak membaca musim."),
    "farmer_woman": ("adult", "petani perempuan", "#84CC16", "chestnut", "ponytail", "polo", "#4B5563", "#78350F", "brown",
                     {"headwear": "sun_hat", "headwear_color": "#F5D58A", "dark": "#4D7C0F", "cuff": "#F8FAFC"},
                     ["adult", "farmer", "hardworking", "nature", "village", "woman", "resilient"],
                     "Petani perempuan bertopi lebar dan kemeja hijau; tangguh, hangat, akrab dengan tanah."),
    "rescue_worker": ("adult", "petugas penyelamat", "#EF4444", "black", "buzz_clean", "raincoat", "#1F2937", "#1E293B", "ebony",
                      {"headwear": "hard_hat", "headwear_color": "#F8FAFC", "facial_hair": "stubble", "cuff": "#F5B841"},
                      ["adult", "firefighter", "rescue", "brave", "serious", "emergency", "boy"],
                      "Petugas penyelamat berjas reflektif merah dan helm putih; berani, tenang saat genting."),
    "teacher_warm": ("adult", "guru kelas", "#EC4899", "brown", "wavy_bob", "cardigan", "#334155", "#F8FAFC", "light",
                     {"glasses": "round", "accessory": "lanyard_badge", "acc_color": "#F59E0B", "cuff": "#9D174D"},
                     ["adult", "teacher", "warm", "patient", "school", "woman", "mentor"],
                     "Guru kelas berkardigan merah muda; sabar, hangat, selalu punya contoh yang mudah dipahami."),
    "teacher_strict": ("adult", "guru disiplin", "#1E293B", "black", "side_part_short", "blazer", "#0F172A", "#1E293B", "tan",
                       {"glasses": "rect", "facial_hair": "short_beard", "necktie": "#D93B58", "cuff": "#D93B58"},
                       ["adult", "teacher", "strict", "disciplined", "school", "boy", "serious"],
                       "Guru berblazer gelap dan dasi merah; disiplin, tegas, tapi diam-diam peduli."),
    "scientist_lab": ("adult", "ilmuwan riset", "#F1F5F9", "black", "afro_puff", "lab_coat", "#1E293B", "#38BDF8", "deep",
                      {"glasses": "round", "accessory": "earrings_small", "acc_color": "#FFD166", "dark": "#CBD5E1", "cuff": "#6366F1"},
                      ["adult", "scientist", "curious", "smart", "lab", "woman", "research"],
                      "Ilmuwan berambut afro dan jas lab; penasaran, analitis, antusias pada data."),
    "librarian_gentle": ("elder", "pustakawan", "#8B7355", "grey", "bun", "cardigan", "#4B5563", "#E2E8F0", "light",
                         {"glasses": "round", "scarf": "#D97706", "cuff": "#5E4B33"},
                         ["elder", "librarian", "gentle", "quiet", "books", "woman", "wise"],
                         "Pustakawan berambut kelabu dan syal oranye; lembut, hening, tahu semua rak buku."),
    "shop_owner_warm": ("adult", "pemilik warung", "#D97706", "espresso", "side_part_short", "apron", "#334155", "#1E293B", "golden",
                        {"headwear": "newsboy_cap", "headwear_color": "#78716C", "facial_hair": "mustache", "cuff": "#783B03"},
                        ["adult", "shop_owner", "friendly", "community", "market", "boy", "warm"],
                        "Pemilik warung bertopi pet dan celemek; ramah, hafal pelanggan dan harga langganan."),
    "office_manager_sharp": ("adult", "manajer kantor", "#0F766E", "ink_blue", "long_straight", "blazer", "#0F172A", "#1E293B", "wheat",
                             {"glasses": "rect", "accessory": "lanyard_badge", "acc_color": "#F59E0B", "cuff": "#F8FAFC"},
                             ["adult", "manager", "office", "sharp", "decisive", "woman", "professional"],
                             "Manajer berblazer teal dan lanyard; tajam, tegas mengambil keputusan, deadline selalu jelas."),
    "athlete_runner": ("young_adult", "pelari", "#F59E0B", "espresso", "ponytail", "jersey", "#111827", "#38BDF8", "caramel",
                       {"headwear": "headband", "headwear_color": "#EF4444", "cuff": "#F8FAFC"},
                       ["young_adult", "athlete", "runner", "disciplined", "sporty", "woman", "energetic"],
                       "Pelari berikat kepala merah; disiplin, tahan banting, mengejar rekor pribadi."),
    "athlete_basketball": ("young_adult", "pemain basket", "#6D28D9", "black", "buzz_clean", "varsity_jacket", "#111827", "#F5B841", "ebony",
                           {"cuff": "#F5B841"}, ["young_adult", "athlete", "basketball", "confident", "team", "boy", "sporty"],
                           "Pemain basket berjaket varsity ungu-emas; percaya diri, jiwa tim, motivator di lapangan."),
    "elder_grandma_hijab": ("elder", "nenek berhijab", "#9A4E04", "grey", "side_part", "kurta", "#4B5563", "#E2E8F0", "wheat",
                            {"headwear": "hijab_wrap", "headwear_color": "#0D7D72", "glasses": "round", "cuff": "#F5D58A"},
                            ["elder", "grandma", "hijab", "wise", "warm", "woman", "family"],
                            "Nenek berhijab toska dan kurta cokelat; penyayang, bijak, resep dan petuahnya turun-temurun."),
    "elder_grandpa_storyteller": ("elder", "kakek pendongeng", "#6B7280", "white", "side_part_short", "cardigan", "#374151", "#78350F", "caramel",
                                  {"headwear": "newsboy_cap", "headwear_color": "#A16207", "facial_hair": "full_beard",
                                   "facial_hair_color": "#F1F5F9", "glasses": "round", "cuff": "#374151"},
                                  ["elder", "grandpa", "storyteller", "wise", "warm", "boy", "mentor"],
                                  "Kakek berjanggut putih dan kacamata bulat; pendongeng yang selalu punya kisah untuk setiap masalah."),
    "dad_casual": ("adult", "ayah santai", "#3B82F6", "brown", "side_part_short", "polo", "#374151", "#E2E8F0", "light",
                   {"facial_hair": "stubble", "cuff": "#F8FAFC"}, ["adult", "dad", "family", "casual", "relaxed", "boy", "parent"],
                   "Ayah berpolo biru dengan jenggot tipis; santai, humoris, pelan-pelan belajar jadi ayah."),
    "mom_busy": ("adult", "ibu sibuk", "#F97316", "black", "top_knot", "hoodie", "#1F2937", "#F8FAFC", "tan",
                 {"accessory": "crossbody_bag", "acc_color": "#0EA5E9"}, ["adult", "mom", "family", "busy", "multitasker", "woman", "parent"],
                 "Ibu berhoodie oranye dengan tas selempang; serba bisa, selalu mengatur segalanya sekaligus."),
    "festival_kurta_man": ("adult", "pria kurta", "#14B8A6", "black", "slicked_back", "kurta", "#F1F5F9", "#78350F", "brown",
                           {"facial_hair": "short_beard", "cuff": "#F5D58A"}, ["adult", "festival", "cultural", "friendly", "boy", "kurta"],
                           "Pria berkurta toska dan celana putih; ramah, bangga akan budaya dan perayaan keluarga."),
    "creative_photographer": ("young_adult", "fotografer lepas", "#E11D48", "ink_blue", "locs_tied", "overalls", "#334155", "#F8FAFC", "deep",
                              {"accessory": "crossbody_bag", "acc_color": "#F5B841", "headwear": "bucket_hat", "headwear_color": "#F5B841",
                               "cuff": "#F8FAFC"},
                              ["young_adult", "photographer", "creative", "artist", "free_spirit", "woman"],
                              "Fotografer lepas berbucket hat dan tas kamera; kreatif, peka cahaya, mudah terpesona."),
    "gym_trainer": ("adult", "pelatih kebugaran", "#0EA5E9", "chestnut", "pixie_cut", "jersey", "#111827", "#F43F5E", "porcelain",
                    {"headwear": "headband", "headwear_color": "#F8FAFC", "cuff": "#F8FAFC"},
                    ["adult", "trainer", "athlete", "motivator", "energetic", "woman", "sporty"],
                    "Pelatih kebugaran berikat kepala putih; motivator, positif, percaya konsistensi kecil."),
    "anxious_planner": ("young_adult", "perencana cemas", "#EF4444", "chestnut", "side_part_short", "polo", "#1F2937", "#F8FAFC", "wheat",
                        {"glasses": "rect", "accessory": "lanyard_badge", "acc_color": "#F59E0B", "dark": "#7F1D1D", "cuff": "#F8FAFC"},
                        ["young_adult", "anxious", "planner", "stressed", "perfectionist", "boy", "office", "protagonist"],
                        "Perencana berpolo merah dan lanyard; cemas, perfeksionis, jadwalnya selalu penuh."),
    "calm_mentor": ("adult", "mentor tenang", "#22B89B", "grey", "wavy_bob", "kurta", "#1F3B52", "#E2E8F0", "caramel",
                    {"glasses": "round", "facial_hair": "full_beard", "facial_hair_color": "#CBD5E1", "cuff": "#F5D58A"},
                    ["adult", "calm", "mentor", "wise", "patient", "boy", "teacher"],
                    "Mentor berkurta toska dan janggut kelabu; tenang, sabar, memberi ruang untuk bernapas."),
}

# Recommended two-person contrasts for mini-dramas: (name_a, name_b) -> story note.
CAST_PAIRINGS = {
    "anxious_vs_calm": {"a": "cast.anxious_planner", "b": "cast.calm_mentor",
                        "note": "Merah panas vs toska teduh: kepanikan bertemu ketenangan."},
    "hustle_vs_patience": {"a": "cast.young_entrepreneur", "b": "cast.farmer_elder",
                           "note": "Serba cepat vs sabar menunggu musim panen."},
    "gamer_vs_discipline": {"a": "cast.teen_gamer", "b": "cast.teacher_strict",
                            "note": "Santai ungu vs disiplin gelap; konflik gaya belajar."},
    "curiosity_vs_wisdom": {"a": "cast.kid_curious_girl", "b": "cast.elder_grandma_hijab",
                            "note": "Pertanyaan tanpa henti dijawab dengan cerita hangat."},
    "rush_vs_roots": {"a": "cast.delivery_rider", "b": "cast.shop_owner_warm",
                      "note": "Pengantar terburu-buru bertemu pemilik warung yang tak pernah terburu."},
    "precision_vs_wonder": {"a": "cast.scientist_lab", "b": "cast.creative_photographer",
                            "note": "Data dingin vs rasa takjub; dua cara melihat dunia."},
    "shy_vs_social": {"a": "cast.kid_shy_bookworm", "b": "cast.kid_sporty_boy",
                      "note": "Anak pendiam dan anak lincah belajar saling melengkapi."},
}


def _build_preset(name: str) -> dict:
    age, role, shirt, hair, style, outfit, pants, shoe, skin, extras, _tags, _desc = _SPECS[name]
    dark, cuff = _derive(shirt)
    preset = {
        "shirt": shirt, "dark": dark, "cuff": cuff, "hair": HAIR[hair], "hair_style": style, "pants": pants, "shoe": shoe,
        "skin": SKIN[skin][0], "skin_shade": SKIN[skin][1], "outfit": outfit,
    }
    preset.update(extras)
    return preset


def _make_draw(preset: dict):
    def draw(ctx, x, y, t=0.0, scale=0.9, expr="neutral", action="idle", facing=1, **kw):
        ground = y + 135.0 * scale / 0.9
        rig.draw_studio_character(ctx, x, ground, "cast", action, expr, t, (t * 0.5) % 1.0,
                                  facing=facing, scale=scale, custom_preset=preset, **kw)
    return draw


def _register_all():
    for name, spec in _SPECS.items():
        full = "cast." + name
        preset = _build_preset(name)
        tags = list(spec[10]) + ["cast"]
        draw = _make_draw(preset)
        LIBRARY[full] = {"fn": draw, "kind": "cast", "params": dict(preset), "tags": tags, "desc": spec[11]}
        sd.register_component(full, layer="character", box=(240, 300), tags=tuple(tags),
                              sample_kwargs={"t": 0.4, "scale": 0.9})(draw)


_register_all()


def get_cast_preset(name: str) -> dict:
    """Returns an independent copy of a preset; accepts 'barista_x' or 'cast.barista_x'."""
    key = name if name.startswith("cast.") else "cast." + name
    return dict(LIBRARY[key]["params"])


def suggest_cast(role_keywords: list, n: int = 2) -> list:
    """Ranks presets by tag/description keyword overlap (ties broken by name) and returns the top `n` names."""
    words = [w.lower().strip() for w in role_keywords if w and w.strip()]
    scored = []
    for name, item in LIBRARY.items():
        tags = set(item["tags"])
        desc = item["desc"].lower()
        score = sum(2 for w in words if w in tags) + sum(1 for w in words if w in desc or any(w in tg for tg in tags))
        if score:
            scored.append((-score, name))
    scored.sort()
    return [name for _, name in scored[:n]]


def audit_cast_variety() -> dict:
    """No two presets may share (shirt, hair, hair_style, outfit); skin tones must span >= 6 distinct values."""
    combos, dupes = {}, []
    for name, item in LIBRARY.items():
        p = item["params"]
        key = (p["shirt"], p["hair"], p["hair_style"], p["outfit"])
        if key in combos:
            dupes.append((combos[key], name))
        combos[key] = name
    skins = {item["params"]["skin"] for item in LIBRARY.values()}
    styles = {item["params"]["hair_style"] for item in LIBRARY.values()}
    problems = [f"duplicate look: {a} == {b}" for a, b in dupes]
    if len(skins) < 6:
        problems.append(f"only {len(skins)} skin tones")
    return {"ok": not problems, "count": len(LIBRARY), "skin_tones": len(skins), "hair_styles": len(styles),
            "problems": problems}


def list_items() -> list:
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"]}
            for n, v in sorted(LIBRARY.items())]


def run_selftest() -> dict:
    failures = []
    for name, item in LIBRARY.items():
        try:
            imgs = []
            for tt, ex, act in ((0.3, "neutral", "idle"), (1.2, "happy", "talk"), (2.4, "sad", "idle")):
                surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 240, 300)
                kw = {"mouth_open": 0.6} if act == "talk" else {}
                item["fn"](cairo.Context(surf), 120, 150, t=tt, expr=ex, action=act, **kw)
                surf.flush()
                imgs.append(bytes(surf.get_data()))
            if not any(imgs[1]):
                failures.append(f"{name}: draws nothing")
            surf2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 240, 300)
            item["fn"](cairo.Context(surf2), 120, 150, t=1.2, expr="happy", action="talk", mouth_open=0.6)
            surf2.flush()
            if bytes(surf2.get_data()) != imgs[1]:
                failures.append(f"{name}: non-deterministic")
            res = sd.audit_component(name)
            if not res["passed"]:
                failures.append(f"{name}: audit {res}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    var = audit_cast_variety()
    if not var["ok"]:
        failures.extend(var["problems"])
    for pid, pair in CAST_PAIRINGS.items():
        for side in ("a", "b"):
            if pair[side] not in LIBRARY:
                failures.append(f"pairing {pid}: unknown {pair[side]}")
    return {"ok": not failures, "count": len(LIBRARY), "failures": failures}
