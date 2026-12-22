# VLR Agent website

Situs statis Next.js. Model sudah dihitung di `public/model` oleh `python -m pipeline ekspor`.

```bash
npm install
npm run dev      # buka http://localhost:3000
npm run build    # hasil siap unggah di folder out/
```

Di Vercel: atur Root Directory ke `web`. Build command dan output terdeteksi otomatis.

## Interaksi

- Kartu agent miring mengikuti kursor, dengan sorotan dan kilau saat hover.
- Klik memunculkan riak dari titik klik. Agent terbang ke slot lineup dan slot berkedip saat terkunci.
- Rekomendasi bertukar posisi dengan animasi, dan batang peluangnya memanjang atau memendek.
- Garis penanda map dan filter peran meluncur ke pilihan baru. Nama map raksasa bergeser saat map diganti.
- "Complete the lineup" mengisi slot satu per satu.
- Semua animasi mati bila sistem diatur untuk mengurangi gerakan.

Gambar agent sengaja tidak dipakai. Ikon peran dibuat sendiri.
