#!/usr/bin/env node
// Site sanity tests — run before merging any homepage change.
//
//   1. starts an HTTP server (python3 -m http.server) on a random port
//   2. fetches every HTML page + a sample of static assets
//   3. parses each HTML and asserts a list of invariants
//   4. exits non-zero on any failure with a clear summary
//
// Usage:  node scripts/test-site.mjs

import { spawn } from 'node:child_process';
import { setTimeout as wait } from 'node:timers/promises';
import fs from 'node:fs/promises';
import net from 'node:net';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SITE_URL, PAGE_SEO, FAQ, BUSINESS, SITE_VERIFICATION, canonicalPath } from './seo.mjs';
import { PROJECTS } from './projects-data.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// ---- Helpers ---------------------------------------------------------------
function freePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.unref();
    srv.on('error', reject);
    srv.listen(0, () => {
      const { port } = srv.address();
      srv.close(() => resolve(port));
    });
  });
}

async function waitFor(url, timeoutMs = 5000) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    try {
      const r = await fetch(url);
      if (r.ok) return;
    } catch {}
    await wait(100);
  }
  throw new Error(`server did not respond at ${url} within ${timeoutMs}ms`);
}

class Reporter {
  passed = 0;
  failures = [];

  pass(name) {
    this.passed++;
    console.log(`  [32m✓[0m ${name}`);
  }
  fail(name, detail) {
    this.failures.push({ name, detail });
    console.log(`  [31m✗[0m ${name}\n     ${detail}`);
  }
  ok(cond, name, detail = '') {
    cond ? this.pass(name) : this.fail(name, detail);
  }
  section(name) {
    console.log(`\n[1m▶ ${name}[0m`);
  }
  summary() {
    console.log(`\n[1m=== ${this.passed} passed, ${this.failures.length} failed ===[0m`);
    return this.failures.length === 0;
  }
}

// ---- Page list -------------------------------------------------------------
const PAGES = [
  '/',
  '/about.html',
  '/process.html',
  '/faq.html',
  '/reviews.html',
  '/project/',
  '/project/1.html',
  '/project/2.html',
  '/project/3.html',
  '/project/4.html',
  '/project/5.html',
  '/project/6.html',
  '/project/7.html',
];

// 비공개(secret) 포트폴리오 — 링크 + 비밀번호를 아는 사람만 보는 페이지.
// 공개 네비게이션에서는 링크되지 않아야 하고, 검색엔진 색인도 막혀야 한다.
const SECRET_PAGES = ['/secret/', '/secret/1.html'];

// sha256('enlivenspace') — 페이지에 비밀번호 원문이 아니라 이 해시만 들어간다
const SECRET_HASH = '4fb6e6d8a1a2e9ae3c4acc0d178014747fc950ac48be96a31a63d7bb2bb60e40';

const TALLY = 'https://tally.so/r/J9eROr';

// ---- Test suites -----------------------------------------------------------

// Per-page invariants enforced via raw HTML inspection
function checkPageHtml(report, page, html) {
  const tag = `[${page}]`;

  // Tailwind config name must be correct (otherwise bg-ink etc. are silently dropped)
  report.ok(
    /tailwind\.config\s*=/.test(html) && !/tailwindcss\.config\s*=/.test(html),
    `${tag} tailwind.config name correct`,
    'must use `tailwind.config = {...}` not `tailwindcss.config`',
  );

  // Header logo must be image (not legacy <span>Enliven Space</span>)
  report.ok(
    /class="site-logo"[\s\S]*?<img\b[\s\S]*?src="\/images\/logo\/logo-dark/.test(html),
    `${tag} header logo uses logo-dark image`,
    'header <a.site-logo> should contain <img src="/images/logo/logo-dark...">',
  );

  // Footer logo must be image (not legacy <span>ENLIVEN<br/>SPACE</span>)
  report.ok(
    /class="footer-logo"[\s\S]*?<img\b[\s\S]*?src="\/images\/logo\/logo-light/.test(html),
    `${tag} footer logo uses logo-light image`,
    'footer <a.footer-logo> should contain <img src="/images/logo/logo-light...">',
  );

  // Footer SNS exactly 3 icons (kakao / instagram / naver blog) — YouTube removed
  const youtube = /aria-label="YouTube"/.test(html);
  report.ok(!youtube, `${tag} no YouTube icon in footer`, 'YouTube icon should be removed');

  // Look only within the .footer-sns block to avoid catching e.g. share popup
  const snsBlock = html.match(/<div class="footer-sns"[\s\S]*?<\/div>/);
  const labels = snsBlock
    ? [...snsBlock[0].matchAll(/aria-label="(카카오톡 채널|Instagram|네이버 블로그)"/g)].map((m) => m[1])
    : [];
  report.ok(
    labels.length === 3 && new Set(labels).size === 3,
    `${tag} footer has 3 SNS icons (kakao, instagram, naver blog)`,
    `got: ${JSON.stringify(labels)}`,
  );

  // Naver Blog SVG must contain literal "Blog" text element (so the cut-out shows)
  const blogBlock = html.match(/aria-label="네이버 블로그"[\s\S]*?<\/a>/);
  report.ok(
    !!blogBlock && /<text\b[^>]*>Blog<\/text>/.test(blogBlock[0]),
    `${tag} naver blog SVG contains "Blog" text`,
    'expected <text>Blog</text> inside the blog icon SVG',
  );

  // Consult buttons must point to Tally URL (no leftover href="#" + data-action="consult")
  const placeholderConsult = /href="#"[^>]*data-action="consult"|data-action="consult"[^>]*href="#"/m.test(html);
  report.ok(!placeholderConsult, `${tag} no placeholder href="#" on consult buttons`,
    'consult buttons should link to https://tally.so/r/J9eROr');

  const consultLinks = [...html.matchAll(/<a [^>]*data-action="consult"[^>]*>/g)];
  for (const m of consultLinks) {
    const tag2 = `${tag} consult <a ${m[0].slice(3, 60)}…>`;
    report.ok(m[0].includes(TALLY), `${tag2} → Tally URL`, `got: ${m[0]}`);
  }

  // Hero text overlay must have z-10 so gradient doesn't dim the title
  // (does not apply to homepage — its hero markup is different)
  if (page !== '/') {
    const heroOverlay = /<div class="absolute inset-0[^"]*flex items-end[^"]*pointer-events-none">/m;
    const withZ10    = /<div class="absolute inset-0 z-10 flex items-end pointer-events-none">/m;
    // Only assert if the page has a hero overlay at all
    if (heroOverlay.test(html)) {
      report.ok(withZ10.test(html), `${tag} hero text overlay has z-10`,
        'add `z-10` to keep text above the gradient');
    }
  }

  // Eyebrow + hero subtitle must use solid white (no /80, /90 opacity variant)
  // Only enforced on pages that have a hero with eyebrow text
  const dimmedHero = /text-white\/(80|90)/.test(html);
  report.ok(!dimmedHero, `${tag} no dimmed text-white/80,90 in hero`,
    'use pure `text-white` for hero overlay text');

  // Floating consult/kakao buttons must NOT use the stale `data-url="#"` attribute
  // (the JS handler used to gate on this — now it gates on href, so the attr is dead weight)
  const floatConsult = html.match(/class="fab-item fab-item--consult"[^>]*>/);
  if (floatConsult) {
    report.ok(
      floatConsult[0].includes(TALLY),
      `${tag} floating 상담신청 button → Tally URL`,
      `got: ${floatConsult[0]}`,
    );
  }

  // 우측 하단 FAB 는 상담신청 단일 버튼 — 카카오 토글(2026-12 제거)이 되살아나면 실패
  const fabBlock = html.match(/<div class="fab" id="fab"[\s\S]*?<\/div>/);
  report.ok(!!fabBlock, `${tag} has floating 상담신청 FAB`);
  if (fabBlock) {
    report.ok(
      !/fab-item--kakao|fab-main|fab-face/.test(fabBlock[0]),
      `${tag} FAB has no kakao toggle (상담신청 단일 버튼)`,
      '우측 하단 FAB 는 상담신청 하나만 — 카카오 위젯/토글 버튼 금지',
    );
    report.ok(
      (fabBlock[0].match(/data-action="consult"/g) || []).length === 1,
      `${tag} FAB holds exactly one consult link`,
    );
  }

  // 헤더 네비 우측 끝 상담신청 CTA — PC 전용, 전 페이지에 정확히 하나
  const navBlock = html.match(/<nav class="site-nav"[\s\S]*?<\/nav>/);
  report.ok(!!navBlock, `${tag} has site-nav`);
  if (navBlock) {
    const navCta = [...navBlock[0].matchAll(/<a class="nav-consult"[^>]*>/g)];
    report.ok(navCta.length === 1, `${tag} site-nav has exactly one 상담신청 CTA`,
      `found ${navCta.length} <a class="nav-consult">`);
    if (navCta.length === 1) {
      report.ok(navCta[0][0].includes(TALLY), `${tag} 네비 상담신청 CTA → Tally URL`,
        `got: ${navCta[0][0]}`);
    }
    // CTA 는 네비의 마지막 항목이어야 함 (후기 다음)
    report.ok(/<a class="nav-consult"[^>]*>상담신청<\/a>\s*<\/nav>/.test(navBlock[0]),
      `${tag} 상담신청 CTA is the last nav item`);
  }

  // 좌측 고정 상담신청 위젯 — 전 페이지에 정확히 하나, Tally 링크
  const sideConsult = [...html.matchAll(/<a class="side-consult"[^>]*>/g)];
  report.ok(sideConsult.length === 1, `${tag} has exactly one 좌측 상담신청 위젯`,
    `found ${sideConsult.length} <a class="side-consult">`);
  if (sideConsult.length === 1) {
    report.ok(sideConsult[0][0].includes(TALLY), `${tag} 좌측 상담신청 위젯 → Tally URL`,
      `got: ${sideConsult[0][0]}`);
    report.ok(/<span class="side-consult-label">상담신청<\/span>/.test(html),
      `${tag} 좌측 위젯 label is 상담신청`);
  }

  // 공간이야기는 /about.html 로 통합됨 — 어떤 페이지에도 /story.html 링크가 남으면 안 됨
  report.ok(!/href="\/story\.html"/.test(html), `${tag} no stale /story.html link`,
    '공간이야기는 /about.html 의 #story 섹션으로 통합됨');

  // Favicon + web app icons — all pages must declare this set so browsers,
  // iOS Home Screen, and Android PWA all pick a high-quality icon.
  // (No SVG favicon — the logo source is raster, so PNG is the canonical form.)
  const faviconChecks = [
    [/<link[^>]+rel="icon"[^>]+type="image\/png"[^>]+sizes="32x32"[^>]+href="\/images\/favicon\.png"/, 'PNG 32 favicon'],
    [/<link[^>]+rel="apple-touch-icon"[^>]+sizes="180x180"[^>]+href="\/images\/favicon-180\.png"/, 'apple-touch-icon 180'],
    [/<link[^>]+rel="manifest"[^>]+href="\/images\/site\.webmanifest"/, 'web manifest link'],
    [/<meta[^>]+name="theme-color"[^>]+content="#ffffff"/, 'theme-color meta'],
  ];
  // Conversely, must NOT reference the removed SVG favicon
  report.ok(!/favicon\.svg/.test(html), `${tag} no stale favicon.svg reference`,
    'remove leftover <link rel="icon" type="image/svg+xml"> — source is raster only');
  for (const [re, label] of faviconChecks) {
    report.ok(re.test(html), `${tag} head includes ${label}`,
      `missing or malformed <link>/<meta> for ${label}`);
  }

  // Project detail gallery must use the puzzle masonry layout (JS-positioned).
  // The old fixed `grid-cols-3` + `row-span-2` hero left bottom-right holes when
  // card counts didn't divide evenly — masonry packs every column gap-free.
  // Portfolio listing: a project can belong to more than one filter (e.g. the
  // Itaewon house is also run as an Airbnb → 주택 + 상업공간). data-type is a
  // space-separated list and the filter script must match by token, not ===.
  if (page === '/project/') {
    report.ok(/card\.dataset\.type \|\| ''\)\.split\(' '\)/.test(html),
      `${tag} filter matches data-type as a space-separated list`,
      "filter should use (card.dataset.type || '').split(' ') — a card may carry multiple types");
    report.ok(/data-type="[^"]*\bcommercial\b[^"]*"/.test(html),
      `${tag} at least one card is tagged commercial (상업공간 filter not empty)`,
      '상업공간 필터에 걸리는 카드가 하나도 없음');
    report.ok(/data-type="house commercial"/.test(html),
      `${tag} 이태원 단독주택 card carries both house and commercial`,
      '이태원 카드는 주택/상업공간 양쪽에 노출되어야 함');
  }

  if (/^\/project\/\d+\.html$/.test(page)) {
    report.ok(/id="gallery" class="masonry"/.test(html),
      `${tag} gallery uses masonry container`,
      'detail gallery should be <div id="gallery" class="masonry"> (퍼즐형 빈틈 없는 배치)');
    report.ok(/function layoutMasonry\(/.test(html),
      `${tag} gallery has layoutMasonry() positioning script`,
      'masonry layout script missing — cards would not be positioned');
    report.ok(/class="gallery-item[^"]*"[^>]*\sdata-ar="/.test(html),
      `${tag} gallery-item cards carry data-ar (aspect for height calc)`,
      'each card needs data-ar so masonry can compute its height without waiting for image load');
  }
}

// 비공개 포트폴리오로 들어가는 입구는 두 곳 — 푸터 '정보' 컬럼의 "후기 / Secret",
// 그리고 모바일 메뉴 맨 아래의 작은 "Secret". 데스크톱 상단 네비에는 넣지 않는다.
function checkSecretEntryLink(report, page, html) {
  const tag = `[${page}]`;

  const nav = html.match(/<nav class="site-nav"[\s\S]*?<\/nav>/);
  report.ok(
    !nav || !/href="\/secret\//.test(nav[0]),
    `${tag} no /secret/ link in site-nav`,
    '데스크톱 상단 네비에는 넣지 않는다 — 푸터와 모바일 메뉴 두 곳만',
  );

  // 1) 푸터 '정보' 컬럼: 후기 / Secret
  const footerEntries = [...html.matchAll(/<a href="\/secret\/" class="footer-secret"[^>]*>Secret<\/a>/g)];
  report.ok(
    footerEntries.length === 1,
    `${tag} exactly one footer entry link to /secret/`,
    `푸터에 .footer-secret 링크가 정확히 하나 있어야 함 — got ${footerEntries.length}`,
  );
  report.ok(
    /<a href="\/reviews\.html">후기<\/a><span class="footer-col-sep">\/<\/span><a href="\/secret\/" class="footer-secret"/.test(html),
    `${tag} footer entry sits next to 후기 in the 정보 column`,
    '"후기 / Secret" 형태로 같은 <li> 안에 붙어야 한다',
  );

  // 2) 모바일 메뉴: 후기 다음 줄의 작은 Secret
  const mobile = html.match(/<div id="mobile-menu"[\s\S]*?<\/div>\s*\n\s*<main/);
  report.ok(!!mobile, `${tag} mobile menu block found`, '모바일 메뉴 마크업을 찾지 못함');
  if (mobile) {
    const mobileEntries = [...mobile[0].matchAll(/<a href="\/secret\/" class="mobile-menu-secret"[^>]*>Secret<\/a>/g)];
    report.ok(
      mobileEntries.length === 1,
      `${tag} exactly one mobile-menu entry link to /secret/`,
      `모바일 메뉴에 .mobile-menu-secret 링크가 정확히 하나 있어야 함 — got ${mobileEntries.length}`,
    );
    report.ok(
      /<a href="\/reviews\.html">후기<\/a>\s*\n\s*<a href="\/secret\/" class="mobile-menu-secret"/.test(mobile[0]),
      `${tag} mobile-menu entry sits right after 후기`,
      '모바일 메뉴에서 후기 바로 다음 항목이어야 한다',
    );
  }
}

// 비공개 포트폴리오 전용 invariant
function checkSecretPageHtml(report, page, html) {
  const tag = `[${page}]`;

  report.ok(
    new RegExp(`<body[^>]+data-secret-hash="${SECRET_HASH}"`).test(html),
    `${tag} body carries the secret password hash`,
    '<body data-secret-hash="<sha256(비밀번호)>"> 가 있어야 게이트가 동작한다',
  );

  report.ok(
    !/data-secret-password|const\s+SECRET_PASSWORD/.test(html),
    `${tag} password is not embedded in plain text`,
    '비밀번호 원문을 페이지에 넣지 말 것 — 해시만 둔다',
  );

  report.ok(
    /<meta[^>]+name="robots"[^>]+content="[^"]*noindex[^"]*"/.test(html),
    `${tag} head declares robots noindex`,
    '검색 결과에 노출되면 "링크를 아는 사람만" 이 깨진다',
  );

  report.ok(
    /<div id="secret-gate"[^>]*\shidden[^>]*>/.test(html),
    `${tag} gate markup present (#secret-gate)`,
    '비밀번호 입력 화면 마크업이 없음',
  );

  report.ok(
    /<div id="secret-content"\s+hidden>/.test(html),
    `${tag} content starts hidden (#secret-content)`,
    'JS 가 꺼져 있을 때도 내용이 보이면 안 되므로 hidden 으로 시작해야 한다',
  );

  report.ok(
    /<script src="\/js\/secret-gate\.js"><\/script>/.test(html),
    `${tag} loads /js/secret-gate.js`,
    '게이트 스크립트가 로드되지 않으면 페이지가 영영 안 열린다',
  );
}


// ---- SEO invariants --------------------------------------------------------
// 값의 단일 출처는 scripts/seo.mjs. 여기서는 "그 값이 실제 HTML 에 박혔는가" 만 본다.
// (검색엔진/AI 크롤러가 보는 것은 생성 스크립트가 아니라 배포된 HTML 이므로)

function jsonLdBlocks(report, tag, html) {
  const blocks = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)];
  const parsed = [];
  for (const [i, m] of blocks.entries()) {
    try {
      parsed.push(JSON.parse(m[1]));
      report.pass(`${tag} JSON-LD #${i + 1} parses`);
    } catch (e) {
      report.fail(`${tag} JSON-LD #${i + 1} parses`, String(e));
    }
  }
  return parsed;
}

// 한 JSON-LD 문서(@graph 포함) 안에서 해당 @type 을 가진 노드를 찾는다
function findType(docs, type) {
  const walk = (node) => {
    if (Array.isArray(node)) return node.flatMap(walk);
    if (node && typeof node === 'object') {
      const t = node['@type'];
      const hit = Array.isArray(t) ? t.includes(type) : t === type;
      return [...(hit ? [node] : []), ...Object.values(node).flatMap(walk)];
    }
    return [];
  };
  return walk(docs);
}

function checkSeo(report, page, html) {
  const tag = `[${page}]`;
  // Pages 가 .html 을 떼고 308 리디렉션하므로 대표 주소는 확장자 없는 쪽
  const expected = SITE_URL + canonicalPath(page);

  // 생성 블록 마커 — 손으로 고친 흔적이 남아 다음 빌드에 날아가는 사고 방지
  report.ok(
    (html.match(/<!-- SEO:START/g) || []).length === 1 && (html.match(/<!-- SEO:END -->/g) || []).length === 1,
    `${tag} has exactly one generated SEO block`,
    'SEO 블록은 scripts/seo.mjs 가 단일 출처 — 직접 편집 금지',
  );

  // canonical — 두 도메인(enlivenspace.com / enlivespace.com)이 같은 사이트를 서빙하므로
  // canonical 이 없으면 중복 콘텐츠로 색인된다.
  const canonicals = [...html.matchAll(/<link rel="canonical" href="([^"]+)"/g)].map((m) => m[1]);
  report.ok(canonicals.length === 1, `${tag} exactly one canonical link`, `got ${canonicals.length}`);
  report.ok(canonicals[0] === expected, `${tag} canonical → ${expected}`, `got: ${canonicals[0]}`);

  // og:url 은 canonical 과 같아야 한다 (다르면 SNS 공유본이 다른 URL 로 샌다)
  const ogUrl = html.match(/<meta property="og:url" content="([^"]+)"/)?.[1];
  report.ok(ogUrl === expected, `${tag} og:url matches canonical`, `got: ${ogUrl}`);

  // 공개 페이지는 색인돼야 한다
  const robots = html.match(/<meta name="robots" content="([^"]+)"/)?.[1] || '';
  report.ok(/\bindex\b/.test(robots) && !/noindex/.test(robots),
    `${tag} robots meta allows indexing`, `got: ${robots}`);

  // title / description — AI 검색과 SERP 가 그대로 인용하는 두 줄
  const title = html.match(/<title>([\s\S]*?)<\/title>/)?.[1] || '';
  const desc = html.match(/<meta name="description" content="([^"]*)"/)?.[1] || '';
  report.ok(title.length >= 10 && title.length <= 70, `${tag} title length sane (${title.length})`, title);
  report.ok(desc.length >= 50 && desc.length <= 200, `${tag} description length sane (${desc.length})`, desc);
  report.ok(/인라이븐스페이스/.test(title), `${tag} title carries the brand name`, title);

  // seo.mjs 에 선언한 값과 실제 HTML 이 어긋나지 않는지 (정적 페이지만)
  const declared = PAGE_SEO[page];
  if (declared) {
    report.ok(title === declared.title, `${tag} title matches PAGE_SEO`, `got: ${title}`);
    report.ok(desc === declared.description, `${tag} description matches PAGE_SEO`, `got: ${desc}`);
  }

  // OG / Twitter 카드 (카카오톡·슬랙·X 공유 미리보기)
  for (const [re, label] of [
    [/<meta property="og:type" content="\w+"/, 'og:type'],
    [/<meta property="og:title" content="[^"]+"/, 'og:title'],
    [/<meta property="og:description" content="[^"]+"/, 'og:description'],
    [/<meta property="og:image" content="https:\/\/[^"]+"/, 'og:image (절대 URL)'],
    [/<meta property="og:locale" content="ko_KR"/, 'og:locale'],
    [/<meta name="twitter:card" content="summary_large_image"/, 'twitter:card'],
  ]) {
    report.ok(re.test(html), `${tag} head includes ${label}`, `missing ${label}`);
  }

  // 구조화 데이터
  const docs = jsonLdBlocks(report, tag, html);
  report.ok(docs.length >= 1, `${tag} has at least one JSON-LD block`, '구조화 데이터 없음');

  if (page === '/') {
    const biz = findType(docs, 'HomeAndConstructionBusiness');
    report.ok(biz.length === 1, `${tag} declares one LocalBusiness node`, `got ${biz.length}`);
    if (biz[0]) {
      const b = biz[0];
      report.ok(b.telephone === BUSINESS.telephone, `${tag} LocalBusiness telephone matches seo.mjs`, `got: ${b.telephone}`);
      report.ok(b.email === BUSINESS.email, `${tag} LocalBusiness email matches seo.mjs`, `got: ${b.email}`);
      report.ok(b.taxID === BUSINESS.taxID, `${tag} LocalBusiness taxID = 사업자등록번호`, `got: ${b.taxID}`);
      report.ok(b.address?.addressLocality === BUSINESS.addressLocality,
        `${tag} LocalBusiness address.addressLocality`, `got: ${b.address?.addressLocality}`);
      report.ok(Array.isArray(b.sameAs) && b.sameAs.length === BUSINESS.sameAs.length,
        `${tag} LocalBusiness sameAs lists every SNS channel`, `got: ${JSON.stringify(b.sameAs)}`);
      // 구조화 데이터의 전화/사업자번호는 푸터에 보이는 값과 같아야 한다
      report.ok(html.includes(BUSINESS.telephoneDisplay),
        `${tag} 푸터 전화번호가 JSON-LD 와 같은 번호`, BUSINESS.telephoneDisplay);
      report.ok(html.includes(BUSINESS.taxID),
        `${tag} 푸터 사업자등록번호가 JSON-LD 와 같은 번호`, BUSINESS.taxID);
    }
    report.ok(findType(docs, 'WebSite').length === 1, `${tag} declares a WebSite node`);

    // 서치콘솔 소유권 확인 코드 — seo.mjs 에 넣으면 홈페이지에 실제로 박혀야 한다
    for (const [key, meta] of [['google', 'google-site-verification'], ['naver', 'naver-site-verification']]) {
      if (!SITE_VERIFICATION[key]) continue;
      report.ok(
        html.includes(`<meta name="${meta}" content="${SITE_VERIFICATION[key]}" />`),
        `${tag} ${meta} 태그가 홈페이지에 있음`,
        `seo.mjs 의 SITE_VERIFICATION.${key} 값이 반영되지 않음`,
      );
    }
  } else {
    const crumbs = findType(docs, 'BreadcrumbList');
    report.ok(crumbs.length === 1, `${tag} declares a BreadcrumbList`, `got ${crumbs.length}`);
  }

  // 사이트 전체에서 /faq.html 로 가는 길이 열려 있어야 색인된다
  report.ok(/<nav class="site-nav"[\s\S]*?<a href="\/faq\.html">자주 묻는 질문<\/a>[\s\S]*?<\/nav>/.test(html),
    `${tag} site-nav links to /faq.html`, '상단 네비에 FAQ 링크 없음');
  report.ok(/<li><a href="\/faq\.html">자주 묻는 질문<\/a><\/li>/.test(html),
    `${tag} footer '안내' column links to /faq.html`, '푸터에 FAQ 링크 없음');
}

// FAQ 페이지 — 화면에 보이는 문답과 FAQPage 구조화 데이터가 같은 원문이어야 한다.
// (구조화 데이터에만 있고 본문에 없는 FAQ 는 구글이 스팸으로 본다)
function checkFaqPage(report, html) {
  const tag = '[/faq.html]';
  const docs = jsonLdBlocks(report, tag, html);
  const faq = findType(docs, 'FAQPage')[0];
  report.ok(!!faq, `${tag} declares FAQPage JSON-LD`, 'FAQPage 구조화 데이터 없음');
  if (!faq) return;

  report.ok(faq.mainEntity.length === FAQ.length,
    `${tag} FAQPage has ${FAQ.length} questions`, `got ${faq.mainEntity.length}`);

  const details = (html.match(/<details class="faq-item"/g) || []).length;
  report.ok(details === FAQ.length,
    `${tag} body renders ${FAQ.length} <details> items`, `got ${details}`);

  for (const f of FAQ) {
    // 접혀 있어도 DOM 에 있어야 크롤러가 읽는다 → 본문 HTML 안에 문답이 그대로 존재
    report.ok(html.includes(f.q), `${tag} body contains question: ${f.q.slice(0, 20)}…`, f.q);
    report.ok(html.includes(f.a), `${tag} body contains its answer verbatim`, f.q);
  }

  // 업체 정보가 이미지가 아닌 HTML 텍스트로 있어야 한다 (AI 검색이 읽는 형태)
  for (const needle of [BUSINESS.taxID, BUSINESS.telephoneDisplay, BUSINESS.email, '경기도 용인시 수지구', '김효진']) {
    report.ok(html.includes(needle), `${tag} 업체 정보 HTML 텍스트 포함: ${needle}`, needle);
  }
}


// 404 페이지 — Cloudflare Pages 는 404.html 이 없으면 없는 경로에도 index.html 을
// HTTP 200 으로 돌려준다(soft 404). 그러면 존재하지 않는 수많은 주소가 홈 내용으로
// 중복 색인되고, /robots.txt 같은 파일 요청에도 HTML 이 나간다.
async function check404Page(report, base) {
  const r = await fetch(base + '/404.html');
  report.ok(r.ok, `404.html exists (HTTP ${r.status})`,
    'Cloudflare Pages 가 soft 404 를 내지 않으려면 404.html 이 있어야 한다');
  if (!r.ok) return;
  const html = await r.text();

  report.ok(/<meta name="robots" content="[^"]*noindex[^"]*"/.test(html),
    '404.html declares robots noindex', '404 페이지가 색인되면 안 된다');
  report.ok(!/rel="canonical"/.test(html),
    '404.html has no canonical link', '존재하지 않는 주소에 canonical 을 달면 안 된다');
  report.ok(!/<!-- SEO:START/.test(html),
    '404.html is not a generated SEO page', '404 는 build-seo.mjs 대상이 아니다');
  report.ok(/<a href="\/"[^>]*>홈<\/a>/.test(html) && /href="\/project\/"/.test(html),
    '404.html links back into the site', '막다른 길이 되지 않게 주요 페이지 링크가 있어야 한다');
  checkPageHtml(report, '/404.html', html);
}

// robots.txt / sitemap.xml
async function checkCrawlFiles(report, base) {
  const robotsRes = await fetch(base + '/robots.txt');
  report.ok(robotsRes.ok, `robots.txt reachable (HTTP ${robotsRes.status})`);
  const robots = robotsRes.ok ? await robotsRes.text() : '';

  report.ok(robots.includes(`Sitemap: ${SITE_URL}/sitemap.xml`),
    'robots.txt declares the sitemap', '사이트맵 줄이 없으면 크롤러가 목록을 못 찾는다');
  report.ok(/User-agent: \*\s*\nAllow: \//.test(robots),
    'robots.txt allows all crawlers by default');
  for (const bot of ['OAI-SearchBot', 'GPTBot', 'ChatGPT-User', 'PerplexityBot', 'ClaudeBot', 'Yeti', 'Googlebot']) {
    report.ok(new RegExp(`User-agent: ${bot}\\s*\\nAllow: /`).test(robots),
      `robots.txt explicitly allows ${bot}`, `${bot} 허용 줄 없음`);
  }
  report.ok(!/Disallow:\s*\/\S/.test(robots),
    'robots.txt blocks no path', '비공개 페이지는 Disallow 가 아니라 noindex 로 막는다 (CLAUDE.md 참고)');
  report.ok(!/secret/i.test(robots),
    'robots.txt does not mention /secret/', 'robots.txt 가 비공개 주소를 광고하면 안 된다');

  const smRes = await fetch(base + '/sitemap.xml');
  report.ok(smRes.ok, `sitemap.xml reachable (HTTP ${smRes.status})`);
  const sitemap = smRes.ok ? await smRes.text() : '';
  const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]);

  for (const page of PAGES) {
    const loc = SITE_URL + canonicalPath(page);
    report.ok(locs.includes(loc), `sitemap lists ${page} as ${canonicalPath(page)}`, `${loc} 누락`);
  }
  // 308 리디렉션되는 .html 주소가 사이트맵에 남아 있으면 서치콘솔이 경고한다
  report.ok(!locs.some((l) => l.endsWith('.html')),
    'sitemap has no .html URLs (all would 308-redirect on Pages)',
    JSON.stringify(locs.filter((l) => l.endsWith('.html'))));
  report.ok(locs.length === PAGES.length,
    `sitemap lists exactly the ${PAGES.length} public pages`, `got ${locs.length}: ${JSON.stringify(locs)}`);
  report.ok(!locs.some((l) => l.includes('/secret/')),
    'sitemap excludes /secret/', '비공개 페이지를 사이트맵에 넣지 말 것');
  report.ok(!locs.some((l) => l.includes('404')),
    'sitemap excludes 404.html', '404 페이지를 사이트맵에 넣지 말 것');
  report.ok(locs.every((l) => l.startsWith(SITE_URL)),
    'every sitemap URL uses the canonical domain', JSON.stringify(locs.filter((l) => !l.startsWith(SITE_URL))));
  report.ok([...sitemap.matchAll(/<lastmod>([^<]+)<\/lastmod>/g)].every((m) => /^\d{4}-\d{2}-\d{2}$/.test(m[1])),
    'every sitemap lastmod is a valid date');
}

// Asset existence
async function checkAsset(report, base, urlPath, name = urlPath) {
  const r = await fetch(base + urlPath);
  report.ok(r.ok, `asset ${name} reachable (HTTP ${r.status})`, urlPath);
}

// 3D 둘러보기 — projects-data 의 tour3d 가 있는 프로젝트만 상세 페이지에 입구가 있고,
// 3D 화면이 부르는 파일(모형·조명·질감·비교 사진)이 하나도 빠지지 않아야 한다.
async function check3dTours(report, base) {
  for (const p of PROJECTS) {
    const page = `/project/${p.slug}.html`;
    const r = await fetch(base + page);
    if (!r.ok) continue; // 사진 대기중 프로젝트는 상세 페이지가 없다
    const html = await r.text();
    const links = [...html.matchAll(/<a href="(\/3d\/[^"]*)"/g)].map((m) => m[1]);
    if (!p.tour3d) {
      report.ok(links.length === 0, `${page} has no 3D link (tour3d 없음)`, JSON.stringify(links));
      continue;
    }
    report.ok(links.length === 2 && links.every((l) => l === p.tour3d),
      `${page} links to ${p.tour3d} from the title and the banner`, JSON.stringify(links));
    report.ok(/실제 치수·마감과 차이가 있을 수 있어요/.test(html),
      `${page} says the 3D view is a reconstruction`, '추정으로 만든 화면이라 안내 문구를 빼면 안 된다');

    const dir = p.tour3d;
    const vr = await fetch(base + dir);
    report.ok(vr.ok, `${dir} reachable (HTTP ${vr.status})`);
    if (!vr.ok) continue;
    const v = await vr.text();
    report.ok(/<meta name="robots" content="[^"]*noindex[^"]*"/.test(v),
      `${dir} declares robots noindex`, '본문 없는 화면이라 색인은 상세 페이지로 모은다');
    report.ok(v.includes(`href="${page}"`), `${dir} links back to ${page}`, '돌아갈 길이 없으면 막다른 페이지가 된다');
    report.ok(!/시제품/.test(v), `${dir} has no 시제품 wording`);
    report.ok(v.includes(`<meta property="og:image" content="${SITE_URL}${dir}cover.jpg">`),
      `${dir} og:image uses the canonical domain`);

    const src = await (await fetch(`${base}${dir}src/viewer.js`)).text();
    const mats = await (await fetch(`${base}${dir}src/materials.json`)).json();
    const photoDir = src.match(/const PH = '([^']+)'/)?.[1];
    const photos = [...src.matchAll(/\{ id: '[^']+',[^\n]*? src: '([^']+)'/g)].map((m) => m[1]);
    report.ok(photos.length > 0 && !!photoDir, `${dir} lists comparison photos (${photos.length})`);
    const rooms = ['bed-a', 'bed-b', 'bed-c'], baths = ['bath-a', 'bath-b'];
    const files = [
      'viewer.js', 'cover.jpg', 'cover-640.webp', 'cover-1200.webp', 'room.glb',
      ...[...rooms, ...baths].map((n) => `${n}.glb`),
      ...['shell', 'items'].flatMap((n) => ['day', 'evening'].flatMap((m) => [4096, 2048].map((z) => `lightmap/${n}_${m}_${z}.webp`))),
      ...rooms.flatMap((n) => ['day', 'evening'].flatMap((m) => [2048, 1024].map((z) => `lightmap/${n}_${m}_${z}.webp`))),
      ...baths.flatMap((n) => [1536, 768].map((z) => `lightmap/${n}_${z}.webp`)),
      ...new Set(Object.values(mats).flatMap((m) => [m.tex, m.nrm]).filter(Boolean).map((n) => `tex/${n}.webp`)),
    ].map((f) => dir + f).concat(photos.flatMap((n) => ['-600', ''].map((z) => `${photoDir}${n}${z}.webp`)));
    // 한 번에 몰아 보내면 python http.server 가 연결을 흘린다 → 하나씩
    const missing = [];
    for (const f of files) if (!(await fetch(base + f, { method: 'HEAD' })).ok) missing.push(f);
    report.ok(missing.length === 0, `${dir} — all ${files.length} files it loads are reachable`, JSON.stringify(missing));
  }
}

// ---- Main ------------------------------------------------------------------
async function main() {
  const report = new Reporter();

  const port = await freePort();
  console.log(`\nStarting static server on http://127.0.0.1:${port} …`);
  const srv = spawn('python3', ['-m', 'http.server', String(port)], {
    cwd: ROOT,
    stdio: ['ignore', 'ignore', 'ignore'],
  });
  const base = `http://127.0.0.1:${port}`;
  try {
    await waitFor(base + '/', 5000);

    // ---- Fetch + parse every page ----
    for (const page of PAGES) {
      report.section(`HTML invariants — ${page}`);
      const url = base + page;
      const r = await fetch(url);
      if (!r.ok) {
        report.fail(`${page} reachable`, `HTTP ${r.status}`);
        continue;
      }
      const html = await r.text();
      checkPageHtml(report, page, html);
      checkSecretEntryLink(report, page, html);
      checkSeo(report, page, html);
      if (page === '/faq.html') checkFaqPage(report, html);
    }

    // ---- robots.txt / sitemap.xml ----
    report.section('크롤러 진입 파일 (robots.txt / sitemap.xml / 404)');
    await checkCrawlFiles(report, base);
    await check404Page(report, base);

    // ---- Secret (link + password only) pages ----
    for (const page of SECRET_PAGES) {
      report.section(`HTML invariants — ${page} (비공개)`);
      const r = await fetch(base + page);
      if (!r.ok) {
        report.fail(`${page} reachable`, `HTTP ${r.status}`);
        continue;
      }
      const html = await r.text();
      checkPageHtml(report, page, html);
      checkSecretEntryLink(report, page, html);
      checkSecretPageHtml(report, page, html);
    }

    // ---- 3D 둘러보기 ----
    report.section('3D 둘러보기');
    await check3dTours(report, base);

    // ---- Required assets ----
    report.section('Required static assets');
    const assets = [
      '/images/logo/logo-dark.png',
      '/images/logo/logo-dark@1x.png',
      '/images/logo/logo-light.png',
      '/images/logo/logo-light@1x.png',
      '/css/style.css',
      '/js/main.js',
      '/images/projects/01-sanun12/living/before-after/01-sanun12-hero-after.webp',
      '/images/projects/02-seongbok/living/before-after/02-seongbok-hero-after.webp',
      '/images/projects/06-pangyo/living/before-after/06-pangyo-hero-after.webp',
      '/images/portfolio-hero.webp',
      '/images/favicon.png',
      '/images/favicon-180.png',
      '/images/favicon-192.png',
      '/images/favicon-512.png',
      '/images/site.webmanifest',
      '/js/secret-gate.js',
      '/robots.txt',
      '/sitemap.xml',
      '/images/og-image.jpg',
    ];
    for (const a of assets) await checkAsset(report, base, a);

    // ---- site.webmanifest sanity ----
    report.section('site.webmanifest validity');
    const mfRes = await fetch(base + '/images/site.webmanifest');
    let manifest;
    try {
      manifest = await mfRes.json();
      report.pass('site.webmanifest parses as JSON');
    } catch (e) {
      report.fail('site.webmanifest parses as JSON', String(e));
    }
    if (manifest) {
      report.ok(manifest.name === 'Enliven Space', 'manifest.name = "Enliven Space"', `got: ${manifest.name}`);
      const sizes = (manifest.icons || []).map((i) => i.sizes);
      report.ok(sizes.includes('192x192') && sizes.includes('512x512'),
        'manifest declares 192x192 and 512x512 PNG icons', `got: ${JSON.stringify(sizes)}`);
    }

    // ---- JS sanity: must check href not data-url for consult buttons ----
    // ---- CSS sanity: 좌측 상담신청 위젯은 모바일에서 숨김 ----
    report.section('CSS sanity');
    const css = await (await fetch(base + '/css/style.css')).text();
    report.ok(
      /@media \(max-width: 1023px\) \{\s*\.side-consult \{ display: none; \}/.test(css),
      'css/style.css hides .side-consult below 1024px (모바일·태블릿)',
      '좌측 세로 탭이 사진을 덮지 않도록 데스크톱에서만 노출한다',
    );
    report.ok(
      /\.site-nav a\.nav-consult \{[^}]*background: var\(--color-kakao-bg\);[^}]*color: var\(--color-accent\);/.test(css),
      'css/style.css styles .nav-consult as 검정 배경 + 베이지 글씨',
      '네비 상담신청 CTA 는 --color-kakao-bg 배경 + --color-accent 글씨',
    );

    report.section('JS handler sanity');
    const mainJs = await (await fetch(base + '/js/main.js')).text();
    report.ok(
      mainJs.includes('isPlaceholderHref') || /getAttribute\(['"]href['"]\)/.test(mainJs),
      'js/main.js consult/kakao handler gates on href (not data-url)',
      'should fall back to alert only when href is "#"',
    );
    report.ok(
      mainJs.includes("getElementById('portfolio-strip-track')") ||
        mainJs.includes('portfolio-strip-track'),
      'js/main.js has portfolio-strip prev/next arrow logic',
    );

    const gateJs = await (await fetch(base + '/js/secret-gate.js')).text();
    report.ok(
      /SHA-256/.test(gateJs) && /data-secret-hash/.test(gateJs),
      'js/secret-gate.js compares a SHA-256 hash from data-secret-hash',
      '비밀번호를 평문 비교하지 말 것',
    );
    report.ok(
      /secret-content/.test(gateJs) && /hidden = false/.test(gateJs),
      'js/secret-gate.js reveals #secret-content on success',
    );
  } finally {
    srv.kill();
  }

  const ok = report.summary();
  process.exit(ok ? 0 : 1);
}

main().catch((e) => {
  console.error('\nTest harness crashed:', e);
  process.exit(2);
});
