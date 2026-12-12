(function () {
  const regionsEl = document.getElementById('regions');
  const statusEl = document.getElementById('status');
  const cardsEl = document.getElementById('cards');
  let data = { regions: [], places: [] };

  function isHttpUrl(url) {
    try {
      const u = new URL(url);
      return u.protocol === 'http:' || u.protocol === 'https:';
    } catch (e) {
      return false;
    }
  }

  function makeCard(place) {
    const card = document.createElement('article');
    card.className = 'card';

    const title = document.createElement('h2');
    title.textContent = place.name;

    const kind = document.createElement('span');
    kind.className = 'kind';
    kind.textContent = place.kind;

    const desc = document.createElement('p');
    desc.className = 'desc';
    desc.textContent = place.desc;

    card.append(title, kind, desc);

    if (isHttpUrl(place.source)) {
      const link = document.createElement('a');
      link.href = place.source;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = '참고 링크 ↗';
      card.append(link);
    }
    return card;
  }

  function showRegion(region) {
    regionsEl.querySelectorAll('button').forEach(function (btn) {
      btn.setAttribute('aria-pressed', String(btn.dataset.region === region));
    });

    const places = data.places.filter(function (p) { return p.region === region; });
    cardsEl.replaceChildren();

    if (places.length === 0) {
      statusEl.textContent = region + ' 장소는 아직 준비 중이에요.';
      return;
    }
    statusEl.textContent = region + ' · 갈 만한 곳 ' + places.length + '곳';
    places.forEach(function (p) { cardsEl.append(makeCard(p)); });
  }

  function renderRegions() {
    data.regions.forEach(function (region) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'region-btn';
      btn.dataset.region = region;
      btn.setAttribute('aria-pressed', 'false');
      btn.textContent = region;
      btn.addEventListener('click', function () { showRegion(region); });
      regionsEl.append(btn);
    });
  }

  fetch('data/places.json')
    .then(function (res) {
      if (!res.ok) throw new Error('HTTP ' + res.status);
      return res.json();
    })
    .then(function (json) {
      data = json;
      renderRegions();
    })
    .catch(function () {
      statusEl.textContent =
        '장소 데이터를 불러오지 못했어요. index.html 을 파일로 직접 열면 막힐 수 있으니, 이 폴더를 로컬 웹 서버로 열어 주세요.';
    });
})();
