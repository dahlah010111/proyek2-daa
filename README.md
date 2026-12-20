# Proyek 2 - Analisis Algoritma: Logistik Bencana

Program bantu petugas logistik bencana.

| Tugas | Algoritma yang dibandingkan |
|---|---|
| Rute (node 0 ke posko tujuan, cost minimum) | Divide and Conquer vs Greedy (Dijkstra) |
| Muatan truk (urgency maksimum, berat <= W) | Dynamic Programming vs Backtracking |

## Struktur
```
proyek2.py        # 4 algoritma + pengukuran waktu (perf_counter) dan memori (tracemalloc)
grafik.py         # grafik empiris vs kurva teori
data/             # dataset dari dosen (3 file CSV)
hasil/            # keluaran: hasil_*.csv dan grafik.png
requirements.txt
```

## Data (folder `data/`, dari dosen)
| File | Kolom yang dipakai |
|---|---|
| `disaster_routing_nodes_L5_5000.csv` | `node_id`, `x` |
| `disaster_routing_edges_L5_50000.csv` | `u`, `v`, `cost` (graf berarah) |
| `disaster_allocation_items_S5_2000.csv` | `weight_kg`, `urgency_value`, `mandatory_partner_id`, `forbidden_partner_id` |

## Cara menjalankan
```bash
pip install -r requirements.txt
python proyek2.py                  # semua uji
python proyek2.py --tanpa-ekstrim  # uji cepat tanpa ukuran terbesar
python grafik.py                   # buat hasil/grafik.png
```

## Batas perangkat
- Komputer Kantor: waktu <= 10.000 ms.
- HP Lapangan: waktu <= 500 ms, memori <= 64 MB, kedalaman rekursi <= 1.000.

## Ukuran uji
- Rute: 50, 250, 1.000, 5.000 simpul.
- Barang: 15 (W=150), 100 (W=1.000), 500 (W=5.000), 2.000 (W=20.000).

## Keputusan implementasi
- **Subset simpul.** Sisi pada data dosen tersebar acak, sehingga "n node_id pertama" hampir tidak
  saling terhubung (hanya 4 sisi di antara 50 simpul pertama). Karena itu subset diambil dari
  n simpul pertama yang ditemukan BFS dari node 0, sehingga semuanya terjangkau dari node 0.
- **Posko tujuan** = simpul ke-n pada urutan BFS tersebut (yang terakhir ditemukan). Pada 5.000
  simpul, itu simpul terakhir yang ditemukan BFS.
- **Cost** memakai kolom `cost`. Pembelahan D&C memakai koordinat `x`.
- **Barang**: n barang pertama (`items.head(n)`). Berat dibulatkan ke atas (`ceil`) agar bisa
  menjadi indeks tabel DP. Perbandingan DP vs Backtracking dilakukan pada kendala berat W saja.
- **Aturan mandatory/forbidden** hanya dicek pada Backtracking (varian `Backtracking+aturan`),
  sesuai soal. Aturan pada data dosen padat (40 pasangan di 80 barang pertama), sehingga uji
  varian ini hanya dijalankan untuk ukuran Kecil dan Sedang. Pada 100 barang pencarian melewati
  batas 10 detik.
- **Pruning Backtracking**: cabang dipotong jika melebihi kapasitas, atau jika batas atas
  (relaksasi pecahan, dibulatkan ke bawah karena urgency bilangan bulat) tidak mengalahkan
  nilai terbaik.
- **Pengukuran**: waktu diukur tanpa tracemalloc, memori puncak diukur di run terpisah.
  Pembacaan CSV tidak termasuk waktu. Kolom `memori_data_mb` adalah memori struktur data uji;
  kelayakan HP memakai memori algoritma ditambah memori data.
- Algoritma dengan hasil sama divalidasi otomatis (D&C = Greedy, DP = Backtracking); selisih
  akan tercetak sebagai PERINGATAN.
