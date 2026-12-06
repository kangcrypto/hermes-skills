# MiDebloat-Remover — Official Troubleshooting Guide

Full transcript dari `docs/troubleshooting.md` repo
[myruldev/MiDebloat-Remover](https://github.com/myruldev/MiDebloat-Remover/blob/main/docs/troubleshooting.md).

Gunakan ini sebagai **source of truth** kalau ada error yang gak covered di
SKILL.md utama. Versi Bahasa Indonesia sudah disesuaikan.

---

## 🚀 Cara Memasang & Memindahkan file `rish` (Shizuku) ke Termux

Agar `rish` dapat terbaca sebagai perintah sistem di Termux:

1. **Berikan Izin Akses Penyimpanan di Termux**:
   ```bash
   termux-setup-storage
   ```

2. **Salin File `rish` & `rish.dex` ke Folder Bin Termux**:

   * **Opsi 1**: File diekspor dari aplikasi Shizuku (default):
     ```bash
     cp /sdcard/Android/media/moe.shizuku.privileged.api/files/rish* $PREFIX/bin/
     ```
   * **Opsi 2**: File diletakkan di folder **`Rish Shizuku`**:
     ```bash
     cp "/sdcard/Rish Shizuku"/rish* $PREFIX/bin/
     ```
     *(Jika di Download: `cp "/sdcard/Download/Rish Shizuku"/rish* $PREFIX/bin/`)*

   * **Opsi 3**: File langsung di folder **Download**:
     ```bash
     cp /sdcard/Download/rish* $PREFIX/bin/
     ```

3. **Berikan Izin Eksekusi**:
   ```bash
   chmod +x $PREFIX/bin/rish
   ```

---

## ❌ rish: command not found

**Cause**: rish belum dipindahkan ke folder bin Termux atau PATH belum refresh.

**Fix**: Ikuti panduan "Cara Memasang & Memindahkan file rish" di atas.

---

## ❌ RISH_APPLICATION_ID is not set (Android 14+)

**Cause**: Android 14+ butuh pendefinisian ID aplikasi pemanggil
(`com.termux`) agar Shizuku mau kasih akses shell.

**Fix**:
```bash
export RISH_APPLICATION_ID=com.termux
```

Agar permanen:
```bash
echo 'export RISH_APPLICATION_ID=com.termux' >> ~/.bashrc
```

---

## ❌ Request timeout / cannot connect to Shizuku

**Cause**:
- Shizuku not running
- Battery restriction
- Autostart disabled

**Fix**:
- Shizuku status must be **RUNNING**
- Battery: **No restrictions**
- Autostart: **ON** for Termux & Shizuku

---

## ❌ Shizuku stops working after reboot

**Fix**:
- Restart Shizuku via Wireless Debugging atau ADB
- Reopen Termux dan retry

---

## ⚠️ Features missing after debloat

**Fix**: Use menu Restore (Option 10) atau:
```bash
rish -c "pm enable <package_name>"
```

---

## 📊 Check performance

```bash
rish -c "top -o RES,CPU,ARGS -s 10"
```

---

## ℹ️ Notes

- Some MIUI/HyperOS versions hide advanced settings
- Behavior may vary between devices
- Always use SAFE mode first

---

## ⚠️ Catatan dari Author yang GAK ada di repo

Berdasarkan pengalaman real pakai skill ini:

1. **Repo `RikkaApps/Shizuku-API` di GitHub CUMA berisi source code** (Java/CPP).
   URL `https://raw.githubusercontent.com/RikkaApps/Shizuku-API/master/rish`
   yang sering dikutip di tutorial itu **SALAH** — itu direktori, bukan file,
   dan isinya source code, bukan binary/shell script.

2. **Cara dapat rish yang benar**:
   - Shizuku v13+ punya card "Use Shizuku in terminal apps" di halaman utama
   - Tap card → otomatis install rish APK ke HP
   - File rish + rish.dex akan muncul di:
     `/sdcard/Android/media/moe.shizuku.privileged.api/files/`

3. **Kalau gak ada card itu**:
   - Shizuku versi lama (v12 ke bawah) → update dulu
   - Atau Shizuku belum RUNNING → Start dulu, baru card muncul
   - Atau Shizuku belum authorized Termux → Settings → Authorized apps → enable

4. **Android 14+ wajib export `RISH_APPLICATION_ID`** atau bakal error 400
   setiap kali `rish` dipanggil.
