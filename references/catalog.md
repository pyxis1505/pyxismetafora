# Katalog PyxisMetafora v17.0.0

Dibuat otomatis oleh `scripts/catalog.py --write` (394 item). Jangan diedit manual.
Pakai nama persis di kolom **nama** dalam `story.json`. Detail parameter lengkap ada di `references/catalog.json`.

| Bagian | Jumlah |
|---|---|
| Efek & partikel (story: scene.fx_cues) | 54 |
| Prop / objek | 50 |
| Hewan & makhluk pendamping | 16 |
| Lokasi baru (story: scene.room untuk interior / scene.world untuk eksterior) | 22 |
| Preset karakter siap pakai (story: characters.*.preset) | 39 |
| Gerakan kamera (story: scene.camera_moves) | 26 |
| Transisi baru (story: scene.transition_in.kind) | 23 |
| Interior bawaan (scene.room) | 9 |
| Eksterior bawaan (scene.world) | 6 |
| Transisi bawaan (transition_in.kind) | 8 |
| Gaya ending dramatis (scene.ending_style) | 6 |
| Preset sudut kamera (scene.angle) | 7 |
| Mikro-gestur (scene.micro_gesture.kind) | 16 |
| Preset postur (lines[].posture) | 24 |
| Preset karakter bawaan rig (role) | 20 |
| Siklus aksi tubuh (action_pose_solver) | 9 |
| Arena vertical_arena (story.arena) | 5 |
| Mood pencahayaan (scene.mood) | 24 |
| Cuaca (scene.weather) | 14 |
| Palet biome | 7 |
| Palet mood | 5 |
| Gaya audio arena (audio.style) | 4 |

## Efek & partikel (story: scene.fx_cues) — `fx_library`

| nama | deskripsi | parameter |
|---|---|---|
| `fx.anger_vein_pop` | Urat marah berbentuk empat lengkung yang berdenyut. |  |
| `fx.aurora_ribbon` | Pita aurora hijau-biru-ungu bergelombang di langit malam. | bands=2 |
| `fx.blush_glow` | Pipi merona dengan garis diagonal kecil khas komik. | gap=60 |
| `fx.bokeh_orbs` | Lingkaran bokeh lembut melayang untuk suasana mimpi atau kota malam. | count=12 |
| `fx.bubble_stream` | Aliran gelembung naik bergoyang untuk adegan bawah air. | count=12 |
| `fx.chain_link_snap` | Dua mata rantai terputus lalu terpental disertai percikan. |  |
| `fx.checkmark_success_pop` | Lingkaran mint dengan centang putih yang muncul membal. |  |
| `fx.cherry_petals` | Kelopak sakura beterbangan, melambangkan musim semi atau romansa. | count=14 |
| `fx.coin_pop_shine` | Koin emas melompat sambil berputar dan berkilau. |  |
| `fx.confetti_burst` | Konfeti warna-warni meledak ke atas lalu jatuh berputar. | pieces=34 |
| `fx.cross_fail_pop` | Lingkaran koral dengan silang putih yang bergetar saat salah. |  |
| `fx.debris_chunks` | Pecahan batu/kayu terlempar membentuk busur gravitasi sambil berputar. | chunks=10 |
| `fx.dizzy_stars_orbit` | Bintang berputar mengitari kepala setelah terpukul atau pusing. |  |
| `fx.domino_tap_ripple` | Domino terdorong miring dengan riak ketukan di lantai, pemicu reaksi berantai. |  |
| `fx.dust_puff` | Kepulan debu di tanah saat mendarat, berlari, atau jatuh. | spread=1.0 |
| `fx.ember_rise` | Bara api melayang naik sambil mengecil dan berubah warna. | count=16 |
| `fx.energy_charge_orb` | Bola energi membesar sambil menyedot partikel sekitar. |  |
| `fx.exclamation_pop` | Tanda seru muncul mengejut disertai garis kejut. |  |
| `fx.falling_leaves` | Daun berguguran berputar lembut; warna bisa diganti lewat color. | count=10 |
| `fx.fireflies` | Kunang-kunang berpendar berkelok di malam hari. | count=8 |
| `fx.floating_dust_motes` | Butiran debu berkilau melayang pelan di berkas cahaya. | count=28 |
| `fx.fog_bank_drift` | Kabut tebal melayang pelan menutupi dasar adegan. | layers=6 |
| `fx.god_rays` | Berkas cahaya diagonal dari sudut atas, memberi kesan harapan. | rays=6 |
| `fx.ground_crack_spread` | Retakan tanah menyebar dari titik hantaman, dengan kerikil terlempar. | branches=7 |
| `fx.growth_sprout_burst` | Tunas tumbuh dari tanah dengan daun membuka dan kilau, untuk adegan time-lapse. |  |
| `fx.heart_pop` | Hati besar muncul membal dengan hati kecil melayang naik. |  |
| `fx.heat_haze_shimmer` | Pita tipis bergoyang naik meniru riak udara panas. | bands=5 |
| `fx.idea_bulb_glow` | Bola lampu ide menyala dengan sinar berdenyut. |  |
| `fx.impact_burst` | Ledakan bintang datar bergaya komik untuk pukulan atau tabrakan. | spikes=11 |
| `fx.lens_flare_soft` | Kilau lensa lembut dengan garis horizontal dan lingkaran hantu. | axis=0.35 |
| `fx.level_up_ring` | Cincin naik berlapis dengan panah untuk momen naik level. |  |
| `fx.magic_swirl_trail` | Pusaran partikel spiral bercahaya yang menutup ke pusat. | arms=3 |
| `fx.motion_smear_trail` | Bola bergerak dengan jejak bayangan memudar searah gerak. | angle |
| `fx.music_notes_float` | Nada musik melayang naik bergoyang, cocok untuk bersenandung. |  |
| `fx.portal_ring` | Portal oval berputar dengan percikan melayang dan bagian dalam gelap. |  |
| `fx.progress_glow_pulse` | Bar progres yang terisi dengan ujung bercahaya berdenyut; atur value 0..1. | value=0.7 |
| `fx.question_marks_bob` | Tanda tanya melayang naik-turun saat bingung. |  |
| `fx.rain_streaks_with_splashes` | Hujan miring dengan percikan kecil di tanah. | count=30 |
| `fx.sand_kickup` | Pasir terlempar ke belakang saat berlari atau mengerem. | dir=1 |
| `fx.shockwave_ring` | Cincin gelombang kejut melebar dengan kilau tipis. | squash=1.0, rings=3 |
| `fx.shooting_star` | Bintang jatuh meluncur diagonal dengan ekor bercahaya. | angle=0.5 |
| `fx.sigh_breath_puff` | Hembusan napas atau helaan lega yang mengembang dan memudar. | dir=1 |
| `fx.smoke_plume` | Asap tebal yang naik, melebar, dan terseret angin. | wind=0.4 |
| `fx.snowfall_flakes` | Salju turun pelan: bulatan lembut dan beberapa kristal kecil. | count=28 |
| `fx.spark_shower` | Hujan percikan api emas dengan jejak cahaya pendek. | sparks=22 |
| `fx.sparkle_twinkles` | Bintang-bintang kecil berkedip bergantian untuk kesan berkilau. | count=6 |
| `fx.speed_lines` | Garis kecepatan: radial untuk fokus/kejutan atau searah untuk lari. | mode=radial, angle=0.0 |
| `fx.splash_droplets` | Cipratan air berbentuk mahkota dengan butiran berkilau. | drops=14 |
| `fx.steam_wisps` | Uap tipis meliuk naik, cocok untuk minuman panas atau mesin. | wisps=3 |
| `fx.sweat_drop` | Tetes keringat gugup di dekat kepala. |  |
| `fx.tear_drop_trail` | Air mata menetes dengan jejak basah tipis di pipi. |  |
| `fx.thought_cloud_puffs` | Awan pikiran dengan gelembung kecil yang muncul berurutan; isi dengan ikon. |  |
| `fx.water_ripple_rings` | Riak air konsentris di permukaan, cocok untuk tetesan atau pijakan. | rings=3 |
| `fx.zzz_sleep` | Huruf Z membesar naik pelan untuk karakter yang tertidur. |  |

## Prop / objek — `prop_library`

| nama | deskripsi | parameter |
|---|---|---|
| `prop.alarm_clock` | Jam weker berlonceng; state ring membuatnya bergetar, state idle diam. | state=ring, color=#c44555, t=0.0, scale=1.0 |
| `prop.backpack` | Ransel sekolah dengan kantong depan dan tali bahu. | color=#d1884d, t=0.0, scale=1.0 |
| `prop.balance_scale` | Timbangan dua piring; `state` -1..1 memiringkan neraca (positif = kanan lebih berat). | state, t=0.0, scale=1.0 |
| `prop.bicycle` | Sepeda dengan roda berputar; `travel` (px) menggerakkan putaran roda. | color=#0f9eb8, travel=0.0, t=0.0, scale=1.0 |
| `prop.calendar_page_flip` | Kalender sobek-halaman; halaman atas terbalik sesuai `progress` 0..1. | progress, t=0.0, scale=1.0 |
| `prop.camera_retro` | Kamera retro dengan lensa berlapis; state flash membuat lampu kilat menyala. | state=idle, color=#6c7a90, t=0.0, scale=1.0 |
| `prop.candle_flame` | Lilin dengan nyala api yang berkedip lembut dan cahaya hangat. | color=#fef3c7, t=0.0, scale=1.0 |
| `prop.chess_king` | Bidak raja catur dengan mahkota salib emas dan alas membulat. | color=#704274, t=0.0, scale=1.0 |
| `prop.coffee_mug_steam` | Mug kopi di meja dengan uap tipis yang naik terus-menerus. | color=#3b83ba, t=0.0, scale=1.0 |
| `prop.coin_stack` | Tiga tumpukan koin emas dengan kilau berkedip. | color=#fbbf24, t=0.0, scale=1.0 |
| `prop.crate_wooden` | Peti kayu bersilang diagonal dengan paku di sudut. | color=#b27044, t=0.0, scale=1.0 |
| `prop.desk_lamp` | Lampu meja berlengan dengan kerucut cahaya hangat; state on/off. | state=on, t=0.0, scale=1.0 |
| `prop.dominoes_row` | Barisan domino yang jatuh berurutan sesuai `progress` 0..1 (efek berantai). | progress, t=0.0, scale=1.0 |
| `prop.door_wooden` | Pintu kayu; state closed/ajar atau angka 0..1 mengatur celah cahaya yang terbuka. | state=ajar, t=0.0, scale=1.0 |
| `prop.floor_fan` | Kipas angin berdiri dengan baling-baling berputar dan motion blur halus. | color=#7dd3fc, t=0.0, scale=1.0 |
| `prop.gift_box_ribbon` | Kotak kado dengan pita silang dan simpul yang bergoyang halus. | color=#f472b6, t=0.0, scale=1.0 |
| `prop.guitar_acoustic` | Gitar akustik bersandar; senar bergetar halus saat state=strum. | color=#d58a1b, tilt=0.08, t=0.0, scale=1.0 |
| `prop.handbag` | Tas tangan dengan pegangan lengkung dan kancing emas. | color=#c44555, t=0.0, scale=1.0 |
| `prop.headphones` | Headphone over-ear dengan bantalan empuk dan lampu kecil berdenyut. | color=#a855f7, t=0.0, scale=1.0 |
| `prop.hourglass_sand` | Jam pasir; pasir mengalir sesuai `progress` 0..1 (otomatis berulang tiap 8 detik jika kosong). | progress, t=0.0, scale=1.0 |
| `prop.key_golden` | Kunci emas berhias yang berayun dan berkilau saat dipegang. | color=#ffd166, t=0.0, scale=1.0 |
| `prop.ladder_wooden` | Tangga kayu dengan anak tangga yang bisa disandarkan miring. | color=#b27044, tilt=0.0, t=0.0, scale=1.0 |
| `prop.lantern_hanging` | Lentera gantung yang berayun dan apinya berkedip dengan cahaya hangat. | color=#d58a1b, t=0.0, scale=1.0 |
| `prop.laptop_open` | Laptop terbuka; state idle/typing/notification mengubah isi dan cahaya layar. | state=typing, t=0.0, scale=1.0 |
| `prop.letter_envelope` | Surat dalam amplop; state sealed (tersegel lilin) atau open (surat menyembul). | state=sealed, color=#fef3c7, t=0.0, scale=1.0 |
| `prop.light_bulb_idea` | Bohlam ide yang menyala hangat dengan sinar berdenyut; state on/off atau 0..1. | state=on, t=0.0, scale=1.0 |
| `prop.magnifying_glass` | Kaca pembesar berbingkai emas dengan kilau yang menyapu lensa. | color=#fbbf24, t=0.0, scale=1.0 |
| `prop.maze_wall_block` | Blok dinding labirin semak-batu bergaya isometrik untuk menyusun labirin. | color=#318570, t=0.0, scale=1.0 |
| `prop.medal_ribbon` | Medali emas bertali V yang berayun pelan dari titik gantung. | color=#c44555, t=0.0, scale=1.0 |
| `prop.open_notebook_pen` | Buku catatan terbuka; garis tulisan muncul perlahan oleh pena yang bergerak. | color=#fef3c7, t=0.0, scale=1.0 |
| `prop.padlock` | Gembok emas; state locked/unlocked atau `progress` 0..1 membuka kait. | state=locked, t=0.0, scale=1.0 |
| `prop.photo_frame` | Bingkai foto berdiri di meja dengan siluet dua sahabat dalam foto. | color=#b27044, t=0.0, scale=1.0 |
| `prop.pickaxe` | Beliung tambang bersandar dengan kepala baja melengkung. | tilt=0.28, t=0.0, scale=1.0 |
| `prop.piggy_bank` | Celengan babi dengan koin yang jatuh ke lubang di punggung. | color=#f472b6, t=0.0, scale=1.0 |
| `prop.potted_monstera` | Monstera berdaun lebar dalam pot terakota, daun bergoyang pelan. | color=#318570, t=0.0, scale=1.0 |
| `prop.rope_coil` | Gulungan tali tambang melingkar dengan ujung tali menjuntai. | color=#d9a27a, t=0.0, scale=1.0 |
| `prop.seedling_pot` | Bibit dalam pot; `progress` 0..1 menumbuhkan batang dan daun (time-lapse). | progress, t=0.0, scale=1.0 |
| `prop.shovel` | Sekop menancap di gundukan tanah, dengan genggaman D. | color=#6c7a90, t=0.0, scale=1.0 |
| `prop.signpost_arrows` | Tiang petunjuk arah dengan tiga papan panah berlainan arah yang bergoyang pelan. | color=#f472b6, t=0.0, scale=1.0 |
| `prop.smartphone_handheld` | Smartphone dipegang tangan; state idle/chat/notification mengubah layar. | state=notification, t=0.0, scale=1.0 |
| `prop.sneakers_pair` | Sepasang sepatu sneaker dengan sol putih, tali, dan ujung berwarna. | color=#c44555, t=0.0, scale=1.0 |
| `prop.stacked_books` | Tumpukan empat buku warna-warni yang sedikit miring. | color=#c44555, t=0.0, scale=1.0 |
| `prop.stopwatch` | Stopwatch dengan jarum detik yang menyapu dan sektor waktu berwarna. | color=#6c7a90, t=0.0, scale=1.0 |
| `prop.succulent_pot` | Sukulen mungil berdaun roset dalam pot kecil. | color=#22b89b, t=0.0, scale=1.0 |
| `prop.tea_cup_saucer` | Cangkir teh dengan tatakan dan uap lembut. | color=#f472b6, t=0.0, scale=1.0 |
| `prop.treasure_chest` | Peti harta; state closed/open atau 0..1 membuka tutup dengan cahaya emas dan koin berkilau. | state=open, t=0.0, scale=1.0 |
| `prop.trophy_cup` | Piala emas di atas alas kayu dengan kilau yang menyapu badan piala. | color=#fbbf24, t=0.0, scale=1.0 |
| `prop.umbrella` | Payung; state open/closed (atau angka 0..1) mengatur bukaan kanopi. | state=open, color=#a855f7, t=0.0, scale=1.0 |
| `prop.wall_poster_frame` | Poster berbingkai kayu bergambar gunung dan matahari, menempel di dinding. | color=#93553a, t=0.0, scale=1.0 |
| `prop.water_bottle` | Botol minum olahraga dengan label dan permukaan air berkilau. | color=#38bdf8, t=0.0, scale=1.0 |

## Hewan & makhluk pendamping — `creature_library`

| nama | deskripsi | parameter |
|---|---|---|
| `creature.butterfly_flutter` | Kupu-kupu mengepak dengan melayang naik-turun yang halus. | color=#f59e0b, t=0.0, scale=1.0, facing=1 |
| `creature.cat_sitting` | Kucing duduk manis: ekor bergoyang, telinga berkedut, dan berkedip halus. | color=#d1884d, t=0.0, scale=1.0, facing=1 |
| `creature.cat_walking` | Kucing berjalan; langkah kaki terkunci pada jarak tempuh `travel` (piksel). | color=#d9a27a, travel=0.0, t=0.0, scale=1.0, facing=1 |
| `creature.dog_running` | Anjing berlari galop; ayunan kaki dan telinga terkunci pada `travel`. | color=#b27044, travel=0.0, t=0.0, scale=1.0, facing=1 |
| `creature.dog_sitting` | Anjing duduk riang: ekor mengibas, telinga berkedut, lidah bernapas. | color=#d9a27a, t=0.0, scale=1.0, facing=1 |
| `creature.firefly_swarm` | Kumpulan kunang-kunang melayang acak dengan kerlip cahaya lembut; `n` = jumlah. | color=#fbbf24, n=14, t=0.0, scale=1.0, facing=1 |
| `creature.fish_school` | Kawanan ikan kecil berputar melingkar dengan ekor menyapu; `n` = jumlah ikan. | color=#38bdf8, n=9, t=0.0, scale=1.0, facing=1 |
| `creature.jellyfish_drift` | Ubur-ubur melayang berdenyut dengan lengan bergelombang dan tepi lonceng bergerigi. | color=#fb7185, t=0.0, scale=1.0, facing=1 |
| `creature.koi_fish` | Ikan koi tampak atas berenang meliuk dengan sirip dan ekor tembus cahaya. | color=#f9edc8, travel=0.0, t=0.0, scale=1.0, facing=1 |
| `creature.owl_blink` | Burung hantu bijak di dahan: kelopak mata menutup halus, kepala bergoyang pelan. | color=#93553a, t=0.0, scale=1.0, facing=1 |
| `creature.pigeon_walking` | Merpati berjalan dengan kepala mengangguk mengikuti langkah (`travel`). | color=#6c7a90, travel=0.0, t=0.0, scale=1.0, facing=1 |
| `creature.sea_turtle_swim` | Penyu berenang santai: sirip depan mengayuh, tubuh naik-turun pelan. | color=#318570, t=0.0, scale=1.0, facing=1 |
| `creature.sheep_grazing` | Domba berbulu tebal merumput: kepala menunduk mengunyah di rumput. | color=#f9edc8, t=0.0, scale=1.0, facing=1 |
| `creature.small_robot_helper` | Robot kecil pendamping melayang dengan roket bergetar, antena berdenyut, mata berkedip. | color=#69afc0, t=0.0, scale=1.0, facing=1 |
| `creature.songbird_perched` | Burung kecil bertengger: melompat sesekali dan memiringkan kepala. | color=#d1884d, t=0.0, scale=1.0, facing=1 |
| `creature.squirrel_nibble` | Tupai duduk menggerogoti biji ek dengan pipi dan ekor lebat yang bergoyang. | color=#b27044, t=0.0, scale=1.0, facing=1 |

## Lokasi baru (story: scene.room untuk interior / scene.world untuk eksterior) — `location_library`

| nama | deskripsi | parameter |
|---|---|---|
| `loc.beach_sunset_pier` | Dermaga kayu di tepi laut saat senja, ombak berkilau dan camar terbang. | t=0.0, cam_x=0.0, mood, weather |
| `loc.cafe_terrace_paris_style` | Teras kafe jalan Eropa dengan awning bergaris dan lampu string. | t=0.0, cam_x=0.0, mood, weather |
| `loc.cozy_bookstore` | Toko buku hangat dengan rak tinggi, tangga geser, dan tanda buka. | t=0.0, cam_x=0.0, mood, weather |
| `loc.desert_dunes_night` | Bukit pasir malam hari, bulan besar, kaktus, dan api unggun kecil. | t=0.0, cam_x=0.0, mood, weather |
| `loc.farm_field_golden_hour` | Ladang jam emas dengan lumbung merah, kincir angin, dan jerami. | t=0.0, cam_x=0.0, mood, weather |
| `loc.gym_locker_room` | Ruang ganti gym dengan loker biru-oranye, bangku kayu, dan handuk. | t=0.0, cam_x=0.0, mood, weather |
| `loc.home_kitchen_morning` | Dapur rumah pagi hari dengan sinar matahari dan teko beruap. | t=0.0, cam_x=0.0, mood, weather |
| `loc.hospital_corridor` | Koridor rumah sakit bersih dengan lampu langit-langit dan siluet lewat. | t=0.0, cam_x=0.0, mood, weather |
| `loc.mosque_courtyard_dusk` | Halaman masjid senja dengan kubah, menara, arkade, dan kolam (tanpa figur). | t=0.0, cam_x=0.0, mood, weather |
| `loc.mountain_summit_dawn` | Puncak gunung saat fajar dengan lautan awan dan bendera berkibar. | t=0.0, cam_x=0.0, mood, weather |
| `loc.music_stage_backstage` | Belakang panggung dengan tirai, speaker, dan lampu sorot menyapu. | t=0.0, cam_x=0.0, mood, weather |
| `loc.night_market_stalls` | Pasar malam penuh lapak, lampu bohlam, lampion, dan uap makanan. | t=0.0, cam_x=0.0, mood, weather |
| `loc.park_playground` | Taman bermain dengan ayunan, perosotan, jungkat-jungkit, dan balon. | t=0.0, cam_x=0.0, mood, weather |
| `loc.rainy_bus_stop_night` | Halte bus malam hujan dengan lampu jalan, genangan, dan mobil lewat. | t=0.0, cam_x=0.0, mood, weather |
| `loc.riverside_rice_terraces` | Sawah terasering tepi sungai dengan gunung berkabut dan bangau. | t=0.0, cam_x=0.0, mood, weather |
| `loc.school_classroom` | Ruang kelas dengan papan tulis hijau, meja, jam dinding, dan jendela. | t=0.0, cam_x=0.0, mood, weather |
| `loc.science_lab` | Laboratorium dengan labu bergelembung, monitor data, dan papan rumus. | t=0.0, cam_x=0.0, mood, weather |
| `loc.snowy_village_square` | Alun-alun desa bersalju dengan rumah berjendela hangat dan lampu jalan. | t=0.0, cam_x=0.0, mood, weather |
| `loc.space_station_window` | Modul stasiun luar angkasa dengan jendela panorama ke planet. | t=0.0, cam_x=0.0, mood, weather |
| `loc.temple_courtyard_lanterns` | Halaman kuil senja dengan pagoda, lampion merah, dan kelopak jatuh. | t=0.0, cam_x=0.0, mood, weather |
| `loc.tropical_forest_trail` | Jalur tanah di hutan tropis dengan palem bergoyang dan kupu-kupu. | t=0.0, cam_x=0.0, mood, weather |
| `loc.underwater_coral_reef` | Terumbu karang berwarna dengan ikan bergerombol dan gelembung naik. | t=0.0, cam_x=0.0, mood, weather |

## Preset karakter siap pakai (story: characters.*.preset) — `cast_library`

| nama | deskripsi | parameter |
|---|---|---|
| `cast.anxious_planner` | Perencana berpolo merah dan lanyard; cemas, perfeksionis, jadwalnya selalu penuh. | shirt=#EF4444, dark=#7F1D1D, cuff=#F8FAFC, hair=#6B3F2A, hair_style, pants=#1F2937, ... |
| `cast.athlete_basketball` | Pemain basket berjaket varsity ungu-emas; percaya diri, jiwa tim, motivator di lapangan. | shirt=#6D28D9, dark=#4B1F9A, cuff=#F5B841, hair=#1E1B2E, hair_style=buzz_clean, pants=#111827, ... |
| `cast.athlete_runner` | Pelari berikat kepala merah; disiplin, tahan banting, mengejar rekor pribadi. | shirt=#F59E0B, dark=#A56D12, cuff=#F8FAFC, hair=#2B1B17, hair_style=ponytail, pants=#111827, ... |
| `cast.calm_mentor` | Mentor berkurta toska dan janggut kelabu; tenang, sabar, memberi ruang untuk bernapas. | shirt=#22B89B, dark=#1A7E71, cuff=#F5D58A, hair=#94A3B8, hair_style=wavy_bob, pants=#1F3B52, ... |
| `cast.chef_apprentice` | Koki magang berbandana merah dan celemek; gugup tapi bersemangat belajar resep. | shirt=#334155, dark=#252F43, cuff=#1E2639, hair=#1E1B2E, hair_style=ponytail, pants=#1E293B, ... |
| `cast.chef_energetic` | Kepala koki bertopi tinggi dan kumis tebal; bersemangat, tegas, perfeksionis soal rasa. | shirt=#F8FAFC, dark=#CBD5E1, cuff=#EF4444, hair=#2B1B17, hair_style=buzz_clean, pants=#1F2937, ... |
| `cast.creative_photographer` | Fotografer lepas berbucket hat dan tas kamera; kreatif, peka cahaya, mudah terpesona. | shirt=#E11D48, dark=#98173A, cuff=#F8FAFC, hair=#1F2A44, hair_style=locs_tied, pants=#334155, ... |
| `cast.dad_casual` | Ayah berpolo biru dengan jenggot tipis; santai, humoris, pelan-pelan belajar jadi ayah. | shirt=#3B82F6, dark=#2A5AAD, cuff=#F8FAFC, hair=#4A2C22, hair_style, pants=#374151, ... |
| `cast.delivery_rider` | Kurir bertas selempang dan topi hijau; kerja cepat, sabar menghadapi macet dan pelanggan. | shirt=#10B981, dark=#0E7E60, cuff=#F8FAFC, hair=#1E1B2E, hair_style=buzz_clean, pants=#1F2937, ... |
| `cast.doctor_calm` | Dokter berjas lab putih dan stetoskop; tenang, jelas, menenangkan pasien yang cemas. | shirt=#F1F5F9, dark=#CBD5E1, cuff=#0284C7, hair=#334155, hair_style=pixie_cut, pants=#0F172A, ... |
| `cast.elder_grandma_hijab` | Nenek berhijab toska dan kurta cokelat; penyayang, bijak, resep dan petuahnya turun-temurun. | shirt=#9A4E04, dark=#69380D, cuff=#F5D58A, hair=#94A3B8, hair_style=side_part, pants=#4B5563, ... |
| `cast.elder_grandpa_storyteller` | Kakek berjanggut putih dan kacamata bulat; pendongeng yang selalu punya kisah untuk setiap masalah. | shirt=#6B7280, dark=#4A505F, cuff=#374151, hair=#E2E8F0, hair_style, pants=#374151, ... |
| `cast.engineer_site` | Insinyur lapangan berhelm kuning dan rompi oranye; praktis, teliti soal keselamatan. | shirt=#F59E0B, dark=#A56D12, cuff=#F8FAFC, hair=#334155, hair_style, pants=#334155, ... |
| `cast.farmer_elder` | Petani sepuh berjanggut putih dan topi jerami; sabar, bijak membaca musim. | shirt=#78716C, dark=#534F52, cuff=#F8FAFC, hair=#E2E8F0, hair_style, pants=#2F4F6F, ... |
| `cast.farmer_woman` | Petani perempuan bertopi lebar dan kemeja hijau; tangguh, hangat, akrab dengan tanah. | shirt=#84CC16, dark=#4D7C0F, cuff=#F8FAFC, hair=#6B3F2A, hair_style=ponytail, pants=#4B5563, ... |
| `cast.festival_kurta_man` | Pria berkurta toska dan celana putih; ramah, bangga akan budaya dan perayaan keluarga. | shirt=#14B8A6, dark=#117E78, cuff=#F5D58A, hair=#1E1B2E, hair_style=slicked_back, pants=#F1F5F9, ... |
| `cast.gym_trainer` | Pelatih kebugaran berikat kepala putih; motivator, positif, percaya konsistensi kecil. | shirt=#0EA5E9, dark=#0D71A4, cuff=#F8FAFC, hair=#6B3F2A, hair_style=pixie_cut, pants=#111827, ... |
| `cast.kid_curious_girl` | Anak perempuan SD yang rasa ingin tahunya besar, selalu bertanya 'kenapa?'. | shirt=#F5B841, dark=#A57E35, cuff=#F8FAFC, hair=#2B1B17, hair_style=twin_buns, pants=#2C3E66, ... |
| `cast.kid_rain_explorer` | Anak berjas hujan kuning dan topi bucket biru, suka bermain genangan dan menjelajah. | shirt=#F5B841, dark=#A57E35, cuff=#7B5F2F, hair=#6B3F2A, hair_style=pixie_cut, pants=#38598B, ... |
| `cast.kid_shy_bookworm` | Anak pemalu berkacamata bulat yang lebih nyaman dengan buku daripada keramaian. | shirt=#8B5CF6, dark=#5F41AD, cuff=#483386, hair=#1F2A44, hair_style=pixie_cut, pants=#334155, ... |
| `cast.kid_sporty_boy` | Anak laki-laki lincah berseragam jersey merah, penuh energi dan tak bisa diam. | shirt=#EF4444, dark=#A13137, cuff=#F8FAFC, hair=#1E1B2E, hair_style=buzz_clean, pants=#1F2937, ... |
| `cast.librarian_gentle` | Pustakawan berambut kelabu dan syal oranye; lembut, hening, tahu semua rak buku. | shirt=#8B7355, dark=#5F5043, cuff=#5E4B33, hair=#94A3B8, hair_style=bun, pants=#4B5563, ... |
| `cast.mom_busy` | Ibu berhoodie oranye dengan tas selempang; serba bisa, selalu mengatur segalanya sekaligus. | shirt=#F97316, dark=#A85019, cuff=#7D3E1A, hair=#1E1B2E, hair_style=top_knot, pants=#1F2937, ... |
| `cast.nurse_caring` | Perawat berseragam scrub toska dengan stetoskop; lembut, tenang, sigap saat darurat. | shirt=#22B89B, dark=#1A7E71, cuff=#E0F2FE, hair=#6B3F2A, hair_style=bun, pants=#1F3B52, ... |
| `cast.office_manager_sharp` | Manajer berblazer teal dan lanyard; tajam, tegas mengambil keputusan, deadline selalu jelas. | shirt=#0F766E, dark=#0D5253, cuff=#F8FAFC, hair=#1F2A44, hair_style=long_straight, pants=#0F172A, ... |
| `cast.rescue_worker` | Petugas penyelamat berjas reflektif merah dan helm putih; berani, tenang saat genting. | shirt=#EF4444, dark=#A13137, cuff=#F5B841, hair=#1E1B2E, hair_style=buzz_clean, pants=#1F2937, ... |
| `cast.scientist_lab` | Ilmuwan berambut afro dan jas lab; penasaran, analitis, antusias pada data. | shirt=#F1F5F9, dark=#CBD5E1, cuff=#6366F1, hair=#1E1B2E, hair_style=afro_puff, pants=#1E293B, ... |
| `cast.shop_owner_warm` | Pemilik warung bertopi pet dan celemek; ramah, hafal pelanggan dan harga langganan. | shirt=#D97706, dark=#93530E, cuff=#783B03, hair=#2B1B17, hair_style, pants=#334155, ... |
| `cast.street_musician` | Musisi jalanan berlocs dan bandana kuning; bebas, hangat, bercerita lewat lagu. | shirt=#F43F5E, dark=#A52E48, cuff=#7A253D, hair=#2B1B17, hair_style=locs_tied, pants=#1F2937, ... |
| `cast.student_coder_boy` | Mahasiswa informatika berberanie dengan janggut tipis, begadang demi debugging. | shirt=#0EA5E9, dark=#0D71A4, cuff=#0C5680, hair=#2B1B17, hair_style=curly, pants=#1E293B, ... |
| `cast.student_uni_girl` | Mahasiswi ceria dengan jaket denim dan ransel biru; sibuk organisasi dan tugas kelompok. | shirt=#F472B6, dark=#A55083, cuff=#7A3D67, hair=#6B3F2A, hair_style=wavy_bob, pants=#334155, ... |
| `cast.teacher_strict` | Guru berblazer gelap dan dasi merah; disiplin, tegas, tapi diam-diam peduli. | shirt=#1E293B, dark=#171F31, cuff=#D93B58, hair=#1E1B2E, hair_style, pants=#0F172A, ... |
| `cast.teacher_warm` | Guru kelas berkardigan merah muda; sabar, hangat, selalu punya contoh yang mudah dipahami. | shirt=#EC4899, dark=#9F346F, cuff=#9D174D, hair=#4A2C22, hair_style=wavy_bob, pants=#334155, ... |
| `cast.teen_bookish_boy` | Siswa berkacamata dengan ransel kuning; ambisius dan selalu siap dengan jawaban. | shirt=#14B8A6, dark=#117E78, cuff=#0F5F60, hair=#1E1B2E, hair_style, pants=#334155, ... |
| `cast.teen_gamer` | Remaja gamer berheadphone dan hoodie ungu; jago strategi, canggung di dunia nyata. | shirt=#6366F1, dark=#4548A9, cuff=#353884, hair=#1E1B2E, hair_style, pants=#1F2937, ... |
| `cast.teen_skater_girl` | Remaja perempuan skater bertopi merah; berani, blak-blakan, tidak takut jatuh. | shirt=#10B981, dark=#0E7E60, cuff=#0D5F4E, hair=#2B1B17, hair_style=long_straight, pants=#1F2937, ... |
| `cast.teen_student_hijab` | Pelajar berhijab mustard yang rajin dan hangat, teman belajar yang bisa diandalkan. | shirt=#0EA5E9, dark=#0D71A4, cuff=#E0F2FE, hair=#334155, hair_style=side_part, pants=#1E293B, ... |
| `cast.young_entrepreneur` | Pendiri startup berblazer gelap dengan aksen emas; ambisius, selalu terburu-buru. | shirt=#1E293B, dark=#171F31, cuff=#F59E0B, hair=#2B1B17, hair_style=slicked_back, pants=#0F172A, ... |
| `cast.young_programmer_woman` | Programmer perempuan berkonde atas dengan lanyard biru; fokus, teliti, kopi nomor satu. | shirt=#8B5CF6, dark=#5F41AD, cuff=#483386, hair=#1E1B2E, hair_style=top_knot, pants=#1E293B, ... |

## Gerakan kamera (story: scene.camera_moves) — `camera_moves`

| nama | deskripsi | parameter |
|---|---|---|
| `cam.crane_down` | Kamera turun perlahan menuju subjek di bawah. | drop=160.0, zoom_to=1.06, easing=ease_in_out |
| `cam.crane_up` | Kamera naik seperti derek, memperlihatkan pemandangan dari atas. | rise=160.0, zoom_to=1.04, easing=ease_in_out |
| `cam.crash_zoom` | Crash zoom dramatis dengan getar kecil untuk kejutan atau komedi. | zoom_to=1.7, shake=5.0, easing=ease_in_out |
| `cam.dolly_zoom_vertigo` | Efek vertigo: subjek tetap, latar melebar; untuk momen sadar atau ngeri. | strength=0.28, easing=ease_in_out |
| `cam.dramatic_low_angle_rise` | Kamera bangkit dari sudut rendah, membuat subjek tampak heroik. | start_y=-120.0, zoom_from=1.18, zoom_to=1.04, tilt_deg=2.5, easing=ease_in_out |
| `cam.drift_hold` | Hanyut sangat halus untuk shot diam agar tidak pernah statis (aturan L08). | amp=5.0, cycles=1.0 |
| `cam.dutch_tilt_in` | Kamera miring perlahan (dutch angle) untuk rasa tidak nyaman. | deg=7.0, easing=ease_in_out |
| `cam.earthquake_shake` | Guncangan kuat yang meluruh, untuk ledakan atau benturan. | amp=22.0, freq=9.0, decay=3.2, seed=0, dur=1.5 |
| `cam.follow_lead` | Kamera mengikuti subjek di sepanjang lintasan dengan sedikit tertinggal. | path, lag=0.18, gain=0.35, zoom=1.06 |
| `cam.handheld_breath` | Getar kamera genggam halus seperti bernapas; hidupkan adegan tenang. | amp=6.0, rot=0.35, seed=0, dur=4.0 |
| `cam.heartbeat_pulse_zoom` | Denyut zoom lub-dub seperti detak jantung untuk momen emosional. | beats=2.0, amp=0.035 |
| `cam.orbit_fake_parallax` | Orbit semu: tiap lapisan bergeser berbeda sehingga terasa berputar 3D. | sweep=90.0, easing=ease_in_out |
| `cam.pan_reveal` | Pan menyamping yang berhenti halus tepat pada objek yang diungkap. | x_from=-320.0, easing=ease_out |
| `cam.pull_back_reveal` | Kamera mundur perlahan untuk mengungkap tempat atau skala sebenarnya. | zoom_from=1.25, easing=ease_in_out |
| `cam.push_and_tilt_combo` | Dorong maju sambil tilt naik; gerakan sinematik serbaguna. | zoom_to=1.15, tilt=70.0, rot_deg=1.2, easing=ease_in_out |
| `cam.rack_focus` | Rack focus: fokus pindah dari latar depan ke belakang (blur pindah). | blur_from=0.0, blur_to=8.0, easing=ease_in_out |
| `cam.slow_push_in` | Dorong kamera perlahan mendekat untuk menumbuhkan fokus dan ketegangan. | zoom_to=1.12, drift_x=0.0, drift_y=0.0, easing=ease_in_out |
| `cam.snap_zoom` | Zoom cepat dan bersih ke detail penting lalu bertahan. | zoom_to=1.35, easing=ease_in_out |
| `cam.spiral_in` | Zoom masuk sambil berputar pelan; peralihan ke dunia mimpi atau ingatan. | zoom_to=1.3, deg=10.0, easing=ease_in_out |
| `cam.tilt_down` | Tilt ke bawah mengikuti pandangan menuju detail di dasar. | dist=260.0, easing=ease_in_out |
| `cam.tilt_up_reveal` | Tilt ke atas mengungkap sesuatu yang besar atau menjulang. | dist=260.0, easing=ease_in_out |
| `cam.truck_left` | Kamera bergeser ke kiri sejajar subjek (adegan meluncur ke kanan). | dist=220.0, zoom=1.05, easing=ease_in_out |
| `cam.truck_right` | Kamera bergeser ke kanan sejajar subjek (adegan meluncur ke kiri). | dist=220.0, zoom=1.05, easing=ease_in_out |
| `cam.vertical_scroll_reveal` | Gulir vertikal untuk arena 9:16: konten naik masuk lalu berhenti lembut. | distance=900.0, easing=ease_out |
| `cam.whip_pan_left` | Whip pan cepat ke kiri dengan motion blur; pas menutupi potongan adegan. | dist=720.0, blur_peak=14.0, easing=ease_in_out |
| `cam.whip_pan_right` | Whip pan cepat ke kanan dengan motion blur; pas menutupi potongan adegan. | dist=720.0, blur_peak=14.0, easing=ease_in_out |

## Transisi baru (story: scene.transition_in.kind) — `transition_library`

| nama | deskripsi | parameter |
|---|---|---|
| `trans.blinds_venetian` | Kerai venetian terbuka; strip horizontal memperlihatkan adegan baru. | slats=12, soft=0.25, vertical=False |
| `trans.bubble_wipe` | Gelembung-gelembung tumbuh dan menyatu membuka adegan baru; ceria. | count=26, rim=0.03, seed=4 |
| `trans.cross_zoom` | Cross zoom: dua adegan saling zoom dengan blur radial lalu menyatu. | strength=0.35 |
| `trans.diagonal_shape_wipe` | Sapuan diagonal bergerigi gaya komik untuk pergantian cepat. | angle_deg=35.0, teeth=9, soft=0.08 |
| `trans.film_burn_warm` | Efek film terbakar: tepi bara oranye-emas menyapu ke adegan baru. | soft=0.14, seed=5 |
| `trans.glitch_rgb_split` | Glitch singkat dengan pemisahan warna RGB, tetap rapi dan cepat. | amount=14, bands=24, seed=3 |
| `trans.heart_shape_wipe` | Hati membesar membuka adegan baru; untuk momen hangat atau cinta. | soft=0.1 |
| `trans.ink_bleed_dissolve` | Adegan baru merembes seperti tinta menyebar di kertas. | soft=0.18, seed=1 |
| `trans.iris_circle_close_open` | Iris lingkaran menutup ke warna gelap lalu membuka ke adegan baru. | color, soft=0.06 |
| `trans.light_flash_white` | Kilatan putih hangat (bukan putih murni) menutupi potongan adegan. | peak=0.96, width=0.22 |
| `trans.liquid_wave_wipe` | Gelombang cair menyapu layar, tepinya bergoyang seperti air. | amp=0.09, waves=3.0, soft=0.06, vertical=True |
| `trans.match_dissolve_luma` | Larut berdasarkan kecerahan: area gelap adegan lama berganti lebih dulu. | soft=0.3, invert=False |
| `trans.page_curl_fake` | Halaman terkelupas dari kanan ke kiri dengan lipatan berbayang. | shade=0.45 |
| `trans.paper_tear_reveal` | Kertas robek bergerigi dari atas ke bawah memperlihatkan adegan baru. | jag=0.07, rim=0.035, seed=2 |
| `trans.slide_push_down` | Adegan baru turun dari atas mendorong adegan lama ke bawah. | shadow=0.25 |
| `trans.slide_push_left` | Adegan baru mendorong adegan lama keluar ke kiri. | shadow=0.25 |
| `trans.slide_push_right` | Adegan baru mendorong adegan lama keluar ke kanan. | shadow=0.25 |
| `trans.slide_push_up` | Adegan baru naik dari bawah mendorong adegan lama ke atas (cocok 9:16). | shadow=0.25 |
| `trans.soft_radial_wipe` | Adegan baru tumbuh dari tengah dengan tepi lembut. | soft=0.4, cx=0.0, cy=0.0 |
| `trans.spin_zoom_swirl` | Pusaran berputar dengan zoom yang melarutkan adegan lama ke adegan baru. | turns=0.35, zoom=1.5 |
| `trans.split_doors_open` | Adegan lama terbelah dua dan pintunya bergeser membuka adegan baru. | shade=0.5 |
| `trans.star_shape_wipe` | Bintang membesar dari tengah layar membuka adegan baru. | points=5, soft=0.1 |
| `trans.zoom_through_blur` | Zoom menembus adegan lama lewat kabut emas hangat ke adegan baru. | zoom=1.9, haze=0.55 |

## Interior bawaan (scene.room) — `built-in`

`airport_lounge`, `art_studio_loft`, `bedroom_midnight`, `greenhouse_botanical`, `laundromat_2am`, `library_study`, `office_modern`, `ramen_izakaya`, `subway_car`

## Eksterior bawaan (scene.world) — `built-in`

`alleyway_lantern_night`, `city_street_crosswalk`, `coastal_cliff_lighthouse`, `lakeside_boardwalk`, `rooftop_skyline_deck`, `train_station_platform`

## Transisi bawaan (transition_in.kind) — `built-in`

`door_wipe`, `eyelid_blink`, `golden_bloom`, `lamppost_pan_wipe`, `leaf_gust`, `paper_plane`, `passerby_wipe`, `whip_pan`

## Gaya ending dramatis (scene.ending_style) — `built-in`

`breathing_stillness`, `cinema_letterbox_push`, `dutch_settle_resolve`, `grand_pull_back`, `horizon_tilt_up`, `intimate_push_in`

## Preset sudut kamera (scene.angle) — `built-in`

`dutch_tension`, `eye_level`, `high_angle_vulnerable`, `intimate_closeup`, `low_angle_hero`, `rear_horizon`, `wide_establishing`

## Mikro-gestur (scene.micro_gesture.kind) — `built-in`

`empathy.double_nod_encourage`, `empathy.gentle_head_tilt`, `empathy.glance_to_friend`, `empathy.silent_nod_empathy`, `everyday.coffee_sip_pause`, `everyday.phone_or_book_close`, `everyday.pocket_hands_calm`, `everyday.shoulder_shrug_honest`, `reflection.chin_thoughtful_rest`, `reflection.deep_relief_exhale`, `reflection.look_up_hope`, `reflection.warm_hand_heart`, `relational.arm_lean_together`, `relational.shared_toast_clink`, `relational.shoulder_touch`, `relational.subtle_wave_goodbye`

## Preset postur (lines[].posture) — `built-in`

`apologetic_bow`, `carrying_heavy`, `celebrate_relief`, `comforting_lean`, `confident_stand`, `curious_tilt`, `defensive_recoil`, `focused_typing`, `impatient_tap`, `laughing_back`, `lean_in_empathy`, `lean_on_railing`, `paused_breathe`, `proud_hands_hips`, `relaxed_sit`, `scrolling_phone`, `shielding_rain`, `shy_hunch`, `slumped_tired`, `staring_horizon`, `thinking_chin`, `waiting_bored`, `walking_casual`, `walking_hurried`

## Preset karakter bawaan rig (role) — `built-in`

`artist`, `athlete`, `barista`, `calm_parent`, `child`, `commuter`, `coworker`, `creative`, `creative_protag`, `doctor`, `elder_guide`, `exec`, `hijabi_friend`, `mentor`, `musician`, `passerby`, `scholar`, `skater`, `strict_parent`, `teen`

## Siklus aksi tubuh (action_pose_solver) — `built-in`

`climb`, `dig`, `float_idle`, `hold_carry`, `kick_off`, `pull_rope`, `strike`, `swim_flutter`, `swim_glide`

## Arena vertical_arena (story.arena) — `built-in`

`cliff_climb`, `ocean_dive`, `parallel_contrast`, `sky_tower`, `underground_dig`

## Mood pencahayaan (scene.mood) — `built-in`

`autumn_amber`, `bright_noon`, `cafe_warm_night`, `cozy_lamp_night`, `crisp_morning`, `golden_dawn`, `golden_hour`, `harsh_midday_heat`, `late_afternoon_slant`, `misty_sunrise`, `moonlit_silver`, `neon_midnight`, `office_fluorescent`, `overcast_mist`, `pink_sunset`, `pre_dawn_blue`, `purple_twilight`, `rainy_dusk`, `starlit_clarity`, `stormy_grey`, `subway_tungsten`, `tropical_high_sun`, `warm_afternoon`, `winter_pale`

## Cuaca (scene.weather) — `built-in`

`autumn_leaves`, `blizzard_gust`, `city_bokeh_lights`, `dandelion_seeds`, `drizzle_mist`, `fireflies`, `heat_shimmer`, `heavy_downpour`, `lightning_flash`, `morning_fog`, `rain_puddles`, `sakura_petals`, `snow_drift`, `sun_motes`

## Palet biome — `built-in`

`botanical`, `cosmic`, `cozy_studio`, `desert_temple`, `neon_city`, `ocean`, `rose_dusk`

## Palet mood — `built-in`

`cozy_study`, `daylight_boulevard`, `emerald_growth_lab`, `neon_midnight_mind`, `storm_to_sunrise`

## Gaya audio arena (audio.style) — `built-in`

`arena_pulse`, `deep_ocean`, `sky_rush`, `underground_grit`
