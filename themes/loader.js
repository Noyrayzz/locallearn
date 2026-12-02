/* LocalLearn: tema terang yang ramah sebagai default.

   Tema per-pengguna disimpan Open WebUI di database (settings.theme), dan
   diterapkan setelah halaman termuat — jadi mengisi localStorage sekali di
   <head> saja tidak cukup: aplikasi akan menimpanya kembali menjadi gelap.

   Karena itu kelas pada <html> dipantau: selama pengguna belum pernah memilih
   tema sendiri (nilai 'system' atau belum ada), antarmuka dijaga tetap terang.
   Pilihan eksplisit 'dark' / 'her' selalu dihormati, jadi toggle tema di
   Settings tetap berfungsi. */
(() => {
  const EXPLICIT = new Set(['dark', 'oled-dark', 'her']);

  const apply = () => {
    let theme = null;
    try {
      theme = localStorage.getItem('theme');
    } catch (e) {
      return; // Penyimpanan diblokir: serahkan pada default Open WebUI.
    }
    if (EXPLICIT.has(theme)) return; // Pilihan pengguna, jangan disentuh.
    const root = document.documentElement;
    if (!root.classList.contains('light') || root.classList.contains('dark')) {
      root.classList.remove('dark');
      root.classList.add('light');
    }
    if (theme !== 'light') {
      try {
        localStorage.setItem('theme', 'light');
      } catch (e) {
        /* Abaikan. */
      }
    }
  };

  apply();
  new MutationObserver(apply).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['class'],
  });
})();

/* Kartu mulai-cepat di layar awal.

   Saran bawaan Open WebUI (default_prompt_suggestions) tidak tampil kalau
   akun sudah punya riwayat — layar awalnya diganti daftar "Recent". Untuk
   pelajar dan orang tua justru di situlah panduan paling dibutuhkan, jadi
   LocalLearn memasang empat kartu sendiri: Ringkas, Kuis, Active Recall, dan
   penjelasan dari internet. Mengklik kartu mengisi kolom tulisan, bukan
   langsung mengirim, supaya nomor halamannya bisa disesuaikan dulu. */
(() => {
  const CARDS = [
    { icon: '📄', title: 'Ringkas materi', hint: 'Tanpa perlu sebut halaman', prompt: 'rangkum', tone: 'mint' },
    { icon: '✏️', title: 'Latihan kuis', hint: 'Pilihan ganda + kunci', prompt: 'kuis', tone: 'amber' },
    { icon: '🧠', title: 'Active recall', hint: 'Diuji satu per satu, tanpa kunci', prompt: 'active recall', tone: 'lilac' },
    { icon: '🌐', title: 'Kurang lengkap?', hint: 'Tambah penjelasan dari internet', prompt: 'tambahkan penjelasan dari internet', tone: 'sky' },
  ];
  const ID = 'll-quickstart';

  // Kolom tulisan sendiri ber-id message-input-container, jadi jangan pakai
  // pencocokan awalan id: itu membuat layar kosong dianggap sudah berisi chat.
  const hasMessages = () => !!document.querySelector('#messages-container .prose');

  const fill = (text) => {
    const editor = document.querySelector('#chat-input');
    if (!editor) return;
    editor.focus();
    // execCommand dipakai karena editor tiptap hanya menerima masukan lewat
    // jalur input asli; menulis innerText saja tidak memicu state Svelte.
    document.execCommand('insertText', false, text);
  };

  const build = () => {
    const wrap = document.createElement('div');
    wrap.id = ID;
    wrap.className = 'll-quickstart';
    const label = document.createElement('p');
    label.className = 'll-quickstart-label';
    label.textContent = 'Unggah PDF lewat tombol +, lalu pilih kegiatannya:';
    wrap.appendChild(label);
    const grid = document.createElement('div');
    grid.className = 'll-quickstart-grid';
    for (const card of CARDS) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = `ll-card ll-card-${card.tone}`;
      btn.innerHTML = `<span class="ll-card-icon">${card.icon}</span>` +
        `<span class="ll-card-title">${card.title}</span>` +
        `<span class="ll-card-hint">${card.hint}</span>`;
      btn.addEventListener('click', () => fill(card.prompt));
      grid.appendChild(btn);
    }
    wrap.appendChild(grid);
    return wrap;
  };

  const sync = () => {
    if (document.documentElement.classList.contains('dark')) return;
    const existing = document.getElementById(ID);
    const editor = document.querySelector('#chat-input');
    // Kartu hanya untuk layar sambutan; di dalam percakapan (/c/...) hilang.
    const inChat = location.pathname.startsWith('/c/');
    if (!editor || hasMessages() || inChat) {
      if (existing) existing.remove();
      return;
    }
    if (existing) return;
    const composer = document.getElementById('message-input-container') || editor.closest('div.rounded-3xl');
    if (!composer || !composer.parentElement) return;
    composer.parentElement.insertBefore(build(), composer.nextSibling);
  };

  /* Sapaan dan placeholder diganti ke bahasa pengguna: "Hello, User." dan
     "How can I help you today?" tidak mengajari apa-apa ke pemakai baru. */
  const GREET_CLASS = 'll-greeting';
  const greet = () => {
    if (document.documentElement.classList.contains('dark')) return;
    const editor = document.querySelector('#chat-input');
    if (editor) {
      const placeholder = 'Unggah PDF dulu, lalu tulis misalnya: ringkas hlm 1-3';
      if (editor.getAttribute('data-placeholder') !== placeholder) {
        editor.setAttribute('data-placeholder', placeholder);
      }
    }
    if (hasMessages()) return;
    const heading = Array.from(document.querySelectorAll('div.text-3xl, h1, h2'))
      .find((el) => (el.textContent || '').trim().startsWith('Hello,'));
    if (!heading) return;
    if (!heading.classList.contains(GREET_CLASS)) {
      heading.classList.add(GREET_CLASS);
      heading.textContent = 'Halo! Selamat datang di LocalLearn 👋';
      const sub = document.createElement('p');
      sub.className = 'll-greeting-sub';
      sub.textContent = 'Teman belajar dari PDF kamu. Ringkas, bikin kuis, dan latihan ingatan — semuanya di laptop sendiri.';
      heading.insertAdjacentElement('afterend', sub);
    }
  };

  /* Chip kontekstual di atas kolom tulis: pengguna tidak perlu tahu prompt.
     "Lanjut" hanya muncul kalau jawaban terakhir memang menawarkannya. */
  const CHIP_ID = 'll-chips';
  const CHIPS = [
    { label: 'Lanjut', prompt: 'lanjut', needsOffer: true },
    { label: 'Buat kuis', prompt: 'kuis' },
    { label: 'Jelaskan lagi', prompt: 'jelaskan lebih detail' },
    { label: 'Cari di internet', prompt: 'cari di internet' },
  ];

  const lastAnswer = () => {
    const blocks = Array.from(document.querySelectorAll('#messages-container [class*="markdown"], #messages-container .prose'));
    return blocks.length ? (blocks[blocks.length - 1].innerText || '') : '';
  };

  const sendNow = (text) => {
    const editor = document.querySelector('#chat-input');
    if (!editor) return;
    editor.focus();
    document.execCommand('insertText', false, text);
    setTimeout(() => {
      const button = document.querySelector('#send-message-button');
      if (button) button.click();
    }, 150);
  };

  const syncChips = () => {
    const existing = document.getElementById(CHIP_ID);
    const editor = document.querySelector('#chat-input');
    const answer = lastAnswer();
    const inChat = location.pathname.startsWith('/c/') || answer.length > 0;
    if (!editor || !inChat) {
      if (existing) existing.remove();
      return;
    }
    const wanted = CHIPS.filter((c) => !c.needsOffer || /ketik\s+\*?\*?lanjut/i.test(answer));
    if (!wanted.length) {
      if (existing) existing.remove();
      return;
    }
    if (existing) {
      // Refresh only when the set of chips changed.
      if (existing.dataset.count === String(wanted.length)) return;
      existing.remove();
    }
    const row = document.createElement('div');
    row.id = CHIP_ID;
    row.dataset.count = String(wanted.length);
    row.className = 'll-chips';
    for (const chip of wanted) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'll-chip';
      btn.textContent = chip.label;
      btn.addEventListener('click', () => sendNow(chip.prompt));
      row.appendChild(btn);
    }
    const composer = document.getElementById('message-input-container');
    if (composer && composer.parentElement) {
      composer.parentElement.insertBefore(row, composer);
    }
  };

  const start = () => {
    sync();
    greet();
    syncChips();
    new MutationObserver(() => { sync(); greet(); syncChips(); }).observe(document.body, {
      childList: true,
      subtree: true,
    });
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
