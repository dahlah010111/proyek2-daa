import argparse
import csv
import heapq
import math
import os
import sys
import time
import tracemalloc
from collections import defaultdict, deque

INF = float("inf")
FOLDER_DATA = "data"
FOLDER_HASIL = "hasil"
BATAS_KANTOR_MS = 10_000
BATAS_HP_MS = 500
BATAS_HP_MB = 64
BATAS_HP_REKURSI = 1_000
BATAS_BT_DETIK = 10

sys.setrecursionlimit(5000)

UKURAN_RUTE = [("Kecil", 50), ("Sedang", 250), ("Besar", 1000), ("Ekstrim", 5000)]
UKURAN_BARANG = [("Kecil", 15, 150), ("Sedang", 100, 1000),
                 ("Besar", 500, 5000), ("Ekstrim", 2000, 20000)]

def muat_graf_penuh():
    """Baca seluruh graf berarah: koordinat x tiap simpul dan daftar tetangga (v, cost)."""
    xs = {}
    with open(os.path.join(FOLDER_DATA, "disaster_routing_nodes_L5_5000.csv"), newline="") as f:
        for r in csv.DictReader(f):
            xs[int(r["node_id"])] = float(r["x"])
    adj = defaultdict(list)
    with open(os.path.join(FOLDER_DATA, "disaster_routing_edges_L5_50000.csv"), newline="") as f:
        for r in csv.DictReader(f):
            adj[int(r["u"])].append((int(r["v"]), float(r["cost"])))
    return xs, adj


def urutan_bfs(adj, mulai=0):
    """Urutan simpul yang ditemukan BFS dari node 0 (mengikuti arah sisi)."""
    lihat, urut, antre = {mulai}, [mulai], deque([mulai])
    while antre:
        u = antre.popleft()
        for v, _ in adj[u]:
            if v not in lihat:
                lihat.add(v)
                urut.append(v)
                antre.append(v)
    return urut


def ambil_subgraf(xs_penuh, adj_penuh, urut, n):
    """n simpul pertama menurut urutan BFS, sehingga semuanya terjangkau dari node 0.
    Posko tujuan = simpul ke-n (paling akhir ditemukan)."""
    himp = set(urut[:n])
    xs = {i: xs_penuh[i] for i in himp}
    adj = defaultdict(list)
    for u in himp:
        for v, c in adj_penuh[u]:
            if v in himp:
                adj[u].append((v, c))
    return xs, adj, urut[n - 1]


def muat_barang_penuh():
    """Baca semua barang: berat, nilai, dan rekan mandatory/forbidden (indeks 0-based, -1 = tidak ada)."""
    w, v, mand, larang = [], [], [], []
    with open(os.path.join(FOLDER_DATA, "disaster_allocation_items_S5_2000.csv"), newline="") as f:
        for r in csv.DictReader(f):
            w.append(math.ceil(float(r["weight_kg"])))
            v.append(int(float(r["urgency_value"])))
            mand.append(int(r["mandatory_partner_id"]) - 1)
            larang.append(int(r["forbidden_partner_id"]) - 1)
    return w, v, mand, larang

def greedy_dijkstra(xs, adj, s, t):
    dist = {i: INF for i in xs}
    dist[s] = 0
    pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        if u == t:
            break
        for v, w in adj[u]:
            if d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(pq, (dist[v], v))
    return dist[t], 0

def dc_rute(xs, adj, s, t, B=100):
    dist = {i: INF for i in xs}
    dist[s] = 0
    dalam = [0]

    def lokal(S, himp):
        pq = [(dist[u], u) for u in S if dist[u] < INF]
        heapq.heapify(pq)
        ubah = False
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in adj[u]:
                if v in himp and d + w < dist[v]:
                    dist[v] = d + w
                    heapq.heappush(pq, (dist[v], v))
                    ubah = True
        return ubah

    def silang(A, himpB):
        ubah = False
        for u in A:
            if dist[u] < INF:
                for v, w in adj[u]:
                    if v in himpB and dist[u] + w < dist[v]:
                        dist[v] = dist[u] + w
                        ubah = True
        return ubah

    def selesai(S, lvl):
        dalam[0] = max(dalam[0], lvl)
        if len(S) <= B:
            return lokal(S, set(S))
        S = sorted(S, key=xs.get)
        m = len(S) // 2
        L, R = S[:m], S[m:]
        hL, hR = set(L), set(R)
        pernah = False
        while True:
            c = selesai(L, lvl + 1)
            c |= silang(L, hR)
            c |= selesai(R, lvl + 1)
            c |= silang(R, hL)
            if not c:
                return pernah
            pernah = True

    selesai(list(xs), 1)
    return dist[t], dalam[0]

def knapsack_dp(w, v, W):
    n = len(w)
    tabel = [[0] * (W + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        wi, vi = w[i - 1], v[i - 1]
        atas, kini = tabel[i - 1], tabel[i]
        for c in range(W + 1):
            kini[c] = atas[c]
            if wi <= c and atas[c - wi] + vi > kini[c]:
                kini[c] = atas[c - wi] + vi
    return tabel[n][W], 0

def knapsack_bt(w, v, W, mand=None, larang=None):
    n = len(w)
    aturan = mand is not None
    urut = sorted(range(n), key=lambda i: v[i] / w[i], reverse=True)
    pos = [0] * n
    for k, i in enumerate(urut):
        pos[i] = k
    terbaik = [0.0]
    dalam = [0]
    terpilih = set()
    terlarang = [0] * n          
    wajib = [0] * n              
    musuh = [[] for _ in range(n)]
    if aturan:
        for i in range(n):
            f = larang[i]
            if 0 <= f < n:
                musuh[i].append(f)
                musuh[f].append(i)
            if mand[i] >= n:     
                terlarang[i] += 1
    deadline = time.perf_counter() + BATAS_BT_DETIK

    def sah():
        for i in terpilih:
            if mand[i] >= 0 and mand[i] not in terpilih:
                return False
            if any(j in terpilih for j in musuh[i]):
                return False
        return True

    def batas_atas(k, sisa, nilai):
        for j in range(k, n):
            i = urut[j]
            if terlarang[i] > 0:
                continue
            if w[i] <= sisa:
                sisa -= w[i]
                nilai += v[i]
            else:
                return nilai + v[i] * sisa / w[i]
        return nilai

    def ambil(i, k):
        ubah = []
        if any(j in terpilih for j in musuh[i]):
            return None
        for j in musuh[i]:
            terlarang[j] += 1
            ubah.append((terlarang, j))
        p = mand[i]
        if p >= 0 and p not in terpilih:
            if pos[p] < k:      
                for lst, j in ubah:
                    lst[j] -= 1
                return None
            wajib[p] += 1
            ubah.append((wajib, p))
        return ubah

    def cari(k, berat, nilai):
        dalam[0] = max(dalam[0], k)
        if time.perf_counter() > deadline:
            raise TimeoutError
        if nilai > terbaik[0] and (not aturan or sah()):
            terbaik[0] = nilai
        if k == n or math.floor(batas_atas(k, W - berat, nilai) + 1e-9) <= terbaik[0]:
            return             
        i = urut[k]
        if berat + w[i] <= W and terlarang[i] == 0:
            ubah = ambil(i, k) if aturan else []
            if ubah is not None:
                terpilih.add(i)
                cari(k + 1, berat + w[i], nilai + v[i])
                terpilih.discard(i)
                for lst, j in ubah:
                    lst[j] -= 1
        if wajib[i] == 0:
            cari(k + 1, berat, nilai)

    cari(0, 0, 0.0)
    return terbaik[0], dalam[0]

def ukur(fn):
    try:
        t0 = time.perf_counter()
        hasil, dalam = fn()
        ms = (time.perf_counter() - t0) * 1000
        tracemalloc.start()
        fn()
        mb = tracemalloc.get_traced_memory()[1] / 1048576
        tracemalloc.stop()
        return {"status": "OK", "hasil": hasil, "ms": ms, "mb": mb, "dalam": dalam}
    except (RecursionError, TimeoutError, MemoryError) as e:
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        return {"status": type(e).__name__, "hasil": None, "ms": None, "mb": None, "dalam": None}


def siapkan(fn):
    tracemalloc.start()
    hasil = fn()
    mb = tracemalloc.get_traced_memory()[0] / 1048576
    tracemalloc.stop()
    return hasil, mb


def layak(r, mb_data):
    if r["status"] != "OK":
        return "Tidak", "Tidak"
    kantor = "Ya" if r["ms"] <= BATAS_KANTOR_MS else "Tidak"
    hp = ("Ya" if r["ms"] <= BATAS_HP_MS and r["mb"] + mb_data <= BATAS_HP_MB
          and r["dalam"] <= BATAS_HP_REKURSI else "Tidak")
    return kantor, hp


def catat(baris, algoritma, tugas, label, n, W, r, mb_data, sisi=""):
    kantor, hp = layak(r, mb_data)
    baris.append({
        "algoritma": algoritma, "tugas": tugas, "ukuran": label, "n": n, "W": W, "sisi": sisi,
        "waktu_ms": "" if r["ms"] is None else round(r["ms"], 2),
        "memori_mb": "" if r["mb"] is None else round(r["mb"], 3),
        "memori_data_mb": round(mb_data, 3),
        "rekursi": "" if r["dalam"] is None else r["dalam"],
        "nilai_hasil": "" if r["hasil"] is None else round(r["hasil"], 3),
        "kantor": kantor, "hp": hp, "status": r["status"],
    })
    b = baris[-1]
    print(f"{algoritma:<20} {label:<8} n={n:<5} W={str(W):<6} "
          f"{str(b['waktu_ms']):>10} ms  {str(b['memori_mb']):>9} MB (+data {b['memori_data_mb']} MB)  "
          f"rekursi={str(b['rekursi']):<4} nilai={b['nilai_hasil']}  kantor={kantor}  hp={hp}  [{r['status']}]",
          flush=True)


def periksa_sama(nama_a, ra, nama_b, rb):
    if ra["status"] == "OK" and rb["status"] == "OK" and abs(ra["hasil"] - rb["hasil"]) > 1e-6:
        print(f"  PERINGATAN: {nama_a} ({ra['hasil']}) berbeda dari {nama_b} ({rb['hasil']})")


def uji_rute(baris, ekstrim):
    xs_penuh, adj_penuh = muat_graf_penuh()
    urut = urutan_bfs(adj_penuh)
    for label, n in UKURAN_RUTE:
        if label == "Ekstrim" and not ekstrim:
            continue
        (xs, adj, tujuan), mb_data = siapkan(lambda: ambil_subgraf(xs_penuh, adj_penuh, urut, n))
        sisi = sum(len(t) for t in adj.values())
        r_dc = ukur(lambda: dc_rute(xs, adj, 0, tujuan))
        catat(baris, "Divide&Conquer", "rute", label, n, "", r_dc, mb_data, sisi)
        r_gr = ukur(lambda: greedy_dijkstra(xs, adj, 0, tujuan))
        catat(baris, "Greedy", "rute", label, n, "", r_gr, mb_data, sisi)
        periksa_sama("D&C", r_dc, "Greedy", r_gr)


def uji_barang(baris, ekstrim):
    w_penuh, v_penuh, m_penuh, l_penuh = muat_barang_penuh()
    for label, n, W in UKURAN_BARANG:
        if label == "Ekstrim" and not ekstrim:
            continue
        (w, v, m, l), mb_data = siapkan(
            lambda: (w_penuh[:n], v_penuh[:n], m_penuh[:n], l_penuh[:n]))
        r_dp = ukur(lambda: knapsack_dp(w, v, W))
        catat(baris, "DP", "barang", label, n, W, r_dp, mb_data)
        r_bt = ukur(lambda: knapsack_bt(w, v, W))
        catat(baris, "Backtracking", "barang", label, n, W, r_bt, mb_data)
        periksa_sama("DP", r_dp, "Backtracking", r_bt)
        if label in ("Kecil", "Sedang"):  
            r_ba = ukur(lambda: knapsack_bt(w, v, W, m, l))
            catat(baris, "Backtracking+aturan", "barang", label, n, W, r_ba, mb_data)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tugas", nargs="?", default="semua", choices=["semua", "rute", "barang"])
    p.add_argument("--tanpa-ekstrim", action="store_true", help="lewati ukuran terbesar")
    a = p.parse_args()

    baris = []
    if a.tugas in ("semua", "rute"):
        uji_rute(baris, not a.tanpa_ekstrim)
    if a.tugas in ("semua", "barang"):
        uji_barang(baris, not a.tanpa_ekstrim)

    os.makedirs(FOLDER_HASIL, exist_ok=True)
    nama_file = os.path.join(FOLDER_HASIL, f"hasil_{a.tugas}.csv")
    with open(nama_file, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(baris[0].keys()))
        w.writeheader()
        w.writerows(baris)
    print(f"\nHasil disimpan di {nama_file}")


if __name__ == "__main__":
    main()
