"""Grafik waktu empiris vs kurva kompleksitas teoretis (dari hasil/hasil_*.csv)."""
import csv
import glob
import math
import os

import matplotlib.pyplot as plt

TEORI = {  # nama -> fungsi ukuran teoretis (konstanta dicocokkan otomatis)
    "Greedy": lambda n, W, E: (n + E) * math.log2(n),          # O((V+E) log V)
    "Divide&Conquer": lambda n, W, E: (n + E) * math.log2(n),  # per putaran; k putaran = penyimpangan
    "DP": lambda n, W, E: n * W,                               # O(N.W)
}


def baca():
    data = {}
    for nama in glob.glob(os.path.join("hasil", "hasil_*.csv")):
        with open(nama, newline="") as f:
            for r in csv.DictReader(f):
                if r["status"] == "OK":
                    data.setdefault(r["algoritma"], []).append(
                        (int(r["n"]), int(r["W"] or 0), float(r["waktu_ms"]), int(r["sisi"] or 0)))
    return data


def main():
    data = baca()
    if not data:
        raise SystemExit("Belum ada hasil. Jalankan: python proyek2.py")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for nama, titik in data.items():
        titik.sort()
        grup = ax[0] if nama in ("Greedy", "Divide&Conquer") else ax[1]
        x = [t[0] for t in titik]
        y = [max(t[2], 1e-3) for t in titik]
        grup.plot(x, y, "o-", label=f"{nama} (empiris)")
        if nama in TEORI:
            teori = [TEORI[nama](t[0], t[1], t[3]) for t in titik]
            k = math.exp(sum(math.log(a / b) for a, b in zip(y, teori)) / len(y))
            grup.plot(x, [k * t for t in teori], "--", label=f"{nama} (teori)")
    for a, judul in zip(ax, ("Rute", "Barang")):
        a.set_xscale("log"); a.set_yscale("log")
        a.set_xlabel("ukuran (n)"); a.set_ylabel("waktu (ms)")
        a.set_title(judul); a.legend(); a.grid(True, which="both", alpha=0.3)
    plt.tight_layout()
    os.makedirs("hasil", exist_ok=True)
    plt.savefig(os.path.join("hasil", "grafik.png"), dpi=150)
    print("Grafik disimpan di hasil/grafik.png")


if __name__ == "__main__":
    main()
