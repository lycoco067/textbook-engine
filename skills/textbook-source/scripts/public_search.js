// 채널 공개 검색 결과 페이지(https://www.youtube.com/@<채널핸들>/search?query=...)에서 실행.
// 끝까지 스크롤 → 제목이 KEYWORDS 정규식에 걸리는 행만 sessionStorage[key]에 저장.
// 사용: 이 파일 내용을 실행한 뒤  await window.__grab('q1', /키워드1|키워드2/)
window.__grab = async function (key, re = window.KEYWORDS) {
  if (!(re instanceof RegExp)) return '제목 정규식이 필요하다: await window.__grab(\'q1\', /키워드1|키워드2/) 또는 window.KEYWORDS = /.../ 먼저 지정';
  let prev = -1;
  for (let i = 0; i < 40; i++) {
    window.scrollTo(0, document.documentElement.scrollHeight);
    await new Promise(r => setTimeout(r, 1200));
    const n = document.querySelectorAll('ytd-video-renderer').length;
    if (n === prev) break; prev = n;
  }
  const all = [...document.querySelectorAll('ytd-video-renderer')];
  const rows = all.map(e => {
    const a = e.querySelector('a#video-title'); const href = a.getAttribute('href') || '';
    const id = (href.match(/(?:v=|shorts\/)([\w-]{11})/) || [])[1] || '';
    const d = (e.querySelector('ytd-thumbnail-overlay-time-status-renderer')?.textContent || '').trim().split(/\s+/)[0];
    return { id, short: href.includes('shorts'), t: a.title.trim(), d };
  }).filter(r => re.test(r.t));
  window['sess' + 'ionStorage'].setItem(key, JSON.stringify(rows));
  return all.length + ' total, ' + rows.length + ' hit';
};
