// ============================================================
// SEO 단일 출처 (single source of truth)
// ------------------------------------------------------------
// 대표 도메인, 업체 정보(NAP), 페이지별 title/description,
// FAQ 원문, JSON-LD 구조화 데이터를 전부 여기서 관리한다.
//
//   - scripts/build-seo.mjs   : 정적 페이지 <head> SEO 블록 + robots.txt + sitemap.xml
//   - scripts/build-pages.mjs : 포트폴리오 목록/상세 페이지 <head> SEO 블록
//   - scripts/test-site.mjs   : 아래 값들이 실제 HTML 에 반영됐는지 검증
//
// 도메인을 바꾸려면 SITE_URL 한 줄만 고치고 `npm run seo && npm run build`.
// ============================================================

// 대표 도메인 — enlivespace.com 은 이 주소로 301 리디렉션(Cloudflare 대시보드에서 설정)
export const SITE_URL = 'https://enlivenspace.com';

// 검색엔진 소유권 확인 코드 — 콘솔에서 발급받은 HTML 태그의 content 값만 넣으면
// 홈페이지(/) <head> 에 자동으로 들어간다. 비워 두면 태그 자체가 생성되지 않는다.
//   google : Google Search Console → 속성 추가 → HTML 태그 방식
//   naver  : 네이버 서치어드바이저 → 사이트 등록 → HTML 태그 방식
export const SITE_VERIFICATION = {
  google: '',
  naver: '',
};

// Cloudflare Pages 는 `/about.html` 요청을 `/about` 로 308 리디렉션한다(확장자 제거).
// 즉 실제로 200 을 내는 주소는 확장자가 없는 쪽이다. canonical·og:url·사이트맵이
// `.html` 을 가리키면 "리디렉션되는 주소를 대표 주소라고 선언"하는 꼴이 되어
// 서치콘솔이 '리디렉션이 포함된 페이지' 로 잡는다.
//
// 반면 저장소의 파일명과 사이트 내부 링크는 `.html` 그대로 둔다 — 로컬 미리보기
// (`python3 -m http.server`)는 확장자 없는 주소를 서빙하지 못하기 때문. 내부 링크는
// 308 을 한 번 타지만 사용자·크롤러 모두 정상 동작한다.
export function canonicalPath(filePath) {
  if (filePath === '/index.html') return '/';
  return filePath.replace(/\.html$/, '');
}

export const OG_IMAGE = `${SITE_URL}/images/og-image.jpg`;
export const LOGO_URL = `${SITE_URL}/images/logo/logo-dark.png`;

// ---- 업체 정보 (푸터에 노출되는 값과 반드시 일치해야 함) -------------------
export const BUSINESS = {
  name: '인라이븐스페이스',
  alternateName: ['Enliven Space', '인라이븐 스페이스', 'ENLIVEN SPACE'],
  legalName: '인라이븐 스페이스',
  taxID: '524-05-03153',          // 사업자 등록번호
  founder: '김효진',               // 대표 디자이너
  telephone: '+82-50-6662-8126',
  telephoneDisplay: '050-6662-8126',
  email: 'enlivenspace@naver.com',
  streetAddress: '신봉3로 6 동도센트리움 1층 상가 101동 102호',
  addressLocality: '용인시 수지구',
  addressRegion: '경기도',
  addressCountry: 'KR',
  openingHours: { days: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], opens: '10:00', closes: '17:00' },
  priceRange: '₩₩₩',
  sameAs: [
    'https://www.instagram.com/enlivenspace_/',
    'https://blog.naver.com/enlivenspace',
    'http://pf.kakao.com/_eSTPG/chat',
  ],
  // 실제 시공 이력이 있는 지역 (포트폴리오 기준)
  areaServed: ['성남시', '용인시', '서울특별시', '하남시', '수원시', '대전광역시'],
  description:
    '인라이븐스페이스는 경기도 용인시 수지구에 위치한 인테리어 디자인 회사입니다. '
    + '대표 디자이너가 상담부터 설계, 시공 감리, 홈스타일링까지 1:1로 전담해 '
    + '아파트·주택·상업공간 리모델링을 진행합니다.',
  services: [
    { name: 'Full Home Project — 토탈 리모델링 & 스타일링', description: '철거부터 구조 변경, 홈스타일링까지 공간의 시작부터 완성까지 함께하는 맞춤 인테리어 서비스' },
    { name: 'Remodeling Project — 리모델링 공사', description: '스타일링 없이 철거부터 구조 변경까지 시공 중심으로 진행되는 인테리어 서비스' },
    { name: 'Homestyling Project — 홈스타일링', description: '큰 공사 없이 도배·필름·조명 등의 톤 보정과 스타일링으로 공간의 인상을 바꾸는 서비스' },
  ],
};

// ---- 페이지별 title / description ------------------------------------------
// 포트폴리오 상세(/project/N.html)는 build-pages.mjs 가 프로젝트 데이터로 생성.
export const PAGE_SEO = {
  '/': {
    title: '인라이븐스페이스 | 용인·수지 판교 아파트 인테리어 리모델링',
    description:
      '경기 용인 수지의 인테리어 디자인 회사 인라이븐스페이스. 대표 디자이너가 상담·설계·시공·홈스타일링까지 1:1로 전담합니다. 판교·분당·용인·서울 아파트 리모델링 시공 사례와 무료 상담 안내.',
  },
  '/about.html': {
    title: '회사 소개 | 인라이븐스페이스',
    description:
      '공간 너머의 삶을 생각하는 인라이븐스페이스의 미션과 비전, 그리고 일하는 네 가지 원칙(Lifestyle First · Meaningful Change · Depth over Scale · True Partnership)을 소개합니다.',
  },
  '/story.html': {
    title: '공간이야기 | 대표 디자이너 김효진 | 인라이븐스페이스',
    description:
      '“공간을 넘어, 삶의 방식을 설계합니다” — 인라이븐스페이스 대표 디자이너 김효진이 전하는 공간과 삶에 대한 이야기. 규모보다 깊이로 선택받는 공간 파트너가 되기까지의 생각을 담았습니다.',
  },
  '/process.html': {
    title: '진행방식 | 인테리어 7단계 프로세스 | 인라이븐스페이스',
    description:
      '상담문의부터 초도상담·실측·디자인 미팅·공사·마감, 그리고 1년 사후관리까지. 대표 디자이너가 1:1로 전담하는 인라이븐스페이스의 7단계 인테리어 진행 절차를 안내합니다.',
  },
  '/faq.html': {
    title: '자주 묻는 질문 | 인테리어 비용·기간·시공 지역 | 인라이븐스페이스',
    description:
      '인테리어 상담 신청 방법, 시공 가능 지역, 공사 기간과 비용, 하자보수(A/S) 기간, 홈스타일링 단독 의뢰 가능 여부까지. 인라이븐스페이스에 자주 묻는 질문을 한곳에 모았습니다.',
  },
  '/reviews.html': {
    title: '고객 후기 | 인라이븐스페이스 인테리어 시공 후기',
    description:
      '판교·분당, 용인 수지, 서울, 하남에서 인라이븐스페이스와 함께한 고객들이 직접 남긴 인테리어 시공 후기를 모았습니다.',
  },
  '/project/': {
    title: '포트폴리오 | 아파트·상업공간 인테리어 시공 사례 | 인라이븐스페이스',
    description:
      '판교원9단지 한림풀에버, 성복역 롯데캐슬 골드타운, 산운12단지 판교센트럴포레, 신당동 남산타운, 이태원 단독주택 등 인라이븐스페이스가 완성한 아파트·주택·상업공간 인테리어 시공 사례.',
  },
};

// ---- FAQ 원문 ---------------------------------------------------------------
// /faq.html 본문과 FAQPage JSON-LD 가 모두 이 배열에서 생성된다.
// `confirm: true` = 사이트 기존 콘텐츠에서 추론한 답변 → 대표님 확인 필요.
export const FAQ = [
  {
    q: '상담은 어떻게 신청하나요? 비용이 드나요?',
    a: '홈페이지의 ‘상담 신청’ 버튼(온라인 상담 폼)이나 카카오톡 채널, 전화(050-6662-8126)로 문의하시면 됩니다. 상담이 접수되면 대표 디자이너가 직접 연락드리며, 초도 상담은 무료입니다. 전화 상담은 평일 10:00~17:00(공휴일 제외)에 가능합니다.',
  },
  {
    q: '어느 지역까지 시공하나요?',
    a: '경기도 용인시 수지구에 사무실을 두고 있으며, 성남 분당·판교, 용인 수지, 서울, 하남 등 수도권 전역에서 시공해 왔습니다. 대전 등 수도권 밖 프로젝트를 진행한 사례도 있으니 지역은 상담 시 편하게 문의해 주세요.',
    confirm: true,
  },
  {
    q: '인테리어 진행 절차는 어떻게 되나요?',
    a: '상담문의 → 초도상담 → 실측 → 디자인 미팅 및 계약 → 공사 → 촬영 및 마감 → 사후 관리의 7단계로 진행됩니다. 디자인 미팅은 1차 공간 레이아웃과 디자인 방향, 2차 마감재와 디테일, 3차 가구·조명을 포함한 3D 디자인 확인으로 나뉩니다.',
  },
  {
    q: '공사 기간은 얼마나 걸리나요?',
    a: '공사 범위와 평형에 따라 다르지만 24~35평 아파트 기준으로 보통 4~5주가 걸립니다. 실제 시공 사례로는 24평 4주, 29평 5주, 35평 4주가 소요됐습니다. 정확한 일정은 현장 실측 후 확정해 안내드립니다.',
    confirm: true,
  },
  {
    q: '인테리어 비용은 어느 정도인가요?',
    a: '공사 범위(전체 리모델링 · 리모델링 공사 · 홈스타일링), 평형, 마감재 선택에 따라 달라집니다. 홈페이지 포트폴리오에 공개된 사례 기준으로는 평당 150만원~300만원 선이며, 정확한 금액은 초도 상담과 실측을 거쳐 견적서로 안내드립니다.',
    confirm: true,
  },
  {
    q: '어떤 서비스가 있나요?',
    a: '세 가지입니다. Full Home Project(토탈 리모델링 & 스타일링)는 철거와 구조 변경부터 홈스타일링까지 전 과정을 맡습니다. Remodeling Project(리모델링 공사)는 스타일링 없이 시공 중심으로 진행합니다. Homestyling Project(홈스타일링)는 큰 공사 없이 도배·필름·조명 등 톤 보정과 스타일링으로 공간의 인상을 바꿉니다.',
  },
  {
    q: '홈스타일링만 따로 의뢰할 수 있나요?',
    a: '가능합니다. Homestyling Project는 철거나 구조 변경 없이 도배·필름·조명 같은 마감 톤 보정과 가구·조명·소품 스타일링만으로 공간을 새롭게 바꾸는 서비스입니다.',
  },
  {
    q: '하자보수(A/S)는 얼마 동안 되나요?',
    a: '공사 완료 이후 1년간 보수 및 관리를 제공합니다. 다만 고객 부주의로 인한 A/S는 별도 비용이 발생할 수 있습니다.',
  },
  {
    q: '아파트 외에 상가나 상업공간도 시공하나요?',
    a: '네. 하남 감일동의 애견호텔 ‘경태의 서재’(14평), 이태원 단독주택 에어비앤비(34평)처럼 상업공간과 단독주택 프로젝트도 진행합니다.',
  },
  {
    q: '담당자가 중간에 바뀌나요? 누가 진행하나요?',
    a: '대표 디자이너 1:1 전담 시스템입니다. 상담부터 설계, 공사 감리, 마감까지 전 과정을 대표 디자이너가 직접 맡아 연결해 진행합니다.',
  },
  {
    q: '공사 중 진행 상황은 어떻게 공유되나요?',
    a: '문서 공유, 공사 현황, 일정과 피드백까지 메신저를 통해 실시간으로 소통합니다. 마감 체크와 사후 관리도 같은 방식으로 이어집니다.',
  },
  {
    q: '시공 전에 3D 디자인(시안)을 미리 볼 수 있나요?',
    a: '네. 디자인 미팅 3차에서 가구와 조명까지 포함한 3D 디자인을 확인하신 뒤 공사가 진행됩니다.',
  },
];

// ---- JSON-LD ----------------------------------------------------------------

function jsonLd(obj) {
  return `  <script type="application/ld+json">\n${JSON.stringify(obj, null, 2)
    .split('\n').map((l) => '  ' + l).join('\n')}\n  </script>`;
}

/** 홈페이지에만 넣는 업체 본체 정보 (LocalBusiness + WebSite) */
export function organizationJsonLd() {
  const b = BUSINESS;
  return jsonLd({
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': ['HomeAndConstructionBusiness', 'ProfessionalService'],
        '@id': `${SITE_URL}/#business`,
        name: b.name,
        alternateName: b.alternateName,
        legalName: b.legalName,
        description: b.description,
        url: SITE_URL,
        logo: { '@type': 'ImageObject', url: LOGO_URL },
        image: OG_IMAGE,
        telephone: b.telephone,
        email: b.email,
        taxID: b.taxID,
        priceRange: b.priceRange,
        currenciesAccepted: 'KRW',
        address: {
          '@type': 'PostalAddress',
          streetAddress: b.streetAddress,
          addressLocality: b.addressLocality,
          addressRegion: b.addressRegion,
          addressCountry: b.addressCountry,
        },
        openingHoursSpecification: [{
          '@type': 'OpeningHoursSpecification',
          dayOfWeek: b.openingHours.days.map((d) => `https://schema.org/${d}`),
          opens: b.openingHours.opens,
          closes: b.openingHours.closes,
        }],
        founder: { '@type': 'Person', name: b.founder, jobTitle: '대표 디자이너' },
        areaServed: b.areaServed.map((a) => ({ '@type': 'City', name: a })),
        knowsLanguage: ['ko'],
        sameAs: b.sameAs,
        hasOfferCatalog: {
          '@type': 'OfferCatalog',
          name: '인테리어 서비스',
          itemListElement: b.services.map((s) => ({
            '@type': 'Offer',
            itemOffered: { '@type': 'Service', name: s.name, description: s.description },
          })),
        },
      },
      {
        '@type': 'WebSite',
        '@id': `${SITE_URL}/#website`,
        url: SITE_URL,
        name: b.name,
        inLanguage: 'ko-KR',
        publisher: { '@id': `${SITE_URL}/#business` },
      },
    ],
  });
}

/** 모든 페이지 공통 — 상위 경로를 알려주는 빵부스러기 */
export function breadcrumbJsonLd(trail) {
  if (!trail || trail.length === 0) return '';
  return jsonLd({
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: trail.map((t, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      name: t.name,
      item: SITE_URL + canonicalPath(t.path),
    })),
  });
}

export function faqJsonLd() {
  return jsonLd({
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    '@id': `${SITE_URL}/faq#faq`,
    mainEntity: FAQ.map((f) => ({
      '@type': 'Question',
      name: f.q,
      acceptedAnswer: { '@type': 'Answer', text: f.a },
    })),
  });
}

// ---- <head> SEO 블록 생성 ----------------------------------------------------

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
  .replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/**
 * 페이지 <head> 안에 들어갈 SEO 블록 전체를 만든다.
 * build-seo.mjs(정적 페이지)와 build-pages.mjs(포트폴리오)가 공유한다.
 */
export function seoBlock({ path, title, description, image = OG_IMAGE, imageAlt, ogType = 'website', jsonld = [], breadcrumb, verification = false }) {
  const canonical = SITE_URL + canonicalPath(path);
  const parts = [
    `  <title>${esc(title)}</title>`,
    `  <meta name="description" content="${esc(description)}" />`,
    `  <link rel="canonical" href="${canonical}" />`,
    `  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1" />`,
    `  <meta name="format-detection" content="telephone=no, date=no, address=no, email=no, url=no" />`,
    ``,
    `  <meta property="og:type" content="${ogType}" />`,
    `  <meta property="og:title" content="${esc(title)}" />`,
    `  <meta property="og:description" content="${esc(description)}" />`,
    `  <meta property="og:url" content="${canonical}" />`,
    `  <meta property="og:site_name" content="인라이븐스페이스" />`,
    `  <meta property="og:locale" content="ko_KR" />`,
    `  <meta property="og:image" content="${image}" />`,
  ];
  // 치수는 기본 OG 이미지(1200×630)일 때만 명시한다.
  // 프로젝트 사진은 비율이 제각각이라 잘못된 치수를 적으면 미리보기가 깨진다.
  if (image === OG_IMAGE) {
    parts.push(
      `  <meta property="og:image:width" content="1200" />`,
      `  <meta property="og:image:height" content="630" />`,
    );
  }
  parts.push(
    `  <meta property="og:image:alt" content="${esc(imageAlt || BUSINESS.name)}" />`,
    `  <meta name="twitter:card" content="summary_large_image" />`,
    `  <meta name="twitter:title" content="${esc(title)}" />`,
    `  <meta name="twitter:description" content="${esc(description)}" />`,
    `  <meta name="twitter:image" content="${image}" />`,
  );
  if (verification) {
    const tags = [
      SITE_VERIFICATION.google && `  <meta name="google-site-verification" content="${esc(SITE_VERIFICATION.google)}" />`,
      SITE_VERIFICATION.naver && `  <meta name="naver-site-verification" content="${esc(SITE_VERIFICATION.naver)}" />`,
    ].filter(Boolean);
    if (tags.length) parts.push('', ...tags);
  }

  const ld = [breadcrumbJsonLd(breadcrumb), ...jsonld].filter(Boolean);
  if (ld.length) parts.push('', ...ld);
  return parts.join('\n');
}

export const SEO_START = '  <!-- SEO:START (scripts/seo.mjs 가 단일 출처 — 직접 고치지 말고 `npm run seo` / `npm run build`) -->';
export const SEO_END = '  <!-- SEO:END -->';
