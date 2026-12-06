---
name: android-no-root-modding
description: >
  Non-root Android device modding via Termux + Shizuku + ADB. Covers Xiaomi
  (MIUI/HyperOS), Redmi, POCO, and other Android 10+ devices. Use when Boss
  wants to debloat, disable system apps/bloatware, grant elevated permissions,
  run scripts that need shell uid (uid 2000), modify system settings, or
  automate anything that normally requires root. Triggers: "debloat", "hapus
  bloatware", "disable app sistem", "miui", "hyperos", "shizuku", "rish",
  "wireless debugging", "pm disable", "pm install-existing", "MiDebloat",
  "uninstall bloatware tanpa root", "bersihin iklan miui", "tweak hp
  xiaomi".
metadata:
  openclaw:
    homepage: https://github.com/myruldev/MiDebloat-Remover
---

# Android No-Root Modding (Termux + Shizuku)

Modifikasi HP Android **tanpa root** dengan mengkombinasikan:
- **Termux** (terminal Linux di HP)
- **Shizuku** (API bridge yang expose shell uid ke user apps)
- **ADF/wireless debugging** (pintu masuk ke system shell)

Power level yang lu dapet = setara `adb shell` (uid 2000), bukan root (uid 0).
Cukup untuk 95% task modding: disable bloatware, grant permission, ubah
setting sistem, dll.

---

## 🔑 The KEY Lesson (read this first)

**`rish` itu APK, bukan shell script.** Repo `RikkaApps/Shizuku-API` di GitHub
**cuma berisi source code Android** (Java/CPP) — gak ada binary/shell script
yang bisa di-`curl -o rish` langsung. URL yang banyak di-tutorial itu SALAH.

Cara yang benar untuk dapetin `rish`:
1. **Update Shizuku ke v13.x+** di Play Store
2. Buka Shizuku app → bakal ada card **"Use Shizuku in terminal apps"**
3. Tap → otomatis install rish APK ke HP
4. Atau: Shizuku app → ⋮ (titik tiga) → cari opsi export rish

> **Versi lama (v12.x ke bawah)**: gak punya fitur ini. Harus install
> manual via `adb install` (butuh PC). Atau update Shizuku dulu.

Kalau user bilang "ga ada tombol export" → berarti Shizuku-nya versi lama
**atau** card "Use in terminal apps" belum muncul (Shizuku harus RUNNING dulu
baru card-nya kelihatan).

---

## 🚀 Quick Start (TL;DR)

```bash
# Di Termux (HP Xiaomi/Redmi/POCO, Android 10+)

# 1. Setup storage
termux-setup-storage

# 2. Cari rish yang udah di-install Shizuku
find /sdcard -iname "*rish*" 2>/dev/null

# 3. Copy ke PATH
cp /sdcard/Android/media/moe.shizuku.privileged.api/files/rish* $PREFIX/bin/
chmod +x $PREFIX/bin/rish

# 4. WAJIB di Android 14+ (HP baru)
export RISH_APPLICATION_ID=com.termux
echo 'export RISH_APPLICATION_ID=com.termux' >> ~/.bashrc

# 5. Test
rish -c id   # harus return: uid=2000(shell) ✓
```

Kalau step 2 gak ketemu file apapun → Shizuku app belum export rish. Balik
ke "KEY Lesson" di atas.

---

## 📦 Setup Wireless Debugging (one-time)

1. **Settings → About Phone** → tap **Build Number** 7x (aktifkan Developer)
2. **Settings → System → Developer Options**
3. Enable **"Wireless debugging"** → Allow
4. (Opsional) Tap "Pair device" → catat port + pairing code untuk `adb pair`

Ini dipake Shizuku untuk nerima koneksi dari Termux. Kalau mati (setelah
reboot), Shizuku otomatis stop → tinggal Start ulang di app.

---

## 🛠️ Common Tasks (uid 2000 power)

### Disable bloatware (bukan uninstall, bisa di-restore)
```bash
rish -c "pm disable-user --user 0 com.miui.analytics"
rish -c "pm list packages -d"   # list semua yang disabled
```

### Re-enable app
```bash
rish -c "pm install-existing com.miui.analytics"
# atau
rish -c "pm enable com.miui.analytics"
```

### Grant permission ke app
```bash
rish -c "pm grant com.example.app android.permission.READ_LOGS"
```

### List package yg bisa di-debloat (deteksi)
```bash
rish -c "pm list packages | grep -E 'miui|xiaomi|getapps|MSA|analytics'"
```

### Ubah setting sistem
```bash
rish -c "settings put global window_animation_scale 0.5"
rish -c "settings put global transition_animation_scale 0.5"
rish -c "settings put global animator_duration_scale 0.5"
```

### Clear cache system-wide
```bash
rish -c "pm trim-caches 999999999999"
```

---

## 🍜 MiDebloat-Remover (Xiaomi specific)

Repo: https://github.com/myruldev/MiDebloat-Remover

```bash
curl -L -o mdr.sh https://raw.githubusercontent.com/myruldev/MiDebloat-Remover/main/mdr.sh
chmod +x mdr.sh
./mdr.sh
```

**Menu rekomendasi untuk HyperOS** (urutan):
1. `1` — Debloat AMAN (MSA, Analytics, telemetry)
2. `10` — Speed Up Animations 0.5x (HP 120Hz jadi super snappy)
3. `4` — Clean (cache + stop background)
4. (opsional) `2` — Debloat + Optional (GetApps, Mi Video, Mi Music, dll)

⚠️ **JANGAN pilih menu `3` (Advanced)** — disable Joyose/MiuiDaemon bisa
lock refresh rate di beberapa app.

Restore kalau ada masalah: pilih menu Restore di script, atau manual:
```bash
rish -c "pm install-existing <package_name>"
```

---

## ⚠️ Pitfalls (dari experience real)

1. **`RISH_APPLICATION_ID` wajib di Android 14+** — kalau lupa di-export,
   `rish -c id` bakal return error 400. Tambahkan ke `~/.bashrc` biar permanen.

2. **Shizuku mati setelah reboot** — wireless debugging off = Shizuku stop.
   Tinggal Start ulang di app (gak perlu pair ulang).

3. **Baterai restriction** — kalau Termux/Shizuku di-restrict baterai, koneksi
   Shizuku timeout. Set ke "Unrestricted" di:
   `Settings → Apps → Termux → Battery → Unrestricted`
   Sama buat Shizuku.

4. **Autostart OFF** — Shizuku butuh autostart ON biar bisa reconnect setelah
   boot. `Settings → Apps → Shizuku → Autostart`.

5. **Termux dari Play Store = DEPRECATED** — banyak fitur rusak (gak bisa
   install package, PATH kacau). **HARUS dari F-Droid**:
   https://f-droid.org/packages/com.termux/

6. **Disable ≠ Uninstall** — `pm disable-user` cuma matiin app, gak hapus
   file. Aman karena bisa di-restore. `pm uninstall` butuh root.

7. **Shell uid (2000) ≠ root (0)** — gak bisa modifikasi `/system`, push
   file ke protected dirs, atau set SELinux context. Kalau butuh itu,
   satu-satunya cara tanpa root = exploit atau firmware mod.

8. **HP Xiaomi ada whitelist bloatware** — beberapa package di-protect
   (gak bisa di-disable). Check via:
   ```bash
   rish -c "dumpsys package com.miui.bloatware | grep -i protected"
   ```

---

## 🔁 Workflow Restore kalau Break

```bash
# 1. List app yang disabled
rish -c "pm list packages -d"

# 2. Re-enable specific
rish -c "pm install-existing <package_name>"

# 3. Bulk restore (semua)
rish -c "pm list packages -d" | sed 's/package://' | \
  xargs -I {} rish -c "pm install-existing {}"
```

---

## 📚 Referensi Lanjut

- `references/mdr-troubleshooting.md` — Full transcript troubleshooting guide
  dari MiDebloat-Remover repo (rilis resmi author)
- `templates/setup-checklist.md` — Step-by-step checklist untuk user baru
- Script MiDebloat-Remover: https://github.com/myruldev/MiDebloat-Remover
- Shizuku docs: https://shizuku.rikka.app/
- Termux F-Droid: https://f-droid.org/packages/com.termux/
