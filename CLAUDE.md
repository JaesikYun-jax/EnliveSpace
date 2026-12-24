# Enliven Space — 운영 메모

인라이븐스페이스 홈페이지(https://enlivespace.pages.dev) 정적 사이트. Cloudflare Pages에서 `main` 브랜치를 자동 배포.

## 머지 전 체크리스트 (절대 건너뛰지 말 것)

PR을 머지하기 전에 **반드시** 다음을 수행한다:

```bash
npm run test
```

내부적으로 `node scripts/test-site.mjs` 가 실행되며:
1. 임시 정적 서버를 띄우고 (`python3 -m http.server`, 임의 포트)
2. 모든 페이지(`/`, `/about.html`, `/story.html`, `/process.html`, `/faq.html`, `/reviews.html`, `/project/`, `/project/{1..7}.html`)를 fetch
3. 페이지별 HTML invariant 검사 + SEO/구조화 데이터 검사 + robots.txt·sitemap.xml 검사 + 필수 자산 도달 가능성 + JS 핸들러 sanity 점검
4. 단 한 건이라도 실패하면 exit 1

머지 직전 마지막으로 한 번 더 실행해 **800+ 검사 모두 pass**를 확인한 뒤에만 `gh pr merge` 호출.

## 페이지 invariant (테스트가 강제하는 규칙)

페이지를 수정할 때 다음 규칙을 깨면 테스트가 잡아낸다:

- `tailwind.config = {...}` 만 사용 (`tailwindcss.config`는 Tailwind CDN의 전역이 아니라 무시됨 — 모든 커스텀 색상 유틸이 죽어버림)
- 헤더는 `<a class="site-logo">` 안에 `<img src="/images/logo/logo-dark...">` 사용 (텍스트 `<span>Enliven Space</span>` 금지)
- 푸터는 `<a class="footer-logo">` 안에 `<img src="/images/logo/logo-light...">` 사용
- 푸터 SNS는 정확히 3개 — `카카오톡 채널`, `Instagram`, `네이버 블로그` (YouTube 금지)
- 네이버 블로그 SVG는 `<text>Blog</text>` 요소 포함 (mask 컷아웃으로 'Blog' 글자 표시)
- 상담 신청 버튼(`data-action="consult"`)은 항상 `https://tally.so/r/J9eROr` 로 연결. `href="#"` 금지
- 메인을 제외한 페이지의 hero text 오버레이(`<div class="absolute inset-0 ... flex items-end">`)에는 반드시 `z-10` 포함 — 안 그러면 그라디언트가 텍스트를 덮어 흐려짐
- hero 영역에 `text-white/80`, `text-white/90` 같은 반투명 흰색 금지 (실 사진 위 가독성 떨어짐)
- 상담 신청 진입점은 **헤더 CTA + 플로팅 2개 + 본문 CTA** — 전부 Tally URL 로 직접 링크
  - 헤더 네비 우측 끝 `.site-nav a.nav-consult` (검정 배경 + 베이지 글씨, 알약형). `.site-nav` 자체가 1024px 미만에서 숨겨지므로 PC 전용이며, **네비의 마지막 항목**이어야 한다(테스트가 강제)
  - 우하단 원형 `.fab > .fab-item--consult` (베이지 배경 + 검정 글씨). **카카오 토글은 2026-12 제거** — `fab-main`/`fab-face`/`fab-item--kakao` 가 되살아나면 테스트가 실패한다. 카카오톡 채널은 푸터 SNS 아이콘에만 남는다
  - 좌측 세로 탭 `.side-consult > .side-consult-label` (검정 `#171717` 배경 + 베이지 `#F2D679` 글씨, `writing-mode: vertical-rl`). 전 페이지에 정확히 하나. **1024px 미만에서는 `display: none`** — 모바일·태블릿에서 사진 위를 덮기 때문이며 기준은 햄버거 메뉴 분기와 동일(테스트가 CSS 를 직접 검사)
- `js/main.js` 의 consult/kakao 클릭 핸들러는 **`href` 기준으로 placeholder 판정** (`data-url`이 아님 — 그 속성은 더 이상 사용 안 함)
- 프로젝트 상세 갤러리(`project/N.html`)는 **퍼즐형 masonry** — `<div id="gallery" class="masonry">` 안의 카드를 JS(`layoutMasonry`)가 "가장 짧은 열"에 절대좌표로 채워 내부 빈칸을 없앤다. 각 카드는 높이 계산용 `data-ar`(가로/세로비)를 갖고, hero(before/after)는 `data-span="2"`로 2칸 폭. **예전 고정 `grid-cols-3` + `row-span-2`로 되돌리지 말 것** — 카드 수가 안 맞으면 우하단에 빈칸이 생긴다. (`build-pages.mjs` 에서 생성, 테스트가 강제)
- **비포/애프터(ba-card) 카드 비율은 after hero 원본 방향에 맞춘다** — `build-pages.mjs` 의 `renderGalleryCards` 가 manifest 의 `afterMain.vertical` 로 판정: **after 원본이 세로면 `aspect-[3/4]` + `data-ar="0.75"`**(사이트의 일반 세로 카드 규칙과 동일), 가로면 기존 와이드 배너 `aspect-[4/3] sm:aspect-[3/2]` + `data-ar="1.3333" data-ar-sm="1.5"`. 세로 사진을 가로로 강제 크롭하지 않기 위함이며, **before/after 의 실제 비율이 서로 달라도 한 카드 박스에 `object-cover` 로 담는다**(예: 신당동 거실 before 0.75 / after 0.667 → 박스는 0.75, after 위아래만 살짝 크롭). 새 세로 hero가 추가되면 `npm run build` 만으로 자동 적용됨(별도 분기 불필요).
- 포트폴리오 목록(`/project/`) 카드의 `data-type` 은 **공백 구분 다중 타입** — 한 프로젝트가 여러 필터에 걸릴 수 있다(예: 이태원 단독주택 에어비앤비 → `data-type="house commercial"`). `scripts/projects-data.mjs` 의 `extraTypes: ['commercial']` 로 지정하고 `build-pages.mjs` 의 `cardTypes()` 가 조립하며, 목록 필터 JS는 `===` 가 아니라 `.split(' ')` 토큰 매칭을 쓴다. (`type` 자체는 상세 페이지 라벨/`_assets.json` 용 단일 값으로 유지)
- 모든 페이지 `<head>` 의 `<!-- SEO:START --> … <!-- SEO:END -->` 블록은 **생성물** — 직접 고치면 다음 빌드에 날아간다. title/description/canonical/OG/JSON-LD 를 바꾸려면 `scripts/seo.mjs` 를 고치고 `npm run seo`(정적 페이지) 또는 `npm run build`(포트폴리오) 실행
- 모든 공개 페이지에 `<link rel="canonical">` 이 **정확히 하나**, 값은 `https://enlivenspace.com` + 경로. `og:url` 도 같은 값
- **공간이야기는 `/about.html` 에 통합됨 (2026-12)** — `story.html` 은 삭제됐고 `_redirects` 가 `/story.html → /about.html` 301 을 건다. 상단 네비·모바일 메뉴·푸터 어디에도 `/story.html` 링크가 남으면 안 된다(테스트가 잡음). 대표 메시지는 about 페이지의 `<section id="story">` 섹션
- 상단 네비·푸터 '안내' 컬럼에 `/faq.html` 링크가 있어야 함 (FAQ 페이지가 사이트 전체에서 도달 가능해야 색인됨)
- 모든 페이지 `<head>` 에는 파비콘 4종 세트가 있어야 함 — PNG 32 icon + apple-touch 180 + manifest 링크 + `theme-color`. 원본은 `images/logo/logo-light.png` (흰색 워드마크) 를 검정 배경에 10% 여백으로 레터박스한 것이며, `npm run favicons` 가 32/180/192/512 PNG 와 `site.webmanifest` 를 생성. (SVG favicon은 원본이 raster 라 의미가 없어 의도적으로 두지 않음 — 테스트가 잔존 참조를 잡아냄. `theme-color` 는 `#ffffff` — 사이트 헤더가 흰색이라 모바일 브라우저 상단 바와 톤 맞춤.)

새 규칙이 필요해지면 `scripts/test-site.mjs` 의 `checkPageHtml` 함수에 추가하고 테스트로 강제할 것.

## 자산 생성 파이프라인

원본 사진은 `홈페이지제작(인라이븐스페이스)/4. 포트폴리오/` 아래에 프로젝트별 폴더(`1)판교원9단지...` ~ `6)이태원...`)로 보관되고, 그 안에 섹션별 한글 폴더(`거실`, `주방`, `욕실-A`, `침실-A`, `안방`, `Room-A` 등)와 `비포에프터` 하위 폴더가 들어간다. 이 원본 폴더는 2GB+ 라 `.gitignore` 로 빠져 있다.

전체 파이프라인:

```bash
npm run stage      # 원본 폴더 → _staging/ 로 자동 리네임 복사 (NN-slug-section-NN.jpg, 예: 06-pangyo-living-01.jpg)
npm run stage-site # 각 페이지가 실제 쓰는 이미지 → _staging/_사이트페이지/<페이지>/ 로 정리(참고용)
npm run optimize   # _staging/ → WebP 3사이즈(1920/1200/600) → images/projects/NN-slug/{섹션}/
                   #   섹션별 폴더로 중첩 출력, hero 쌍은 {섹션}/before-after/ 에. manifest 의
                   #   variant name 이 프로젝트 폴더 기준 상대경로(예: living/06-pangyo-living-01.webp)
                   #   특정 프로젝트만: node scripts/optimize-images.mjs 06 (다른 proj 산출물 안 건드림)
npm run portfolio-hero # '4. 포트폴리오/포트폴리오 상단이미지.jpg' → images/portfolio-hero.webp (1920w)
npm run build      # manifest 기반으로 project/1.html ~ project/6.html + project/index.html 재생성
npm run favicons   # images/logo/logo-light.png 검정 배경 레터박스 → 32/180/192/512 PNG + site.webmanifest
npm run seo        # 정적 페이지 <head> SEO 블록 주입 + robots.txt + sitemap.xml 생성
npm run all        # stage → stage-site → optimize → portfolio-hero → build → favicons → test
npm run test       # 마지막 검증

# dry-run: 분류 누락 / 미지원 섹션 사전 점검
node scripts/stage-images.mjs --dry-run
```

- **프로젝트 폴더명 → id(NN)** 매핑은 `scripts/stage-images.mjs` 의 `PROJECT_MAP` (예: `판교원9단지 한림풀에버` → `06`, `산운12단지 판교센트럴포레와이시티` → `01`). 실제 자산 폴더/파일 접두사는 **`NN-slug`** (`06-pangyo`, `01-sanun12` …) — slug(`folderSlug`)는 `scripts/projects-data.mjs` 가 단일 출처이고 `projDirById(id)` 로 조립한다. stage/optimize/build 모두 이 헬퍼를 import 해 같은 이름을 쓴다 (메인 썸네일/hero 의 지역 slug 와 통일)
- **섹션 폴더명 → 영문 키** 매핑은 `SECTION_MAP`: 거실 → living, 주방 → kitchen, 욕실-A → bath-a, 안방 → bedroom, Room-A → room-a 등 (`stage-images.mjs` 와 `optimize-images.mjs` 양쪽에 동일 정의)
- **비포/에프터 사진**: 섹션 폴더의 `비포에프터` 하위 폴더에 두고 파일명에 `비포`/`before` 또는 `에프터`/`애프터`/`after` 마커가 있으면 자동 분류. 거실(`living`)의 비포에프터는 프로젝트 메인 hero → `NN-slug-hero-{before|after}.jpg`, 그 외 섹션은 `NN-slug-{section}-hero-{before|after}.jpg`
- 분류 불가 파일명(예: 날짜시각 파일)은 `stage-images.mjs` 의 `FILE_KIND_OVERRIDES` 에 명시
- **섹션 내 중복 사진 dedup**: `stage-images.mjs` 는 한 섹션 안에서 **내용이 같은(content hash 동일) 사진을 한 번만** stage 한다. 비포에프터 hero 를 먼저 처리하므로, after/before 와 동일한 컷이 일반 사진으로도 들어있으면(예: `현관/에프터_이동.jpg` ≡ `현관/3T2A0539.jpg`) 그 일반 사진은 스킵된다 → 갤러리에 같은 컷이 before/after 카드 + 일반 카드로 두 번 나오지 않음. dry-run/stage 로그의 `deduped=` 와 `중복 사진 스킵` 목록으로 확인. (서로 다른 섹션 간 동일 사진은 의도적일 수 있어 건드리지 않음 — 필요 시 수동 정리)
- **포트폴리오 카드 cover(썸네일)**: `SECTION_MAP` 의 `썸네일` → `card-cover`. 원본에 `썸네일` 폴더가 없을 때는 `stage-images.mjs` 의 `CARD_COVER_OVERRIDES` 로 기존 섹션의 파일 하나를 카드 커버로 승격한다(예: `06 → 주방/메인이미지_썸네일.jpg`). manifest 의 `card-cover` 섹션이 생기면 `build-pages` 의 `projectCard`/`portfolioCovers` 가 포트폴리오 목록 카드 커버로 자동 사용 → **메인 index.html 의 `images/main/portfolio-thumbnail/` 와 같은 소스라 카드 썸네일이 메인과 통일됨**(06-pangyo card-cover webp ≡ thumb-01-pangyo, byte 동일)
- 새 프로젝트 메타데이터는 `scripts/projects-data.mjs` 의 `PROJECTS` 배열에 객체로 추가 (id, slug, title, address, pyeong, period, completedAt, type, pricePerPy, keywords, scope, description, sectionLabels)
- **사진보다 먼저 '칸'만 만들어 둘 수 있다** — `images/projects/NN-slug/manifest.json` 이 없으면 `build-pages` 가 `⏳ 사진 대기중` 로그만 남기고 그 프로젝트의 상세 페이지·목록 카드·메인 hero 를 **통째로 건너뛴다**. 그래서 `PROJECTS` 에 항목만 먼저 넣어도 빌드/테스트가 깨지지 않고, 원본 사진이 들어오면 `npm run all` 한 번으로 페이지가 생긴다. (현재 `07-gamil` 경태의 서재가 이 상태)
- **상업공간 프로젝트** — `type: 'commercial'` 이면 상세 스펙 첫 칸 라벨이 '상업공간'(`build-pages` 의 `TYPE_LABELS`)이 되고, `apartment` 필드에는 아파트명 대신 **공간 유형**(예: `애견호텔 · 데이케어 · 운영자 서재`)을 넣는다. 섹션 키는 `외부`→`exterior`, `내부`→`interior`, `출입구`→`entrance-gate` (`SECTION_MAP`, stage/optimize 양쪽 동일)
- **메인 hero 섹션은 거실이 아닐 수 있다** — `stage-images` 는 프로젝트 대표 컷(`NN-slug-hero-{before|after}`)을 `mainHeroSectionById(id)` 로 정한다. 기본값은 `living` 이고, 거실이 없는 상업공간은 projects-data 에 `mainHeroSection: 'interior'` 처럼 지정한다
- **갤러리 섹션 순서 = `sectionLabels` 키 순서** — 상세 페이지의 룸 탭 순서와 사진 노출 순서를 모두 이 키 순서가 결정한다(`build-pages` 가 `Object.keys(sectionLabels)` 로 읽음). 예: 경태의 서재는 파사드를 먼저 보여주려고 `exterior` → `interior` 순
- **카드 커버는 갤러리 순서와 분리돼 있다** — `coverSection` 을 지정하면 포트폴리오 목록 카드/메인 썸네일의 커버를 그 섹션의 after hero 로 고정한다(`build-pages` 의 `coverOrder()`). 지정이 없으면 `sectionLabels` 첫 섹션. 경태의 서재는 갤러리는 외부부터지만 커버는 `coverSection: 'interior'` — 메인 홈 strip 썸네일과 소스를 맞추기 위함
- **메인 홈(`index.html`)의 hero 슬라이드·strip 카드는 손으로 관리한다** — `build-pages` 산출물이 아니다. 파일명 `hero-NN-slug` / `thumb-NN-slug` 의 NN 이 표시 순서라, 순서를 바꾸면 `images/main/` 파일도 함께 리네임해야 한다. 첫 슬라이드에만 `fetchpriority="high"`, 나머지 슬라이드는 전부 `loading="eager"`(슬라이더가 transform 이동이라 lazy 면 빈 슬라이드가 된다)
- **포트폴리오 목록(`/project/`) 상단 hero 배너**는 프로젝트 사진과 별개의 전용 와이드 컷이다 — 원본 `4. 포트폴리오/포트폴리오 상단이미지.jpg`(판교원9단지, ≈2.71:1) 를 `npm run portfolio-hero` 가 `images/portfolio-hero.webp`(1920w) 로 변환하고, `build-pages.mjs` 의 `PORTFOLIO_HERO_SRC` 가 이 고정 경로를 참조한다. 배너를 바꾸려면 원본 파일을 교체 후 `npm run portfolio-hero && npm run build`. (원본은 .gitignore 대상 → 커밋되는 산출물은 webp 1장. 원본이 없으면 스크립트는 경고만 남기고 기존 webp 유지)
- **페이지별 사용 이미지 정리(`npm run stage-site`)**: 포트폴리오 외 페이지(메인/인라이븐스페이스/공간이야기/진행방식/후기)가 **실제 참조하는** 이미지를 `scripts/stage-site-images.mjs` 가 HTML 파싱(`<img src>`/`srcset`)으로 모아 `_staging/_사이트페이지/<페이지>/[카테고리]/` 로 복사한다(참고·핸드오프용, 빌드에 영향 없음). 메인은 `hero` / `포트폴리오-썸네일` / `후기배너`, 진행방식은 `hero` / `상세컷` / `서비스소개` 로 하위 분류. 공통 로고는 `_staging/_공통(로고)/` 한 곳에. 카테고리 분류는 소스 경로 기준(`CATEGORY_RULES`). 파비콘은 제외. (페이지가 같은 이미지를 쓰면 각 폴더에 중복 복사 — "실제 쓰인 것" 기준)
- `_staging/` 은 빌드 산출물 — 언제든 삭제 가능, `npm run stage`/`stage-site` 가 새로 생성. `stage` 는 이제 `_staging/` 전체를 지우지 않고 **프로젝트 폴더만 개별로 새로** 만든다(`_사이트페이지`·`_공통(로고)` 와 공존하도록). 사이트페이지 폴더는 `stage-site` 가 따로 관리.

## SEO / AI 검색 최적화

ChatGPT·Perplexity·구글·네이버가 회사 정보를 정확히 읽어가도록 하는 설정. **값의 단일 출처는 `scripts/seo.mjs` 하나**이고, HTML·robots.txt·sitemap.xml 은 전부 거기서 생성된다.

```bash
npm run seo    # 정적 페이지 <head> SEO 블록 + robots.txt + sitemap.xml
npm run build  # 포트폴리오 목록/상세 페이지 (같은 seo.mjs 를 import)
```

### 대표 도메인

`https://enlivenspace.com` (= `SITE_URL`). `enlivespace.com` 과 `enlivespace.pages.dev` 도 같은 Pages 프로젝트를 서빙하므로 **canonical 이 없으면 중복 콘텐츠로 색인된다**. 모든 페이지에 canonical + og:url 이 대표 도메인으로 박히고, 테스트가 이를 강제한다.

> 코드로 할 수 있는 건 canonical 까지고, **301 리디렉션은 Cloudflare 대시보드**(`enlivespace.com` 존 → Rules → Redirect Rules)에 걸려 있다 — 2026-12-04 설정 완료. Pages 의 `_redirects` 는 호스트 기준 매칭을 지원하지 않아 코드로는 불가능하다.
>
> 규칙 `enlivespace.com → enlivenspace.com 301` (단일 리디렉션, 사용자 설정 필터 식):
>
> ```
> 조건: (http.host eq "enlivespace.com" or http.host eq "www.enlivespace.com")
> 대상: concat("https://enlivenspace.com", http.request.uri.path)   # 동적
> 상태 코드: 301 / 쿼리 문자열 유지: 켜짐
> ```
>
> 규칙이 `enlivespace.com` 존에만 있으므로 `enlivenspace.com` 쪽 트래픽은 건드리지 않는다. `www.*` 는 현재 두 도메인 모두 DNS 레코드가 없어 동작하지 않지만, 나중에 추가될 때를 대비해 조건에 넣어 뒀다.
>
> **`enlivespace.pages.dev` 는 여전히 200 으로 열린다** — Pages 기본 도메인이라 존이 아니고 Redirect Rules 대상이 아니다. canonical 태그로만 중복을 막고 있다.

도메인을 바꾸려면 `seo.mjs` 의 `SITE_URL` 한 줄만 고치고 `npm run seo && npm run build`.

### 주소 형식 — canonical 은 `.html` 없이

**Cloudflare Pages 는 `/about.html` 요청을 `/about` 로 308 리디렉션한다**(확장자 자동 제거). 즉 실제로 200 을 내는 주소는 확장자가 없는 쪽이다. canonical·og:url·사이트맵이 `.html` 을 가리키면 "리디렉션되는 주소를 대표 주소라고 선언"하는 꼴이라 서치콘솔이 '리디렉션이 포함된 페이지' 로 잡는다.

- **저장소 파일명과 사이트 내부 링크(`href="/about.html"`)는 `.html` 그대로 둔다** — 로컬 미리보기(`python3 -m http.server`)가 확장자 없는 주소를 서빙하지 못하기 때문. 내부 링크는 308 을 한 번 타지만 사용자·크롤러 모두 정상이다
- **대외적으로 노출되는 주소(canonical, og:url, sitemap, BreadcrumbList)만** `seo.mjs` 의 `canonicalPath()` 로 확장자를 떼서 쓴다
- 테스트가 사이트맵에 `.html` 로 끝나는 URL 이 하나라도 있으면 실패시킨다
- **`_redirects` 의 목적지도 `.html` 을 뗀다** — `/story → /about.html` 로 쓰면 301 뒤에 Pages 의 308 이 또 붙어 2단 체인이 된다. 내부 링크와 달리 이 파일은 Pages 에서만 동작하므로 확장자를 뗄 수 있다

### 이메일 주소 — Cloudflare 난독화 끄기

Cloudflare 의 **Scrape Shield → Email Address Obfuscation 은 꺼 둔다** (`enlivenspace.com` 존). 켜져 있으면 Cloudflare 가 페이지의 이메일을 `[email protected]` + JS 디코더로 바꿔 내보내서, `/faq` 하단 '업체 정보' 의 이메일을 크롤러가 못 읽는다 — 업체 정보를 HTML 텍스트로 노출한다는 목적 자체가 깨진다. (JSON-LD 안의 `email` 은 난독화되지 않으므로 구조화 데이터는 영향 없음)

스팸 봇에 이메일이 노출되는 건 감수한다 — 어차피 네이버 블로그·카카오 채널에 공개된 주소다.

### 구조화 데이터 (JSON-LD)

- **홈(`/`)** — `HomeAndConstructionBusiness` + `ProfessionalService` (상호·대표·사업자번호·주소·전화·영업시간·시공지역·SNS·서비스 3종) + `WebSite`. 테스트가 **JSON-LD 의 전화번호/사업자번호가 푸터에 보이는 값과 같은지** 대조한다 — 둘이 어긋나면 검색엔진이 신뢰도를 깎는다
- **`/faq.html`** — `FAQPage`. 본문 `<details>` 아코디언과 **같은 원문**(`seo.mjs` 의 `FAQ` 배열)에서 생성되므로 어긋날 수 없다. 구조화 데이터에만 있고 본문에 없는 FAQ 는 구글이 스팸으로 본다
- **나머지 전 페이지** — `BreadcrumbList`
- **후기 페이지에 `AggregateRating`/`Review` 를 넣지 않는다** — 실제 별점 데이터가 없는데 평점을 쓰면 구조화 데이터 스팸(수동 조치 대상)이다. 별점 수집 체계가 생기면 그때 추가할 것

### FAQ 페이지 (`/faq.html`)

- 질문/답변 원문은 `scripts/seo.mjs` 의 `FAQ` 배열이 단일 출처. 본문과 JSON-LD 를 `npm run seo` 가 동시에 찍어낸다
- `<details>` 기반이라 **JS 없이 동작하고 접혀 있어도 답변이 DOM 에 그대로** 있다 (크롤러가 전부 읽음)
- 페이지 하단 '업체 정보'는 상호·대표·사업자번호·주소·전화·이메일·영업시간·시공지역을 **이미지가 아닌 HTML 텍스트**(`<dl>`)로 노출 — AI 검색이 인용하는 형태
- `confirm: true` 가 달린 항목은 사이트 기존 콘텐츠에서 추론한 답변 → 대표님 확인 후 플래그를 떼는 것

### robots.txt

`npm run seo` 가 생성한다(직접 편집 금지). `User-agent: *  Allow: /` 에 더해 `OAI-SearchBot`·`GPTBot`·`ChatGPT-User`·`PerplexityBot`·`ClaudeBot`·`Google-Extended`·`Applebot`·`Yeti`(네이버)·`Daum` 등을 **명시적으로 허용**한다 — 기능상 `*` 로 충분하지만, "AI 크롤러가 막힌 것 아니냐"는 의심을 없애고 정책 변경 시 한 줄만 고치면 되기 때문.

**어떤 경로도 `Disallow` 하지 않는다.** 비공개 포트폴리오 역시 robots.txt 가 아니라 각 페이지의 `noindex` 메타가 막는다(이유는 아래 '비공개 포트폴리오' 참고). 테스트가 `Disallow` 줄과 robots.txt 안의 'secret' 문자열을 둘 다 금지한다.

### sitemap.xml

`npm run seo` 가 생성(직접 편집 금지). 공개 페이지 14개 + `lastmod`(해당 파일의 마지막 커밋 날짜, git 기준). **사진 manifest 가 없어 아직 생성되지 않은 프로젝트는 자동으로 빠진다.** 비공개 페이지는 들어가지 않으며, 테스트가 사이트맵 URL 목록과 `PAGES` 배열이 정확히 일치하는지 확인한다.

### 404 페이지

**`404.html` 을 지우지 말 것.** Cloudflare Pages 는 404.html 이 없으면 존재하지 않는 경로에도 `index.html` 을 **HTTP 200** 으로 돌려준다(soft 404). 그러면 없는 주소 수백 개가 홈 내용으로 중복 색인되고, `/robots.txt` 같은 파일 요청에도 HTML 이 나간다(실제로 이 사이트가 그 상태였다).

404.html 은 **생성 대상이 아니다** — `noindex, follow` 를 달고 canonical 은 넣지 않는다(존재하지 않는 주소이므로). 사이트맵에도 들어가지 않는다. 테스트가 셋 다 강제한다.

### 서치콘솔 소유권 확인

`seo.mjs` 의 `SITE_VERIFICATION` 에 코드만 넣으면 홈페이지 `<head>` 에 자동으로 들어간다. 비어 있으면 태그 자체가 생성되지 않는다.

```js
export const SITE_VERIFICATION = {
  google: '',  // Search Console → 속성 추가 → HTML 태그 방식의 content 값
  naver: '',   // 네이버 서치어드바이저 → 사이트 등록 → HTML 태그 방식의 content 값
};
```

값을 넣은 뒤 `npm run seo && npm run test` → 배포 → 각 콘솔에서 '확인' 버튼 → 사이트맵 제출(`https://enlivenspace.com/sitemap.xml`).

### 아직 사람 손이 필요한 것

코드 밖의 작업은 `SEO_요청사항.md` 에 정리돼 있다 (서치콘솔/서치어드바이저 계정 등록, 도메인 301, 네이버 플레이스·구글 비즈니스 프로필, FAQ 답변 확정 등). 같은 내용을 대표님께 카톡으로 보낼 수 있게 일반 텍스트로 끊어 놓은 것이 `SEO_카톡전달용.md`.

## 3D 둘러보기 (`/3d/pangyo/`)

판교원9단지 집 전체를 걸어 다니며 보는 three.js 화면. 사진에서 치수를 **역산한 추정 모형**이라 "실제 치수·마감과 차이가 있을 수 있어요" 안내를 빼지 않는다(테스트가 강제).

- **입구는 판교 상세 페이지(`/project/6.html`) 두 곳** — 제목 옆 '3D 둘러보기' 버튼 + 갤러리 아래 배너(`#tour3d`). `projects-data.mjs` 의 `tour3d: '/3d/pangyo/'` 가 켜고, `build-pages.mjs` 의 `renderTourButton` / `renderTourBanner` 가 그린다. 값이 없는 프로젝트에는 아무것도 안 붙는다
- **`noindex` 이고 사이트맵에 넣지 않는다** — 본문 텍스트가 없는 화면이라 검색 유입은 상세 페이지로 모은다. canonical 도 두지 않는다. 카톡 공유용 OG 태그만 있다(`cover.jpg`)
- **`/3d/pangyo/index.html` 은 수동 관리**, `viewer.js`·`*.glb`·`lightmap/` 은 생성물. 소스와 재생성 방법은 `3d/pangyo/src/README.md`
- `*.glb` 와 `lightmap/` 은 **반드시 같은 빌드에서 나온 것끼리** 써야 한다(섞이면 조명이 어긋난다). 그래서 `/3d/*` 는 이미지 캐시 규칙을 따로 두지 않고 기본값(매번 재검증)을 쓴다
- 비교 사진은 `images/projects/06-pangyo/` 의 webp 를 직접 부른다 — 판교 사진 번호가 바뀌면 `src/viewer.js` 의 `PHOTOS` 도 고치고 다시 번들할 것(테스트가 누락을 잡는다)

## 비공개(secret) 포트폴리오

링크를 받은 사람만, 그리고 비밀번호를 아는 사람만 볼 수 있는 포트폴리오 페이지.

- 주소: `/secret/` (목록) + `/secret/1.html` (상세). **현재는 전부 placeholder** — 실제 사진/문구로 교체해서 쓴다.
- 비밀번호: `enlivenspace`
  - 페이지에는 원문이 아니라 **SHA-256 해시**만 들어간다 → `<body data-secret-hash="4fb6e6…">`
  - 바꾸려면: `node -e "console.log(require('crypto').createHash('sha256').update('새비번').digest('hex'))"` 결과를 `secret/*.html` 의 `data-secret-hash` 와 `scripts/test-site.mjs` 의 `SECRET_HASH` 에 함께 반영.
- 게이트 로직: `js/secret-gate.js`
  - 본문은 `<div id="secret-content" hidden>` 으로 **잠긴 상태로 시작**(JS 꺼지면 아무것도 안 보임 = fail closed)
  - 통과 기록은 `sessionStorage` → 같은 탭 안에서 비공개 페이지를 오갈 때 다시 안 묻는다. 탭을 닫으면 다시 잠김.
- 검색 노출 차단: 모든 비공개 페이지 `<head>` 에 `<meta name="robots" content="noindex, nofollow, noarchive">`
  - **robots.txt 로 막지 않는다** — Disallow 를 쓰면 크롤러가 페이지를 읽지 못해 noindex 를 보지 못하고, robots.txt 자체가 비공개 주소를 광고하는 꼴이 된다.
- **진입점은 두 곳** — 모든 페이지에 같이 들어간다.
  - 푸터 '정보' 컬럼 맨 아래 `후기 / Secret` — 같은 `<li>` 안에 `<span class="footer-col-sep">/</span>` + `<a class="footer-secret">Secret</a>`
  - 모바일 메뉴 맨 아래 `Secret` — `<a class="mobile-menu-secret">`, 후기 바로 다음 항목
  - 둘 다 메뉴 항목처럼 자연스럽게 놓이되 주변보다 한 톤 흐리게(`rgba(255,255,255,0.4)` → hover 시 흰색) 처리해 먼저 눈에 걸리지는 않는다. 모바일 쪽은 글자도 작게(14px). 스크린리더용으로 `aria-label="비공개 포트폴리오"` 를 단다.
  - 데스크톱 상단 네비(`.site-nav`)에는 **넣지 않는다** — 테스트(`checkSecretEntryLink`)가 네비 안의 `/secret/` 링크를 잡아내고, 푸터·모바일 메뉴 링크가 각각 정확히 하나씩 `후기` 옆/다음에 있는지도 강제한다.
  - 링크가 노출돼도 비밀번호 화면에서 막히므로 "진입 메뉴가 있다 = 뚫렸다" 는 아니다. 다만 주소가 알려지는 건 맞으니, 아래 '보안 수준' 을 같이 읽을 것.

### 보안 수준 — 반드시 알고 쓸 것

정적 사이트라 비밀번호 검사는 **전부 브라우저 안에서** 일어난다. 비밀번호 원문은 소스에 없지만(해시만), 개발자 도구로 `#secret-content` 의 `hidden` 을 지우면 내용은 보인다. 즉 **"우연히 들어온 사람 차단"** 수준이지 진짜 인증이 아니다.

절대 새면 안 되는 자료라면 Cloudflare Access(Zero Trust) 로 `/secret/*` 경로에 서버단 인증을 거는 게 맞다. 그때도 이 게이트는 그대로 두면 된다(이중).

### 새 비공개 프로젝트 추가

`secret/1.html` 을 복사해 `secret/2.html` 로 만들고 placeholder 를 교체한 뒤, `secret/index.html` 목록에 카드를 추가한다. 그리고 `scripts/test-site.mjs` 의 `SECRET_PAGES` 배열에 경로를 넣어 테스트가 강제하게 한다. (일반 포트폴리오와 달리 `build-pages.mjs` 자동 생성 대상이 아니다 — 수동 관리)

## 디렉토리 구조

```
enlivespace/
├── *.html              # 정적 페이지 (about, process, faq, reviews, index) — about 에 공간이야기 통합
├── 404.html            # Pages soft-404 방지 — 수동 관리, noindex, canonical 없음
├── _redirects          # Pages 경로 리디렉션 (/story.html → /about.html 301). 호스트 기준 매칭은 불가
├── robots.txt          # 생성물 — npm run seo (AI 크롤러 명시 허용 + 사이트맵 선언)
├── sitemap.xml         # 생성물 — npm run seo
├── project/            # 포트폴리오 (index.html + 1~6.html)
├── 3d/pangyo/          # 판교 3D 둘러보기 — index.html(수동) + viewer.js·glb·lightmap(생성물) + src/(소스)
├── secret/             # 비공개 포트폴리오 (링크+비밀번호) — index.html + 1.html, 수동 관리
├── images/
│   ├── logo/           # 헤더용(dark) / 푸터용(light), 1x · 2x
│   ├── favicon*.png    # 32/180/192/512 — logo-light.png 을 검정 배경에 레터박스, npm run favicons 로 생성
│   ├── site.webmanifest # PWA 매니페스트 — 같은 스크립트로 생성
│   ├── portfolio-hero.webp # /project/ 상단 hero 배너 — npm run portfolio-hero 로 생성
│   └── projects/       # 01-sanun12 ~ 06-pangyo (= id-folderSlug)
│       └── 06-pangyo/  #   섹션별 폴더(living/kitchen/bath-a/…) + 각 {섹션}/before-after/, card-cover/, index-hero/, manifest.json
├── css/style.css       # 모든 페이지 공통 스타일
├── js/main.js          # 인터랙션 (hero slider, 룸 필터, 라이트박스, strip arrows 등)
├── js/secret-gate.js   # 비공개 페이지 비밀번호 게이트 (SHA-256 비교, sessionStorage 기억)
└── scripts/
    ├── projects-data.mjs    # 프로젝트 메타데이터 단일 출처 (folderSlug + projDirById 포함)
    ├── seo.mjs              # SEO 단일 출처 — 도메인/업체정보/페이지 메타/FAQ/JSON-LD
    ├── build-seo.mjs        # seo.mjs → 정적 페이지 <head> + robots.txt + sitemap.xml
    ├── stage-images.mjs     # 원본 폴더 → _staging/ 리네임 복사 (프로젝트별)
    ├── stage-site-images.mjs # 페이지별 실제 사용 이미지 → _staging/_사이트페이지/ 정리(참고용)
    ├── optimize-images.mjs  # sharp 기반 WebP 변환 (_staging/ → images/projects/)
    ├── build-pages.mjs      # 매니페스트 → 프로젝트 페이지 생성
    ├── build-favicons.mjs   # logo-light.png 검정 배경 레터박스 → 다중 사이즈 PNG + webmanifest
    ├── build-portfolio-hero.mjs # 포트폴리오 상단이미지.jpg → images/portfolio-hero.webp
    ├── test-site.mjs        # 머지 전 검증 (필수)
    └── apply-*.mjs / update-*.mjs / migrate-*.mjs  # 일회성 일괄 변환 (기록용 보존)
```

## 절대 하지 말 것

- `script src="https://cdn.tailwindcss.com"` 가 있는데 `tailwindcss.config = {...}`처럼 잘못된 전역명 사용. 항상 `tailwind.config`.
- `text-white/80`, `text-white/90` 등 반투명 흰색을 hero overlay에 사용
- placeholder div(`.ph-img`)로 실제 콘텐츠 영역을 덮기 (실 사진 대체 시 반드시 `<img>` 또는 배경 이미지로 교체)
- `data-action="consult"` 에 `href="#"` 남기기 (테스트에서 잡힘)
- 메인 외 페이지에서 hero 텍스트 오버레이 `<div>` 에 `z-10` 빠뜨리기 (테스트에서 잡힘)
- `<!-- SEO:START --> … <!-- SEO:END -->` 블록, `robots.txt`, `sitemap.xml` 을 손으로 고치기 (전부 생성물 — `scripts/seo.mjs` 를 고칠 것)
- `robots.txt` 에 `Disallow:` 추가 (비공개 페이지는 noindex 로 막는다)
- 실제 별점 데이터 없이 `AggregateRating` / `Review` 구조화 데이터 넣기 (구조화 데이터 스팸)
- canonical 없이 새 페이지 추가 (두 도메인이 같은 사이트를 서빙 중이라 중복 색인됨)
- `404.html` 삭제 (없으면 Pages 가 모든 없는 경로에 홈을 200 으로 내보낸다)
- `git pr merge --no-verify` 또는 테스트 우회

## 배포

`main` 브랜치 push → Cloudflare Pages가 1~2분 내 자동 빌드 & 배포. PR 미리보기는 PR별로 별도 preview URL이 자동 생성됨.

캐시 무효화는 `_headers` 가 처리 — HTML/CSS/JS 는 `max-age=0, must-revalidate`(ETag 재검증), 이미지는 `max-age=3600`. 재배포 시 구버전 CSS 캐시로 UI가 깨지지 않는다. (별도 조치 불필요)

### PR 머지 절차 (gh 계정 전환 — "배포/머지" 요청 시 자동 수행)

이 저장소(`JaesikYun-jax/EnliveSpace`)의 PR 생성·머지는 **repo owner 계정으로만** 가능하다. gh CLI 의 active 계정이 평소 `difflabs-dev`(collaborator 아님)라 PR 생성이 막힌다. 따라서 **사용자가 "배포"/"머지"/"PR 올려줘" 등을 요청하면 매번 재확인 없이** 아래 절차를 수행한다 — **배포 요청에는 이 계정 전환 절차 승인이 항상 포함된 것으로 간주**한다:

```bash
# 1) 머지 직전 npm run test 로 800+ 검사 모두 pass 확인
npm run test
# 2) repo owner 로 전환
gh auth switch --user JaesikYun-jax
# 3) PR 생성 + squash 머지 + 브랜치 삭제
gh pr create --base main --title "…" --body "…"
gh pr merge <N> --squash --delete-branch
# 4) 반드시 원래 계정으로 원복
gh auth switch --user difflabs-dev
```

- 머지 후 **반드시 `difflabs-dev` 로 원복**한다.
- `gh pr merge` 가 `'main' is already used by worktree …` 로 로컬 체크아웃에 실패해도 **머지 자체는 완료**됨 — `gh pr view <N> --json state` 로 `MERGED` 확인하면 된다.
- 원격 브랜치가 안 지워졌으면 `git push origin --delete <branch>` 로 정리.
