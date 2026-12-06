# Android No-Root Modding — Setup Checklist

Copy-paste checklist ini ke chat user (atau simpen di notes mereka) supaya
gak ada step yang ke-skip. Isi checklist `☐` → `☑` saat selesai.

---

## Prasyarat (verify dulu)

- [ ] HP: Xiaomi / Redmi / POCO, Android 10+ (HyperOS supported)
- [ ] **Termux dari F-Droid** (BUKAN dari Play Store — Play Store version deprecated)
      https://f-droid.org/packages/com.termux/
- [ ] **Shizuku** dari Play Store: https://play.google.com/store/apps/details?id=moe.shizuku.privileged.api
- [ ] Versi Shizuku: **v13.x+** (cek di Settings → About, atau scroll paling bawah di app)

## Wireless Debugging

- [ ] **Settings → About Phone** → tap **Build Number** 7× sampai "You are a developer"
- [ ] **Settings → System → Developer Options** → enable **Wireless debugging**
- [ ] Tap **Allow** di popup permission

## Shizuku RUNNING

- [ ] Buka Shizuku app → status harus **RUNNING** (hijau/biru)
- [ ] Kalau belum: Shizuku app → "Pairing" → catat port + pairing code
      Lalu di Termux:
      ```bash
      pkg update && pkg install android-tools
      adb pair localhost:PAIRING_PORT
      # paste pairing code
      ```
- [ ] Balik ke Shizuku app → tap "Start" → status RUNNING

## Setup Termux

```bash
# 1. Storage permission
termux-setup-storage
# (allow di popup)

# 2. Install ADB tools (kalau belum)
pkg update && pkg install android-tools

# 3. Cari rish
find /sdcard -iname "*rish*" 2>/dev/null
# Harus muncul path ke rish + rish.dex

# 4. Copy ke PATH
cp /sdcard/Android/media/moe.shizuku.privileged.api/files/rish* $PREFIX/bin/
chmod +x $PREFIX/bin/rish

# 5. WAJIB Android 14+: set application ID
export RISH_APPLICATION_ID=com.termux
echo 'export RISH_APPLICATION_ID=com.termux' >> ~/.bashrc
```

## Battery + Autostart

- [ ] **Settings → Apps → Termux → Battery → Unrestricted**
- [ ] **Settings → Apps → Shizuku → Battery → Unrestricted**
- [ ] **Settings → Apps → Shizuku → Autostart → ON**

## Authorize Termux di Shizuku

- [ ] Buka Shizuku app → Settings (⚙️) → **Authorized apps**
- [ ] Cari **Termux** → enable toggle
- [ ] Kalau gak ada di list: balik ke Termux, jalanin `rish` sekali, balik lagi ke Shizuku

## Verify

```bash
rish -c id
```

**Expected output**: `uid=2000(shell)` ✅

Kalau error:
- `command not found` → step 4 di atas gagal, cek `ls -la $PREFIX/bin/rish`
- `400` atau `RISH_APPLICATION_ID is not set` → step 5 di atas belum
- `cannot connect to Shizuku` → cek Shizuku RUNNING + battery unrestricted

## Run MiDebloat-Remover

```bash
curl -L -o mdr.sh https://raw.githubusercontent.com/myruldev/MiDebloat-Remover/main/mdr.sh
chmod +x mdr.sh
./mdr.sh
```

**Urutan menu yang direkomendasikan** (HyperOS):
1. Menu `1` — Debloat AMAN
2. Menu `10` — Speed Up Animations 0.5x
3. Menu `4` — Clean cache
4. (opsional) Menu `2` — Debloat + Optional

⚠️ **HINDARI** menu `3` (Advanced) — bisa lock refresh rate.

## Quick reference (perintah berguna)

```bash
# Lihat app yg disabled
rish -c "pm list packages -d"

# Disable 1 app
rish -c "pm disable-user --user 0 com.example.app"

# Re-enable 1 app
rish -c "pm install-existing com.example.app"

# Cari bloatware Xiaomi
rish -c "pm list packages | grep -iE 'miui|xiaomi|getapps|analytics|MSA'"

# Clear semua cache
rish -c "pm trim-caches 999999999999"

# Top 10 process by RAM
rish -c "top -o RES,CPU,ARGS -s 10"
```

## Restore kalau ada masalah

```bash
# Bulk re-enable semua yang disabled
rish -c "pm list packages -d" | sed 's/package://' | \
  xargs -I {} rish -c "pm install-existing {}"

# Atau pakai menu Restore di mdr.sh
./mdr.sh   # pilih menu Restore
```

## Setelah reboot

- [ ] Buka Shizuku app → tap "Start" (wireless debugging harus tetap ON)
- [ ] (Tambahan) kalau Shizuku udah diset autostart, dia bakal auto-reconnect
