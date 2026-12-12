(function () {
  const regionsEl = document.getElementById('regions');
  const statusEl = document.getElementById('status');
  const cardsEl = document.getElementById('cards');
  const indoorBtn = document.getElementById('indoor-toggle');

  let data = { regions: [], places: [] };
  let selectedRegion = null;
  let indoorOnly = false;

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

    const badges = document.createElement('div');
    badges.className = 'badges';

    const kind = document.createElement('span');
    kind.className = 'kind';
    kind.textContent = place.kind;
    badges.append(kind);

    if (place.indoor === true) {
      const tag = document.createElement('span');
      tag.className = 'kind indoor-tag';
      tag.textContent = '실내';
      badges.append(tag);
    }

    const desc = document.createElement('p');
    desc.className = 'desc';
    desc.textContent = place.desc;

    card.append(title, badges, desc);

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

  function render() {
    regionsEl.querySelectorAll('button').forEach(function (btn) {
      btn.setAttribute('aria-pressed', String(btn.dataset.region === selectedRegion));
    });
    indoorBtn.setAttribute('aria-pressed', String(indoorOnly));
    cardsEl.replaceChildren();

    if (selectedRegion === null) {
      statusEl.textContent = indoorOnly
        ? '지역을 고르면 실내에서 갈 만한 곳만 보여 드려요.'
        : '지역을 골라 보세요.';
      return;
    }

    const all = data.places.filter(function (p) { return p.region === selectedRegion; });
    if (all.length === 0) {
      statusEl.textContent = selectedRegion + ' 장소는 아직 준비 중이에요.';
      return;
    }

    const shown = indoorOnly ? all.filter(function (p) { return p.indoor === true; }) : all;
    if (shown.length === 0) {
      statusEl.textContent =
        selectedRegion + '에는 실내에서 갈 만한 곳이 아직 없어요. 버튼을 끄면 전체를 볼 수 있어요.';
      return;
    }

    statusEl.textContent = indoorOnly
      ? selectedRegion + ' · 실내 장소 ' + shown.length + '곳'
      : selectedRegion + ' · 갈 만한 곳 ' + shown.length + '곳';
    shown.forEach(function (p) { cardsEl.append(makeCard(p)); });
  }

  function renderRegions() {
    data.regions.forEach(function (region) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'region-btn';
      btn.dataset.region = region;
      btn.setAttribute('aria-pressed', 'false');
      btn.textContent = region;
      btn.addEventListener('click', function () {
        selectedRegion = region;
        render();
      });
      regionsEl.append(btn);
    });
  }

  indoorBtn.addEventListener('click', function () {
    indoorOnly = !indoorOnly;
    render();
  });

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
