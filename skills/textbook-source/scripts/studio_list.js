// YouTube Studio(채널 소유 계정으로 연 콘텐츠 페이지, 예: studio.youtube.com/channel/<채널ID>/videos?authuser=N)에서 실행.
// 채널 전 영상(쇼츠·회원 전용·일부공개·비공개 포함)을 내부 API로 받아 window.__U에 담고,
// 제목 정규식 + 길이(기본 200초 초과) 필터 결과를 window.__H(TSV 줄 배열)로 만든다.
// 사용: 이 파일 실행 → await window.__studioAll('<채널ID>') → window.__filter(/키워드1|키워드2/) → __H.slice(0,12).join('\n').replace(/[?=&]/g,' ')
window.__studioAll = async function (channelId = window.CHANNEL_ID) {
  if (!channelId) return '채널 ID가 필요하다: await window.__studioAll(\'UC...\') 또는 window.CHANNEL_ID = \'UC...\' 먼저 지정';
  const o = 'https://studio.youtube.com';
  const ck = document.cookie.split('; ').find(c => c.startsWith('SAPISID='))?.split('=')[1];
  const ts = Math.floor(Date.now() / 1000);
  const buf = await crypto.subtle.digest('SHA-1', new TextEncoder().encode(ts + ' ' + ck + ' ' + o));
  const auth = 'SAPISIDHASH ' + ts + '_' + [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, '0')).join('');
  const key = ytcfg.get('INNERTUBE_API_KEY'); const ctx = structuredClone(ytcfg.get('INNERTUBE_CONTEXT'));
  ctx.user = Object.assign({}, ctx.user, { onBehalfOfUser: ytcfg.get('DELEGATED_SESSION_ID'),
    delegationContext: { externalChannelId: channelId, roleType: { channelRoleType: 'CREATOR_CHANNEL_ROLE_TYPE_OWNER' } } });
  const out = []; let tok = null;
  for (let i = 0; i < 200; i++) {
    const body = { filter: { and: { operands: [{ channelIdIs: { value: channelId } }] } }, order: 'VIDEO_ORDER_DISPLAY_TIME_DESC', pageSize: 50,
      mask: { videoId: true, title: true, privacy: true, lengthSeconds: true, timePublishedSeconds: true }, context: ctx };
    if (tok) body.pageToken = tok;
    const r = await fetch('/youtubei/v1/creator/list_creator_videos?alt=json&key=' + key, { method: 'POST', credentials: 'include',
      headers: { 'Content-Type': 'application/json', Authorization: auth, 'X-Goog-AuthUser': String(ytcfg.get('SESSION_INDEX')), 'X-Origin': o }, body: JSON.stringify(body) });
    const j = await r.json(); if (!r.ok) return 'ERR ' + r.status + ' ' + JSON.stringify(j).slice(0, 200);
    out.push(...(j.videos || [])); tok = j.nextPageToken; if (!tok) break;
  }
  const m = new Map(); out.forEach(v => m.set(v.videoId, v)); window.__U = [...m.values()];
  return window.__U.length + ' videos';
};
window.__filter = function (re, minSec = 200) {
  const P = { VIDEO_PRIVACY_PUBLIC: '공개', VIDEO_PRIVACY_UNLISTED: '일부공개', VIDEO_PRIVACY_PRIVATE: '비공개' };
  const f = s => Math.floor(s / 3600) + ':' + String(Math.floor(s % 3600 / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0');
  window.__H = window.__U.filter(v => re.test(v.title) && +v.lengthSeconds > minSec).map(v =>
    [v.videoId, v.title.replace(/\s+/g, ' '), f(+v.lengthSeconds), +v.timePublishedSeconds ? new Date(v.timePublishedSeconds * 1000).toISOString().slice(0, 10) : '-', P[v.privacy] || v.privacy].join('\t'));
  return window.__H.length + ' hits';
};
