const form = document.querySelector('form[role="search"]');
const query = document.querySelector('#query');
const catalog = document.querySelector('#catalog');
const results = document.querySelector('#results');
const list = results.querySelector('ol');
const courses = [...catalog.querySelectorAll('.book')].map(a =>
  [a.querySelector('h3').textContent, 'Course', a.getAttribute('href')]);
const normalize = s => s.normalize('NFKD').toLocaleLowerCase(query.lang)
  .replace(/\p{M}/gu,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim();

fetch('topics.json').then(r => r.json()).then(topics => {
  const records = courses.concat(topics).map(([title,subject,url]) =>
    ({title,subject,url,words:normalize(title+' '+subject)}));
  function filter() {
    const value = normalize(query.value);
    catalog.hidden = !!value;
    results.hidden = !value;
    if (!value) return;
    const words = value.split(' ');
    const matches = records.filter(row => words.every(w => row.words.includes(w)));
    results.querySelector('h2').textContent = matches.length
      ? matches.length+' result'+(matches.length === 1 ? '' : 's') : 'No matches. Try a shorter search.';
    list.replaceChildren();
    for (const {title,subject,url} of matches) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      const label = document.createElement('span');
      label.textContent = subject;
      a.href = url;
      a.lang = query.lang;
      a.dir = 'auto';
      a.append(label,title);
      li.append(a);
      list.append(li);
    }
  }
  form.hidden = false;
  form.onsubmit = e => { e.preventDefault(); filter(); };
  query.addEventListener('input', filter);
  document.querySelectorAll('.levels a').forEach(a => a.addEventListener('click', () => {
    query.value = '';
    filter();
  }));
  filter();
}).catch(() => { form.hidden = true; });
