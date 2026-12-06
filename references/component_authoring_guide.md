# Panduan Menambah Elemen & Komponen Baru (Style DNA)

Tujuan: setiap elemen baru (prop, makhluk, potongan dunia, efek, widget HUD) otomatis **mewarisi gaya PyxisMetafora** dan **ditolak QA** bila keluar dari gaya. Sumber kebenarannya `scripts/style_dna.py`.

## 1. Aturan gaya (tidak boleh dilanggar)
- **Lineless vector**: isi datar + gradien lembut, tanpa garis kontur gelap. `stroke()` hanya untuk UI (balon, pill) dengan `allow_outline=True`.
- **Palet**: pakai warna biome (`kurzgesagt_lighting.BIOME_PRESETS`), mood (`props_and_widgets.COLOR_PALETTES`), atau palet yang dipelajari dari still emas di `assets/demo_stills/`. Bayangan = warna yang sama digelapkan, highlight = warna yang sama diterangkan, bukan hue baru.
- **Tanpa neon murni** (kanal maks ~1 dan min ~0), saturasi rata-rata di pita `gold_benchmark_v1428` (`BRAND_RULES`).
- **Deterministik**: acak hanya lewat `np.random.default_rng(seed_stabil)` (mis. `zlib.crc32(nama)`), jangan `hash()` atau `np.random.random()` global.
- **Terpasang ke dunia/rig**: aksesori di dalam transform rig (L11), prop menempel permukaan via `wop.snap_prop_to_surface` (L05), foreground via `wop.project_foreground_object` (L03).
- Angka global (safe area 12%/18%, tinggi hero, batas diam 5 detik, -14 LUFS) dibaca dari `style_dna.BRAND_RULES`, tidak ditulis ulang.

## 2. Mendaftarkan komponen
```python
import style_dna as sd

@sd.register_component("kelp_strand", layer="midground", box=(160, 320), biome="ocean",
                       sample_kwargs={"t": 1.0, "sway": 0.6})
def draw_kelp_strand(ctx, x, y, t=0.0, sway=0.5):
    ...  # digambar berpusat di (x, y)
```
`layer` salah satu dari `backdrop, midground, interaction, character, prop, foreground, hud, fx`.

## 3. Detektor otomatis (`sd.audit_all_components()`, dijalankan di `selftest_studio.py`)
| Detektor | Lolos bila |
|---|---|
| `palette_adherence` | ≥ 0.60 piksel dekat ramp palet (biome bila diset) |
| `outline_ratio` | ≤ 0.35 tepi siluet berupa cincin gelap (kecuali `allow_outline`) |
| `neon_frac` | ≤ 0.15 |
| saturasi | dalam pita gold (kecuali layer `fx`/`hud`) |
| determinisme | dua render identik piksel-per-piksel |
| coverage | komponen benar-benar menggambar sesuatu |

## 4. Memperluas referensi gaya
Simpan frame yang sudah disetujui kreator ke `assets/demo_stills/*.png`. `sd.gold_palette()` mempelajari ulang palet secara deterministik, tanpa ubah kode.

## 5. Gerak karakter baru
Aksi baru (mis. `paddle`, `push_boulder`) didaftarkan sebagai data keyframe lewat `action_pose_solver.register_action_cycle(...)`, lalu dicek `audit_all_action_cycles()` (kontinuitas, siluet, kaki tidak terkunci lantai di medium non-ground). Fase siklus wajib digerakkan jarak tempuh (`phase_from_travel`), bukan waktu.
