#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
Daily Action Library — everyday-life pose cycles (kampung / kos / warung / pasar / kantor / kota) for background extras.

Each cycle is registered with action_pose_solver.register_action_cycle at import, so
`catalog.draw_set_item({"name": "cast.x", "action": "sweep_floor"})` and `draw(...)` below both work.
All cycles are ground-medium, IK legs and arms in world frame. Sitting actions express the seat through the pose itself
(hip lowered to y=-35, thighs forward, shins down): place a seat prop whose top is ~31 rig units (31*scale px) above the
ground contact, directly under the hip, i.e. at the character's x. Walk-style cycles step in place; move the extra's x
yourself if it should travel. Pose rig space: +x forward, +y down, sole y=0, standing hip y=-62.
"""
import math

import action_pose_solver as asp

W = asp.wave
N = 8
SEAT_TOP = 31.0

STAND = {"ax_b": [-12.0], "ax_f": [13.0], "ay_b": [asp.ANKLE_FLOOR_Y], "ay_f": [asp.ANKLE_FLOOR_Y],
         "foot_b": [0.0], "foot_f": [0.0]}
SIT = {"ax_b": [22.0], "ax_f": [31.0], "ay_b": [asp.ANKLE_FLOOR_Y], "ay_f": [asp.ANKLE_FLOOR_Y],
       "foot_b": [0.0], "foot_f": [0.0]}
SQUAT = {"ax_b": [-2.0], "ax_f": [14.0], "ay_b": [asp.ANKLE_FLOOR_Y], "ay_f": [asp.ANKLE_FLOOR_Y],
         "foot_b": [0.0], "foot_f": [0.0]}
CROUCH = {"ax_b": [4.0], "ax_f": [18.0], "ay_b": [asp.ANKLE_FLOOR_Y], "ay_f": [asp.ANKLE_FLOOR_Y],
          "foot_b": [0.0], "foot_f": [0.0]}


def step_legs(lift=9.0, swing=6.0, n=N):
    """Alternating march-in-place ankles: one step per leg per cycle."""
    fl = asp.ANKLE_FLOOR_Y
    out = {}
    for s, base, sh in (("b", -10.0, 0.0), ("f", 11.0, 0.5)):
        th = [math.tau * (i / n + sh + 0.25) for i in range(n)]
        out["ax_" + s] = [base - swing * math.cos(x) for x in th]
        out["ay_" + s] = [fl - lift * max(0.0, math.sin(x)) for x in th]
        out["foot_" + s] = [0.0]
    return out


def foot_tap(n=N):
    """Front foot taps the floor twice per cycle (impatient waiting)."""
    out = dict(STAND)
    out["ay_f"] = [asp.ANKLE_FLOOR_Y - (5.0 if i in (2, 6) else 0.0) for i in range(n)]
    out["foot_f"] = [(-14.0 if i in (2, 6) else 0.0) for i in range(n)]
    return out


def clap_pairs():
    """Hand x tracks for a clap: palms meet at phase 0 and 0.5, apart in between."""
    sep = [6.0 * (0.5 - 0.5 * math.cos(math.tau * 2 * i / N)) for i in range(N)]
    return {"hx_b": [24.0 + d for d in sep], "hx_f": [24.0 - d for d in sep]}



def arm_arc(side, pts):
    """Hand tracks swung around a shoulder (r units, screen angle in degrees) so IK never folds through the shoulder.
    pts: [(r, ang)] evenly spaced, or [(phase, r, ang)] uneven. Returns {"hx_<side>", "hy_<side>"} (hip-relative)."""
    sx, sy = (10.0, -48.0) if side == "b" else (-4.0, -48.0)
    uneven = len(pts[0]) == 3
    hx, hy = [], []
    for i, pt in enumerate(pts):
        ph, r, a = pt if uneven else (i / len(pts), pt[0], pt[1])
        x, y = sx + r * math.cos(math.radians(a)), sy + r * math.sin(math.radians(a))
        hx.append((ph, x))
        hy.append((ph, y))
    if not uneven:
        hx, hy = [v for _, v in hx], [v for _, v in hy]
    return {"hx_" + side: hx, "hy_" + side: hy}


def const(v):
    return [float(v)]


# name: (desc, tags, cycle_hz, sitting, props_hint, gestures, tracks)
# Hand targets (hx/hy) are offsets from the hip; shoulders sit about (2, -48) above it at lean 0.
SPECS = {}


def spec(name, desc, tags, hz, sitting, props, gest, tracks):
    SPECS[name] = (desc, tags, hz, sitting, props, gest, tracks)


# ------------------------------------------------------------------ home
spec("sweep_floor", "Menyapu lantai dengan sapu, badan agak membungkuk.",
     ["rumah", "bersih", "sapu", "pagi", "kerja_rumah"], 0.6, False, ["furniture.sapu_and_pengki"], ("grip", "grip"),
     {"lean": W(N, 10, 3, 0.25), "head": const(8), "hip_x": W(N, 0, 3, 0.0),
      "hx_b": W(N, 27, 6, 0.0), "hy_b": const(-26), "hx_f": W(N, 21, 6, 0.0), "hy_f": const(-22), **STAND})
spec("mop_floor", "Mengepel lantai dengan gerakan menyapu berulang.",
     ["rumah", "bersih", "pel", "kerja_rumah"], 0.5, False, ["furniture.sapu_and_pengki", "furniture.bathroom_bucket_gayung"], ("grip", "grip"),
     {"lean": W(N, 14, 3, 0.25), "head": const(10), "hip_x": W(N, 0, 4, 0.0),
      "hx_b": W(N, 26, 7, 0.0), "hy_b": W(N, -26, 2, 0.25), "hx_f": W(N, 20, 7, 0.0), "hy_f": W(N, -22, 2, 0.25), **STAND})
spec("wash_dishes", "Mencuci piring di bak cuci, kepala menunduk.",
     ["rumah", "dapur", "cuci", "kerja_rumah"], 0.7, False, ["furniture.kitchen_sink_with_tap", "furniture.dish_rack_rak_piring"], ("open", "open"),
     {"lean": const(8), "head": const(14),
      "hx_b": W(N, 24, 3, 0.0), "hy_b": W(N, -30, 3, 0.25), "hx_f": W(N, 26, 3, 0.5), "hy_f": W(N, -32, 3, 0.75), **STAND})
spec("cook_stir_wok", "Menumis di wajan, satu tangan mengaduk melingkar.",
     ["rumah", "dapur", "masak", "warung"], 0.8, False, ["furniture.gas_stove_with_pan", "furniture.gas_stove_with_pan"], ("grip", "grip"),
     {"lean": const(7), "head": const(8), "hip_x": W(N, 0, 1.5, 0.0),
      "hx_f": W(N, 30, 7, 0.0), "hy_f": W(N, -30, 5, 0.25), "hx_b": W(N, 24, 3, 0.5), "hy_b": W(N, -24, 3, 0.75), **STAND})
spec("chop_vegetables", "Mengiris sayur di talenan, pisau naik-turun cepat.",
     ["rumah", "dapur", "masak", "warung"], 0.7, False, ["food.tempe_tahu_plate", "food.tempe_tahu_plate"], ("grip", "grip"),
     {"lean": const(9), "head": const(14),
      "hx_f": const(28), "hy_f": W(12, -31, 7, 0.0, 3), "hx_b": W(12, 30, 1.5, 0.0, 3), "hy_b": const(-26), **STAND})
spec("hang_laundry", "Menjemur cucian, tangan meraih tali jemuran di atas.",
     ["rumah", "cuci", "jemur", "kerja_rumah"], 0.5, False, ["street.clothesline_with_laundry", "furniture.bathroom_bucket_gayung"], ("grip", "open"),
     {"lean": W(N, -4, 2, 0.0), "head": const(-10), "hip_y": W(N, -62, 1.5, 0.25),
      "hx_b": W(N, 14, 3, 0.0), "hy_b": W(N, -84, 3, 0.25), "hx_f": W(N, 14, 3, 0.5), "hy_f": W(N, -80, 4, 0.75), **STAND})
spec("fold_clothes", "Melipat baju di atas meja, tangan merapikan lipatan.",
     ["rumah", "baju", "lipat", "kerja_rumah"], 0.5, False, ["furniture.dining_table_set", "furniture.laundry_basket"], ("open", "open"),
     {"lean": const(10), "head": const(15),
      "hx_b": W(N, 26, 7, 0.0), "hy_b": W(N, -26, 4, 0.25), "hx_f": W(N, 26, 7, 0.5), "hy_f": W(N, -26, 4, 0.75), **STAND})
spec("iron_clothes", "Menyetrika baju, satu tangan mendorong setrika maju-mundur.",
     ["rumah", "baju", "setrika", "kerja_rumah"], 0.6, False, ["furniture.ironing_board_iron", "furniture.ironing_board_iron"], ("grip", "open"),
     {"lean": const(8), "head": const(14),
      "hx_f": W(N, 28, 8, 0.0), "hy_f": const(-27), "hx_b": W(N, 24, 2, 0.5), "hy_b": const(-22), **STAND})
spec("water_plants", "Menyiram tanaman dengan gembor, miring pelan.",
     ["rumah", "taman", "tanaman", "pagi"], 0.4, False, ["nature.flower_bed_mixed", "prop.potted_monstera"], ("grip", "open"),
     {"lean": W(N, 6, 1.5, 0.0), "head": const(10),
      "hx_f": const(30), "hy_f": W(N, -40, 4, 0.0), "hx_b": const(20), "hy_b": const(-28), **STAND})
spec("carry_groceries", "Menenteng dua kantong belanja di sisi badan sambil berjalan di tempat.",
     ["pasar", "belanja", "bawa", "jalan"], 0.8, False, ["food.fruit_basket_tropical", "food.fruit_basket_tropical"], ("grip", "grip"),
     {"lean": W(N, 3, 1, 0.0), "head": const(3), "hip_y": W(N, -62, 1.2, 0.0, 2),
      "hx_b": W(N, 8, 2, 0.0), "hy_b": const(-12), "hx_f": W(N, 12, 2, 0.5), "hy_f": const(-14), **step_legs(6, 5)})
spec("carry_galon_shoulder", "Memanggul galon air di bahu sambil berjalan di tempat.",
     ["rumah", "galon", "air", "bawa", "kos"], 0.7, False, ["furniture.water_dispenser_galon"], ("grip", "open"),
     {"lean": const(-4), "head": const(-3), "hip_y": W(N, -62, 1.2, 0.0, 2),
      "hx_f": const(14), "hy_f": const(-78), "hx_b": W(N, 6, 3, 0.0), "hy_b": const(-14), **step_legs(7, 5)})
spec("feed_cat_crouch", "Jongkok menaruh makanan untuk kucing.",
     ["rumah", "hewan", "kucing", "jongkok"], 0.4, False, ["creature.cat_sitting", "food.bakso_bowl"], ("open", "open"),
     {"lean": W(N, 25, 2, 0.0), "head": const(12), "hip_y": const(-34), "hip_x": const(-6),
      "hx_f": W(N, 30, 2, 0.0), "hy_f": W(N, -14, 2, 0.25), "hx_b": const(24), "hy_b": const(-14), **CROUCH})
spec("stretch_morning", "Bangun pagi dan merentangkan tangan ke atas.",
     ["rumah", "pagi", "bangun", "peregangan"], 0.3, False, ["furniture.bed_single_kos"], ("open", "open"),
     {"lean": [0, -3, -8, -10, -8, -4, 0, 0], "head": [0, -4, -12, -14, -12, -4, 0, 0],
      **arm_arc("b", [(34, 95), (36, 55), (38, 0), (38, -50), (38, -80), (38, -80), (36, -40), (34, 40)]),
      **arm_arc("f", [(34, 95), (36, 60), (38, 5), (38, -45), (38, -80), (38, -80), (36, -35), (34, 45)]), **STAND})
spec("yawn_stretch", "Menguap sambil satu tangan menutup mulut dan satu menggeliat.",
     ["rumah", "pagi", "ngantuk", "menguap"], 0.3, False, ["furniture.bed_single_kos", "prop.alarm_clock"], ("open", "open"),
     {"lean": [0, -2, -6, -6, -6, -2, 0, 0], "head": [4, 0, -10, -14, -10, 0, 4, 4], "hip_y": W(N, -62, 1.0, 0.0),
      **arm_arc("b", [(34, 95), (36, 55), (38, 0), (38, -50), (38, -80), (38, -50), (36, 0), (34, 55)]),
      **arm_arc("f", [(34, 95), (35, 50), (35, -10), (35, -55), (35, -59), (35, -55), (35, -10), (34, 55)]), **STAND})
spec("brush_teeth", "Menggosok gigi, tangan bolak-balik di depan mulut.",
     ["rumah", "pagi", "kamar_mandi", "gigi"], 0.9, False, ["furniture.bathroom_bucket_gayung", "food.water_galon_glass"], ("grip", "grip"),
     {"lean": const(3), "head": const(5),
      "hx_f": W(N, 16, 2.5, 0.0, 2), "hy_f": W(N, -76, 1.5, 0.25, 2), "hx_b": const(26), "hy_b": const(-38), **STAND})
spec("sit_slumped_sleep", "Tertidur sambil duduk, badan dan kepala terkulai.",
     ["tidur", "lelah", "duduk", "angkot", "bus", "ngantuk"], 0.25, True, ["street.bench_park", "furniture.plastic_chair_stack"],
     ("open", "open"),
     {"lean": W(N, 22, 2, 0.0), "head": W(N, 26, 3, 0.2), "hip_y": W(N, -35, 0.6, 0.1),
      "hx_b": const(22), "hy_b": const(-10), "hx_f": const(18), "hy_f": const(-9), **SIT})

# ------------------------------------------------------------------ work / study
spec("type_laptop_standing_desk", "Mengetik di laptop sambil berdiri di meja tinggi.",
     ["kerja", "kantor", "laptop", "ngetik"], 1.0, False, ["prop.laptop_open", "furniture.study_desk_with_drawer"], ("open", "open"),
     {"lean": const(6), "head": const(9),
      "hx_b": const(28), "hy_b": W(N, -34, 2.5, 0.0, 2), "hx_f": const(26), "hy_f": W(N, -34, 2.5, 0.5, 2), **STAND})
spec("write_notes_desk", "Menulis catatan di meja sambil duduk.",
     ["belajar", "sekolah", "kantor", "menulis", "duduk"], 0.6, True, ["furniture.study_desk_with_drawer", "prop.open_notebook_pen"],
     ("open", "grip"),
     {"lean": const(14), "head": const(18), "hip_y": const(-35),
      "hx_f": W(N, 28, 3, 0.0, 2), "hy_f": W(N, -18, 1.5, 0.25, 2), "hx_b": const(22), "hy_b": const(-18), **SIT})
spec("read_book_standing", "Membaca buku sambil berdiri, sesekali membalik halaman.",
     ["belajar", "baca", "buku", "perpustakaan"], 0.3, False, ["prop.stacked_books", "prop.open_notebook_pen"], ("open", "open"),
     {"lean": const(2), "head": const(16),
      "hx_b": const(22), "hy_b": const(-44), "hx_f": [22, 22, 22, 22, 26, 22, 22, 22], "hy_f": [-44, -44, -44, -50, -56, -46, -44, -44], **STAND})
spec("read_phone_scroll", "Menunduk melihat ponsel dan menggulir dengan jempol.",
     ["ponsel", "scroll", "santai", "nunggu", "kota"], 0.8, False, ["prop.smartphone_handheld"], ("open", "open"),
     {"lean": const(4), "head": const(22),
      "hx_f": const(26), "hy_f": W(N, -50, 2.5, 0.0, 2), "hx_b": const(22), "hy_b": const(-44), **STAND})
spec("phone_call_ear", "Menelepon dengan ponsel di telinga, kepala sedikit miring.",
     ["ponsel", "telepon", "kota", "ngobrol"], 0.4, False, ["prop.smartphone_handheld"], ("open", "open"),
     {"lean": W(N, 2, 1.5, 0.0), "head": W(N, 4, 3, 0.25), "hip_x": W(N, 0, 3, 0.0),
      "hx_f": W(N, 10, 1, 0.0), "hy_f": const(-80), "hx_b": const(14), "hy_b": const(-34), **STAND})
spec("take_selfie", "Berswafoto, tangan terulur ke depan dan kepala bergaya.",
     ["ponsel", "selfie", "foto", "santai"], 0.5, False, ["prop.smartphone_handheld"], ("open", "open"),
     {"lean": W(N, -2, 3, 0.0), "head": W(N, -6, 6, 0.25), "hip_x": W(N, 0, 2, 0.5),
      "hx_f": W(N, 24, 1.5, 0.0), "hy_f": W(N, -72, 2, 0.25), "hx_b": const(6), "hy_b": const(-24), **STAND})
spec("present_pointing", "Presentasi menunjuk papan, tangan lain menjelaskan.",
     ["presentasi", "kantor", "sekolah", "guru", "menjelaskan"], 0.4, False, [],
     ("open", "point"),
     {"lean": W(N, 2, 1.5, 0.0), "head": W(N, -2, 3, 0.25),
      "hx_f": [30, 31, 32, 31, 30, 28, 28, 29], "hy_f": [-64, -66, -66, -64, -60, -56, -58, -62],
      "hx_b": W(N, 22, 5, 0.25), "hy_b": W(N, -36, 5, 0.0), **STAND})
spec("carry_box_moving_house", "Mengangkat kardus besar saat pindahan, langkah berat di tempat.",
     ["pindahan", "kardus", "bawa", "angkat", "kos"], 0.6, False, ["prop.crate_wooden", "prop.crate_wooden"], ("grip", "grip"),
     {"lean": const(-6), "head": const(4), "hip_y": W(N, -61, 1.5, 0.0, 2),
      "hx_b": W(N, 30, 1, 0.0), "hy_b": const(-36), "hx_f": W(N, 28, 1, 0.1), "hy_f": const(-34), **step_legs(5, 4)})
spec("lift_heavy_squat", "Mengangkat beban dengan teknik benar: tekuk lutut, punggung lurus.",
     ["angkat", "beban", "gudang", "pindahan", "kerja"], 0.35, False, ["prop.crate_wooden", "prop.crate_wooden"], ("grip", "grip"),
     {"lean": [(0.0, 4), (0.2, 28), (0.4, 32), (0.7, 6), (0.85, -4)],
      "hip_y": [(0.0, -62), (0.2, -38), (0.4, -36), (0.7, -60), (0.85, -62)],
      "hip_x": [(0.0, 0), (0.2, -9), (0.4, -9), (0.7, -2), (0.85, 0)],
      "hx_b": [(0.0, 24), (0.2, 28), (0.4, 28), (0.7, 30), (0.85, 28)],
      "hy_b": [(0.0, -22), (0.2, -8), (0.4, -8), (0.7, -34), (0.85, -38)],
      "hx_f": [(0.0, 20), (0.2, 24), (0.4, 24), (0.7, 28), (0.85, 26)],
      "hy_f": [(0.0, -20), (0.2, -8), (0.4, -8), (0.7, -32), (0.85, -36)],
      "head": const(6), **STAND})
spec("wipe_sweat_tired", "Menyeka keringat di dahi, napas terengah.",
     ["lelah", "capek", "kerja", "panas", "sawah"], 0.5, False, ["prop.water_bottle", "prop.water_bottle"], ("open", "open"),
     {"lean": W(N, 12, 3, 0.0, 2), "head": W(N, 14, 3, 0.1, 2), "hip_y": W(N, -61, 1.2, 0.0, 2),
      "hx_f": W(N, 8, 5, 0.0, 2), "hy_f": const(-82), "hx_b": const(12), "hy_b": const(-22), **STAND})

# ------------------------------------------------------------------ outside / social
spec("wave_hello", "Melambai menyapa dengan satu tangan.",
     ["sapa", "salam", "ramah", "tetangga", "sosial"], 0.9, False, [], ("open", "open"),
     {"lean": const(-1), "head": W(N, 2, 2, 0.0), "hx_f": W(N, 14, 6, 0.0, 2), "hy_f": const(-80),
      "hx_b": const(8), "hy_b": const(-14), **STAND})
spec("wave_goodbye_both", "Melambai perpisahan dengan dua tangan.",
     ["sapa", "pamit", "perpisahan", "sosial"], 0.9, False, [], ("open", "open"),
     {"lean": const(-2), "head": W(N, 0, 3, 0.0),
      "hx_b": W(N, 16, 6, 0.0, 2), "hy_b": const(-82), "hx_f": W(N, 12, 6, 0.5, 2), "hy_f": const(-80), **STAND})
spec("handshake_reach", "Mengulurkan tangan untuk bersalaman.",
     ["salam", "sosial", "kenalan", "bisnis"], 0.35, False, [], ("open", "open"),
     {"lean": [0, 4, 6, 6, 6, 4, 2, 0], "head": [0, 3, 5, 5, 5, 3, 1, 0],
      "hx_f": [10, 24, 32, 33, 32, 33, 24, 10], "hy_f": [-16, -34, -44, -42, -46, -43, -34, -16],
      "hx_b": const(8), "hy_b": const(-14), **STAND})
spec("hug_open_arms", "Membuka lengan lalu memeluk (satu figur, menghadap lawan peluk).",
     ["peluk", "sosial", "rindu", "keluarga"], 0.3, False, [], ("open", "open"),
     {"lean": [2, 4, 6, 8, 8, 6, 3, 2], "head": [0, 0, 2, 3, 3, 2, 0, 0],
      "hx_b": [12, 28, 32, 24, 18, 18, 28, 12], "hy_b": [-14, -50, -56, -52, -48, -48, -50, -14],
      "hx_f": [8, 30, 34, 26, 20, 20, 30, 8], "hy_f": [-14, -46, -50, -48, -44, -44, -46, -14], **STAND})
spec("clap_cheer", "Bertepuk tangan bersorak sambil sedikit melompat.",
     ["sorak", "senang", "tepuk_tangan", "perayaan", "pertandingan"], 1.0, False, [], ("open", "open"),
     {"lean": const(-2), "head": W(N, -4, 2, 0.0, 2), "hip_y": W(N, -61, 2.0, 0.25, 2),
      "hy_b": const(-58), "hy_f": const(-58), **clap_pairs(), **STAND})
spec("jog_in_place", "Jogging di tempat dengan ayunan lengan.",
     ["olahraga", "lari", "jogging", "pagi", "sehat"], 1.4, False, ["prop.sneakers_pair"], ("grip", "grip"),
     {"lean": const(8), "head": const(2), "hip_y": W(N, -61, 2.5, 0.0, 2),
      **arm_arc("b", [(22, 55 + 45 * math.sin(math.tau * i / N)) for i in range(N)]),
      **arm_arc("f", [(22, 55 + 45 * math.sin(math.tau * (i / N + 0.5))) for i in range(N)]),
      **step_legs(12, 7)})
spec("wait_check_watch", "Menunggu sambil melihat jam tangan dan mengetuk-ngetukkan kaki.",
     ["tunggu", "jam", "halte", "terlambat", "kota"], 0.3, False, ["prop.alarm_clock", "loc.rainy_bus_stop_night"], ("open", "open"),
     {"lean": const(0), "head": [(0.0, 3), (0.15, 18), (0.65, 18), (0.8, 4)],
      "hx_f": [(0.0, 6), (0.15, 14), (0.65, 14), (0.8, 6)], "hy_f": [(0.0, -14), (0.15, -52), (0.65, -52), (0.8, -14)],
      "hx_b": const(8), "hy_b": const(-14), **foot_tap()})
spec("look_around_lost", "Celingak-celinguk kebingungan sambil menggaruk kepala.",
     ["bingung", "tersesat", "kota", "turis", "cari"], 0.35, False, ["prop.signpost_arrows"], ("open", "open"),
     {"lean": W(N, 0, 2, 0.0), "head": W(N, 0, 14, 0.0), "hip_x": W(N, 0, 2, 0.25),
      "hx_f": W(N, 10, 3, 0.0, 3), "hy_f": W(N, -82, 2, 0.25, 3), "hx_b": const(8), "hy_b": const(-36), **STAND})
spec("hail_ojek_raise_hand", "Mengacungkan tangan memanggil ojek atau angkot di pinggir jalan.",
     ["ojek", "angkot", "jalan", "tunggu", "kota", "transportasi"], 0.6, False, ["vehicle.ojek_helmet_hook", "loc.rainy_bus_stop_night"],
     ("open", "open"),
     {"lean": W(N, 4, 1.5, 0.0), "head": W(N, -2, 2, 0.25), "hip_x": W(N, 0, 1.5, 0.5),
      "hx_f": W(N, 18, 2, 0.0, 2), "hy_f": W(N, -78, 3, 0.25, 2), "hx_b": const(8), "hy_b": const(-14), **STAND})
spec("push_cart_vendor", "Mendorong gerobak dagangan dengan langkah mantap.",
     ["gerobak", "pedagang", "pasar", "dagang", "dorong"], 0.6, False, ["vehicle.gerobak_food_cart", "vehicle.gerobak_food_cart"], ("grip", "grip"),
     {"lean": const(14), "head": const(-2), "hip_y": W(N, -61, 1.2, 0.0, 2),
      "hx_b": W(N, 36, 1.5, 0.0, 2), "hy_b": const(-30), "hx_f": W(N, 32, 1.5, 0.0, 2), "hy_f": const(-30), **step_legs(7, 5)})
spec("sell_call_out", "Pedagang berteriak menawarkan dagangan, satu tangan di sisi mulut.",
     ["pedagang", "pasar", "jualan", "teriak", "warung"], 0.6, False, ["street.street_vendor_umbrella", "loc.night_market_stalls"],
     ("open", "open"),
     {"lean": W(N, -1, 2.5, 0.0, 2), "head": W(N, -6, 6, 0.0, 2),
      "hx_f": W(N, 14, 1.5, 0.0, 2), "hy_f": W(N, -76, 1.5, 0.25, 2), "hx_b": const(22), "hy_b": const(-24), **STAND})
spec("pray_hands_raised_generic", "Berdoa dengan kedua telapak tangan terbuka, lalu mengusap wajah (netral dan hormat).",
     ["doa", "hormat", "tenang", "syukur", "religi"], 0.2, False, [], ("open", "open"),
     {"lean": [(0.0, 0), (0.2, 2), (0.6, 4), (0.8, 3)], "head": [(0.0, 2), (0.25, 8), (0.6, 10), (0.8, 4)],
      **arm_arc("b", [(0.0, 34, 95), (0.2, 20, 18), (0.5, 20, 18), (0.7, 26, -70), (0.85, 26, -20)]),
      **arm_arc("f", [(0.0, 34, 95), (0.2, 30, 12), (0.5, 30, 12), (0.7, 35, -58), (0.85, 32, -10)]), **STAND})
spec("sit_eat_spoon", "Makan duduk menyuap dengan sendok dari piring di meja.",
     ["makan", "duduk", "warung", "rumah", "meja"], 0.4, True, ["furniture.dining_table_set", "furniture.plastic_chair_stack", "food.nasi_goreng_plate_with_egg"],
     ("open", "grip"),
     {"lean": [6, 6, 8, 5, 4, 5, 6, 6], "head": [10, 10, 8, 3, 2, 4, 10, 10], "hip_y": const(-35),
      "hx_f": [22, 22, 18, 14, 14, 18, 22, 22], "hy_f": [-20, -30, -54, -68, -68, -54, -30, -20],
      "hx_b": const(22), "hy_b": const(-18), **SIT})
spec("sit_drink_glass", "Duduk minum dari gelas, kepala sedikit menengadah.",
     ["minum", "duduk", "warung", "kafe", "santai"], 0.35, True, ["street.warung_kiosk_front", "prop.tea_cup_saucer"], ("open", "grip"),
     {"lean": [4, 3, 0, -2, -2, 0, 3, 4], "head": [6, 0, -8, -12, -12, -6, 4, 6], "hip_y": const(-35),
      "hx_f": [24, 22, 16, 12, 12, 16, 22, 24], "hy_f": [-24, -36, -60, -72, -72, -60, -36, -24],
      "hx_b": const(22), "hy_b": const(-18), **SIT})
spec("sit_chat_gesture", "Duduk mengobrol sambil bergestur dengan tangan.",
     ["ngobrol", "duduk", "kumpul", "warung", "nongkrong", "sosial"], 0.5, True, ["street.bench_park", "furniture.plastic_chair_stack"],
     ("open", "open"),
     {"lean": W(N, 4, 2, 0.0), "head": W(N, 2, 5, 0.25, 2), "hip_y": const(-35),
      "hx_f": W(N, 26, 6, 0.0), "hy_f": W(N, -34, 8, 0.25), "hx_b": W(N, 22, 5, 0.5), "hy_b": W(N, -26, 6, 0.75), **SIT})
spec("squat_rest", "Jongkok santai beristirahat dengan lengan bertumpu di lutut.",
     ["jongkok", "istirahat", "nongkrong", "kampung", "sawah"], 0.2, False, [], ("open", "open"),
     {"lean": W(N, 20, 1.5, 0.0), "head": W(N, 8, 6, 0.0), "hip_y": W(N, -23, 0.6, 0.25), "hip_x": const(-8),
      "hx_b": const(26), "hy_b": const(-18), "hx_f": const(28), "hy_f": const(-16), **SQUAT})

for _n, (_d, _tg, _hz, _sit, _pr, _ge, _tr) in SPECS.items():
    asp.register_action_cycle(
        _n, _tr, loop=True, medium="ground", leg_mode="ik", arm_mode="ik", leg_frame="world", arm_frame="world",
        gestures=_ge, max_step_jump=9.0, min_foot_sep=2.0, description=_d)

LIBRARY = {}


def make_fn(action):
    """Pose callable for (phase, intensity) of one registered cycle."""
    return lambda phase=0.0, intensity=1.0, params=None: asp.eval_action_pose(action, phase, intensity, params)


for _n, (_d, _tg, _hz, _sit, _pr, _ge, _tr) in SPECS.items():
    LIBRARY["daily." + _n] = {
        "fn": make_fn(_n), "kind": "daily_action", "anchor": "ground",
        "params": {"cycle_hz": _hz, "intensity": 1.0, "sitting": _sit, "props_hint": list(_pr)},
        "tags": list(_tg) + (["duduk"] if _sit and "duduk" not in _tg else []), "desc": _d}
    if _sit:
        LIBRARY["daily." + _n]["params"]["seat_top"] = SEAT_TOP


def list_items():
    return [{"name": k, "kind": v["kind"], "params": {pk: (list(pv) if isinstance(pv, list) else pv) for pk, pv in v["params"].items()},
             "tags": list(v["tags"]), "desc": v["desc"]} for k, v in LIBRARY.items()]


def suggest_actions(keywords, n=5):
    """Rank actions by overlap of keywords with tags/name/description (case-insensitive substring match)."""
    kws = [str(k).lower().strip() for k in (keywords or []) if str(k).strip()]
    scored = []
    for name, it in LIBRARY.items():
        hay_tags = [t.lower() for t in it["tags"]]
        score = 0.0
        for k in kws:
            if k in hay_tags:
                score += 2.0
            elif any(k in t for t in hay_tags):
                score += 1.0
            if k in name:
                score += 1.0
            if k in it["desc"].lower():
                score += 0.5
        if score > 0:
            scored.append((-score, name))
    scored.sort()
    return [name for _, name in scored[:n]]


def resolve_name(name):
    key = name if name.startswith("daily.") else "daily." + str(name).split(".", 1)[-1]
    if key not in LIBRARY:
        raise KeyError(f"unknown daily action {name!r}")
    return key


def draw(name, ctx, x, y, t=0.0, scale=0.6, facing=1, preset=None, cycle_hz=None, phase=0.0, intensity=1.0, **kw):
    """Draw a generic extra performing `name` with its feet at (x, y). preset: cast_library name or preset dict."""
    import studio_interior_rig as rig
    key = resolve_name(name)
    item = LIBRARY[key]
    hz = float(cycle_hz if cycle_hz is not None else item["params"]["cycle_hz"])
    pose = item["fn"]((t * hz + phase) % 1.0, intensity)
    if isinstance(preset, str):
        import cast_library as cl
        preset = cl.get_cast_preset(preset)
    kw = dict(kw)
    role = kw.pop("role", "passerby")
    expr = kw.pop("expr", "neutral")
    rig.draw_studio_character(ctx, x, y, role, "idle", expr, t, 0.0, facing=facing, scale=scale,
                              custom_preset=preset, pose=pose, medium=pose.medium, **kw)


def render_bbox(name, phase, w=400, h=500):
    """Render one pose in memory; returns (alpha bbox (x0,y0,x1,y1) or None, raw bytes)."""
    import cairo
    import numpy as np
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    draw(name, ctx, w / 2, h - 60, t=0.0, scale=1.5, phase=phase)
    raw = bytes(surf.get_data())
    a = np.frombuffer(raw, dtype=np.uint8).reshape(h, surf.get_stride())[:, 3::4][:, :w]
    ys, xs = np.nonzero(a > 8)
    box = None if len(xs) == 0 else (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    return box, raw


def run_selftest():
    failures = []
    count = 0
    for key, it in LIBRARY.items():
        count += 1
        act = key.split(".", 1)[1]
        try:
            au = asp.audit_pose_cycle(act)
            if not au["ok"]:
                failures.append((key, "audit", au["issues"]))
            first = it["fn"](0.0, 1.0)
            mid = it["fn"](0.5, 1.0)
            qtr = it["fn"](0.125, 1.0)
            move = max(max(abs(a[0] - b[0]), abs(a[1] - b[1])) for p, q in ((first, mid), (first, qtr))
                       for a, b in zip(p.joints(), q.joints()))
            if move < 1.0:
                failures.append((key, "static", round(move, 2)))
            if it["params"]["sitting"]:
                p0 = it["fn"](0.0, 1.0)
                if not (-40.0 < p0.hip[1] < -30.0 and p0.knee_f[0] > p0.hip[0] + 8.0):
                    failures.append((key, "not seated", p0.hip, p0.knee_f))
            boxes = []
            raws = []
            for ph in (0.0, 0.33, 0.66):
                box, raw = render_bbox(key, ph)
                if box is None or (box[2] - box[0]) < 40 or (box[3] - box[1]) < 120:
                    failures.append((key, "tiny/empty render", ph, box))
                boxes.append(box)
                raws.append(raw)
            if render_bbox(key, 0.33)[1] != raws[1]:
                failures.append((key, "nondeterministic"))
            if len({r for r in raws}) < 2:
                failures.append((key, "frames identical"))
        except Exception as exc:  # noqa: BLE001
            failures.append((key, "exception", repr(exc)))
    return {"ok": not failures, "count": count, "failures": failures}


if __name__ == "__main__":
    res = run_selftest()
    print(res["count"], res["ok"], res["failures"])
