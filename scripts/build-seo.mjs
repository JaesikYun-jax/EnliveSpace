// ============================================================
// robots.txt / sitemap.xml 생성 + 정적 페이지 <head> SEO 블록 주입
// ------------------------------------------------------------
//   npm run seo
//
// 값의 단일 출처는 scripts/seo.mjs. 이 스크립트는 그 값을 HTML/텍스트로 찍어낼 뿐이다.
// 포트폴리오(/project/*)의 <head> 는 build-pages.mjs 가 같은 모듈을 써서 생성한다.
// 비공개(/secret/*) 페이지는 noindex 이므로 건드리지 않는다.
// ============================================================
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { PROJECTS } from './projects-data.mjs';
import {
  SITE_URL, PAGE_SEO, SEO_START, SEO_END, FAQ,
  seoBlock, organizationJsonLd, faqJsonLd, canonicalPath,
} from './seo.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

// 정적 페이지 → 파일 경로 / 빵부스러기 / 추가 JSON-LD
const STATIC_PAGES = [
  { url: '/',             file: 'index.html',    breadcrumb: null,                                           jsonld: [organizationJsonLd()] },
  { url: '/about.html',   file: 'about.html',    breadcrumb: [{ name: '홈', path: '/' }, { name: '회사 소개', path: '/about.html' }] },
  { url: '/story.html',   file: 'story.html',    breadcrumb: [{ name: '홈', path: '/' }, { name: '공간이야기', path: '/story.html' }] },
  { url: '/process.html', file: 'process.html',  breadcrumb: [{ name: '홈', path: '/' }, { name: '진행방식', path: '/process.html' }] },
  { url: '/faq.html',     file: 'faq.html',      breadcrumb: [{ name: '홈', path: '/' }, { name: '자주 묻는 질문', path: '/faq.html' }], jsonld: [faqJsonLd()] },
  { url: '/reviews.html', file: 'reviews.html',  breadcrumb: [{ name: '홈', path: '/' }, { name: '후기', path: '/reviews.html' }] },
];

// ---- <head> SEO 블록 주입 ----------------------------------------------------

// 블록이 대체하는(=기존에 흩어져 있던) 태그들. 재실행해도 중복되지 않도록 먼저 걷어낸다.
const LEGACY_TAGS = [
  /^[ \t]*<title>[\s\S]*?<\/title>[ \t]*\n/m,
  /^[ \t]*<meta\s+name="description"[^>]*>[ \t]*\n/gm,
  /^[ \t]*<meta\s+name="robots"[^>]*>[ \t]*\n/gm,
  /^[ \t]*<meta\s+name="format-detection"[^>]*>[ \t]*\n/gm,
  /^[ \t]*<link\s+rel="canonical"[^>]*>[ \t]*\n/gm,
  /^[ \t]*<meta\s+property="og:[^"]*"[^>]*>[ \t]*\n/gm,
  /^[ \t]*<meta\s+name="twitter:[^"]*"[^>]*>[ \t]*\n/gm,
  /^[ \t]*<!--\s*OG Tags\s*-->[ \t]*\n/gm,
];

function injectSeo(html, block) {
  // 1) 이전 실행이 남긴 블록 제거
  const marked = new RegExp(
    `[ \\t]*${SEO_START.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}[\\s\\S]*?${SEO_END.trim().replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}[ \\t]*\\n`,
  );
  let out = html.replace(marked, '');

  // 2) <head> 안의 레거시 SEO 태그 제거 (body 는 건드리지 않음)
  const headMatch = out.match(/<head>[\s\S]*?<\/head>/);
  if (!headMatch) throw new Error('<head> 를 찾지 못했습니다');
  let head = headMatch[0];
  for (const re of LEGACY_TAGS) head = head.replace(re, '');
  head = head.replace(/\n{3,}/g, '\n\n');

  // 3) viewport 바로 다음에 새 블록 삽입
  const anchor = head.match(/^[ \t]*<meta\s+name="viewport"[^>]*>[ \t]*\n/m);
  if (!anchor) throw new Error('<meta name="viewport"> 를 찾지 못했습니다');
  head = head.replace(anchor[0], `${anchor[0]}\n${SEO_START}\n${block}\n${SEO_END}\n`);

  return out.replace(headMatch[0], head);
}


// ---- /faq.html 본문 (FAQ 배열 → <details> 아코디언) --------------------------
// FAQPage JSON-LD 와 같은 원문(scripts/seo.mjs 의 FAQ)에서 생성하므로
// 화면에 보이는 텍스트와 구조화 데이터가 어긋날 수 없다.
// (접혀 있어도 답변이 DOM 에 그대로 있으므로 크롤러는 전부 읽는다.)

const PLUS_ICON = '<svg class="faq-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
  + 'stroke-width="1.5" stroke-linecap="round" aria-hidden="true">'
  + '<line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" /></svg>';

function renderFaqBody(html) {
  const items = FAQ.map((f, i) => [
    `          <details class="faq-item"${i === 0 ? ' open' : ''}>`,
    `            <summary>`,
    `              <span>${f.q}</span>`,
    `              ${PLUS_ICON}`,
    `            </summary>`,
    `            <div class="faq-answer">${f.a}</div>`,
    `          </details>`,
  ].join('\n')).join('\n');

  const re = /([ \t]*<!-- FAQ:START -->\n)[\s\S]*?([ \t]*<!-- FAQ:END -->)/;
  if (!re.test(html)) throw new Error('faq.html 에서 <!-- FAQ:START --> 마커를 찾지 못했습니다');
  return html.replace(re, (_m, start, end) => `${start}${items}\n${end}`);
}

// ---- sitemap.xml -------------------------------------------------------------

function lastmod(file) {
  try {
    const iso = execFileSync('git', ['log', '-1', '--format=%cI', '--', file], { cwd: ROOT })
      .toString().trim();
    if (iso) return iso.slice(0, 10);
  } catch { /* git 이 없거나 커밋 전 파일 */ }
  return new Date().toISOString().slice(0, 10);
}

function buildSitemap() {
  const entries = STATIC_PAGES.map((p) => ({ url: p.url, file: p.file }));
  entries.push({ url: '/project/', file: 'project/index.html' });

  // 사진(manifest)이 없어 아직 생성되지 않은 프로젝트는 제외
  for (const p of PROJECTS) {
    const file = `project/${p.slug}.html`;
    if (fs.existsSync(path.join(ROOT, file))) entries.push({ url: `/project/${p.slug}.html`, file });
  }

  // 사이트맵에는 308 리디렉션되지 않는 최종 주소(확장자 없음)만 넣는다
  const body = entries.map((e) =>
    `  <url>\n    <loc>${SITE_URL}${canonicalPath(e.url)}</loc>\n    <lastmod>${lastmod(e.file)}</lastmod>\n  </url>`,
  ).join('\n');

  return `<?xml version="1.0" encoding="UTF-8"?>
<!-- 자동 생성 — scripts/build-seo.mjs (npm run seo). 직접 수정하지 마세요. -->
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${body}
</urlset>
`;
}

// ---- robots.txt --------------------------------------------------------------

// AI 검색/답변 엔진 크롤러를 명시적으로 허용한다.
// (User-agent: * Allow: / 로도 충분하지만, 명시해 두면 "차단된 것 아니냐"는
//  오해를 없애고 크롤러별 정책 변경 시 한 줄만 고치면 된다.)
const AI_BOTS = [
  ['OAI-SearchBot', 'ChatGPT 검색 색인'],
  ['ChatGPT-User', 'ChatGPT 사용자가 링크를 열 때'],
  ['GPTBot', 'OpenAI 크롤러'],
  ['PerplexityBot', 'Perplexity 색인'],
  ['Perplexity-User', 'Perplexity 사용자 요청'],
  ['ClaudeBot', 'Anthropic 크롤러'],
  ['Claude-User', 'Claude 사용자 요청'],
  ['Claude-SearchBot', 'Claude 검색 색인'],
  ['Google-Extended', 'Gemini / AI 개요'],
  ['Applebot', 'Siri / Spotlight'],
  ['Applebot-Extended', 'Apple Intelligence'],
  ['Bingbot', 'Bing / Copilot'],
  ['Yeti', '네이버 검색'],
  ['Daum', '다음 검색'],
  ['Googlebot', '구글 검색'],
];

function buildRobots() {
  return `# 인라이븐스페이스 — https://enlivenspace.com
# 자동 생성: scripts/build-seo.mjs (npm run seo). 직접 수정하지 마세요.
#
# 색인을 막아야 하는 페이지는 여기서 Disallow 하지 않는다.
# Disallow 를 쓰면 크롤러가 페이지를 읽지 못해 <meta name="robots" content="noindex">
# 를 보지 못하고, robots.txt 자체가 그 주소를 광고하는 꼴이 된다.
# 색인 차단은 해당 페이지의 noindex 메타 태그가 담당한다.

User-agent: *
Allow: /

${AI_BOTS.map(([ua, note]) => `# ${note}\nUser-agent: ${ua}\nAllow: /`).join('\n\n')}

Sitemap: ${SITE_URL}/sitemap.xml
`;
}

// ---- main --------------------------------------------------------------------

function main() {
  for (const page of STATIC_PAGES) {
    const file = path.join(ROOT, page.file);
    if (!fs.existsSync(file)) {
      console.log(`  ⏳ ${page.file} 없음 — 건너뜀`);
      continue;
    }
    const meta = PAGE_SEO[page.url];
    if (!meta) throw new Error(`PAGE_SEO 에 ${page.url} 항목이 없습니다`);
    const block = seoBlock({
      path: page.url,
      title: meta.title,
      description: meta.description,
      breadcrumb: page.breadcrumb,
      jsonld: page.jsonld || [],
      verification: page.url === '/',
    });
    const before = fs.readFileSync(file, 'utf8');
    let after = injectSeo(before, block);
    if (page.url === '/faq.html') after = renderFaqBody(after);
    if (before !== after) {
      fs.writeFileSync(file, after);
      console.log(`  ✓ ${page.file} — SEO 블록 갱신`);
    } else {
      console.log(`  · ${page.file} — 변경 없음`);
    }
  }

  fs.writeFileSync(path.join(ROOT, 'sitemap.xml'), buildSitemap());
  console.log('  ✓ sitemap.xml');
  fs.writeFileSync(path.join(ROOT, 'robots.txt'), buildRobots());
  console.log('  ✓ robots.txt');
}

main();
