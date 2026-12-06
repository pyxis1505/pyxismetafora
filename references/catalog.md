# Katalog PyxisMetafora v17.0.0

Dibuat otomatis oleh `scripts/catalog.py --write` (773 item). Jangan diedit manual.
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
| Kendaraan sehari-hari (story: scene.set_props) | 24 |
| Perabot jalan & kehidupan kampung/kota (story: scene.set_props) | 25 |
| Tanaman & alam (story: scene.set_props) | 25 |
| Makanan & minuman (story: scene.set_props) | 34 |
| Perabot & peralatan rumah (story: scene.set_props) | 36 |
| Layar HP / UI / teks kinetik (story: scene.ui_cues) | 42 |
| Aktivitas harian karakter (story: scene.set_props[].action) | 42 |
| Suara foley sehari-hari (story: foley_cues) | 56 |
| Bank skenario kehidupan nyata (ide episode lengkap) | 53 |
| Interior bawaan (scene.room) | 9 |
| Eksterior bawaan (scene.world) | 6 |
| Transisi bawaan (transition_in.kind) | 8 |
| Gaya ending dramatis (scene.ending_style) | 6 |
| Preset sudut kamera (scene.angle) | 7 |
| Mikro-gestur (scene.micro_gesture.kind) | 16 |
| Preset postur (lines[].posture) | 24 |
| Preset karakter bawaan rig (role) | 20 |
| Siklus aksi tubuh (action_pose_solver) | 51 |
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

## Kendaraan sehari-hari (story: scene.set_props) — `vehicle_library`

| nama | deskripsi | parameter |
|---|---|---|
| `vehicle.airplane_far` | Pesawat penumpang jauh di langit dengan jejak awan tipis di belakangnya. | color=#90e0ef, t=0.0, scale=1.0 |
| `vehicle.ambulance_generic` | Ambulans generik putih dengan simbol plus lembut dan lampu atap berkedip pelan. | color=#e2e8f0, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.angkot_minibus` | Angkot minibus umum dengan jendela deret dan garis hias tanpa tulisan. | color=#3c84ba, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.bajaj_three_wheeler` | Kendaraan roda tiga bergaya bajaj dengan kabin tertutup dan roda tunggal di depan. | color=#d58a1b, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.becak` | Becak dengan kabin penumpang di depan, atap kanopi, dan pengayuh di belakang. | color=#d58a1b, travel, t=0.0, scale=1.0 |
| `vehicle.bicycle_city_basket` | Sepeda kota step-through dengan keranjang depan dan boncengan belakang. | color=#fb7185, travel, t=0.0, scale=1.0 |
| `vehicle.car_hatchback` | Mobil hatchback kecil serbaguna untuk keluarga atau kantor. | color=#fb7185, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.city_bus` | Bus kota panjang dengan jendela lebar, pintu, dan lampu depan. | color=#22b89b, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.commuter_train_car` | Gerbong kereta komuter dengan jendela deret, pintu, dan AC atap; bogie berputar. | color=#3c84ba, travel, t=0.0, scale=1.0 |
| `vehicle.delivery_van` | Van boks pengantar paket polos dengan kabin pengemudi dan pintu geser. | color=#fef3c7, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.ferry_small` | Kapal feri kecil dengan dua dek, jendela deret, cerobong berasap, dan lambung biru. | color=#e2e8f0, travel, t=0.0, scale=1.0 |
| `vehicle.garbage_truck` | Truk sampah dengan bak pemadat dan kabin pengemudi untuk petugas kebersihan. | color=#22b89b, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.gerobak_food_cart` | Gerobak pedagang dorong dengan atap terpal, lampu gantung, dan uap makanan. | color=#b27044, travel, t=0.0, scale=1.0 |
| `vehicle.helicopter_far` | Helikopter jauh dengan baling-baling berputar tipis dan ekor kecil. | color=#fb7185, t=0.0, scale=1.0 |
| `vehicle.kick_scooter` | Skuter dorong anak-anak dengan stang tinggi dan dua roda kecil. | color=#fb7185, travel, t=0.0, scale=1.0 |
| `vehicle.motor_bebek` | Motor bebek klasik dengan tangki dan jok panjang; cocok untuk boncengan. | color=#c44555, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.motor_scooter` | Motor matic sehari-hari: roda berputar sesuai jarak, lampu bisa mati, knalpot berasap. | color=#d1884e, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.ojek_helmet_hook` | Motor ojek dengan helm cadangan tergantung di stang dan besi pegangan boncengan. | color=#318570, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.perahu_fishing_boat` | Perahu nelayan bercadik yang mengayun lembut di atas air dengan bendera kecil. | color=#d1884e, travel, t=0.0, scale=1.0 |
| `vehicle.pickup_truck_vegetables` | Mobil bak terbuka pengangkut sayur dan buah ke pasar dengan terpal tipis. | color=#318570, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.school_bus_small` | Bus sekolah kecil berwarna kuning dengan jendela anak-anak dan pintu depan. | color=#ffb703, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.skateboard` | Papan skate dengan empat roda kecil yang berputar sesuai jarak. | color=#22b89b, travel, t=0.0, scale=1.0 |
| `vehicle.taxi_sedan_generic` | Taksi sedan generik berwarna cerah dengan lampu atap polos tanpa tulisan. | color=#fbbf24, travel, exhaust=1, t=0.0, scale=1.0 |
| `vehicle.wheelchair` | Kursi roda kosong dengan roda besar dan pegangan dorong, digambar dengan hormat. | color=#3c84ba, travel, t=0.0, scale=1.0 |

## Perabot jalan & kehidupan kampung/kota (story: scene.set_props) — `street_library`

| nama | deskripsi | parameter |
|---|---|---|
| `street.atm_booth_generic` | Bilik ATM generik dengan layar menyala lembut, tanpa logo atau tulisan. | color=#3c84ba, state=on, t=0.0, scale=1.0 |
| `street.bench_park` | Bangku taman kayu bersandaran dengan kaki besi melengkung. | color=#b27044, t=0.0, scale=1.0 |
| `street.billboard_blank` | Baliho kosong bergradasi lembut di atas dua tiang baja, siap diisi gambar nanti. | color=#7dd3fc, t=0.0, scale=1.0 |
| `street.bollard_post_row` | Deretan tiang pembatas trotoar pendek bergaris warna dengan kilau tipis. | color=#fbbf24, t=0.0, scale=1.0 |
| `street.bus_stop_shelter` | Halte bus beratap dengan bangku panjang dan panel info kosong bergradasi lembut. | color=#22b89b, t=0.0, scale=1.0 |
| `street.clothesline_with_laundry` | Tali jemuran di antara dua tiang dengan baju-baju warna lembut yang berayun mengikuti angin. | color=#fb7185, t=0.0, scale=1.0 |
| `street.fire_hydrant` | Hidran pemadam kebakaran pendek berkepala bulat dan dua nozel samping. | color=#c44555, t=0.0, scale=1.0 |
| `street.flag_pole` | Tiang bendera dengan kain warna-warni generik yang berkibar mulus dan bola emas di puncak. | color=#c44555, t=0.0, scale=1.0 |
| `street.food_stall_tenda` | Tenda warung pasar malam dengan kain bergaris, meja saji, uap, dan untaian lampu berkelip. | color=#fbbf24, t=0.0, scale=1.0 |
| `street.gate_kampung_arch` | Gapura kampung berhias dengan spanduk kosong, lampu-lampu kecil, dan bendera segitiga warna-warni. | color=#c44555, t=0.0, scale=1.0 |
| `street.mailbox_post` | Kotak surat berdiri di tiang kayu dengan bendera kecil yang berayun pelan. | color=#c44555, t=0.0, scale=1.0 |
| `street.motor_parking_row` | Deretan petak parkir motor bergaris putih dengan tiang meteran parkir kecil di ujungnya. | color=#3c84ba, t=0.0, scale=1.0 |
| `street.pos_ronda_hut` | Pos ronda kampung panggung kecil beratap genteng dengan bangku bambu dan kentongan menggantung. | color=#d1884e, t=0.0, scale=1.0 |
| `street.power_pole_with_wires` | Tiang listrik dengan palang, isolator, dan kabel tipis yang melengkung ke kiri-kanan. | color=#b27044, t=0.0, scale=1.0 |
| `street.road_sign_generic` | Rambu bundar generik bergambar panah tebal tanpa huruf, di tiang abu-abu. | color=#3c84ba, t=0.0, scale=1.0 |
| `street.shop_rolling_door` | Toko ruko dengan pintu rolling bergaris; progress 0 tertutup, 1 terbuka dan terlihat isi toko. | color=#5b697a, progress=0.0, t=0.0, scale=1.0 |
| `street.speed_bump_and_cones` | Polisi tidur bergaris kuning-gelap dengan dua kerucut lalu lintas oranye di kiri-kanan. | color=#d58a1b, t=0.0, scale=1.0 |
| `street.street_lamp_classic` | Lampu jalan klasik berlengan melengkung dengan lentera hangat yang berkedip halus. | color=#fbbf24, state=on, t=0.0, scale=1.0 |
| `street.street_lamp_modern` | Lampu jalan modern berlengan lurus dengan kepala LED datar dan kerucut cahaya. | color=#fef3c7, state=on, t=0.0, scale=1.0 |
| `street.street_vendor_umbrella` | Payung besar pedagang kaki lima dengan meja kecil, keranjang buah, dan tepi payung bergoyang. | color=#fb7185, t=0.0, scale=1.0 |
| `street.traffic_light` | Lampu lalu lintas tiang tunggal; state red/yellow/green atau cycle untuk siklus otomatis. | state=cycle, t=0.0, scale=1.0 |
| `street.trash_bins_set` | Tiga tempat sampah pilah (hijau, biru, kuning) berjajar dengan tutup dan kilau lembut. | color=#22b89b, t=0.0, scale=1.0 |
| `street.warung_kiosk_front` | Warung kecil beratap terpal bergaris dengan toples jajanan dan renteng sachet warna-warni tanpa merek. | color=#c44555, t=0.0, scale=1.0 |
| `street.water_tower_tank` | Tandon air di atas menara besi dengan tangga, tutup, dan kilau silinder. | color=#3c84ba, t=0.0, scale=1.0 |
| `street.zebra_crossing_strip` | Strip zebra cross di aspal gelap, dilihat dari samping jalan. | color=#e2e8f0, t=0.0, scale=1.0 |

## Tanaman & alam (story: scene.set_props) — `nature_library`

| nama | deskripsi | parameter |
|---|---|---|
| `nature.bamboo_cluster` | Rumpun bambu berruas dengan daun-daun runcing yang bergoyang pelan tertiup angin. | color=#318570, wind=1.0, t=0.0, scale=1.0 |
| `nature.banana_tree` | Pohon pisang berdaun lebar sobek-sobek dengan jantung ungu dan sesisir pisang menggantung. | color=#10b981, wind=1.0, t=0.0, scale=1.0 |
| `nature.beehive_tree_branch` | Dahan pohon dengan sarang lebah menggantung dan beberapa lebah terbang melingkar halus. | color=#fbbf24, wind=1.0, t=0.0, scale=1.0 |
| `nature.boulder_mossy` | Batu besar berlumut hijau di bagian atas dengan retakan halus dan rumput kecil di kaki. | color=#6c7b90, t=0.0, scale=1.0 |
| `nature.cactus_pot_desert` | Kaktus bertangan dua dalam pot tanah liat dengan bunga kecil di pucuknya. | color=#318570, wind=0.3, t=0.0, scale=1.0 |
| `nature.cherry_blossom_tree` | Pohon sakura berbatang gelap dengan awan bunga merah muda dan kelopak yang jatuh berulang mulus. | color=#ff8fa3, wind=1.0, t=0.0, scale=1.0 |
| `nature.coconut_palm` | Pohon kelapa tinggi melengkung dengan pelepah berayun dan sekumpulan kelapa muda. | color=#318570, wind=1.0, t=0.0, scale=1.0 |
| `nature.corn_stalks` | Rumpun batang jagung tinggi berdaun panjang melengkung dengan tongkol kuning di tengah batang. | color=#318570, wind=1.0, t=0.0, scale=1.0 |
| `nature.fallen_leaves_pile` | Tumpukan daun gugur oranye-cokelat dengan beberapa daun yang beterbangan pelan tertiup angin. | color=#d58a1b, wind=1.0, t=0.0, scale=1.0 |
| `nature.flower_bed_mixed` | Bedeng bunga campuran dengan tanah gembur dan bunga aneka warna lembut yang bergoyang pelan. | color=#ff8fa3, wind=1.0, t=0.0, scale=1.0 |
| `nature.flower_bush_hibiscus` | Semak kembang sepatu rimbun dengan bunga merah muda besar berputik kuning yang bergoyang. | color=#ff6b8b, wind=1.0, t=0.0, scale=1.0 |
| `nature.frangipani_tree` | Pohon kamboja berbatang berkelok dengan daun lonjong dan bunga putih-merah muda berpusat kuning. | color=#318570, wind=1.0, t=0.0, scale=1.0 |
| `nature.grass_tufts` | Beberapa rumpun rumput lembut yang meliuk ke arah angin dengan nuansa hijau cerah. | color=#a3e635, wind=1.0, t=0.0, scale=1.0 |
| `nature.lotus_pond_leaves` | Kolam kecil dengan daun teratai bundar dan dua bunga merah muda yang mengapung dan berayun. | color=#ff8fa3, wind=1.0, t=0.0, scale=1.0 |
| `nature.mango_tree_fruiting` | Pohon mangga rindang berbuah, dengan buah kuning-oranye yang bergoyang di antara daun. | color=#318570, wind=1.0, t=0.0, scale=1.0 |
| `nature.moon_and_stars_cluster` | Bulan sabit bercahaya lembut dikelilingi bintang yang berkelap-kelip bergantian. | color=#fef3c7, t=0.0, scale=1.0 |
| `nature.mushroom_cluster` | Segerombol jamur berbintik krem, topi merah-merah muda dan batang pucat di atas rumput lembap. | color=#c44555, t=0.0, scale=1.0 |
| `nature.pine_tree` | Pohon pinus bertingkat kerucut dengan sisi terang di kiri dan bayangan hijau tua di kanan. | color=#0d4a42, wind=1.0, t=0.0, scale=1.0 |
| `nature.rain_tree_large` | Pohon trembesi besar berkanopi payung lebar yang meneduhi halaman atau jalan kampung. | color=#318570, wind=1.0, t=0.0, scale=1.0 |
| `nature.rainbow_arc` | Pelangi melengkung lembut dengan tujuh pita transparan yang menyala perlahan. | color=#fb7185, t=0.0, scale=1.0 |
| `nature.rice_plants_row` | Barisan padi di sawah; progress 0 hijau muda tegak, 1 menguning dengan bulir menunduk siap panen. | color=#a3e635, wind=1.0, progress=0.0, t=0.0, scale=1.0 |
| `nature.river_rocks` | Tumpukan batu sungai halus berbagai ukuran dengan sisi terang di atas dan bayangan lembut. | color=#957463, t=0.0, scale=1.0 |
| `nature.small_waterfall_loop` | Air terjun kecil dari tebing batu dengan aliran putih-biru berulang mulus dan percikan di dasar. | color=#957463, t=0.0, scale=1.0 |
| `nature.sunflower` | Bunga matahari tinggi berkelopak emas dan cakram cokelat yang bergoyang dan menunduk ringan. | color=#fbbf24, wind=1.0, t=0.0, scale=1.0 |
| `nature.vines_hanging` | Sulur hijau menjuntai dari atas dengan daun-daun hati yang berayun dengan jeda berbeda. | color=#318570, wind=1.0, t=0.0, scale=1.0 |

## Makanan & minuman (story: scene.set_props) — `food_library`

| nama | deskripsi | parameter |
|---|---|---|
| `food.bakso_bowl` | Bakso kuah hangat: bola daging, mie, tahu, bawang goreng, dan uap. | t=0.0, scale=1.0, progress |
| `food.birthday_cake_candles` | Kue ulang tahun dua tingkat dengan lilin menyala yang berkedip; state 'blown' = padam berasap. | state=lit, t=0.0, scale=1.0, progress |
| `food.boba_milk_tea` | Boba milk tea: pearl hitam di dasar, teh susu krem, sedotan besar. | t=0.0, scale=1.0, progress |
| `food.bread_and_jam` | Roti tawar berselai stroberi di piring, lengkap dengan stoples selai polos dan pisau. | t=0.0, scale=1.0, progress |
| `food.bubur_ayam_bowl` | Bubur ayam hangat dengan suwiran ayam, cakwe, bawang goreng, dan daun bawang. | t=0.0, scale=1.0, progress |
| `food.burger` | Burger berlapis: roti wijen, selada, tomat, keju, dan patty daging. | t=0.0, scale=1.0, progress |
| `food.es_cendol_glass` | Es cendol: cendol hijau, santan, gula aren, dan serutan es. | t=0.0, scale=1.0, progress |
| `food.es_kelapa_muda` | Es kelapa muda: kelapa hijau terbuka dengan sedotan, sendok, dan daging kelapa. | t=0.0, scale=1.0, progress |
| `food.es_teh_glass` | Es teh manis dalam gelas tinggi: es batu bergoyang, embun mengalir. | t=0.0, scale=1.0, progress |
| `food.fried_chicken_box` | Kotak kertas ayam goreng renyah dan kentang goreng, tanpa merek. | t=0.0, scale=1.0, progress |
| `food.fruit_basket_tropical` | Keranjang buah tropis: rambutan, mangga, dan pisang segar. | t=0.0, scale=1.0, progress |
| `food.gorengan_basket` | Keranjang gorengan hangat: bakwan, tempe, dan pisang goreng, plus cabai rawit. | t=0.0, scale=1.0, progress |
| `food.instant_noodle_bowl` | Mi instan rebus polos dalam mangkuk, dengan telur dan sawi, masih mengepul. | t=0.0, scale=1.0, progress |
| `food.jus_alpukat_glass` | Jus alpukat kental dengan saus cokelat, sedotan, dan busa tipis. | t=0.0, scale=1.0, progress |
| `food.ketupat_pair` | Sepasang ketupat anyaman janur, siap menemani opor di hari raya. | t=0.0, scale=1.0, progress |
| `food.kopi_sachet_cup` | Cangkir kopi sachet dengan bungkus sachet kosong tergeletak di samping. | t=0.0, scale=1.0, progress |
| `food.kopi_tubruk_glass` | Kopi tubruk di gelas kecil dengan ampas di dasar, piring alas, dan uap. | t=0.0, scale=1.0, progress |
| `food.kue_lapis_slices` | Irisan kue lapis berlapis merah muda dan putih di atas piring kecil. | t=0.0, scale=1.0, progress |
| `food.martabak_box` | Kotak martabak manis terbuka, potongan bersusun dengan cokelat dan keju. | t=0.0, scale=1.0, progress |
| `food.mie_ayam_bowl` | Semangkuk mie ayam: mie kuning, ayam kecap, sawi, dan taburan daun bawang. | t=0.0, scale=1.0, progress |
| `food.nasi_bungkus_banana_leaf` | Nasi bungkus daun pisang terbuka: nasi, orek tempe, telur, dan sambal. | t=0.0, scale=1.0, progress |
| `food.nasi_goreng_plate_with_egg` | Sepiring nasi goreng dengan telur mata sapi, irisan timun-tomat, dan kerupuk. | t=0.0, scale=1.0, progress |
| `food.packed_lunch_rantang` | Rantang susun tiga: bekal makan siang dari rumah dengan gagang kawat. | t=0.0, scale=1.0, progress |
| `food.pizza_slice` | Sepotong pizza keju dengan pepperoni, daun basil, dan keju yang menetes. | t=0.0, scale=1.0, progress |
| `food.rendang_plate` | Piring nasi Padang: rendang daging, nasi putih, daun singkong, sambal hijau. | t=0.0, scale=1.0, progress |
| `food.rice_cooker_scoop_bowl` | Semangkuk nasi putih panas dengan centong, uapnya terus mengepul. | t=0.0, scale=1.0, progress |
| `food.sate_skewers_plate` | Sepiring sate ayam dengan bumbu kacang dan dua potong lontong. | t=0.0, scale=1.0, progress |
| `food.snack_jars_toples` | Dua toples kue Lebaran berisi nastar, kastengel, dan putri salju. | t=0.0, scale=1.0, progress |
| `food.soto_bowl` | Soto ayam kuah kuning dengan telur rebus, suwiran ayam, dan jeruk nipis. | t=0.0, scale=1.0, progress |
| `food.street_corn_bakar` | Jagung bakar dengan kelobot, olesan mentega, dan jelaga bakaran. | t=0.0, scale=1.0, progress |
| `food.teh_botol_style_bottle` | Botol kaca teh manis polos tanpa label, berembun dan dingin. | t=0.0, scale=1.0, progress |
| `food.tempe_tahu_plate` | Piring tahu dan tempe goreng dengan cabai rawit dan sambal. | t=0.0, scale=1.0, progress |
| `food.water_galon_glass` | Segelas air putih dari galon dengan gelembung kecil yang naik. | t=0.0, scale=1.0, progress |
| `food.watermelon_slices` | Dua irisan semangka merah segar dengan biji hitam dan kulit hijau. | t=0.0, scale=1.0, progress |

## Perabot & peralatan rumah (story: scene.set_props) — `furniture_library`

| nama | deskripsi | parameter |
|---|---|---|
| `furniture.air_conditioner_wall` | AC dinding dengan lampu indikator dan garis angin dingin yang mengalir ke bawah. | t=0.0, scale=1.0, progress |
| `furniture.armchair_reading` | Kursi baca empuk dengan sandaran tinggi, kaki kayu, dan selimut tipis. | t=0.0, scale=1.0, progress |
| `furniture.bathroom_bucket_gayung` | Ember mandi plastik dengan gayung bergagang panjang, tetesan jatuh membuat riak. | t=0.0, scale=1.0, progress |
| `furniture.bed_single_kos` | Kasur single ala kos dengan bantal dan selimut; state 'neat' rapi, 'messy' berantakan (progress 0..1 juga bisa). | state=neat, t=0.0, scale=1.0, progress |
| `furniture.bookshelf_filled` | Rak buku tinggi berisi banyak buku berwarna dan beberapa pajangan kecil. | t=0.0, scale=1.0, progress |
| `furniture.bunk_bed` | Ranjang tingkat dua dengan tangga, pagar atas, dan dua kasur berselimut. | t=0.0, scale=1.0, progress |
| `furniture.calendar_wall_hanging` | Kalender dinding bergrid kosong (tanpa tanggal nyata); progress 0..1 menandai hari yang sudah dicoret. | t=0.0, scale=1.0, progress |
| `furniture.ceiling_fan` | Kipas angin langit-langit tiga bilah dengan baling berputar; state 'off' diam. | t=0.0, scale=1.0, progress |
| `furniture.clothes_rack_jemuran_indoor` | Jemuran lipat dalam ruangan berisi kaos, handuk, dan celana yang bergoyang pelan. | t=0.0, scale=1.0, progress |
| `furniture.cupboard_kitchen_wall` | Lemari dapur gantung dua pintu dengan gagang bulat dan sisi pintu menyala lembut. | t=0.0, scale=1.0, progress |
| `furniture.dining_table_set` | Meja makan kayu dengan empat kursi, siap untuk makan bersama keluarga. | t=0.0, scale=1.0, progress |
| `furniture.dish_rack_rak_piring` | Rak piring kawat berisi piring berdiri dan gelas terbalik, dengan nampan penampung. | t=0.0, scale=1.0, progress |
| `furniture.floor_mat_tikar` | Tikar anyaman pandan terbentang di lantai, pola kotak sederhana dan tepi rapi. | t=0.0, scale=1.0, progress |
| `furniture.fridge_two_door` | Kulkas dua pintu dengan magnet; state 'open' (atau progress 0..1) membuka pintu bawah dan menunjukkan isi. | state=closed, t=0.0, scale=1.0, progress |
| `furniture.gas_stove_with_pan` | Kompor gas dua tungku dengan wajan di atas, api biru yang berkedip dan uap tipis. | t=0.0, scale=1.0, progress |
| `furniture.ironing_board_iron` | Meja setrika lipat dengan setrika uap yang mengepulkan uap tipis. | t=0.0, scale=1.0, progress |
| `furniture.kitchen_sink_with_tap` | Meja cuci piring dengan bak, keran leher angsa, dan tetesan air yang jatuh berulang. | t=0.0, scale=1.0, progress |
| `furniture.laundry_basket` | Keranjang cucian plastik berlubang-lubang dengan baju yang menjuntai keluar. | t=0.0, scale=1.0, progress |
| `furniture.lpg_cylinder_3kg` | Tabung gas elpiji 3 kg polos berwarna hijau, lengkap dengan katup dan pegangan atas. | t=0.0, scale=1.0, progress |
| `furniture.mosquito_coil_smoke` | Obat nyamuk bakar spiral di dudukan logam, ujung membara dan asap melingkar naik. | t=0.0, scale=1.0, progress |
| `furniture.plastic_chair_stack` | Tumpukan kursi plastik monoblok khas warung dan hajatan; `progress` 0..1 mengurangi jumlah kursi. | color=#c44555, t=0.0, scale=1.0, progress |
| `furniture.potted_plant_corner_large` | Tanaman hias besar di pot tanah liat dengan daun lebar yang melambai pelan. | t=0.0, scale=1.0, progress |
| `furniture.prayer_mat_rolled` | Sajadah polos tergulung rapi di lantai, dengan tepi bergaris sederhana. | t=0.0, scale=1.0, progress |
| `furniture.rice_cooker` | Penanak nasi dengan lampu indikator dan uap; state 'cook' (menanak, uap deras) atau 'warm' (hangat). | state=cook, t=0.0, scale=1.0, progress |
| `furniture.sapu_and_pengki` | Sapu ijuk bersandar dengan pengki dan sedikit debu di lantai. | t=0.0, scale=1.0, progress |
| `furniture.shoe_rack` | Rak sepatu tiga tingkat berisi sandal jepit, sepatu sekolah, dan sneakers. | t=0.0, scale=1.0, progress |
| `furniture.sofa_fabric` | Sofa kain tiga dudukan dengan bantal sandaran, cocok untuk ruang tamu. | t=0.0, scale=1.0, progress |
| `furniture.stand_fan` | Kipas angin berdiri dengan baling berputar dan kepala yang menoleh pelan (osilasi). | t=0.0, scale=1.0, progress |
| `furniture.standing_mirror` | Cermin berdiri berbingkai kayu dengan kilau yang bergeser pelan. | t=0.0, scale=1.0, progress |
| `furniture.study_desk_with_drawer` | Meja belajar kayu dengan laci, buku, dan alat tulis di atasnya. | t=0.0, scale=1.0, progress |
| `furniture.tv_stand_with_tv` | TV layar datar di atas meja TV; state 'on' (layar menyala dan berpendar), 'off', atau 'standby'. | state=on, t=0.0, scale=1.0, progress |
| `furniture.wall_clock_round_large` | Jam dinding bulat besar berbingkai tebal dengan penunjuk hijau toska; detiknya menyapu halus dan `progress` mengatur jam. | t=0.0, scale=1.0, progress |
| `furniture.wardrobe_lemari` | Lemari pakaian dua pintu; state 'open' (atau progress 0..1) membuka pintu kiri dan memperlihatkan baju. | state=closed, t=0.0, scale=1.0, progress |
| `furniture.washing_machine` | Mesin cuci pintu depan dengan drum berputar berisi cucian; state 'run' memutar drum, 'idle' diam. | state=run, t=0.0, scale=1.0, progress |
| `furniture.water_dispenser_galon` | Dispenser air dengan galon terbalik, keran panas-dingin, gelembung naik, dan tetesan kecil. | t=0.0, scale=1.0, progress |
| `furniture.window_curtains` | Jendela dengan gorden tebal yang bergoyang ditiup angin dan cahaya pagi di luar. | t=0.0, scale=1.0, progress |

## Layar HP / UI / teks kinetik (story: scene.ui_cues) — `ui_widget_library`

| nama | deskripsi | parameter |
|---|---|---|
| `ui.alarm_ringing_screen` | Layar alarm berdering dengan lonceng bergetar, tombol tunda dan stop. | text=05:30, items, accent |
| `ui.bank_balance_card` | Kartu saldo bank, angka berputar dari nilai awal ke akhir. | text=Saldo, items, accent, start=2450000, end=180000, delta |
| `ui.battery_low_warning` | Peringatan baterai lemah dengan ikon berkedip. | text=Baterai lemah, items, accent, start=20, end=8 |
| `ui.big_number_counter` | Angka besar yang menghitung, mis. 'Hari ke- 365'. | text=Hari ke-, items, accent, start=1, end=365, sub=tanpa libur |
| `ui.budget_pie_chart` | Diagram lingkaran anggaran dengan irisan menyapu animasi. | text=Rp 3,5 jt, items, accent |
| `ui.calendar_month_highlight` | Kalender sebulan dengan satu tanggal disorot lingkaran. | text=Maret, items, accent, day=17, start=2, days=31 |
| `ui.caption_highlight_marker` | Teks dengan sapuan spidol di belakang kata kunci. | text, items, accent, keyword=tetap jalan, size=52 |
| `ui.caption_word_pop` | Teks narasi muncul kata demi kata dengan efek pop. | text, items, accent, size=54 |
| `ui.chapter_title_card` | Kartu judul bab dengan nomor besar transparan dan garis tumbuh. | text, items, accent, label=BAB, number=02 |
| `ui.chat_thread` | Percakapan chat: gelembung muncul satu per satu dengan titik mengetik. | text=Dina, items, accent |
| `ui.comment_stream_scrolling` | Daftar komentar yang bergulir ke atas terus-menerus. | text, items, accent |
| `ui.countdown_timer` | Hitung mundur melingkar dengan cincin menyusut dan denyut tiap detik. | text, items, accent, start=10 |
| `ui.delivery_tracking_map` | Peta pelacakan kurir: garis rute dengan titik bergerak. | text, items, accent |
| `ui.email_inbox_count` | Ikon amplop dengan lencana jumlah surel belum dibaca. | text=Kotak Masuk, items, accent, count=128 |
| `ui.ewallet_payment_qr` | Kartu bayar dompet digital dengan pola kode QR abstrak dan garis pindai. | text, items, accent, amount=Rp 25.000 |
| `ui.exam_score_card` | Kartu hasil ujian: cincin nilai terisi, angka naik, stempel lulus. | text=Hasil Ujian, items, accent, score=86 |
| `ui.follower_counter_rolling` | Hitungan pengikut berputar seperti odometer. | text=Pengikut, items, accent, start=980, end=1000 |
| `ui.job_application_status` | Status lamaran kerja: melamar, wawancara, tawaran. | text, items, accent, step=2 |
| `ui.like_heart_counter` | Hati berdenyut dengan angka suka yang menghitung naik. | text, items, accent, value=1284 |
| `ui.lower_third_name_role` | Strip nama dan peran di bagian bawah layar dengan sapuan masuk. | text=Pak Slamet, items, accent, role |
| `ui.map_pin_drop` | Pin lokasi jatuh dengan pantulan dan riak air di titik mendarat. | text=Kosan, items, accent |
| `ui.missed_call_card` | Kartu panggilan tak terjawab dengan tombol telepon balik. | text, items, accent |
| `ui.music_player_mini` | Pemutar musik mini dengan bilah kemajuan dan equalizer. | text, items, accent |
| `ui.online_shop_cart` | Keranjang belanja daring dengan jumlah barang dan tombol bayar. | text=Keranjang, items, accent, total=Rp 116.000 |
| `ui.phone_frame_handheld` | Bingkai ponsel yang dipegang dengan slot layar untuk konten. | text=09:41, items, accent, content |
| `ui.push_notification_banner` | Banner notifikasi dorong dengan ikon lonceng bergetar. | text=Pesan baru, items, accent |
| `ui.question_poll_card` | Kartu polling 2-4 pilihan dengan batang suara yang terisi. | text, items, accent, votes |
| `ui.quote_card_glass` | Kartu kutipan kaca dengan tanda petik dan teks muncul bertahap. | text, items, accent |
| `ui.ride_hailing_eta_card` | Kartu ojek/taksi daring: perkiraan tiba menghitung mundur. | text, items, accent, start_min=6, end_min=1 |
| `ui.salary_slip_simple` | Slip gaji sederhana dengan batang komponen dan total diterima. | text=Slip Gaji, items, accent |
| `ui.screen_time_report_bars` | Laporan waktu layar mingguan dengan batang tumbuh. | text=6j 42m, items, accent |
| `ui.signal_wifi_bars` | Ikon sinyal seluler dan wifi yang terisi bertahap. | text, items, accent, level=3, wifi=3 |
| `ui.social_feed_post` | Kiriman media sosial dengan foto, tombol suka, dan hitungan suka naik. | text=kosan_diaries, items, accent, likes=12840 |
| `ui.stat_compare_bars` | Dua batang statistik tumbuh untuk membandingkan nilai. | text, items, accent |
| `ui.story_progress_bars` | Bilah kemajuan cerita: yang lalu penuh, yang sekarang terisi. | text, items, accent, count=5, current=2 |
| `ui.timestamp_card` | Kartu penanda waktu bergaya jam dengan titik dua berkedip. | text=23:49, items, accent |
| `ui.todo_checklist_ticking` | Daftar tugas yang dicentang satu per satu. | text=Hari ini, items, accent |
| `ui.transfer_success_receipt` | Struk transfer berhasil dengan centang menggambar diri. | text, items, accent |
| `ui.typing_indicator` | Tiga titik mengetik yang memantul. | text, items, accent |
| `ui.video_call_split` | Panggilan video layar terbagi dua dengan kontrol dan timer. | text, items, accent |
| `ui.voice_note_bubble` | Gelembung pesan suara dengan gelombang suara bergerak. | text, items, accent, duration=23 |
| `ui.weather_widget` | Widget cuaca: matahari berputar, awan melayang, ramalan tiga waktu. | text=Yogyakarta, items, accent, temp=31, label=Cerah berawan |

## Aktivitas harian karakter (story: scene.set_props[].action) — `daily_action_library`

| nama | deskripsi | parameter |
|---|---|---|
| `daily.brush_teeth` | Menggosok gigi, tangan bolak-balik di depan mulut. | cycle_hz=0.9, intensity=1.0, sitting=False, props_hint |
| `daily.carry_box_moving_house` | Mengangkat kardus besar saat pindahan, langkah berat di tempat. | cycle_hz=0.6, intensity=1.0, sitting=False, props_hint |
| `daily.carry_galon_shoulder` | Memanggul galon air di bahu sambil berjalan di tempat. | cycle_hz=0.7, intensity=1.0, sitting=False, props_hint |
| `daily.carry_groceries` | Menenteng dua kantong belanja di sisi badan sambil berjalan di tempat. | cycle_hz=0.8, intensity=1.0, sitting=False, props_hint |
| `daily.chop_vegetables` | Mengiris sayur di talenan, pisau naik-turun cepat. | cycle_hz=0.7, intensity=1.0, sitting=False, props_hint |
| `daily.clap_cheer` | Bertepuk tangan bersorak sambil sedikit melompat. | cycle_hz=1.0, intensity=1.0, sitting=False, props_hint |
| `daily.cook_stir_wok` | Menumis di wajan, satu tangan mengaduk melingkar. | cycle_hz=0.8, intensity=1.0, sitting=False, props_hint |
| `daily.feed_cat_crouch` | Jongkok menaruh makanan untuk kucing. | cycle_hz=0.4, intensity=1.0, sitting=False, props_hint |
| `daily.fold_clothes` | Melipat baju di atas meja, tangan merapikan lipatan. | cycle_hz=0.5, intensity=1.0, sitting=False, props_hint |
| `daily.hail_ojek_raise_hand` | Mengacungkan tangan memanggil ojek atau angkot di pinggir jalan. | cycle_hz=0.6, intensity=1.0, sitting=False, props_hint |
| `daily.handshake_reach` | Mengulurkan tangan untuk bersalaman. | cycle_hz=0.35, intensity=1.0, sitting=False, props_hint |
| `daily.hang_laundry` | Menjemur cucian, tangan meraih tali jemuran di atas. | cycle_hz=0.5, intensity=1.0, sitting=False, props_hint |
| `daily.hug_open_arms` | Membuka lengan lalu memeluk (satu figur, menghadap lawan peluk). | cycle_hz=0.3, intensity=1.0, sitting=False, props_hint |
| `daily.iron_clothes` | Menyetrika baju, satu tangan mendorong setrika maju-mundur. | cycle_hz=0.6, intensity=1.0, sitting=False, props_hint |
| `daily.jog_in_place` | Jogging di tempat dengan ayunan lengan. | cycle_hz=1.4, intensity=1.0, sitting=False, props_hint |
| `daily.lift_heavy_squat` | Mengangkat beban dengan teknik benar: tekuk lutut, punggung lurus. | cycle_hz=0.35, intensity=1.0, sitting=False, props_hint |
| `daily.look_around_lost` | Celingak-celinguk kebingungan sambil menggaruk kepala. | cycle_hz=0.35, intensity=1.0, sitting=False, props_hint |
| `daily.mop_floor` | Mengepel lantai dengan gerakan menyapu berulang. | cycle_hz=0.5, intensity=1.0, sitting=False, props_hint |
| `daily.phone_call_ear` | Menelepon dengan ponsel di telinga, kepala sedikit miring. | cycle_hz=0.4, intensity=1.0, sitting=False, props_hint |
| `daily.pray_hands_raised_generic` | Berdoa dengan kedua telapak tangan terbuka, lalu mengusap wajah (netral dan hormat). | cycle_hz=0.2, intensity=1.0, sitting=False, props_hint |
| `daily.present_pointing` | Presentasi menunjuk papan, tangan lain menjelaskan. | cycle_hz=0.4, intensity=1.0, sitting=False, props_hint |
| `daily.push_cart_vendor` | Mendorong gerobak dagangan dengan langkah mantap. | cycle_hz=0.6, intensity=1.0, sitting=False, props_hint |
| `daily.read_book_standing` | Membaca buku sambil berdiri, sesekali membalik halaman. | cycle_hz=0.3, intensity=1.0, sitting=False, props_hint |
| `daily.read_phone_scroll` | Menunduk melihat ponsel dan menggulir dengan jempol. | cycle_hz=0.8, intensity=1.0, sitting=False, props_hint |
| `daily.sell_call_out` | Pedagang berteriak menawarkan dagangan, satu tangan di sisi mulut. | cycle_hz=0.6, intensity=1.0, sitting=False, props_hint |
| `daily.sit_chat_gesture` | Duduk mengobrol sambil bergestur dengan tangan. | cycle_hz=0.5, intensity=1.0, sitting=True, props_hint, seat_top=31.0 |
| `daily.sit_drink_glass` | Duduk minum dari gelas, kepala sedikit menengadah. | cycle_hz=0.35, intensity=1.0, sitting=True, props_hint, seat_top=31.0 |
| `daily.sit_eat_spoon` | Makan duduk menyuap dengan sendok dari piring di meja. | cycle_hz=0.4, intensity=1.0, sitting=True, props_hint, seat_top=31.0 |
| `daily.sit_slumped_sleep` | Tertidur sambil duduk, badan dan kepala terkulai. | cycle_hz=0.25, intensity=1.0, sitting=True, props_hint, seat_top=31.0 |
| `daily.squat_rest` | Jongkok santai beristirahat dengan lengan bertumpu di lutut. | cycle_hz=0.2, intensity=1.0, sitting=False, props_hint |
| `daily.stretch_morning` | Bangun pagi dan merentangkan tangan ke atas. | cycle_hz=0.3, intensity=1.0, sitting=False, props_hint |
| `daily.sweep_floor` | Menyapu lantai dengan sapu, badan agak membungkuk. | cycle_hz=0.6, intensity=1.0, sitting=False, props_hint |
| `daily.take_selfie` | Berswafoto, tangan terulur ke depan dan kepala bergaya. | cycle_hz=0.5, intensity=1.0, sitting=False, props_hint |
| `daily.type_laptop_standing_desk` | Mengetik di laptop sambil berdiri di meja tinggi. | cycle_hz=1.0, intensity=1.0, sitting=False, props_hint |
| `daily.wait_check_watch` | Menunggu sambil melihat jam tangan dan mengetuk-ngetukkan kaki. | cycle_hz=0.3, intensity=1.0, sitting=False, props_hint |
| `daily.wash_dishes` | Mencuci piring di bak cuci, kepala menunduk. | cycle_hz=0.7, intensity=1.0, sitting=False, props_hint |
| `daily.water_plants` | Menyiram tanaman dengan gembor, miring pelan. | cycle_hz=0.4, intensity=1.0, sitting=False, props_hint |
| `daily.wave_goodbye_both` | Melambai perpisahan dengan dua tangan. | cycle_hz=0.9, intensity=1.0, sitting=False, props_hint |
| `daily.wave_hello` | Melambai menyapa dengan satu tangan. | cycle_hz=0.9, intensity=1.0, sitting=False, props_hint |
| `daily.wipe_sweat_tired` | Menyeka keringat di dahi, napas terengah. | cycle_hz=0.5, intensity=1.0, sitting=False, props_hint |
| `daily.write_notes_desk` | Menulis catatan di meja sambil duduk. | cycle_hz=0.6, intensity=1.0, sitting=True, props_hint, seat_top=31.0 |
| `daily.yawn_stretch` | Menguap sambil satu tangan menutup mulut dan satu menggeliat. | cycle_hz=0.3, intensity=1.0, sitting=False, props_hint |

## Suara foley sehari-hari (story: foley_cues) — `foley_library`

| nama | deskripsi | parameter |
|---|---|---|
| `foley.angkot_horn_short` | Klakson angkot pendek dua nada, tit-tiiit, generik. | dur=1.0, loop=False |
| `foley.bicycle_bell` | Bel sepeda berdering ting-ting. | dur=1.5, loop=False |
| `foley.birds_morning` | Kicau burung bersahutan di pagi hari. | dur=6.0, loop=True |
| `foley.broom_sweep_strokes` | Sapu lidi menyapu lantai dengan gesekan panjang. | dur=3.0, loop=False |
| `foley.camera_shutter` | Rana kamera: dua klik mekanis cepat. | dur=0.5, loop=False |
| `foley.cicadas_evening` | Jangkrik dan tonggeret bernyanyi menjelang malam. | dur=5.0, loop=True |
| `foley.clock_tick_loop` | Jam dinding berdetik tik-tok tiap detik. | dur=4.0, loop=True, xf=0.05 |
| `foley.coin_drop` | Koin jatuh, memantul lalu berputar sampai diam. | dur=1.3, loop=False |
| `foley.crowd_market_murmur` | Gumam keramaian pasar tradisional, tawar-menawar dan langkah. | dur=5.0, loop=True |
| `foley.dish_wash_splash` | Cuci piring: percikan air, gelembung busa, denting piring. | dur=3.0, loop=False |
| `foley.door_close_soft` | Pintu ditutup pelan, bunyi gedebuk lembut lalu klik kunci. | dur=0.7, loop=False |
| `foley.door_knock` | Ketukan pintu kayu, jumlah ketukan bisa diatur. | dur=1.4, loop=False, n_knocks=3 |
| `foley.door_open_creak` | Pintu kayu dibuka dengan derit engsel dan klik gerendel. | dur=1.4, loop=False |
| `foley.fan_whirr_loop` | Kipas angin berputar stabil, desir baling-baling. | dur=3.0, loop=True |
| `foley.footsteps_gravel` | Langkah kaki di kerikil, gemeretak butiran kecil. | dur=4.0, loop=False, count=6, pace=0.6 |
| `foley.footsteps_slippers` | Langkah sandal jepit di lantai, plak-plak dan gesekan. | dur=4.0, loop=False, count=7, pace=0.5 |
| `foley.footsteps_tile` | Langkah kaki di lantai keramik, tumit keras bergema. | dur=4.0, loop=False, count=6, pace=0.55 |
| `foley.footsteps_wood` | Langkah kaki di lantai papan kayu, berderak hangat. | dur=4.0, loop=False, count=6, pace=0.6 |
| `foley.fridge_hum_open` | Dengung kulkas 50 Hz, lalu pintu dibuka dengan hisapan karet. | dur=3.0, loop=False |
| `foley.frogs_night` | Kodok dan jangkrik sawah bersahutan di malam hari. | dur=5.0, loop=True |
| `foley.frying_sizzle` | Minyak panas mendesis dan meletup saat menggoreng. | dur=3.0, loop=True |
| `foley.gecko_cicak_chirp` | Cicak berdecak tek-tek-tek-tek di dinding. | dur=2.2, loop=False |
| `foley.glass_set_down` | Gelas diletakkan di meja, dentang kaca dan ketukan dasar. | dur=0.9, loop=False |
| `foley.kettle_boil_whistle` | Air dalam ketel mendidih hingga peluit melengking, lalu klik mati. | dur=4.0, loop=False |
| `foley.keyboard_typing` | Mengetik di keyboard, ritme bisa diatur (ketukan per detik). | dur=3.0, loop=False, rhythm=6.0 |
| `foley.keys_jingle` | Segenggam kunci berkerincing saat diangkat. | dur=1.1, loop=False |
| `foley.kids_playground_far` | Suara anak-anak bermain di kejauhan, teriak dan tawa. | dur=5.0, loop=True |
| `foley.message_send_whoosh` | Whoosh halus saat pesan terkirim. | dur=0.7, loop=False |
| `foley.mosquito_buzz` | Nyamuk berdengung mendekat dan menjauh di dekat telinga. | dur=3.5, loop=True |
| `foley.motorbike_pass_by` | Sepeda motor lewat dari kiri ke kanan dengan efek doppler. | dur=4.0, loop=False, pan_from=-0.85, pan_to=0.85 |
| `foley.mouse_click` | Klik mouse, tik tekan dan lepas. | dur=0.3, loop=False |
| `foley.notification_soft_chime` | Nada notifikasi lembut dua not, generik. | dur=1.4, loop=False |
| `foley.ocean_waves_shore` | Ombak berdebur di tepi pantai, naik, pecah, lalu surut. | dur=8.0, loop=True |
| `foley.office_ac_room_tone` | Dengung halus AC dan ruang kantor yang sepi. | dur=4.0, loop=True |
| `foley.paper_page_turn` | Membalik halaman kertas, kresek singkat. | dur=1.2, loop=False |
| `foley.pen_scribble` | Pena menggores dan mencoret kertas. | dur=2.2, loop=False |
| `foley.phone_vibrate` | Ponsel bergetar di atas meja kayu, dua denyut. | dur=1.5, loop=False |
| `foley.pillow_flop` | Bantal dilempar ke kasur, empuk dan berkresek. | dur=0.8, loop=False |
| `foley.pouring_water` | Air dituang ke gelas, nada gelembung naik saat penuh. | dur=3.0, loop=False |
| `foley.printer_feed` | Printer menarik kertas: motor langkah dan gesekan rol. | dur=2.8, loop=False |
| `foley.rain_on_roof_tin` | Hujan deras menimpa atap seng, tetesan nyaring dan dengung. | dur=4.0, loop=True |
| `foley.rain_puddle_splash_step` | Injakan sepatu ke genangan air, cipratan. | dur=0.9, loop=False |
| `foley.rice_cooker_click_steam` | Rice cooker klik matang lalu menyemburkan uap. | dur=2.4, loop=False |
| `foley.river_stream` | Aliran sungai kecil, gelembung dan riak di batu. | dur=5.0, loop=True |
| `foley.rooster_crow_far` | Ayam jantan berkokok dari kejauhan, gaya stilasi. | dur=3.0, loop=False |
| `foley.spoon_on_plate_clink` | Sendok beradu dengan piring keramik, ting-ting kecil. | dur=1.0, loop=False |
| `foley.street_vendor_bowl_ting` | Pedagang bakso mengetuk mangkuk ting-ting-ting sebagai penanda. | dur=2.4, loop=False, n_taps=4 |
| `foley.switch_click` | Klik saklar lampu plastik, tak. | dur=0.4, loop=False |
| `foley.thunder_far` | Guruh petir jauh bergemuruh panjang. | dur=6.0, loop=False |
| `foley.toilet_bucket_gayung_splash` | Gayung mencedok dan mengguyur air dari bak kamar mandi. | dur=2.4, loop=False |
| `foley.train_pass_far` | Kereta lewat jauh: klakson, gemuruh, dan ketak-ketuk rel. | dur=8.0, loop=False, horn=True |
| `foley.tv_static_murmur` | Televisi samar-samar, desis statis dan gumam suara dari ruang sebelah. | dur=3.0, loop=True |
| `foley.washing_machine_spin` | Mesin cuci berputar, motor, putaran drum, dan kecipak air. | dur=4.0, loop=True |
| `foley.wind_gust_trees` | Embusan angin lewat dedaunan pohon, naik dan turun. | dur=5.0, loop=True |
| `foley.wok_stir_clank` | Spatula mengaduk wajan besi, gesekan dan denting logam. | dur=2.2, loop=False |
| `foley.zipper_bag` | Resleting tas ditarik, deretan klik halus. | dur=1.4, loop=False |

## Bank skenario kehidupan nyata (ide episode lengkap) — `scenario_library`

| nama | deskripsi | parameter |
|---|---|---|
| `scenario.adik_kakak_bandingan` | Dua saudara yang selalu dibandingkan akhirnya bicara jujur dan berbagi semangkuk mi. |  |
| `scenario.arisan_dan_gengsi` | Seorang ibu yang tidak ingin ikut lomba pamer membawa kue sederhana dan mengubah arah obrolan arisan. |  |
| `scenario.atasan_micromanage` | Seorang staf dan atasan sepakat soal laporan ringkas supaya pengawasan berubah jadi kepercayaan. |  |
| `scenario.bangun_pagi_gagal` | Seorang anak kos mengganti perang melawan alarm dengan satu ritual pagi yang menyenangkan. |  |
| `scenario.banjir_di_kampung` | Warga kampung saling membantu saat banjir naik dan setelah air surut. |  |
| `scenario.begadang_dan_harganya` | Dua orang dengan pilihan tidur berbeda dan harga yang mereka bayar keesokan harinya. |  |
| `scenario.belajar_skill_baru` | Seorang karyawan belajar desain malam hari dan belajar bertahan melewati fase karya jelek. |  |
| `scenario.belanja_online_impulsif` | Seorang teman membantu memangkas keranjang belanja tengah malam dengan satu pertanyaan sederhana. |  |
| `scenario.bukber_yang_canggung` | Teman-teman lama di acara buka bersama belajar bertanya kabar yang sebenarnya. |  |
| `scenario.burnout_kantor` | Seorang karyawan yang kelelahan akhirnya jujur kepada rekannya dan belajar melepas satu beban. |  |
| `scenario.cek_kesehatan_ditunda` | Seorang pekerja akhirnya memeriksakan diri setelah ditemani rekannya dan menyusun rencana bersama dokter. |  |
| `scenario.cemas_menyelam_dalam` | Empat penyelam di laut dalam menunjukkan perbedaan antara melawan cemas dan bernapas bersamanya. |  |
| `scenario.dana_darurat_gali` | Empat penggali berlomba menggali dalam-dalam sebelum badai, metafora membangun dana darurat. |  |
| `scenario.doomscrolling_malam` | Seseorang yang terjebak scroll tengah malam ditarik keluar oleh teman serumah untuk melihat langit. |  |
| `scenario.gaji_habis_tanggal_tua` | Dua teman membedah kebocoran uang bulanan dan menemukan kebiasaan kecil yang mengosongkan saldo. |  |
| `scenario.generasi_sandwich` | Seorang kakak yang menanggung semuanya akhirnya membuka catatan keuangan dan membagi peran dengan adik. |  |
| `scenario.ghosting_chat` | Dua cara menghadapi diamnya seseorang: menunggu terus atau melepas dan berjalan sore. |  |
| `scenario.hemat_listrik_rumah` | Satu keluarga berkeliling rumah mencari sumber boros listrik dan membuat kesepakatan sederhana. |  |
| `scenario.hoaks_di_grup_keluarga` | Seorang keponakan mengoreksi hoaks pamannya lewat telepon pribadi dengan sopan. |  |
| `scenario.insecure_media_sosial` | Layar terbelah antara feed yang rapi dan kehidupan nyata, lalu keduanya saling melihat belakang layar. |  |
| `scenario.jebakan_paylater` | Tiga tagihan paylater jatuh tempo bersamaan dan seorang pemuda belajar menyusun ulang prioritas. |  |
| `scenario.kebaikan_kecil_di_jalan` | Seorang tukang tambal membantu pengendara yang ban motornya bocor dan kebaikan itu terus berpindah tangan. |  |
| `scenario.kehilangan_orang_tua` | Dua bersaudara menjaga kenangan Ayah lewat resep teh sederhana di buku catatannya. |  |
| `scenario.kerja_bakti_minggu_pagi` | Warga kampung membersihkan selokan bersama pada Minggu pagi dan mengobrol di pos ronda. |  |
| `scenario.kerja_remote_batas` | Seorang ibu yang bekerja dari rumah menetapkan jam tutup laptop dan menemukan kembali makan malam bersama. |  |
| `scenario.kesepian_di_kota` | Seorang perantau yang kesepian berkenalan dengan tetangga kos lewat sepiring gorengan. |  |
| `scenario.konsistensi_satu_persen` | Seorang pembaca pemula menambah satu halaman per hari dan melihat hasilnya setahun kemudian. |  |
| `scenario.kopi_berlebihan` | Seorang pekerja yang memesan kopi keempat disodori air putih dan sadar tubuhnya meminta hal lain. |  |
| `scenario.kos_pertama` | Seorang mahasiswa baru menata kos pertamanya bersama sang ibu lalu belajar merasa di rumah. |  |
| `scenario.ldr_beda_kota` | Pasangan LDR yang sama-sama lelah menunggu kabar menyepakati ritme call dan jadwal bertemu. |  |
| `scenario.lembur_tanpa_akhir` | Seorang insinyur sadar sudah sebulan lembur dan memilih satu malam untuk pulang lebih awal. |  |
| `scenario.macet_dan_waktu` | Seorang pengendara ojek dan penumpangnya mengubah macet menjadi waktu bercerita dan mendengar. |  |
| `scenario.menabung_pertama` | Dua orang bergaji sama, hanya urutan menabungnya yang berbeda, dan enam bulan membuat hasilnya terlihat. |  |
| `scenario.menolak_dengan_sopan` | Seorang perawat yang selalu menyanggupi belajar menolak dengan kalimat sopan dan jujur. |  |
| `scenario.mimpi_yang_tertunda` | Seorang pekerja mengambil gitarnya yang tujuh tahun disimpan dan memberinya lima menit tiap malam. |  |
| `scenario.minta_maaf_duluan` | Dua teman yang berselisih memilih menaruh gengsi dan memesan es teh bersama. |  |
| `scenario.mudik_lebaran` | Seorang perantau mudik dan menyadari yang paling dirindukan adalah dapur ibunya. |  |
| `scenario.notifikasi_tak_henti` | Dua orang dengan pengaturan ponsel berbeda dan perbedaan fokus yang mereka alami seharian. |  |
| `scenario.ojek_hujan_deras` | Seorang penumpang dan pengemudi ojek berbagi jas hujan dan cerita singkat di tengah hujan deras. |  |
| `scenario.olahraga_pertama_kali` | Seorang pekerja kantor memulai lari pertamanya dalam setahun dan memilih jalan-lari bergantian. |  |
| `scenario.orang_tua_dan_anak_remaja` | Seorang ibu dan anak remajanya memulai obrolan sungguhan setelah ponsel diletakkan terbalik di meja. |  |
| `scenario.overthinking_tengah_malam` | Seorang yang tidak bisa tidur menelepon teman dan menuliskan kekhawatirannya untuk dipikirkan besok. |  |
| `scenario.pasar_pagi_tawar_menawar` | Seorang pembeli yang menawar sayur belajar menghargai kerja subuh sang penjual. |  |
| `scenario.pindah_jurusan` | Seorang mahasiswa jujur kepada dosen wali tentang salah jurusan dan menyusun langkah pindah. |  |
| `scenario.prokrastinasi_deadline` | Dua orang dengan deadline sama berjalan di dua lajur: yang mencicil tenang, yang menunda berlari. |  |
| `scenario.pulang_kampung_selamanya` | Seorang perantau memutuskan pulang membuka warung bersama ibunya dan warga kampung ikut membantu. |  |
| `scenario.sampah_plastik_sehari` | Seorang ibu dan anak menghitung plastik sehari dan menggantinya dengan tas kain dan botol sendiri. |  |
| `scenario.skripsi_mandek` | Empat mahasiswa memanjat tebing skripsi; yang menulis draf jelek lebih dulu sampai di atas. |  |
| `scenario.surat_resign` | Seorang pekerja menimbang resign bersama seorang mentor dan memilih bergerak dengan rencana. |  |
| `scenario.teman_menjauh` | Dua sahabat lama bertemu lagi setelah berbulan-bulan saling menunggu pesan pertama. |  |
| `scenario.tetangga_berisik` | Seorang bapak urung marah di grup RT dan memilih menyapa tetangga di teras. |  |
| `scenario.ujian_malam_sebelum` | Dua mahasiswa memilih tidur dan tiga topik inti daripada memaksa membaca semua bab di malam sebelum ujian. |  |
| `scenario.wawancara_kerja` | Seorang calon karyawan gugup menghadapi wawancara lalu memilih bicara jujur alih-alih menghafal. |  |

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

`brush_teeth`, `carry_box_moving_house`, `carry_galon_shoulder`, `carry_groceries`, `chop_vegetables`, `clap_cheer`, `climb`, `cook_stir_wok`, `dig`, `feed_cat_crouch`, `float_idle`, `fold_clothes`, `hail_ojek_raise_hand`, `handshake_reach`, `hang_laundry`, `hold_carry`, `hug_open_arms`, `iron_clothes`, `jog_in_place`, `kick_off`, `lift_heavy_squat`, `look_around_lost`, `mop_floor`, `phone_call_ear`, `pray_hands_raised_generic`, `present_pointing`, `pull_rope`, `push_cart_vendor`, `read_book_standing`, `read_phone_scroll`, `sell_call_out`, `sit_chat_gesture`, `sit_drink_glass`, `sit_eat_spoon`, `sit_slumped_sleep`, `squat_rest`, `stretch_morning`, `strike`, `sweep_floor`, `swim_flutter`, `swim_glide`, `take_selfie`, `type_laptop_standing_desk`, `wait_check_watch`, `wash_dishes`, `water_plants`, `wave_goodbye_both`, `wave_hello`, `wipe_sweat_tired`, `write_notes_desk`, `yawn_stretch`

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
