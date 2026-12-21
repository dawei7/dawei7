// All PDF links remain available without JavaScript.
(() => {
  const byId = id => document.getElementById(id);
  const filter = byId('showcase-language');
  const languages = new Map([...filter.options].map(o => [o.value, o.dataset.english]));
  const books = [...document.querySelectorAll('.workbook')];
  const dialog = byId('sample');
  const image = byId('sample-page');
  const link = byId('open-lesson');
  const status = byId('showcase-language-status');

  function preview(edition, book) {
    const phone = matchMedia('(max-width: 600px)').matches;
    const pdf = edition.querySelectorAll('a.pdf-link')[phone ? 1 : 0];
    const title = edition.dataset.lesson;
    const locale = edition.dataset.showcaseLocale;
    byId('sample-title').textContent = title;
    byId('sample-title').lang = locale;
    byId('sample-label').textContent = book.querySelector('.eyebrow').textContent + ' · ' + languages.get(locale) + (phone ? ' · Phone PDF' : ' · Tablet PDF');
    link.href = pdf.href + '#page=' + (phone ? edition.dataset.phonePage : edition.dataset.page);
    link.hreflang = locale;
    image.hidden = true;
    byId('sample-error').hidden = false;
    byId('sample-error').textContent = 'Loading lesson…';
    image.alt = title + ' — ' + languages.get(locale) + ' workbook page';
    image.src = pdf.pathname.replace('/files/', '/samples/').replace(/\.pdf$/, '.png');
    dialog.showModal();
    dialog.querySelector('.page-view').scrollTop = 0;
  }
  image.onload = () => {
    image.hidden = false;
    byId('sample-error').hidden = true;
  };
  image.onerror = () => {
    image.hidden = true;
    byId('sample-error').textContent = 'Preview unavailable. Open the full PDF below.';
    byId('sample-error').hidden = false;
  };
  dialog.addEventListener('click', e => {
    if (e.target === dialog) dialog.close();
  });
  byId('try-app').addEventListener('click', () => dialog.close());

  const collection = books.map((book, index) => {
    const editions = new Map();
    for (const edition of book.querySelectorAll('.edition')) {
      editions.set(edition.dataset.showcaseLocale, edition);
      const button = edition.querySelector('.peek');
      if (dialog.showModal) {
        button.hidden = false;
        button.onclick = () => preview(edition, book);
      }
    }
    // Only offer languages with a published pair for this particular book.
    const label = document.createElement('label');
    label.className = 'edition-choice';
    const caption = document.createElement('span');
    caption.id = book.id + '-availability';
    const picker = document.createElement('select');
    picker.setAttribute('aria-label', 'Workbook ' + (index + 1) + ' PDF language');
    picker.setAttribute('aria-describedby', caption.id);
    for (const option of filter.options) {
      if (editions.has(option.value)) picker.append(option.cloneNode(true));
    }
    label.append(caption, picker);
    book.querySelector('.editions').before(label);

    function show(value) {
      picker.value = value;
      for (const [lang, edition] of editions) edition.hidden = lang !== value;
    }
    const param = 'wb' + (index + 1);
    picker.addEventListener('change', () => {
      show(picker.value);
      const next = new URL(location.href);
      next.searchParams.set('lang', filter.value);
      next.searchParams.set(param, picker.value);
      if (location.protocol !== 'file:') history.replaceState(null, '', next);
    });
    return { editions, caption, param, show };
  });

  function select(lang, preferences) {
    filter.value = lang;
    let count = 0;
    for (const { editions, caption, param, show } of collection) {
      const available = editions.has(lang);
      if (available) count++;
      caption.textContent = available ? 'PDF language' : 'Not yet in ' + languages.get(lang);
      caption.classList.toggle('other-edition', !available);
      const choice = [preferences.get(param), lang, 'en'].find(value => editions.has(value));
      show(choice || editions.keys().next().value);
    }
    status.textContent = (count === books.length ? 'All four workbooks' : count + ' of ' + books.length + ' workbooks') +
      ' available in ' + languages.get(lang) + '. You can change the language for each book.';
  }
  const url = new URL(location.href);
  const locale = new Intl.Locale(navigator.language);
  const preferred = locale.language === 'zh'
    ? (locale.maximize().script === 'Hant' ? 'zh-Hant' : 'zh-Hans')
    : locale.language === 'pt' ? 'pt-BR' : locale.language;
  const lang = [url.searchParams.get('lang'), preferred, 'en'].find(l => languages.has(l));
  select(lang, url.searchParams);
  byId('showcase-language-control').hidden = false;
  document.querySelector('.shelf').classList.add('filtered');
  filter.addEventListener('change', () => {
    const next = new URL(location.href);
    for (const book of collection) next.searchParams.delete(book.param);
    next.searchParams.set('lang', filter.value);
    select(filter.value, next.searchParams);
    if (location.protocol !== 'file:') history.replaceState(null, '', next);
  });

  const slider = byId('shift');
  const minus = n => String(n).replace('-', '−');
  function shift() {
    const c = Number(slider.value);
    const offset = -22 * c;
    const y = 95 + offset;
    const formula = 'y = x²' + (c === 0 ? '' : (c > 0 ? ' + ' : ' − ') + Math.abs(c));
    byId('formula').textContent = formula;
    byId('constant').value = 'c = ' + minus(c);
    byId('parabola').setAttribute('transform', 'translate(0 ' + offset + ')');
    byId('vertex').setAttribute('transform', 'translate(266 ' + y + ')');
    const label = byId('vertex').querySelector('text');
    label.textContent = '(0, ' + minus(c) + ')';
    label.setAttribute('y', c === 1 ? '13' : '19');
    byId('graph-name').textContent = formula + '. Vertex at zero, ' + c + '.';
    byId('direction').querySelector('text').textContent = c === 0 ? 'start' : (c > 0 ? 'up ' : 'down ') + Math.abs(c);
    const end = y - 147;
    const angle = Math.atan2(end - 19, 63) * 180 / Math.PI;
    const arrow = byId('direction').querySelector('path');
    arrow.setAttribute('d', 'M24 22 Q88 19 151 ' + end);
    const head = byId('arrowhead');
    head.setAttribute('transform', 'translate(151 ' + end + ') rotate(' + angle + ')');
    slider.setAttribute('aria-valuetext', 'c equals ' + c + '. Vertex at zero, ' + c);
  }
  slider.closest('.slider').hidden = false;
  slider.addEventListener('input', shift);
  shift();
})();
