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

  for (const book of books) {
    const fallback = document.createElement('div');
    fallback.className = 'fallback';
    fallback.append(document.createElement('p'));
    const alternatives = document.createElement('div');
    fallback.append(alternatives);
    for (const edition of book.querySelectorAll('.edition')) {
      const button = edition.querySelector('.peek');
      if (dialog.showModal) {
        button.hidden = false;
        button.onclick = () => preview(edition, book);
      }
      const lang = edition.dataset.showcaseLocale;
      if (lang === 'en' || lang === 'de') {
        const alternate = document.createElement('button');
        alternate.type = 'button';
        alternate.textContent = lang === 'en' ? 'English' : 'Deutsch';
        alternate.onclick = () => {
          filter.value = lang;
          filter.dispatchEvent(new Event('change'));
          edition.querySelector('.pdf-link').focus({ preventScroll: true });
        };
        alternatives.append(alternate);
      }
    }
    book.querySelector('.editions').append(fallback);
  }

  function select(lang) {
    filter.value = lang;
    let count = 0;
    for (const book of books) {
      let found = false;
      for (const edition of book.querySelectorAll('.edition')) {
        edition.hidden = edition.dataset.showcaseLocale !== lang;
        if (!edition.hidden) found = true;
      }
      const fallback = book.querySelector('.fallback');
      fallback.hidden = found;
      fallback.querySelector('p').textContent = 'Not yet in ' + languages.get(lang) + '. Switch collection to';
      if (found) count++;
    }
    status.textContent = (count === books.length ? 'All four workbooks' : count + ' of ' + books.length + ' workbooks') +
      ' available in ' + languages.get(lang) + '.';
  }
  const url = new URL(location.href);
  const browserLang = navigator.language.split('-')[0];
  const preferred = browserLang === 'pt' ? 'pt-BR' : browserLang;
  const lang = [url.searchParams.get('lang'), preferred, 'en'].find(l => languages.has(l));
  select(lang);
  byId('showcase-language-control').hidden = false;
  document.querySelector('.shelf').classList.add('filtered');
  filter.addEventListener('change', () => {
    select(filter.value);
    const next = new URL(location.href);
    next.searchParams.set('lang', filter.value);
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
